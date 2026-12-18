"""Score an item: only one that GPS verification let you check off."""

import uuid

from db.accessors import trip_items
from fastapi import APIRouter, HTTPException

from api.routers.api.v1.trips._shared import db_session, item_or_404, item_out, trip_or_404
from api.routers.api.v1.trips.schemas import ItemOut, ScoreRequest

router = APIRouter()


@router.post("", operation_id="score_item", summary="Rate a visited item from 1 to 5")
async def score_item(trip_id: uuid.UUID, item_id: uuid.UUID, body: ScoreRequest) -> ItemOut:
    async with db_session() as db:
        await trip_or_404(db, trip_id)
        item = await item_or_404(db, trip_id, item_id)
        if not item.verified:
            raise HTTPException(
                status_code=409,
                detail={"message": "Only an item you checked off on site can be scored."},
            )
        item.score = body.score
        await trip_items.touch(item)
        await trip_items.add_item(db, item)
        return item_out(item)
