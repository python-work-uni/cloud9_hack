# Category 1 data recon — what the GRID dataset can actually answer

**Date:** 2 Dec 2026 · **Branch:** `cat1-data-recon` · **Category:** 1 (VAL/GC)

Read-only recon of the official starter dataset
(`github.com/cloud9esports/stl-hackathon-2026-grid-starter`, cloned as a sibling of this repo,
2.0 GB on disk). No project code written yet. Purpose: decide the product slice from evidence,
not from the brief alone.

## Method

- Indexed `meta/*.csv` for teams, players, rosters, games.
- Streamed all 28 Cloud9 series (`val/events_*_grid.jsonl.zst`) plus their ability supplements,
  replaying round boundaries (`game-started-round`, `round-ended-freezetime`, `team-won-round`)
  to attach every `player-used-ability` cast to a game, round, side and seconds-into-round value.
- Parsed all `player-completed-plantBomb` events for site geometry.
- Full pass: 83 s for casts, 76 s for round meta, single-threaded, streamed (no decompression to disk).

## Inventory

| Item | Value |
| --- | --- |
| VALORANT series in dataset | 857 (2,081 games) |
| Cloud9 series in dataset | 19 (45 games, 2025-01-18 → 2025-08-30) |
| Cloud9 GC series in dataset | 9 (21 games, 2026-07-13 → 2026-09-02) |
| C9 rounds parsed | 1,404 |
| Ability casts parsed | 48,647 (737 per game, 34.6 per round) |
| Casts joined to ability supplement | 48,533 — **99.8%** |
| Supplement quality `ok` | 48,365 of 48,533 (99.5%) |
| Casts with a caster position | **48,647 — 100%** |
| Bomb plants with coordinates | 1,018 |

The supplement join is the headline: `grid_event_id` matches, and the feed's own
`actor.state.game.position` is present on every cast, so the feed alone is enough for a
position product and the supplement upgrades it with aim, velocity and interpolation weights.

## Findings

**F1 — Utility volume is there.** Placeable-agent casts in C9's series: Vyse 3,682, Cypher 2,559,
Killjoy 1,911, Deadlock 915, Chamber 701, Sage 200. Per-ability breakdown exists in the feed
(`target.id`): e.g. Cypher `trapwire` 1,059 · `cyber-cage` 820 · `spycam` 620; Vyse `razorvine`
1,493 · `arc-rose` 1,101 · `shear` 967; KJ `nanoswarm` 746 · `turret` 644 · `alarmbot` 474.

**F2 — Setup vs live round is a real axis.** Of casts with timing (48,415), median is 13.5 s into
the live round; **24.6% happen before freezetime ends** — the buy-phase setup habit. Placeable
utility skews early: Cypher median −6.6 s, Killjoy −4.7 s, Vyse +1.3 s, Deadlock +12.9 s,
Sage +30.9 s. This gives a second, cheap dimension for every heatmap: "placed pre-round" vs
"placed in the 0–20 s window".

**F3 — Opponent scouting has usable samples vs C9's main rivals.** Rounds against: NRG 169,
Sentinels 152, G2 142, MIBR 137, Leviatán 107, Evil Geniuses 93. At opponent × map level the good
cells are real: NRG Lotus 65 rounds, MIBR Lotus 48, NRG Fracture 44, G2 Lotus 41, Sentinels Lotus
41. Below ~20 rounds a cell is anecdote, not evidence.

**F4 — Small agent × map × side cells go empty fast.** Sentinels on Haven defence played Cypher in
**zero** rounds, so a "Sentinels Cypher on Haven" question has no answer from C9's matches. Any UI
that offers filters must display n and refuse to render a claim below a threshold, or judges will
find the hole.

**F5 — Full-corpus scouting is the real product.** Each opponent appears in the dataset far more often
than against C9: NRG 19 series, Sentinels/G2 27, MIBR 22. A tool limited to C9's matches throws away
most of the anti-strat value. One full pass over all 857 series costs ~42 min single-threaded
(~6–8 min at 8 workers) and produces a small queryable table, after which every filter is instant.

