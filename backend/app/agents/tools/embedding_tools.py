"""OpenAI embedding helpers using text-embedding-3-small."""
import asyncio
from functools import lru_cache
from typing import Union

from openai import AsyncOpenAI

from app.config import get_settings

settings = get_settings()


@lru_cache
def _get_client() -> AsyncOpenAI:
    return AsyncOpenAI(api_key=settings.openai_api_key)


async def embed_text(text: str) -> list[float]:
    """Embed a single text string (bi-encoder)."""
    client = _get_client()
    response = await client.embeddings.create(
        input=text[:8191],  # token limit
        model="text-embedding-3-small",
    )
    return response.data[0].embedding


async def embed_batch(texts: list[str]) -> list[list[float]]:
    """Embed multiple texts in one API call."""
    client = _get_client()
    # Truncate each text to 8191 chars
    truncated = [t[:8191] for t in texts]
    response = await client.embeddings.create(
        input=truncated,
        model="text-embedding-3-small",
    )
    return [item.embedding for item in sorted(response.data, key=lambda x: x.index)]
