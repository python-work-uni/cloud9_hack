"""Deterministic synthetic GRID dataset builder for the Phase 1 end-to-end suite.

The builder writes *real* ``.jsonl.zst`` feeds and ``meta/*.csv`` files, never the
licensed GRID corpus. It owns its ground truth: ``build_dataset`` returns the exact
distinct-round counts and confidence tiers the export must produce, so the E2E tests
check the pipeline against declared numbers rather than against itself.

Coverage plan (``docs/acceptance/phase1-acceptance.md`` AC-43 … AC-49):

* NRG Lotus defence Vyse, 22 rounds — multi-phase round, zero-cast rounds, normal tier.
* Cloud9 Lotus self-scout, 12 rounds — low-sample tier.
* Cloud9 Game Changers Pearl, 14 rounds — ``gc`` circuit, low-sample tier.
* Sentinels Haven, 8 rounds — suppressed tier.
* Three ``Other`` casts (≈2% of 163), and Lotus plants on A, B and C.
* Negative QA fixtures: a sub-95% coverage dataset and an oversized bundle.
"""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import zstandard

REPO_ROOT = Path(__file__).resolve().parents[2]
MAPS_DIR = REPO_ROOT / "shared" / "maps"
BASE_TIMESTAMP = datetime(2025, 1, 18, 10, 0, 0, tzinfo=UTC)
ROUND_SECONDS = 100.0
OVERSIZED_PADDING_BYTES = 2 * 1024 * 1024 + 1024
OTHER_POSITION = (99999.0, 99999.0)


@dataclass(frozen=True)
class _Team:
    team_id: str
    name: str


@dataclass(frozen=True)
class _Game:
    game_id: str
    series_id: str
    circuit: str
    patch: str
    event_name: str
    map_id: str
    defence: _Team
    attack: _Team
    rounds: int
    base: datetime
    defence_player: str
    attack_player: str


@dataclass(frozen=True)
class _CastPlan:
    side: str
    zone_id: str
    offset: float
    agent: str
    ability_id: str
    position: tuple[float, float] | None = None


@dataclass(frozen=True)
class _PlantPlan:
    zone_id: str
    offset: float


