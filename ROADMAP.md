# Project Roadmap

Phased delivery plan for the **Cloud9 x JetBrains: Sky's The Limit Hackathon 2026** Category 1 (VALORANT / Game Changers) tactical scouting web application. See [SPEC.md](SPEC.md) for product requirements and [ANSWERS.md](ANSWERS.md) for settled design decisions.

---

## Phase 1: Data Contract, Offline Python Pipeline & Synthetic Fixtures

### Outcome

A reproducible, fully tested Python preprocessing pipeline in PyCharm 2026.3 (`src/c9_scout/`) backed by local DuckDB, shared GRID-world map-zone JSON schemas (`lotus`, `haven`, `pearl`), an exact distinct-round static JSON export contract, and a deterministic synthetic GRID fixture suite that runs in CI and fresh clones without the 2 GB licensed dataset.

### Included work

- Root Python package setup (`pyproject.toml`, `uv`, `duckdb`, `zstandard`, `pydantic`, `pytest`, `ruff`, `mypy`) aligned with PyCharm's root `PYTHON_MODULE`.
- Shared map geometry schema and v0 synthetic-aligned callout polygons (`shared/maps/{lotus,haven,pearl}.json`) with strict point-in-polygon + `Other` fallback.
- Deterministic ability taxonomy (`Placeable` default, `Recon`, `Smoke`, `Stall`, `Flash`, `Other`), 4-bucket phase classifier (`< 0s`, `0–20s`, `20–45s`, `> 45s`), and 3-tier confidence guardrail (`>= 20`, `10–19`, `< 10` rounds).
- Stage 1 streaming `.jsonl.zst` + `meta/*.csv` + supplement ingest into local gitignored `.duckdb` (including `round_participants` for unbiased `n_rounds` denominators and plant-site post-plant win attribution).
- Stage 2 DuckDB → compact per-map static JSON exporter (`index.json` + `maps/{lotus,haven,pearl}.json`) with automated QA gate (`>= 95%` named-zone coverage, site-plant alignment, unmapped ability report, `< 2 MB` size budget, zero raw coordinates).
- Pure-Python synthetic GRID fixture generator (`tests/fixtures/synthetic_grid.py`) and full unit + E2E test suite.

### Dependencies and risks

- **Prerequisite:** Branch decision for Phase 1 relative to uncommitted `Q-012` spec edits on `spec-cat1-scouting` (commit & PR `spec-cat1-scouting` first, then branch from `main`).
- **Risk:** Real GRID `.jsonl.zst` field edge cases won't be exercised until Phase 2. Mitigated by grounding event parsing directly in [docs/recon/cat1-data-recon.md](docs/recon/cat1-data-recon.md) and isolating parser adapters behind unit tests.
- **No external dataset blocker:** Real 2 GB GRID clone is deferred to Phase 2.

### Exit criteria

- `uv run ruff check src tests`, `uv run ruff format --check src tests`, `uv run mypy src tests`, and `uv run pytest` all pass green.
- `c9-scout build` runs end-to-end on synthetic `.jsonl.zst` fixtures, passes the QA gate (`>= 95%` coverage, `< 2 MB` bundle, zero raw coordinates), and outputs exact distinct-round counts for NRG Lotus defence Vyse, Cloud9 self-scout, Game Changers, and all 3 confidence tiers.
- Zero `.duckdb`, `.zst`, `.jsonl`, or `data/derived/` files tracked by git.

### Validation

- Automated: `ruff`, `mypy`, `pytest` (unit + E2E synthetic build + negative QA tests).
- Manual: PyCharm 2026.3 interpreter + test runner check and DuckDB table inspection.

---

## Phase 2: Real-Data GRID Calibration & Full-Corpus Verification

### Outcome

