"""The items of one trip: add one of your own, or more generated ones."""

import uuid

from db.accessors import trip_items
from db.accessors import trips as trips_accessor
from db.models.trip_items import TripItem
from fastapi import APIRouter, HTTPException

from api.routers.api.v1.trips._shared import db_session, trip_or_404
from api.routers.api.v1.trips.schemas import ItemCreate, ItemOut, MoreItemsRequest
from api.services.generation import GenerationError, generate_placed_items
from api.services.geo import geocode

router = APIRouter()


@router.post("", operation_id="add_item", summary="Add your own item to a trip")
async def add_item(trip_id: uuid.UUID, body: ItemCreate) -> ItemOut:
    async with db_session() as db:
        trip = await trip_or_404(db, trip_id)
        point = await geocode(body.name, trip.location)
        if point is None:
            raise HTTPException(
                status_code=422,
                detail={"message": f"'{body.name}' could not be matched to a place in {trip.location}."},
            )
        item = await trip_items.add_item(
            db,
            TripItem(
                trip_id=trip.id,
                name=body.name,
                description=body.description,
                tag="added-by-user",
                latitude=point.latitude,
                longitude=point.longitude,
            ),
        )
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


@router.post("/generate", operation_id="generate_more_items", summary="Add more AI-generated items to a trip")
async def generate_more_items(trip_id: uuid.UUID, body: MoreItemsRequest) -> dict:
    async with db_session() as db:
        trip = await trip_or_404(db, trip_id)
        try:
            placed, unmatched = await generate_placed_items(trip.location, body.count)
        except GenerationError as error:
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
    return {"items_added": len(placed), "unmatched": unmatched}


@router.delete("/{item_id}", operation_id="delete_item", summary="Remove an item from a trip")
async def delete_item(trip_id: uuid.UUID, item_id: uuid.UUID) -> dict:
    async with db_session() as db:
        await trip_or_404(db, trip_id)
        item = await trip_items.get_item(db, trip_id, item_id)
        if item is None:
            raise HTTPException(status_code=404, detail={"message": "No such item on this trip."})
        await trip_items.delete_item(db, item)
    return {"status": "deleted"}
