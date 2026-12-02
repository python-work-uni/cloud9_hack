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

## Q-008: Minimum sample-size threshold and low-n UI behavior

- **Resolved:** 2026-12-02
- **Answer:** Enforce a **3-tier sample-size guardrail** based on analyzed rounds (`n_rounds`):
  - **`>= 20` rounds (Normal):** Render full zone heatmap and tactical claims normally with standard sample-size metadata.
  - **`10–19` rounds (Low-n warning):** Render a muted heatmap accompanied by an explicit low-sample warning banner so coaches can inspect emerging patterns without mistaking them for established habits.
  - **`< 10` rounds (Suppressed):** Suppress tactical claims and heatmap shading entirely, displaying only the raw cast/round count and an insufficient-sample explanation.
- **Rationale:** Recon findings F3 and F4 showed that opponent × map × agent × side cells thin out quickly and `< ~20 rounds` is anecdote rather than reliable scouting evidence. A 3-tier model prevents judges from triggering misleading claims on tiny cells while preserving visibility into 10–19 round emerging samples.
- **Evidence:** User decision during `/spec` advance (2026-12-02); `docs/recon/cat1-data-recon.md` (Findings F3, F4).
- **Consequences:** Partially unblocks `Q-012` (evidence card layout and visual encoding); static aggregate payloads must always carry `n_rounds`, `n_casts`, and `n_games` alongside every filterable cell so the UI enforces thresholds deterministically.
- **Revisit when:** Real full-corpus counts across the 857 series show the 10 / 20 round cutoffs either over-suppress key VCT/GC filters or still allow noisy claims.

## Q-009: Pre-aggregated data contract, GRID publishing rules, and hosting platform

- **Resolved:** 2026-12-02
- **Answer:** Package pre-aggregated zone-level statistics as **compact per-map static JSON files (`< 2 MB` total)** written strictly into gitignored `data/derived/` (never committed to git, public or private). Deploy the compiled static frontend + coarse zone-summary JSON via **direct CLI build to Cloudflare Pages or Vercel for the hackathon judging window only** (no raw coordinates, no row-level events, no downloadable raw feeds, torn down or switched to synthetic mode post-judging). Commit only **small synthetic fixtures** to the public GitHub repository so local builds and tests work out of the box.
- **Rationale:** Primary-source review of `cloud9esports/stl-hackathon-2026-grid-starter` confirms GRID data is proprietary: participants are explicitly permitted to use it to build, demo, and show results/charts/demos to judges during the hackathon, and explicitly prohibited from committing raw or extracted/derived data files (`.zst`, `.jsonl`, `.parquet`, `.sqlite`, etc.) to any git repository. Direct CLI deployment keeps GRID-derived aggregates completely out of git history while still delivering a fast 1-click live demo for judges.
- **Evidence:** User decision during `/spec` advance (2026-12-02); `cloud9esports/stl-hackathon-2026-grid-starter` README/license summary; `.gitignore` rules.
- **Consequences:** Public repo README must document both synthetic-fixture mode (zero setup) and local GRID pipeline build steps; deploy script must build from local `data/derived/` outside git; exact host choice (Cloudflare Pages vs. Vercel) and exact JSON field schema will be finalized in `/plan`.
- **Revisit when:** Hackathon organizers clarify stricter limits on temporary live demo hosting of aggregated charts, in which case fall back to synthetic-only hosted preview + local real-data demo video.

## Q-010: Offline pipeline intermediate storage engine

- **Resolved:** 2026-12-02
- **Answer:** Use a local, gitignored **DuckDB database (`.duckdb`)** as the intermediate analytical store inside the Python preprocessing pipeline, with a dedicated export step emitting the static per-map JSON bundles for the frontend.
- **Rationale:** Streaming 857 `.jsonl.zst` series takes ~6–8 minutes in parallel; materializing normalized tables (`series`, `games`, `rounds`, `casts`, `plants`, `rosters`) once into a single local `.duckdb` file enables sub-second analytical `GROUP BY` aggregations, calibration QA queries, and direct SQL inspection inside PyCharm / DataGrip without re-streaming raw feeds.
- **Evidence:** User decision during `/spec` advance (2026-12-02); `docs/recon/cat1-data-recon.md` (Finding F5 and Product implications); `.gitignore` (`*.duckdb`).
- **Consequences:** Python pipeline splits cleanly into two stages: (1) ingest `.jsonl.zst` -> `.duckdb` and (2) zone assignment + QA checks + aggregate export `.duckdb` -> static JSON; `duckdb` is added as a Python dependency.
- **Revisit when:** DuckDB introduces unexpected Windows/PyCharm packaging friction (fallback: SQLite).

## Q-011: Phase window buckets and v1 ability taxonomy

- **Resolved:** 2026-12-02
- **Answer:** Ship **4 round-phase buckets**—**Pre-round (`< 0s`)**, **Early (`0–20s`)**, **Mid (`20–45s`)**, and **Late (`> 45s`)**—and ingest **all abilities tagged by tactical class** (`Placeable`, `Recon`, `Smoke`, `Stall`, `Flash`, plus `Other`), with **`Placeable` selected by default** in the UI.
- **Rationale:** Recon finding F2 proved 24.6% of casts occur before freezetime ends (`< 0s`), and the Category 1 brief explicitly highlights `0–20s` vs. `20–40s` timing windows and prioritizes placeable sentinel utility first followed by recon, smokes, reactive stall, and flashes. Defaulting to `Placeable` keeps the landing view laser-focused while letting coaches and judges inspect any utility class without re-running the pipeline.
- **Evidence:** User decision during `/spec` advance (2026-12-02); `docs/recon/cat1-data-recon.md` (Findings F1, F2); `hackathon-info.md` (Category 1 blueprint and judge examples).
- **Consequences:** Unblocks `Q-012` (evidence card layout and visual encoding); pipeline requires a deterministic, versioned ability-ID-to-class mapping table tested against real GRID `target.id` values (with explicit handling for unmapped abilities).
- **Revisit when:** Full-corpus timing histograms reveal a significantly better mid/late split boundary than 45s.

