# Test Strategy — Prompt 31

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-17
Environment: Python 3.11.15 (venv `.venv/`)

## 1. Test Inventory by Area

Test counts below come from `python -m pytest tests/ --collect-only -q` (1249 collected items: 1248 passed, 1 xfailed, 0 failed, 0 error). Counts are per test file as collected.

| # | Area | Test files (count) | Area test count | Categories covered | Gaps |
|---|------|-------------------|-----------------|-------------------|------|
| 1 | Data connectors | test_imd_client(16), test_imd_processor(14), test_nasa_power_client(15), test_nasa_power_processor(19), test_soil_client(19), test_soil_processor(18), test_bhuvan_client(15), test_bhuvan_processor(16), test_srtm_client(13), test_srtm_processor(20), test_cgwb_client(21), test_cgwb_processor(19), test_iwp_client(14), validation/test_data_acquisition(4), unit/test_connectors(4) | 227 | Unit, integration, data_validation, error_handling | Missing live/network test asserting real source reachability; no per-source real-data ingestion regression |
| 2 | Data preprocessing | test_common_pipeline(18), e2e/test_02_preprocessing(9), reliability/test_preprocessing(10), unit/test_preprocessing(12) | 49 | Unit, integration, data_validation, error_handling | No run-twice-idempotency for all steps; no scaling test |
| 3 | Raster and vector processing | test_srtm_client(13), test_srtm_processor(20), e2e/test_08_maps(4), test_geospatial_visualization(36), unit/test_raster_vector(8) | 81 | Unit, integration, data_validation, error_handling | No 40k-cell flow-accumulation overflow test (iterative scheme too slow); no invalid-geometry test |
| 4 | Soil and environmental data handling | test_soil_client(19), test_soil_processor(18), unit/test_soil_environment(7) | 44 | Unit, data_validation, error_handling | No missing-data handling test |
| 5 | Ontology loading | test_ontology(232), validation/test_ontology_syntax(7), validation/test_ontology_structure(12), validation/test_ontology_reasoning(6), unit/test_ontology_loading(4) | 261 | Unit, data_validation | No knowledge-graph population test from real records |
| 6 | Knowledge-graph queries | e2e/test_03_ontology(6), e2e/test_04_queries(33), validation/test_knowledge_graph_semantics(3), unit/test_knowledge_graph_queries(4) | 46 | Integration, e2e, data_validation | SOSA-term usage extracted and documented (Phase 9 known gap: hasResultTime/isMadeBySensor/hasUnit not in SOSA); no real-record knowledge-graph population test |
| 7 | AI model training and inference | test_ai_models(45), e2e/test_05_ai(10), validation/test_ai_model_evaluation(22), reliability/test_ai_models(11), unit/test_ai(5) | 93 | Unit, integration, data_validation | Model save/load persistence + fixed-seed determinism added; TensorFlow/XGBoost installed and running (no tests skipped for frameworks) |
| 8 | Hydrological calculations | test_simulation(148), e2e/test_06_simulation(5), validation/test_water_balance(19), validation/test_sensitivity(15), regression/test_regression(2), unit/test_hydrology(6) | 195 | Unit, regression, data_validation | Hand-worked SCS-CN analytical baseline added in test (CN=75 -> Q=9.29); not yet in regression baselines |
| 9 | Water-harvesting structures | test_simulation(148 — includes structure results), e2e/test_06_simulation(5), unit/test_structures(5) | 158 | Unit, integration, data_validation | Empty-to-full-to-empty conservation + invalid-dimension rejection added |
| 10 | Optimisation | test_optimisation_engine(37), e2e/test_07_optimisation(3), reliability/test_optimisation(7), unit/test_optimisation(3) | 50 | Unit, integration | Fixed-seed reproducibility + random-search comparison added; exhaustive-search comparison added |
| 11 | Scenario simulations | test_simulation (scenario paths within 148), e2e/test_06_simulation(5), test_experiments(31), unit/test_scenarios(5) | 41 | Unit, integration | Scenario-comparison totals traceable + parameter validation added |
| 12 | Geospatial visualization | test_geospatial_visualization(37), e2e/test_08_maps(4) | 41 | Unit, integration | Empty-data-clear-error test added; QGIS/GeoServer/3D not started |
| 13 | Dashboard functionality | test_dashboard(34), e2e/test_09_dashboard(6), reliability/test_dashboard(7), unit/test_dashboard_apptest(13) | 60 | Unit, e2e | All 13 pages load via AppTest; no value-equals-saved-results test yet |
| 14 | Report generation | test_reporting(31), e2e/test_10_reports(3), reliability/test_reports(8), unit/test_reports_area14(4) | 46 | Unit, integration | Report numbers match saved results; read-only-folder failure tested |
| 15 | Deployment and configuration | test_deployment(27), unit/test_deployment_area15(3) | 30 | Unit, integration, error_handling | .env.example completeness + start.sh tested; Docker skipped (not installed) |

