"""The geocoding client, against a mocked Nominatim."""

import httpx
import pytest

from api.services.geo import geocode_all, geocode_with


def _nominatim_handler(results_by_query: dict[str, list[dict]], calls: list[str] | None = None):
    calls = calls if calls is not None else []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        query = request.url.params.get("q", "")
        for fragment, results in results_by_query.items():
            if fragment in query:
                return httpx.Response(200, json=results)
        return httpx.Response(200, json=[])

    return handler


@pytest.mark.asyncio
async def test_geocode_with_returns_the_first_match() -> None:
    calls: list[str] = []
    client = httpx.AsyncClient(
        base_url="https://nominatim.test",
        transport=httpx.MockTransport(_nominatim_handler({"Belém": [{"lat": "38.6916", "lon": "-9.2160"}]}, calls)),
    )
    point = await geocode_with(client, "Belém Tower", "Lisbon")
    await client.aclose()
    assert point is not None
    assert point.latitude == pytest.approx(38.6916)
    assert point.longitude == pytest.approx(-9.2160)
    assert "Belém Tower, Lisbon" in httpx.URL(calls[0]).params.get("q", "")


@pytest.mark.asyncio
async def test_geocode_with_no_match_is_none() -> None:
    client = httpx.AsyncClient(base_url="https://nominatim.test", transport=httpx.MockTransport(_nominatim_handler({})))
    point = await geocode_with(client, "Nowhere Tower", "Lisbon")
    await client.aclose()
    assert point is None


@pytest.mark.asyncio
async def test_geocode_all_splits_matched_from_unmatched(monkeypatch: pytest.MonkeyPatch) -> None:
    from api.services import geo

    async def geocode_with_stub(client: httpx.AsyncClient, name: str, location: str):
        if name == "Void":
            return None
        return geo.GeoPoint(latitude=38.7, longitude=-9.1)

    monkeypatch.setattr(geo, "geocode_with", geocode_with_stub)
    monkeypatch.setattr(geo, "_REQUEST_INTERVAL_S", 0.0)
    points, unmatched = await geocode_all(["Tower A", "Monastery A", "Void"], "Lisbon")
    assert set(points) == {"Tower A", "Monastery A"}
    assert unmatched == ["Void"]
