"""Super Agent Router — classifies user intent and persona using GPT-4o-mini."""
import json
import logging
from typing import Literal

from langchain_openai import ChatOpenAI

from app.agents.state import GlobalState
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

_ROUTER_PROMPT = """You are a Talent OS routing agent. Given a user message and their persona,
classify their intent and confirm which persona subgraph should handle this request.

User persona: {persona}
User message: {message}

Respond in JSON:
{{
  "persona": "<recruiter|manager|employee>",
  "intent": "<brief description of what the user wants>",
  "subgraph": "<recruiter_subgraph|manager_subgraph|employee_subgraph>"
}}"""


def route_to_subgraph(state: GlobalState) -> Literal["recruiter_subgraph", "manager_subgraph", "employee_subgraph"]:
    """Conditional edge: route to the correct persona subgraph."""
    persona = state.get("persona", "employee")
    mapping = {
        "recruiter": "recruiter_subgraph",
        "manager": "manager_subgraph",
        "employee": "employee_subgraph",
    }
    return mapping.get(persona, "employee_subgraph")


async def router_node(state: GlobalState) -> dict:
    """Super Agent Router node — validates persona routing."""
    messages = state.get("messages", [])
    last_message = messages[-1].content if messages else ""

    llm = ChatOpenAI(
        model="gpt-4o-mini",
        api_key=settings.openai_api_key,
        temperature=0,
    )

    prompt = _ROUTER_PROMPT.format(
        persona=state.get("persona", "employee"),
        message=last_message[:1000],
    )

    try:
        response = await llm.ainvoke(prompt)
        result = json.loads(response.content)
        persona = result.get("persona", state.get("persona", "employee"))
        logger.info("Router: persona=%s intent=%s", persona, result.get("intent"))
        return {
            "persona": persona,
            "current_node": "router",
        }
    except Exception as e:
        logger.warning("Router fallback to state persona: %s", e)
        return {"current_node": "router"}
