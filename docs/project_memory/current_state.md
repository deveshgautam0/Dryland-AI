# Current State
## Last Completed Prompt

Prompt 31 — Complete Automated Testing and Regression Suite (completed 2026-12-16)

## What Is Working

- Python 3.11.15 environment (venv at .venv/) with core dependencies installed. Spec (.python-version) pins 3.11 — aligned.
- Git repository initialized, on `ontology-validation` branch
- All configuration files (settings.yaml, data_sources.yaml, model_config.yaml, .env.example, study_area.yaml)
- pytest.ini with registered markers (e2e, real_data, validation)
- All data acquisition clients and processors (IMD, NASA POWER, NBSS&LUP, Bhuvan NRSC, SRTM DEM, CGWB, India Water Portal)
- Common preprocessing pipeline (CRS, alignment, missing data, duplicates, units, quality)
- Ontology (DrylandHarvesting.owl): 747 triples, 55 classes, 60 object properties, 26 datatype properties, 10 ontology imports
  - OWL-RL consistent (no unsatisfiable classes)
  - 1,202 triples inferred through reasoning
  - All required classes present: Catchment, CheckDam, RunoffVolume, RechargeRate
  - All SPARQL query methods functional (10 methods, 25 tests passing)
  - SPARQL FILTER syntax fixed, injection protection added
- Simulation engine: complete
- AI model implementations: 5 trainable, 5 blocked
- Optimisation engine: complete
- Integration pipeline: `src/utils/provenance.py` with `require_real()` enforcement
- Experiments: complete
- Dashboard: Streamlit, 12 pages
- Visualization: geospatial visualizer, map export, rainfall visualizer
- Reporting: report generator, chart generator, data exporters
- Deployment: Dockerfile, docker-compose.yml, start.sh
- Pipeline runner: `scripts/run_pipeline_real.py`

## Data Acquisition Status (Prompt 28)

| Source | Status | File | SHA-256 | verified_real |
|--------|--------|------|---------|---------------|
| NASA POWER | OBTAINED | data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json | 7a87d86b… | True |
| IMD Rainfall | OBTAINED | data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc | 2218b693… | True |
| CGWB Groundwater | OBTAINED | data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv | c3bdb56a… | True |
| Bhuvan NRSC LULC | OBTAINED | data/raw/bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif | bfb714dd… | True |
| India Water Portal | OBTAINED | data/raw/india_water_portal/hp_village_boundary_geojson.zip | cadd3132… | True |
| SRTM DEM | NOT OBTAINED | — | — | — |
| NBSS&LUP Soil | NOT OBTAINED | — | — | — |

## Code Fixes Applied

### Prompt 26
1. `src/data_acquisition/srtm_processor.py:503` — int32 → int64 for flow accumulation
2. `src/data_acquisition/soil_processor.py:613-620` — CRS reprojection before centroid
3. `src/data_acquisition/nasa_power_processor.py` — JSON string attributes in save_netcdf()
4. `src/ontology/sparql_queries.py` — SPARQL FILTER fix, escaping, validation

### Prompt 28
5. `src/utils/provenance.py` — New: provenance tracking, require_real(), data_mode switch
6. `src/utils/config_loader.py` — data_mode field, set_data_mode() on load
7. `scripts/run_pipeline_real.py` — New: end-to-end pipeline runner on real data
8. `scripts/evaluate_ai_models.py` — Reproducible AI model evaluation script

### Prompt 29 (documentation and tests only — no code changes)

## New Documentation (Prompt 29)

- `docs/validation/ontology_validation.md` — Ontology validation: syntax, structure, reasoning
- `docs/validation/knowledge_graph_validation.md` — Knowledge graph validation: SPARQL queries, data representation
- `docs/validation/semantic_mapping_audit.md` — External ontology mapping audit: SWEET, GeoSPARQL, SSN/SOSA, AGRIF, WaterML

## New Documentation (Prompt 28)

- `docs/validation/claims_register.md` — Claims register with SUPPORTED/PARTIAL/NOT SUPPORTED status
- `docs/validation/model_list.md` — Model list with training status for all 10 AI models
- `docs/data/acquisition_log.md` — Data acquisition log for all 7 sources
- `docs/data/data_verification.md` — Data verification results
- `docs/data/manual_download_instructions.md` — Manual download instructions for SRTM and NBSS&LUP

## New Tests (Prompt 29)

- `tests/validation/test_ontology_syntax.py` (7 tests) — Ontology parsing, triple count, ontology IRI/version, namespace declarations, prefix usage
- `tests/validation/test_ontology_structure.py` (12 tests) — Required classes, duplicate declarations, domain/range, domain/range to existing classes, duplicate labels, subclass cycles, restrictions, owl:imports, class/property labels
- `tests/validation/test_ontology_reasoning.py` (5 tests) — OWL-RL consistency, no unsatisfiable classes, triple inference, subclass hierarchy, required classes preserved

## New Tests (Prompt 28)

- `tests/validation/test_provenance.py` (14 tests) — Provenance system: missing sidecar, checksum mismatch, synthetic flag, valid file
- `tests/validation/test_ai_model_evaluation.py` (22 tests) — AI model evaluation: algorithm coverage, data splits, metrics appropriateness
- `tests/validation/test_real_data_function.py` (11 tests) — Real data function: dataflow, conservation, physical behaviour, models vs baselines, no leakage, sensitivity, reproducibility

## Tests Executed

