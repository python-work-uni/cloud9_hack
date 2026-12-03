"""DuckDB schema for the Stage 1 analytical store.

The store is a local, gitignored intermediate (``*.duckdb``). It holds the replayed
round skeleton plus casts and plants, so Stage 2 can answer every filter with SQL
instead of re-parsing ``.zst`` feeds.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

import duckdb

SCHEMA_SQL: tuple[str, ...] = (
    """
    CREATE TABLE series (
        series_id VARCHAR PRIMARY KEY,
        circuit VARCHAR,
        patch VARCHAR,
        event_name VARCHAR
    )
    """,
    """
    CREATE TABLE games (
        game_id VARCHAR PRIMARY KEY,
        series_id VARCHAR,
        map_id VARCHAR
    )
    """,
    """
    CREATE TABLE teams (
        team_id VARCHAR PRIMARY KEY,
        name VARCHAR
    )
    """,
    """
    CREATE TABLE players (
        player_id VARCHAR PRIMARY KEY,
        name VARCHAR,
        team_id VARCHAR
    )
    """,
    """
    CREATE TABLE rounds (
        round_id VARCHAR,
        game_id VARCHAR,
        map_id VARCHAR,
        series_id VARCHAR,
        circuit VARCHAR,
        patch VARCHAR,
        winner_team_id VARCHAR,
        PRIMARY KEY (game_id, round_id)
    )
    """,
    """
    CREATE TABLE round_participants (
        round_id VARCHAR,
        game_id VARCHAR,
        player_id VARCHAR,
        team_id VARCHAR,
        side VARCHAR
    )
    """,
    """
    CREATE TABLE casts (
        grid_event_id VARCHAR,
        round_id VARCHAR,
        game_id VARCHAR,
        map_id VARCHAR,
        series_id VARCHAR,
        player_id VARCHAR,
        team_id VARCHAR,
        side VARCHAR,
        agent VARCHAR,
        ability_id VARCHAR,
        ability_class VARCHAR,
        phase VARCHAR,
        seconds_into_round DOUBLE,
        x DOUBLE,
        y DOUBLE,
        zone_id VARCHAR,
        circuit VARCHAR,
        patch VARCHAR,
        supplement_quality VARCHAR
    )
    """,
    """
    CREATE TABLE plants (
        round_id VARCHAR,
        game_id VARCHAR,
        map_id VARCHAR,
        team_id VARCHAR,
        player_id VARCHAR,
        side VARCHAR,
        site VARCHAR,
        x DOUBLE,
        y DOUBLE,
        won_round BOOLEAN,
        circuit VARCHAR
    )
    """,
)

TABLE_COLUMNS: dict[str, tuple[str, ...]] = {
    "series": ("series_id", "circuit", "patch", "event_name"),
    "games": ("game_id", "series_id", "map_id"),
    "teams": ("team_id", "name"),
    "players": ("player_id", "name", "team_id"),
    "rounds": ("round_id", "game_id", "map_id", "series_id", "circuit", "patch", "winner_team_id"),
    "round_participants": ("round_id", "game_id", "player_id", "team_id", "side"),
    "casts": (
        "grid_event_id",
        "round_id",
        "game_id",
        "map_id",
        "series_id",
        "player_id",
        "team_id",
        "side",
        "agent",
        "ability_id",
        "ability_class",
        "phase",
        "seconds_into_round",
        "x",
        "y",
        "zone_id",
        "circuit",
        "patch",
        "supplement_quality",
    ),
    "plants": (
        "round_id",
        "game_id",
        "map_id",
        "team_id",
        "player_id",
        "side",
        "site",
        "x",
        "y",
        "won_round",
        "circuit",
    ),
}


def connect(db_path: str, *, read_only: bool = False) -> duckdb.DuckDBPyConnection:
    """Open (or create) the DuckDB store."""
    return duckdb.connect(db_path, read_only=read_only)


def create_schema(connection: duckdb.DuckDBPyConnection) -> None:
    """Drop and recreate every analytical table, in dependency-free order."""
    for table in TABLE_COLUMNS:
        connection.execute(f"DROP TABLE IF EXISTS {table}")
    for statement in SCHEMA_SQL:
        connection.execute(statement)


def insert_rows(
    connection: duckdb.DuckDBPyConnection,
    table: str,
    rows: Sequence[Sequence[Any]] | Iterable[Sequence[Any]],
) -> int:
    """Bulk-insert rows into one analytical table in its declared column order."""
    columns = TABLE_COLUMNS[table]
    materialised = [tuple(row) for row in rows]
    if not materialised:
        return 0
    placeholders = ", ".join("?" for _ in columns)
    column_list = ", ".join(columns)
    connection.executemany(
        f"INSERT INTO {table} ({column_list}) VALUES ({placeholders})",
        materialised,
    )
    return len(materialised)


def table_exists(connection: duckdb.DuckDBPyConnection, table: str) -> bool:
    """Return True when ``table`` is present in the current database."""
    rows = connection.execute(
        "SELECT 1 FROM information_schema.tables WHERE table_name = ?", [table]
    ).fetchall()
    return bool(rows)
