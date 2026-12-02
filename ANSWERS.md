# Wayfinder Answers

## Q-001: Hackathon category and core product slice

- **Resolved:** 2026-12-02
- **Answer:** Target **Category 1 (VAL/GC)** with **Utility Placement & Ability Analysis (Slice A)** as the core product, **plant-site context** as a second tab, **Cloud9 self-scouting** as a mode toggle, and **Game Changers** as a filter. Defer the Operator/sniper profiler slice until after utility scouting works end-to-end.
- **Rationale:** Recon of all 28 Cloud9 series proved 48,647 ability casts with 100% caster positions and 99.8% supplement join coverage, plus 1,018 bomb plants. By contrast, Operator angle-holding requires unproven weapon/inventory state tracking, and GC has only 9 series (2026-only), making it too thin for a standalone mode.
- **Evidence:** `docs/recon/cat1-data-recon.md` (Findings F1–F7 and Decisions section); `hackathon-info.md` (Category 1 brief).
- **Consequences:** All v1 schema, UI tabs, and evidence cards center on utility casts and plant-site context; full-corpus processing (857 series) is required so opponent cells have valid sample sizes; Operator work stays out of scope for v1.
- **Revisit when:** v1 utility scouting is complete and verified end-to-end, and a separate weapon-state spike proves Operator holding can be extracted reliably.

## Q-002: Zone naming and map artwork policy

- **Resolved:** 2026-12-02
- **Answer:** Use **community-callout names** for map zones and render all maps as **original schematic artwork** (never Riot map images or assets).
- **Rationale:** GRID records caster position rather than final ability landing coordinates, making per-pixel landing heatmaps misleading. Named zones turn raw `(x, y)` coordinates into quotable coach language while original schematics keep the project compliant with Riot's developer IP rules.
- **Evidence:** `docs/recon/cat1-data-recon.md` (Finding F6, Product implications, Decisions); `hackathon-info.md` (Riot IP rule).
- **Consequences:** Zone polygons must be authored and calibrated per map; opens `Q-007` (zone granularity and authoring workflow) and blocks `Q-013` (plant-site tab mapping).
- **Revisit when:** Never (hard Riot IP constraint and GRID feed limitation).

## Q-003: Delivery format for judges

- **Resolved:** 2026-12-02
- **Answer:** Deliver a **live hosted static web application** (serving pre-aggregated scouting statistics only, with no raw GRID files) alongside **local repository run/build instructions** and the required 3-minute YouTube demo video.
- **Rationale:** Judges evaluate Design (20%) and Potential Impact (20%) under tight time limits and may test via a single click or judge from description + video. A static live demo removes server uptime risk and login/install friction while keeping local reproducibility for code review.
- **Evidence:** User decision during `/spec` (2026-12-02); `hackathon-info.md` ("What to submit" and Judging criteria).
- **Consequences:** No live backend server is needed at judging time; requires verifying GRID starter dataset terms for hosting pre-aggregated zone counts (`Q-009`) and enforcing strict `.gitignore` separation of raw data.
- **Revisit when:** GRID license terms prohibit hosting even pre-aggregated zone statistics, in which case fall back to local-only web app + recorded demo.

## Q-004: Architecture and tech stack

- **Resolved:** 2026-12-02
- **Answer:** Use a **Python offline preprocessing pipeline** (developed and run in PyCharm 2026.3) that exports compact pre-aggregated data consumed by a **static React + TypeScript web frontend** with custom schematic SVG maps.
- **Rationale:** Keeps heavy streaming `.jsonl.zst` parsing and data modeling squarely in Python/PyCharm (strong JetBrains tool evidence for Stage One and Technological Implementation), while React/TypeScript + custom SVG gives full visual control for interactive callout heatmaps and coach-friendly Design polish.
- **Evidence:** User decision during `/spec` (2026-12-02); `AI_SHOWCASE.md` (PyCharm 2026.3 + Air setup).
- **Consequences:** Repository will contain two cleanly separated units (Python pipeline + static web app) joined by a versioned pre-aggregated data contract (`Q-009`); intermediate local store choice (`Q-010`) remains to be finalized.
- **Revisit when:** Client-side filtering over static aggregates proves too large or slow for the full 857-series corpus.

