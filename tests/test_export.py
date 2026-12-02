"""T1.5a — Stage 2 static JSON exporter (evidence-card aggregates)."""

from __future__ import annotations

import pytest

from tests.helpers import (
    ZONE_TUPLE_LEN,
    export_minimal,
    find_cell,
    read_json,
    run_cli,
)

CELL_KEYS = {
    "team_id",
    "team_name",
    "side",
    "agent",
    "ability_class",
    "circuit",
    "patch_range",
    "n_casts",
    "n_rounds",
    "n_games",
    "confidence",
    "zones",
    "plant_sites",
}


def test_export_writes_index_and_per_map_bundles(tmp_path) -> None:
    """AC-32: `c9-scout export` emits `index.json` plus one file per map present."""
    dataset = export_minimal(tmp_path)
    bundle_dir = dataset["bundle_dir"]

    index = read_json(bundle_dir / "index.json")
    assert index["schema_version"] == 1
    assert {"lotus"} <= {entry["map_id"] for entry in index["maps"]}

    lotus = read_json(bundle_dir / "maps" / "lotus.json")
    assert lotus["map_id"] == "lotus"
    assert lotus["cells"]


def test_zone_tuples_are_ten_distinct_round_and_cast_counts(tmp_path) -> None:
    """AC-33: each zone carries `[r_all..c_late]` as 10 ints counting distinct rounds."""
    dataset = export_minimal(tmp_path)
    cell = find_cell(dataset["bundle_dir"], "lotus", team_id="t1", side="defence", agent="vyse")

    assert set(cell) >= CELL_KEYS
    zone = cell["zones"]["a_site"]
    assert len(zone) == ZONE_TUPLE_LEN
    assert all(isinstance(value, int) for value in zone), f"non-int zone tuple: {zone}"
    assert zone == [1, 1, 1, 1, 0, 3, 1, 1, 1, 0]


def test_evidence_fields_and_round_share_are_exported(tmp_path) -> None:
    """AC-34: every cell carries its denominators and its share of analysed rounds."""
    dataset = export_minimal(tmp_path)
    cell = find_cell(dataset["bundle_dir"], "lotus", team_id="t1", side="defence", agent="vyse")

    assert cell["n_rounds"] == 2, "zero-cast rounds must stay in the denominator"
    assert cell["n_casts"] == 3
    assert cell["n_games"] == 1
    assert cell["circuit"] == "vct"
    assert cell["patch_range"] == ["10.9", "10.9"]
    assert cell["confidence"] == "suppressed"
    assert cell["zones"]["a_site"][0] / cell["n_rounds"] == pytest.approx(0.5)


def test_other_bucket_is_exported_as_its_own_zone(tmp_path) -> None:
    """AC-35: casts outside every polygon stay visible in an `other` zone tuple."""
    dataset = export_minimal(tmp_path, stray_casts=2)
    cell = find_cell(dataset["bundle_dir"], "lotus", team_id="t1", side="defence", agent="vyse")

    other = cell["zones"]["other"]
    assert other[0] == 1, "the stray round must be counted once, not per cast"
    assert other[5] == 2, "both stray casts belong in the cast count"


def test_plant_sites_carry_counts_outcomes_and_shares(tmp_path) -> None:
    """AC-36: site plant counts, post-plant wins and shares are exported per cell."""
    dataset = export_minimal(tmp_path, stray_casts=1)
    cell = find_cell(dataset["bundle_dir"], "lotus", team_id="t1", side="defence", agent="vyse")

    sites = cell["plant_sites"]
    assert sites["b_site"]["n_plants"] == 1
    assert sites["b_site"]["post_plant_wins"] == 1
    assert sites["a_site"]["n_plants"] == 1
    assert sites["a_site"]["post_plant_wins"] == 0
    assert sites["a_site"]["share"] == pytest.approx(0.5)
    assert sum(site["share"] for site in sites.values()) == pytest.approx(1.0)


def test_export_is_byte_for_byte_deterministic(tmp_path) -> None:
    """AC-37: two exports of the same DB produce identical bytes (no timestamps)."""
    dataset = export_minimal(tmp_path)
    db_path = dataset["db_path"]
    second_dir = tmp_path / "derived_two"

    assert run_cli(["export", "--db", str(db_path), "--out", str(second_dir)]) == 0

    first_files = sorted(
        path.relative_to(dataset["bundle_dir"])
        for path in dataset["bundle_dir"].rglob("*")
        if path.is_file()
    )
    second_files = sorted(
        path.relative_to(second_dir) for path in second_dir.rglob("*") if path.is_file()
    )
    assert first_files == second_files
    for relative in first_files:
        assert (dataset["bundle_dir"] / relative).read_bytes() == (
            second_dir / relative
        ).read_bytes()

    text = (dataset["bundle_dir"] / "index.json").read_text(encoding="utf-8").lower()
    for leak in ('"generated_at"', '"timestamp"', '"exported_at"'):
        assert leak not in text, f"non-deterministic field {leak} in index.json"
