# Project Tasks

Active execution checklist for **Phase 1: Data Contract, Offline Python Pipeline & Synthetic Fixtures** (see [ROADMAP.md](ROADMAP.md) and [SPEC.md](SPEC.md)).

## Current phase

Acceptance criteria for T1.1–T1.6 are encoded in [docs/acceptance/phase1-acceptance.md](docs/acceptance/phase1-acceptance.md). The suite is red by design until `/implement` lands the pipeline modules.

- [ ] **T1.1 — Scaffold root Python project (`c9_scout`) and local validation gate**
  - Scope: Add `pyproject.toml` (Python 3.12, `uv`, `duckdb`, `zstandard`, `pydantic`, `pytest`, `ruff`, `mypy`, `c9-scout` CLI script), `src/c9_scout/__init__.py`, and `tests/__init__.py` aligned with PyCharm's root `PYTHON_MODULE`.
  - Acceptance criteria: `SPEC.md` Offline pipeline reproducibility & JetBrains toolchain integration — fresh environment installs cleanly via `uv sync --dev` and exposes `c9-scout --help`.
  - Automated validation: `uv sync --dev`, `uv run ruff check src tests`, `uv run mypy src tests`, `uv run c9-scout --help`.
  - Manual validation: Verify PyCharm 2026.3 recognizes the `uv` interpreter and `pytest` runner.
  - Dependencies or blockers: Confirm branch strategy for uncommitted `Q-012` spec edits on `spec-cat1-scouting` before creating the Phase 1 implementation branch.

- [ ] **T1.2 — Define shared GRID-world map geometry JSONs & strict point-in-polygon assignment**
  - Scope: Create Pydantic schema (`src/c9_scout/models.py`), `shared/maps/{lotus,haven,pearl}.json` (~12–13 tactical callout polygons per map in GRID world coordinates, `calibration_status: "synthetic_v0"`), and `src/c9_scout/geometry.py` (ray-casting + boundary inclusion + priority tie-breaking + `"other"` fallback + site-polygon matcher).
  - Acceptance criteria: `SPEC.md` Zone-first spatial model (`Q-007`) — single shared JSON per map validates cleanly and assigns interior, boundary, overlapping-edge, and exterior (`"other"`) coordinates deterministically.
  - Automated validation: `uv run pytest tests/test_geometry.py`.
  - Manual validation: Inspect polygon IDs/names for Lotus (A/B/C), Haven (A/B/C), and Pearl (A/B) against community callout conventions.
  - Dependencies or blockers: Depends on T1.1.

- [ ] **T1.3 — Implement ability taxonomy, 4-bucket phase classifier, and 3-tier confidence rules**
  - Scope: Implement `src/c9_scout/taxonomy.py` mapping GRID `target.id` ability IDs to `placeable`, `recon`, `smoke`, `stall`, `flash`, `other` (with unmapped-ID reporting), classifying `seconds_into_round` into `pre` (`< 0s`), `early` (`0–20s`), `mid` (`20–45s`), `late` (`>= 45s`), and computing 3-tier confidence (`>= 20` `normal`, `10–19` `low_sample`, `< 10` `suppressed`).
  - Acceptance criteria: `SPEC.md` Phase axis & ability taxonomy (`Q-011`) and 3-tier sample-size guardrail (`Q-008`).
  - Automated validation: `uv run pytest tests/test_taxonomy.py`.
  - Manual validation: None (fully covered by boundary unit tests).
  - Dependencies or blockers: Depends on T1.1.

- [ ] **T1.4 — Build DuckDB schema and Stage 1 streaming GRID ingest**
  - Scope: Implement `src/c9_scout/db.py` (`series`, `games`, `rounds`, `round_participants`, `casts`, `plants`) and `src/c9_scout/ingest.py` streaming `.jsonl.zst` (via `zstandard`) + `meta/*.csv` + optional ability supplements (`grid_event_id` left-join), replaying `game-started-round`, `round-ended-freezetime`, `team-won-round`, `player-used-ability`, and `player-completed-plantBomb` with `circuit` (`vct`/`gc`) tagging and semantic patch ordering.
  - Acceptance criteria: `SPEC.md` Two-stage offline pipeline (`Q-010`) and Recon F1–F7 semantics — zero `.zst` decompression to disk, `round_participants` preserves unbiased `n_rounds` denominators including zero-cast rounds, and bomb plants capture post-plant round outcomes.
  - Automated validation: `uv run pytest tests/test_ingest.py` (using synthetic `.jsonl.zst` inputs).
  - Manual validation: Inspect generated `.duckdb` tables in PyCharm / DuckDB CLI.
  - Dependencies or blockers: Depends on T1.1, T1.2, T1.3.

- [ ] **T1.5 — Build Stage 2 static JSON exporter, QA verifier, and CLI**
  - Scope: Implement `src/c9_scout/export.py` (DuckDB SQL `COUNT(DISTINCT round_id) FILTER (...)` emitting deterministic `index.json` + compact per-map `maps/{lotus,haven,pearl}.json` with 10-int `[r_all..c_late]` zone tuples and plant-site shares), `src/c9_scout/qa.py` (`>= 95%` named-zone coverage gate, site-plant alignment, unmapped ability report, `< 2 MB` size budget, zero raw coordinates assertion), and `src/c9_scout/cli.py` (`ingest`, `export`, `qa`, `build`).
  - Acceptance criteria: `SPEC.md` Pre-aggregated data contract (`Q-009`), Evidence card exact distinct-round counts (`Q-012`), Plant-site context (`Q-013`), and `>= 95%` coverage QA gate (`Q-007`).
  - Automated validation: `uv run pytest tests/test_export.py tests/test_qa.py`.
  - Manual validation: Inspect emitted `index.json`, `maps/lotus.json`, and `qa_report.json` to confirm human-readable schema and zero raw coordinates.
  - Dependencies or blockers: Depends on T1.2, T1.3, T1.4.

- [ ] **T1.6 — Create deterministic synthetic GRID fixture builder and full E2E acceptance suite**
  - Scope: Implement `tests/fixtures/synthetic_grid.py` generating real `.jsonl.zst` + `meta/*.csv` fixtures in `tmp_path` covering NRG Lotus defence Vyse (`>= 20` rounds, multi-phase casts in one round, zero-cast rounds), Cloud9 VCT self-scout, Cloud9 Game Changers (`10–19` rounds `low_sample`), Sentinels Haven suppressed cell (`< 10` rounds), controlled `Other` casts (~2%), plant-site wins/losses across A/B/C sites, and negative QA failure cases (`< 95%` coverage, oversized bundle). Add `tests/test_pipeline_e2e.py`.
  - Acceptance criteria: `SPEC.md` Deterministic test suite (`Q-006`) & End-to-end tactical insight card — full local gate (`ruff`, `mypy`, `pytest`) passes without the licensed 2 GB GRID dataset, output JSON is byte-for-byte deterministic, and `git status` confirms no `.zst`/`.jsonl`/`.duckdb`/`data/derived/` files are tracked.
  - Automated validation: `uv run ruff check src tests`, `uv run ruff format --check src tests`, `uv run mypy src tests`, `uv run pytest -v`.
  - Manual validation: Run `c9-scout build` smoke test in PyCharm, capture screenshot for `AI_SHOWCASE.md`, and verify clean `git status`.
  - Dependencies or blockers: Depends on T1.5.

## Completed

Move tasks here only after their acceptance criteria and required validation pass. Record skipped validation and residual risk instead of marking incomplete work done.
