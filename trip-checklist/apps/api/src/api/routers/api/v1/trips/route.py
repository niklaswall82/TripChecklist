"""The trips collection: list trips and create one with a generated item list."""

from fastapi import APIRouter, HTTPException
from db.accessors import trips as trips_accessor
from db.accessors import trip_items
from db.models.trip_items import TripItem
from db.models.trips import Trip

from api.routers.api.v1.trips._shared import db_session, trip_summary
from api.routers.api.v1.trips.schemas import TripCreate, TripCreateResult, TripSummary
from api.services.generation import GenerationError, generate_placed_items

router = APIRouter()


@router.get("", operation_id="list_trips", summary="Every trip, newest first")
async def list_trips() -> list[TripSummary]:
    async with db_session() as db:
        all_trips = await trips_accessor.list_trips(db)
        summaries = []
        for trip in all_trips:
            items = await trip_items.list_items(db, trip.id)
            summaries.append(trip_summary(trip.id, trip.location, trip.name, trip.created_at, items))
    return summaries


@router.post("", operation_id="create_trip", summary="Create a trip and generate its item list")
async def create_trip(body: TripCreate) -> TripCreateResult:
    trip = Trip(location=body.location, name=body.name)
    async with db_session() as db:
        trip = await trips_accessor.create_trip(db, trip)
        try:
            placed, unmatched = await generate_placed_items(body.location)
        except GenerationError as error:
            await trips_accessor.delete_trip(db, trip)
            raise HTTPException(status_code=502, detail={"message": str(error)}) from error
        for item in placed:
            await trip_items.add_item(
                db,
                TripItem(
                    trip_id=trip.id,
                    name=item.name,
                    description=item.description,
                    tag=item.tag,
                    latitude=item.latitude,
                    longitude=item.longitude,
                ),
            )
        items = await trip_items.list_items(db, trip.id)
        return TripCreateResult(
            trip=trip_summary(trip.id, trip.location, trip.name, trip.created_at, items),
            items_added=len(items),
            unmatched=unmatched,
        )
