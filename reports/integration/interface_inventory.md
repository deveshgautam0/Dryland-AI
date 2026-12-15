# Interface Inventory — End-to-End Workflow Stages 1–12

Source: `src/`, `configs/`, `docs/system_architecture.md`, `docs/implementation_plan.md`.
All signatures copied verbatim from source files. "Stub" = directory has only `__init__.py`.

## Stage 1 — Access available source datasets (Data Acquisition)

| Module | Function / class (real signature) | Input | Output | Connects to next stage? | Status |
|---|---|---|---|---|---|
| `src/data_acquisition/imd_client.py` | `IMDClient` (class); `imdlib.get_data()` / `imdlib.open_data()` | source path / server | IMD rainfall data | → preprocessing | partial (imdlib 0.4.0 not on PyPI; 0.1.21 installed; `DownloadError`/`DataNotAvailableError` missing → 4 test failures) |
| `src/data_acquisition/nasa_power_client.py` | `NASAPowerClient` (class); NASA POWER REST API | coordinates, dates | ET + meteorology JSON/CSV | → preprocessing | partial (client implemented; live API retrieval not tested) |
| `src/data_acquisition/soil_client.py` | `SoilClient.ingest_file()` | shapefile/GeoPackage/GeoParquet | soil attributes + CRS | → preprocessing | partial (no genuine data downloaded) |
| `src/data_acquisition/bhuvan_client.py` | `BhuvanClient.download_lulc_geotiff()` / `get_lulc_legend()` | WMS GetMap params | LULC GeoTIFF + class codes | → preprocessing | partial (registration required; no genuine data) |
| `src/data_acquisition/srtm_client.py` | `SRTMClient.ingest_file()` | GeoTIFF | elevation + CRS/bounds/resolution | → preprocessing | partial (no genuine data; slope/aspect/flow derived, not measured) |
| `src/data_acquisition/cgwb_client.py` | `CGWBClient.ingest_file()` | CSV | groundwater levels + dates | → preprocessing | partial (no genuine data; manual download required) |
| `src/data_acquisition/india_water_portal_client.py` | `IndiaWaterPortalClient.ingest_file()` | shapefile/GeoJSON/KML | boundaries + CRS | → preprocessing | partial (no genuine data) |
| `src/data_acquisition/__init__.py` | imports all clients above | — | — | — | partial (imports `imd_client` → `imdlib`; blocks all data-acquisition tests if imdlib missing) |

**Blocker:** No genuine data downloaded for any of the 7 sources; all `data/raw/*` and `data/processed/*` contain only `.gitkeep`. Access methods unverified for all sources. IMD `imdlib` version mismatch (code/tests assume 0.4.0; PyPI max is 0.1.21).

## Stage 2 — Preprocess and validate environmental and geographic data

| Module | Function / class (real signature) | Input | Output | Connects to next stage? | Status |
|---|---|---|---|---|---|
| `src/preprocessing/common_pipeline.py` | Common preprocessing pipeline (CRS, spatial/temporal alignment, missing data, duplicates, units, quality report) | raw datasets | processed rasters/CSVs | → ontology / simulation | partial (implemented + 20 tests passing; no genuine data to process) |
| `src/preprocessing/meteorological_alignment.py` | IMD vs NASA POWER date alignment / missing-date detection (values preserved, never merged) | rainfall + ET series | aligned time series | → AI inputs | partial |
| `src/gis/` | stub — only `__init__.py` | — | — | — | stub (slope/aspect/watershed boundary generation not in `src/gis/`) |

**Note:** Slope/aspect/watershed logic lives in `src/data_acquisition/srtm_processor.py` (finite difference, D8 flow) — not in `src/gis/` which is a stub.

## Stage 3 — Represent information in the ontology and knowledge graph

