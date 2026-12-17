# Claims Register — Prompt 28 Step 8

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-15
Study Area: Shimla, Himachal Pradesh
Analysis Period: 2021-2022

## Claims Status Summary

| Claim ID | Claim | Evidence | Data Used | Status |
|----------|-------|----------|-----------|--------|
| C-001 | All 10 AI algorithms (AI-001 to AI-010) are implemented | `src/models/model_implementations.py`, `tests/test_ai_models.py` | None (architecture only) | SUPPORTED |
| C-002 | 10 models are trainable with installed dependencies | `tests/unit/test_ai.py`, `tests/validation/test_ai_model_evaluation.py` | Synthetic proxy data | SUPPORTED |
| C-003 | 0 models are blocked by missing frameworks (TensorFlow, XGBoost installed) | `tests/unit/test_ai.py`, `docs/validation/ai_model_validation.md` | None | SUPPORTED |
| C-004 | No model has been trained on real data | `docs/validation/ai_model_validation.md`, `docs/validation/training_data_audit.md` | None | SUPPORTED |
| C-005 | Water balance closes within tolerance | `tests/validation/test_water_balance.py`, `tests/validation/test_real_data_function.py` | Synthetic test fixtures | SUPPORTED (internal validation only) |
| C-006 | Storage stays within [0, capacity] | `tests/validation/test_water_balance.py`, `tests/validation/test_real_data_function.py` | Synthetic test fixtures | SUPPORTED (internal validation only) |
| C-007 | Zero rainfall → zero runoff | `tests/validation/test_water_balance.py` | Synthetic test fixtures | SUPPORTED (internal validation only) |
| C-008 | Runoff increases with rainfall and CN | `tests/validation/test_water_balance.py` | Synthetic test fixtures | SUPPORTED (internal validation only) |
| C-009 | GA optimisation produces siting recommendations | `tests/validation/test_ai_model_evaluation.py`, `scripts/run_pipeline_real.py` | Synthetic test fixtures | SUPPORTED (internal validation only) |
| C-010 | Scenario comparison computes improvement over baseline | `tests/validation/test_real_data_function.py`, `scripts/run_pipeline_real.py` | Synthetic test fixtures | SUPPORTED (internal validation only) |
| C-011 | Map rendering produces non-empty output | `tests/validation/test_08_maps.py`, `scripts/run_pipeline_real.py` | Synthetic test fixtures | SUPPORTED (internal validation only) |
| C-012 | Dashboard app and all 12 pages load | `tests/e2e/test_09_dashboard.py` | None (UI structure) | SUPPORTED |
| C-013 | Report generation produces 11-section JSON | `tests/e2e/test_10_reports.py`, `scripts/run_pipeline_real.py` | Synthetic test fixtures | SUPPORTED (internal validation only) |
| C-014 | Reproducibility — same seed → identical results | `tests/validation/test_real_data_function.py` | Synthetic test fixtures | SUPPORTED (internal validation only) |
| C-015 | Real data acquired for 5 of 7 sources | `docs/data/acquisition_log.md` | Real data (NASA POWER, IMD, CGWB, Bhuvan NRSC, India Water Portal) | SUPPORTED |
| C-016 | Real data checksums verified | `docs/data/data_verification.md` | Real data files | SUPPORTED |
| C-017 | Cross-source consistency (IMD vs NASA POWER) | `docs/data/data_verification.md` | Real data (r=0.625, bias +0.38 mm/day) | SUPPORTED |
| C-018 | End-to-end pipeline runs on real data | `scripts/run_pipeline_real.py`, `reports/run_metadata_*.json` | Real data (5 sources) | PARTIAL — Stages 2, 5 blocked by missing SRTM/NBSS&LUP |
| C-019 | Model performance vs baselines on real data | None — no real training data exists | None | NOT SUPPORTED |
| C-020 | Simulated vs observed groundwater comparison | None — no observed validation data | None | NOT SUPPORTED |
| C-021 | Real-world model performance | None — all models untrained on real data | None | NOT SUPPORTED |
| C-022 | Field validation | None — no observed data exists | None | NOT SUPPORTED |

## Claims Requiring Field Evidence (SUPPORTED only with Step 6 Item 6)

The following claims about real-world accuracy can be SUPPORTED only where Step 6 Item 6 (observed comparison against CGWB observations) produced evidence:

| Claim | Evidence Required | Current Status |
|-------|-------------------|----------------|
| Model predicts runoff accurately on real data | Bias, RMSE, MAE, NSE vs observed | NOT SUPPORTED — no observed runoff data |
| Model predicts recharge accurately on real data | Bias, RMSE, MAE, NSE vs CGWB observations | NOT SUPPORTED — CGWB data starts 2022-01-27, no 2021 overlap for comparison |
| Model generalizes across dryland regions | Multi-region testing | NOT SUPPORTED — only one study area (Shimla) |
| Model performance is stable over time | Temporal stability analysis | NOT SUPPORTED — only 2 years of data |

## Claims About Data Availability

| Claim | Evidence | Status |
|-------|----------|--------|
| All 7 data sources accessible | `docs/data/acquisition_log.md` | PARTIAL — 5 of 7 obtained |
| SRTM DEM available | USGS ERS registration required | NOT SUPPORTED — requires credentials |
| NBSS&LUP soil data available | Bhoomi Geoportal registration required | NOT SUPPORTED — registration/payment required |
| India Water Portal boundaries available | `data/raw/india_water_portal/` | SUPPORTED — downloaded and verified |

## Claims About Scientific Validity

| Claim | Evidence | Status |
|-------|----------|--------|
| SCS-CN runoff method correctly implemented | `docs/validation/equation_audit.md` | SUPPORTED (equation matches TR-55) |
| Water balance closes | `tests/validation/test_water_balance.py` | SUPPORTED (closure error < 1e-6 mm on synthetic data) |
| Parameters from published sources | `docs/validation/parameter_sources.md` | PARTIAL — all marked ASSUMPTION or UNVERIFIED |
| Hydrological assumptions documented | `docs/validation/scientific_limitations.md` | SUPPORTED — 16 limitations ranked by impact |