The real 857-series GRID starter dataset is processed locally (gitignored) into DuckDB; Lotus, Haven, and Pearl callout polygons are calibrated from real cast, bomb-plant, and freezetime-spawn point clouds to pass `>= 95%` named-zone coverage; the real NRG Lotus defence Vyse insight card is verified on real numbers; and the production `data/derived/` static JSON bundle passes the `< 2 MB` budget check.

### Included work

- Clone `cloud9esports/stl-hackathon-2026-grid-starter` locally outside git tracking.
- Run parallel Stage 1 ingest over all 857 VALORANT series into local `.duckdb` and reconcile any real-feed schema or unmapped `target.id` ability edge cases.
- Run point-cloud calibration scripts (casts, bomb plants, freezetime spawns) in PyCharm to refine the ~10–14 community-callout polygons in `shared/maps/{lotus,haven,pearl}.json` (`calibration_status: "grid_857_series"`).
- Verify `>= 95%` named-zone coverage, site-plant cluster alignment, exact NRG Lotus defence Vyse counts, and `< 2 MB` total JSON payload size across Lotus, Haven, and Pearl.
- Export a committed synthetic demo JSON bundle (generated strictly from synthetic fixtures, zero GRID data) for out-of-the-box local frontend development.

### Dependencies and risks

- **Prerequisite:** Phase 1 merged and local clone of `stl-hackathon-2026-grid-starter` (~2 GB).
- **Risk:** Distinct-round per-cell aggregates across all 857 series may approach the `< 2 MB` budget; if so, tighten sparse encoding or drop unused breakdown sub-objects on suppressed `< 10` round cells (which the UI hides anyway).
- **Risk:** Licensing boundary — verify `git status` and `.gitignore` ensure zero GRID-derived files enter git history.

### Exit criteria

- All 3 core maps pass `>= 95%` named-zone coverage and site-plant alignment QA on the full 857-series dataset.
- Total real `data/derived/` JSON bundle is `< 2 MB` with zero raw coordinate fields.
- Verified real-data printout of the NRG Lotus defence Vyse insight card matches direct DuckDB SQL queries.

### Validation

- Automated: Phase 1 test suite + `c9-scout qa` green on real local `.duckdb` and `data/derived/`.
- Manual: Visual scatter-plot QA overlay of calibrated polygons vs. cast/plant clusters (local only, never committing raw points) and PyCharm DataGrip/SQL spot-check of NRG Lotus Vyse & Cloud9 rounds.

---

## Phase 3: Static React/TypeScript Web Application

### Outcome

A complete, responsive, coach-ready static web application (`web/`) built with Vite, React, TypeScript, and Tailwind CSS (`pnpm`) implementing Utility Placement Scouting (Tab 1), Plant-Site Context with 1-click cross-link (Tab 2), Opponent vs. Cloud9 Self-Scouting mode toggle, Game Changers filter, custom shared-coordinate schematic SVG maps, 5-step single-hue blue heatmaps, 3-tier sample-size guardrails, and pinned Evidence Cards.

### Included work

- Scaffold `web/` with Vite + React + TypeScript + Vitest + Playwright/Testing Library (`pnpm`).
- Shared-coordinate SVG map renderer consuming `shared/maps/{lotus,haven,pearl}.json` directly (zero Riot art), with 5-step discrete blue ramp (`0–<10%`, `10–<25%`, `25–<50%`, `50–<75%`, `75–100%`), fixed legend, diagonal hatch pattern for `10–19` round low-sample tier, blank shading for `< 10` rounds, and clickable `Other` fallback pill below the legend.
- Global filter bar: Mode toggle (Opponent Scouting / Cloud9 Self-Scouting), Game Changers filter, Map (Lotus, Haven, Pearl), Team, Side, Player/Agent, Ability Class (`Placeable` default) / specific Ability, Phase (`All`, `Pre-round`, `Early`, `Mid`, `Late`), and Patch.
- Pinned side-panel Evidence Card (stacked below map on narrow screens), auto-selecting the highest-share zone on load/filter change: headline claim with hard count, context chips, 4-segment phase strip (`k of n rounds`), ranked ability horizontal bars grouped by class, and evidence footer with amber "Low sample" badge / `< 10` suppression view.
- Plant-Site Context tab rendering A/B/C site plant shares (`n` plants, share %, post-plant win/loss) on the same schematic SVG + 1-click jump button to Utility tab filtered for that map and side.
- Build-time dataset switch: defaults to committed synthetic fixtures for fresh clones, and bundles local gitignored `data/derived/` when building for the live judge deployment.

