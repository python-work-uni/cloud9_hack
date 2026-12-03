"""Stage 2: DuckDB aggregates into the deterministic static JSON contract.

``index.json`` lists the maps in the store; ``maps/<map_id>.json`` carries one cell per
``team x side x agent x ability class x circuit`` combination. Each cell ships its own
denominators (``n_rounds``, ``n_games``), patch range and confidence tier, plus a
10-int zone tuple:

``[r_all, r_pre, r_early, r_mid, r_late, c_all, c_pre, c_early, c_mid, c_late]``

Round entries are ``COUNT(DISTINCT round_id)`` so a cell's share is a share of rounds,
not of casts (acceptance AC-33). No timestamps and no raw coordinates are written.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from c9_scout.db import connect
from c9_scout.ingest import patch_range
from c9_scout.models import MapGeometry, load_map_geometry
from c9_scout.taxonomy import confidence_tier

SCHEMA_VERSION = 1


@dataclass(frozen=True)
class ExportReport:
    """Where the bundle landed and what it contains."""

    bundle_dir: str
    maps: tuple[str, ...]
    cells: int
    bytes_written: int


def _write_json(path: Path, payload: Any) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")
    path.write_bytes(raw)
    return len(raw)


def _load_map_display_names(maps_dir: Path) -> dict[str, MapGeometry]:
    geometries: dict[str, MapGeometry] = {}
    if not maps_dir.is_dir():
        return geometries
    for path in sorted(maps_dir.glob("*.json")):
        geometry = load_map_geometry(path)
        geometries[geometry.map_id] = geometry
    return geometries


def _zone_tuple(rows: list[tuple[Any, ...]]) -> dict[str, list[int]]:
    zones: dict[str, list[int]] = {}
    for row in rows:
        zone_id = str(row[0])
        zones[zone_id] = [int(value) for value in row[1:]]
    return zones


def _cell_rounds(
    connection: Any,
    *,
    team_id: str,
    side: str,
    map_id: str,
    circuit: str | None,
) -> tuple[int, int, list[str]]:
    rows = connection.execute(
        """
        SELECT DISTINCT r.game_id, r.round_id, r.patch
        FROM round_participants rp
        JOIN rounds r ON r.game_id = rp.game_id AND r.round_id = rp.round_id
        WHERE rp.team_id = ? AND rp.side = ? AND r.map_id = ?
          AND r.circuit IS NOT DISTINCT FROM ?
        ORDER BY r.game_id, r.round_id
        """,
        [team_id, side, map_id, circuit],
    ).fetchall()
    round_keys = {(row[0], row[1]) for row in rows}
    game_ids = {row[0] for row in rows}
    patches = [row[2] for row in rows if row[2]]
    return (len(round_keys), len(game_ids), patches)


def _zone_rows(
    connection: Any,
    *,
    map_id: str,
    team_id: str,
    side: str,
    agent: str,
    ability_class: str,
    circuit: str | None,
) -> list[tuple[Any, ...]]:
    return cast(
        list[tuple[Any, ...]],
        connection.execute(
            """
        SELECT
            zone_id,
            COUNT(DISTINCT (game_id, round_id)) AS r_all,
            COUNT(DISTINCT (game_id, round_id)) FILTER (WHERE phase = 'pre') AS r_pre,
            COUNT(DISTINCT (game_id, round_id)) FILTER (WHERE phase = 'early') AS r_early,
            COUNT(DISTINCT (game_id, round_id)) FILTER (WHERE phase = 'mid') AS r_mid,
            COUNT(DISTINCT (game_id, round_id)) FILTER (WHERE phase = 'late') AS r_late,
            COUNT(*) AS c_all,
            COUNT(*) FILTER (WHERE phase = 'pre') AS c_pre,
            COUNT(*) FILTER (WHERE phase = 'early') AS c_early,
            COUNT(*) FILTER (WHERE phase = 'mid') AS c_mid,
            COUNT(*) FILTER (WHERE phase = 'late') AS c_late
        FROM casts
        WHERE map_id = ? AND team_id = ? AND side = ? AND agent = ? AND ability_class = ?
          AND circuit IS NOT DISTINCT FROM ?
        GROUP BY zone_id
        ORDER BY zone_id
        """,
            [map_id, team_id, side, agent, ability_class, circuit],
        ).fetchall(),
    )


def _plant_sites(
    connection: Any,
    *,
    map_id: str,
    team_id: str,
    side: str,
    circuit: str | None,
) -> dict[str, dict[str, Any]]:
    rows = connection.execute(
        """
        SELECT
            site,
            COUNT(*) AS n_plants,
            SUM(CASE WHEN won_round THEN 1 ELSE 0 END) AS post_plant_wins
        FROM plants
        WHERE map_id = ? AND team_id = ? AND side = ? AND circuit IS NOT DISTINCT FROM ?
        GROUP BY site
        ORDER BY site
        """,
        [map_id, team_id, side, circuit],
    ).fetchall()
    total = sum(int(row[1]) for row in rows)
    sites: dict[str, dict[str, Any]] = {}
    for site, n_plants, wins in rows:
        count = int(n_plants)
        sites[str(site)] = {
            "n_plants": count,
            "post_plant_wins": int(wins or 0),
            "share": round(count / total, 6) if total else 0.0,
        }
    return sites


def _map_cells(
    connection: Any,
    *,
    map_id: str,
) -> list[dict[str, Any]]:
    cell_rows = connection.execute(
        """
        SELECT
            c.team_id,
            COALESCE(t.name, c.team_id) AS team_name,
            c.side,
            c.agent,
            c.ability_class,
            c.circuit,
            COUNT(*) AS n_casts
        FROM casts c
        LEFT JOIN teams t ON t.team_id = c.team_id
        WHERE c.map_id = ?
        GROUP BY c.team_id, COALESCE(t.name, c.team_id), c.side, c.agent, c.ability_class,
            c.circuit
        ORDER BY c.team_id, c.side, c.agent, c.ability_class, c.circuit
        """,
        [map_id],
    ).fetchall()

    cells: list[dict[str, Any]] = []
    for team_id, team_name, side, agent, ability_class, circuit, n_casts in cell_rows:
        n_rounds, n_games, patches = _cell_rounds(
            connection,
            team_id=str(team_id),
            side=str(side),
            map_id=map_id,
            circuit=circuit,
        )
        zones = _zone_tuple(
            _zone_rows(
                connection,
                map_id=map_id,
                team_id=str(team_id),
                side=str(side),
                agent=str(agent),
                ability_class=str(ability_class),
                circuit=circuit,
            )
        )
        patch_bounds = patch_range(patches)
        cells.append(
            {
                "team_id": str(team_id),
                "team_name": str(team_name),
                "side": str(side),
                "agent": str(agent),
                "ability_class": str(ability_class),
                "circuit": circuit,
                "patch_range": [patch_bounds[0], patch_bounds[1]],
                "n_casts": int(n_casts),
                "n_rounds": n_rounds,
                "n_games": n_games,
                "confidence": confidence_tier(n_rounds),
                "zones": zones,
                "plant_sites": _plant_sites(
                    connection,
                    map_id=map_id,
                    team_id=str(team_id),
                    side=str(side),
                    circuit=circuit,
                ),
            }
        )
    return cells


def export_bundle(
    db_path: str | Path,
    out_dir: str | Path,
    maps_dir: str | Path,
) -> ExportReport:
    """Aggregate one DuckDB store into ``index.json`` plus ``maps/<map>.json`` files."""
    target = Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)
    geometries = _load_map_display_names(Path(maps_dir))

    connection = connect(str(db_path), read_only=True)
    try:
        map_rows = connection.execute(
            "SELECT DISTINCT map_id FROM games WHERE map_id IS NOT NULL ORDER BY map_id"
        ).fetchall()
        map_ids = [str(row[0]) for row in map_rows]
        index_entries: list[dict[str, Any]] = []
        cells_total = 0
        bytes_written = 0
        for map_id in map_ids:
            geometry = geometries.get(map_id)
            display_name = geometry.display_name if geometry else map_id.title()
            cells = _map_cells(connection, map_id=map_id)
            cells_total += len(cells)
            payload = {
                "schema_version": SCHEMA_VERSION,
                "map_id": map_id,
                "display_name": display_name,
                "calibration_status": geometry.calibration_status if geometry else "unknown",
                "cells": cells,
            }
            bytes_written += _write_json(target / "maps" / f"{map_id}.json", payload)
            index_entries.append(
                {
                    "map_id": map_id,
                    "display_name": display_name,
                    "path": f"maps/{map_id}.json",
                    "n_cells": len(cells),
                }
            )
    finally:
        connection.close()

    index_payload = {"schema_version": SCHEMA_VERSION, "maps": index_entries}
    bytes_written += _write_json(target / "index.json", index_payload)
    return ExportReport(
        bundle_dir=str(target),
        maps=tuple(map_ids),
        cells=cells_total,
        bytes_written=bytes_written,
    )
