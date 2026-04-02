"""Candidate CRUD + search routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.tools.embedding_tools import embed_text
from app.db.connection import get_db
from app.db.crud import create_candidate, get_candidate, list_candidates
from app.db.models import Candidate, User
from app.db.vector_store import hybrid_candidate_search
from app.middleware.auth import get_current_user
from app.schemas.candidates import CandidateCreate, CandidateResponse

router = APIRouter(prefix="/candidates", tags=["candidates"])


@router.get("/", response_model=list[CandidateResponse])
async def get_candidates(
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    candidates = await list_candidates(db, limit=limit, offset=offset)
    return [CandidateResponse.model_validate(c) for c in candidates]


@router.post("/", response_model=CandidateResponse, status_code=201)
async def create_candidate_endpoint(
    body: CandidateCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    candidate = await create_candidate(
        db,
        name=body.name,
        email=body.email,
        resume_text=body.resume_text,
        summary=body.summary,
        years_experience=body.years_experience,
        metadata_=body.metadata or {},
    )
    return CandidateResponse.model_validate(candidate)


@router.get("/search")
async def search_candidates_endpoint(
    q: str,
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Hybrid vector + keyword candidate search."""
    embedding = await embed_text(q)
    results = await hybrid_candidate_search(db, query_embedding=embedding, keywords=q, limit=limit)
    return {"results": results, "total": len(results)}


@router.get("/{candidate_id}", response_model=CandidateResponse)
async def get_candidate_endpoint(
    candidate_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    candidate = await get_candidate(db, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return CandidateResponse.model_validate(candidate)


@router.post("/{candidate_id}/embed", status_code=202)
async def embed_candidate(
    candidate_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Trigger embedding generation for a candidate."""
    from sqlalchemy import update
    candidate = await get_candidate(db, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    text = f"{candidate.name}\n{candidate.summary or ''}\n{candidate.resume_text or ''}"
    embedding = await embed_text(text)
    await db.execute(update(Candidate).where(Candidate.id == candidate_id).values(embedding=embedding))
    await db.commit()

    return {"candidate_id": candidate_id, "status": "embedded"}