## Q-012: Evidence card layout and visual encoding

- **Resolved:** 2026-12-02
- **Answer:** Render the evidence card as a **pinned side panel** to the right of the schematic map (stacked below the map on narrow screens), always visible and updated when a zone is selected. Zone colour and the headline percentage both encode **share of rounds** (rounds with at least one matching cast in the zone ÷ rounds analysed under the current filters).
  - **Card order (top to bottom):** (1) headline claim with a hard count, e.g. `A Main: 14 of 22 rounds (64%)`; (2) context chips for team, player/agent, map, side, and phase window; (3) phase breakdown; (4) ability breakdown; (5) evidence footer with `n` casts, `n` rounds, `n` games, patch range, and the confidence-tier note.
  - **Colour scale:** **5 discrete steps** (`0–<10%`, `10–<25%`, `25–<50%`, `50–<75%`, `75–100%`) on a **single-hue blue** ramp over a dark UI, with a fixed legend. Bins are absolute, so one colour means the same percentage range under every filter.
  - **Confidence-tier styling:** `>= 20` rounds uses the full ramp; `10–19` rounds uses a **desaturated fill with a diagonal hatch pattern** plus an amber **"Low sample" badge** on the card (alongside the `Q-008` warning banner); `< 10` rounds draws zones with no heat fill and replaces the headline and both breakdowns with the raw cast/round counts and the insufficient-sample explanation. The tier is set by the `n_rounds` of the current filter cell, so it applies to the whole map view rather than zone by zone.
  - **Breakdown layout:** a **4-segment phase strip** (`Pre-round`, `Early`, `Mid`, `Late`), each segment showing its own `k of n rounds` count and shaded on the same 5-step scale, above **ranked horizontal bars per ability grouped by tactical class**, each bar carrying its own hard count.
- **Rationale:** A pinned panel means no zone colour is ever on screen without its denominator, which is the "no naked percentages" rule from the recon and the "evidence behind every tendency" expectation in the Category 1 brief. Share of rounds matches the brief's "75/100 rounds" phrasing and the `n_rounds`-based tiers from `Q-008`, and one player repeating an ability in a single round cannot inflate it. Discrete absolute bins are easier to read off large flat polygons than a gradient and stay comparable across filters. Hatching marks the low-n tier without relying on colour alone, so faded colours are not misread as lower percentages. A strip plus bars keeps a hard count on every row; a phase × ability matrix would split cells below the sample thresholds.
- **Evidence:** User decision via Junie question form (2026-12-02); `docs/recon/cat1-data-recon.md` (Findings F2, F4, F6; Product implication 2); `hackathon-info.md` (Category 1 expected capabilities and judge examples); `ANSWERS.md` (`Q-008`, `Q-011`).
- **Consequences:** Clears the `MAP.md` frontier. Per-map JSON must carry, for every filter cell and zone, the count of rounds with at least one matching cast, split by phase bucket and by ability; these are distinct-round counts that cannot be summed across filter dimensions in the browser, so the pipeline must pre-compute them per cell and the `< 2 MB` budget from `Q-009` has to be re-checked against that. Phase segments are not a stacked 100% bar, because one round can contain casts in several phases. Exact hex values for the blue ramp and the amber badge are set with the visual identity work (still in Fog). Left for `/plan`: the card's default state before any zone is selected, and how the `Other` bucket is listed.
- **Revisit when:** Real full-corpus shares cluster inside one or two bins (retune the bin edges), the per-cell distinct-round counts push the JSON past `< 2 MB`, or the visual identity work picks a brand hue that fails contrast on the dark UI.

## Q-013: Plant-site context tab scope and cross-linking

- **Resolved:** 2026-12-02
- **Answer:** Render a **named site plant-share breakdown** (A / B / C site shares, `n` plants, and post-plant round outcome) directly on the **same schematic SVG** used by the Utility tab (sharing the same global team/map/side/GC/patch filters), plus a **1-click jump action** back to the Utility tab pre-filtered for that map and side to inspect the corresponding setups.
- **Rationale:** Reusing the shared `Q-007` site polygons keeps the two tabs visually unified and eliminates duplicate map geometry, while the 1-click cross-link turns passive plant stats into an active coaching workflow (e.g., spotting a heavy Lotus C-site plant tendency and immediately inspecting C-side defence or post-plant utility).
- **Evidence:** User decision during `/spec` advance (2026-12-02); `docs/recon/cat1-data-recon.md` (Finding F7); `ANSWERS.md#q-007-zone-granularity-and-authoring-workflow-per-map`.
- **Consequences:** Pre-aggregated per-map JSON must include site-level plant counts and post-plant win counts keyed by the same map/team/GC/patch filter dimensions; frontend URL/filter state must support deep-linking between Tab 2 (Plant-site context) and Tab 1 (Utility placement).
- **Revisit when:** Post-plant round-winner attribution in the GRID feed shows missing edge cases requiring simplified plant-count-only display.
