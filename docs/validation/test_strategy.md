# Test Strategy — Prompt 31

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-16
Environment: Python 3.11.15 (venv `.venv/`)

## 1. Test Inventory by Area

The table below inventories every test area from Part A of Prompt 31, listing existing test files, test counts, categories covered, and gaps.

| # | Area | Test Files | Test Count | Categories Covered | Gaps |
|---|------|-----------|------------|-------------------|------|
| 1 | Data acquisition | tests/test_imd_client.py (16), tests/test_imd_processor.py (14), tests/test_nasa_power_client.py (15), tests/test_nasa_power_processor.py (19), tests/test_soil_client.py (19), tests/test_soil_processor.py (18), tests/test_bhuvan_client.py (15), tests/test_bhuvan_processor.py (16), tests/test_srtm_client.py (13), tests/test_srtm_processor.py (20), tests/test_cgwb_client.py (21), tests/test_cgwb_processor.py (19), tests/test_iwp_client.py (14) | 240 | Unit, integration, data_validation, error_handling | Missing real-data ingestion test for each source |
| 2 | Preprocessing | tests/test_common_pipeline.py (18) | 18 | Unit, data_validation, error_handling | No synthetic-data preprocessing test; no scaling test |
| 3 | Raster and vector processing | tests/test_srtm_client.py (13), tests/test_srtm_processor.py (20) | 33 | Unit, data_validation, error_handling | No large-raster scalability test; no invalid-geometry test |
| 4 | Soil and environmental data | tests/test_soil_client.py (19), tests/test_soil_processor.py (18) | 37 | Unit, data_validation, error_handling | No soil-type lookup table completeness test; no missing-data handling test |
| 5 | Ontology loading | tests/test_ontology.py (232), tests/validation/test_ontology_syntax.py (7), tests/validation/test_ontology_structure.py (12), tests/validation/test_ontology_reasoning.py (6) | 257 | Unit, data_validation | No knowledge-graph population test from real records |
| 6 | Knowledge-graph queries | tests/e2e/test_03_ontology.py (6), tests/e2e/test_04_queries.py (33) | 39 | Integration, e2e, data_validation | **tests/validation/test_knowledge_graph_semantics.py missing** — no test for observation-to-feature links, units, timestamps, coordinate bounds |
| 7 | AI model training and inference | tests/test_ai_models.py (45), tests/e2e/test_05_ai.py (10), tests/validation/test_ai_model_evaluation.py (22) | 77 | Unit, integration, data_validation | No trained-model persistence test; no XGBoost/TensorFlow fallback test |
| 8 | Hydrological calculations | tests/test_simulation.py (148), tests/e2e/test_06_simulation.py (5), tests/validation/test_water_balance.py (19), tests/validation/test_sensitivity.py (15) | 184 | Unit, regression, data_validation | No hand-worked analytical baseline saved; no long-sequence (100+ year) test |
| 9 | Water-harvesting structures | tests/test_simulation.py (148), tests/e2e/test_06_simulation.py (5) | 153 | Unit, integration, data_validation | No empty-to-full-to-empty cycle test with real data; no per-structure capacity boundary test |
| 10 | Optimisation | tests/test_optimisation_engine.py (37), tests/e2e/test_07_optimisation.py (3) | 40 | Unit, integration | No fixed-seed reproducibility test; no comparison to baseline on small problem |
| 11 | Scenario comparisons | tests/test_simulation.py (scenarios), tests/e2e/test_06_simulation.py (5) | Part of 148+5 | Unit, integration | No scenario-comparison consistency test; no baseline comparison test |
| 12 | Geospatial visualization | tests/test_geospatial_visualization.py (36), tests/e2e/test_08_maps.py (4) | 40 | Unit, integration | No large-map rendering performance test; no invalid-geometry handling test |
| 13 | Dashboard functionality | tests/test_dashboard.py (34), tests/e2e/test_09_dashboard.py (6) | 40 | Unit, e2e | No dashboard value-vs-backend consistency test; no invalid-user-input test |
| 14 | Report generation | tests/test_reporting.py (31), tests/e2e/test_10_reports.py (3) | 34 | Unit, integration | No report-with-simulation-output test; no missing-data report test |
| 15 | Deployment and configuration | tests/test_deployment.py (27) | 27 | Unit, integration, error_handling | No Docker test (Docker not installed); no environment-variable missing test |

**Total tests in repository: 1171** (excluding the 1 xfailed end-to-end test).

## 2. Coverage Summary

`pytest tests/ --cov=src --cov-report=term-missing` was NOT run as part of this prompt. Coverage measurement is pending. The coverage report will show which lines of source code are executed by tests, but coverage does not indicate test quality — a test that exercises a line without asserting on it provides no value.

## 3. Traceability Matrix

