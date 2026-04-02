"""Database lookup tools for agents."""
from app.db.connection import AsyncSessionLocal
from app.db.crud import get_candidate, get_user_memory


async def fetch_candidate_profile(candidate_id: str) -> dict:
    """Fetch full candidate profile by ID."""
    async with AsyncSessionLocal() as session:
        candidate = await get_candidate(session, candidate_id)
        if not candidate:
            return {}
        return {
            "id": candidate.id,
            "name": candidate.name,
            "email": candidate.email,
            "summary": candidate.summary,
            "years_experience": candidate.years_experience,
            "resume_text": candidate.resume_text,
            "metadata": candidate.metadata_,
        }


async def fetch_user_memory(user_id: str) -> dict:
    """Fetch all memory entries for a user and return as dict keyed by memory_type."""
    async with AsyncSessionLocal() as session:
        memories = await get_user_memory(session, user_id)
        return {m.memory_type: m.content for m in memories}
