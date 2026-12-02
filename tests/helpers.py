"""Shared machinery for the Phase 1 acceptance suite.

Two rules keep the red state honest:

1. Pipeline modules are imported through :func:`require`, never at module scope. One
   missing module then produces one failure per criterion with a precise message,
   instead of a single collection error that hides everything behind it.
2. A missing *third-party* dependency is re-raised rather than reported as an
   unimplemented feature, so a broken environment cannot masquerade as red tests.
"""

from __future__ import annotations

import importlib
import importlib.util
import json
import subprocess
import sys
from collections.abc import Iterable, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
SHARED_MAPS_DIR = REPO_ROOT / "shared" / "maps"
MAP_IDS = ("lotus", "haven", "pearl")
MIN_NAMED_ZONE_COVERAGE = 0.95
MAX_BUNDLE_BYTES = 2 * 1024 * 1024
# zone tuple order used by the export contract:
# [r_all, r_pre, r_early, r_mid, r_late, c_all, c_pre, c_early, c_mid, c_late]
ZONE_TUPLE_LEN = 10

FIXTURE_BUILDER_PATH = REPO_ROOT / "tests" / "fixtures" / "synthetic_grid.py"


# --------------------------------------------------------------------------- #
# Import guards
# --------------------------------------------------------------------------- #
def require(module_name: str) -> ModuleType:
    """Import a pipeline module, failing the calling test if it does not exist."""
    try:
        return importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        missing = exc.name or ""
        if missing and (module_name == missing or module_name.startswith(f"{missing}.")):
            pytest.fail(
                f"{module_name} is not implemented yet ({exc}); "
                "see docs/acceptance/phase1-acceptance.md",
                pytrace=False,
            )
        raise  # a third-party dependency is missing: environment problem, not a feature gap


def require_symbol(module_name: str, symbol: str) -> Any:
    module = require(module_name)
    if not hasattr(module, symbol):
        pytest.fail(f"{module_name}.{symbol} is missing", pytrace=False)
    return getattr(module, symbol)