| Module | Function / class (real signature) | Input | Output | Connects to next stage? | Status |
|---|---|---|---|---|---|
| `src/ontology/knowledge_graph.py` | `KnowledgeGraph.__init__(output_dir=None)` | — | rdflib Graph (bound namespaces dh, sweet, geo, ssn, sosa, agrif, wml, time) | → queries | working (226 ontology tests pass) |
| | `KnowledgeGraph.load_ontology(ontology_path)` | OWL file path | graph populated | — | working |
| | `KnowledgeGraph.add_triple(subject, predicate, object)` / `add_triples(triples)` | RDF triples | triples added | → queries | working |
| | `KnowledgeGraph.query(sparql_query, initNs)` | SPARQL string | rdflib Result | → dash/reporting | working |
| | `KnowledgeGraph.query_as_dict(sparql_query, initNs)` | SPARQL string | list[dict] | → dash/reporting | working |
| | `KnowledgeGraph.serialize(format, destination, filename)` | format + path | serialized file/string | → reporting (RDF export DEC-001) | working |
| | `KnowledgeGraph.validate_graph()` | — | dict of class/property/individual/triple counts | — | working |
| `ontology/DrylandHarvesting.owl` | OWL 2 DL ontology file | — | 55 classes, 60 object props, 26 datatype props, 747 triples (per current_state.md) | → KG | working (validated by scripts/validate_ontology.py) |

**Note:** `src/reasoning/` is a stub (only `__init__.py`). SPARQL reasoning is provided via `rdflib` in `KnowledgeGraph` + `SPARQLQueryEngine` (TD-007 RESOLVED: rdflib, Jena/RDF4J not needed).

## Stage 4 — Retrieve information through semantic queries

| Module | Function / class (real signature) | Input | Output | Connects to next stage? | Status |
|---|---|---|---|---|---|
| `src/ontology/sparql_queries.py` | `SPARQLQueryEngine.__init__(knowledge_graph)` | KnowledgeGraph | query engine | → AI inputs / dashboard | working |
| | `get_rainfall_observations(state, start_date, end_date, limit)` | filters | list[dict] (obs, date, value, unit, station) | — | working (queries empty graph → []) |
| | `get_groundwater_observations(state, district, start_date, end_date, limit)` | filters | list[dict] | — | working |
| | `get_soil_characteristics(state, soil_type, limit)` | filters | list[dict] | — | working |
| | `get_land_use_categories(state, land_use_type, limit)` | filters | list[dict] | — | working |
| | `get_elevation_data(state, min_elevation, max_elevation, limit)` | filters | list[dict] | — | working |
| | `get_check_dams(state, watershed, limit)` | filters | list[dict] | — | working |
| | `get_farm_ponds(state, limit)` | filters | list[dict] | — | working |
| | `get_simulation_scenarios(scenario_type, limit)` | filters | list[dict] | — | working |
| | `get_ai_model_outputs(model_name, limit)` | filters | list[dict] | — | working |
| `src/integration/integration_pipeline.py` | `KGQueryAdapter.__init__(knowledge_graph)` | KnowledgeGraph | query adapter | → dashboard | working |
| | `KGQueryAdapter.query_scenario_results(scenario_id)` | scenario_id | list[dict] | — | working |
| | `KGQueryAdapter.query_structure_performance(structure_id)` | structure_id | list[dict] | — | working |
| | `KGQueryAdapter.query_all_simulation_scenarios()` | — | list[dict] | — | working |
| | `KGQueryAdapter.query_water_availability_summary()` | — | list[dict] | — | working |

**Gap:** All SPARQL queries return empty lists until triples are populated (no genuine data; simulation results can be written via `SimulationToKGAdapter`).

## Stage 5 — Prepare AI model inputs

| Module | Function / class (real signature) | Input | Output | Connects to next stage? | Status |
|---|---|---|---|---|---|
| `src/integration/integration_pipeline.py` | `DataToAIAdapter.__init__()` | — | adapter | → model execution | working |
| | `DataToAIAdapter.prepare_regression_inputs(rainfall_mm, et_mm, soil_group, land_use, catchment_area_m2, target_values=None, feature_names=None, target_name="target")` | rainfall/ET series + soil + land use + area | dict with X (feature matrix), feature_names, target_name, cn_value, slope_percent, provenance, source_identifiers | → AI models | working |
| | `DataToAIAdapter.prepare_classification_inputs(suitability_features, suitability_labels=None, feature_names=None, target_name="suitability_class")` | tabular features + labels | dict with X, y, feature_names, provenance | → AI models | working |
| `src/models/data_prep.py` | `get_model_data_spec(model_id)` / `create_train_val_test_split(...)` / `DataPrepError` | model_id | ModelDataSpec / split | → model train | working |
| `src/simulation/water_balance.py` | `cn_for_soil_land_use(soil_group, land_use, hydrological_condition="fair")` | soil group + land use | CN value (ASSUMED, TR-55 typical) | → simulation | working |

