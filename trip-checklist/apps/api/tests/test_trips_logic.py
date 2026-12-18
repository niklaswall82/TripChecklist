"""The trip checklist's pure logic: distance, verification, generated-list validation."""

import json

import pytest

import api.services.generation as generation
from api.services.generation import GenerationError, validated_items
from api.services.geo import haversine_m, position_passes


class TestHaversine:
    def test_zero_distance(self) -> None:
        assert haversine_m(38.7223, -9.1393, 38.7223, -9.1393) == 0.0

    def test_known_distance(self) -> None:
        # Lisbon's Praça do Comércio to Belém Tower, roughly 7 km apart.
        distance = haversine_m(38.7078, -9.1364, 38.6916, -9.2160)
        assert 6_500 < distance < 7_800

    def test_one_degree_of_latitude(self) -> None:
        distance = haversine_m(0.0, 0.0, 1.0, 0.0)
        assert 110_500 < distance < 112_000


class TestPositionPasses:
    RADIUS = 150.0

    def test_at_the_place(self) -> None:
        assert position_passes(38.7078, -9.1364, 38.7078, -9.1364, self.RADIUS)

    def test_inside_the_radius(self) -> None:
        # About 0.001 degree of latitude is roughly 111 m.
        assert position_passes(38.7078, -9.1364, 38.7088, -9.1364, self.RADIUS)

    def test_outside_the_radius(self) -> None:
        # About 0.01 degree of latitude is roughly 1.1 km.
        assert not position_passes(38.7078, -9.1364, 38.7178, -9.1364, self.RADIUS)

    def test_boundary_counts_as_inside(self) -> None:
        assert position_passes(0.0, 0.0, 0.0, 150.0 / 111_320.0, self.RADIUS)


class TestValidatedItems:
    def test_valid_items_pass(self) -> None:
        raw = '{"items": [{"name": "Belém Tower", "description": "A fortress.", "tag": "popular"}]}'
        items = validated_items(raw)
        assert len(items) == 1
        assert items[0].name == "Belém Tower"
        assert items[0].tag == "popular"

    def test_blank_names_and_bad_tags_are_dropped(self) -> None:
        raw = (
            '{"items": ['
            '{"name": "", "tag": "popular"},'
            '{"name": "X", "tag": "famous"},'
            '{"name": "Belém Tower", "tag": "hidden-gem"}'
            "]}"
        )
        items = validated_items(raw)
        assert [item.name for item in items] == ["Belém Tower"]

    def test_duplicates_are_dropped(self) -> None:
        raw = (
            '{"items": ['
            '{"name": "Belém Tower", "tag": "popular"},'
            '{"name": "  belém tower ", "tag": "hidden-gem"}'
            "]}"
        )
        items = validated_items(raw)
        assert len(items) == 1

    def test_non_json_raises(self) -> None:
        with pytest.raises(GenerationError):
            validated_items("not json at all")

    def test_json_without_items_raises(self) -> None:
        with pytest.raises(GenerationError):
            validated_items('{"places": []}')

    def test_non_object_json_raises(self) -> None:
        with pytest.raises(GenerationError):
            validated_items("[1, 2, 3]")

    def test_entries_that_are_not_objects_are_skipped(self) -> None:
        raw = '{"items": ["Belém Tower", {"name": "Mosteiro dos Jerónimos", "tag": "popular"}]}'
        items = validated_items(raw)
        assert [item.name for item in items] == ["Mosteiro dos Jerónimos"]


class TestLocationCacheKey:
    def test_normalizes_case_and_whitespace(self) -> None:
        assert generation.location_cache_key("  Lisbon   Portugal ") == generation.location_cache_key("lisbon portugal")

    def test_includes_the_requested_size(self) -> None:
        assert generation.location_cache_key("Lisbon", 5) != generation.location_cache_key("Lisbon", 15)


class TestParseCachedItems:
    def test_round_trip(self) -> None:
        placed = [
            generation.PlacedItem(
                name="Belém Tower", description="A fortress.", tag="popular", latitude=38.69, longitude=-9.21
            )
        ]
        parsed = generation.parse_cached_items(json.dumps([item.model_dump() for item in placed]))
        assert parsed == placed
