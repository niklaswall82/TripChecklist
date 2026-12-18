"""One trip: its full checklist, or the trip itself removed."""

import uuid

from db.accessors import trips as trips_accessor
from db.accessors import trip_items
from fastapi import APIRouter

from api.routers.api.v1.trips._shared import db_session, trip_detail, trip_or_404
from api.routers.api.v1.trips.schemas import TripDetail as TripDetailOut

router = APIRouter()


@router.get("", operation_id="get_trip", summary="A trip with every item on it")
async def get_trip(trip_id: uuid.UUID) -> TripDetailOut:
    async with db_session() as db:
        trip = await trip_or_404(db, trip_id)
        items = await trip_items.list_items(db, trip.id)
        return trip_detail(trip, items)


@router.delete("", operation_id="delete_trip", summary="Delete a trip and its items")
async def delete_trip(trip_id: uuid.UUID) -> dict:
    async with db_session() as db:
        trip = await trip_or_404(db, trip_id)
        items = await trip_items.list_items(db, trip.id)
        for item in items:
            await trip_items.delete_item(db, item)
        await trips_accessor.delete_trip(db, trip)
    return {"status": "deleted"}