**Note:** `slope_percent` is hardcoded to 5.0 (ASSUMED, would come from SRTM DEM processing) — documented in source.

## Stage 6 — Execute the available AI models

| Module | Function / class (real signature) | Input | Output | Connects to next stage? | Status |
|---|---|---|---|---|---|
| `src/models/model_implementations.py` | `create_model(model_id, random_seed=42, **kwargs)` → `BaseAIModel` | model ID | model instance | → simulation | working (factory) |
| | `SklearnRegressionModel` (AI-003 runoff, AI-005 recharge): `train(X, y, feature_names, target_name, ...)` → `TrainingMetadata`; `predict(X)` → `ModelResult` | X, y | trained model + predictions | → simulation | working (sklearn installed; 4 trainable) |
| | `SklearnClassificationModel` (AI-010 suitability): `train(...)` / `predict(X)` → `ModelResult` | X, y | trained model + predictions | → simulation | working |
| | `GeneticAlgorithmOptimiser` (AI-007): `train(variable_bounds, variable_types, fitness_function=None, ...)` → `TrainingMetadata`; `predict()` → `ModelResult` | bounds + fitness | best solution | → optimisation | working (from scratch) |
| | `ReinforcementLearningOptimiser` (AI-008): `train(environment=None, reward_function=None, n_episodes=None)` → `TrainingMetadata`; `predict(state=None)` → `ModelResult` | env + reward | Q-table + policy | → optimisation | working (from scratch) |
| | `TensorFlowModelBase` (AI-001 LSTM, AI-002 GRU, AI-009 CNN): `train/predict/evaluate` → raises `DataPrepError` | — | — | — | blocked (TensorFlow not installed) |
| | `XGBoostModelBase` (AI-004, AI-006): `train/predict/evaluate` → raises `DataPrepError` | — | — | — | blocked (XGBoost not installed) |
| `src/models/ai_architecture.py` | `get_model_config(model_id)` → `ModelSpecification`; `AI_MODEL_REGISTRY` (10 models AI-001..AI-010) | model ID | spec | — | working |

**Gap:** 5 of 10 models blocked by missing frameworks (TF: AI-001, AI-002, AI-009; XGB: AI-004, AI-006). No genuine training data available; no model is "trained" against real observations. All model outputs are `is_simulated=True` or untrained.

## Stage 7 — Run water-harvesting simulations

| Module | Function / class (real signature) | Input | Output | Connects to next stage? | Status |
|---|---|---|---|---|---|
| `src/simulation/simulation_engine.py` | `WaterHarvestingSimulationEngine.__init__()` | — | engine (registry + validator) | → optimisation / KG | working (148 simulation tests pass) |
| | `Engine.add_check_dam(**kwargs)` / `add_farm_pond(**kwargs)` / `add_structure(structure)` | structure params | structure added to registry | — | working |
| | `Engine.run_simulation(scenario_config, inputs, ai_model_ids=None)` → `SimulationOutput` | ScenarioConfig + SimulationInputs | SimulationOutput (all values simulated) | → KG / reporting | working |
| | `Engine.run_scenario(scenario_config, inputs, ai_model_ids=None)` → `ScenarioResult` | ScenarioConfig + SimulationInputs | ScenarioResult | → comparison | working |
| | `Engine.compare_scenarios(comparison_id, results, metric)` → `ScenarioComparison` | list[ScenarioResult] | ScenarioComparison | → reporting | working |
| `src/simulation/simulation_engine.py` | `build_simulation_inputs(rainfall_series_mm, et_series_mm, soil_group, land_use, catchment_area_m2, ...)` → `SimulationInputs` | data series | SimulationInputs | ← preprocessing / AI inputs | working |
| `src/simulation/water_balance.py` | `scs_cn_runoff(rainfall_mm, cn)` → runoff depth; `compute_water_balance(rainfall, et, cn)` → `WaterBalanceResult`; `estimate_recharge_m3(...)`; structure storage funcs (`check_dam_storage_m3`, `farm_pond_storage_m3`, `contour_trench_storage_m3`, `percolation_tank_storage_m3`) | inputs | depths/volumes | → simulation | working |
| `src/simulation/structures.py` | `create_check_dam(structure_id, catchment_area_m2, dam_height_m, ...)` → `CheckDam`; `create_farm_pond(...)`, `create_contour_trench(...)`, `create_percolation_tank(...)` | params | structure object | → simulation engine | working |
| | `Structure.simulate_time_step(runoff_m3, duration_hr, evaporation_loss_m3, seepage_loss_m3)` → `StructureResult` | runoff + losses | StructureResult | → simulation | working |
| `src/simulation/validation.py` | `SimulationValidator` — water-balance checks, safeguards | output | ValidationResult | — | working |

