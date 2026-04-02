"""Succession Plan — Manager advanced node using claude-opus-4-6."""
import json
import logging
import uuid

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage

from app.agents.state import ManagerState
from app.config import get_settings
from app.db.connection import AsyncSessionLocal
from app.db.models import SuccessionPlan

logger = logging.getLogger(__name__)
settings = get_settings()

_SUCCESSION_PROMPT = """You are a strategic HR consultant specializing in succession planning.

Manager's request: {request}
Role to plan succession for: {role}
Current team context: {context}
Historical patterns (personalization): {personalization}

Create a comprehensive succession plan:

{{
  "role": "Role Title",
  "urgency": "low|medium|high|critical",
  "timeline_months": 12,
  "candidates": [
    {{
      "rank": 1,
      "name": "Candidate Name",
      "current_role": "...",
      "readiness": "ready_now|1_year|2_years",
      "readiness_score": 0.85,
      "strengths": ["strength1", "strength2"],
      "development_areas": ["area1"],
      "recommended_actions": ["action1", "action2"]
    }}
  ],
  "risk_assessment": {{
    "departure_risk": "low|medium|high",
    "bench_strength": "weak|adequate|strong",
    "key_risks": ["risk1"]
  }},
  "immediate_actions": ["action1", "action2"],
  "long_term_strategy": "narrative description"
}}"""


async def succession_plan_node(state: ManagerState) -> dict:
    """Generate succession plan using Claude Opus (advanced reasoning)."""
    messages = state.get("messages", [])
    last_message = messages[-1].content if messages else ""
    personalization = state.get("personalization", {})
    target_role = state.get("target_role", "Leadership Role")

    llm = ChatAnthropic(
        model="claude-opus-4-6",
        api_key=settings.anthropic_api_key,
        temperature=0.3,
        max_tokens=4000,
    )

    prompt = _SUCCESSION_PROMPT.format(
        request=last_message[:2000],
        role=target_role,
        context="Team context from manager session",
        personalization=str(personalization.get("history", {}))[:300],
    )

    response = await llm.ainvoke([HumanMessage(content=prompt)])

    try:
        text = response.content
        if "```json" in text:
            start = text.index("```json") + 7
            end = text.index("```", start)
            plan_data = json.loads(text[start:end].strip())
        else:
            plan_data = json.loads(text)
    except Exception:
        plan_data = {"raw": response.content, "role": target_role}

    candidates = plan_data.get("candidates", [])

    # Persist to DB
    async with AsyncSessionLocal() as session:
        sp = SuccessionPlan(
            id=str(uuid.uuid4()),
            manager_id=state.get("user_id"),
            role=target_role,
            candidates=candidates,
            approved=False,
        )
        session.add(sp)
        await session.commit()
        sp_id = sp.id

    logger.info("Succession plan generated, id=%s, candidates=%d", sp_id, len(candidates))

    return {
        "succession_candidates": candidates,
        "succession_plan_id": sp_id,
        "current_node": "succession_plan",
    }
