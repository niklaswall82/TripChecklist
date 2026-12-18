"""Helpers shared by the trip checklist routes."""

import uuid
from datetime import datetime

from db.accessors import trips as trips_accessor
from db.accessors import trip_items
from db.engine import get_session_maker
from db.models.trip_items import TripItem
from fastapi import HTTPException
from sqlmodel.ext.asyncio.session import AsyncSession

from api.routers.api.v1.trips.schemas import ItemOut, TripDetail, TripSummary


def db_session() -> AsyncSession:
    return get_session_maker()()


def item_out(item: TripItem) -> ItemOut:
    return ItemOut(
        id=item.id,
        name=item.name,
        description=item.description,
        tag=item.tag,
        latitude=item.latitude,
        longitude=item.longitude,
        checked_off=item.checked_off,
        verified=item.verified,
        visited_at=item.visited_at,
        score=item.score,
    )


def trip_summary(trip_id: uuid.UUID, location: str, name: str | None, created_at: datetime, items: list[TripItem]) -> TripSummary:
    return TripSummary(
        id=trip_id,
        location=location,
        name=name,
        created_at=created_at,
        item_count=len(items),
        done_count=sum(1 for item in items if item.checked_off),
    )


def trip_detail(trip, items: list[TripItem]) -> TripDetail:
    return TripDetail(
        id=trip.id,
        location=trip.location,
        name=trip.name,
        created_at=trip.created_at,
        items=[item_out(item) for item in items],
    )


async def trip_or_404(db: AsyncSession, trip_id: uuid.UUID):
    trip = await trips_accessor.get_trip(db, trip_id)
    if trip is None:
        raise HTTPException(status_code=404, detail={"message": "No such trip."})
    return trip


async def item_or_404(db: AsyncSession, trip_id: uuid.UUID, item_id: uuid.UUID) -> TripItem:
    item = await trip_items.get_item(db, trip_id, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail={"message": "No such item on this trip."})
    return item
