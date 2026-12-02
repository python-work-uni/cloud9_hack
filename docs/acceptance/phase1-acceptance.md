# Phase 1 acceptance criteria — data contract, offline Python pipeline, synthetic fixtures

**Stage:** `/acceptance` · **Scope:** `ROADMAP.md` Phase 1 = `TASKS.md` T1.1–T1.6
**Branch:** `acceptance-phase1` · **Status:** encoded, **red by design** — nothing in
`src/c9_scout/`, `shared/maps/` or `tests/fixtures/` exists yet.

Each criterion is one line a command can decide. The test column is the pytest node id
(parametrised ids are abbreviated with `[...]`). Every test currently fails with either
`<module> is not implemented yet`, `<file> is missing`, or the missing `pyproject.toml`
assertion — never with a collection or fixture error.

## How to run

```bash
# now (no pyproject.toml yet, system Python 3.12.10 + pytest 9.1.1)
python -m pytest tests -q

# after T1.1 lands — the gate form
uv run pytest -q
```

## T1.1 — Root Python project scaffold (AC-01 … AC-08)

| # | Criterion | Test |
|---|---|---|
| AC-01 | `pyproject.toml` declares name `c9-scout`, `requires-python >=3.12`, runtime deps `duckdb`/`zstandard`/`pydantic`, dev deps `pytest`/`ruff`/`mypy`, and script `c9-scout = "c9_scout.cli:main"` | `tests/test_scaffold.py::test_pyproject_declares_project_toolchain_and_console_script` |
| AC-02 | `uv sync --dev` exits 0 and `uv run c9-scout --help` exits 0 listing all four subcommands | `…::test_uv_sync_exposes_the_console_script` |
| AC-03 | `src/c9_scout/__init__.py` exists, `import c9_scout` succeeds, `__version__` is a non-empty string | `…::test_package_imports_and_reports_a_version` |
| AC-04a | `c9-scout --help` exits 0 and prints `ingest`, `export`, `qa`, `build` | `…::test_cli_help_lists_all_four_subcommands` |
| AC-04b | Each of the four subcommands exits 0 on `--help` | `…::test_each_subcommand_help_exits_zero[ingest\|export\|qa\|build]` |
| AC-05 | An unknown subcommand exits non-zero and prints `usage` or `invalid choice` | `…::test_unknown_subcommand_exits_non_zero_with_usage` |
| AC-06 | `main([])` exits 0 and prints usage (bare invocation does not crash) | `…::test_cli_entry_point_is_callable_without_arguments` |
| AC-07 | `[tool.ruff]` and `[tool.mypy]` exist, mypy `strict = true`, pytest `testpaths = ["tests"]` | `…::test_gate_tooling_is_configured_for_src_and_tests` |
| AC-08 | The declared script target `c9_scout.cli:main` is callable and `--help` exits 0 | `…::test_console_script_mapping_targets_an_importable_main` |

## T1.2 — Shared GRID-world map geometry (AC-09 … AC-15)

| # | Criterion | Test |
|---|---|---|
| AC-09 | `shared/maps/{lotus,haven,pearl}.json` load into the schema with `calibration_status == "synthetic_v0"`, 10–14 zones, unique ids/names, ≥3 finite-vertex polygons | `test_geometry.py::test_shipped_map_geometry_validates[lotus\|haven\|pearl]` |
| AC-10 | Site-kind zones cover A/B/C (Lotus, Haven) and A/B (Pearl) | `…::test_every_map_declares_its_site_zones[...]` |
| AC-11 | A point inside a polygon returns that zone id | `…::test_interior_point_is_assigned_to_its_zone` |
| AC-12 | Vertices and edge points belong to the polygon, not `other` | `…::test_boundary_points_are_included[4 points]` |
| AC-13a | Overlapping polygons resolve to the higher `priority` | `…::test_higher_priority_zone_wins_an_overlap` |
| AC-13b | Equal priority resolves to the zone listed first | `…::test_equal_priority_overlap_resolves_to_file_order` |
| AC-14a | A point outside every polygon returns `other` | `…::test_exterior_points_fall_back_to_other` |
| AC-14b | No shipped map declares a zone with id `other` | `…::test_other_is_never_a_declared_zone[...]` |
| AC-15 | `zone_coverage` returns named-zone points ÷ all points (0.95 / 0.94 cases) | `…::test_named_zone_coverage_is_a_fraction_of_points` |

