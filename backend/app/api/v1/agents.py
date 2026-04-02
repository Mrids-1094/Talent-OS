"""Agent routes: invoke, status, resume, SSE stream."""
import asyncio
import json
import logging
import uuid
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.graphs.main_graph import get_graph
from app.db.connection import get_db
from app.db.crud import (
    create_agent_session,
    create_hitl_request,
    get_pending_hitl,
    get_session_by_thread,
    log_audit,
    resolve_hitl,
    update_session_status,
)
from app.db.models import User
from app.middleware.auth import get_current_user
from app.schemas.agents import (
    AgentInvokeRequest,
    AgentInvokeResponse,
    AgentResumeRequest,
    AgentResumeResponse,
    AgentStatusResponse,
)

router = APIRouter(prefix="/agents", tags=["agents"])
logger = logging.getLogger(__name__)


@router.post("/invoke", response_model=AgentInvokeResponse)
async def invoke_agent(
    body: AgentInvokeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Start a new agent session and begin async execution."""
    thread_id = str(uuid.uuid4())

    # Create DB record
    session_record = await create_agent_session(db, thread_id, current_user.id, body.persona)

    # Initial state
    initial_state = {
        "messages": [HumanMessage(content=body.message)],
        "user_id": current_user.id,
        "thread_id": thread_id,
        "persona": body.persona,
        "personalization": {},
        "current_node": "start",
        "error_count": 0,
        "last_error": None,
        # Persona-specific
        "jd_retry_count": 0,
        "candidate_ids": [],
        "reranked_ids": [],
        "fetched_profiles": [],
        "recommended_candidates": [],
        "succession_candidates": [],
        "reflection_attempts": 0,
        "reflection_passed": False,
    }
    if body.target_employee_id:
        initial_state["target_employee_id"] = body.target_employee_id
    if body.target_role:
        initial_state["target_role"] = body.target_role

    # Kick off async execution (fire-and-forget)
    config = {"configurable": {"thread_id": thread_id}}
    graph = get_graph()

    asyncio.create_task(_run_graph(graph, initial_state, config, db, session_record.id, thread_id))

    return AgentInvokeResponse(
        thread_id=thread_id,
        session_id=session_record.id,
        status="running",
    )


async def _run_graph(graph, initial_state: dict, config: dict, db: AsyncSession, session_id: str, thread_id: str):
    """Background task: run the graph and handle errors/pauses."""
    try:
        async for event in graph.astream(initial_state, config=config, stream_mode="values"):
            node = event.get("current_node", "")
            await log_audit(db, session_id, node, "node_update", {"node": node})

            # Check if interrupted (HITL pause)
            state = await graph.aget_state(config)
            if state.next and any("human_review" in n or "manager_approval" in n for n in state.next):
                # Extract interrupt payload
                interrupt_payload = {}
                for task in state.tasks:
                    if hasattr(task, "interrupts") and task.interrupts:
                        interrupt_payload = task.interrupts[0].value
                        break

                await create_hitl_request(
                    db,
                    session_id=session_id,
                    node_name=state.next[0] if state.next else "hitl",
                    prompt=interrupt_payload.get("prompt", "Human review required"),
                    payload=interrupt_payload,
                )
                await update_session_status(db, thread_id, "paused")
                return

    except Exception as e:
        logger.error("Graph execution error for thread %s: %s", thread_id, e, exc_info=True)
        await update_session_status(db, thread_id, "failed")
        await log_audit(db, session_id, "error", "execution_error", {"error": str(e)})


@router.get("/{thread_id}/status", response_model=AgentStatusResponse)
async def get_agent_status(
    thread_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get current status of an agent session."""
    session = await get_session_by_thread(db, thread_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Session not found")

    pending_hitl = await get_pending_hitl(db, session.id)

    graph = get_graph()
    config = {"configurable": {"thread_id": thread_id}}
    try:
        state = await graph.aget_state(config)
        current_node = state.values.get("current_node") if state.values else None
        is_interrupted = bool(state.next)
        interrupt_payload = None
        if is_interrupted and state.tasks:
            for task in state.tasks:
                if hasattr(task, "interrupts") and task.interrupts:
                    interrupt_payload = task.interrupts[0].value
                    break
    except Exception:
        current_node = session.state_snapshot.get("current_node") if session.state_snapshot else None
        is_interrupted = session.status == "paused"
        interrupt_payload = pending_hitl.payload if pending_hitl else None

    return AgentStatusResponse(
        thread_id=thread_id,
        status=session.status,
        current_node=current_node,
        interrupted=is_interrupted,
        interrupt_payload=interrupt_payload,
        pending_hitl_id=pending_hitl.id if pending_hitl else None,
    )


@router.post("/{thread_id}/resume", response_model=AgentResumeResponse)
async def resume_agent(
    thread_id: str,
    body: AgentResumeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Resume a paused (HITL) agent session."""
    session = await get_session_by_thread(db, thread_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.status != "paused":
        raise HTTPException(status_code=400, detail="Session is not paused")

    # Resolve pending HITL request
    pending_hitl = await get_pending_hitl(db, session.id)
    if pending_hitl:
        await resolve_hitl(db, pending_hitl.id, body.decision, body.feedback or "")

    # Resume graph from interrupt
    graph = get_graph()
    config = {"configurable": {"thread_id": thread_id}}
    resume_value = {"decision": body.decision, "feedback": body.feedback}

    await update_session_status(db, thread_id, "running")

    asyncio.create_task(_resume_graph(graph, resume_value, config, db, session.id, thread_id))

    return AgentResumeResponse(
        thread_id=thread_id,
        status="running",
        message=f"Session resumed with decision: {body.decision}",
    )


async def _resume_graph(graph, resume_value, config, db, session_id: str, thread_id: str):
    """Background task: resume graph from HITL interrupt."""
    try:
        async for event in graph.astream(resume_value, config=config, stream_mode="values"):
            node = event.get("current_node", "")
            await log_audit(db, session_id, node, "node_update", {"node": node})
    except Exception as e:
        logger.error("Graph resume error for thread %s: %s", thread_id, e, exc_info=True)
        await update_session_status(db, thread_id, "failed")


@router.get("/{thread_id}/stream")
async def stream_agent_events(
    thread_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """SSE stream of agent execution events."""
    session = await get_session_by_thread(db, thread_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Session not found")

    async def event_stream() -> AsyncGenerator[str, None]:
        graph = get_graph()
        config = {"configurable": {"thread_id": thread_id}}
        last_node = None
        poll_count = 0

        while poll_count < 120:  # max 2 minutes polling
            try:
                state = await graph.aget_state(config)
                if state and state.values:
                    current_node = state.values.get("current_node")
                    if current_node != last_node:
                        last_node = current_node
                        payload = {
                            "node": current_node,
                            "status": "running",
                            "persona": state.values.get("persona"),
                        }
                        yield f"data: {json.dumps(payload)}\n\n"

                    if state.next and any("human_review" in n or "manager_approval" in n for n in state.next):
                        interrupt_payload = {}
                        for task in state.tasks:
                            if hasattr(task, "interrupts") and task.interrupts:
                                interrupt_payload = task.interrupts[0].value
                                break
                        yield f"data: {json.dumps({'type': 'interrupt', 'node': state.next[0], 'payload': interrupt_payload})}\n\n"
                        return

                    if not state.next:
                        yield f"data: {json.dumps({'type': 'completed', 'node': current_node})}\n\n"
                        return

            except Exception as e:
                yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
                return

            await asyncio.sleep(1)
            poll_count += 1

        yield f"data: {json.dumps({'type': 'timeout'})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/", tags=["agents"])
async def list_sessions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all agent sessions for the current user."""
    from sqlalchemy import select
    from app.db.models import AgentSession
    result = await db.execute(
        select(AgentSession)
        .where(AgentSession.user_id == current_user.id)
        .order_by(AgentSession.created_at.desc())
        .limit(50)
    )
    sessions = result.scalars().all()
    return [
        {
            "id": s.id,
            "thread_id": s.thread_id,
            "persona": s.persona,
            "status": s.status,
            "created_at": s.created_at.isoformat() if s.created_at else None,
        }
        for s in sessions
    ]
