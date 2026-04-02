"""JD Generator — Agent 1, claude-sonnet-4-6 subgraph node."""
import logging
import uuid

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage

from app.agents.state import RecruiterState
from app.config import get_settings
from app.db.connection import AsyncSessionLocal
from app.db.crud import create_job, update_job

logger = logging.getLogger(__name__)
settings = get_settings()

_JD_PROMPT = """You are an expert HR specialist. Generate a comprehensive, structured job description.

User request: {request}
Personalization context: {context}
Previous attempt feedback (if any): {feedback}

Output a complete job description with:
1. Job Title
2. About the Role (2-3 paragraphs)
3. Key Responsibilities (8-10 bullet points)
4. Required Qualifications (skills, experience, education)
5. Nice-to-have Qualifications
6. What We Offer

Also output a JSON taxonomy block at the end:
```taxonomy
{{
  "required_skills": ["skill1", "skill2"],
  "nice_to_have_skills": ["skill3"],
  "experience_years_min": 3,
  "education_level": "bachelor",
  "seniority": "mid|senior|lead",
  "domain": "engineering|product|design|data|hr|finance"
}}
```"""


async def jd_generator_node(state: RecruiterState) -> dict:
    """Generate or regenerate a job description using Claude Sonnet."""
    messages = state.get("messages", [])
    last_message = messages[-1].content if messages else ""
    personalization = state.get("personalization", {})
    retry_count = state.get("jd_retry_count", 0)

    llm = ChatAnthropic(
        model="claude-sonnet-4-6",
        api_key=settings.anthropic_api_key,
        temperature=0.3,
        max_tokens=2000,
    )

    # On retry, include quality feedback
    feedback = ""
    if retry_count > 0:
        score = state.get("jd_score", 0)
        feedback = f"Previous JD scored {score:.2f}/1.0 on quality check. Please improve specificity, skill alignment, and clarity."

    prompt = _JD_PROMPT.format(
        request=last_message[:2000],
        context=str(personalization.get("preferences", {}))[:500],
        feedback=feedback,
    )

    response = await llm.ainvoke([HumanMessage(content=prompt)])
    jd_text = response.content

    # Extract taxonomy if present
    taxonomy = {}
    if "```taxonomy" in jd_text:
        try:
            import json
            tax_start = jd_text.index("```taxonomy") + len("```taxonomy")
            tax_end = jd_text.index("```", tax_start)
            taxonomy = json.loads(jd_text[tax_start:tax_end].strip())
        except Exception:
            pass

    # Persist to DB
    async with AsyncSessionLocal() as session:
        if state.get("job_id"):
            await update_job(session, state["job_id"], description=jd_text, taxonomy=taxonomy)
            job_id = state["job_id"]
        else:
            job = await create_job(
                session,
                title=taxonomy.get("domain", "Open Role").title() + " Role",
                description=jd_text,
                taxonomy=taxonomy,
                created_by=state.get("user_id"),
            )
            job_id = job.id

    logger.info("JD generated (retry=%d), job_id=%s", retry_count, job_id)

    return {
        "job_description": jd_text,
        "job_id": job_id,
        "taxonomy": taxonomy,
        "jd_retry_count": retry_count + 1,
        "current_node": "jd_generator",
    }