## T1.3 — Ability taxonomy, phases, confidence (AC-16 … AC-22)

| # | Criterion | Test |
|---|---|---|
| AC-16 | The mapping table covers the 9 ability ids recon observed and uses only the six classes; `placeable`/`recon`/`smoke`/`stall`/`flash` are each populated | `test_taxonomy.py::test_ability_map_covers_recon_abilities_and_uses_known_classes` |
| AC-17 | An unknown ability id classifies as `other` without raising | `…::test_unknown_ability_classifies_as_other` |
| AC-18 | `unmapped_ability_ids([...])` returns `{id: count}` for unknown ids only | `…::test_unmapped_abilities_are_reported_with_counts` |
| AC-19 | `DEFAULT_ABILITY_CLASS == "placeable"` | `…::test_placeable_is_the_default_ability_class` |
| AC-20 | Phase: `-30`/`-0.001` → `pre`, `0`/`19.999` → `early`, `20`/`44.999` → `mid`, `45`/`120` → `late` | `…::test_phase_bucket_boundaries[8 cases]` |
| AC-21 | Tier: `0`/`9` → `suppressed`, `10`/`19` → `low_sample`, `20`/`150` → `normal` | `…::test_confidence_tiers[6 cases]` |
| AC-22 | `confidence_tier(-1)` raises `ValueError` | `…::test_negative_round_count_is_rejected` |

## T1.4 — DuckDB schema and Stage 1 ingest (AC-23 … AC-31)

| # | Criterion | Test |
|---|---|---|
| AC-23 | Ingest writes no `.jsonl`/`.json`/`.parquet` into the dataset tree; only the `.duckdb` appears | `test_ingest.py::test_ingest_writes_no_decompressed_events_to_disk` |
| AC-24 | Tables `series`, `games`, `rounds`, `round_participants`, `casts`, `plants` exist with the key columns | `…::test_ingest_creates_the_expected_tables_and_columns` |
| AC-25 | Rounds replay with winners; a cast 5 s before freezetime end has `seconds_into_round ≈ -5` | `…::test_rounds_are_replayed_with_winners_and_freezetime_zero` |
| AC-26 | Three casts keep player, team, side, ability id, zone `a_site`, and `x/y` | `…::test_casts_carry_position_ability_and_side` |
| AC-27 | A round with zero casts still counts: 2 rounds analysed, 1 round with casts | `…::test_zero_cast_rounds_stay_in_the_denominator` |
| AC-28 | Plants record site (`b_site`, `a_site`) and `won_round` (`True`, `False`) | `…::test_plants_capture_site_and_post_plant_outcome` |
| AC-29 | `circuit` propagates from `meta/series.csv` to `series`, `rounds`, `casts` | `…::test_series_circuit_is_tagged_on_rounds_and_casts` |
| AC-30 | Supplement left-joins by `grid_event_id`: cast count unchanged, `c1 → ok`, `c2 → NULL`, 1 orphan counted | `…::test_supplements_left_join_without_duplicating_casts` |
| AC-31 | `patch_sort_key("10.10") > patch_sort_key("10.9")`; `patch_range(["10.9","9.11","10.10"]) == ("9.11","10.10")` | `…::test_patch_versions_order_semantically` |

## T1.5a — Static JSON export (AC-32 … AC-37)

| # | Criterion | Test |
|---|---|---|
| AC-32 | `c9-scout export` writes `index.json` (+ `maps/<map>.json` per map in the DB) | `test_export.py::test_export_writes_index_and_per_map_bundles` |
| AC-33 | Zone value is exactly 10 ints and equals `[1,1,1,1,0, 3,1,1,1,0]` for the fixture (distinct rounds, not cast sums) | `…::test_zone_tuples_are_ten_distinct_round_and_cast_counts` |
| AC-34 | Cell carries `n_rounds/n_casts/n_games/circuit/patch_range/confidence`; share = `r_all / n_rounds = 0.5` | `…::test_evidence_fields_and_round_share_are_exported` |
| AC-35 | Stray casts land in an `other` tuple: 1 round, 2 casts | `…::test_other_bucket_is_exported_as_its_own_zone` |
| AC-36 | `plant_sites` carries `n_plants`, `post_plant_wins`, `share`; shares sum to 1 | `…::test_plant_sites_carry_counts_outcomes_and_shares` |
| AC-37 | Two exports are byte-identical and contain no timestamp field | `…::test_export_is_byte_for_byte_deterministic` |