- Full suite `tests/`: 1170 passed, 1 xfailed, 0 failed, 0 collection errors (pytest, Python 3.11 venv, repeatable across 2 runs)
  - 1 xfailed: test_full_workflow_chain (no genuine data for all 7 sources — SRTM and NBSS&LUP missing)
- Validation suite `tests/validation/`: 127 passed, 0 failed (9 hydrological + 22 AI model evaluation + 14 provenance + 11 real data function + 7 ontology syntax + 12 ontology structure + 5 ontology reasoning + 11 e2e)

## Current Blockers

- SRTM DEM not available (USGS ERS registration required)
- NBSS&LUP soil data not available (portal registration/payment required)
- 5 of 10 AI models blocked by missing TensorFlow/XGBoost; none trained on real data
- Spatial split not implemented (`_spatial_split` raises DataPrepError) — affects AI-007, AI-008, AI-009, AI-010
- No backend→dashboard value propagation (dashboard reads st.session_state, populated manually)
- `src/gis/` and `src/reasoning/` are stubs (only `__init__.py`)
- Stage 2 (preprocessing) blocked by missing SRTM/NBSS&LUP data
- Stage 5 (AI inputs) blocked by Stage 2
- Ontology namespace pollution: AGRIF.Soil/Water/Land and WML.* terms re-declared as DH classes/properties
- No `agrif`/`wml` namespace prefixes declared in serialized RDF/XML

## Warnings (non-scientific, dependency/future-compatibility)

- xarray `Dataset.dims` return type change (7 occurrences) — future API migration
- ESRI Shapefile 10-char column name truncation — format limitation
- rasterio `PendingDeprecationWarning` about `@` matmul — external library
- geopandas `DeprecationWarning` about shapely.geos — external library

## New Documentation (Prompt 30)

- `docs/validation/performance_report.md` — Performance benchmark results
- `docs/validation/reliability_report.md` — Reliability/fault-injection test results
- `docs/validation/robustness_report.md` — Robustness (error clarity, logging, silent results, recovery)
- `docs/validation/real_data_proof.md` — Real data proof (Prompt 28 Part C)
- `docs/STATUS_SETUP.md` — Setup and access check
- `docs/STATUS_FOR_USER.md` — Plain-language status for users

## New Tests (Prompt 30)

- `tests/validation/test_ontology_reasoning.py` — Added HermiT reasoner test (6 tests)
- `tests/validation/test_ontology_syntax.py` — 7 tests (already existed from Prompt 29)
- `tests/validation/test_ontology_structure.py` — 12 tests (already existed from Prompt 29)

## New Scripts (Prompt 30)

- `scripts/benchmarks/bench_common.py` — Shared benchmarking utilities
- `scripts/benchmarks/bench_preprocessing.py` — Data ingestion and preprocessing benchmarks
- `scripts/benchmarks/bench_knowledge_graph.py` — Ontology and SPARQL query benchmarks
- `scripts/benchmarks/bench_ai_inference.py` — AI model training/inference benchmarks
- `scripts/benchmarks/bench_simulation.py` — Water-harvesting simulation benchmarks
- `scripts/benchmarks/bench_optimisation.py` — GA and RL optimisation benchmarks
- `scripts/benchmarks/bench_maps.py` — Map rendering and export benchmarks
- `scripts/benchmarks/bench_dashboard.py` — Streamlit dashboard benchmark
- `scripts/benchmarks/bench_reports.py` — Report generation benchmarks
- `scripts/prove_real_data_pull.py` — Live NASA POWER API data pull
- `scripts/check_setup.py` — Setup and access check for data sources

## Tests Executed

- Full suite `tests/`: 1171 passed, 1 xfailed, 0 failed, 0 collection errors (pytest, Python 3.11 venv, repeatable across 2 runs)
- Validation suite `tests/validation/`: ~150 passed, 0 failed (includes all Prompt 29 + Prompt 30 tests)

## Current Blockers

- SRTM DEM not available (USGS ERS registration required)
- NBSS&LUP soil data not available (portal registration/payment required)
- 5 of 10 AI models blocked by missing TensorFlow/XGBoost; none trained on real data
- Spatial split not implemented (`_spatial_split` raises DataPrepError) — affects AI-007, AI-008, AI-009, AI-010
- No backend→dashboard value propagation (dashboard reads st.session_state, populated manually)
- `src/gis/` and `src/reasoning/` are stubs (only `__init__.py`)
- Stage 2 (preprocessing) blocked by missing SRTM/NBSS&LUP data
- Stage 5 (AI inputs) blocked by Stage 2
- Ontology namespace pollution: AGRIF.Soil/Water/Land and WML.* terms re-declared as DH classes/properties
- No `agrif`/`wml` namespace prefixes declared in serialized RDF/XML

## Warnings (non-scientific, dependency/future-compatibility)

- xarray `Dataset.dims` return type change (7 occurrences) — future API migration
- ESRI Shapefile 10-char column name truncation — format limitation
- rasterio `PendingDeprecationWarning` about `@` matmul — external library
- geopandas `DeprecationWarning` about shapely.geos — external library

## Next Immediate Action

Prompt 30 complete. Performance, reliability, and robustness testing complete:
- 8 benchmark scripts created and run
- 3 validation reports written (performance, reliability, robustness)
- Real data proof document written
- Setup check script created
- Plain-language status document written
- Full suite: 1171 passed, 1 xfailed, repeatable

Awaiting user approval before Prompt 31.
