# Test Results — Prompt 31 Phase 11

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation
Date: 2026-12-17
Branch: `testing-suite`
Commit: `bef6f5e` (phase 10) / working tree includes phases 11-12 in progress

## Test execution counts (from real output)

All counts below are copied verbatim from `python -m pytest tests/ -q -rsxX` runs.

| Run | Command | Passed | Failed | Skipped | Xfailed | Error | Total collected |
|-----|---------|--------|--------|---------|---------|-------|-----------------|
| 1 | `pytest tests/ -q -rsxX --junitxml=reports/test_results.xml` | 1336 | 0 | 3 | 1 | 0 | 1340 |
| 2 | `pytest tests/ -q -rsxX` | 1336 | 0 | 3 | 1 | 0 | 1340 |
| 3 | `pytest tests/ -q -rsxX` | 1336 | 0 | 3 | 1 | 0 | 1340 |
| 4 | `pytest tests/ -q -rsxX -p no:randomly` | 1336 | 0 | 3 | 1 | 0 | 1340 |

Skipped tests are NOT counted as passed. Identical totals across all four runs — no flakiness detected.

**XFAIL:** `tests/e2e/test_11_full_workflow.py::test_full_workflow_chain` — documented expected failure: no genuine data exists for any of the 7 sources, so the full end-to-end chain cannot be completed with real observations. `xfail_strict = true` enforces that it remains xfailed.

## Skipped tests table (grouped by reason)

| # | Test | Reason | Count run? |
|---|------|--------|------------|
| 1 | tests/unit/test_ai.py::test_tensorflow_framework_missing_skipped | `could not import 'tensorflow': No module named 'tensorflow'` | No (skipped) |
| 2 | tests/unit/test_ai.py::test_xgboost_framework_missing_skipped | `could not import 'xgboost': No module named 'xgboost'` | No (skipped) |
| 3 | tests/unit/test_deployment_area15.py::test_docker_build_and_dashboard_responds | `could not import 'docker': No module named 'docker'` | No (skipped) |

Total tests actually run (passed + failed + error + xfailed): **1337**. Skipped: 3.

## Environment limitations

| Item | Status | Details |
|------|--------|---------|
| Java | NOT usable | openjdk 27.0.1.1 — too new for bundled HermiT; `requires_java`/HermiT tests skip. Suggest `brew install --cask temurin@21` and set `JAVA_HOME`. |
| TensorFlow | NOT installed | `requires_tensorflow` tests skip (1 test). |
| XGBoost | NOT installed | `requires_xgboost` tests skip (1 test). |
| Docker | NOT installed | `command not found: docker`; `requires_docker` tests skip ("Docker: NOT TESTED", 1 test). |
| Network | blocked by default | conftest blocks outside network unless `@pytest.mark.network`. Real-data network tests only run when explicitly allowed. |
| Missing datasets | SRTM DEM, NBSS&LUP soil | Not obtained (authentication/registration required). `data/raw/` holds IMD, NASA POWER, CGWB, Bhuvan NRSC, India Water Portal with `.provenance.json` sidecars; no Shimla ground-truth used as expected values. |
| Real Shimla data | present but not ground truth | 5 provenance files in `data/raw/` (IMD, NASA POWER, CGWB, Bhuvan, India Water Portal) — real sources exist but no verified observations used as test expected values. |

## Flaky tests

None found. Totals identical (1336 passed / 3 skipped / 1 xfailed / 0 error) across four consecutive runs, including random-order runs. No test changed result between runs.

## Coverage

`python -m pytest tests/ -q --cov=src --cov-report=term`: **78% overall** (8256 statements, 1818 missing).

Notable low-coverage modules:
- `src/preprocessing/meteorological_alignment.py` — 21%
- `src/dashboard/pages/comparison.py` — 25%, `environmental_data.py` — 28%, `export.py` — 29%, `scenarios.py` — 25%, `optimisation.py` — 15%, `simulation.py` — 15%, `structures.py` — 15%, `reporting.py` — 19%
- `src/visualization/rainfall_visualizer.py` — 0% (not covered at all)

Coverage shows which lines ran; it does not indicate test quality (see `docs/validation/test_strategy.md`).