| Requirement ID | Requirement | Test Coverage | Test Files | Status |
|----------------|-------------|---------------|------------|--------|
| DATA-001 to DATA-007 | Data acquisition from 7 sources | Partial | tests/test_imd_client.py, tests/test_nasa_power_client.py, etc. | PARTIAL — 5 of 7 sources have tests with real data; SRTM and NBSS&LUP have client/processor tests but no real data |
| PREP-001 to PREP-008 | Preprocessing pipeline | Partial | tests/test_common_pipeline.py | PARTIAL — pipeline tested but not with real data (Stage 2 blocked) |
| ONTO-001 to ONTO-009 | Ontology | Complete | tests/test_ontology.py, tests/validation/test_ontology_*.py | COMPLETE |
| AI-001 to AI-010 | AI models | Partial | tests/test_ai_models.py, tests/e2e/test_05_ai.py, tests/validation/test_ai_model_evaluation.py | PARTIAL — 5 trainable models tested on synthetic data; 5 blocked models have no trainable test |
| SIM-001 to SIM-006 | Simulation | Complete | tests/test_simulation.py, tests/e2e/test_06_simulation.py | COMPLETE (simulation engine verified) |
| VALID-001 to VALID-002 | Validation | Partial | tests/validation/ | PARTIAL — internal validation complete; field validation NOT performed |
| VIS-001 to VIS-004 | Visualization | Partial | tests/test_geospatial_visualization.py, tests/e2e/test_08_maps.py | PARTIAL — static visualization complete; QGIS/GeoServer/3D not started |
| OUT-001 to OUT-003 | Reports | Complete | tests/test_reporting.py, tests/e2e/test_10_reports.py | COMPLETE |
| DEC-001 to DEC-002 | Deployment/configuration | Partial | tests/test_deployment.py | PARTIAL — deployment config tested; Docker not tested |

## 4. Data Usage by Test File

| Test File | Data Type | Source |
|-----------|-----------|---------|
| tests/test_imd_client.py | SYNTHETIC | Synthetic fixtures |
| tests/test_nasa_power_client.py | SYNTHETIC | Synthetic fixtures |
| tests/test_soil_client.py | SYNTHETIC | Synthetic fixtures |
| tests/test_bhuvan_client.py | SYNTHETIC | Synthetic fixtures |
| tests/test_srtm_client.py | SYNTHETIC | Synthetic fixtures |
| tests/test_cgwb_client.py | SYNTHETIC | Synthetic fixtures |
| tests/test_iwp_client.py | SYNTHETIC | Synthetic fixtures |
| tests/e2e/test_01_ingestion.py | SYNTHETIC | Synthetic fixtures |
| tests/e2e/test_02_preprocessing.py | SYNTHETIC | Synthetic fixtures |
| tests/e2e/test_04_queries.py | SYNTHETIC | Tiny synthetic graph |
| tests/e2e/test_05_ai.py | SYNTHETIC | Synthetic numpy arrays |
| tests/e2e/test_06_simulation.py | SYNTHETIC | Synthetic rainfall/ET series |
| tests/e2e/test_07_optimisation.py | SYNTHETIC | Synthetic bounds |
| tests/e2e/test_08_maps.py | SYNTHETIC | Synthetic polygon |
| tests/e2e/test_09_dashboard.py | SYNTHETIC | No data |
| tests/e2e/test_10_reports.py | SYNTHETIC | Synthetic SimulationOutput |
| tests/e2e/test_11_full_workflow.py | SYNTHETIC | Synthetic fixtures |
| tests/validation/test_ai_model_evaluation.py | SYNTHETIC | Synthetic numpy arrays |
| tests/validation/test_data_acquisition.py | SYNTHETIC | Synthetic fixtures |
| tests/validation/test_real_data_function.py | SYNTHETIC | Synthetic fixtures |
| tests/validation/test_sensitivity.py | SYNTHETIC | Synthetic fixtures |
| tests/validation/test_water_balance.py | SYNTHETIC | Synthetic fixtures |
| tests/validation/test_units.py | SYNTHETIC | Synthetic values |

**No test uses real data from `data/raw/`.** All tests use synthetic test fixtures. This is a gap — Step 6 below adds real-data tests in `tests/reliability/`.

## 5. Test Categories and Execution

| Category | Marker | Test Files | When Run |
|----------|--------|------------|----------|
| Unit | `unit` | tests/test_*.py | Every run (`pytest tests/`) |
| Integration | `integration` | tests/test_integration.py, tests/e2e/test_*.py | Every run |
| End-to-end | `e2e` | tests/e2e/test_*.py | Every run |
| Regression | `regression` | None dedicated | Not yet implemented |
| Data validation | `data_validation` | tests/validation/test_*.py | Every run |
| Error handling | `error_handling` | None dedicated | Not yet implemented |
| Real data | `real_data` | None | Not yet implemented |
| Slow | `slow` | None dedicated | Not yet implemented |
| Network | `network` | None dedicated | Not yet implemented |
| requires_java | `requires_java` | tests/validation/test_ontology_reasoning.py | Skip if no Java |
| requires_tensorflow | `requires_tensorflow` | None | Skip (TensorFlow not installed) |
| requires_xgboost | `requires_xgboost` | None | Skip (XGBoost not installed) |
| requires_docker | `requires_docker` | None | Skip (Docker not installed) |

## 6. Missing Test Directories

| Directory | Status | Reason |
|-----------|--------|--------|
| `tests/reliability/` | **MISSING** | Fault-injection tests (missing file, corrupted file, network failure, etc.) not yet created |
| `tests/regression/` | **MISSING** | Regression baselines not yet created |

## 7. Known Gaps to Address in Step 4

1. **tests/reliability/** — Create fault-injection tests for all 15 error conditions in Prompt 30 Step 5.
2. **tests/regression/** — Create regression baselines for water-balance calculations, AI model outputs, and simulation results.
3. **tests/validation/test_knowledge_graph_semantics.py** — Create knowledge-graph semantic validation tests (observation-to-feature links, units, timestamps, coordinates).
4. **tests/test_ai_models.py** — Add tests for blocked models (TensorFlow/XGBoost) that verify clear `DataPrepError` messages.
5. **tests/test_simulation.py** — Add hand-worked analytical baseline for water-balance calculations.
6. **tests/test_dashboard.py** — Add dashboard value-vs-backend consistency test.
7. **tests/test_reporting.py** — Add report generation test with simulation output.