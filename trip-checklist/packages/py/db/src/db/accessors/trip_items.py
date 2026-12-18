"""Reads and writes the ``trip_items`` table."""

import uuid
from datetime import datetime, timezone

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from db.models.trip_items import TripItem


async def add_item(session: AsyncSession, item: TripItem) -> TripItem:
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return item


async def list_items(session: AsyncSession, trip_id: uuid.UUID) -> list[TripItem]:
    result = await session.exec(select(TripItem).where(TripItem.trip_id == trip_id).order_by(TripItem.tag, TripItem.name))
    return list(result)


async def get_item(session: AsyncSession, trip_id: uuid.UUID, item_id: uuid.UUID) -> TripItem | None:
    item = await session.get(TripItem, item_id)
    if item is None or item.trip_id != trip_id:
        return None
    return item


async def delete_item(session: AsyncSession, item: TripItem) -> None:
    await session.delete(item)
    await session.commit()


def touch(item: TripItem) -> TripItem:
    item.updated_at = datetime.now(timezone.utc)
    return item
