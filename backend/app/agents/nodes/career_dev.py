"""Career & Dev — Agent 4, Reflexion pattern using claude-sonnet-4-6."""
import json
import logging
import uuid

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage

from app.agents.state import EmployeeState
from app.config import get_settings
from app.db.connection import AsyncSessionLocal
from app.db.models import CareerPlan

logger = logging.getLogger(__name__)
settings = get_settings()

_CAREER_PROMPT = """You are a career development coach. Create a personalized career development plan.

Employee's request: {request}
Personalization context: {context}
Previous reflection critique (if any): {critique}

Generate a comprehensive career development plan:
{{
  "current_role": "Current position",
  "target_role": "Desired position in 2-3 years",
  "goals": [
    {{
      "goal": "Specific career goal",
      "timeline": "6 months|1 year|2 years",
      "metric": "How success is measured",
      "priority": "high|medium|low"
    }}
  ],
  "skills_gap": [
    {{
      "skill": "Skill to develop",
      "current_level": "beginner|intermediate",
      "target_level": "intermediate|advanced",
      "resources": ["resource1", "resource2"]
    }}
  ],
  "roadmap": {{
    "30_days": ["action1", "action2"],
    "90_days": ["milestone1"],
    "6_months": ["milestone2"],
    "1_year": ["milestone3"]
  }},
  "mentorship_recommendations": ["recommendation1"],
  "risk_mitigation": "How to handle setbacks"
}}"""


async def career_dev_node(state: EmployeeState) -> dict:
    """Generate career development plan using Claude Sonnet (Reflexion pattern)."""
    messages = state.get("messages", [])
    last_message = messages[-1].content if messages else ""
    personalization = state.get("personalization", {})
    critique = state.get("reflection_critique", "")

    llm = ChatAnthropic(
        model="claude-sonnet-4-6",
        api_key=settings.anthropic_api_key,
        temperature=0.4,
        max_tokens=3000,
    )

    prompt = _CAREER_PROMPT.format(
        request=last_message[:2000],
        context=str(personalization.get("preferences", {}))[:300],
        critique=critique[:500] if critique else "No previous critique.",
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
        plan_data = {"raw": response.content, "current_role": "Current Role"}

    # Persist or update career plan
    async with AsyncSessionLocal() as session:
        if state.get("career_plan_id"):
            from sqlalchemy import update
            await session.execute(
                update(CareerPlan)
                .where(CareerPlan.id == state["career_plan_id"])
                .values(goals=plan_data.get("goals", []), roadmap=plan_data.get("roadmap", {}))
            )
            await session.commit()
            plan_id = state["career_plan_id"]
        else:
            cp = CareerPlan(
                id=str(uuid.uuid4()),
                employee_id=state.get("user_id"),
                goals=plan_data.get("goals", []),
                roadmap=plan_data.get("roadmap", {}),
                reflection_count=0,
            )
            session.add(cp)
            await session.commit()
            plan_id = cp.id

    logger.info("Career plan generated/updated, id=%s, attempt=%d",
                plan_id, state.get("reflection_attempts", 0))

    return {
        "career_plan": plan_data,
        "career_plan_id": plan_id,
        "current_node": "career_dev",
    }
