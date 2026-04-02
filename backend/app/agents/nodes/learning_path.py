"""Learning Path — Agent 3, claude-sonnet-4-6 subgraph node."""
import logging
import uuid

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage

from app.agents.state import ManagerState
from app.config import get_settings
from app.db.connection import AsyncSessionLocal
from app.db.models import LearningPath

logger = logging.getLogger(__name__)
settings = get_settings()

_LP_PROMPT = """You are a learning & development specialist. Create a personalized learning path.

Manager's request: {request}
Employee context: {context}
Personalization data: {personalization}

Generate a comprehensive learning path in JSON:
{{
  "title": "Learning Path Title",
  "duration_weeks": 12,
  "modules": [
    {{
      "week": 1,
      "title": "Module Title",
      "objectives": ["obj1", "obj2"],
      "resources": [
        {{"type": "course|book|video|mentoring", "title": "...", "link": "..."}}
      ],
      "milestone": "What success looks like"
    }}
  ],
  "skills_developed": ["skill1", "skill2"],
  "success_metrics": ["metric1", "metric2"],
  "estimated_time_hours": 40
}}"""


async def learning_path_node(state: ManagerState) -> dict:
    """Generate personalized learning path using Claude Sonnet."""
    messages = state.get("messages", [])
    last_message = messages[-1].content if messages else ""
    personalization = state.get("personalization", {})

    llm = ChatAnthropic(
        model="claude-sonnet-4-6",
        api_key=settings.anthropic_api_key,
        temperature=0.4,
        max_tokens=3000,
    )

    prompt = _LP_PROMPT.format(
        request=last_message[:2000],
        context=f"Employee ID: {state.get('target_employee_id', 'N/A')}",
        personalization=str(personalization.get("preferences", {}))[:300],
    )

    import json
    response = await llm.ainvoke([HumanMessage(content=prompt)])

    # Parse JSON from response
    try:
        # Try to extract JSON block
        text = response.content
        if "```json" in text:
            start = text.index("```json") + 7
            end = text.index("```", start)
            lp_data = json.loads(text[start:end].strip())
        else:
            lp_data = json.loads(text)
    except Exception:
        # Fallback: store as raw text
        lp_data = {"raw": response.content, "title": "Personalized Learning Path"}

    # Persist to DB
    async with AsyncSessionLocal() as session:
        lp = LearningPath(
            id=str(uuid.uuid4()),
            employee_id=state.get("target_employee_id") or state.get("user_id"),
            manager_id=state.get("user_id"),
            title=lp_data.get("title", "Learning Path"),
            content=lp_data,
            status="in_progress",
        )
        session.add(lp)
        await session.commit()
        lp_id = lp.id

    logger.info("Learning path generated, id=%s", lp_id)

    return {
        "learning_path": lp_data,
        "learning_path_id": lp_id,
        "current_node": "learning_path",
    }
