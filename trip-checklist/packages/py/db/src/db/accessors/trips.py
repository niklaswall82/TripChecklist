"""Reads and writes the ``trips`` table."""

import uuid

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from db.models.trips import Trip


async def create_trip(session: AsyncSession, trip: Trip) -> Trip:
    session.add(trip)
    await session.commit()
    await session.refresh(trip)
    return trip


async def list_trips(session: AsyncSession) -> list[Trip]:
    result = await session.exec(select(Trip).order_by(Trip.created_at.desc()))
    return list(result)


async def get_trip(session: AsyncSession, trip_id: uuid.UUID) -> Trip | None:
    return await session.get(Trip, trip_id)


async def delete_trip(session: AsyncSession, trip: Trip) -> None:
    await session.delete(trip)
    await session.commit()
