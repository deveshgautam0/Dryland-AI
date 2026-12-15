# Current State
## Last Completed Prompt

Prompt 26 — Hydrological and Scientific Validation (completed 2026-12-15)

## What Is Working

- Python 3.11.15 environment (venv at .venv/) with core dependencies installed. Spec (.python-version) pins 3.11 — aligned.
- Git repository initialized
- All configuration files (settings.yaml, data_sources.yaml, model_config.yaml, .env.example)
- pytest.ini with registered markers (e2e, real_data, validation)
- All data acquisition clients and processors (IMD, NASA POWER, NBSS&LUP, Bhuvan NRSC, SRTM DEM, CGWB, India Water Portal)
- Common preprocessing pipeline (CRS, alignment, missing data, duplicates, units, quality)
- Ontology (DrylandHarvesting.owl): 55 classes, 60 object properties, 26 datatype properties
- Simulation engine:
  - water_balance.py — SCS-CN runoff, Horton infiltration, water-balance closure, structure storage, recharge
  - structures.py — CheckDam, FarmPond, ContourTrench, PercolationTank with parameter origin tracking
  - scenario.py — Seasonal/Annual/RainfallVariation scenarios, ScenarioComparator
  - simulation_engine.py — WaterHarvestingSimulationEngine, soil-water bucket, percolation, water availability
  - soil_water.py — Soil-water bucket model, percolation, ET partitioning, hydraulic properties
  - spatial.py — Spatially differentiated simulation (sub-catchments, aggregation)
  - validation.py — SimulationValidator, water-balance checks, safeguards
- AI model implementations (RF, DT, GA, RL from scratch; TF/XGB interfaces blocked)
- Optimisation engine (GA, RL, fitness evaluator, recommendations)
- Integration pipeline (DataToAIAdapter, AIToSimulationAdapter, SimulationToKGAdapter, KGQueryAdapter, IntegratedPipeline)
- Experiments (config, recorder, runner — baseline, intervention, rainfall variation, annual)
- Dashboard (Streamlit, 11 pages)
- Visualization (geospatial visualizer, map export, rainfall visualizer)
- Reporting (report generator, chart generator, data exporters)
- Deployment (Dockerfile, docker-compose.yml, start.sh)

## Code Fixes Applied in Prompt 26

1. `src/data_acquisition/srtm_processor.py:503` — Changed flow accumulation array dtype from `int32` to `int64` to prevent integer overflow (`RuntimeWarning: overflow encountered in scalar add` at line 537)
2. `src/data_acquisition/soil_processor.py:613-620` — Reproject to projected CRS (UTM zone) before computing centroids, then transform back to geographic for storage (fixes `UserWarning: Geometry is in a geographic CRS`)
3. `src/data_acquisition/nasa_power_processor.py` — `save_netcdf()` converts list/array string attributes to JSON strings before `to_netcdf()` (fixes `KeyError: ('U', ...)` from scipy netCDF backend)
4. `src/ontology/sparql_queries.py` — Removed bare triple patterns inside `FILTER(...)` (invalid SPARQL); replaced with proper `FILTER(?x = "value")`; added `_sparql_escape()` for quote/newline escaping; added `_validate_date()` and `_validate_number()` for parameter validation
5. `tests/e2e/test_09_dashboard.py` — `AppTest.from_file()` path now absolute (resolved against project root)

## New Documentation (Prompt 26)

- `docs/validation/hydrological_validation.md` — Methods, results, sensitivity table, internal validation statement
- `docs/validation/equation_audit.md` — 30 hydrological calculations audited, 2 code corrections logged
- `docs/validation/parameter_sources.md` — All parameters with values, units, sources, status (VERIFIED/UNVERIFIED/ASSUMPTION)
- `docs/validation/scientific_limitations.md` — 16 limitations ranked by impact (L1-L6 critical, M1-M6 moderate, L7-L10 low)

## New Tests (Prompt 26)

- `tests/validation/test_units.py` — Unit conversion tests (mm↔m³, round-trip, dimensions)
- `tests/validation/test_water_balance.py` — Water-balance closure, SCS-CN properties, storage bounds, zero rainfall, catchment doubling
- `tests/validation/test_sensitivity.py` — One-parameter-at-a-time sensitivity, boundary conditions, NaN/negative inputs
- `tests/validation/test_data_acquisition.py` — Flow accumulation overflow fix, centroid CRS fix

## New Documentation (Prompt 27)

- `docs/validation/ai_model_validation.md` — Evaluation status of all 10 AI models (AI-001 to AI-010), algorithm, purpose, inputs, targets, dataset, training config, evaluation method, results, limitations, training status
- `docs/validation/model_comparison.md` — Comparative evaluation status, what can/cannot be compared, baselines, computational requirements
- `docs/validation/training_data_audit.md` — Training data audit per model, data source availability, split methods, leakage prevention, data quality

## New Tests (Prompt 27)

- `tests/validation/test_ai_model_evaluation.py` (22 tests) — All 10 algorithms registered, no model marked trained, trainable/blocked model instantiation, data split methods (temporal works, spatial not implemented, random works), regression/classification/optimisation metrics, metrics appropriateness (no regression metrics on classification), no real-data claims

## New Scripts (Prompt 27)

- `scripts/evaluate_ai_models.py` — Reproducible evaluation script that trains/evaluates all 5 trainable models on synthetic data and documents blocked models

## Tests Executed

- Full suite `tests/`: 1121 passed, 1 xfailed, 0 failed, 0 collection errors (pytest, Python 3.11 venv, repeatable across 2 runs)
  - 1 xfailed: test_full_workflow_chain (no genuine data for any of 7 sources)
- Validation suite `tests/validation/`: 73 passed, 0 failed (51 hydrological + 22 AI model evaluation)
- e2e suite included in full suite above

## Current Blockers

- No genuine data access verified for any source (all results synthetic_test_fixture)
- Hydrological equations (TD-009) — implemented with documented assumed parameters; site-specific calibration needed before production use
- 5 of 10 AI models blocked by missing TensorFlow/XGBoost; none trained on real data
- Spatial split not implemented (`_spatial_split` raises DataPrepError) — affects AI-007, AI-008, AI-009, AI-010
- No backend→dashboard value propagation (dashboard reads st.session_state, populated manually)
- `src/gis/` and `src/reasoning/` are stubs (only `__init__.py`)

## Warnings (non-scientific, dependency/future-compatibility)

- xarray `Dataset.dims` return type change (7 occurrences) — future API migration
- ESRI Shapefile 10-char column name truncation — format limitation
- rasterio `PendingDeprecationWarning` about `@` matmul — external library
- geopandas `DeprecationWarning` about shapely.geos — external library

## Next Immediate Action

Prompt 27 complete. All 10 AI models evaluated: 5 trainable (AI-003, AI-005, AI-007, AI-008, AI-010) but none trained on real data; 5 blocked (AI-001/002/009 TensorFlow, AI-004/006 XGBoost). 22 AI model evaluation tests added, 3 validation documents written, 1 reproducible evaluation script created. Full suite: 1121 passed, 1 xfailed, repeatable. Awaiting user approval before Prompt 28.
