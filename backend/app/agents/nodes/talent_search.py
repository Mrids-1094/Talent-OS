"""Talent Search — Agent 2, BI-ENCODER + CROSS-ENC subgraph node."""
import logging

from app.agents.state import RecruiterState
from app.agents.tools.search_tools import search_candidates

logger = logging.getLogger(__name__)


async def talent_search_node(state: RecruiterState) -> dict:
    """
    Two-stage candidate retrieval:
    1. Bi-encoder pgvector similarity → top-50
    2. Cross-encoder reranking → top-10
    """
    jd = state.get("job_description", "")
    taxonomy = state.get("taxonomy", {})

    # Build search query from JD + taxonomy keywords
    keywords = " ".join(taxonomy.get("required_skills", [])[:10])
    query = f"{jd[:1000]} Required skills: {keywords}"

    logger.info("Talent search: query_len=%d keywords=%s", len(query), keywords[:100])

    results = await search_candidates(
        query=query,
        keywords=keywords or None,
        top_k_biencoder=50,
        top_k_final=10,
    )

    candidate_ids = [r["id"] for r in results]
    reranked_ids = candidate_ids  # already reranked by cross-encoder

    logger.info("Talent search: found %d candidates after reranking", len(results))

    return {
        "search_query": query[:500],
        "candidate_ids": candidate_ids,
        "reranked_ids": reranked_ids,
        "current_node": "talent_search",
    }
