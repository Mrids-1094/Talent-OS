from typing import Any, Literal, Optional
from pydantic import BaseModel


class AgentInvokeRequest(BaseModel):
    persona: Literal["recruiter", "manager", "employee"]
    message: str
    target_employee_id: Optional[str] = None
    target_role: Optional[str] = None


class AgentInvokeResponse(BaseModel):
    thread_id: str
    session_id: str
    status: str


class AgentStatusResponse(BaseModel):
    thread_id: str
    status: str
    current_node: Optional[str] = None
    interrupted: bool = False
    interrupt_payload: Optional[dict] = None
    pending_hitl_id: Optional[str] = None


class AgentResumeRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    feedback: Optional[str] = ""


class AgentResumeResponse(BaseModel):
    thread_id: str
    status: str
    message: str
