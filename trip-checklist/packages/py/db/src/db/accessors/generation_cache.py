"""Reads and writes the ``generation_cache`` table."""

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from db.models.generation_cache import GenerationCache


async def get_by_key(session: AsyncSession, location_key: str) -> GenerationCache | None:
    result = await session.exec(
        select(GenerationCache).where(GenerationCache.location_key == location_key)
    )
    return result.first()


async def put(session: AsyncSession, location_key: str, items_json: str) -> None:
    existing = await get_by_key(session, location_key)
    if existing is not None:
        existing.items_json = items_json
    else:
        session.add(GenerationCache(location_key=location_key, items_json=items_json))
    await session.commit()
