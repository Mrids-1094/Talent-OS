"""pgvector-based similarity search helpers."""
from typing import Optional
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def similarity_search_candidates(
    session: AsyncSession,
    query_embedding: list[float],
    limit: int = 50,
    min_score: float = 0.0,
) -> list[dict]:
    """Cosine similarity search over candidates using pgvector."""
    sql = text("""
        SELECT
            c.id,
            c.name,
            c.email,
            c.summary,
            c.years_experience,
            c.metadata,
            1 - (c.embedding <=> CAST(:embedding AS vector)) AS score
        FROM candidates c
        WHERE c.embedding IS NOT NULL
          AND 1 - (c.embedding <=> CAST(:embedding AS vector)) >= :min_score
        ORDER BY c.embedding <=> CAST(:embedding AS vector)
        LIMIT :limit
    """)
    result = await session.execute(sql, {
        "embedding": str(query_embedding),
        "limit": limit,
        "min_score": min_score,
    })
    return [dict(row._mapping) for row in result]


async def similarity_search_jobs(
    session: AsyncSession,
    query_embedding: list[float],
    limit: int = 20,
) -> list[dict]:
    sql = text("""
        SELECT
            j.id,
            j.title,
            j.description,
            j.quality_score,
            j.status,
            1 - (j.embedding <=> CAST(:embedding AS vector)) AS score
        FROM jobs j
        WHERE j.embedding IS NOT NULL
        ORDER BY j.embedding <=> CAST(:embedding AS vector)
        LIMIT :limit
    """)
    result = await session.execute(sql, {
        "embedding": str(query_embedding),
        "limit": limit,
    })
    return [dict(row._mapping) for row in result]


async def hybrid_candidate_search(
    session: AsyncSession,
    query_embedding: list[float],
    keywords: Optional[str] = None,
    limit: int = 50,
) -> list[dict]:
    """Combines vector similarity with optional full-text search."""
    if keywords:
        sql = text("""
            SELECT
                c.id,
                c.name,
                c.email,
                c.summary,
                c.years_experience,
                c.metadata,
                (
                    0.7 * (1 - (c.embedding <=> CAST(:embedding AS vector)))
                    + 0.3 * ts_rank(to_tsvector('english', COALESCE(c.resume_text, '')),
                                    plainto_tsquery('english', :keywords))
                ) AS score
            FROM candidates c
            WHERE c.embedding IS NOT NULL
              AND (
                  to_tsvector('english', COALESCE(c.resume_text, ''))
                  @@ plainto_tsquery('english', :keywords)
                  OR c.embedding IS NOT NULL
              )
            ORDER BY score DESC
            LIMIT :limit
        """)
        result = await session.execute(sql, {
            "embedding": str(query_embedding),
            "keywords": keywords,
            "limit": limit,
        })
    else:
        return await similarity_search_candidates(session, query_embedding, limit)

    return [dict(row._mapping) for row in result]
