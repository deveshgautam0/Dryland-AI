# Discussion Points — Research Findings

**Project:** AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India  
**Date:** December 2026  
**Branch:** `dashboard-real-data`  
**Status:** All discussion points are based on implemented code and synthetic test results only

---

## 1. What the Results Demonstrate

### 3.1 Software Architecture is Sound

The project successfully implements a complete software stack for sustainable water harvesting simulation:

| Component | Status | Evidence |
|-----------|----------|----------|
| Data acquisition (7 sources) | Implemented | 5 of 7 sources downloaded and verified |
| Data preprocessing | Implemented | CRS, normalization, alignment |
| Ontology (DrylandHarvesting.owl) | Implemented | 51 classes, 60 properties |
| Knowledge graph (SPARQL) | Implemented | rdflib-based, 25 query tests pass |
| AI models (8 types) | Implemented | All build, train on synthetic, predict |
| Hydrological simulation | Implemented | SCS-CN, check dams, farm ponds, etc. |
| Optimisation (GA, RL) | Implemented | GA produces siting recommendations |
| Dashboard (12 pages) | Implemented | Streamlit, all pages load |
| Report generation | Implemented | CSV, GeoJSON, GeoTIFF, RDF, PDF |
| Test suite | 1381 tests pass | 0 failures, 1 skipped (Docker), 1 xfail |

### 3.2 Analytical Baselines are Correct

The SCS-CN runoff calculation produces correct analytical results:

| Parameter | Value | Verified By |
|-----------|-------|-------------|
| CN = 75, S = 84.667 mm | ✓ | USDA NRCS TR-55 |
| CN = 75, Ia = 16.933 mm | ✓ | 0.2 × S |
| CN = 75, P = 50 mm, Q = 9.29 mm | ✓ | Hand-worked arithmetic |
| Rainfall series sum = 95.0 mm | ✓ | Series arithmetic |
| Runoff total ≈ 1.81 mm | ✓ | Per-step SCS-CN sum |
| Check dam storage ≈ 10.84 m³ | ✅ | Runoff volume × trap efficiency |

These are **analytical baselines**, not scientific ground truth — they verify the code implements the SCS-CN equations correctly.

### 3.3 Water-Balance Closure is Enforced

The simulation engine enforces water-balance closure:
- P = R + ET + ΔS + I within tolerance
- Storage bounded at [0, capacity]
- Zero rainfall → zero runoff, zero recharge
- Runoff never exceeds rainfall

**Important limitation:** When infiltration is estimated as a residual (P − R − ET), the closure error is exactly 0 by construction, providing no independent validation (see L4 in `docs/validation/scientific_limitations.md`).

---

## 4. Which Objectives Were Achieved

### 4.1 Fully Achieved

| Objective | Evidence |
|-----------|----------|
| Data acquisition for 5 of 7 sources | 5 clients implemented, data downloaded and verified |
| Ontology construction | DrylandHarvesting.owl with 51 classes |
| Knowledge graph with SPARQL queries | 25 query tests pass |
| AI model implementation (8 types) | All build, train on synthetic, predict |
| Hydrological simulation (check dams, farm ponds, etc.) | All structure types implemented |
| Optimisation (GA, RL) | GA produces siting recommendations |
| Dashboard (12 pages) | All pages load via AppTest |
| Report generation | CSV, GeoJSON, GeoTIFF, RDF, PDF export |
| Automated test suite | 1381 tests pass, 0 failures |

### 4.2 Partially Achieved

| Objective | Status | Gap |
|-----------|--------|-----|
| Data preprocessing | Pipeline implemented | Blocked by missing SRTM/NBSS&LUP |
| AI model training | Code implemented | No real-data training |
| Field validation | Not performed | No observed data available |
| Spatial data split | Not implemented | `src/gis/` is a stub |
| Field validation | Not performed | No observed data available |

### 4.3 Not Achieved

