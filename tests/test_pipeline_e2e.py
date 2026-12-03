"""T1.6 — deterministic synthetic GRID fixtures and the end-to-end acceptance suite."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from tests.helpers import (
    SHARED_MAPS_DIR,
    find_cell,
    query,
    read_json,
    require,
    require_fixture_builder,
    run_cli,
    scalar,
    tracked_files,
)

REQUIRED_EVENT_TYPES = {
    "game-started-round",
    "round-ended-freezetime",
    "team-won-round",
    "player-used-ability",
    "player-completed-plantBomb",
}

FORBIDDEN_TRACKED_SUFFIXES = (".zst", ".jsonl", ".parquet", ".sqlite", ".duckdb")


def build_fixture_once(tmp_path: Path) -> dict:
    builder = require_fixture_builder()
    build_dataset = getattr(builder, "build_dataset", None)
    if build_dataset is None:
        pytest.fail("synthetic_grid.build_dataset is missing", pytrace=False)
    result = build_dataset(tmp_path / "fixture")
    if not isinstance(result, dict) or "dataset_root" not in result:
        pytest.fail("build_dataset must return a dict with `dataset_root`", pytrace=False)
    return result


def ingest_fixture(tmp_path: Path, fixture: dict) -> Path:
    ingest = require("c9_scout.ingest")
    db_path = tmp_path / "fixture.duckdb"
    ingest.ingest_dataset(
        dataset_root=fixture["dataset_root"], db_path=db_path, maps_dir=SHARED_MAPS_DIR
    )
    return db_path


def decompress_jsonl(path: Path) -> list[str]:
    import zstandard

    raw = path.read_bytes()
    text = zstandard.ZstdDecompressor().stream_reader(io.BytesIO(raw)).read().decode("utf-8")
    return [line for line in text.splitlines() if line.strip()]


def test_fixture_builder_writes_real_compressed_feeds_and_meta(tmp_path) -> None:
    """AC-43: the builder emits decompressible `.jsonl.zst` feeds plus `meta/*.csv`."""
    fixture = build_fixture_once(tmp_path)
    root = Path(fixture["dataset_root"])

    compressed = sorted((root / "val").glob("*.jsonl.zst"))
    assert compressed, "no .jsonl.zst feeds were written"
    meta_files = sorted((root / "meta").glob("*.csv"))
    assert meta_files, "no meta/*.csv files were written"

    event_types: set[str] = set()
    for path in compressed:
        for line in decompress_jsonl(path):
            event_types.add(json.loads(line)["event_type"])
    assert event_types >= REQUIRED_EVENT_TYPES, (
        f"missing event types: {REQUIRED_EVENT_TYPES - event_types}"
    )


def test_fixture_covers_every_required_scenario(tmp_path) -> None:
    """AC-44: the fixture exercises every sample tier, both circuits, Other and plants."""
    fixture = build_fixture_once(tmp_path)
    db_path = ingest_fixture(tmp_path, fixture)

    nrg_rounds = scalar(
        db_path,
        "SELECT COUNT(DISTINCT rp.round_id) FROM round_participants rp "
        "JOIN teams t USING (team_id) WHERE t.name = 'NRG' AND rp.side = 'defence'",
    )
    assert nrg_rounds >= 20, f"NRG Lotus defence has only {nrg_rounds} rounds"

    multi_phase = scalar(
        db_path,
        "SELECT COUNT(*) FROM (SELECT c.round_id FROM casts c "
        "JOIN teams t USING (team_id) WHERE t.name = 'NRG' AND c.side = 'defence' "
        "AND c.agent = 'vyse' GROUP BY c.round_id HAVING COUNT(DISTINCT c.phase) >= 2)",
    )
    assert multi_phase >= 1, "no round contains casts in two phases"

    zero_cast_rounds = scalar(
        db_path,
        "SELECT COUNT(*) FROM (SELECT rp.round_id FROM round_participants rp "
        "JOIN teams t USING (team_id) LEFT JOIN casts c "
        "ON c.round_id = rp.round_id AND c.team_id = rp.team_id "
        "WHERE t.name = 'NRG' AND rp.side = 'defence' "
        "GROUP BY rp.round_id HAVING COUNT(c.round_id) = 0)",
    )
    assert zero_cast_rounds >= 1, "fixture has no zero-cast round"

    gc_rounds = scalar(db_path, "SELECT COUNT(DISTINCT round_id) FROM casts WHERE circuit = 'gc'")
    assert 10 <= gc_rounds <= 19, f"GC cell has {gc_rounds} rounds, expected the 10–19 tier"

    sentinels_haven = scalar(
        db_path,
        "SELECT COUNT(DISTINCT c.round_id) FROM casts c JOIN teams t USING (team_id) "
        "JOIN games g ON g.game_id = c.game_id WHERE t.name = 'Sentinels' "
        "AND g.map_id = 'haven' AND c.circuit = 'vct'",
    )
    assert 0 < sentinels_haven < 10, f"Sentinels Haven has {sentinels_haven} rounds"

    total = scalar(db_path, "SELECT COUNT(*) FROM casts")
    other = scalar(db_path, "SELECT COUNT(*) FROM casts WHERE zone_id = 'other'")
    assert 0.015 <= other / total <= 0.025, f"Other share is {other / total:.3f}, expected ~2%"

    sites = {
        row[0]
        for row in query(
            db_path,
            "SELECT DISTINCT p.site FROM plants p JOIN rounds r ON r.round_id = p.round_id "
            "JOIN games g ON g.game_id = r.game_id WHERE g.map_id = 'lotus'",
        )
    }
    assert {"a_site", "b_site", "c_site"} <= sites, f"Lotus plant sites: {sorted(sites)}"


def test_fixture_ground_truth_matches_the_database(tmp_path) -> None:
    """AC-45: the builder's declared counts equal the ingested distinct-round counts."""
    fixture = build_fixture_once(tmp_path)
    db_path = ingest_fixture(tmp_path, fixture)

    expected = fixture.get("expected")
    assert isinstance(expected, dict) and expected, "build_dataset must declare `expected` cells"

    for name, cell in expected.items():
        rounds = scalar(
            db_path,
            "SELECT COUNT(DISTINCT rp.round_id) FROM round_participants rp "
            "JOIN teams t USING (team_id) WHERE t.team_id = ? AND rp.side = ?",
            [cell["team_id"], cell["side"]],
        )
        zone_rounds = scalar(
            db_path,
            "SELECT COUNT(DISTINCT c.round_id) FROM casts c "
            "WHERE c.team_id = ? AND c.side = ? AND c.zone_id = ?",
            [cell["team_id"], cell["side"], cell["zone_id"]],
        )
        assert rounds == cell["n_rounds"], (
            f"{name}: declared {cell['n_rounds']} rounds, DB has {rounds}"
        )
        assert zone_rounds == cell["zone_rounds"], (
            f"{name}: declared {cell['zone_rounds']} rounds in {cell['zone_id']}, DB has {zone_rounds}"
        )


