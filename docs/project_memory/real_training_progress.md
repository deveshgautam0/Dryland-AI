# Real Training Progress — Prompt "Real-data training and validation" (Phases T0 to T9)

Branch: `real-training` | Base commit: `52303da` | Tag: `real-training-start`

## Checklist (Phases T0 to T9)

- [x] Phase T0: Safety, environment and clean-up of earlier claims (branch real-training at 52303da, tag real-training-start at 4ae1253, progress file, Keras saving decision, earlier-claim corrections across docs, full suite x2 identical: 1345 passed/1 skipped/1 xfailed/0 failed)
- [x] Phase T0: Safety, environment and clean-up of earlier claims (branch real-training at 52303da, tag real-training-start at 4ae1253, progress file, Keras saving decision, earlier-claim corrections across docs, full suite x2 identical: 1345 passed/1 skipped/1 xfailed/0 failed)
- [x] Phase T1: Define the learning tasks honestly (docs/training/task_definitions.md) — IN PROGRESS
- [x] Phase T1b: CGWB profiling, sign check, outliers, provenance corrections, forcing plan (docs/training/task_definitions.md updated with §5–6)
- [x] Phase T1c: Coordinates, level sign on all stations, completeness unit, NASA POWER values, outliers QC, dryland candidates, task_definitions update — COMPLETE (commit pending)
- [ ] Phase T2: Assemble real input data for the training period (docs/data/data_verification.md)
- [ ] Phase T3: Build the training dataset (src/training/dataset_builder.py, configs/experiments/train_task_a.yaml, docs/training/split_design.md, data/processed/training/, tests/training/test_leakage.py)
- [ ] Phase T4: Metrics and baselines (src/training/metrics.py, tests/training/test_metrics.py, src/training/baselines.py)
- [ ] Phase T5: Train and evaluate (one model family at a time; reports/training/<run_id>/, FREEZE.md, verdict table)
- [ ] Phase T6: Site suitability (task C) — depends on user Task C decision
- [ ] Phase T7: Simulator plausibility and optimisers (docs/validation/simulator_plausibility.md)
- [ ] Phase T8: Integrate real-trained models into the pipeline (model registry, pipeline real-mode guard, dashboard/report numbers, real-data-proof tests)
- [ ] Phase T9: Tests, documents and records (audit + mutation, model cards, data card, claims register, requirements matrix, STATUS_FOR_USER, final runs x2)

## Data fixes F0 to F7

- [x] Phase F0: Safety and provenance corrections (evidence files in reports/training/, sidecar date fix, description UNVERIFIED, corrections list, checksum match, provenance tests + full suite x2 identical: 1345 passed/1 skipped/1 xfailed/0 failed)
- [x] Phase F1: Station coordinates (cgwb_station_locations.csv + metadata, 8 unexplained stations tested, coord_status column, test_station_coordinates.py) — COMPLETE
- [ ] Phase F2: Level sign meaning (level_sign_method.md decision rule, rain-response test, seasonal test, per-station decision, data_provider_query.md, level_sign_findings.md, test_sign_logic.py)
- [ ] Phase F3: QC of groundwater data (src/training/cgwb_qc.py, docs/training/qc_rules.md, data/processed/cgwb_clean_daily.csv, reports/training/cgwb_qc_summary.csv, test_cgwb_qc.py, mutation checks + audit)
- [ ] Phase F4: Fill rainfall/temperature gap 2022–2025 (IMD imdlib + NASA POWER, cell de-dup, provenance, cross-check, station_forcing_daily.csv, cell-sharing report, tests + audit)
- [ ] Phase F5: How much usable data (coverage table per year/season, monsoon seasons per station, split designs, verdict table, split_design.md, task_definitions update)
- [ ] Phase F6: Dryland dataset screening (NWIC CKAN for dryland states, sample downloads under 50 MB, aridity criterion, dryland_candidates.md, rankings)
- [ ] Phase F7: Specific yield and Task C label source (parameter_sources.md, site-selection guidelines, decisions_needed.md)

## Dashboard fixes D0 to D5

- [x] Phase D0: Safety and facts (branch/dashboard tag, warning text locations, dashboard page audit table, provenance verification, docs/validation/dashboard_data_audit.md)
- [x] Phase D1: Truthful data status (generated, not typed) — src/utils/data_status.py, banner generation, replace hard-coded warnings in overview/environmental_data/structures/reporting/export/ai_predictions/study_area, app.py sidebar banner, integration tests (6 pass), mutations (M16-M18) + audit (0 findings) — COMPLETE
- [x] Phase D2: A real-data demo mode — data-mode selector, real-mode availability guard, run records, NOT AVAILABLE messages, tests — COMPLETE
- [x] Phase D3: Parameter registry and verified sources — configs/parameters.yaml, status badges, sensitivity table, dashboard panel, tests, docs — IN PROGRESS
- [x] Phase D3: Parameter registry and verified sources — configs/parameters.yaml, docs/validation/parameter_sources.md, docs/validation/parameter_sensitivity.md, tests/integration/test_parameter_registry.py, tests/test_optimisation_engine.py, scripts/mutations.json (M19-M21) — COMPLETE
- [x] Phase D4: TD-001 watershed selection (options only) — docs/training/watershed_plan.md created, docs/technical_decisions.md TD-001 updated with options — COMPLETE
- [x] Phase D5: Verify and record — full suite x2 (1381 passed, 1 skipped, 1 xfailed), audit (0 findings), mutation (21/21 CAUGHT), STATUS_FOR_USER.md updated, requirements matrix updated, CI workflow created — COMPLETE

## After F7
Report state of each of the eight problems: fixed / partly fixed / waiting for user. Update docs/STATUS_FOR_USER.md in plain language. Do not begin Phase T2 until the user confirms study area, level-sign answer, and Task C option.

## T0 Keras saving decision (RESOLVED)

- Problem: `model.save()` / `.keras` failed with `ValueError: NoneType copy mode not allowed` with Keras 3.16.0 on TF 2.16.2/macOS.
- Tested: downgraded keras to 3.3.3 (`keras>=3.0,<3.4`). `model.save()` + `keras.models.load_model()` round-trip works, predictions identical (max diff 0.0).
- Decision: pin `tensorflow==2.16.2`, `keras>=3.0,<3.4` (tested 3.3.3) in requirements-optional.txt and environment.yml.
- Code change: replaced `tf.train_Checkpoint` + sidecar workaround in TensorFlowModelBase.save/load with standard Keras `.keras` save + sidecar joblib for scaler/metadata. save() appends `.keras` extension when caller passes a bare path.
- Full suite after change: 1345 passed, 1 skipped (Docker), 1 xfailed, 0 failed (identical x2).

## Notes

- User input block is blank (study area, bounding box, period, Task C choice, specific yield). Will need user input at Phase T1/T6 or earlier if blocking.
- Existing Shimla files are real but not dryland — used ONLY as "PIPELINE DEMO, NOT DRYLAND" until dryland data exists.