| Objective | Reason |
|-----------|--------|
| Real-data AI training | No real training data downloaded |
| Field validation | No observed data for comparison |
| Watershed delineation | SRTM DEM not downloaded |
| Spatial data split | `src/gis/` module is a stub |
| QGIS/GeoServer integration | Not started |
| 3D visualization | Not started |
| Docker container testing | Docker not installed |

---

## 5. How Data Limitations Affected Results

### 5.1 Missing SRTM DEM

**Impact:** No elevation data available → no slope/aspect/watershed delineation → no spatial analysis possible.

**Effect:** All simulations use synthetic elevation data. Real catchment morphology cannot be modelled.

### 3.2 Missing NBSS&LUP Soil Data

**Impact:** No soil type data → no soil-specific Curve Numbers → no soil-water bucket model with real parameters.

**Effect:** All CN values are assumed from USDA TR-55 tables, not measured locally.

### 3.3 Missing Real Training Data

**Impact:** No AI model can be trained on real observations.

**Effect:** All model predictions are from synthetic data only. No accuracy claims can be made.

### 3.4 Missing Real Validation Data

**Impact:** No CGWB observations used for model validation.

**Effect:** No error metrics (RMSE, MAE, R², NSE) computed against real data.

---

## 4. Assumptions That Influence Findings

| Assumption | Value | Source | Impact |
|------------|-------|--------|--------|
| SCS Initial Abstraction Ratio | 0.2 | USDA TR-55 | Affects runoff threshold |
| Check Dam Trap Efficiency | 0.6 | ICAR-CRIDA (assumed) | Affects stored volume |
| Farm Pond Fill Factor | 0.75 | ICAR-CRIDA (assumed) | Affects usable storage |
| Contour Trench Infiltration | 5.0 mm/hr | ICAR-CRIDA (assumed) | Affects infiltration volume |
| Percolation Tank Fill Factor | 0.70 | ICAR-CRIDA (assumed) | Affects usable storage |
| Trench Side Slope | 0.5 | ICAR-CRIDA (assumed) | Affects cross-section area |
| Recharge Coefficient | 0.3 | Todd & Mays (assumed) | Affects recharge volume |
| Crop Coefficient | 0.6 | Assumed | Affects evapotranspiration |
| Soil Depth | 1.0 m | Assumed | Affects storage capacity |
| Initial Soil Moisture | 0.5 | Assumed | Affects early-time results |
| CN Lookup Table | TR-55 Table 2-2 | USDA NRCS (assumed) | Affects runoff calculation |

**Critical observation:** Every hydrological parameter is an ASSUMPTION, not a measurement. Absolute output values (runoff m³, recharge m³, storage m³) are uncertain by potentially large factors. Relative comparisons between scenarios are more robust than absolute values.

---

## 5. Results Requiring Further Field Validation

| Result | Why Validation Needed | Method |
|--------|----------------------|--------|
| All runoff volumes | CN values assumed, not measured | Compare with stream gauge data |
| All recharge volumes | Recharge coefficient assumed | Compare with CGWB observations |
| All storage volumes | Trap efficiency assumed | Compare with structure measurements |
| All AI model predictions | Not trained on real data | Train and test on CGWB data |
| Optimisation results | Budget and parameters assumed | Validate with actual site data |
| Water-balance closure | Infiltration residual makes it trivial | Independent infiltration measurement |
| Scenario comparison results | Based on synthetic inputs | Validate with multiple real catchments |

---

## 6. Summary Statement

**The Dryland AI project has successfully implemented a complete software infrastructure for sustainable water harvesting simulation, including data acquisition, preprocessing, ontology, knowledge graph, AI model architectures, hydrological simulation, optimisation, dashboard, and report generation. However, no component has been validated against real observational data. All models, simulations, and optimisation results are based on synthetic test fixtures or hand-worked analytical examples. Field validation with real data is required before any results can be used for decision-making.**
