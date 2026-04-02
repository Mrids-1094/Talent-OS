"""Profile Comparator — fan-in RAG comparison using claude-sonnet-4-6."""
import logging

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage

from app.agents.state import RecruiterState
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

_COMPARE_PROMPT = """You are a senior recruiter conducting a detailed candidate comparison.

Job Description:
{jd}

Job Requirements Taxonomy:
{taxonomy}

Candidates (ranked by AI similarity score):
{profiles}

Provide a structured comparison report:

## Executive Summary
Brief overview of the candidate pool quality.

## Candidate Comparison Table
| Criterion | {name1} | {name2} | {name3} |
|-----------|---------|---------|---------|
| Technical Skills Match | | | |
| Experience Relevance | | | |
| Education | | | |
| Cultural Fit Indicators | | | |
| Overall Score | /10 | /10 | /10 |

## Top Recommendation
Who should be interviewed first and why.

## Red Flags (if any)
Any concerns about the candidates.

## Interview Questions
5 tailored questions for the top candidate."""


async def profile_comparator_node(state: RecruiterState) -> dict:
    """RAG-based comparison of top-3 fetched profiles."""
    profiles = state.get("fetched_profiles", [])
    jd = state.get("job_description", "")
    taxonomy = state.get("taxonomy", {})

    if not profiles:
        logger.warning("No profiles to compare")
        return {
            "comparison_report": "No candidates found matching the criteria.",
            "recommended_candidates": [],
            "current_node": "compare_profiles",
        }

    # Sort by rank
    sorted_profiles = sorted(profiles, key=lambda p: p.get("rank", 99))

    # Build profile summaries
    profile_texts = []
    names = ["N/A", "N/A", "N/A"]
    for i, p in enumerate(sorted_profiles[:3]):
        name = p.get("name", f"Candidate {i+1}")
        names[i] = name
        profile_texts.append(
            f"**Rank #{p.get('rank', i+1)}: {name}**\n"
            f"- Experience: {p.get('years_experience', '?')} years\n"
            f"- Summary: {(p.get('summary') or '')[:500]}\n"
            f"- Score: {p.get('cross_encoder_score', p.get('score', 'N/A'))}"
        )

    llm = ChatAnthropic(
        model="claude-sonnet-4-6",
        api_key=settings.anthropic_api_key,
        temperature=0.2,
        max_tokens=2500,
    )

    import json
    prompt = _COMPARE_PROMPT.format(
        jd=jd[:1500],
        taxonomy=json.dumps(taxonomy)[:400],
        profiles="\n\n".join(profile_texts),
        name1=names[0],
        name2=names[1],
        name3=names[2],
    )

    response = await llm.ainvoke([HumanMessage(content=prompt)])
    report = response.content

    recommended = [{"id": p.get("id"), "name": p.get("name"), "rank": p.get("rank")} for p in sorted_profiles[:3]]
    logger.info("Profile comparison complete, report length=%d", len(report))

    return {
        "comparison_report": report,
        "recommended_candidates": recommended,
        "current_node": "compare_profiles",
    }
