"""Manager Approval — HITL interrupt_before pause point (Manager subgraph)."""
import logging

from langgraph.types import interrupt

from app.agents.state import ManagerState

logger = logging.getLogger(__name__)


async def manager_approval_node(state: ManagerState) -> dict:
    """
    HITL pause point for manager approval of learning path + succession plan.
    """
    learning_path = state.get("learning_path", {})
    succession_candidates = state.get("succession_candidates", [])

    logger.info("Manager approval pause: lp_id=%s, succession_candidates=%d",
                state.get("learning_path_id"), len(succession_candidates))

    decision = interrupt({
        "node": "manager_approval",
        "prompt": "Please review the learning path and succession plan before finalizing.",
        "learning_path": learning_path,
        "succession_candidates": succession_candidates[:3],
    })

    logger.info("Manager approval resumed: decision=%s", decision)

    return {
        "manager_decision": decision.get("decision", "approved"),
        "manager_feedback": decision.get("feedback", ""),
        "current_node": "manager_approval",
    }
