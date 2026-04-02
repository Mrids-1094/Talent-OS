from typing import Optional
from pydantic import BaseModel


class CandidateCreate(BaseModel):
    name: str
    email: Optional[str] = None
    resume_text: Optional[str] = None
    summary: Optional[str] = None
    years_experience: int = 0
    metadata: Optional[dict] = None


class CandidateResponse(BaseModel):
    id: str
    name: str
    email: Optional[str]
    summary: Optional[str]
    years_experience: int

    model_config = {"from_attributes": True}
