"""Bi-encoder + Cross-encoder talent search pipeline."""
import logging
from typing import Optional

from sentence_transformers import CrossEncoder

from app.agents.tools.embedding_tools import embed_text
from app.db.connection import AsyncSessionLocal
from app.db.vector_store import hybrid_candidate_search

logger = logging.getLogger(__name__)

# Cross-encoder model (loaded once at module import)
_CROSS_ENCODER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
_cross_encoder: Optional[CrossEncoder] = None


def _get_cross_encoder() -> CrossEncoder:
    global _cross_encoder
    if _cross_encoder is None:
        logger.info("Loading cross-encoder model: %s", _CROSS_ENCODER_MODEL)
        _cross_encoder = CrossEncoder(_CROSS_ENCODER_MODEL)
    return _cross_encoder


async def search_candidates(
    query: str,
    keywords: Optional[str] = None,
    top_k_biencoder: int = 50,
    top_k_final: int = 10,
) -> list[dict]:
    """
    Two-stage retrieval:
    1. Bi-encoder (pgvector cosine similarity) → top_k_biencoder candidates
    2. Cross-encoder reranking → top_k_final results
    """
    # Stage 1: Bi-encoder
    query_embedding = await embed_text(query)

    async with AsyncSessionLocal() as session:
        bi_results = await hybrid_candidate_search(
            session,
            query_embedding=query_embedding,
            keywords=keywords,
            limit=top_k_biencoder,
        )

    if not bi_results:
        return []

    # Stage 2: Cross-encoder reranking
    cross_enc = _get_cross_encoder()
    pairs = [(query, r.get("summary") or r.get("resume_text", "") or r["name"]) for r in bi_results]
    scores = cross_enc.predict(pairs)

    for i, r in enumerate(bi_results):
        r["cross_encoder_score"] = float(scores[i])

    # Sort by cross-encoder score descending
    reranked = sorted(bi_results, key=lambda x: x["cross_encoder_score"], reverse=True)
    return reranked[:top_k_final]