def _stamp(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _zone_center(map_id: str, zone_id: str) -> tuple[float, float]:
    payload = json.loads((MAPS_DIR / f"{map_id}.json").read_text(encoding="utf-8"))
    for zone in payload["zones"]:
        if zone["id"] == zone_id:
            vertices = zone["polygon"]
            xs = [float(vertex[0]) for vertex in vertices]
            ys = [float(vertex[1]) for vertex in vertices]
            return (sum(xs) / len(xs), sum(ys) / len(ys))
    raise KeyError(f"{map_id} has no zone {zone_id}")


def _tier(n_rounds: int) -> str:
    if n_rounds < 10:
        return "suppressed"
    if n_rounds < 20:
        return "low_sample"
    return "normal"


@dataclass
class _FixtureBuilder:
    """Accumulates events and the declared ground truth for one dataset tree."""

    events: list[dict[str, Any]] = field(default_factory=list)
    supplements: list[dict[str, Any]] = field(default_factory=list)
    series: list[dict[str, str]] = field(default_factory=list)
    games: list[dict[str, str]] = field(default_factory=list)
    teams: dict[str, str] = field(default_factory=dict)
    players: dict[str, tuple[str, str]] = field(default_factory=dict)
    team_rounds: dict[tuple[str, str], set[str]] = field(default_factory=dict)
    zone_rounds: dict[tuple[str, str, str], set[str]] = field(default_factory=dict)
    _cast_sequence: int = 0

    def _register_game(self, game: _Game) -> None:
        self.series.append(
            {
                "series_id": game.series_id,
                "circuit": game.circuit,
                "patch": game.patch,
                "event_name": game.event_name,
            }
        )
        self.games.append(
            {"game_id": game.game_id, "series_id": game.series_id, "map_id": game.map_id}
        )
        for team in (game.defence, game.attack):
            self.teams[team.team_id] = team.name
        self.players[game.defence_player] = ("Defence One", game.defence.team_id)
        self.players[game.attack_player] = ("Attack One", game.attack.team_id)

    def _round_id(self, game: _Game, index: int) -> str:
        return f"{game.game_id}-r{index}"

    def _record_round(self, team: _Team, side: str, round_id: str) -> None:
        self.team_rounds.setdefault((team.team_id, side), set()).add(round_id)

    def _record_zone(self, team: _Team, side: str, zone_id: str, round_id: str) -> None:
        self.zone_rounds.setdefault((team.team_id, side, zone_id), set()).add(round_id)

    def play_round(
        self,
        game: _Game,
        index: int,
        casts: list[_CastPlan],
        plants: list[_PlantPlan],
    ) -> None:
        round_id = self._round_id(game, index)
        freezetime_end = game.base + timedelta(seconds=ROUND_SECONDS * index)
        defence_won = index % 2 == 1
        winner = game.defence if defence_won else game.attack

        self._record_round(game.defence, "defence", round_id)
        self._record_round(game.attack, "attack", round_id)

        self.events.append(
            {
                "event_type": "game-started-round",
                "series_id": game.series_id,
                "game_id": game.game_id,
                "round_id": round_id,
                "timestamp": _stamp(freezetime_end - timedelta(seconds=60)),
                "teams": [
                    {"team_id": game.defence.team_id, "side": "defence"},
                    {"team_id": game.attack.team_id, "side": "attack"},
                ],
            }
        )
        self.events.append(
            {
                "event_type": "round-ended-freezetime",
                "game_id": game.game_id,
                "round_id": round_id,
                "timestamp": _stamp(freezetime_end),
            }
        )

        for cast in casts:
            team = game.defence if cast.side == "defence" else game.attack
            player_id = game.defence_player if cast.side == "defence" else game.attack_player
            position = cast.position or _zone_center(game.map_id, cast.zone_id)
            self._cast_sequence += 1
            grid_event_id = f"{game.game_id}-c{self._cast_sequence:03d}"
            self.events.append(
                {
                    "event_type": "player-used-ability",
                    "series_id": game.series_id,
                    "game_id": game.game_id,
                    "round_id": round_id,
                    "timestamp": _stamp(freezetime_end + timedelta(seconds=cast.offset)),
                    "player_id": player_id,
                    "team_id": team.team_id,
                    "agent": cast.agent,
                    "target": {"id": cast.ability_id},
                    "grid_event_id": grid_event_id,
                    "actor": {
                        "state": {"game": {"position": {"x": position[0], "y": position[1]}}}
                    },
                }
            )
            self.supplements.append(
                {
                    "event_type": "ability-supplement",
                    "grid_event_id": grid_event_id,
                    "quality": "ok",
                    "aim": {"yaw": 0.0},
                }
            )
            self._record_zone(team, cast.side, cast.zone_id, round_id)

        for plant in plants:
            position = _zone_center(game.map_id, plant.zone_id)
            self.events.append(
                {
                    "event_type": "player-completed-plantBomb",
                    "game_id": game.game_id,
                    "round_id": round_id,
                    "player_id": game.attack_player,
                    "team_id": game.attack.team_id,
                    "timestamp": _stamp(freezetime_end + timedelta(seconds=plant.offset)),
                    "actor": {
                        "state": {"game": {"position": {"x": position[0], "y": position[1]}}}
                    },
                }
            )

        self.events.append(
            {
                "event_type": "team-won-round",
                "game_id": game.game_id,
                "round_id": round_id,
                "team_id": winner.team_id,
                "timestamp": _stamp(freezetime_end + timedelta(seconds=90)),
            }
        )

    def expected_cell(
        self,
        *,
        game: _Game,
        side: str,
        agent: str,
        zone_id: str,
    ) -> dict[str, Any]:
        team = game.defence if side == "defence" else game.attack
        n_rounds = len(self.team_rounds[(team.team_id, side)])
        zone_rounds = len(self.zone_rounds.get((team.team_id, side, zone_id), set()))
        return {
            "map_id": game.map_id,
            "team_id": team.team_id,
            "team_name": team.name,
            "side": side,
            "agent": agent,
            "zone_id": zone_id,
            "n_rounds": n_rounds,
            "zone_rounds": zone_rounds,
            "tier": _tier(n_rounds),
        }

    def write_dataset(self, root: Path) -> None:
        (root / "val").mkdir(parents=True, exist_ok=True)
        (root / "meta").mkdir(parents=True, exist_ok=True)
        event_payload = "".join(json.dumps(event) + "\n" for event in self.events).encode("utf-8")
        (root / "val" / "events_fixture_grid.jsonl.zst").write_bytes(
            zstandard.ZstdCompressor().compress(event_payload)
        )
        supplement_payload = "".join(json.dumps(row) + "\n" for row in self.supplements).encode(
            "utf-8"
        )
        (root / "val" / "ability_fixture_supplement.jsonl.zst").write_bytes(
            zstandard.ZstdCompressor().compress(supplement_payload)
        )
        self._write_csv(
            root / "meta" / "series.csv",
            ["series_id", "circuit", "patch", "event_name"],
            self.series,
        )
        self._write_csv(root / "meta" / "games.csv", ["game_id", "series_id", "map_id"], self.games)
        self._write_csv(
            root / "meta" / "teams.csv",
            ["team_id", "name"],
            [{"team_id": key, "name": value} for key, value in sorted(self.teams.items())],
        )
        self._write_csv(
            root / "meta" / "players.csv",
            ["player_id", "name", "team_id"],
            [
                {"player_id": key, "name": value[0], "team_id": value[1]}
                for key, value in sorted(self.players.items())
            ],
        )

    @staticmethod
    def _write_csv(path: Path, header: list[str], rows: list[dict[str, str]]) -> None:
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=header)
        writer.writeheader()
        writer.writerows(rows)
        path.write_text(buffer.getvalue(), encoding="utf-8")


