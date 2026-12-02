# Project Tasks

Phase 1 (Data Contract, Offline Python Pipeline & Synthetic Fixtures) is complete and
validated; see [ROADMAP.md](ROADMAP.md) and [SPEC.md](SPEC.md). Phase 2 is the next stage.

## Current phase

None. Phase 1 is finished; Phase 2 (real-data GRID calibration and full-corpus
verification) starts only after the Phase 1 pull request merges.

## Completed

### Phase 1: Data Contract, Offline Python Pipeline & Synthetic Fixtures

Acceptance criteria and the criterion-to-test map live in
[docs/acceptance/phase1-acceptance.md](docs/acceptance/phase1-acceptance.md). All 49
criteria (76 pytest items) pass.

- [x] **T1.1 — Scaffold root Python project (`c9_scout`) and local validation gate**
  - `pyproject.toml` (Python 3.12, `uv`, `duckdb`, `zstandard`, `pydantic`, `pytest`,
    `ruff`, `mypy`, `c9-scout` CLI script), `src/c9_scout/__init__.py`, `tests/__init__.py`,
    committed `uv.lock`, and PyCharm `PYTHON_MODULE` pointing at the uv interpreter.
  - Validation: `uv sync --dev`, `uv run c9-scout --help`, `uv run ruff check src tests`,
    `uv run mypy src tests`.

- [x] **T1.2 — Shared GRID-world map geometry JSONs and strict point-in-polygon assignment**
  - `src/c9_scout/models.py` (Pydantic schema), `shared/maps/{lotus,haven,pearl}.json`
    (12/12/11 zones, `calibration_status: "synthetic_v0"`), and
    `src/c9_scout/geometry.py` (ray casting, inclusive boundaries, priority/file-order
    tie-breaking, `other` fallback, site-polygon coverage helper).
  - Validation: `uv run pytest tests/test_geometry.py`.

- [x] **T1.3 — Ability taxonomy, 4-bucket phase classifier, and 3-tier confidence rules**
  - `src/c9_scout/taxonomy.py`: six tactical classes with the nine recon-observed ability
    ids mapped (plus common ids for Phase 2 reconciliation), `pre`/`early`/`mid`/`late`
    boundaries, and `suppressed`/`low_sample`/`normal` tiers with unmapped-id reporting.
  - Validation: `uv run pytest tests/test_taxonomy.py`.

- [x] **T1.4 — DuckDB schema and Stage 1 streaming GRID ingest**
  - `src/c9_scout/db.py` (`series`, `games`, `teams`, `players`, `rounds`,
    `round_participants`, `casts`, `plants`) and `src/c9_scout/ingest.py`: in-memory
    `.jsonl.zst` streaming, `meta/*.csv`, supplement left-join by `grid_event_id`, round
    replay, `circuit` tagging, unbiased `n_rounds` denominators and post-plant outcomes.
  - Validation: `uv run pytest tests/test_ingest.py`.

- [x] **T1.5 — Stage 2 static JSON exporter, QA verifier, and CLI**
  - `src/c9_scout/export.py` (deterministic `index.json` + per-map bundles with 10-int
    zone tuples and plant-site shares), `src/c9_scout/qa.py` (>= 95% coverage, site-plant
    alignment, unmapped abilities, < 2 MB budget, zero raw coordinates), and
    `src/c9_scout/cli.py` (`ingest`, `export`, `qa`, `build`).
  - Validation: `uv run pytest tests/test_export.py tests/test_qa.py`.

- [x] **T1.6 — Deterministic synthetic GRID fixture builder and full E2E acceptance suite**
  - `tests/fixtures/synthetic_grid.py` writes real compressed feeds and `meta/*.csv`
    covering NRG Lotus defence (22 rounds, multi-phase, zero-cast rounds), Cloud9 VCT
    self-scout, Cloud9 Game Changers (14 rounds), Sentinels Haven suppressed (8 rounds),
    ~2% `Other` casts, Lotus plants on A/B/C, and negative low-coverage/oversized QA cases.
  - Validation: `uv run ruff check src tests`, `uv run ruff format --check src tests`,
    `uv run mypy src tests`, `uv run pytest -v` (76 passed). `git status` tracks no
    `.zst`, `.jsonl`, `.duckdb` or `data/derived/` file.

## Deferred manual validation

- PyCharm 2026.3 visual confirmation of the interpreter, pytest runner and DuckDB table
  inspection (the committed `.idea/` module now points at `.venv`, but the IDE walkthrough
  itself is manual).
- Visual inspection of the `synthetic_v0` callouts against community conventions; the real
  calibration is Phase 2 work.
