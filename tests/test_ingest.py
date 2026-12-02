"""T1.4 — DuckDB schema and Stage 1 streaming GRID ingest."""

from __future__ import annotations

import pytest

from tests.helpers import (
    columns,
    ingest_minimal,
    query,
    require,
    require_symbol,
    scalar,
    table_names,
    write_minimal_dataset,
)


def test_ingest_writes_no_decompressed_events_to_disk(tmp_path) -> None:
    """AC-23: `.jsonl.zst` is decompressed in memory; the dataset tree gains no files."""
    require("c9_scout.ingest")
    dataset = write_minimal_dataset(tmp_path / "dataset")
    dataset_root = dataset["dataset_root"]
    before = {path.relative_to(dataset_root) for path in dataset_root.rglob("*") if path.is_file()}

    db_path = tmp_path / "grid.duckdb"
    require("c9_scout.ingest").ingest_dataset(
        dataset_root=dataset_root, db_path=db_path, maps_dir=dataset["maps_dir"]
    )

    after = {path.relative_to(dataset_root) for path in dataset_root.rglob("*") if path.is_file()}
    assert db_path.is_file()
    assert after == before, f"ingest left files behind: {sorted(after - before)}"
    assert not [path for path in after if path.suffix in {".jsonl", ".json", ".parquet"}]


def test_ingest_creates_the_expected_tables_and_columns(tmp_path) -> None:
    """AC-24: the six analytical tables exist with their key columns."""
    dataset = ingest_minimal(tmp_path)
    db_path = dataset["db_path"]

    assert {"series", "games", "rounds", "round_participants", "casts", "plants"} <= table_names(
        db_path
    )
    assert {"round_id", "game_id", "winner_team_id"} <= columns(db_path, "rounds")
    assert {"round_id", "player_id", "team_id"} <= columns(db_path, "round_participants")
    assert {"round_id", "ability_id", "ability_class", "phase", "x", "y"} <= columns(
        db_path, "casts"
    )
    assert {"round_id", "team_id", "site", "won_round"} <= columns(db_path, "plants")


def test_rounds_are_replayed_with_winners_and_freezetime_zero(tmp_path) -> None:
    """AC-25: round boundaries and winners replay, so pre-round casts go negative."""
    dataset = ingest_minimal(tmp_path)
    db_path = dataset["db_path"]

    winners = dict(query(db_path, "SELECT round_id, winner_team_id FROM rounds"))
    assert winners == {"r1": "t1", "r2": "t2"}

    seconds = scalar(
        db_path,
        "SELECT seconds_into_round FROM casts WHERE round_id = 'r1' "
        "ORDER BY seconds_into_round LIMIT 1",
    )
    phases = {row[0] for row in query(db_path, "SELECT phase FROM casts WHERE round_id = 'r1'")}
    assert float(seconds) == pytest.approx(-5.0, abs=0.5)
    assert phases <= {"pre", "early", "mid", "late"}


def test_casts_carry_position_ability_and_side(tmp_path) -> None:
    """AC-26: every cast row keeps round, player, ability class, side and x/y."""
    dataset = ingest_minimal(tmp_path)
    db_path = dataset["db_path"]

    assert scalar(db_path, "SELECT COUNT(*) FROM casts") == dataset["casts_total"]
    rows = query(
        db_path,
        "SELECT player_id, team_id, side, ability_id, zone_id, x, y FROM casts WHERE round_id = 'r1'",
    )
    assert len(rows) == 3
    for player_id, team_id, side, ability_id, zone_id, x, y in rows:
        assert (player_id, team_id, side, ability_id, zone_id) == (
            "p1",
            "t1",
            "defence",
            "razorvine",
            "a_site",
        )
        assert (float(x), float(y)) == (5.0, 5.0)


def test_zero_cast_rounds_stay_in_the_denominator(tmp_path) -> None:
    """AC-27: `round_participants` keeps rounds without casts, so `n_rounds` is unbiased."""
    dataset = ingest_minimal(tmp_path)
    db_path = dataset["db_path"]

    rounds_analysed = scalar(
        db_path, "SELECT COUNT(DISTINCT round_id) FROM round_participants WHERE team_id = 't1'"
    )
    rounds_with_casts = scalar(
        db_path, "SELECT COUNT(DISTINCT round_id) FROM casts WHERE team_id = 't1'"
    )

    assert rounds_analysed == dataset["rounds"] == 2
    assert rounds_with_casts == 1


def test_plants_capture_site_and_post_plant_outcome(tmp_path) -> None:
    """AC-28: each plant records its site zone and whether the planters won the round."""
    dataset = ingest_minimal(tmp_path)
    db_path = dataset["db_path"]

    rows = query(db_path, "SELECT site, won_round FROM plants ORDER BY round_id")
    assert rows == [("b_site", True), ("a_site", False)]


def test_series_circuit_is_tagged_on_rounds_and_casts(tmp_path) -> None:
    """AC-29: the `vct` / `gc` circuit tag propagates from `meta/series.csv`."""
    dataset = ingest_minimal(tmp_path)
    db_path = dataset["db_path"]

    assert scalar(db_path, "SELECT circuit FROM series WHERE series_id = 's1'") == "vct"
    assert {row[0] for row in query(db_path, "SELECT DISTINCT circuit FROM rounds")} == {"vct"}
    assert {row[0] for row in query(db_path, "SELECT DISTINCT circuit FROM casts")} == {"vct"}


def test_supplements_left_join_without_duplicating_casts(tmp_path) -> None:
    """AC-30: a supplement enriches its cast; orphans are counted, not merged."""
    dataset = ingest_minimal(tmp_path)
    db_path = dataset["db_path"]
    report = dataset["report"]

    profiles = dict(
        query(
            db_path,
            "SELECT grid_event_id, supplement_quality FROM casts ORDER BY grid_event_id",
        )
    )
    assert len(profiles) == dataset["casts_total"]
    assert profiles["c1"] == "ok"
    assert profiles["c2"] is None
    assert getattr(report, "unmatched_supplements", None) == 1


def test_patch_versions_order_semantically() -> None:
    """AC-31: `10.10` sorts after `10.9`, and patch ranges use numeric order."""
    patch_sort_key = require_symbol("c9_scout.ingest", "patch_sort_key")
    patch_range = require_symbol("c9_scout.ingest", "patch_range")

    assert patch_sort_key("10.10") > patch_sort_key("10.9")
    assert patch_sort_key("10.0") > patch_sort_key("9.11")
    assert patch_range(["10.9", "9.11", "10.10"]) == ("9.11", "10.10")
