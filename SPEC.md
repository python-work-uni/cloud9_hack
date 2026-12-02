# Specification

## Destination

Build a Category 1 (VALORANT / Game Changers) tactical scouting web application for Cloud9 coaches and analysts for the **Cloud9 x JetBrains: Sky's The Limit Hackathon 2026** (submission deadline: Wed 13 Jan 2027, 6:00am AEDT). The product turns official GRID match feeds into visual, evidence-backed utility placement scouting—showing where opponents and Cloud9 itself cast placeable and tactical utility by named map zone and round phase—paired with a plant-site context view and a Cloud9 self-scouting mode toggle.

Planning and v1 execution stop at a working, judge-accessible **live hosted static web application** (plus reproducible local repo instructions) covering the **core 3 maps** (**Lotus, Haven, Pearl** — 71% of Cloud9's rounds in the dataset), powered by pre-aggregated scouting outputs generated offline by a Python pipeline developed in PyCharm. Remaining competitive maps sit behind an explicit post-v1 stretch gate, and the Operator/sniper profiler remains out of scope for v1.

## Success criteria

- [ ] **Offline pipeline reproducibility:** A Python pipeline developed in PyCharm ingests the local GRID starter dataset (857 VALORANT series) and emits compact, pre-aggregated scouting artifacts covering Lotus, Haven, and Pearl without parsing `.zst` files at request time.
- [ ] **Deterministic test suite:** Automated tests run cleanly against small synthetic fixtures committed to the repository, without requiring the 2 GB licensed GRID dataset to be present in CI or a fresh clone.
- [ ] **End-to-end tactical insight card:** At least one real-data utility scouting view (starting with NRG Lotus defence, Vyse) renders zone-level shares on an original schematic map alongside a full evidence card showing team, agent/player, map, side, phase window, `n` casts, `n` rounds, `n` games, patch range, and a confidence / low-sample note.
- [ ] **Two modes, one engine:** Coaches can switch between **Opponent Scouting** (full corpus, any team) and **Cloud9 Self-Scouting** (identifying Cloud9's own repeatable utility habits), and filter by **Game Changers** without breaking denominators.
- [ ] **Plant-site context tab:** A second tab surfaces bomb-plant distributions across named sites on Lotus, Haven, and Pearl to contextualize utility setups.
- [ ] **Honest visual & statistical guardrails:** Every displayed tendency surfaces its sample size (`n`), suppresses or flags under-sampled cells below the configured threshold, never implies exact ability landing pixels from caster coordinates, and uses no chatbot prompt interface.
- [ ] **Judge-ready delivery:** The static web app is publicly accessible via a live URL serving pre-aggregated stats only (no raw GRID feeds redistributed), and the public GitHub repository contains open-source licensing, run/build instructions, JetBrains project evidence (`.idea/`, `AI_SHOWCASE.md`), and a 3-minute YouTube demo video before the deadline.

## In scope

- **Core slice — Utility Placement & Ability Analysis:** Zone-based utility heatmaps (community-callout polygons on original schematic SVG maps) with 4 round-phase buckets (`Pre-round < 0s`, `Early 0–20s`, `Mid 20–45s`, `Late > 45s`), all abilities tagged by tactical class (`Placeable` selected by default, plus `Recon`, `Smoke`, `Stall`, `Flash`), and structured evidence cards.
- **Secondary tab — Plant-site context:** Named A/B/C site plant-share breakdown (`n` plants, share %, post-plant round outcome) rendered on the same schematic SVG with a 1-click jump back to the Utility tab filtered for that map and side.
- **Scouting modes & filters:** Opponent Scouting vs. Cloud9 Self-Scouting toggle; dynamic filters for opponent/team, map (Lotus, Haven, Pearl in v1), player, agent, side, ability/class, phase window, patch, and Game Changers.
- **Offline Python data pipeline:** Streaming parser into a local gitignored DuckDB intermediate store (`.duckdb`) followed by zone QA checks and compact per-map static JSON export (`< 2 MB` total), built and tested in PyCharm.
- **Static React/TypeScript web frontend:** Interactive schematic SVG zone maps, filter controls, 3-tier sample-size guardrails, pinned side-panel evidence cards (phase strip + ranked ability bars), and plant-site context tab consuming pre-aggregated JSON.
- **Synthetic test fixtures:** Small, non-licensed fixtures committed to git so unit tests, UI tests, and fresh local clones run deterministically without the licensed GRID dataset.
- **Hackathon submission artifacts:** `AI_SHOWCASE.md` workflow log with IDE/Air/Junie evidence, README run instructions, methodology/tooling write-up, and demo video support.

## Out of scope

- **Operator Tendency & Sniper Profiler (Blueprint 2):** Deferred until after v1 utility scouting works end-to-end; requires a separate weapon/inventory state spike.
- **Chatbot or free-text prompt UI:** Explicitly rejected by Category 1 judging guidance and recon findings.
- **Per-pixel ability landing reconstruction:** GRID records caster position (plus supplement aim/velocity), not final landing coordinates; zone-level aggregation is the honest ceiling.
- **Maps outside Lotus, Haven, and Pearl in v1:** Held behind a stretch gate after v1 is verified end-to-end.
- **Game Changers as a separate first-class product mode:** Only 9 GC series exist (2026-only); handled strictly as a filter.
- **Live runtime backend or `.zst` streaming server:** Excluded in favor of offline preprocessing + static web delivery.
- **Redistributing raw GRID feeds or Riot IP assets:** Raw `.zst`/`.jsonl`/derived raw event dumps are gitignored and never published; map visuals use original schematics only.

## Requirements

- **Zone-first spatial model:** Author **~10–14 tactical community-callout polygons per map** (sites, mains, links/mids, spawns) for Lotus, Haven, and Pearl in a single shared JSON geometry file per map stored in **GRID world coordinates**—calibrated from GRID cast, bomb-plant, and freezetime-spawn point clouds (zero Riot artwork) and consumed by both Python point-in-polygon assignment and React schematic SVG rendering for 1:1 alignment. Assign casts via strict point-in-polygon with an explicit `Other` fallback bucket, gated by a **>= 95% named-zone coverage QA check** so outputs read in honest coach language (e.g. `"trapwire on A Main in 14 of 22 defensive rounds"`).
- **Evidence card & 3-tier sample-size guardrail:** Every scouting view and takeaway must carry team, player/agent, map, side, phase window, `n` casts, `n` rounds, `n` games, patch range, and confidence tier: `>= 20` rounds renders normally; `10–19` rounds renders a muted heatmap with an explicit low-sample warning banner; `< 10` rounds suppresses claims and heatmap shading, showing raw counts only.
- **Evidence card layout & visual encoding:** The evidence card is a pinned side panel beside the schematic map (stacked below it on narrow screens), ordered as headline claim with hard count, context chips, phase breakdown, ability breakdown, and evidence footer. Zone colour and the headline percentage encode **share of rounds** (rounds with at least one matching cast in the zone ÷ rounds analysed) on **5 discrete absolute steps** (`0–<10%`, `10–<25%`, `25–<50%`, `50–<75%`, `75–100%`) of a single-hue blue ramp with a fixed legend. The `10–19` round tier uses a desaturated, diagonally hatched fill plus an amber "Low sample" badge; the `< 10` round tier shows no heat fill and no breakdowns. The phase breakdown is a 4-segment strip with a `k of n rounds` count per segment; the ability breakdown is ranked horizontal bars grouped by tactical class, each with its own hard count.
- **Phase axis & ability taxonomy:** Preserve `seconds_into_round` across 4 buckets (`Pre-round < 0s`, `Early 0–20s`, `Mid 20–45s`, `Late > 45s`) and map GRID ability IDs to tactical classes (`Placeable` default-selected, `Recon`, `Smoke`, `Stall`, `Flash`, `Other`).
- **Two-stage offline pipeline (DuckDB -> static JSON):** Stream all 857 VALORANT series into a local gitignored `.duckdb` analytical store, verify zone coverage (`>= 95%`), and export compact per-map static JSON (`< 2 MB` total) into gitignored `data/derived/`.
- **Zero raw or derived GRID data in git:** Keep `stl-hackathon-2026-grid-starter/`, `*.zst`, `*.jsonl`, `*.parquet`, `*.sqlite`, `*.duckdb`, and `data/derived/` strictly out of git (per GRID starter repo terms). Deploy the live judge demo via direct CLI build (Cloudflare Pages or Vercel) for the judging window only, serving coarse zone-level summaries with zero row-level events or raw coordinates; commit only synthetic fixtures to GitHub.
- **JetBrains toolchain integration:** Develop and validate Python pipeline and project workflows in PyCharm 2026.3 with JetBrains Air and Junie, keeping `.idea/` (excluding `workspace.xml` and `shelf/`) and `AI_SHOWCASE.md` up to date.

## Constraints

- **Deadline:** Submission closes **Wed 13 Jan 2027, 6:00am AEDT** (Devpost).
- **Riot IP policy:** Original names, schematic artwork, and presentation only; no Riot map images or trademarked assets.
- **GRID data licensing:** Official starter dataset is licensed and must never be committed to the public repository.
- **GitHub branch protection:** `main` requires pull requests (`GH013` blocks direct pushes); all work happens on topic branches with human PR review and merge.
- **Local dataset prerequisite:** The real GRID starter dataset (`stl-hackathon-2026-grid-starter`, ~2 GB) is not yet present on this Windows workspace and must be cloned locally before running the real-data preprocessing pipeline.
