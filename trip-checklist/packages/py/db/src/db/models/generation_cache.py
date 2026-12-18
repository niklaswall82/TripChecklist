"""The ``generation_cache`` table: one generated, geocoded item list per location and size."""

import uuid
from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class GenerationCache(SQLModel, table=True):
    __tablename__ = "generation_cache"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    # Normalized "<location>:<count>" key; every model result is reused for this key.
    location_key: str = Field(nullable=False, unique=True, index=True)
    # JSON list of placed items: name, description, tag, latitude, longitude.
    items_json: str = Field(nullable=False)
    created_at: datetime = Field(default_factory=_utcnow, nullable=False)
