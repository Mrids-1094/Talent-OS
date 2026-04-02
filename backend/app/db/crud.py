"""Generic CRUD helpers for all models."""
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    AgentSession, AuditLog, Candidate, CareerPlan,
    HITLRequest, Job, LearningPath, SuccessionPlan, User, UserMemory,
)


# ── Users ─────────────────────────────────────────────────────────────────────

async def get_user_by_email(session: AsyncSession, email: str) -> Optional[User]:
    result = await session.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def get_user_by_id(session: AsyncSession, user_id: str) -> Optional[User]:
    result = await session.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def create_user(session: AsyncSession, **kwargs) -> User:
    user = User(id=str(uuid.uuid4()), **kwargs)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


# ── Jobs ──────────────────────────────────────────────────────────────────────

async def create_job(session: AsyncSession, **kwargs) -> Job:
    job = Job(id=str(uuid.uuid4()), **kwargs)
    session.add(job)
    await session.commit()
    await session.refresh(job)
    return job


async def get_job(session: AsyncSession, job_id: str) -> Optional[Job]:
    result = await session.execute(select(Job).where(Job.id == job_id))
    return result.scalar_one_or_none()


async def list_jobs(session: AsyncSession, limit: int = 50, offset: int = 0) -> list[Job]:
    result = await session.execute(select(Job).order_by(Job.created_at.desc()).limit(limit).offset(offset))
    return list(result.scalars().all())


async def update_job(session: AsyncSession, job_id: str, **kwargs) -> Optional[Job]:
    await session.execute(update(Job).where(Job.id == job_id).values(**kwargs))
    await session.commit()
    return await get_job(session, job_id)


# ── Candidates ────────────────────────────────────────────────────────────────

async def create_candidate(session: AsyncSession, **kwargs) -> Candidate:
    candidate = Candidate(id=str(uuid.uuid4()), **kwargs)
    session.add(candidate)
    await session.commit()
    await session.refresh(candidate)
    return candidate


async def get_candidate(session: AsyncSession, candidate_id: str) -> Optional[Candidate]:
    result = await session.execute(select(Candidate).where(Candidate.id == candidate_id))
    return result.scalar_one_or_none()


async def list_candidates(session: AsyncSession, limit: int = 50, offset: int = 0) -> list[Candidate]:
    result = await session.execute(
        select(Candidate).order_by(Candidate.created_at.desc()).limit(limit).offset(offset)
    )
    return list(result.scalars().all())


# ── Agent Sessions ─────────────────────────────────────────────────────────────

async def create_agent_session(session: AsyncSession, thread_id: str, user_id: str, persona: str) -> AgentSession:
    obj = AgentSession(
        id=str(uuid.uuid4()),
        thread_id=thread_id,
        user_id=user_id,
        persona=persona,
        status="running",
    )
    session.add(obj)
    await session.commit()
    await session.refresh(obj)
    return obj


async def get_session_by_thread(session: AsyncSession, thread_id: str) -> Optional[AgentSession]:
    result = await session.execute(select(AgentSession).where(AgentSession.thread_id == thread_id))
    return result.scalar_one_or_none()


async def update_session_status(session: AsyncSession, thread_id: str, status: str, state_snapshot: dict = None):
    values: dict[str, Any] = {"status": status}
    if state_snapshot is not None:
        values["state_snapshot"] = state_snapshot
    await session.execute(
        update(AgentSession).where(AgentSession.thread_id == thread_id).values(**values)
    )
    await session.commit()


# ── HITL ──────────────────────────────────────────────────────────────────────

async def create_hitl_request(
    session: AsyncSession,
    session_id: str,
    node_name: str,
    prompt: str,
    payload: dict,
) -> HITLRequest:
    obj = HITLRequest(
        id=str(uuid.uuid4()),
        session_id=session_id,
        node_name=node_name,
        prompt=prompt,
        payload=payload,
    )
    session.add(obj)
    await session.commit()
    await session.refresh(obj)
    return obj


async def get_pending_hitl(session: AsyncSession, session_id: str) -> Optional[HITLRequest]:
    result = await session.execute(
        select(HITLRequest)
        .where(HITLRequest.session_id == session_id, HITLRequest.decision == "pending")
        .order_by(HITLRequest.created_at.desc())
    )
    return result.scalar_one_or_none()


async def resolve_hitl(session: AsyncSession, hitl_id: str, decision: str, feedback: str = "") -> HITLRequest:
    await session.execute(
        update(HITLRequest)
        .where(HITLRequest.id == hitl_id)
        .values(decision=decision, feedback=feedback, decided_at=datetime.now(timezone.utc))
    )
    await session.commit()
    result = await session.execute(select(HITLRequest).where(HITLRequest.id == hitl_id))
    return result.scalar_one()


# ── Audit Log ─────────────────────────────────────────────────────────────────

async def log_audit(
    session: AsyncSession,
    session_id: str,
    node_name: str,
    event_type: str,
    payload: dict,
) -> None:
    obj = AuditLog(
        id=str(uuid.uuid4()),
        session_id=session_id,
        node_name=node_name,
        event_type=event_type,
        payload=payload,
    )
    session.add(obj)
    await session.commit()


async def get_audit_logs(session: AsyncSession, session_id: str, limit: int = 100) -> list[AuditLog]:
    result = await session.execute(
        select(AuditLog)
        .where(AuditLog.session_id == session_id)
        .order_by(AuditLog.created_at.asc())
        .limit(limit)
    )
    return list(result.scalars().all())


# ── User Memory ───────────────────────────────────────────────────────────────

async def get_user_memory(session: AsyncSession, user_id: str) -> list[UserMemory]:
    result = await session.execute(
        select(UserMemory).where(UserMemory.user_id == user_id)
    )
    return list(result.scalars().all())


async def upsert_user_memory(session: AsyncSession, user_id: str, memory_type: str, content: dict) -> None:
    result = await session.execute(
        select(UserMemory)
        .where(UserMemory.user_id == user_id, UserMemory.memory_type == memory_type)
    )
    obj = result.scalar_one_or_none()
    if obj:
        obj.content = content
        obj.updated_at = datetime.now(timezone.utc)
    else:
        session.add(UserMemory(
            id=str(uuid.uuid4()),
            user_id=user_id,
            memory_type=memory_type,
            content=content,
        ))
    await session.commit()
