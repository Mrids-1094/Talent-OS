"""Error Recovery Zone — handles LLM, Search, Tool, and Quality Gate failures."""
import logging
from typing import Literal

from app.agents.state import GlobalState

logger = logging.getLogger(__name__)


def classify_error(state: GlobalState) -> Literal["llm_failure", "search_failure", "tool_failure", "quality_gate"]:
    """Classify the error type to route to correct handler."""
    error = state.get("last_error", "")
    if not error:
        return "quality_gate"
    if any(k in error.lower() for k in ["ratelimit", "overloaded", "model", "anthropic", "openai"]):
        return "llm_failure"
    if any(k in error.lower() for k in ["search", "vector", "embedding", "pgvector"]):
        return "search_failure"
    return "tool_failure"


async def llm_failure_node(state: GlobalState) -> dict:
    """Handle LLM failures: retry + fallback to haiku model."""
    error_count = state.get("error_count", 0)
    logger.warning("LLM failure handler (attempt %d): %s", error_count, state.get("last_error"))

    if error_count >= 3:
        logger.error("LLM failure: max retries exceeded, escalating to quality gate")
        return {
            "error_count": error_count + 1,
            "last_error": "LLM failure after 3 retries",
            "current_node": "llm_failure",
        }

    # Fallback model is handled in individual nodes via tenacity retry
    # This node just resets the counter for retry
    return {
        "error_count": error_count + 1,
        "current_node": "llm_failure",
    }


async def search_failure_node(state: GlobalState) -> dict:
    """Handle search failures: broaden query and retry."""
    logger.warning("Search failure handler: %s", state.get("last_error"))
    # Mark for broadened search on retry (handled by talent_search_node checking error_count)
    return {
        "error_count": state.get("error_count", 0) + 1,
        "current_node": "search_failure",
    }


async def tool_failure_node(state: GlobalState) -> dict:
    """Handle tool failures: skip + partial result."""
    logger.warning("Tool failure handler: %s", state.get("last_error"))
    return {
        "error_count": state.get("error_count", 0) + 1,
        "current_node": "tool_failure",
    }


async def quality_gate_node(state: GlobalState) -> dict:
    """Quality gate: escalate to human when automated recovery fails."""
    logger.error("Quality gate triggered: escalating to human. Error: %s", state.get("last_error"))
    # This triggers a HITL via the session status update in the API layer
    return {
        "error_count": state.get("error_count", 0) + 1,
        "current_node": "quality_gate",
    }
