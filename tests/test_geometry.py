"""T1.2 — shared GRID-world map geometry and strict point-in-polygon assignment."""

from __future__ import annotations

import math

import pytest

from tests.helpers import (
    MAP_IDS,
    SHARED_MAPS_DIR,
    SQUARE_A,
    read_json,
    require_symbol,
    write_map_geometry,
)

EXPECTED_SITES = {
    "lotus": ("a site", "b site", "c site"),
    "haven": ("a site", "b site", "c site"),
    "pearl": ("a site", "b site"),
}


@pytest.mark.parametrize("map_id", MAP_IDS)
def test_shipped_map_geometry_validates(map_id: str) -> None:
    """AC-09: `shared/maps/<map>.json` parses into the schema with 10–14 clean zones."""
    load_map_geometry = require_symbol("c9_scout.models", "load_map_geometry")
    path = SHARED_MAPS_DIR / f"{map_id}.json"

    assert path.is_file(), f"shared/maps/{map_id}.json is missing"
    geometry = load_map_geometry(path)

    assert geometry.map_id == map_id
    assert geometry.calibration_status == "synthetic_v0"
    assert 10 <= len(geometry.zones) <= 14, f"{map_id} has {len(geometry.zones)} zones"

    ids = [zone.id for zone in geometry.zones]
    assert len(ids) == len(set(ids)), f"{map_id} reuses a zone id"
    names = [zone.name for zone in geometry.zones]
    assert len(names) == len(set(names)), f"{map_id} reuses a zone name"

    for zone in geometry.zones:
        assert len(zone.polygon) >= 3, f"{zone.id} has fewer than 3 vertices"
        for vertex in zone.polygon:
            assert len(vertex) == 2
            assert all(isinstance(value, (int, float)) and math.isfinite(value) for value in vertex)


@pytest.mark.parametrize("map_id", MAP_IDS)
def test_every_map_declares_its_site_zones(map_id: str) -> None:
    """AC-10: site-kind zones cover A/B/C (Lotus, Haven) and A/B (Pearl)."""
    geometry = require_symbol("c9_scout.models", "load_map_geometry")(
        SHARED_MAPS_DIR / f"{map_id}.json"
    )

    sites = [zone for zone in geometry.zones if zone.kind == "site"]
    assert sites, f"{map_id} declares no site zones"
    site_names = " | ".join(zone.name.lower() for zone in sites)
    for expected in EXPECTED_SITES[map_id]:
        assert expected in site_names, (
            f"{map_id} has no `{expected}` site zone (found {site_names})"
        )


def test_interior_point_is_assigned_to_its_zone(tmp_path) -> None:
    """AC-11: a point inside a polygon resolves to that zone id."""
    geometry = load_single_square(tmp_path)

    assert require_symbol("c9_scout.geometry", "assign_zone")(geometry, 5.0, 5.0) == "a_site"


@pytest.mark.parametrize("point", [(0.0, 0.0), (5.0, 0.0), (10.0, 5.0), (10.0, 10.0)])
def test_boundary_points_are_included(tmp_path, point: tuple[float, float]) -> None:
    """AC-12: vertices and edge points belong to the polygon, not to `other`."""
    geometry = load_single_square(tmp_path)

    assert require_symbol("c9_scout.geometry", "assign_zone")(geometry, *point) == "a_site"


def test_slanted_grid_scale_edge_points_are_included(tmp_path) -> None:
    """AC-12 regression: slanted edges at GRID-world scale stay inclusive despite float rounding."""
    load_map_geometry = require_symbol("c9_scout.models", "load_map_geometry")
    assign_zone = require_symbol("c9_scout.geometry", "assign_zone")
    a = (6123.0, 4017.0)
    b = (7891.0, 5233.0)
    c = (7200.0, 6400.0)
    path = write_map_geometry(
        tmp_path / "maps",
        "lotus",
        [{"id": "a_site", "name": "A Site", "kind": "site", "priority": 10, "polygon": [a, b, c]}],
    )
    geometry = load_map_geometry(path)

    for step in range(1, 100):
        t = step / 100.0
        px = a[0] + t * (b[0] - a[0])
        py = a[1] + t * (b[1] - a[1])
        assert assign_zone(geometry, px, py) == "a_site", f"missed edge sample t={t}"

    # A clearly exterior point just outside the edge must still fall back to `other`.
    assert assign_zone(geometry, 6706.44, 4418.20) == "other"


