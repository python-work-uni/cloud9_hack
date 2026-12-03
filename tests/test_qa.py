"""T1.5b — QA gate: coverage, size budget, raw-data leaks and unmapped abilities."""

from __future__ import annotations

import json

import pytest

from tests.helpers import (
    MAX_BUNDLE_BYTES,
    MIN_NAMED_ZONE_COVERAGE,
    export_minimal,
    read_json,
    require_symbol,
)


def run_qa(dataset: dict):
    run_qa_fn = require_symbol("c9_scout.qa", "run_qa")
    return run_qa_fn(
        bundle_dir=dataset["bundle_dir"],
        db_path=dataset["db_path"],
        maps_dir=dataset["maps_dir"],
    )


def test_clean_bundle_passes_every_gate(tmp_path) -> None:
    """AC-38: a synthetic bundle with 100% named-zone coverage passes QA."""
    dataset = export_minimal(tmp_path)

    report = run_qa(dataset)

    assert report.passed is True, report.errors
    assert report.errors == []
    assert report.coverage["lotus"] == pytest.approx(1.0)
    assert report.bundle_bytes < MAX_BUNDLE_BYTES


def test_coverage_below_threshold_fails_and_names_the_map(tmp_path) -> None:
    """AC-39: cast coverage under 95% fails QA and reports the map and the value."""
    dataset = export_minimal(tmp_path, stray_casts=2)  # 3 of 5 casts land in named zones
    threshold = MIN_NAMED_ZONE_COVERAGE

    report = run_qa(dataset)

    assert report.passed is False
    assert report.coverage["lotus"] == pytest.approx(0.6)
    assert any("lotus" in error.lower() and "0.6" in error for error in report.errors), (
        report.errors
    )
    assert any(f"{threshold:.2f}" in error for error in report.errors), report.errors


def test_bundle_over_two_megabytes_fails(tmp_path) -> None:
    """AC-40: a bundle above the 2 MB budget fails QA with the measured size."""
    dataset = export_minimal(tmp_path)
    map_file = dataset["bundle_dir"] / "maps" / "lotus.json"
    payload = read_json(map_file)
    payload["padding"] = "x" * (MAX_BUNDLE_BYTES + 1024)
    map_file.write_text(json.dumps(payload), encoding="utf-8")

    report = run_qa(dataset)

    assert report.bundle_bytes > MAX_BUNDLE_BYTES
    assert report.passed is False
    assert any("size" in error.lower() or "mb" in error.lower() for error in report.errors)


def test_raw_coordinates_in_the_bundle_fail(tmp_path) -> None:
    """AC-41: any raw `x`/`y` coordinate field in the bundle fails QA."""
    dataset = export_minimal(tmp_path)
    map_file = dataset["bundle_dir"] / "maps" / "lotus.json"
    payload = read_json(map_file)
    payload["cells"][0]["x"] = 5.0
    map_file.write_text(json.dumps(payload), encoding="utf-8")

    report = run_qa(dataset)

    assert report.passed is False
    assert any(
        "coordinate" in error.lower() or "raw" in error.lower() for error in report.errors
    ), report.errors


def test_unmapped_abilities_are_reported_with_counts(tmp_path) -> None:
    """AC-42: unknown GRID ability ids appear in the QA report instead of vanishing."""
    dataset = export_minimal(tmp_path, ability="mystery-ability")

    report = run_qa(dataset)

    assert report.unmapped_abilities.get("mystery-ability") == dataset["casts_total"]


def test_missing_or_empty_bundle_dir_fails_qa(tmp_path) -> None:
    """QA fails instead of passing vacuously on a missing or empty bundle directory."""
    run_qa_fn = require_symbol("c9_scout.qa", "run_qa")

    missing = run_qa_fn(bundle_dir=tmp_path / "does_not_exist")
    assert missing.passed is False
    assert any("does not exist" in error.lower() for error in missing.errors), missing.errors

    empty_dir = tmp_path / "empty_bundle"
    empty_dir.mkdir()
    empty = run_qa_fn(bundle_dir=empty_dir)
    assert empty.passed is False
    assert any("index.json" in error.lower() for error in empty.errors), empty.errors
