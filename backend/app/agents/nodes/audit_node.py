"""Audit node — writes final session audit log."""
import logging

from app.agents.state import GlobalState
from app.db.connection import AsyncSessionLocal
from app.db.crud import get_session_by_thread, log_audit, update_session_status

logger = logging.getLogger(__name__)


async def audit_node(state: GlobalState) -> dict:
    """Write final audit entry and mark session as completed."""
    thread_id = state.get("thread_id", "")

    if thread_id:
        async with AsyncSessionLocal() as session:
            agent_session = await get_session_by_thread(session, thread_id)
            if agent_session:
                await update_session_status(session, thread_id, "completed", state_snapshot=dict(state))
                await log_audit(
                    session,
                    session_id=agent_session.id,
                    node_name="audit",
                    event_type="session_completed",
                    payload={
                        "persona": state.get("persona"),
                        "final_node": state.get("current_node"),
                        "error_count": state.get("error_count", 0),
                    },
                )

    logger.info("Session completed: thread_id=%s", thread_id)
    return {"current_node": "audit"}
