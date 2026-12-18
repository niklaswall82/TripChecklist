"""Shared response models for the trip checklist API."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class TripCreate(BaseModel):
    location: str = Field(min_length=1, max_length=200)
    name: str | None = Field(default=None, max_length=200)


class TripSummary(BaseModel):
    id: uuid.UUID
    location: str
    name: str | None
    created_at: datetime
    item_count: int
    done_count: int


class TripCreateResult(BaseModel):
    trip: TripSummary
    items_added: int
    unmatched: list[str]


class ItemOut(BaseModel):
    id: uuid.UUID
    name: str
    description: str
    tag: str
    latitude: float
    longitude: float
    checked_off: bool
    verified: bool
    visited_at: datetime | None
    score: int | None


class TripDetail(BaseModel):
    id: uuid.UUID
    location: str
    name: str | None
    created_at: datetime
    items: list[ItemOut]


class ItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=500)


class MoreItemsRequest(BaseModel):
    count: int = Field(default=5, ge=1, le=20)


class VisitRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class ScoreRequest(BaseModel):
    score: int = Field(ge=1, le=5)
