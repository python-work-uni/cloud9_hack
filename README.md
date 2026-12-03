# Cloud9 VALORANT Tactical Scouting

**Cloud9 x JetBrains: Sky's The Limit Hackathon 2026 · Category 1 (VALORANT / Game Changers)**

This project is building an evidence-backed scouting tool for VALORANT coaches and analysts. The
planned product focuses on utility placement by map zone and round phase, with plant-site context
and Cloud9 self-scouting.

> **Current status — 3 December 2026:** Phase 1 is complete: the offline Python data pipeline,
> shared synthetic map zones, deterministic synthetic GRID-style fixtures, and QA checks are in
> this repository. Real-data calibration, the web application, deployment, and the demo are still
> pending. There is no live demo URL or video yet.

## What works today

The current implementation is a local, offline pipeline—not a web application. It can ingest a
GRID-style dataset into DuckDB, assign ability casts to named map zones, aggregate scouting data,
export static JSON, and run quality checks. The committed fixtures are synthetic and let you run
the complete pipeline without the licensed GRID dataset.

The map geometries for **Lotus, Haven, and Pearl** are marked `synthetic_v0`; they have not yet been
calibrated against the full GRID corpus. The real-data work is Phase 2. A static coaching UI is
planned for Phase 3, and hosting and the submission demo are Phase 4 work. These are roadmap goals,
not features available in this repository today.

## Quickstart: synthetic data

Requirements: Python 3.12 or newer and [`uv`](https://docs.astral.sh/uv/). Run these commands from
the repository root. They generate local files under the ignored `build/` directory.

```shell
uv sync --dev

# Generate a local synthetic dataset using the committed fixture builder.
uv run python -c "from tests.fixtures.synthetic_grid import build_dataset; build_dataset('build/synthetic-grid')"

# Ingest, export and run the QA gate end to end.
uv run c9-scout build --dataset build/synthetic-grid --db build/synthetic.duckdb --out build/derived

# Run the deterministic test suite.
uv run pytest -q
```

The build writes `index.json`, per-map JSON files, and `qa_report.json` under `build/derived/`.
The synthetic build covers all three maps and its QA report should have `passed: true`. The current
test suite contains 81 passing test items. You can inspect the other CLI commands with
`uv run c9-scout --help`.

## Real GRID data

The official licensed GRID starter dataset is not included in this repository and is not required
for the synthetic quickstart. Phase 2 is planned to calibrate the maps and reconcile real-feed
details. Once you have obtained the dataset under its terms, the current CLI accepts it as a local
dataset root:

```shell
uv run c9-scout build --dataset stl-hackathon-2026-grid-starter --db build/grid.duckdb --out data/derived
```

**Real-data execution and calibration are not yet verified.** Do not commit the licensed starter
dataset, raw events, DuckDB files, or GRID-derived exports. The repository ignores the expected
local dataset and generated-data paths; check `git status` before publishing any artifacts.

## Architecture and methodology

The pipeline has two offline stages:

1. **Ingest:** stream compressed GRID event feeds and metadata into a local DuckDB database.
2. **Export and QA:** aggregate the database into compact static JSON and check named-zone
   coverage, plant-site alignment, bundle size, ability mapping, and that raw coordinates are not
   present in the exported bundle.

The shared map definitions in `shared/maps/` are used for point-to-zone assignment and are intended
to support a future visual frontend. The current pipeline records the **caster's location**; it does
not determine an ability's exact landing point. Scouting counts use distinct rounds so rounds with
no casts remain in the denominator. The data contract also defines four round-phase buckets and
three sample-size tiers: normal at 20 or more rounds, low-sample at 10–19, and suppressed below 10.
These are data and QA foundations; the planned heatmaps and evidence cards are not implemented yet.

## JetBrains tools

The project setup includes PyCharm 2026.3. JetBrains Air is configured for custom Antigravity and
Hermes agent sessions, and Junie has been used for selected project reviews, decisions, and
documentation. The workflow record in [`AI_SHOWCASE.md`](AI_SHOWCASE.md) distinguishes direct tool
use from work where no IDE-integrated action was involved.

## Repository guide

- `src/c9_scout/` — Python ingest, geometry, taxonomy, export, QA, and CLI.
- `shared/maps/` — shared Lotus, Haven, and Pearl zone definitions (`synthetic_v0`).
- `tests/` — deterministic synthetic fixtures and automated tests.
- `SPEC.md`, `ROADMAP.md`, and `TASKS.md` — product requirements, delivery phases, and current
  implementation status.
- `docs/recon/` and `docs/acceptance/` — data reconnaissance and Phase 1 acceptance criteria.
- `AI_SHOWCASE.md` — JetBrains and AI-agent workflow record.

## Hackathon deliverables

- **Live application:** not yet available; the frontend and deployment are planned for Phases 3–4.
- **Demo video:** not yet available.
- **Project license:** [MIT](LICENSE) for the code and project files covered by that license.
  GRID data has separate licensing terms and is not included or relicensed here.
- **Riot/VALORANT assets:** this project uses original schematic zone definitions, not Riot map
  artwork.

See [`hackathon-info.md`](hackathon-info.md) for the category and judging context. The hackathon
submission deadline is 13 January 2027, 6:00 am AEDT.