### Dependencies and risks

- **Prerequisite:** Phase 1 static JSON contract (Phase 2 real aggregates needed for real-data visual tuning, though Phase 3 can start cleanly on synthetic fixtures).
- **Risk:** Visual contrast or cramped layout on 1280px judge viewports; verify dark-UI blue ramp and amber badge accessibility (WCAG AA contrast).

### Exit criteria

- `pnpm --dir web lint`, `pnpm --dir web typecheck`, `pnpm --dir web test`, and `pnpm --dir web build` pass green.
- All `SPEC.md` UI requirements verified end-to-end against both synthetic fixtures and local real `data/derived/` aggregates.

### Validation

- Automated: TypeScript typecheck, ESLint, Vitest component/state tests (3-tier guardrails, auto-selected top zone, `Other` pill inspection, GC denominator isolation, Plant-site → Utility 1-click jump), and production static build check.
- Manual: Live browser walkthrough on desktop + narrow viewports checking NRG Lotus defence Vyse, Cloud9 self-scout, Game Changers filter, low-sample hatched state, and suppressed `< 10` round state.

---

## Phase 4: Polish, Deployment & Hackathon Submission Package

### Outcome

A judge-ready public submission before **Wed 13 Jan 2027, 6:00am AEDT**: live Cloudflare Pages demo URL serving coarse pre-aggregated stats only, clean public GitHub repository with synthetic fixtures and complete run/methodology/tooling docs, polished `AI_SHOWCASE.md` bonus-prize narrative with JetBrains Air/PyCharm/Junie screenshots, and a scripted 3-minute YouTube demo video.

### Included work

- Settle remaining `MAP.md` Fog items: product name, visual identity tokens (final blue ramp & amber contrast hexes), and deterministic anti-strat / Cloud9 self-scout callout phrasing (zero chatbot UI).
- Direct CLI deploy script (`wrangler pages deploy web/dist`) building from local gitignored `data/derived/` without committing GRID-derived files to git.
- Update `README.md` with architecture overview, synthetic quickstart, local GRID pipeline build steps, methodology write-up, and JetBrains tooling explanation.
- Finalize `AI_SHOWCASE.md` Summary narrative and capture remaining PyCharm / JetBrains Air screenshots in `docs/showcase/`.
- Script and record the <= 3-minute public YouTube demo video aligned to all five equal judging criteria (Technological Implementation, Design, Potential Impact, Quality of the Idea, Presentation).

### Post-v1 Stretch Gate (Optional)

- Only after Phases 1–4 are verified with comfortable schedule margin: calibrate additional competitive maps beyond Lotus, Haven, and Pearl using the exact same `shared/maps/*.json` workflow. Operator/sniper profiler stays out of scope unless a separate weapon-state spike succeeds.

### Dependencies and risks

- **Prerequisite:** Phases 1–3 merged and verified on real GRID data.
- **Risk:** Post-judging cleanup — remember to tear down or switch the Cloudflare Pages deployment to synthetic-fixture mode after the judging window closes (4 Feb 2027 AEDT) per `Q-009`.

### Exit criteria

- Live Cloudflare Pages URL loads cleanly with zero console errors, zero raw coordinates in network payloads, and full interactive functionality across Lotus, Haven, and Pearl.
- Public repo has detectable open-source `LICENSE`, `.idea/` evidence, `AI_SHOWCASE.md`, passing CI/local gate on synthetic fixtures, and working YouTube demo link submitted on Devpost.