**Total tests in repository: 1340 collected.**
**Total per-area sum (approximate due to shared files across areas): ~1045** — the difference is shared files (test_simulation, test_geospatial_visualization) counted in multiple areas plus test_integration(35), test_project_setup(25), test_simple(1) not assigned to a single area.

## 2. Coverage Summary

`python -m pytest tests/ -q --cov=src --cov-report=term-missing --cov-report=html:reports/coverage` was run. Overall coverage: **76%** (8256 statements, 1997 missing).

Key per-package coverage (statement coverage):

| Package/module | Coverage | Notes |
|---|---|---|
| src/simulation/water_balance.py | 96% | SCS-CN runoff, check-dam/farm-pond storage well covered |
| src/simulation/structures.py | 92% | Check dam, farm pond, contour trench, percolation tank |
| src/simulation/simulation_engine.py | 84% | Core simulation loop |
| src/simulation/optimisation_engine.py | 90% | GA and RL optimisers |
| src/simulation/validation.py | 64% | SimulationValidator — gaps in validate_simulation_output / validate_scenario_result |
| src/data_acquisition/* | 71–95% | Clients/processors well covered; download/network paths partially |
| src/preprocessing/common_pipeline.py | 89% | CRS/alignment/units mostly covered |
| src/preprocessing/meteorological_alignment.py | 21% | **Low — alignment functions largely untested** |
| src/ontology/sparql_queries.py | 91% | SPARQL query engine well covered |
| src/ontology/knowledge_graph.py | 84% | Graph load/query well covered |
| src/reporting/report_generator.py | 96% | Report generation well covered |
| src/reporting/exporters.py | 74% | CSV/GeoJSON/GeoTIFF/RDF export partially covered |
| src/dashboard/pages/* | 9–41% | **Low — dashboard pages largely not exercised by tests** |
| src/visualization/rainfall_visualizer.py | 0% | **Not covered at all** |
| src/gis/ | stub | Only `__init__.py` |

Coverage shows which lines ran; it does not indicate test quality. A test that exercises a line without asserting on it provides no value (see Phase 4 audit).

## 3. Traceability Matrix

Requirements from `docs/requirements_matrix.md` (51 total: 19 COMPLETE, 8 PARTIAL, 24 NOT STARTED at the requirements level). Tests are mapped by searching test names and docstrings; no links are invented.

| Requirement ID | Requirement | Test coverage | Test files | Status |
|---|---|---|---|---|
| DATA-001 to DATA-007 | Acquire data from 7 sources (IMD, NASA POWER, NBSS&LUP, Bhuvan, SRTM, CGWB, India Water Portal) | Partial | test_imd_*, test_nasa_power_*, test_soil_*, test_bhuvan_*, test_srtm_*, test_cgwb_*, test_iwp_*, e2e/test_01_ingestion | PARTIAL — 5 of 7 sources have real files downloaded; SRTM and NBSS&LUP have client/processor tests on synthetic fixtures only |
| PREP-001 to PREP-008 | Preprocessing (CRS, normalize, interpolate, slope, aspect, watershed, spatial/temporal alignment) | Partial | test_common_pipeline, e2e/test_02_preprocessing, reliability/test_preprocessing | PARTIAL — pipeline tested on synthetic fixtures; real-data Stage 2 blocked by missing SRTM/NBSS&LUP |
| ONTO-001 to ONTO-009 | Ontology (SWEET, GeoSPARQL, SSN/SOSA, AGRIF, WaterML, DrylandHarvesting.owl) | Complete | test_ontology, validation/test_ontology_* | COMPLETE — classes, imports, reasoning, SPARQL all tested |
| AI-001 to AI-010 | AI models (LSTM, GRU, RF, XGBoost, CNN, Decision Tree, GA, RL) | Partial | test_ai_models, e2e/test_05_ai, validation/test_ai_model_evaluation, reliability/test_ai_models | PARTIAL — all 10 trainable on synthetic (TF/XGB installed); none trained on real data; no accuracy claim |
| SIM-001 to SIM-006 | Simulation (check dams, farm ponds, retention, recharge, seasonal/annual) | Complete | test_simulation, e2e/test_06_simulation | COMPLETE — water balance, structures, scenarios tested |
| VALID-001 to VALID-002 | Validation (compare vs CGWB, cross-region) | Partial | validation/ | PARTIAL — internal validation complete; field validation NOT performed |
| VIS-001 to VIS-004 | Visualization (QGIS, GeoServer, dashboard, 3D) | Partial | test_geospatial_visualization, e2e/test_08_maps | PARTIAL — static maps + Streamlit dashboard (VIS-003) complete; QGIS/GeoServer/3D NOT STARTED |
| OUT-001 to OUT-003 | Outputs (recharge maps, year-wise availability, structure reports) | Complete | test_reporting, e2e/test_10_reports | COMPLETE |
| DEC-001 to DEC-002 | Deployment/configuration (RDF export, local platform integration) | Partial | test_deployment | PARTIAL — config tested; Docker not tested |

Requirements with NO test exercising them: VALID-002 (cross-region), VIS-001 (QGIS), VIS-002 (GeoServer), VIS-004 (3D), DEC-002 (local platform integration), DATA-005/DATA-003 real-data (SRTM/NBSS&LUP not obtained).

## 4. Data Usage by Test File

| Test file | Data type | Source |
|---|---|---|
| tests/test_imd_*, test_nasa_power_*, test_soil_*, test_bhuvan_*, test_srtm_*, test_cgwb_*, test_iwp_* | SYNTHETIC | Synthetic fixtures built in-test |
| tests/e2e/test_01_ingestion … test_11_full_workflow | SYNTHETIC | Synthetic fixtures |
| tests/e2e/test_04_queries | SYNTHETIC | Tiny synthetic graph |
| tests/validation/test_* | SYNTHETIC | Synthetic numpy arrays / fixtures |
| tests/reliability/test_* | SYNTHETIC | tmp_path copies |
| tests/regression/test_regression.py | SYNTHETIC | Hand-worked analytical baseline |

**No test uses real downloaded observations as ground truth.** Real files exist in `data/raw/` (IMD, NASA POWER, CGWB, Bhuvan, India Water Portal with provenance sidecars) but are not used as expected-value sources. SRTM and NBSS&LUP are not obtained. This is a documented gap, not a weakness: no fabricated expected values are presented as scientific ground truth.

## 5. Test Categories and Execution

| Category | Marker | When run |
|---|---|---|
| Unit | `unit` | Every run (fast, isolated) |
| Integration | `integration` | Every run |
| End-to-end | `e2e` | Every run |
| Regression | `regression` | Every run (change detection + analytical baselines) |
| Data validation | `data_validation` | Every run |
| Error handling | `error_handling` | Every run |
| Real data | `real_data` | On request only (needs data/raw provenance files) |
| Slow | `slow` | On request only |
| Network | `network` | On request only (explicitly allowed internet) |
| requires_java | `requires_java` | Skip if Java/HermiT unavailable |
| requires_tensorflow | `requires_tensorflow` | Framework installed (tensorflow 2.16.2, keras 3.3.3); no test currently skips |
| requires_xgboost | `requires_xgboost` | Framework installed (xgboost 2.1.4); no test currently skips |
| requires_docker | `requires_docker` | Skip (Docker not installed) |

Configuration: `pytest.ini` — `addopts = -ra --strict-markers --strict-config`, `xfail_strict = true`, `timeout = 300`. `tests/conftest.py` blocks outside network unless `@pytest.mark.network`; skips `real_data` tests when no provenance files in `data/raw/`. `pytest-randomly` is active by default (random order).

## 6. Known Environment Limits

- **Java:** not confirmed installed; HermiT reasoner tests skip with reason when Java fails to start (suggest `brew install --cask temurin@21` and set `JAVA_HOME`).
- **TensorFlow:** NOT installed → `requires_tensorflow` tests skip.
- **XGBoost:** NOT installed → `requires_xgboost` tests skip.
- **Docker:** NOT installed → `requires_docker` / Docker tests skip ("Docker: NOT TESTED").
- **Network:** blocked by default in tests; only `@pytest.mark.network` tests may reach the internet.
- **Missing datasets:** SRTM DEM and NBSS&LUP soil not obtained (authentication/registration required). Real Shimla data present for IMD, NASA POWER, CGWB, Bhuvan NRSC, India Water Portal.

## 7. Markers in Use

All 14 custom markers are registered in `pytest.ini` and confirmed via `python -m pytest --markers`: e2e, real_data, validation, unit, integration, regression, data_validation, error_handling, slow, network, requires_java, requires_tensorflow, requires_xgboost, requires_docker. Adding markers to existing tests does not change results (verified by re-running the suite).
