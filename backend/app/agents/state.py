"""LangGraph state definitions for all persona subgraphs."""
from typing import Annotated, Any, Literal, Optional
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


class GlobalState(TypedDict):
    """Shared state across the main graph and all subgraphs."""
    messages: Annotated[list, add_messages]
    user_id: str
    thread_id: str
    persona: Literal["recruiter", "manager", "employee"]
    personalization: dict              # loaded from DB by personalization node
    current_node: str
    error_count: int
    last_error: Optional[str]


class RecruiterState(GlobalState):
    """State specific to the Recruiter persona subgraph."""
    # JD Generator
    job_description: Optional[str]
    job_id: Optional[str]              # persisted Job.id
    jd_score: Optional[float]          # quality check score (0-1)
    jd_retry_count: int                # how many times JD was regenerated
    taxonomy: Optional[dict]           # structured skill taxonomy for quality check

    # Talent Search
    search_query: Optional[str]
    candidate_ids: list[str]           # bi-encoder top-50 ranked ids
    reranked_ids: list[str]            # cross-encoder top-10

    # Fan-out profiles
    fetched_profiles: list[dict]       # [{id, name, summary, score, rank}]

    # Profile comparison (RAG)
    comparison_report: Optional[str]
    recommended_candidates: list[dict]

    # HITL
    hitl_decision: Optional[Literal["approved", "rejected"]]
    hitl_feedback: Optional[str]


class ManagerState(GlobalState):
    """State specific to the Manager persona subgraph."""
    target_employee_id: Optional[str]
    target_role: Optional[str]

    # Learning Path
    learning_path: Optional[dict]
    learning_path_id: Optional[str]

    # Succession Plan
    succession_candidates: list[dict]  # [{candidate_id, rank, score, rationale}]
    succession_plan_id: Optional[str]

    # HITL
    manager_decision: Optional[Literal["approved", "rejected"]]
    manager_feedback: Optional[str]


class EmployeeState(GlobalState):
    """State specific to the Employee persona subgraph."""
    # Career & Dev (Reflexion)
    career_plan: Optional[dict]        # {goals, roadmap, milestones}
    career_plan_id: Optional[str]

    # Self-Reflection evaluator
    reflection_critique: Optional[str]
    reflection_score: Optional[float]  # 0-1; pass threshold = 0.75
    reflection_attempts: int           # max 3
    reflection_passed: bool