## Mutation result

`python scripts/mutation_check.py scripts/mutations.json`: **15 mutations, 0 survived — all CAUGHT.** Full table in `reports/mutation_check.md`.

## Test quality audit

`python scripts/audit_tests.py`: **0 findings** (all prior NO_ASSERT/TRIVIAL_ASSERT/SELF_COMPARE/WEAK_ONLY_NOT_NONE/SWALLOWED_EXCEPTION/SKIP_NO_REASON findings resolved).

## Total runtime

Full suite: ~12.5–14.5 seconds (including coverage run ~22s). 1340 collected items.

## 10 slowest tests (from `--durations=10 -p no:randomly`)

| Time | Test |
|------|------|
| 0.41s | tests/unit/test_ontology_loading.py::test_hermit_reasoner_available |
| 0.26s | tests/e2e/test_08_maps.py::test_render_scenario_comparison_creates_file |
| 0.23s | tests/validation/test_ontology_reasoning.py::test_hermit_reasoner_consistent |
| 0.19s | tests/unit/test_ai.py::test_sklearn_model_train_predict_finite_and_deterministic |
| 0.18s | tests/validation/test_ontology_reasoning.py::test_dh_classes_subclass_of_thing |
| 0.16s | tests/validation/test_ontology_reasoning.py::test_ontology_consistent_no_unsatisfiable_classes |
| 0.16s | tests/validation/test_ontology_reasoning.py::test_reasoning_infers_triples |
| 0.16s | tests/validation/test_ontology_reasoning.py::test_reasoning_preserves_required_classes |
| 0.16s | tests/validation/test_ontology_reasoning.py::test_inferred_subclass_hierarchy_sensible |
| 0.16s | tests/test_integration.py::TestIntegratedPipeline::test_pipeline_reproducibility |

All under 0.5s — no slow tests.

## Corrections to earlier reports

The following claims in earlier Prompt documents (Prompt 29/30) were unsupported and are corrected here:

1. **Reliability tests claim (Prompt 30):** earlier claim that reliability tests covered every fault row was unsupported. Correction: reliability suite covers 11 of 13 fault-table rows; two gaps remain (corrupted-file truncation, interrupted simulation) — documented in `docs/validation/reliability_report.md`.

2. **Report generation timing (Prompt 30):** earlier "12-microsecond report generation" claim was unsupported (no benchmark code, no real file written to disk). Correction: no microbenchmark exists; full test suite runs in ~12.5s total. If a per-report timing benchmark is needed, it must be written as `scripts/benchmarks/` and measured with a real file written to disk.

3. **Dashboard page count (Prompt 29/30):** earlier claims of "12 versus 13 dashboard pages" were inconsistent. Correction: `src/dashboard/app.py` PAGES defines **13** pages (app.py + 12 page modules), all load via AppTest with no exception (`tests/unit/test_dashboard_apptest.py`).

4. **"No silent wrong results" (Prompt 29):** this broad claim was unsupported. Correction: `tests/reliability/` covers fault injection but two fault rows (corrupted-file truncation, interrupted simulation) are not yet implemented; no claim of complete silent-result coverage is made.

5. **Prompt 29 SOSA claim:** earlier claim that SOSA terms were all valid is incorrect. `sosa:hasResultTime`, `sosa:isMadeBySensor`, and `sosa:hasUnit` are not defined in the SOSA vocabulary (`http://www.w3.org/ns/sosa/`). Documented as a known gap in `tests/unit/test_knowledge_graph_queries.py`; **unit modelling decision pending user input** (Phase 9).

## What remains untested / gaps

- QGIS, GeoServer, and 3D visualization (VIS-001, VIS-002, VIS-004) — not started.
- Docker build/start dashboard test — Docker not installed ("Docker: NOT TESTED").
- TensorFlow/XGBoost/CNN AI models — frameworks not installed, tests skip.
- Corrupted-file truncation fault tests; interrupted-simulation fault test — reliability gaps.
- Real Shimla data used as expected-value ground truth — deliberately not done (no fabricated ground truth).
- Cross-region validation (VALID-002), local platform integration (DEC-002) — not performed.

I do not claim the system is fully tested or validated.