## T1.5b — QA gate (AC-38 … AC-42)

| # | Criterion | Test |
|---|---|---|
| AC-38 | A clean synthetic bundle passes with `coverage["lotus"] == 1.0` and no errors | `test_qa.py::test_clean_bundle_passes_every_gate` |
| AC-39 | Coverage 0.6 fails; the error names `lotus`, `0.6` and the `0.95` threshold | `…::test_coverage_below_threshold_fails_and_names_the_map` |
| AC-40 | A bundle above 2 MB fails and reports the measured size | `…::test_bundle_over_two_megabytes_fails` |
| AC-41 | A cell containing a raw `x` value fails as a raw-coordinate leak | `…::test_raw_coordinates_in_the_bundle_fail` |
| AC-42 | An unmapped ability id appears in `report.unmapped_abilities` with its count | `…::test_unmapped_abilities_are_reported_with_counts` |

## T1.6 — Synthetic fixtures and E2E (AC-43 … AC-49)

| # | Criterion | Test |
|---|---|---|
| AC-43 | The builder writes real `.jsonl.zst` + `meta/*.csv`; decompressed lines include all five event types | `test_pipeline_e2e.py::test_fixture_builder_writes_real_compressed_feeds_and_meta` |
| AC-44 | Fixture provides NRG Lotus defence ≥20 rounds, a two-phase round, a zero-cast round, GC 10–19 rounds, Sentinels Haven <10, Other share 1.5–2.5%, Lotus plants on A/B/C | `…::test_fixture_covers_every_required_scenario` |
| AC-45 | The builder's declared `expected` counts equal the DB's distinct-round counts | `…::test_fixture_ground_truth_matches_the_database` |
| AC-46 | `c9-scout build` exits 0, writes index + all three maps + `qa_report.json` with `passed: true` | `…::test_build_command_runs_end_to_end_and_passes_qa` |
| AC-47 | Exported cells match declared `n_rounds`, `zone_rounds` and confidence tier | `…::test_exported_cells_match_the_expected_tiers_and_counts` |
| AC-48 | Two builds produce byte-identical bundles | `…::test_two_builds_produce_identical_bundles` |
| AC-49 | After a build the artifacts exist on disk while git tracks no GRID-derived file | `…::test_build_leaves_no_gride_data_tracked_by_git` |

## Assumptions made about the spec

The prompt's feature field arrived empty, so scope was fixed by asking the owner:
**Phase 1 in full (T1.1–T1.6)**. Everything below is invented where the spec is silent and
must be confirmed or adjusted at `/implement` rather than treated as product truth.

1. **Test layout** — `TASKS.md` names `tests/test_*.py` and `tests/fixtures/synthetic_grid.py`;
   no tests existed. Adopted pytest 9, a `src/` layout, and added `tests/__init__.py` (also a
   T1.1 scope item) so `tests.helpers` is importable.
2. **Import style** — pipeline modules are imported via `tests.helpers.require()` inside each
   test, because module-scope imports would collapse ~49 criteria into 6 collection errors.
   A missing third-party dependency is re-raised, never reported as a missing feature.
3. **`src` on `sys.path`** — added in `tests/conftest.py` because the package is not installed
   while red; after T1.1 the uv environment supplies it.
4. **Map JSON shape** — `{schema_version, map_id, display_name, calibration_status, zones:
   [{id, name, kind, priority, polygon: [[x, y], …]}]}`. Zone count band is SPEC/Q-007's
   10–14, not `TASKS.md`'s "~12–13". Site zone names must contain `A Site`/`B Site`/`C Site`.
   Overlap rule: higher `priority` wins, then file order. `other` is reserved, never declared.
