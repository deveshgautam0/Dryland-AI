# Experimental Design

**Project:** AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India  
**Date:** December 2026  
**Branch:** `dashboard-real-data`  
**Status:** Experimental design documented; no real-data experiments performed  

---

## 1. Study Area

The study area for this project is **not formally defined** in the implemented code. The requirements matrix (DATA-001 to DATA-007) specifies seven data sources for dryland areas of India, but only five sources have been downloaded, all for **Himachal Pradesh** — which is **not a dryland region** (it is a mountainous Himalayan state).

### 3.1 Study Area Selection Status

| Aspect | Status | Notes |
|--------|--------|-------|
| Study area defined | **No** | No specific watershed or dryland district selected |
| Study area bounding box | Not defined | TD-001 watershed selection is unresolved |
| SRTM DEM for study area | Not downloaded | Required for preprocessing Stage 2 |
| NBSS&LUP soil data | Not downloaded | Required for preprocessing Stage 2 |
| Watershed boundary | Not defined | No watershed delineation code implemented |

**TD-001 (watershed selection) is unresolved.** See `docs/training/watershed_plan.md` for delineation options.

---

## 2. Dataset Coverage

The following datasets were downloaded and verified:

| Source | File | Temporal Coverage | Spatial Coverage | Records |
|--------|-------|-------------------|------------------|---------|
| IMD Rainfall | `data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc` | 2021-01-01 to 2022-12-31 | Himachal Pradesh (lat 30.75–31.5, lon 76.75–77.5) | 730 daily time steps |
| NASA POWER | `data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json` | 2021-01-01 to 2022-12-31 | Shimla point (77.181, 31.09) | 730 daily records × 7 parameters |
| Bhuvan NRSC | `data/raw/bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif` | 2021 (single epoch) | Himachal Pradesh | Single GeoTIFF |
| CGWB Groundwater | `data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv` | 2022-01-27 to 2025-11-09 | 101 stations, 11 districts | 190,488 hourly records |
| India Water Portal | `data/raw/india_water_portal/hp_village_boundary_geojson.zip` | 2011 census | Himachal Pradesh villages | Village boundary polygons |

### 2.1 Data Gaps

| Source | Reason Not Downloaded | Impact |
|--------|----------------------|--------|
| SRTM DEM | Requires USGS EarthExplorer registration | Preprocessing Stage 2 blocked; no elevation/slope/aspect data |
| NBSS&LUP Soil | Requires Bhoomi Geoportal registration | Preprocessing Stage 2 blocked; no soil input for runoff calculation |

---

## 3. Observation Periods

| Data Source | Start Date | End Date | Duration |
|-------------|------------|----------|----------|
| IMD Rainfall | 2021-01-01 | 2022-12-31 | 2 years (730 days) |
| NASA POWER | 2021-01-01 | 2022-12-31 | 2 years (730 days) |
| Bhuvan NRSC | 2021 (single epoch) | 2021 | Single snapshot |
| CGWB Groundwater | 2022-01-27 | 2025-11-09 | ~3.8 years (190,488 hourly records) |
| India Water Portal | 2011 (census) | 2011 | Single epoch |

### 3.1 Temporal Overlap

The **overlap period** across all downloaded sources is:

- **Start:** 2022-01-27 (CGWB start date)
- **End:** 2022-12-31 (IMD and NASA POWER end date)
- **Duration:** Approximately 10.5 months

This is the **maximum period** for which all five downloaded data sources have concurrent coverage. However, only 5 of 7 sources are downloaded; SRTM and NBSS&LUP are missing.

---

## 4. Experimental Scenarios

The `src/simulation/scenario.py` module defines three scenario types:

### 4.1 Seasonal Scenario

Simulates water harvesting over a seasonal period (typically one monsoon season).

**Configuration:**
- `scenario_type`: "seasonal"
- `start_date`, `end_date`: Season boundaries
- `time_step_hr`: 24 (daily)
- `rainfall_variation_factor`: 1.0 (baseline)
- `structures`: List of structure configurations

