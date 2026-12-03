"""Stage 1: stream GRID ``.jsonl.zst`` feeds into the local DuckDB store.

Nothing is decompressed to disk: ``zstandard`` streams each feed through memory, the
round skeleton is replayed so every cast gets a game, round, side and
``seconds_into_round`` value, and only the analytical rows are written to DuckDB.

Round participants are recorded independently of casts, which keeps zero-cast rounds
in the ``n_rounds`` denominator. Bomb plants keep their site zone and, after the round
winner is known, whether the planting team won.
"""

from __future__ import annotations

import csv
import io
import json
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import zstandard

from c9_scout.db import TABLE_COLUMNS, connect, create_schema, insert_rows
from c9_scout.geometry import assign_zone
from c9_scout.models import OTHER_ZONE_ID, MapGeometry, load_map_geometry
from c9_scout.taxonomy import classify_ability, classify_phase, unmapped_ability_ids

SUPPLEMENT_SUFFIX = ".jsonl.zst"
SUPPLEMENT_FILE_MARKER = "supplement"


@dataclass(frozen=True)
class IngestReport:
    """Summary of one ingest run (also surfaced by the CLI)."""

    series: int
    games: int
    rounds: int
    casts: int
    plants: int
    supplements_matched: int
    unmatched_supplements: int
    unmapped_abilities: dict[str, int]


@dataclass
class _RoundState:
    round_id: str
    game_id: str
    series_id: str | None = None
    circuit: str | None = None
    patch: str | None = None
    freezetime_end: datetime | None = None
    started_at: datetime | None = None
    winner_team_id: str | None = None
    sides: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class _CastRecord:
    grid_event_id: str
    round_key: tuple[str, str]
    timestamp: datetime | None
    player_id: str
    team_id: str
    side: str
    agent: str
    ability_id: str
    x: float | None
    y: float | None


@dataclass(frozen=True)
class _PlantRecord:
    round_key: tuple[str, str]
    timestamp: datetime | None
    player_id: str
    team_id: str
    x: float | None
    y: float | None


def patch_sort_key(patch: str) -> tuple[int, ...]:
    """Semantic version key: ``10.10`` sorts after ``10.9`` and ``10.0`` after ``9.11``."""
    parts = re.findall(r"\d+", patch)
    return tuple(int(part) for part in parts)


def patch_range(patches: Iterable[str]) -> tuple[str, str]:
    """Return the oldest and newest patch in ``patches`` using semantic ordering."""
    cleaned = sorted({patch for patch in patches if patch}, key=patch_sort_key)
    if not cleaned:
        return ("", "")
    return (cleaned[0], cleaned[-1])


def _read_meta(dataset_root: Path, filename: str) -> list[dict[str, str]]:
    path = dataset_root / "meta" / filename
    if not path.is_file():
        return []
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return [
            {key: (value or "") for key, value in row.items() if key is not None}
            for row in csv.DictReader(handle)
        ]


def _meta_rows(table: str, rows: list[dict[str, str]]) -> list[tuple[Any, ...]]:
    """Project CSV rows onto the table's declared column order, blank cells as NULL."""
    columns = TABLE_COLUMNS[table]
    return [tuple(row.get(column) or None for column in columns) for row in rows]


def _sort_moment(moment: datetime | None) -> float:
    return moment.timestamp() if moment is not None else 0.0


def _iter_jsonl(path: Path) -> Iterator[dict[str, Any]]:
    with (
        path.open("rb") as handle,
        zstandard.ZstdDecompressor().stream_reader(handle) as stream,
    ):
        for line in io.TextIOWrapper(stream, encoding="utf-8"):
            stripped = line.strip()
            if not stripped:
                continue
            payload = json.loads(stripped)
            if isinstance(payload, dict):
                yield payload


def _parse_timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = f"{text[:-1]}+00:00"
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        return None
    if moment.tzinfo is None:
        return moment.replace(tzinfo=UTC)
    return moment