def test_build_command_runs_end_to_end_and_passes_qa(tmp_path) -> None:
    """AC-46: `c9-scout build` exits 0, writes the bundle and a passing QA report."""
    fixture = build_fixture_once(tmp_path)
    out_dir = tmp_path / "derived"
    db_path = tmp_path / "build.duckdb"

    code = run_cli(
        [
            "build",
            "--dataset",
            str(fixture["dataset_root"]),
            "--db",
            str(db_path),
            "--out",
            str(out_dir),
        ]
    )

    assert code == 0
    index = read_json(out_dir / "index.json")
    assert {entry["map_id"] for entry in index["maps"]} == {"lotus", "haven", "pearl"}
    for map_id in ("lotus", "haven", "pearl"):
        assert (out_dir / "maps" / f"{map_id}.json").is_file()
    qa_report = read_json(out_dir / "qa_report.json")
    assert qa_report["passed"] is True, qa_report.get("errors")


def test_exported_cells_match_the_expected_tiers_and_counts(tmp_path) -> None:
    """AC-47: each fixture cell exports its declared counts, share and confidence tier."""
    fixture = build_fixture_once(tmp_path)
    out_dir = tmp_path / "derived"
    code = run_cli(
        [
            "build",
            "--dataset",
            str(fixture["dataset_root"]),
            "--db",
            str(tmp_path / "build.duckdb"),
            "--out",
            str(out_dir),
        ]
    )
    assert code == 0

    for name, expected_cell in fixture["expected"].items():
        cell = find_cell(
            out_dir,
            expected_cell["map_id"],
            team_name=expected_cell["team_name"],
            side=expected_cell["side"],
            agent=expected_cell["agent"],
        )
        assert cell["n_rounds"] == expected_cell["n_rounds"], name
        assert cell["zones"][expected_cell["zone_id"]][0] == expected_cell["zone_rounds"], name
        assert cell["confidence"] == expected_cell["tier"], name


