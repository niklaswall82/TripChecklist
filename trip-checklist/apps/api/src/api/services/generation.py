"""AI generation of a trip's item list, validated and geocoded."""

import json
from typing import Literal

from env.trips import env as trips_env
from pydantic import BaseModel, Field, ValidationError
from utils.mistral import mistral_client

from api.services.geo import geocode_all


class GenerationError(RuntimeError):
    """The model call failed or returned nothing usable."""


class GeneratedItem(BaseModel):
    name: str = Field(min_length=1)
    description: str = Field(default="")
    tag: Literal["popular", "hidden-gem"]


class PlacedItem(BaseModel):
    name: str
    description: str
    tag: str
    latitude: float
    longitude: float


_SYSTEM_PROMPT = (
    "You are a local travel expert. You answer with JSON only: "
    '{"items": [{"name": "...", "description": "one sentence", "tag": "popular" or "hidden-gem"}]}. '
    'Every item is a real, existing place or activity at the requested location. '
    'Roughly half the items are famous sights ("popular") and half are lesser-known local gems '
    '("hidden-gem"). Never invent places. The "name" is the name a local would use.'
)

_EMPTY_LIST_NOTE = "the model returned no usable items"


def validated_items(raw_json: str) -> list[GeneratedItem]:
    """The usable items in a model response: shape-valid, non-blank names, duplicates dropped."""
    try:
        parsed = json.loads(raw_json)
    except (TypeError, json.JSONDecodeError) as error:
        raise GenerationError("the model did not answer with JSON") from error
    if not isinstance(parsed, dict):
        raise GenerationError("the model's answer is not a JSON object")
    raw_items = parsed.get("items")
    if not isinstance(raw_items, list):
        raise GenerationError("the model's answer has no items list")
    items: list[GeneratedItem] = []
    seen: set[str] = set()
    for raw in raw_items:
        if not isinstance(raw, dict):
            continue
        try:
            item = GeneratedItem.model_validate(raw)
        except ValidationError:
            continue
        key = item.name.strip().casefold()
        if key in seen:
            continue
        seen.add(key)
        items.append(item)
    return items


async def generate_items(location: str, count: int | None = None) -> list[GeneratedItem]:
    """The generated item list for a location; every item names a real place there."""
    size = count if count is not None else trips_env.trips_list_size
    client = mistral_client()
    try:
        response = await client.chat.async_create(
            model=trips_env.trips_model,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": f"Location: {location}. Produce {size} items."},
            ],
            response_format={"type": "json_object"},
            temperature=0.4,
        )
    except Exception as error:
        raise GenerationError(f"the model call failed: {error}") from error
    content = response.choices[0].message.content if response.choices else None
    if not content:
        raise GenerationError(_EMPTY_LIST_NOTE)
    items = validated_items(content)
    if not items:
        raise GenerationError(_EMPTY_LIST_NOTE)
    return items


async def generate_placed_items(location: str, count: int | None = None) -> tuple[list[PlacedItem], list[str]]:
    """Generated items with coordinates attached; unmatched names come back as the second value."""
    generated = await generate_items(location, count)
    points, unmatched = await geocode_all([item.name for item in generated], location)
    placed = [
        PlacedItem(
            name=item.name,
            description=item.description,
            tag=item.tag,
            latitude=point.latitude,
            longitude=point.longitude,
        )
        for item in generated
        if (point := points.get(item.name)) is not None
    ]
    return placed, unmatched
