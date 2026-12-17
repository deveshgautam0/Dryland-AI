# Research Limitations

**Project:** AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India  
**Date:** December 2026  
**Branch:** `dashboard-real-data`  
**Status:** All limitations are real and documented; no workarounds implemented

---

## 1. Overview

This document documents all research limitations of the Dryland AI project. These limitations are real and affect the validity, generality, and applicability of all results. None have been resolved.

---

## 2. Data Accessibility Limitations

### L1: SRTM DEM Not Downloaded

| Property | Value |
|----------|-------|
| **Data needed** | Elevation, slope, aspect at 30 m resolution |
| **Source** | NASA SRTM via USGS EarthExplorer |
| **Blocker** | Requires USGS EarthExplorer registration and download |
| **Impact** | Preprocessing pipeline (Stage 2) cannot run; no slope/aspect/watershed delineation possible |
| **Workaround** | None available; all elevation-dependent calculations use synthetic data |

### 3.2 NBSS&LUP Soil Data Not Downloaded

| Property | Value |
|----------|-------|
| **Data needed** | Soil type, depth, drainage, texture |
| **Source** | NBSS&LUP (ICAR), India via Bhoomi Geoportal |
| **Blocker** | Requires Bhoomi Geoportal registration and download |
| **Impact** | No soil-specific Curve Numbers; no soil-water bucket model with real parameters |
| **Workaround** | All CN values assumed from USDA TR-55 tables (not locally measured) |

### 3.3 Real Training Data Not Available

| Property | Value |
|----------|-------|
| **Data needed** | Groundwater levels, rainfall, ET for model training |
| **Source** | CGWB, IMD, NASA POWER (some downloaded but not used for training) |
| **Blocker** | No training pipeline implemented; no labelled training dataset |
| **Impact** | All AI models trained on synthetic fixtures only; no accuracy claims possible |

---

## 4. Spatial and Temporal Coverage Limitations

### L4: Spatial Coverage Limited to Himachal Pradesh

| Property | Value |
|----------|-------|
| **Available data** | IMD, NASA POWER, CGWB, Bhuvan NRSC, India Water Portal — all Himachal Pradesh |
| **Problem** | Himachal Pradesh is **not a dryland region** (it is a mountainous Himalayan state) |
| **Impact** | Results cannot be generalized to dryland areas of India (Rajasthan, Gujarat, Maharashtra, Karnataka, Andhra Pradesh, Telangana) |
| **Workaround** | None; would require downloading data for a dryland region |

### 5. Temporal Coverage Limited

| Property | Value |
|----------|-------|
| **IMD Rainfall** | 2021–2022 (2 years) |
| **NASA POWER** | 2021–2022 (2 years) |
| **CGWB Groundwater** | 2022–2025 (~3.8 years) |
| **Bhuvan NRSC** | 2021 (single epoch) |
| **India Water Portal** | 2011 (census) |
| **Overlap period** | ~10.5 months (2022-01-27 to 2022-12-31) |
| **Impact** | Insufficient temporal coverage for multi-year climate variability analysis |

### 5.3 Only 28 Stations Have ≥1 Monsoon Season ≥80% Complete

| Metric | Value |
|--------|-------|
| Total CGWB stations | 101 |
| Stations with ≥1 monsoon season ≥80% days | 28 |
| Stations with ≥2 monsoon seasons ≥80% days | 3 |
| Stations with ≥3 monsoon seasons ≥80% days | 0 |
| **Impact** | No station supports train/validation/test split with monsoon in test period |

---

## 6. Model Limitations

### L7: No AI Model Trained on Real Data

| Property | Value |
|----------|-------|
| **Models implemented** | 10 (LSTM, GRU, RF, XGBoost, CNN, Decision Tree, GA, RL) |
| **Models trained on real data** | 0 |
| **Accuracy metrics reported** | None |
| **Impact** | All predictions are from synthetic data; real-world performance unknown |

### 5.8 All Hydrological Parameters Assumed

| Parameter | Value | Source | Impact |
|-----------|-------|--------|--------|
| SCS Initial Abstraction Ratio | 0.2 | USDA TR-55 (assumed) | Affects runoff threshold |
| Check Dam Trap Efficiency | 0.6 | ICAR-CRIDA (assumed) | Affects stored volume |
| Farm Pond Fill Factor | 0.75 | ICAR-CRIDA (assumed) | Affects usable storage |
| Contour Trench Infiltration | 5.0 mm/hr | ICAR-CRIDA (assumed) | Affects infiltration volume |
| Percolation Tank Fill Factor | 0.70 | ICAR-CRIDA (assumed) | Affects usable storage |
| Recharge Coefficient | 0.3 | Todd & Mays (assumed) | Affects recharge volume |
| Crop Coefficient | 0.6 | Assumed | Affects evapotranspiration |
| Soil Depth | 1.0 m | Assumed | Affects storage capacity |
| Initial Soil Moisture | 0.5 | Assumed | Affects early-time results |
| CN Lookup Table | TR-55 Table 2-2 | USDA NRCS (assumed) | Affects runoff calculation |

**Impact:** Absolute volumes (runoff m³, recharge m³, storage m³) are uncertain by potentially large factors. A 20% error in CN can cause a much larger error in runoff (SCS-CN is nonlinear near the initial abstraction threshold).

### 5.9 Fixed Curve Number (No Antecedent Moisture Adjustment)

| Property | Value |
|----------|-------|
| **Issue** | CN is fixed per simulation; no antecedent moisture condition (AMC) adjustment |
| **Standard practice** | CN should vary with recent rainfall history (AMC I, II, III) |
| **Impact** | Overestimates runoff after dry periods; underestimates after wet periods |
| **Temporal effect** | Runoff distribution over time is approximate |