def _nrg_lotus_game() -> _Game:
    return _Game(
        game_id="g-nrg-lotus",
        series_id="s-nrg-vct",
        circuit="vct",
        patch="10.10",
        event_name="NRG vs Alpha",
        map_id="lotus",
        defence=_Team("nrg", "NRG"),
        attack=_Team("alpha", "Alpha"),
        rounds=22,
        base=BASE_TIMESTAMP,
        defence_player="nrg-vyse",
        attack_player="alpha-omen",
    )


def _cloud9_lotus_game() -> _Game:
    return _Game(
        game_id="g-c9-lotus",
        series_id="s-c9-vct",
        circuit="vct",
        patch="10.10",
        event_name="Cloud9 vs Bravo",
        map_id="lotus",
        defence=_Team("c9", "Cloud9"),
        attack=_Team("bravo", "Bravo"),
        rounds=12,
        base=BASE_TIMESTAMP + timedelta(days=1),
        defence_player="c9-vyse",
        attack_player="bravo-omen",
    )


def _cloud9_gc_pearl_game() -> _Game:
    return _Game(
        game_id="g-c9gc-pearl",
        series_id="s-c9gc",
        circuit="gc",
        patch="11.00",
        event_name="Cloud9 GC vs GC Rivals",
        map_id="pearl",
        defence=_Team("c9gc", "Cloud9 GC"),
        attack=_Team("gcr", "GC Rivals"),
        rounds=14,
        base=BASE_TIMESTAMP + timedelta(days=200),
        defence_player="c9gc-vyse",
        attack_player="gcr-omen",
    )


def _sentinels_haven_game() -> _Game:
    return _Game(
        game_id="g-sen-haven",
        series_id="s-sen-vct",
        circuit="vct",
        patch="10.09",
        event_name="Sentinels vs Charlie",
        map_id="haven",
        defence=_Team("sen", "Sentinels"),
        attack=_Team("cha", "Charlie"),
        rounds=8,
        base=BASE_TIMESTAMP + timedelta(days=30),
        defence_player="sen-vyse",
        attack_player="cha-omen",
    )


def _nrg_round_casts(index: int) -> list[_CastPlan]:
    if index == 1:
        return [
            _CastPlan("defence", "a_main", -4.0, "vyse", "razorvine"),
            _CastPlan("defence", "a_main", 5.0, "vyse", "razorvine"),
            _CastPlan("defence", "a_main", 30.0, "vyse", "razorvine"),
            _CastPlan("defence", "a_main", 50.0, "vyse", "razorvine"),
        ]
    if index in (7, 15):
        return []
    if index <= 20:
        return [
            _CastPlan("defence", "a_main", -3.0, "vyse", "razorvine"),
            _CastPlan("defence", "b_main", 6.0, "vyse", "shear"),
        ]
    return [_CastPlan("defence", "c_site", 25.0, "vyse", "razorvine")]


def _nrg_round_plants(index: int) -> list[_PlantPlan]:
    sites = {3: "a_site", 5: "b_site", 9: "c_site", 14: "a_site"}
    if index in sites:
        return [_PlantPlan(sites[index], 40.0)]
    return []


