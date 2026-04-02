"""Personalization node — loads long-term memory from DB (External DB Fetch)."""
import logging

from app.agents.state import GlobalState
from app.agents.tools.db_tools import fetch_user_memory

logger = logging.getLogger(__name__)


async def personalization_node(state: GlobalState) -> dict:
    """Load user long-term memory and preferences from database."""
    user_id = state.get("user_id", "")
    if not user_id:
        logger.warning("personalization_node: no user_id in state")
        return {"personalization": {}, "current_node": "personalization"}

    memory = await fetch_user_memory(user_id)
    logger.info("Loaded %d memory entries for user %s", len(memory), user_id)

    return {
        "personalization": memory,
        "current_node": "personalization",
    }
