"""Check off an item: GPS-verified, or refused."""

import uuid
from datetime import datetime, timezone

from db.accessors import trip_items
from env.trips import env as trips_env
from fastapi import APIRouter, HTTPException

from api.routers.api.v1.trips._shared import db_session, item_or_404, item_out, trip_or_404
from api.routers.api.v1.trips.schemas import ItemOut, VisitRequest
from api.services.geo import haversine_m

router = APIRouter()


@router.post("", operation_id="check_off_item", summary="Check an item off after GPS verifies you are there")
async def check_off_item(trip_id: uuid.UUID, item_id: uuid.UUID, body: VisitRequest) -> ItemOut:
    async with db_session() as db:
        await trip_or_404(db, trip_id)
        item = await item_or_404(db, trip_id, item_id)
        if item.checked_off:
            return item_out(item)
        distance_m = haversine_m(item.latitude, item.longitude, body.latitude, body.longitude)
        if distance_m > trips_env.trips_verify_radius_m:
            raise HTTPException(
                status_code=422,
                detail={
                    "message": (
                        f"GPS verification failed: you are {distance_m:.0f} m from '{item.name}', "
                        f"the allowed radius is {trips_env.trips_verify_radius_m:.0f} m."
                    )
                },
            )
        item.checked_off = True
        item.verified = True
        item.visited_at = datetime.now(timezone.utc)
        await trip_items.touch(item)
        await trip_items.add_item(db, item)
        return item_out(item)