**Gap:** Simulation uses synthetic test fixtures only; no genuine data; parameters documented as ASSUMED (CN, trap efficiency, fill factor, recharge coefficient).

## Stage 8 — Run the required optimisation methods

| Module | Function / class (real signature) | Input | Output | Connects to next stage? | Status |
|---|---|---|---|---|---|
| `src/simulation/optimisation_engine.py` | `SimulationBasedFitnessEvaluator(rainfall_mm_per_step, et_mm_per_step, soil_group, land_use, catchment_area_m2)` | climate inputs | evaluator | → GA/RL | working |
| | `GeneticAlgorithmOptimiser(problem, evaluator, population_size=20, generations=10, random_seed=42, budget_inr)` → `.optimise()` | problem + evaluator | OptimisationResult | → recommendation | working |
| | `ReinforcementLearningOptimiser(problem, evaluator, n_episodes=20, random_seed=42, budget_inr)` → `.optimise()` | problem + evaluator | OptimisationResult | → recommendation | working |
| | `RecommendationGenerator().generate_from_ga_result(recommendation_id, result, evaluator, problem)` → `StructureSitingRecommendation` | GA result | recommendation | → reporting | working |
| | `RecommendationGenerator().generate_from_rl_result(...)` → `StructureSitingRecommendation` | RL result | recommendation | → reporting | working |
| `src/simulation/optimisation.py` | `default_structure_siting_problem()` → `OptimisationProblem`; `DecisionVariable`, `Constraint`, `ObjectiveFunction`, `OptimisationResult` | — | problem definition | → optimisation engine | working |
| `src/integration/integration_pipeline.py` | `IntegratedPipeline.run_optimisation(problem=None, n_check_dams_range=(0,10), n_farm_ponds_range=(0,10), budget_inr=DEFAULT_BUDGET_INR)` → `IntegrationStepResult` | problem + bounds | GA + RL results + recommendations | → KG / dashboard | working |

**Gap:** GA/RL use simulation-based fitness (not field data); costs are ASSUMED (INR); no field validation.

## Stage 9 — Generate scenario comparisons

| Module | Function / class (real signature) | Input | Output | Connects to next stage? | Status |
|---|---|---|---|---|---|
| `src/simulation/scenario.py` | `create_seasonal_scenario(scenario_id, season_name, start_date, end_date, structures=None, time_step_hr=24.0)` → `ScenarioConfig` | params | ScenarioConfig | → simulation | working |
| | `create_annual_scenario(scenario_id, year, start_date, end_date, structures=None, time_step_hr=24.0)` → `ScenarioConfig` | params | ScenarioConfig | → simulation | working |
| | `create_rainfall_variation_scenario(scenario_id, base_scenario, variation_factor)` → `ScenarioConfig` | base + factor | ScenarioConfig | → simulation | working |
| | `ScenarioComparator.compare(comparison_id, results, metric, baseline_scenario_id=None)` → `ScenarioComparison` | list[ScenarioResult] | comparison | → reporting | working |
| | `ScenarioComparator.get_summary_table(comparison_id)` → list[dict]; `to_dict(comparison_id)` → dict | comparison_id | summary | — | working |
| `src/experiments/experiment_runner.py` | `ExperimentRunner` — baseline, intervention, rainfall variation, annual scenarios | ExperimentConfig | ExperimentRecord | → reporting | working |

**Gap:** All scenarios use synthetic test fixtures; no genuine climate data.

## Stage 10 — Display geospatial results