def require_fixture_builder() -> ModuleType:
    """Load tests/fixtures/synthetic_grid.py without depending on package layout."""
    if not FIXTURE_BUILDER_PATH.is_file():
        pytest.fail(
            "tests/fixtures/synthetic_grid.py is not implemented yet (T1.6)",
            pytrace=False,
        )
    name = "synthetic_grid_under_test"
    spec = importlib.util.spec_from_file_location(name, FIXTURE_BUILDER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


# --------------------------------------------------------------------------- #
# CLI helpers
# --------------------------------------------------------------------------- #
def run_cli(argv: Sequence[str]) -> int:
    """Call the console-script entry point in-process and normalise its exit code."""
    main = require_symbol("c9_scout.cli", "main")
    try:
        result = main(list(argv))
    except SystemExit as exc:  # argparse terminates this way
        result = exc.code
    if result is None:
        return 0
    return int(result)


def run_cli_captured(argv: Sequence[str], capsys) -> tuple[int, str, str]:
    code = run_cli(argv)
    captured = capsys.readouterr()
    return code, captured.out, captured.err


# --------------------------------------------------------------------------- #
# JSON / filesystem helpers
# --------------------------------------------------------------------------- #
def read_json(path: Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_map_geometry(
    directory: Path,
    map_id: str,
    zones: list[dict[str, Any]],
    *,
    calibration_status: str = "synthetic_v0",
) -> Path:
    """Write one shared map geometry file in the documented JSON shape."""
    directory.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 1,
        "map_id": map_id,
        "display_name": map_id.title(),
        "calibration_status": calibration_status,
        "zones": zones,
    }
    path = directory / f"{map_id}.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


SQUARE_A = [[0, 0], [10, 0], [10, 10], [0, 10]]
SQUARE_B = [[100, 0], [110, 0], [110, 10], [100, 10]]
SQUARE_C = [[200, 0], [210, 0], [210, 10], [200, 10]]


def site_zones() -> list[dict[str, Any]]:
    """Three unambiguous, well-separated site polygons used by ingest tests."""
    return [
        {"id": "a_site", "name": "A Site", "kind": "site", "priority": 10, "polygon": SQUARE_A},
        {"id": "b_site", "name": "B Site", "kind": "site", "priority": 10, "polygon": SQUARE_B},
        {"id": "c_site", "name": "C Site", "kind": "site", "priority": 10, "polygon": SQUARE_C},
    ]


# --------------------------------------------------------------------------- #
# Minimal synthetic GRID-lite dataset (T1.4 unit fixture)
# --------------------------------------------------------------------------- #
BASE = datetime(2025, 1, 18, 10, 0, 0, tzinfo=UTC)


def _stamp(base: datetime, offset_seconds: float) -> str:
    moment = base + timedelta(seconds=offset_seconds)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def write_minimal_dataset(
    root: Path, *, stray_casts: int = 0, ability: str = "razorvine"
) -> dict[str, Any]:
    """Write a two-round GRID-lite dataset (optionally a third round of Other casts).

    The event shapes are the documented fixture schema (see the acceptance doc),
    restricted to the fields the recon proved exist: `event_type`, `target.id`,
    `actor.state.game.position`, `grid_event_id`, plus round/team metadata.
    """
    try:
        import zstandard
    except ModuleNotFoundError as exc:  # pragma: no cover - environment guard
        pytest.fail(f"zstandard is not installed ({exc}); run `uv sync --dev`", pytrace=False)

    dataset_root = Path(root)
    (dataset_root / "val").mkdir(parents=True, exist_ok=True)
    (dataset_root / "meta").mkdir(parents=True, exist_ok=True)
    maps_dir = dataset_root.parent / "maps"
    write_map_geometry(maps_dir, "lotus", site_zones())

    rounds: list[dict[str, Any]] = [
        {
            "round_id": "r1",
            "freezetime_end": BASE,
            "winner": "t1",
            "plant": {"player_id": "p1", "team_id": "t1", "x": 105.0, "y": 5.0},
        },
        {
            "round_id": "r2",
            "freezetime_end": BASE + timedelta(seconds=100),
            "winner": "t2",
            "plant": {"player_id": "p1", "team_id": "t1", "x": 5.0, "y": 5.0},
        },
    ]
    if stray_casts:
        rounds.append(
            {
                "round_id": "r3",
                "freezetime_end": BASE + timedelta(seconds=200),
                "winner": "t1",
                "plant": {"player_id": "p2", "team_id": "t2", "x": 205.0, "y": 5.0},
            }
        )

    casts: list[dict[str, Any]] = [
        {"id": "c1", "round_id": "r1", "offset": -5.0, "ability": ability, "x": 5.0, "y": 5.0},
        {"id": "c2", "round_id": "r1", "offset": 3.0, "ability": ability, "x": 5.0, "y": 5.0},
        {"id": "c3", "round_id": "r1", "offset": 25.0, "ability": ability, "x": 5.0, "y": 5.0},
    ]
    offsets_by_round = {round_["round_id"]: round_["freezetime_end"] for round_ in rounds}
    for index in range(stray_casts):
        casts.append(
            {
                "id": f"x{index + 1}",
                "round_id": "r3",
                "offset": 1.0 + index,
                "ability": ability,
                "x": 9999.0,
                "y": 9999.0,
            }
        )

    events: list[dict[str, Any]] = []
    for round_ in rounds:
        freezetime_end = round_["freezetime_end"]
        events.append(
            {
                "event_type": "game-started-round",
                "series_id": "s1",
                "game_id": "g1",
                "round_id": round_["round_id"],
                "timestamp": _stamp(freezetime_end, -60),
                "teams": [
                    {"team_id": "t1", "side": "defence"},
                    {"team_id": "t2", "side": "attack"},
                ],
            }
        )
        events.append(
            {
                "event_type": "round-ended-freezetime",
                "game_id": "g1",
                "round_id": round_["round_id"],
                "timestamp": _stamp(freezetime_end, 0),
            }
        )
        plant = round_["plant"]
        events.append(
            {
                "event_type": "player-completed-plantBomb",
                "game_id": "g1",
                "round_id": round_["round_id"],
                "player_id": plant["player_id"],
                "team_id": plant["team_id"],
                "timestamp": _stamp(freezetime_end, 40),
                "actor": {"state": {"game": {"position": {"x": plant["x"], "y": plant["y"]}}}},
            }
        )
        events.append(
            {
                "event_type": "team-won-round",
                "game_id": "g1",
                "round_id": round_["round_id"],
                "team_id": round_["winner"],
                "timestamp": _stamp(freezetime_end, 90),
            }
        )
    for cast in casts:
        offset = cast["offset"]
        events.append(
            {
                "event_type": "player-used-ability",
                "series_id": "s1",
                "game_id": "g1",
                "round_id": cast["round_id"],
                "timestamp": _stamp(offsets_by_round[cast["round_id"]], offset),
                "player_id": "p1",
                "team_id": "t1",
                "agent": "vyse",
                "target": {"id": cast["ability"]},
                "grid_event_id": cast["id"],
                "actor": {"state": {"game": {"position": {"x": cast["x"], "y": cast["y"]}}}},
            }
        )

    payload = "".join(json.dumps(event) + "\n" for event in events).encode("utf-8")
    (dataset_root / "val" / "events_s1_grid.jsonl.zst").write_bytes(
        zstandard.ZstdCompressor().compress(payload)
    )

    supplements = [
        {"grid_event_id": "c1", "quality": "ok", "aim": {"yaw": 90.0}},
        {"grid_event_id": "orphan", "quality": "ok", "aim": {"yaw": 0.0}},
    ]
    supplement_payload = "".join(json.dumps(row) + "\n" for row in supplements).encode("utf-8")
    (dataset_root / "val" / "ability_s1_supplement.jsonl.zst").write_bytes(
        zstandard.ZstdCompressor().compress(supplement_payload)
    )

    (dataset_root / "meta" / "series.csv").write_text(
        "series_id,circuit,patch,event_name\ns1,vct,10.9,Test Masters\n", encoding="utf-8"
    )
    (dataset_root / "meta" / "games.csv").write_text(
        "game_id,series_id,map_id\ng1,s1,lotus\n", encoding="utf-8"
    )
    (dataset_root / "meta" / "teams.csv").write_text(
        "team_id,name\nt1,Alpha\nt2,Bravo\n", encoding="utf-8"
    )
    (dataset_root / "meta" / "players.csv").write_text(
        "player_id,name,team_id\np1,One,t1\np2,Two,t2\n", encoding="utf-8"
    )

    return {
        "dataset_root": dataset_root,
        "maps_dir": maps_dir,
        "series_id": "s1",
        "game_id": "g1",
        "map_id": "lotus",
        "team_id": "t1",
        "side": "defence",
        "agent": "vyse",
        "patch": "10.9",
        "rounds": len(rounds),
        "casts_total": len(casts),
        "stray_casts": stray_casts,
        "plants": 2 + (1 if stray_casts else 0),
        "zero_cast_rounds": 1,
    }


def ingest_minimal(
    tmp_path: Path, *, stray_casts: int = 0, ability: str = "razorvine"
) -> dict[str, Any]:
    """Ingest the minimal dataset and return its ground truth plus the DB path."""
    ingest = require("c9_scout.ingest")
    dataset = write_minimal_dataset(tmp_path / "dataset", stray_casts=stray_casts, ability=ability)
    db_path = tmp_path / "grid.duckdb"
    report = ingest.ingest_dataset(
        dataset_root=dataset["dataset_root"],
        db_path=db_path,
        maps_dir=dataset["maps_dir"],
    )
    dataset["db_path"] = db_path
    dataset["report"] = report
    return dataset


def export_minimal(
    tmp_path: Path, *, stray_casts: int = 0, ability: str = "razorvine"
) -> dict[str, Any]:
    """Ingest and export the minimal dataset, returning ground truth and paths."""
    dataset = ingest_minimal(tmp_path, stray_casts=stray_casts, ability=ability)
    bundle_dir = tmp_path / "derived"
    code = run_cli(["export", "--db", str(dataset["db_path"]), "--out", str(bundle_dir)])
    assert code == 0, "c9-scout export exited non-zero"
    dataset["bundle_dir"] = bundle_dir
    return dataset


def find_cell(bundle_dir: Path, map_id: str, **dimensions: Any) -> dict[str, Any]:
    """Return the first exported cell matching every given dimension."""
    bundle = read_json(Path(bundle_dir) / "maps" / f"{map_id}.json")
    cells = bundle.get("cells")
    assert isinstance(cells, list) and cells, f"maps/{map_id}.json has no cells list"
    for cell in cells:
        if all(cell.get(key) == value for key, value in dimensions.items()):
            return cell
    pytest.fail(
        f"no exported cell in maps/{map_id}.json matches {dimensions}; "
        f"dimensions present: {sorted({k for cell in cells for k in cell})}",
        pytrace=False,
    )


# --------------------------------------------------------------------------- #
# DuckDB helpers
# --------------------------------------------------------------------------- #
def query(db_path: Path, sql: str, params: Sequence[Any] | None = None) -> list[tuple]:
    import duckdb

    connection = duckdb.connect(str(db_path), read_only=True)
    try:
        return connection.execute(sql, list(params or [])).fetchall()
    finally:
        connection.close()


def scalar(db_path: Path, sql: str, params: Sequence[Any] | None = None) -> Any:
    rows = query(db_path, sql, params)
    return rows[0][0] if rows else None


def table_names(db_path: Path) -> set[str]:
    return {row[0] for row in query(db_path, "SHOW TABLES")}


def columns(db_path: Path, table: str) -> set[str]:
    return {row[0] for row in query(db_path, f"DESCRIBE {table}")}


# --------------------------------------------------------------------------- #
# Git / environment helpers
# --------------------------------------------------------------------------- #
def tracked_files() -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z"], cwd=REPO_ROOT, capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
    return [path for path in result.stdout.split("\0") if path]


def read_pyproject() -> dict[str, Any]:
    import tomllib

    path = REPO_ROOT / "pyproject.toml"
    assert path.is_file(), "pyproject.toml is missing"
    return tomllib.loads(path.read_text(encoding="utf-8"))


def dev_dependencies(data: dict[str, Any]) -> Iterable[str]:
    """Return the dev dependency list whichever supported table declares it."""
    group = data.get("dependency-groups", {}).get("dev")
    if group:
        return group
    return data.get("project", {}).get("optional-dependencies", {}).get("dev", [])