def test_two_builds_produce_identical_bundles(tmp_path) -> None:
    """AC-48: rebuilding the same fixtures yields byte-identical JSON."""
    fixture = build_fixture_once(tmp_path)
    first = tmp_path / "a"
    second = tmp_path / "b"

    for out_dir, db_name in ((first, "one.duckdb"), (second, "two.duckdb")):
        assert (
            run_cli(
                [
                    "build",
                    "--dataset",
                    str(fixture["dataset_root"]),
                    "--db",
                    str(tmp_path / db_name),
                    "--out",
                    str(out_dir),
                ]
            )
            == 0
        )

    first_files = sorted(path.relative_to(first) for path in first.rglob("*") if path.is_file())
    second_files = sorted(path.relative_to(second) for path in second.rglob("*") if path.is_file())
    assert first_files == second_files
    for relative in first_files:
        assert (first / relative).read_bytes() == (second / relative).read_bytes(), relative


def test_rebuilding_into_same_directory_is_byte_identical(tmp_path) -> None:
    """AC-48 regression: rebuilding into an existing `--out` dir keeps `qa_report.json` identical."""
    fixture = build_fixture_once(tmp_path)
    out_dir = tmp_path / "derived"
    db_path = tmp_path / "build.duckdb"
    args = [
        "build",
        "--dataset",
        str(fixture["dataset_root"]),
        "--db",
        str(db_path),
        "--out",
        str(out_dir),
    ]

    assert run_cli(args) == 0
    first_snapshot = {
        path.relative_to(out_dir): path.read_bytes()
        for path in sorted(out_dir.rglob("*"))
        if path.is_file()
    }
    first_qa = read_json(out_dir / "qa_report.json")

    standalone_qa = require("c9_scout.qa").run_qa(
        bundle_dir=out_dir, db_path=db_path, maps_dir=SHARED_MAPS_DIR
    )
    assert standalone_qa.bundle_bytes == first_qa["bundle_bytes"]

    assert run_cli(args) == 0
    second_snapshot = {
        path.relative_to(out_dir): path.read_bytes()
        for path in sorted(out_dir.rglob("*"))
        if path.is_file()
    }
    assert second_snapshot == first_snapshot

    # Exported byte count matches on-disk bundle size (UTF-8 LF on every OS).
    export_report = require("c9_scout.export").export_bundle(
        db_path=db_path, out_dir=tmp_path / "export_check", maps_dir=SHARED_MAPS_DIR
    )
    assert export_report.bytes_written == first_qa["bundle_bytes"]


def test_negative_qa_fixtures_fail_the_qa_gate(tmp_path) -> None:
    """Synthetic negative QA fixtures fail coverage and size-budget gates via CLI."""
    fixture = build_fixture_once(tmp_path)
    negative = fixture["negative_qa"]

    low_out = tmp_path / "low_out"
    low_code = run_cli(
        [
            "build",
            "--dataset",
            negative["low_coverage"]["dataset_root"],
            "--db",
            str(tmp_path / "low.duckdb"),
            "--out",
            str(low_out),
        ]
    )
    assert low_code != 0
    low_qa = read_json(low_out / "qa_report.json")
    assert low_qa["passed"] is False
    assert any("coverage" in error.lower() for error in low_qa["errors"])

    oversized_code = run_cli(["qa", "--bundle", negative["oversized_bundle"]["bundle_dir"]])
    assert oversized_code != 0


def test_build_leaves_no_gride_data_tracked_by_git(tmp_path) -> None:
    """AC-49: built artifacts exist on disk while git tracks no GRID-derived file."""
    fixture = build_fixture_once(tmp_path)
    out_dir = tmp_path / "derived"
    code = run_cli(
        [
            "build",
            "--dataset",
            str(fixture["dataset_root"]),
            "--db",
            str(tmp_path / "build.duckdb"),
            "--out",
            str(out_dir),
        ]
    )
    assert code == 0
    assert (out_dir / "index.json").is_file()

    tracked = tracked_files()
    offenders = [
        path
        for path in tracked
        if path.endswith(FORBIDDEN_TRACKED_SUFFIXES) or path.startswith("data/derived/")
    ]
    assert not offenders, f"GRID-derived files are tracked: {offenders}"