5. **Python API names** — `models.load_map_geometry`; `geometry.assign_zone(geometry, x, y)`
   and `zone_coverage(geometry, points)`; `taxonomy.ABILITY_MAP`, `classify_ability`,
   `unmapped_ability_ids`, `DEFAULT_ABILITY_CLASS`, `classify_phase`, `confidence_tier`;
   `ingest.ingest_dataset(dataset_root=, db_path=, maps_dir=)`, `patch_sort_key`, `patch_range`;
   `qa.run_qa(bundle_dir=, db_path=, maps_dir=)`; `cli.main(argv) -> int`.
6. **Ability classes are not pinned per ability** — tests require the 9 recon ids to be mapped
   into the six classes, but which class each ability gets is left to the taxonomy owner.
7. **Phase boundaries** — `early` is `[0, 20)`, `mid` is `[20, 45)`, `late` is `[45, ∞)`
   (Q-011's prose overlaps at 20 and 45; upper-exclusive is the only consistent reading).
8. **DB schema** — key columns only: `rounds(round_id, game_id, winner_team_id, circuit)`,
   `round_participants(round_id, player_id, team_id, side)`,
   `casts(grid_event_id, round_id, game_id, player_id, team_id, side, agent, ability_id,
   ability_class, phase, seconds_into_round, x, y, zone_id, circuit, supplement_quality)`,
   `plants(round_id, team_id, site, won_round)`, `series(series_id, circuit)`.
9. **Bundle contract** — `index.json` (`schema_version`, `maps[]`), `maps/<map>.json`
   (`schema_version`, `map_id`, `display_name`, `cells[]`), and `qa_report.json` written by
   `build`. Cell keys: `team_id, team_name, side, agent, ability_class, circuit, patch_range,
   n_casts, n_rounds, n_games, confidence, zones, plant_sites`. Zone tuple order is
   `[r_all, r_pre, r_early, r_mid, r_late, c_all, c_pre, c_early, c_mid, c_late]` — read from
   `TASKS.md`'s `[r_all..c_late]` as "rounds and casts, each split all + 4 phases".
10. **`plant_sites` is keyed by site zone id** (`a_site`), not the letter `A`. Q-013's letters
    are presentation; the data contract reuses the Q-007 geometry ids.
11. **QA report object** — attributes `passed: bool`, `coverage: dict[map, float]`,
    `bundle_bytes: int`, `unmapped_abilities: dict[str, int]`, `errors: list[str]`. Coverage is
    computed from the DuckDB zone assignments, so raw coordinates never enter the bundle.
12. **Fixture event schema v0** — a faithful subset of the real feed as recorded in the recon:
    `event_type`, `game_id`, `round_id`, `timestamp`, `team_id`, `player_id`, `agent`,
    `target.id`, `grid_event_id`, `actor.state.game.position.{x,y}`, and `teams[{team_id, side}]`
    on `game-started-round`. Real-feed reconciliation stays a Phase 2 task.
13. **Fixture builder contract** — `build_dataset(root) -> dict` with `dataset_root`,
    `expected{cell: {map_id, team_id, team_name, side, agent, zone_id, n_rounds, zone_rounds,
    tier}}`, and `negative_qa`. The builder owns its ground truth so AC-47 checks the export
    against declared numbers, not against itself.
14. **CLI surface** — `ingest --dataset --db`, `export --db --out`, `qa --bundle`,
    `build --dataset --db --out`. Flag names are invented; the action names come from TASKS.
15. **Export emits only maps present in the DB.** The full fixture build covers all three;
    the minimal unit fixture covers Lotus only.
16. **Determinism** — no timestamps in any JSON; AC-37/AC-48 compare bytes.
17. **AC-02 is the only network-dependent test** (first `uv sync`). It encodes the ROADMAP
    exit criterion `uv run c9-scout --help`, so it must stay.
18. **Not encoded as tests, by design** — running `ruff`/`mypy`/`pytest` from inside pytest is
    circular, so AC-07 asserts the *configuration* and the gate commands stay in ROADMAP.
    The manual validations (PyCharm interpreter, DuckDB inspection, polygon-vs-cluster visual
    QA) are not automatable here.
19. **AC-15 fixture arithmetic corrected at `/implement`** — the original 0.94 case summed 94
    inside points + 5 outside points = 99 points, i.e. 0.9495. It now adds a sixth outside
    point so the case is exactly 94/100 = 0.94, as the criterion intends. No production
    behaviour was changed to fit the typo.
