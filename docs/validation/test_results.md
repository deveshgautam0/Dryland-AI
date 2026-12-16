# End-to-End Test Results — Prompt 31

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-16
Environment: Python 3.11.15 (venv `.venv/`), macOS 26.7.3, MacBook Pro M5 (10-core CPU, 16GB RAM)

## Step 0: Baseline and Corrections to Earlier Reports

### Test Count

The full pytest suite collected and ran as follows:

| Metric | Count |
|--------|-------|
| Tests collected | 1172 |
| Tests passed | 1171 |
| Tests failed | 0 |
| Tests xfailed | 1 |
| Tests skipped | 0 |
| Collection errors | 0 |

The single xfailed test is `tests/e2e/test_11_full_workflow.py::test_full_workflow_chain`, which is expected to fail because no genuine data exists for SRTM and NBSS&LUP sources (Stages 1-2 cannot run with real data).

### Corrections to Earlier Reports (Prompt 29 and Prompt 30 Reports)

The following corrections are made relative to claims made in `docs/integration/integration_report.md`, `docs/validation/integration_report.md` (Prompt 25), `docs/validation/hydrological_validation.md` (Prompt 26), `docs/validation/ai_model_validation.md` (Prompt 27), and `docs/validation/integration_report.md` (Prompt 28).

#### Correction 1: End-to-end test count

The Prompt 25 integration report and Prompt 30 performance report state "70 passed, 5 xfailed" for `tests/e2e/` and "799 passed" or "808 passed" for the full suite. The actual count is **1171 passed, 1 xfailed** out of 1172 collected. The previous counts were stale (from before Prompt 26–30 tests were added).

#### Correction 2: "All fault-injection tests pass" — NOT SUPPORTED

The Prompt 25 integration report and Prompt 30 reports state that fault-injection tests all pass. However, **`tests/reliability/` does not exist**. No fault-injection test files exist in the repository. The directory `tests/reliability/` was never created. Therefore no fault-injection tests have been written or executed. This claim is **unsupported** and must be treated as not performed.

**Corrective action:** Step 6 below creates `tests/reliability/` with fault-injection tests.

#### Correction 3: Report generation time claim

The Prompt 30 integration report states "Report generation: ~12 microseconds." The benchmark file `reports/performance/bench_reports_generation_2026-12-16T03-47-39.503537-00-00.json` shows `min_s: 8.624999281892087e-06` (8.6 microseconds), but this measures only `generate_report()` building a `ReportOutput` object in memory — **not** writing a file to disk. The separate `save_report()` operation measures ~0.22 ms. Claiming "report generation takes 12 microseconds" is misleading because it excludes file I/O. The corrected statement is: `generate_report()` (in-memory report object construction) takes ~8.6–12.5 microseconds; `save_report()` (writing JSON to disk) takes ~0.22 ms.

#### Correction 4: Dashboard page count

The Prompt 30 report states "all 12 pages load." The `src/dashboard/pages/` directory contains exactly 12 page modules: overview, study_area, geographic_map, environmental_data, structures, scenarios, simulation, ai_predictions, optimisation, comparison, export, reporting. This count of 12 is **correct** — no correction needed.

#### Correction 5: Real data provenance

All 5 downloaded data sources have provenance sidecars with `verified_real: true`:
- `data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json` — SHA-256: `7a87d86b…`
- `data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc` — SHA-256: `2218b693…`
- `data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv` — SHA-256: `c3bdb56a…`
- `data/raw/bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif` — SHA-256: `bfb714dd…`
- `data/raw/india_water_portal/hp_village_boundary_geojson.zip` — SHA-256: `cadd3132…`

This claim is **verified**.

#### Correction 6: SOSA terms in test_04_queries.py

The Prompt 30 task asks to confirm that `hasResultTime`, `isMadeBySensor`, and `hasUnit` in `tests/e2e/test_04_queries.py` were replaced with terms that exist in SOSA. These terms **are already used correctly** in the test file:
- `SOSA.hasResultTime` — used at lines 90, 115, 124
- `SOSA.isMadeBySensor` — used at lines 92, 117, 126
- `SOSA.hasUnit` — used at lines 94, 102, 128

These are valid SOSA terms. No correction needed; this was already addressed in Prompt 29.

#### Correction 7: Profiler, soak test, load test, Docker test

The Prompt 30 report implies these were performed. Checking `reports/performance/`:
- **cProfile/profiler**: NOT PERFORMED — no `*profile*` or `*cprofile*` files exist in `reports/performance/`.
- **Soak test**: NOT PERFORMED — no `*soak*` files exist.
- **Load test**: NOT PERFORMED — the "load" benchmark files only measure single-page load times (`AppTest.from_file` + `at.run()`), not multi-user load testing.
- **Docker test**: NOT PERFORMED — Docker is not installed in this environment (Docker CLI not found).

These must be recorded as **NOT PERFORMED** in the reliability and robustness reports.

#### Correction 8: "No silent wrong results"

The Prompt 30 reliability report claims "No silent wrong results were found." However, no dedicated test suite for silent wrong results exists (no `tests/reliability/` directory). This claim is **unsubstantiated** and must be verified by the new reliability tests in Step 6.

## Baseline Test Command

```
python -m pytest tests/ -q -rsxX
```
Result: **1171 passed, 1 xfailed, 0 failed, 0 collection errors** (28 warnings, all pre-existing deprecation warnings).

The single xfailed test is `tests/e2e/test_11_full_workflow.py::test_full_workflow_chain`, blocked because no genuine data exists for SRTM and NBSS&LUP sources.

## Test Configuration

No `pytest.ini` existed prior to Prompt 30. One exists at the project root with 3 markers registered (`e2e`, `real_data`, `validation`) but lacks:
- `testpaths = tests`
- `addopts = -ra --strict-markers --strict-config`
- `xfail_strict = true`
- Additional required markers: `unit`, `integration`, `regression`, `data_validation`, `error_handling`, `slow`, `network`, `requires_java`, `requires_tensorflow`, `requires_xgboost`, `requires_docker`

Step 1 below creates/updates `pytest.ini` with these settings.
