# Next Steps

## Immediate Next Tasks (in order)

1. **Resolve TD-001 (Watershed Selection)** — Select a specific watershed or dryland region in India with data coverage across sources. This is a prerequisite for meaningful spatial analysis.

2. **Resolve TD-003 (CGWB Groundwater Observations)** — Investigate CGWB groundwater data availability for validation (VALID-001).

3. **Prompt 22 — Validation against CGWB Observations** — Compare simulation predictions with CGWB observations; cross-validate across dryland regions where data permits.

## STAGE 3 — Complete

4. **Prompt 14 — AI Models** — COMPLETE. All 10 model frameworks implemented:
   - AI-003 (Random Forest runoff): Trainable (sklearn)
   - AI-005 (Random Forest recharge): Trainable (sklearn)
   - AI-007 (Genetic Algorithms): Trainable (from scratch)
   - AI-008 (Reinforcement Learning): Trainable (from scratch)
   - AI-010 (Decision Trees): Trainable (sklearn)
   - AI-001 (LSTM): Blocked (TensorFlow not installed)
   - AI-002 (GRU): Blocked (TensorFlow not installed)
   - AI-004 (XGBoost runoff): Blocked (XGBoost not installed)
   - AI-006 (XGBoost recharge): Blocked (XGBoost not installed)
   - AI-009 (CNN): Blocked (TensorFlow not installed)

5. **Prompt 15 — Water-Harvesting Simulation & Optimisation Engine** — COMPLETE. Simulation engine with soil-water bucket, percolation, water availability, missing data handling.

6. **Prompt 16 — Complete the Hydrological Simulation Engine** — COMPLETE. Added soil-water storage bucket model with percolation, spatially differentiated simulation, water availability calculation, explicit missing data handling.

7. **Prompt 17 — Water-Harvesting Structure Scenario Modelling** — COMPLETE. All four structure types implemented (Check Dam, Farm Pond, Contour Trench, Percolation Tank); scenario comparison framework for no-intervention, individual structures, combinations, different parameters, different rainfall conditions.

8. **Prompt 18 — AI-Assisted Water-Harvesting Optimisation** — COMPLETE. Real GA (AI-007) and Q-learning RL (AI-008) implementations connected to the simulation engine. Fitness/reward derived from actual simulation outputs. StructureSitingRecommendation and RecommendationGenerator for recommendation outputs. Constraint enforcement (budget limit, non-negative areas). Reproducibility via random_seed.

9. **Prompt 19 — AI-Assisted Water-Harvesting Optimisation Integration** — COMPLETE. Integration layer connects AI models, simulation engine, and knowledge graph:
   - DataToAIAdapter: prepares data from acquisition/preprocessing for AI model inputs
   - AIToSimulationAdapter: passes AI predictions into simulation engine
   - SimulationToKGAdapter: writes simulation results to knowledge graph as RDF triples
   - KGQueryAdapter: SPARQL queries for integrated results
   - IntegratedPipeline: orchestrates full end-to-end flow (Data→AI→Simulation→KG→Queries)
   - IntegratedResult: aggregated result with full provenance tracking
   - ModelVersionRecord / SimulationConfigurationRecord: version and config tracking
   - Data provenance: distinguishes observed, predicted, and simulated outputs
   - Blocked model handling: TensorFlow/XGBoost models reported as SKIPPED with documented reason

10. **Prompt 20 — Run Reproducible Simulation Experiments** — COMPLETE. Experiment runner with baseline, intervention, rainfall variation, and annual scenarios:
    - ExperimentConfig / ExperimentDataConfig / ExperimentScenarioConfig / ExperimentStructureConfig / ExperimentOptimisationConfig dataclasses
    - ExperimentRunner executes scenarios, comparisons, and optimisation
    - ExperimentRecorder saves structured results (JSON + CSV)
    - YAML configuration files in configs/experiments/
    - All results marked as synthetic_test_fixture — never presented as real observations
    - Fixed random seeds for reproducibility
    - 31 tests covering configs, runner, recorder, YAML loading, reproducibility

11. **Prompt 21 — Geospatial Visualization and Map Generation** — COMPLETE. Static geospatial visualization with matplotlib/geopandas/rasterio:
    - GeospatialVisualizer: study area, watershed, rainfall, soil, land use, elevation, slope, groundwater, structures, simulation outputs, recommendations layers
    - MapExporter: PNG, PDF, GeoTIFF export with metadata sidecar
    - LayerProvenance enum: observed/predicted/simulated tracking
    - LayerType enum: boundary/raster/vector_point/vector_polygon
    - Missing values masked (never mapped as zero)
    - CRS preserved and documented for every layer
    - All layers marked as synthetic_test_fixture
    - 36 tests covering layer management, CRS, rendering, export, reproducibility
    - TD-011 (Dash/Streamlit) and TD-012 (CesiumJS/Kepler.gl) remain UNRESOLVED — static matplotlib approach is interim pending tech decisions

## STAGE 4 Tasks (after STAGE 3 complete)

12. **Visualization & Dashboard** — QGIS/GeoServer, Dash/Streamlit, CesiumJS/Kepler.gl; recharge volume maps; year-wise availability; per-village reports. (Not started — TD-011/TD-012 unresolved)

## STAGE 5 Tasks (after STAGE 4 complete)

13. **Final Validation & Delivery** — Full pipeline integration test; requirements traceability audit; scientific integrity review; final delivery package. (Not started)

## Rules for Marking Complete

- Do NOT mark a task complete unless its implementation AND verification (tests) have actually occurred.
- All 51 requirements in docs/requirements_matrix.md must be verified before STAGE 5.