def _populate_main_builder() -> tuple[_FixtureBuilder, dict[str, _Game]]:
    builder = _FixtureBuilder()
    nrg = _nrg_lotus_game()
    cloud9 = _cloud9_lotus_game()
    gc = _cloud9_gc_pearl_game()
    sentinels = _sentinels_haven_game()
    for game in (nrg, cloud9, gc, sentinels):
        builder._register_game(game)

    for index in range(1, nrg.rounds + 1):
        alpha_casts = [_CastPlan("attack", "c_link", 2.0, "omen", "cloudburst")]
        if index == nrg.rounds:
            alpha_casts.extend(
                _CastPlan(
                    "attack",
                    "other",
                    1.0 + offset,
                    "omen",
                    "mystery-utility",
                    position=OTHER_POSITION,
                )
                for offset in range(3)
            )
        builder.play_round(
            nrg,
            index,
            _nrg_round_casts(index) + alpha_casts,
            _nrg_round_plants(index),
        )

    for index in range(1, cloud9.rounds + 1):
        casts = [
            _CastPlan("defence", "a_main", -3.0, "vyse", "razorvine"),
            _CastPlan("defence", "b_main", 8.0, "vyse", "shear"),
            _CastPlan("attack", "b_site", 4.0, "omen", "cloudburst"),
        ]
        plants = [_PlantPlan("b_site", 40.0)] if index in (4, 9) else []
        builder.play_round(cloud9, index, casts, plants)

    for index in range(1, gc.rounds + 1):
        casts = [
            _CastPlan("defence", "b_main", -3.0, "vyse", "razorvine"),
            _CastPlan("defence", "a_main", 6.0, "vyse", "shear"),
            _CastPlan("attack", "connector", 3.0, "omen", "cloudburst"),
        ]
        plants = [_PlantPlan("a_site", 40.0)] if index == 2 else []
        if index == 5:
            plants.append(_PlantPlan("b_site", 55.0))
        builder.play_round(gc, index, casts, plants)

    for index in range(1, sentinels.rounds + 1):
        casts = []
        if index <= 6:
            casts.extend(
                [
                    _CastPlan("defence", "a_main", -3.0, "vyse", "razorvine"),
                    _CastPlan("defence", "b_main", 6.0, "vyse", "shear"),
                ]
            )
        casts.append(_CastPlan("attack", "c_long", 2.0, "omen", "cloudburst"))
        plants = []
        if index in (2, 4, 6):
            plants.append(_PlantPlan({2: "a_site", 4: "b_site", 6: "c_site"}[index], 40.0))
        builder.play_round(sentinels, index, casts, plants)

    return (builder, {"nrg": nrg, "cloud9": cloud9, "gc": gc, "sentinels": sentinels})


def _write_low_coverage_dataset(root: Path) -> Path:
    """One round, three casts, only one inside a named zone (coverage 0.33)."""
    builder = _FixtureBuilder()
    game = _Game(
        game_id="g-low-coverage",
        series_id="s-low-coverage",
        circuit="vct",
        patch="10.10",
        event_name="Low Coverage",
        map_id="lotus",
        defence=_Team("low-def", "Low Defence"),
        attack=_Team("low-atk", "Low Attack"),
        rounds=1,
        base=BASE_TIMESTAMP,
        defence_player="low-vyse",
        attack_player="low-omen",
    )
    builder._register_game(game)
    builder.play_round(
        game,
        1,
        [
            _CastPlan("defence", "a_site", -2.0, "vyse", "razorvine"),
            _CastPlan(
                "defence",
                "other",
                1.0,
                "vyse",
                "razorvine",
                position=OTHER_POSITION,
            ),
            _CastPlan(
                "defence",
                "other",
                2.0,
                "vyse",
                "razorvine",
                position=(OTHER_POSITION[0] + 1.0, OTHER_POSITION[1]),
            ),
        ],
        [],
    )
    builder.write_dataset(root)
    return root


def _write_oversized_bundle(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 1,
        "maps": [],
        "padding": "x" * OVERSIZED_PADDING_BYTES,
    }
    (root / "index.json").write_text(json.dumps(payload), encoding="utf-8")
    return root


def build_dataset(root: str | Path) -> dict[str, Any]:
    """Write the full synthetic fixture tree and return its declared ground truth."""
    dataset_root = Path(root)
    builder, games = _populate_main_builder()
    builder.write_dataset(dataset_root)

    expected = {
        "nrg_lotus_a_main": builder.expected_cell(
            game=games["nrg"], side="defence", agent="vyse", zone_id="a_main"
        ),
        "cloud9_lotus_a_main": builder.expected_cell(
            game=games["cloud9"], side="defence", agent="vyse", zone_id="a_main"
        ),
        "cloud9_gc_pearl_b_main": builder.expected_cell(
            game=games["gc"], side="defence", agent="vyse", zone_id="b_main"
        ),
        "sentinels_haven_a_main": builder.expected_cell(
            game=games["sentinels"], side="defence", agent="vyse", zone_id="a_main"
        ),
    }

    low_coverage = _write_low_coverage_dataset(dataset_root / "negative" / "low_coverage")
    oversized = _write_oversized_bundle(dataset_root / "negative" / "oversized_bundle")
    return {
        "dataset_root": dataset_root,
        "expected": expected,
        "negative_qa": {
            "low_coverage": {
                "dataset_root": str(low_coverage),
                "expected_coverage": 1 / 3,
            },
            "oversized_bundle": {
                "bundle_dir": str(oversized),
                "expected_bytes": OVERSIZED_PADDING_BYTES,
            },
        },
    }