def test_higher_priority_zone_wins_an_overlap(tmp_path) -> None:
    """AC-13a: where polygons overlap, the higher `priority` zone is assigned."""
    geometry = load_overlapping(tmp_path, first_priority=10, second_priority=20)

    assert require_symbol("c9_scout.geometry", "assign_zone")(geometry, 7.0, 5.0) == "b_site"


def test_equal_priority_overlap_resolves_to_file_order(tmp_path) -> None:
    """AC-13b: equal priorities resolve to the zone listed first, deterministically."""
    geometry = load_overlapping(tmp_path, first_priority=10, second_priority=10)

    assert require_symbol("c9_scout.geometry", "assign_zone")(geometry, 7.0, 5.0) == "a_site"


def test_exterior_points_fall_back_to_other(tmp_path) -> None:
    """AC-14a: a point outside every polygon resolves to the `other` bucket."""
    geometry = load_single_square(tmp_path)

    assert require_symbol("c9_scout.geometry", "assign_zone")(geometry, 9999.0, 9999.0) == "other"


@pytest.mark.parametrize("map_id", MAP_IDS)
def test_other_is_never_a_declared_zone(map_id: str) -> None:
    """AC-14b: no shipped map declares a polygon with the reserved `other` id."""
    path = SHARED_MAPS_DIR / f"{map_id}.json"

    if not path.is_file():
        pytest.fail(f"shared/maps/{map_id}.json is missing", pytrace=False)
    ids = {zone["id"] for zone in read_json(path)["zones"]}

    assert "other" not in ids


def test_named_zone_coverage_is_a_fraction_of_points(tmp_path) -> None:
    """AC-15: coverage is the share of points assigned to a named zone."""
    geometry = load_single_square(tmp_path)
    zone_coverage = require_symbol("c9_scout.geometry", "zone_coverage")
    inside = [(5.0, 5.0)] * 95
    outside = [(9999.0, 9999.0)] * 5

    assert zone_coverage(geometry, inside + outside) == pytest.approx(0.95)
    # 94 of 100 points: keep the denominator at 100 so the 0.94 case is exact.
    assert zone_coverage(geometry, inside[:94] + outside + [(9999.0, 9999.0)]) == pytest.approx(
        0.94
    )


# --------------------------------------------------------------------------- #
# Local geometry builders
# --------------------------------------------------------------------------- #
def load_single_square(tmp_path):
    load_map_geometry = require_symbol("c9_scout.models", "load_map_geometry")
    path = write_map_geometry(
        tmp_path / "maps",
        "lotus",
        [{"id": "a_site", "name": "A Site", "kind": "site", "priority": 10, "polygon": SQUARE_A}],
    )
    return load_map_geometry(path)


def load_overlapping(tmp_path, *, first_priority: int, second_priority: int):
    load_map_geometry = require_symbol("c9_scout.models", "load_map_geometry")
    path = write_map_geometry(
        tmp_path / "maps",
        "lotus",
        [
            {
                "id": "a_site",
                "name": "A Site",
                "kind": "site",
                "priority": first_priority,
                "polygon": SQUARE_A,
            },
            {
                "id": "b_site",
                "name": "B Site",
                "kind": "site",
                "priority": second_priority,
                "polygon": [[5, 0], [15, 0], [15, 10], [5, 10]],
            },
        ],
    )
    return load_map_geometry(path)
