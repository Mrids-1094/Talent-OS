from typing import Literal, Optional
from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None
    persona: Literal["recruiter", "manager", "employee"] = "employee"


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: Optional[str]
    persona: str
    is_active: bool

    model_config = {"from_attributes": True}


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
