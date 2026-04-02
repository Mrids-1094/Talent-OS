"""Audit log routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.connection import get_db
from app.db.crud import get_audit_logs, get_pending_hitl, get_session_by_thread
from app.db.models import User
from app.middleware.auth import get_current_user

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/logs")
async def get_logs(
    thread_id: str,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = await get_session_by_thread(db, thread_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Session not found")

    logs = await get_audit_logs(db, session.id, limit=limit)
    return [
        {
            "id": log.id,
            "node_name": log.node_name,
            "event_type": log.event_type,
            "payload": log.payload,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]


@router.get("/hitl")
async def get_hitl_requests(
    thread_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = await get_session_by_thread(db, thread_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Session not found")

    pending = await get_pending_hitl(db, session.id)
    if not pending:
        return {"pending": None}

    return {
        "pending": {
            "id": pending.id,
            "node_name": pending.node_name,
            "prompt": pending.prompt,
            "payload": pending.payload,
            "created_at": pending.created_at.isoformat() if pending.created_at else None,
        }
    }