**F6 — Cast position is not landing position.** The feed gives where the caster stood and the
supplement gives aim direction; distance is unknown. Vyse `razorvine` thrown across a site lands
metres from the recorded point. Zone-level heatmaps are honest; a dot-per-cast "landing map" would
be a lie. The brief itself says exact landing reconstruction is not required.

**F7 — Plant coordinates give site context for free.** 1,018 plants, 343 on Lotus. Two-means on
Lotus splits 51/49 around (6328, −3974) and (7498, 4939) — but Lotus and Haven have three sites,
so clustering by k=2 is a placeholder. Named zones must be authored per map.

## What this rules out

- A chat-bot over the data (the brief explicitly rejects it, and the numbers above are only
  persuasive as a visual with a denominator).
- Per-pixel placement heatmaps that imply exact landing points.
- Claims at agent × map × side granularity without showing n and the rounds analysed.

## Product implications

1. **Zone model, not pixels.** Hand-author 8–12 named polygons per map (e.g. Lotus: A Main, A Site,
   A Link, Waterfall, B Main, B Site, C Link, Attacker Spawn, Mid). Coordinates become coach language,
   shares become quotable ("trapwire on A Main in 14 of 22 defensive rounds"), and the map drawing is
   our own schematic, which also sidesteps the Riot-artwork rule.
2. **Evidence card is the unit of output.** Every claim ships with: team, player/agent, map, side,
   phase window, n casts, n rounds, n games, patch range, and a confidence note. No naked percentages.
3. **Preprocess once, query many.** Offline pipeline → SQLite/DuckDB (`series`, `games`, `rounds`,
   `casts` with x/y/view/t, `plants`, `rosters`). The app never parses `.zst` at request time.
4. **Two modes, one engine.** "Scout opponent" (whole corpus, any team) and "self-scout Cloud9"
   (our predictable habits) are the same query with a different team filter — and the self-scout mode
   is the differentiator most entrants will skip.

## Candidate slices

| Slice | Data fit | Effort | Risk |
| --- | --- | --- | --- |
| A. Utility placement + ability analysis (brief blueprint 1) | Strong: 48k casts, 100% positions, phase axis | High (zones, maps, UI) | Zone authoring per map |
| B. Operator tendency + sniper profiler (blueprint 2) | Medium: needs weapon/inventory extraction from full states | Medium | Economy attribution is fiddly |
| C. Combined cockpit (utility + plants + rounds) | Strong | Highest | Scope creep |

**Recommendation: A as the core, with C's plant-site context as a second tab and self-scout as a
mode toggle.** B is a weaker second act for the same effort; the brief's Operator example depends on
who *holds* an angle over time, which needs weapon state tracking we have not proven yet.

## Next steps (not started)

1. Prove one end-to-end insight card on real numbers (NRG Lotus defence, Vyse) including zone shares.
2. Build the zone polygons for Lotus, Haven, Pearl first (71% of C9 rounds).
3. Write the full-corpus preprocessor and measure query latency.
4. Only then scaffold app code, in PyCharm with JetBrains Air as the agent surface.

## Decisions (2 Dec 2026)

The open decisions from this recon were settled by the project owner:

- **Category:** Category 1 (VAL/GC) is the submission category.
- **Product slice:** A (utility placement + ability analysis) is the core, with plant-site context
  as a second tab and Cloud9 self-scouting as a mode toggle.
- **Operator slice:** deferred. It is revisited only after the first utility insight card works end
  to end, and still needs the weapon-state spike first.
- **Zone naming:** zones are based on community callouts. The map drawing stays our own schematic
  (Riot artwork rule).
- **Game Changers:** a filter, not a first-class mode (only 9 series, 2026-only).

Still open: zone granularity per map (the 8–12 polygon target above is a starting point).
