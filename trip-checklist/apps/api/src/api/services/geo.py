"""Geocoding against OpenStreetMap Nominatim, and the GPS distance check."""

import asyncio
import math
from dataclasses import dataclass

import httpx
from env.trips import env as trips_env

_USER_AGENT = "trip-checklist/0.1 (Mistral Studio app)"
_REQUEST_INTERVAL_S = 1.1


@dataclass(frozen=True)
class GeoPoint:
    latitude: float
    longitude: float


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in metres between two WGS84 positions."""
    radius = 6_371_000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def position_passes(item_lat: float, item_lon: float, lat: float, lon: float, radius_m: float) -> bool:
    """Whether a device position verifies a visit to an item placed at the item's coordinates."""
    return haversine_m(item_lat, item_lon, lat, lon) <= radius_m


async def geocode(name: str, location: str) -> GeoPoint | None:
    """Coordinates for one place name, searched inside the trip's location; None when unmatched."""
    async with httpx.AsyncClient(base_url=trips_env.trips_geocoding_base_url, timeout=15.0) as client:
        return await geocode_with(client, name, location)


async def geocode_with(client: httpx.AsyncClient, name: str, location: str) -> GeoPoint | None:
    response = await client.get(
        "/search",
        params={"q": f"{name}, {location}", "format": "jsonv2", "limit": 1},
        headers={"User-Agent": _USER_AGENT},
    )
    response.raise_for_status()
    results = response.json()
    if not results:
        return None
    first = results[0]
    return GeoPoint(latitude=float(first["lat"]), longitude=float(first["lon"]))


async def geocode_all(names: list[str], location: str) -> tuple[dict[str, GeoPoint], list[str]]:
    """Coordinates for each name, one request at a time per Nominatim's fair-use policy.

    Returns the matched points and the names that found no match.
    """
    points: dict[str, GeoPoint] = {}
    unmatched: list[str] = []
    async with httpx.AsyncClient(base_url=trips_env.trips_geocoding_base_url, timeout=15.0) as client:
        for index, name in enumerate(names):
            if index > 0:
                await asyncio.sleep(_REQUEST_INTERVAL_S)
            point = await geocode_with(client, name, location)
            if point is None:
                unmatched.append(name)
            else:
                points[name] = point
    return points, unmatched