## Q-005: v1 map coverage stopping point

- **Resolved:** 2026-12-02
- **Answer:** Scope v1 to the **core 3 maps — Lotus, Haven, and Pearl** (71% of Cloud9's rounds in the dataset), placing all remaining competitive maps behind an explicit post-v1 stretch gate.
- **Rationale:** Because callout polygons and schematic SVGs must be hand-authored and calibrated per map, capping v1 at the three highest-volume Cloud9 maps maximizes accuracy and visual polish before the 13 Jan 2027 deadline without risking half-finished maps.
- **Evidence:** User decision during `/spec` (2026-12-02); `docs/recon/cat1-data-recon.md` (Next steps: Lotus, Haven, Pearl = 71% of C9 rounds).
- **Consequences:** v1 success criteria, zone authoring (`Q-007`), schematic SVGs, and plant-site context (`Q-013`) target Lotus, Haven, and Pearl first; UI should clearly indicate covered maps rather than showing broken empty maps.
- **Revisit when:** Core 3 maps pass end-to-end verification with comfortable schedule margin before submission.

## Q-006: GRID dataset handling and test fixtures

- **Resolved:** 2026-12-02
- **Answer:** Clone the real **GRID starter dataset locally** (outside git tracking) to run the offline preprocessing pipeline, and commit **small synthetic fixtures** in the repository for deterministic automated tests.
- **Rationale:** Licensed GRID feeds (~2 GB) cannot be committed to the public repository and are not yet cloned in this Windows workspace (`d:\Downloads\`). Synthetic fixtures let tests and UI development run cleanly on any machine or CI environment while real GRID data powers the production scouting aggregates.
- **Evidence:** User decision during `/spec` (2026-12-02); workspace check confirming `d:\Downloads\stl-hackathon-2026-grid-starter` is absent; `.gitignore` GRID exclusion rules.
- **Consequences:** Pipeline code must accept a configurable dataset root path and validate against both synthetic fixtures (in tests) and the local GRID clone (for real aggregate generation).
- **Revisit when:** Never (required by GRID licensing and repo portability).

## Q-007: Zone granularity and authoring workflow per map

- **Resolved:** 2026-12-02
- **Answer:** Author **~10–14 tactical callout polygons per map** (sites, mains, links/mids, and spawns) for Lotus, Haven, and Pearl in a **single shared JSON geometry file per map** expressed in **GRID world coordinates**, calibrated from real GRID cast, bomb-plant, and freezetime-spawn point clouds (no Riot artwork). Assign casts via **strict point-in-polygon** with an explicit `Other` fallback bucket, gated by a **>= 95% named-zone coverage QA check** (plus site-polygon alignment against bomb-plant clusters).
- **Rationale:** ~10–14 tactical zones preserve coach-legible distinctions (e.g., A Main vs. A Site vs. C Link) without fracturing sample sizes into noisy micro-callout cells. Driving both Python point-in-polygon assignment and React schematic SVG rendering from the same GRID-world JSON guarantees 1:1 data-to-visual alignment and avoids tracing Riot art. An explicit `Other` bucket with a >= 95% coverage gate keeps percentages honest while forcing tight polygon calibration.
- **Evidence:** User decision during `/spec` advance (2026-12-02); `docs/recon/cat1-data-recon.md` (Findings F4, F6, F7; Product implications).
- **Consequences:** Unblocks `Q-013` (plant-site context tab scope and cross-linking); Python pipeline requires a calibration/QA verification check reporting named-zone coverage (`>= 95%` pass threshold) and site-plant hit rate; React SVG renderer derives its viewBox transform directly from the shared map JSON.
- **Revisit when:** Real-data calibration on Lotus, Haven, or Pearl shows a specific map needs slightly outside 10–14 zones to hit >= 95% coverage or keep major tactical lanes distinct.