### 5.10 No Actual ET Computation Method

| Property | Value |
|----------|-------|
| **Issue** | ET is an input series from NASA POWER; no Hargreaves/Penman-Monteith computation |
| **Impact** | ET quality depends entirely on input data quality; no method validation possible |
| **Propagation** | ET uncertainty propagates directly to water availability and soil moisture |

---

## 7. Generalisation Limitations

### L11: Results Not Generalisable to Dryland India

| Property | Value |
|----------|-------|
| **Study area** | Himachal Pradesh (mountainous, not dryland) |
| **Target regions** | Rajasthan, Gujarat, Maharashtra, Karnataka, Andhra Pradesh, Telangana |
| **Data availability** | None for target regions |
| **Impact** | All results are specific to Himachal Pradesh conditions; cannot be generalised to dryland regions |

### 5.12 No Cross-Region Validation

| Property | Value |
|----------|-------|
| **VALID-002 requirement** | Cross-validation across dryland regions |
| **Status** | NOT performed |
| **Reason** | No data from any dryland region |
| **Impact** | Model generalisation to other regions cannot be assessed |

---

## 8. Computational Limitations

### L13: No GPU Acceleration

| Property | Value |
|----------|-------|
| **AI models** | LSTM, GRU, CNN implemented in TensorFlow |
| **Hardware** | CPU-only (no GPU configuration) |
| **Impact** | Training would be slow on large datasets |
| **Mitigation** | Not needed since no real-data training performed |

### 5.14 No Distributed Computing

| Property | Value |
|----------|-------|
| **Optimisation** | GA and RL implemented in pure Python/numpy |
| **Parallelisation** | None |
| **Impact** | Large-scale optimisation would be slow |
| **Mitigation** | Not needed for current synthetic data scale |

---

## 9. Lack of Field Validation

### L15: No Field Validation Performed

| Property | Value |
|----------|-------|
| **VALID-001 requirement** | Compare predicted water levels with CGWB observations |
| **Status** | PARTIAL — internal validation only; field validation NOT performed |
| **Reason** | No observed data used for validation; CGWB data exists but not used for model validation |
| **Impact** | All model predictions are unvalidated against reality |

### 5.16 No Cross-Region Validation

| Property | Value |
|----------|-------|
| **VALID-002 requirement** | Cross-validation across dryland regions |
| **Status** | NOT performed |
| **Reason** | No data from any dryland region |
| **Impact** | Model generalisation cannot be assessed |

---

## 10. Summary of Limitations by Impact Level

### Critical Impact (Results May Be Materially Wrong)

| ID | Limitation | Affected Outputs |
|----|-----------|-----------------|
| L1 | No observed data for calibration/validation | All model outputs |
| L2 | All hydrological parameters assumed | All runoff, recharge, storage volumes |
| L3 | "Water available" = P − ET (not surface runoff) | Water availability estimates |
| L4 | Infiltration estimated as residual (trivial closure) | Water-balance validation is meaningless |
| L11 | Results not generalisable to dryland India | All spatial applications |
| L15 | No field validation | All model predictions |

### Moderate Impact (Directionally Correct but Values Uncertain)

| ID | Limitation | Affected Outputs |
|----|-----------|-----------------|
| M1 | ET partitioning (30% evaporation / 70% transpiration) assumed | Soil moisture, percolation |
| M2 | Linear evaporation reduction | Evaporation estimates |
| M3 | Soil depth assumed 1.0 m | Soil storage capacity |
| M4 | Initial soil moisture 0.5 assumed | Early-time results |
| M5 | Fixed CN (no antecedent moisture adjustment) | Temporal runoff distribution |
| M6 | ET is input series (no computation method) | ET quality depends on input quality |

### Low Impact (Documented, Contained, or Cosmetic)

| ID | Limitation | Affected Outputs |
|----|-----------|-----------------|
| L7 | No stage-storage curves | Storage-duration behaviour |
| L8 | Static trap efficiency | Captured runoff volume |
| L9 | Fixed loss rates | Evaporation/seepage estimates |
| L10 | No sediment transport | Long-term capacity (multi-year) |

---

## 11. Overall Assessment

**The Dryland AI project has successfully implemented a complete software infrastructure for sustainable water harvesting simulation, including:**

- Data acquisition connectors for 7 sources (5 downloaded and verified)
- Ontology and knowledge graph with SPARQL queries
- AI model architectures (8 types, all implemented)
- Hydrological simulation (SCS-CN, check dams, farm ponds, contour trenches, percolation tanks)
- Optimisation (Genetic Algorithm, Reinforcement Learning)
- Dashboard (12 pages, Streamlit)
- Report generation (CSV, GeoJSON, GeoTIFF, RDF, PDF)
- Comprehensive test suite (1381 tests pass)

**However, the following fundamental limitations mean NO scientific conclusions can be drawn from the current implementation:**

1. **No AI model has been trained on real observational data.**
2. **No field validation has been performed.**
3. **SRTM DEM and NBSS&LUP soil data are not downloaded**, blocking preprocessing.
4. **All hydrological parameters are assumed, not measured.**
5. **The study area (Himachal Pradesh) is not a dryland region.**
6. **No cross-region validation has been performed.**

**Any use of the current system for real-world water harvesting decisions would require:**

1. Downloading SRTM DEM and NBSS&LUP soil data
2. Running the preprocessing pipeline
3. Selecting a dryland study area (not Himachal Pradesh)
4. Training AI models on real observational data
5. Validating model predictions against CGWB observations
6. Field validation of structure performance
