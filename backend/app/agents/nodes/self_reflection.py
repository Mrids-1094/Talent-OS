"""Self Reflection — Reflexion evaluator node, MAX 3 retries."""
import json
import logging
from typing import Literal

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage

from app.agents.state import EmployeeState
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

REFLECTION_PASS_THRESHOLD = 0.75
MAX_REFLECTION_ATTEMPTS = 3

_REFLECTION_PROMPT = """You are a critical evaluator reviewing a career development plan.

Career Plan:
{plan}

Employee's original request:
{request}

Evaluate the plan on these dimensions (0.0 to 1.0 each):
1. **Specificity**: Are goals SMART (specific, measurable, achievable, relevant, time-bound)?
2. **Actionability**: Are the action items concrete and doable?
3. **Alignment**: Does the plan match the employee's stated goals?
4. **Completeness**: Does it cover skills gap, timeline, resources?
5. **Realism**: Is the plan achievable given the timeline?

Respond in JSON ONLY:
{{
  "overall_score": 0.82,
  "passed": true,
  "dimensions": {{
    "specificity": 0.85,
    "actionability": 0.80,
    "alignment": 0.90,
    "completeness": 0.75,
    "realism": 0.80
  }},
  "critique": "Detailed feedback on what needs improvement if score < 0.75",
  "strengths": ["what is good about the plan"]
}}"""


def reflection_route(state: EmployeeState) -> Literal["END", "career_dev"]:
    """Conditional edge after self-reflection."""
    attempts = state.get("reflection_attempts", 0)
    passed = state.get("reflection_passed", False)

    if passed:
        return "END"
    if attempts >= MAX_REFLECTION_ATTEMPTS:
        logger.warning("Max reflection attempts reached (%d), accepting plan as-is", attempts)
        return "END"
    return "career_dev"


async def self_reflection_node(state: EmployeeState) -> dict:
    """Evaluate career plan quality using Reflexion pattern."""
    plan = state.get("career_plan", {})
    messages = state.get("messages", [])
    request = messages[-1].content if messages else ""
    attempts = state.get("reflection_attempts", 0)

    if not plan:
        return {
            "reflection_passed": False,
            "reflection_attempts": attempts + 1,
            "current_node": "self_reflection",
        }

    llm = ChatAnthropic(
        model="claude-sonnet-4-6",
        api_key=settings.anthropic_api_key,
        temperature=0,
        max_tokens=600,
    )

    prompt = _REFLECTION_PROMPT.format(
        plan=json.dumps(plan, indent=2)[:2500],
        request=request[:500],
    )

    try:
        response = await llm.ainvoke([HumanMessage(content=prompt)])
        result = json.loads(response.content)
        score = float(result.get("overall_score", 0.0))
        passed = score >= REFLECTION_PASS_THRESHOLD
        critique = result.get("critique", "")
    except Exception as e:
        logger.error("Self-reflection eval failed: %s", e)
        score = 0.5
        passed = attempts >= MAX_REFLECTION_ATTEMPTS  # force pass on eval error
        critique = ""

    logger.info("Self-reflection: score=%.2f passed=%s attempt=%d/%d",
                score, passed, attempts + 1, MAX_REFLECTION_ATTEMPTS)

    # Update reflection_count in DB
    if state.get("career_plan_id"):
        try:
            from sqlalchemy import update
            from app.db.connection import AsyncSessionLocal
            from app.db.models import CareerPlan
            async with AsyncSessionLocal() as session:
                await session.execute(
                    update(CareerPlan)
                    .where(CareerPlan.id == state["career_plan_id"])
                    .values(reflection_count=attempts + 1)
                )
                await session.commit()
        except Exception:
            pass

    return {
        "reflection_score": score,
        "reflection_critique": critique,
        "reflection_passed": passed,
        "reflection_attempts": attempts + 1,
        "current_node": "self_reflection",
    }