**Tested:** `tests/test_simulation.py` tests seasonal scenarios with synthetic inputs.

### 4.2 Annual Scenario

Simulates water harvesting over an annual period.

**Configuration:**
- `scenario_type`: "annual"
- `start_date`, `end_date`: Annual boundaries
- `time_step_hr`: 24 (daily)
- `rainfall_variation_factor`: 1.0 (baseline)
- `structures`: List of structure configurations

**Tested:** `tests/test_simulation.py` tests annual scenarios with synthetic inputs.

### 4.3 Rainfall Variation Scenario

Simulates water harvesting with varied rainfall to test sensitivity.

**Configuration:**
- `scenario_type`: "rainfall_variation"
- `start_date`, `end_date`: Period boundaries
- `time_step_hr`: 24 (daily)
- `rainfall_variation_factor`: Multiplier applied to baseline rainfall
- `structures`: List of structure configurations

**Tested:** `tests/test_simulation.py` tests rainfall variation scenarios with synthetic inputs.

### 4.4 Scenario Comparison

The `ScenarioComparator` class compares multiple scenario results:

- **comparison_id:** Unique comparison identifier
- **scenario_results:** List of ScenarioResult objects
- **metric:** Comparison metric (e.g., total_recharge_m3)
- **best_scenario_id:** ID of scenario with best metric value

---

## 5. Baseline Conditions

### 5.1 Baseline Scenario Parameters

| Parameter | Value | Source |
|-----------|-------|--------|
| Time step | 24 hours | `SCENARIO_TIME_STEP_HR` default |
| Rainfall variation factor | 1.0 (no variation) | `SCENARIO_RAINFALL_VARIATION_FACTOR` default |
| Soil group | C (moderately high runoff) | `cn_for_soil_land_use` default |
| Land use | agricultural | `cn_for_soil_land_use` default |
| Hydrological condition | fair | `cn_for_soil_land_use` default |
| Catchment area | 10,000 m² | Hand-worked example |
| Check dam height | 3.0 m | `tests/test_regression.py` baseline |
| Check dam trap efficiency | 0.6 | `DEFAULT_CHECK_DAM_TRAP_EFFICIENCY` |

### 5.2 Baseline Water Balance Results

| Metric | Value | Source |
|--------|-------|--------|
| Total rainfall | 95.0 mm | Sum of synthetic series [10, 20, 15, 5, 25, 8, 12] |
| Total runoff (CN=78) | 1.81 mm | SCS-CN calculation |
| Runoff volume | 18.059 m³ | 1.8059 mm × 10000 m² / 1000 |
| Check dam storage | 10.84 m³ | 18.059 m³ × 0.6 trap efficiency |

These values are verified in `tests/regression/test_regression.py::test_regression_baseline_water_balance`.

---

## 6. Model Configurations

All AI models are implemented but **not trained on real data**. The following configurations are defined in `configs/model_config.yaml`:

| Model ID | Name | Framework | Category | Hyperparameters | Training Status |
|----------|------|-----------|----------|-----------------|-----------------|
| AI-001 | LSTM | TensorFlow | Water-yield prediction | Unresolved (PLACEHOLDER) |
| AI-002 | GRU | TensorFlow | Water-yield prediction | Unresolved (PLACEHOLDER) |
| AI-003 | Random Forest | scikit-learn | Runoff modelling | Unresolved (PLACEHOLDER) |
| AI-004 | XGBoost | XGBoost | Runoff modelling | Unresolved (PLACEHOLDER) |
| AI-005 | Random Forest | scikit-learn | Recharge modelling | Unresolved (PLACEHOLDER) |
| AI-006 | XGBoost | XGBoost | Recharge modelling | Unresolved (PLACEHOLDER) |
| AI-007 | Genetic Algorithm | Custom | Optimal structure siting | Unresolved (PLACEHOLDER) |
| AI-008 | Reinforcement Learning | Custom | Optimal structure siting | Unresolved (PLACEHOLDER) |
| AI-009 | CNN | TensorFlow | Suitability classification | Unresolved (PLACEHOLDER) |
| AI-010 | Decision Tree | scikit-learn | Suitability classification | Unresolved (PLACEHOLDER) |

