# Wayfinder Map

## Destination

See [SPEC.md](SPEC.md#destination).

## Frontier

- [ ] **Zone granularity and authoring workflow per map** (`Q-007`) - Decides the exact community-callout polygon set (8–12 starting target) and coordinate-to-polygon calibration workflow for Lotus, Haven, and Pearl so zone shares are accurate and coach-legible.
- [ ] **Minimum sample-size threshold and low-n UI behavior** (`Q-008`) - Sets the exact floor (recon flags `< ~20 rounds` as anecdote) and whether under-sampled filter cells show a warning badge, grey out, or suppress claims altogether.
- [ ] **Pre-aggregated data contract, GRID publishing rules, and hosting platform** (`Q-009`) - Defines the static JSON/artifact schema, payload size budget, hosting target (e.g. GitHub Pages, Cloudflare Pages, Vercel), and verifies that hosting pre-aggregated zone counts complies with the GRID starter dataset terms.
- [ ] **Offline pipeline intermediate storage engine** (`Q-010`) - Chooses between SQLite, DuckDB, or direct JSON export for the local Python preprocessing pipeline in PyCharm.
- [ ] **Phase window buckets and v1 ability taxonomy** (`Q-011`) - Locks the exact time windows (e.g. pre-round `< 0s`, early `0–20s`, mid/late `> 20s`) and which ability categories beyond placeable utility (recon, smokes, stall, flashes) ship in v1.

## Blocked

- [ ] **Evidence card layout and visual encoding** (`Q-012`) - Depends on **Minimum sample-size threshold and low-n UI behavior** (`Q-008`) and **Phase window buckets and v1 ability taxonomy** (`Q-011`).
- [ ] **Plant-site context tab scope and cross-linking** (`Q-013`) - Depends on **Zone granularity and authoring workflow per map** (`Q-007`).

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
