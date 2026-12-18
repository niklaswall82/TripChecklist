"""The ``trip_items`` table: one activity or site on a trip, its coordinates and visit state."""

import uuid
from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TripItem(SQLModel, table=True):
    __tablename__ = "trip_items"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    # Plain column, no cross-table foreign key: each model module stays self-contained.
    trip_id: uuid.UUID = Field(nullable=False, index=True)
    name: str = Field(nullable=False)
    description: str = Field(default="", nullable=False)
    # popular | hidden-gem | added-by-user
    tag: str = Field(nullable=False)
    latitude: float = Field(nullable=False)
    longitude: float = Field(nullable=False)
    checked_off: bool = Field(default=False, nullable=False)
    # Whether the check-off passed the GPS distance check. A checked-off item is always verified:
    # the check-off endpoint refuses anything the GPS check does not pass.
    verified: bool = Field(default=False, nullable=False)
    visited_at: datetime | None = Field(default=None, nullable=True)
    score: int | None = Field(default=None, nullable=True)
    updated_at: datetime = Field(default_factory=_utcnow, nullable=False)