| Module | Function / class (real signature) | Input | Output | Connects to next stage? | Status |
|---|---|---|---|---|---|
| `src/visualization/geospatial_visualizer.py` | `GeospatialVisualizer.__init__(output_dir=None, default_crs="EPSG:4326")` | — | visualizer | → map file | working |
| | `Visualizer.add_layer(name, layer_type, data, crs, provenance, units, value_min, value_max, cmap, ...)` | layer data | layer added | → render | working |
| | `Visualizer.render_map(config=None, filename=None, layer_names=None, ...)` → `Path` | config | PNG map file | → dashboard / reporting | working |
| | `Visualizer.render_scenario_comparison(scenario_maps, filename=None, title)` → `Path` | dict[name→Path] | comparison PNG | → reporting | working |
| `src/visualization/map_export.py` | `MapExporter` — PNG, PDF, GeoTIFF export with metadata sidecar | map + metadata | exported files | → reporting | working |
| `src/visualization/rainfall_visualizer.py` | rainfall visualizer (daily/monthly/annual plots, spatial maps) | rainfall data | plots | → dashboard | working |

**Gap:** Static matplotlib only. QGIS (VIS-001), GeoServer (VIS-002), CesiumJS/Kepler.gl 3D (VIS-004) NOT STARTED (TD-011/TD-012 unresolved). All layers marked synthetic_test_fixture.

## Stage 11 — Display dashboard outputs

| Module | Function / class (real signature) | Input | Output | Connects to next stage? | Status |
|---|---|---|---|---|---|
| `src/dashboard/app.py` | `main()` — Streamlit app, page routing | — | Streamlit server (localhost:8501) | → pages | working (34 dashboard tests pass) |
| `src/dashboard/pages/*.py` (13 pages) | `render()` per page: overview, study_area, geographic_map, environmental_data, structures, scenarios, simulation, ai_predictions, optimisation, comparison, reporting, export (+study_area) | session state | rendered page | → export/reporting | working (UI loads) |

**Note:** `app/` (root) is `__init__.py` only; the actual dashboard is `src/dashboard/`. A page that loads is NOT a working feature — values must be compared with backend results (Step 6).

## Stage 12 — Generate downloadable reports

| Module | Function / class (real signature) | Input | Output | Connects to next stage? | Status |
|---|---|---|---|---|---|
| `src/reporting/report_generator.py` | `ReportGenerator.__init__(output_dir=None)` | — | generator | → export | working |
| | `ReportGenerator.generate_report(report_id, report_title, experiment_record=None, simulation_output=None, study_area_info=None, dataset_sources=None, input_assumptions=None, structure_details=None, ai_model_outputs=None, limitations=None)` → `ReportOutput` | inputs | ReportOutput (11 sections) | → save_report | working |
| | `generate_report(...)` convenience function → `ReportOutput` | — | ReportOutput | — | working |
| | `ReportGenerator.save_report(report_output, filename=None)` → `Path` | ReportOutput | JSON report file | → download | working |
| `src/reporting/chart_generator.py` | `ChartGenerator` — rainfall, scenario comparison, water balance pie, structure performance, seasonal charts | data | chart files | → reports | working |
| `src/reporting/exporters.py` | `DataExporter` — CSV, GeoJSON, GeoTIFF, RDF, PDF export | data + provenance | exported files | → download | working |

**Gap:** Report numbers must be verified to match actual simulation outputs (Step 6). All reports marked `data_source="synthetic_test_fixture"`.

## Summary of gaps / missing connections

| Stage | Gap | Severity |
|---|---|---|
| 1 | No genuine data for any of 7 sources; imdlib 0.4.0 unavailable (PyPI max 0.1.21) | High |
| 2 | `src/gis/` is a stub; no genuine data to preprocess | Medium |
| 3 | Ontology populated but no real triples from measured data | Low (ontology itself works) |
| 4 | SPARQL queries return empty until triples written | Low |
| 5 | `slope_percent` hardcoded to 5.0 (ASSUMED) | Medium |
| 6 | 5 of 10 AI models blocked (TF/XGB not installed); none trained on real data | High |
| 7 | Simulation uses synthetic fixtures; parameters ASSUMED; no field validation | High |
| 8 | GA/RL costs ASSUMED; no field validation | Medium |
| 9 | Scenarios use synthetic fixtures | Medium |
| 10 | QGIS/GeoServer/3D not started; static matplotlib only | Medium |
| 11 | Dashboard loads but backend→UI value parity not yet verified | Medium |
| 12 | Reports generated but not yet verified against backend results | Medium |

**Critical:** No end-to-end chain can be claimed with real data. The integrated pipeline (`IntegratedPipeline.run_full_pipeline`) works end-to-end on synthetic test fixtures with provenance tracking, marking blocked models as SKIPPED/FAILED.
