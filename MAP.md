# Wayfinder Map

## Destination

See [SPEC.md](SPEC.md#destination).

## Frontier

- None.

## Blocked

- None.

## Fog

- Deterministic anti-strat and Cloud9 self-scout callout phrasing (surfacing quotable tactical takeaways without introducing a chatbot UI).
- Product name, visual identity, and 3-minute YouTube demo narrative tailored to the five equal judging criteria.
- Stretch-gate criteria and prioritization for adding maps beyond Lotus, Haven, and Pearl if v1 lands ahead of schedule.

## Completed

- [x] [Hackathon category and core product slice](ANSWERS.md#q-001-hackathon-category-and-core-product-slice) (`Q-001`) - Category 1 (VAL/GC); utility placement core + plant-site context tab + Cloud9 self-scouting toggle + Game Changers filter; Operator slice deferred.
- [x] [Zone naming and map artwork policy](ANSWERS.md#q-002-zone-naming-and-map-artwork-policy) (`Q-002`) - Community-callout named zones drawn on original schematic maps to satisfy Riot IP rules and GRID caster-position limits.
- [x] [Delivery format for judges](ANSWERS.md#q-003-delivery-format-for-judges) (`Q-003`) - Live hosted static web app serving pre-aggregated stats only, paired with local repo run instructions.
- [x] [Architecture and tech stack](ANSWERS.md#q-004-architecture-and-tech-stack) (`Q-004`) - Python offline pipeline in PyCharm + static React/TypeScript web frontend with custom schematic SVG maps.
- [x] [v1 map coverage stopping point](ANSWERS.md#q-005-v1-map-coverage-stopping-point) (`Q-005`) - Core 3 maps (Lotus, Haven, Pearl — 71% of Cloud9 rounds) for v1, with remaining maps behind a stretch gate.
- [x] [GRID dataset handling and test fixtures](ANSWERS.md#q-006-grid-dataset-handling-and-test-fixtures) (`Q-006`) - Clone real GRID starter data locally (gitignored) for offline preprocessing, plus small synthetic fixtures committed in git for deterministic tests.
- [x] [Zone granularity and authoring workflow per map](ANSWERS.md#q-007-zone-granularity-and-authoring-workflow-per-map) (`Q-007`) - ~10–14 tactical callout polygons/map in shared GRID-world JSON (data-driven scatter calibration), strict point-in-polygon + `Other` bucket gated at >= 95% coverage.
- [x] [Minimum sample-size threshold and low-n UI behavior](ANSWERS.md#q-008-minimum-sample-size-threshold-and-low-n-ui-behavior) (`Q-008`) - 3-tier guardrail: `>= 20` rounds normal, `10–19` rounds low-n warning + muted heatmap, `< 10` rounds suppressed (raw count only).
- [x] [Pre-aggregated data contract, GRID publishing rules, and hosting platform](ANSWERS.md#q-009-pre-aggregated-data-contract-grid-publishing-rules-and-hosting-platform) (`Q-009`) - Gitignored per-map static JSON (`< 2 MB` total) deployed via direct CLI to Cloudflare Pages or Vercel for judging only; public repo ships synthetic fixtures only.
- [x] [Offline pipeline intermediate storage engine](ANSWERS.md#q-010-offline-pipeline-intermediate-storage-engine) (`Q-010`) - Local gitignored DuckDB (`.duckdb`) intermediate analytical store exporting static JSON.
- [x] [Phase window buckets and v1 ability taxonomy](ANSWERS.md#q-011-phase-window-buckets-and-v1-ability-taxonomy) (`Q-011`) - 4 buckets (`< 0s`, `0–20s`, `20–45s`, `> 45s`) + all abilities tagged by class with `Placeable` default-selected.
- [x] [Evidence card layout and visual encoding](ANSWERS.md#q-012-evidence-card-layout-and-visual-encoding) (`Q-012`) - Pinned side-panel card (claim, chips, phase strip, ability bars, evidence footer); zones coloured by share of rounds on a 5-step single-hue blue scale; low-n tier hatched with an amber badge.
- [x] [Plant-site context tab scope and cross-linking](ANSWERS.md#q-013-plant-site-context-tab-scope-and-cross-linking) (`Q-013`) - Named site plant shares (`n` plants, post-plant outcome) on the same schematic SVG + 1-click jump back to Utility tab.
