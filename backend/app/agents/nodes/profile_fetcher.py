"""Profile Fetcher — parallel fan-out via LangGraph Send API (rank #1/2/3)."""
import logging
from typing import Any

from langgraph.types import Send

from app.agents.state import RecruiterState
from app.agents.tools.db_tools import fetch_candidate_profile

logger = logging.getLogger(__name__)


def fan_out_profiles(state: RecruiterState) -> list[Send]:
    """
    Fan-out edge: emit Send for each of the top-3 reranked candidates.
    LangGraph executes these in parallel.
    """
    reranked = state.get("reranked_ids", [])[:3]
    if not reranked:
        # No candidates found — skip fan-out by returning empty (graph will go to compare)
        return []

    sends = []
    for rank, candidate_id in enumerate(reranked, start=1):
        sends.append(Send("fetch_profile", {
            **state,
            "fetch_candidate_id": candidate_id,
            "fetch_rank": rank,
        }))
    return sends


async def fetch_profile_node(state: dict) -> dict:
    """Single profile fetch node (one per fan-out Send)."""
    candidate_id = state.get("fetch_candidate_id", "")
    rank = state.get("fetch_rank", 0)

    logger.info("Fetching profile rank=%d candidate=%s", rank, candidate_id)
    profile = await fetch_candidate_profile(candidate_id)

    if not profile:
        logger.warning("Profile not found for candidate_id=%s", candidate_id)
        return {"fetched_profiles": []}

    profile["rank"] = rank
    return {"fetched_profiles": [profile]}
