# Next Steps

## Immediate Next Tasks (in order)

1. **Resolve TD-001 (Watershed Selection)** — Select a specific watershed or dryland region in India with data coverage across sources. This is a prerequisite for meaningful spatial analysis.

2. **Resolve TD-003 (CGWB Groundwater Observations)** — Investigate CGWB groundwater data availability for validation (VALID-001).

3. **Prompt 24 — Application Deployment and Reproducible Execution** — COMPLETE.
   - Dockerfile, docker-compose.yml, scripts/start.sh, requirements.txt
   - docs/DEPLOYMENT.md, README.md deployment instructions
   - 26 tests covering config validation, startup, error handling

4. **Prompt 25 — End-to-End System Integration and Demonstration** — COMPLETE.
   - End-to-end test suite: tests/e2e/test_00_*.py … test_11_full_workflow.py
   - Demonstration config: configs/experiments/e2e_demo.yaml
   - Demonstration instructions: docs/demo_instructions.md
   - Integration report: reports/integration/integration_report.md
   - Full end-to-end chain: xfail(strict=True) — no genuine data for any of 7 sources

5. **Prompt 26 — Hydrological and Scientific Validation** — COMPLETE.
   - docs/validation/hydrological_validation.md — Methods, results, sensitivity table
   - docs/validation/equation_audit.md — 30 calculations audited, 2 code corrections logged
   - docs/validation/parameter_sources.md — All parameters with values, units, sources, status
   - docs/validation/scientific_limitations.md — 16 limitations ranked by impact
   - tests/validation/test_units.py (9 tests), test_water_balance.py (25 tests)
   - tests/validation/test_sensitivity.py (12 tests)
   - tests/validation/test_data_acquisition.py (4 tests)
   - Full suite: 1099 passed, 1 xfailed, 0 failed (repeatable across 2 runs)
   - Statement: No field validation performed (no observed data available)

## STAGE 3 — Complete

6. **Prompt 14 — AI Models** — COMPLETE. All 10 model frameworks implemented:
   - AI-003 (RF runoff), AI-005 (RF recharge), AI-010 (DT): Trainable (sklearn)
   - AI-007 (GA), AI-008 (RL): Trainable (from scratch)
   - AI-001 (LSTM), AI-002 (GRU), AI-009 (CNN): Blocked (TensorFlow not installed)
   - AI-004 (XGB runoff), AI-006 (XGB recharge): Blocked (XGBoost not installed)

7. **Prompt 15 — Water-Harvesting Simulation & Optimisation Engine** — COMPLETE.

8. **Prompt 16 — Complete the Hydrological Simulation Engine** — COMPLETE.

9. **Prompt 17 — Water-Harvesting Structure Scenario Modelling** — COMPLETE.

10. **Prompt 18 — AI-Assisted Water-Harvesting Optimisation** — COMPLETE.

11. **Prompt 19 — Integration Pipeline** — COMPLETE.

12. **Prompt 20 — Reproducible Simulation Experiments** — COMPLETE.

13. **Prompt 21 — Geospatial Visualization and Map Generation** — COMPLETE.

14. **Prompt 22 — Interactive Dashboard (Streamlit)** — COMPLETE.

15. **Prompt 23 — Results Visualisation, Charts and Report Generation** — COMPLETE.

16. **Prompt 24 — Application Deployment and Reproducible Execution** — COMPLETE.

## STAGE 4 — Complete (Prompt 25)

## STAGE 5 — Complete (Prompt 27)

17. **Prompt 27 — AI Model Evaluation and Performance Validation** — COMPLETE.
    - docs/validation/ai_model_validation.md — All 10 AI models evaluated
    - docs/validation/model_comparison.md — Comparative evaluation status
    - docs/validation/training_data_audit.md — Training data audit per model
    - tests/validation/test_ai_model_evaluation.py (22 tests)
    - scripts/evaluate_ai_models.py — Reproducible evaluation script
    - Full suite: 1121 passed, 1 xfailed, repeatable

## STAGE 6 — Complete (Prompt 28)

17. **Prompt 28 — Real Data Enforcement and Functional Proof** — COMPLETE.
    - Provenance system: src/utils/provenance.py with require_real(), data_mode switch
    - 5 of 7 data sources downloaded and verified: NASA POWER, IMD, CGWB, Bhuvan NRSC, India Water Portal
    - SRTM and NBSS&LUP blocked (authentication/registration required)
    - Pipeline runner: scripts/run_pipeline_real.py (9 complete, 1 partial, 2 blocked)
    - Real data function tests: tests/validation/test_real_data_function.py (11 tests)
    - Claims register: docs/validation/claims_register.md
    - Model list: docs/validation/model_list.md
    - Data acquisition log: docs/data/acquisition_log.md
    - Data verification: docs/data/data_verification.md
    - Manual download instructions: docs/data/manual_download_instructions.md
    - Full suite: 1146 passed, 1 xfailed, repeatable

18. **Prompt 29 — Ontology and Knowledge-Graph Validation** — COMPLETE.
    - docs/validation/ontology_validation.md — Ontology validation: syntax, structure, reasoning
    - docs/validation/knowledge_graph_validation.md — Knowledge graph validation: SPARQL queries, data representation
    - docs/validation/semantic_mapping_audit.md — External ontology mapping audit: SWEET, GeoSPARQL, SSN/SOSA, AGRIF, WaterML
    - tests/validation/test_ontology_syntax.py (7 tests)
    - tests/validation/test_ontology_structure.py (12 tests)
    - tests/validation/test_ontology_reasoning.py (6 tests) — includes HermiT reasoner test
    - Full suite: 1170 passed, 1 xfailed, repeatable

19. **Prompt 30 — Performance, Reliability and Robustness Testing** — COMPLETE.
    - docs/validation/performance_report.md — Performance benchmarks and analysis
    - docs/validation/reliability_report.md — Reliability/fault-injection test results
    - docs/validation/robustness_report.md — Robustness (error clarity, logging, silent results, recovery)
    - docs/validation/real_data_proof.md — Real data proof (Part C of Prompt 29)
    - scripts/benchmarks/bench_common.py — Shared benchmarking utilities
    - scripts/benchmarks/bench_preprocessing.py — Data ingestion and preprocessing benchmarks
    - scripts/benchmarks/bench_knowledge_graph.py — Ontology and SPARQL query benchmarks
    - scripts/benchmarks/bench_ai_inference.py — AI model training/inference benchmarks
    - scripts/benchmarks/bench_simulation.py — Water-harvesting simulation benchmarks
    - scripts/benchmarks/bench_optimisation.py — GA and RL optimisation benchmarks
    - scripts/benchmarks/bench_maps.py — Map rendering and export benchmarks
    - scripts/benchmarks/bench_dashboard.py — Streamlit dashboard benchmark
    - scripts/benchmarks/bench_reports.py — Report generation benchmarks
    - scripts/prove_real_data_pull.py — Live NASA POWER API data pull
    - scripts/check_setup.py — Setup and access check for data sources
    - docs/STATUS_SETUP.md — Setup status for each data source and service
    - docs/STATUS_FOR_USER.md — Plain-language status for users
    - Full suite: 1171 passed, 1 xfailed, repeatable

## Rules for Marking Complete

- Do NOT mark a task complete unless its implementation AND verification (tests) have actually occurred.
- All 51 requirements in docs/requirements_matrix.md must be verified before final delivery.
- No field validation has been performed — no observed data exists for any of the 7 data sources for comparison.
