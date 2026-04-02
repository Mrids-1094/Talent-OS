from typing import Literal, Optional
from pydantic import BaseModel


class JobCreate(BaseModel):
    title: str
    description: str
    requirements: Optional[str] = None
    taxonomy: Optional[dict] = None


class JobUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    requirements: Optional[str] = None
    status: Optional[Literal["draft", "active", "closed"]] = None


class JobResponse(BaseModel):
    id: str
    title: str
    description: str
    requirements: Optional[str]
    taxonomy: Optional[dict]
    quality_score: Optional[float]
    status: str
    created_by: Optional[str]

    model_config = {"from_attributes": True}
