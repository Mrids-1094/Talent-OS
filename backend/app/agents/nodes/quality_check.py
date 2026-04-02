"""Quality Check — eval JD vs taxonomy, CONDITIONAL OUT (pass ≥0.80, fail <0.80)."""
import json
import logging
from typing import Literal

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage

from app.agents.state import RecruiterState
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

PASS_THRESHOLD = 0.80

_QUALITY_PROMPT = """Evaluate this job description against quality criteria. Score from 0.0 to 1.0.

Job Description:
{jd}

Taxonomy:
{taxonomy}

Evaluate on:
1. Skill specificity (are required skills clearly defined?)
2. Experience clarity (is the experience requirement clear?)
3. Taxonomy alignment (does the JD match the taxonomy?)
4. Completeness (does it have all sections?)
5. Actionability (can a recruiter use this to find candidates?)

Respond in JSON ONLY:
{{
  "score": 0.85,
  "passed": true,
  "breakdown": {{
    "skill_specificity": 0.9,
    "experience_clarity": 0.8,
    "taxonomy_alignment": 0.85,
    "completeness": 0.9,
    "actionability": 0.8
  }},
  "feedback": "Brief feedback on what could be improved."
}}"""


def quality_check_route(state: RecruiterState) -> Literal["talent_search", "jd_generator"]:
    """Conditional edge: route based on JD quality score."""
    score = state.get("jd_score", 0.0)
    retry_count = state.get("jd_retry_count", 0)

    # Force pass after 3 retries to avoid infinite loop
    if retry_count >= 3:
        logger.warning("Max JD retries reached, forcing pass")
        return "talent_search"

    return "talent_search" if score >= PASS_THRESHOLD else "jd_generator"


async def quality_check_node(state: RecruiterState) -> dict:
    """Evaluate JD quality against taxonomy using Claude Sonnet."""
    jd = state.get("job_description", "")
    taxonomy = state.get("taxonomy", {})

    if not jd:
        return {"jd_score": 0.0, "current_node": "quality_check"}

    llm = ChatAnthropic(
        model="claude-sonnet-4-6",
        api_key=settings.anthropic_api_key,
        temperature=0,
        max_tokens=500,
    )

    prompt = _QUALITY_PROMPT.format(
        jd=jd[:3000],
        taxonomy=json.dumps(taxonomy, indent=2)[:500],
    )

    try:
        response = await llm.ainvoke([HumanMessage(content=prompt)])
        result = json.loads(response.content)
        score = float(result.get("score", 0.0))
        logger.info("Quality check score: %.2f (passed=%s)", score, result.get("passed"))
    except Exception as e:
        logger.error("Quality check failed: %s", e)
        score = 0.5  # Default neutral score

    return {
        "jd_score": score,
        "current_node": "quality_check",
    }
