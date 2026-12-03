"""QA gate for the exported bundle.

Gates (Phase 1): named-zone coverage ``>= 95%`` per map, site-plant alignment, the
``< 2 MB`` size budget, zero raw coordinates in the bundle, and an unmapped-ability
report so unknown GRID ids stay visible instead of vanishing.

Coverage and unmapped abilities are computed from DuckDB, not from the bundle, so the
published JSON never needs to carry raw coordinates to prove its own honesty.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from c9_scout.db import connect
from c9_scout.models import MapGeometry, load_map_geometry
from c9_scout.taxonomy import ABILITY_MAP

MIN_NAMED_ZONE_COVERAGE = 0.95
MAX_BUNDLE_BYTES = 2 * 1024 * 1024
RAW_COORDINATE_KEYS = frozenset({"x", "y", "position"})


@dataclass
class QAReport:
    """Machine-readable QA verdict, serialised into ``qa_report.json`` by ``build``."""

    passed: bool
    coverage: dict[str, float]
    bundle_bytes: int
    unmapped_abilities: dict[str, int]
    errors: list[str]


def _load_geometries(maps_dir: Path) -> dict[str, MapGeometry]:
    geometries: dict[str, MapGeometry] = {}
    if not maps_dir.is_dir():
        return geometries
    for path in sorted(maps_dir.glob("*.json")):
        geometry = load_map_geometry(path)
        geometries[geometry.map_id] = geometry
    return geometries


def _bundle_json_files(bundle_dir: Path) -> list[Path]:
    if not bundle_dir.is_dir():
        return []
    return sorted(path for path in bundle_dir.rglob("*.json") if path.is_file())


def _bundle_bytes(bundle_dir: Path) -> int:
    if not bundle_dir.is_dir():
        return 0
    qa_report = bundle_dir / "qa_report.json"
    return sum(
        path.stat().st_size
        for path in bundle_dir.rglob("*")
        if path.is_file() and path != qa_report
    )


def _find_raw_coordinates(payload: Any, trail: str = "") -> list[str]:
    leaks: list[str] = []
    if isinstance(payload, dict):
        for key, value in payload.items():
            location = f"{trail}.{key}" if trail else str(key)
            if str(key).lower() in RAW_COORDINATE_KEYS:
                leaks.append(location)
                continue
            leaks.extend(_find_raw_coordinates(value, location))
    elif isinstance(payload, list):
        for index, value in enumerate(payload):
            leaks.extend(_find_raw_coordinates(value, f"{trail}[{index}]"))
    return leaks


def _coverage_from_db(
    connection: Any,
) -> tuple[dict[str, float], list[str]]:
    rows = connection.execute(
        """
        SELECT
            map_id,
            COUNT(*) AS total,
            SUM(CASE WHEN zone_id IS NOT NULL AND zone_id <> 'other' THEN 1 ELSE 0 END) AS named
        FROM casts
        GROUP BY map_id
        ORDER BY map_id
        """
    ).fetchall()
    coverage: dict[str, float] = {}
    errors: list[str] = []
    for map_id, total, named in rows:
        if not total:
            coverage[str(map_id)] = 0.0
            continue
        share = float(named or 0) / float(total)
        coverage[str(map_id)] = share
        if share < MIN_NAMED_ZONE_COVERAGE:
            errors.append(
                f"zone coverage for {map_id} is {share:.3f}, "
                f"below the required {MIN_NAMED_ZONE_COVERAGE:.2f}"
            )
    return (coverage, errors)


def _unmapped_from_db(connection: Any) -> dict[str, int]:
    rows = connection.execute(
        """
        SELECT ability_id, COUNT(*) AS n_casts
        FROM casts
        WHERE ability_id IS NOT NULL AND ability_id <> ''
        GROUP BY ability_id
        ORDER BY ability_id
        """
    ).fetchall()
    return {
        str(ability_id): int(n_casts)
        for ability_id, n_casts in rows
        if str(ability_id) not in ABILITY_MAP
    }


def _site_alignment_errors(
    connection: Any,
    geometries: dict[str, MapGeometry],
) -> list[str]:
    errors: list[str] = []
    for map_id, geometry in sorted(geometries.items()):
        site_ids = {zone.id for zone in geometry.zones if zone.kind == "site"}
        rows = connection.execute(
            "SELECT DISTINCT site FROM plants WHERE map_id = ? ORDER BY site", [map_id]
        ).fetchall()
        for (site,) in rows:
            if str(site) not in site_ids:
                errors.append(f"plant site '{site}' on {map_id} is not a declared site zone")
    return errors


def _bundle_site_errors(
    bundle_dir: Path,
    geometries: dict[str, MapGeometry],
) -> list[str]:
    errors: list[str] = []
    for path in _bundle_json_files(bundle_dir):
        if path.name in {"index.json", "qa_report.json"}:
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if not isinstance(payload, dict):
            continue
        map_id = str(payload.get("map_id", ""))
        geometry = geometries.get(map_id)
        if geometry is None:
            continue
        site_ids = {zone.id for zone in geometry.zones if zone.kind == "site"}
        cells = payload.get("cells")
        if not isinstance(cells, list):
            continue
        for cell in cells:
            if not isinstance(cell, dict):
                continue
            plant_sites = cell.get("plant_sites")
            if not isinstance(plant_sites, dict):
                continue
            for site in sorted(plant_sites):
                if site not in site_ids:
                    errors.append(
                        f"exported plant site '{site}' on {map_id} is not a declared site zone"
                    )
    return errors


def run_qa(
    bundle_dir: str | Path,
    db_path: str | Path | None = None,
    maps_dir: str | Path | None = None,
) -> QAReport:
    """Run every Phase 1 gate over one exported bundle."""
    bundle = Path(bundle_dir)
    geometries = _load_geometries(Path(maps_dir)) if maps_dir is not None else {}
    errors: list[str] = []
    coverage: dict[str, float] = {}
    unmapped: dict[str, int] = {}

    bundle_bytes = _bundle_bytes(bundle)
    if not bundle.is_dir():
        errors.append(f"bundle directory '{bundle}' does not exist")
    elif not (bundle / "index.json").is_file():
        errors.append(f"bundle directory '{bundle}' is missing index.json")
    if bundle_bytes > MAX_BUNDLE_BYTES:
        errors.append(
            f"bundle size is {bundle_bytes} bytes "
            f"({bundle_bytes / (1024 * 1024):.2f} MB), above the 2 MB budget"
        )

    for path in _bundle_json_files(bundle):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{path.name} is not valid JSON ({exc})")
            continue
        leaks = _find_raw_coordinates(payload)
        if leaks:
            relative = path.relative_to(bundle).as_posix()
            errors.append(
                f"raw coordinate field '{leaks[0]}' found in {relative}; "
                "the bundle must stay zone-level"
            )

    if geometries:
        errors.extend(_bundle_site_errors(bundle, geometries))

    if db_path is not None:
        connection = connect(str(db_path), read_only=True)
        try:
            coverage, coverage_errors = _coverage_from_db(connection)
            errors.extend(coverage_errors)
            unmapped = _unmapped_from_db(connection)
            if geometries:
                errors.extend(_site_alignment_errors(connection, geometries))
        finally:
            connection.close()

    return QAReport(
        passed=not errors,
        coverage=coverage,
        bundle_bytes=bundle_bytes,
        unmapped_abilities=unmapped,
        errors=errors,
    )