**All hyperparameters are PLACEHOLDER** — no values assigned. See `configs/parameters.yaml` for the complete parameter registry.

---

## 7. Validation Procedures

Validation is **internal and theoretical only** — no field validation was performed:

| Validation Type | Method | Status |
|-----------------|--------|--------|
| Mathematical consistency | Equations audited for dimensional consistency | Complete |
| Boundary-condition tests | Zero rainfall, large rainfall, full tank, empty tank, NaN inputs | Complete |
| Sensitivity analysis | One parameter at a time over documented range | Complete |
| Water-balance conservation | Inflow = outflow + Δstorage within tolerance | Complete (trivially satisfied when infiltration is residual) |

### 6.1 Sensitivity Analysis Results

| Parameter | Range | Output Metric | Direction | Physically Expected? |
|-----------|-------|---------------|-----------|---------------------|
| Curve Number | 60 → 95 | total_runoff_mm | Increases | Yes |
| Trap efficiency | 0.0 → 1.0 | structure runoff_captured_m3 | Increases | Yes |
| Recharge coefficient | 0.0 → 1.0 | structure recharge_m3 | Increases | Yes |
| Fill factor | 0.5 → 0.9 | farm pond effective capacity | Increases | Yes |
| Infiltration rate | 0 → 20 mm/hr | structure infiltration_m3 | Increases | Yes |
| Soil depth | 0.5 → 2.0 m | soil storage capacity | Increases | Yes |
| Crop coefficient | 0.3 → 1.1 | ET (evaporation+transpiration) | Increases | Yes |
| Percolation coefficient | 0.0 → 1.0 | percolation_mm | Increases | Yes |
| Rainfall variation | 0.5 → 1.5 | total_runoff_mm | Increases | Yes |

**Result:** All parameters move outputs in the physically expected direction. Labelled "internal sensitivity analysis".

### 6.2 Boundary Condition Tests

| Input | Expected Behaviour | Result |
|-------|-------------------|--------|
| Zero rainfall all steps | Runoff = 0, recharge = 0, no storage change | Pass |
| Very large rainfall (500 mm/day) | Runoff > 0, storage fills to capacity, overflow occurs | Pass |
| Empty tank at start | First runoff captured up to capacity | Pass |
| Full tank at start | All subsequent runoff overflows | Pass |
| NaN rainfall | ValueError raised | Pass |

---

## 7. Evaluation Metrics

No model has been evaluated on real data. The following metrics are defined in code but not applied to real observations:

| Metric | Formula | Status |
|--------|---------|--------|
| RMSE | √(mean((obs - sim)²)) | Defined in `src/models/model_implementations.py`; not computed on real data |
| MAE | mean(|obs - sim|) | Defined; not computed |
| R² | 1 - SS_res/SS_tot | Defined; not computed |
| NSE | 1 - Σ(obs - sim)²/Σ(obs - mean(obs))² | Defined in `docs/validation/hydrological_validation.md`; not computed on real data |
| KGE | 1 - √((r-1)² + (α-1)² + (β-1)²) | Defined in docs; not computed |
| Percent Bias | 100 × Σ(sim - obs)/Σ(obs) | Defined; not computed |

**Status:** No evaluation metrics have been computed on real data. All model evaluation is on synthetic test fixtures only.

---

## 8. Experimental Limitations

| Limitation | Impact |
|------------|--------|
| No real-data training | All models trained on synthetic fixtures only |
| No field validation | No comparison against CGWB observations |
| Missing SRTM and NBSS&LUP data | Preprocessing pipeline blocked |
| All hydrological parameters assumed | Absolute volumes highly uncertain |
| Fixed CN (no antecedent moisture adjustment) | Temporal runoff distribution approximate |
| No actual ET computation method | ET is an input series from NASA POWER |
| No spatial data split | `src/gis/` module is a stub |
| No QGIS/GeoServer integration | Only Streamlit dashboard and static matplotlib maps |
