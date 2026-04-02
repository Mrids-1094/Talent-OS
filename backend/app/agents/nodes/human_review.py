"""Human Review — HITL interrupt_before pause point (Recruiter subgraph)."""
import logging

from langgraph.types import interrupt

from app.agents.state import RecruiterState

logger = logging.getLogger(__name__)


async def human_review_node(state: RecruiterState) -> dict:
    """
    HITL pause point for recruiter human review.
    Interrupts graph execution and waits for human decision.
    The graph is resumed via POST /v1/agents/{thread_id}/resume.
    """
    comparison_report = state.get("comparison_report", "")
    recommended = state.get("recommended_candidates", [])

    logger.info("Human review pause: %d candidates recommended", len(recommended))

    # interrupt() suspends execution and persists state via PostgresSaver.
    # The value passed becomes the interrupt payload visible to the frontend.
    decision = interrupt({
        "node": "human_review",
        "prompt": "Please review the candidate comparison report and approve or reject the recommendations.",
        "comparison_report": comparison_report[:3000],
        "recommended_candidates": recommended,
    })

    # Execution resumes here after human provides decision
    logger.info("Human review resumed with decision: %s", decision)

    return {
        "hitl_decision": decision.get("decision", "approved"),
        "hitl_feedback": decision.get("feedback", ""),
        "current_node": "human_review",
    }
