"""Job CRUD routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.tools.embedding_tools import embed_text
from app.db.connection import get_db
from app.db.crud import create_job, get_job, list_jobs, update_job
from app.db.models import User
from app.middleware.auth import get_current_user
from app.schemas.jobs import JobCreate, JobResponse, JobUpdate

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/", response_model=list[JobResponse])
async def get_jobs(
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    jobs = await list_jobs(db, limit=limit, offset=offset)
    return [JobResponse.model_validate(j) for j in jobs]


@router.post("/", response_model=JobResponse, status_code=201)
async def create_job_endpoint(
    body: JobCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    job = await create_job(
        db,
        title=body.title,
        description=body.description,
        requirements=body.requirements,
        taxonomy=body.taxonomy or {},
        created_by=current_user.id,
    )
    return JobResponse.model_validate(job)


@router.get("/{job_id}", response_model=JobResponse)
async def get_job_endpoint(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    job = await get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobResponse.model_validate(job)


@router.patch("/{job_id}", response_model=JobResponse)
async def update_job_endpoint(
    job_id: str,
    body: JobUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    job = await update_job(db, job_id, **body.model_dump(exclude_none=True))
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobResponse.model_validate(job)


@router.post("/{job_id}/embed", status_code=202)
async def embed_job(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Trigger embedding generation for a job."""
    job = await get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    embed_text_content = f"{job.title}\n{job.description or ''}\n{job.requirements or ''}"
    embedding = await embed_text(embed_text_content)
    await update_job(db, job_id, embedding=embedding)

    return {"job_id": job_id, "status": "embedded"}
