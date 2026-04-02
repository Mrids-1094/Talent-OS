"""Checkpoint node — state pruning after HITL approval (SELECTIVE-PRUNED)."""
import logging

from app.agents.state import GlobalState

logger = logging.getLogger(__name__)

# Keys to keep in pruned state (discard large intermediate data)
_KEEP_KEYS = {
    "user_id", "thread_id", "persona", "personalization",
    "current_node", "error_count",
    # Recruiter outputs
    "job_id", "jd_score", "recommended_candidates", "hitl_decision", "hitl_feedback",
    # Manager outputs
    "learning_path_id", "succession_plan_id", "manager_decision",
    # Employee outputs
    "career_plan_id", "reflection_passed", "reflection_score",
}

_PRUNE_KEYS = {
    # Large intermediate data that was already persisted to DB
    "job_description", "comparison_report", "fetched_profiles",
    "candidate_ids", "reranked_ids", "search_query", "taxonomy",
    "learning_path", "succession_candidates",
    "career_plan", "reflection_critique",
}


async def checkpoint_node(state: GlobalState) -> dict:
    """Prune large intermediate state keys after successful HITL approval."""
    pruned = {k: None for k in _PRUNE_KEYS if k in state}
    pruned["current_node"] = "checkpoint"

    pruned_count = sum(1 for v in pruned.values() if v is None)
    logger.info("Checkpoint: pruned %d state keys", pruned_count)

    return pruned