def _as_float(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _position(event: dict[str, Any]) -> tuple[float | None, float | None]:
    actor = event.get("actor")
    if not isinstance(actor, dict):
        return (None, None)
    state = actor.get("state")
    if not isinstance(state, dict):
        return (None, None)
    game = state.get("game")
    if not isinstance(game, dict):
        return (None, None)
    position = game.get("position")
    if not isinstance(position, dict):
        return (None, None)
    return (_as_float(position.get("x")), _as_float(position.get("y")))


def _text(value: Any) -> str:
    return value if isinstance(value, str) else ""


def _event_round_key(event: dict[str, Any]) -> tuple[str, str]:
    return (_text(event.get("game_id")), _text(event.get("round_id")))


def _round_sides(event: dict[str, Any]) -> dict[str, str]:
    teams = event.get("teams")
    if not isinstance(teams, list):
        return {}
    sides: dict[str, str] = {}
    for team in teams:
        if not isinstance(team, dict):
            continue
        team_id = _text(team.get("team_id"))
        side = _text(team.get("side"))
        if team_id and side:
            sides[team_id] = side
    return sides


def _ensure_round(rounds: dict[tuple[str, str], _RoundState], key: tuple[str, str]) -> _RoundState:
    state = rounds.get(key)
    if state is None:
        state = _RoundState(round_id=key[1], game_id=key[0])
        rounds[key] = state
    return state


def _load_geometries(maps_dir: Path) -> dict[str, MapGeometry]:
    geometries: dict[str, MapGeometry] = {}
    if not maps_dir.is_dir():
        return geometries
    for path in sorted(maps_dir.glob("*.json")):
        geometry = load_map_geometry(path)
        geometries[geometry.map_id] = geometry
    return geometries


def ingest_dataset(
    dataset_root: str | Path,
    db_path: str | Path,
    maps_dir: str | Path,
) -> IngestReport:
    """Replay one dataset tree into a fresh DuckDB file and return an ingest report."""
    root = Path(dataset_root)
    target_db = Path(db_path)
    target_db.parent.mkdir(parents=True, exist_ok=True)

    series_rows = _read_meta(root, "series.csv")
    game_rows = _read_meta(root, "games.csv")
    team_rows = _read_meta(root, "teams.csv")
    player_rows = _read_meta(root, "players.csv")

    series_by_id = {row["series_id"]: row for row in series_rows if row.get("series_id")}
    games_by_id = {row["game_id"]: row for row in game_rows if row.get("game_id")}

    players_by_team: dict[str, list[str]] = {}
    for row in player_rows:
        team_id = row.get("team_id", "")
        player_id = row.get("player_id", "")
        if team_id and player_id:
            players_by_team.setdefault(team_id, []).append(player_id)

    feed_root = root / "val"
    feed_paths = sorted(feed_root.rglob(f"*{SUPPLEMENT_SUFFIX}")) if feed_root.is_dir() else []
    supplement_paths = [path for path in feed_paths if SUPPLEMENT_FILE_MARKER in path.name.lower()]
    event_paths = [path for path in feed_paths if path not in supplement_paths]

    rounds: dict[tuple[str, str], _RoundState] = {}
    cast_records: list[_CastRecord] = []
    plant_records: list[_PlantRecord] = []

    for path in event_paths:
        for event in _iter_jsonl(path):
            event_type = _text(event.get("event_type")) or _text(event.get("type"))
            key = _event_round_key(event)
            if not key[0] or not key[1]:
                continue
            state = _ensure_round(rounds, key)
            timestamp = _parse_timestamp(event.get("timestamp"))

            if event_type == "game-started-round":
                state.started_at = timestamp
                state.series_id = _text(event.get("series_id")) or state.series_id
                state.sides.update(_round_sides(event))
            elif event_type == "round-ended-freezetime":
                state.freezetime_end = timestamp
            elif event_type == "team-won-round":
                state.winner_team_id = _text(event.get("team_id")) or state.winner_team_id
            elif event_type == "player-used-ability":
                x, y = _position(event)
                target = event.get("target")
                ability_id = _text(target.get("id")) if isinstance(target, dict) else ""
                cast_records.append(
                    _CastRecord(
                        grid_event_id=_text(event.get("grid_event_id")),
                        round_key=key,
                        timestamp=timestamp,
                        player_id=_text(event.get("player_id")),
                        team_id=_text(event.get("team_id")),
                        side=_text(event.get("side")),
                        agent=_text(event.get("agent")),
                        ability_id=ability_id,
                        x=x,
                        y=y,
                    )
                )
            elif event_type == "player-completed-plantBomb":
                x, y = _position(event)
                plant_records.append(
                    _PlantRecord(
                        round_key=key,
                        timestamp=timestamp,
                        player_id=_text(event.get("player_id")),
                        team_id=_text(event.get("team_id")),
                        x=x,
                        y=y,
                    )
                )

    supplements: dict[str, str] = {}
    for path in supplement_paths:
        for row in _iter_jsonl(path):
            grid_event_id = _text(row.get("grid_event_id"))
            if not grid_event_id:
                continue
            quality = row.get("quality")
            supplements[grid_event_id] = _text(quality)

    geometries = _load_geometries(Path(maps_dir))

    for state in rounds.values():
        game = games_by_id.get(state.game_id, {})
        if state.series_id is None:
            state.series_id = game.get("series_id") or None
        series = series_by_id.get(state.series_id or "", {})
        state.circuit = series.get("circuit") or state.circuit
        state.patch = series.get("patch") or state.patch

    sorted_rounds = sorted(rounds.values(), key=lambda item: (item.game_id, item.round_id))

    round_rows: list[tuple[Any, ...]] = []
    participant_rows: list[tuple[Any, ...]] = []
    for state in sorted_rounds:
        game = games_by_id.get(state.game_id, {})
        map_id = game.get("map_id") or None
        round_rows.append(
            (
                state.round_id,
                state.game_id,
                map_id,
                state.series_id,
                state.circuit,
                state.patch,
                state.winner_team_id,
            )
        )
        for team_id in sorted(state.sides):
            side = state.sides[team_id]
            roster = players_by_team.get(team_id)
            if roster:
                for player_id in sorted(roster):
                    participant_rows.append(
                        (state.round_id, state.game_id, player_id, team_id, side)
                    )
            else:
                participant_rows.append((state.round_id, state.game_id, None, team_id, side))

    cast_rows: list[tuple[Any, ...]] = []
    for record in sorted(
        cast_records,
        key=lambda item: (item.round_key, _sort_moment(item.timestamp), item.grid_event_id),
    ):
        state = rounds[record.round_key]
        game = games_by_id.get(state.game_id, {})
        map_id = game.get("map_id") or None
        seconds = 0.0
        if record.timestamp is not None:
            reference = state.freezetime_end or state.started_at
            if reference is not None:
                seconds = (record.timestamp - reference).total_seconds()
        geometry = geometries.get(map_id or "")
        zone_id = (
            assign_zone(geometry, record.x, record.y)
            if geometry is not None and record.x is not None and record.y is not None
            else OTHER_ZONE_ID
        )
        cast_rows.append(
            (
                record.grid_event_id or None,
                state.round_id,
                state.game_id,
                map_id,
                state.series_id,
                record.player_id,
                record.team_id,
                state.sides.get(record.team_id) or record.side or "unknown",
                record.agent,
                record.ability_id,
                classify_ability(record.ability_id),
                classify_phase(seconds),
                seconds,
                record.x,
                record.y,
                zone_id,
                state.circuit,
                state.patch,
                supplements.get(record.grid_event_id),
            )
        )

    plant_rows: list[tuple[Any, ...]] = []
    for plant_record in sorted(
        plant_records,
        key=lambda item: (item.round_key, _sort_moment(item.timestamp), item.player_id),
    ):
        state = rounds[plant_record.round_key]
        game = games_by_id.get(state.game_id, {})
        map_id = game.get("map_id") or None
        geometry = geometries.get(map_id or "")
        site = (
            assign_zone(geometry, plant_record.x, plant_record.y)
            if geometry is not None and plant_record.x is not None and plant_record.y is not None
            else OTHER_ZONE_ID
        )
        plant_rows.append(
            (
                state.round_id,
                state.game_id,
                map_id,
                plant_record.team_id,
                plant_record.player_id,
                state.sides.get(plant_record.team_id) or "unknown",
                site,
                plant_record.x,
                plant_record.y,
                bool(state.winner_team_id and state.winner_team_id == plant_record.team_id),
                state.circuit,
            )
        )

    if target_db.exists():
        target_db.unlink()
    connection = connect(str(target_db))
    try:
        create_schema(connection)
        insert_rows(connection, "series", _meta_rows("series", series_rows))
        insert_rows(connection, "games", _meta_rows("games", game_rows))
        insert_rows(connection, "teams", _meta_rows("teams", team_rows))
        insert_rows(connection, "players", _meta_rows("players", player_rows))
        insert_rows(connection, "rounds", round_rows)
        insert_rows(connection, "round_participants", participant_rows)
        insert_rows(connection, "casts", cast_rows)
        insert_rows(connection, "plants", plant_rows)
    finally:
        connection.close()

    cast_ids = {row[0] for row in cast_rows if row[0]}
    matched = len(cast_ids & set(supplements))
    return IngestReport(
        series=len(series_rows),
        games=len(game_rows),
        rounds=len(round_rows),
        casts=len(cast_rows),
        plants=len(plant_rows),
        supplements_matched=matched,
        unmatched_supplements=len(supplements) - matched,
        unmapped_abilities=unmapped_ability_ids(
            record.ability_id for record in cast_records if record.ability_id
        ),
    )
