# Incomplete Requirements Report — Prompt 34

**Project:** AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India  
**Date:** 2026-12-17  
**Branch:** `dashboard-real-data`  
**Base commit:** `a3c4b68`  
**Source document:** MSc Thesis proposal 6.pdf — "AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India"

---

## 1. Overview

This report lists all requirements that are **not complete** — i.e., requirements that are PARTIAL, NOT STARTED, or require clarification. For each incomplete requirement, this document describes:

- What is required
- What is implemented
- What is missing
* What is needed to complete the requirement
* Blocker (if any)

---

## 2. Incomplete Requirements by Category

### DATA Requirements (7 total — 0 complete, 7 partial, 0 not started)

#### DATA-001: Acquire rainfall data

| Field | Value |
|-------|-------|
| **Status** | PARTIAL |
| **What is implemented** | IMD client and processor implemented; real Shimla file present in `data/raw/imd/` |
| **What is missing** | Real IMD data not used as ground truth; no live IMD API calls in tests |
| **What is needed to complete** | Download real IMD data and use as ground truth for validation |
| **Blocker** | None — data file exists but not used as ground truth |

#### DATA-002: Acquire evapotranspiration data

| Field | Value |
|-------|-------|
| **Status** | PARTIAL |
| **What is implemented** | NASA POWER client and processor implemented; real file present |
| **What is missing** | Real NASA POWER data not used as ground truth |
| **What is needed to complete** | Use real NASA POWER data as ground truth for validation |
| **Blocker** | None — data file exists but not used as ground truth |

#### DATA-003: Acquire soil type and infiltration data

| Field | Value |
|-------|-------|
| **Status** | PARTIAL |
| **What is implemented** | Soil client and processor implemented on synthetic fixtures |
| **What is missing** | NBSS&LUP soil data not downloaded |
| **What is needed to complete** | Download NBSS&LUP soil data from Bhoomi Geoportal |
| **Blocker** | **Bhoomi Geoportal registration required** — user must register and download |

#### DATA-004: Acquire land use and vegetation data

| Field | Value |
|-------|-------|
| **Status** | PARTIAL |
| **What is implemented** | Bhuvan client and processor implemented; real file present |
| **What is missing** | Real Bhuvan data not used as ground truth |
| **What is needed to complete** | Use real Bhuvan data as ground truth |
| **Blocker** | None — data file exists but not used as ground truth |

#### DATA-005: Acquire elevation and slope data

| Field | Value |
|-------|-------|
| **Status** | PARTIAL |
| **What is implemented** | SRTM client and processor implemented on synthetic fixtures |
| **What is missing** | SRTM DEM not downloaded |
| **What is needed to complete** | Download SRTM DEM from USGS EarthExplorer |
| **Blocker** | **USGS EarthExplorer registration required** — user must register and download |

#### DATA-006: Acquire groundwater levels data

| Field | Value |
|-------|-------|
| **Status** | PARTIAL |
| **What is implemented** | CGWB client and processor implemented; real file present |
| **What is missing** | Real CGWB data not used as ground truth for validation |
| **What is needed to complete** | Use real CGWB data as ground truth for validation |
| **Blocker** | None — data file exists but not used as ground truth |

#### DATA-007: Acquire administrative and hydrological units

| Field | Value |
|-------|-------|
| **Status** | PARTIAL |
| **What is implemented** | India Water Portal client implemented; real file present |
| **What is missing** | Real India Water Portal data not used as ground truth |
| **What is needed to complete** | Use real India Water Portal data as ground truth |
| **Blocker** | None — data file exists but not used as ground truth |

---

### PREP Requirements (8 total — 0 complete, 8 partial)

#### PREP-001: Reproject all data to a common CRS

| Field | Value |
|-------|-------|
| **Status** | PARTIAL |
| **What is implemented** | CRS validation and reprojection functions implemented and tested |
| **What is missing** | No real multi-source data to reproject |
| **What is needed to complete** | Download SRTM and NBSS&LUP data to have real multi-source data |
| **Blocker** | SRTM and NBSS&LUP not downloaded |

#### PREP-002: Normalize data

| Field | Value |
|-------|-------|
| **Status** | PARTIAL |
| **What is implemented** | Unit conversion functions work; check_units reports consistency |
| **What is missing** | No real data to normalize |
| **What is needed to complete** | Download real data to normalize |
| **Blocker** | SRTM and NBSS&LUP not downloaded |

#### PREP-003: Interpolate missing data

| Field | Value |
|-------|-------|
| **Status** | PARTIAL |
| **What is implemented** | report_missing function exists and is tested |
| **What is missing** | No real data with gaps to interpolate |
| **What is needed to complete** | Download real data with missing values |
| **Blocker** | No real data with gaps available |

#### PREP-004: Generate slope from elevation

| Field | Value |
|-------|-------|
| **Status** | PARTIAL |
| **What is implemented** | Slope-on-plane test passes with hand-worked arithmetic (z = 0.1*x, 30m cells, slope = 10%) |
| **What is missing** | No real SRTM DEM to process |
| **What is needed to complete** | Download SRTM DEM from USGS EarthExplorer |
| **Blocker** | **USGS EarthExplorer registration required** |

#### PREP-005: Generate aspect from elevation

| Field | Value |
|-------|-------|
| **Status** | PARTIAL |
| **What is implemented** | derive_aspect function exists |
| **What is missing** | No real SRTM DEM to process |
| **What is needed to complete** | Download SRTM DEM from USGS EarthExplorer |
| **Blocker** | **USGS EarthExplorer registration required** |

#### PREP-006: Generate watershed boundaries

| Field | Value |
|-------|-------|
| **Status** | PARTIAL |
| **What is implemented** | Flow accumulation function exists and is tested |
| **What is missing** | No real SRTM DEM to process |
| **What is needed to complete** | Download SRTM DEM from USGS EarthExplorer |
| **Blocker** | **USGS EarthExplorer registration required** |

#### PREP-007: Spatial alignment of all layers

| Field | Value |
|-------|-------|
| **Status** | PARTIAL |
| **What is implemented** | Alignment functions exist and are tested |
| **What is missing** | No real multi-source data to align |
| **What is needed to complete** | Download SRTM and NBSS&LUP data |
| **Blocker** | SRTM and NBSS&LUP not downloaded |

#### PREP-008: Temporal alignment of all time-series

| Field | Value |
|-------|-------|
| **Status** | PARTIAL |
| **What is implemented** | Alignment functions exist and are tested |
| **What is missing** | No real multi-source time series to align |
| **What is needed to complete** | Download real time-series data |
| **Blocker** | SRTM and NBSS&LUP not downloaded |

---

### ONTO Requirements (9 total — 8 complete, 1 partial)

#### ONTO-003: Use SSN/SOSA for sensor data

| Field | Value |
|-------|-------|
| **Status** | COMPLETE (with known namespace pollution issue) |
| **What is implemented** | SPARQL queries use sosa:hasResultTime, sosa:isMadeBySensor, sosa:hasUnit |
| **What is missing** | These terms are NOT defined in the SOSA vocabulary |
| **What is needed to complete** | Unit-modelling decision: either replace with valid SOSA terms or add custom terms |
| **Blocker** | User decision needed on unit modelling approach |

---

### AI Requirements (10 total — 0 complete, 10 partial)

#### AI-001 to AI-010: All AI models

| Field | Value |
|-------|-------|
| **Status** | PARTIAL (all 10) |
| **What is implemented** | All 10 models implemented as code; train on synthetic fixtures; predict; deterministic with fixed seed; save/load identical |
| **What is missing** | No model trained on real data; no accuracy metrics reported |
| **What is needed to complete** | Download real data; train models on real data; validate against observations |
| **Blocker** | SRTM and NBSS&LUP not downloaded; no real training data available |

---

### SIM Requirements (6 total — 6 complete)

#### SIM-001 to SIM-006

| Field | Value |
|-------|-------|
| **Status** | COMPLETE (all 6) |
| **What is implemented** | Check dams, farm ponds, contour trenches, percolation tanks; scenario comparison; SCS-CN analytical baselines; water-balance closure |
| **What is missing** | Nothing — all structure types implemented and tested on synthetic data |
| **Works in practice?** | Yes — all structure types work on synthetic data |

---

### VALID Requirements (2 total — 0 complete, 2 partial)

#### VALID-001: Compare predicted water levels with CGWB observations

| Field | Value |
|-------|-------|
| **Status** | PARTIAL |
| **What is implemented** | CGWB client works; internal water-balance closure verified |
| **What is missing** | No field validation against real CGWB observations |
| **What is needed to complete** | Use real CGWB data as validation target |
| **Blocker** | None — CGWB data file exists but not used for validation |

#### VALID-002: Cross-validation across dryland regions

| Field | Value |
|-------|-------|
| **Status** | NOT STARTED |
| **What is implemented** | Nothing |
| **What is missing** | No dryland region data; no cross-region validation |
| **What is needed to complete** | Download dryland region data (e.g., Rajasthan, Gujarat) |
| **Blocker** | No dryland region data available |

---

### VIS Requirements (4 total — 1 complete, 3 not started)

#### VIS-001: QGIS visualization

| Field | Value |
|-------|-------|
| **Status** | NOT STARTED |
| **What is implemented** | Nothing |
| **What is missing** | QGIS integration |
| **What is needed to complete** | Integrate QGIS |
| **Blocker** | QGIS not integrated; no development started |

#### VIS-002: GeoServer

| Field | Value |
|-------|-------|
| **Status** | NOT STARTED |
| **What is implemented** | Nothing |
| **What is missing** | GeoServer integration |
| **What is needed to complete** | Set up GeoServer and configure WMS/WMTS layers |
| **Blocker** | GeoServer not integrated; no development started |

#### VIS-003: Interactive dashboards (Streamlit)

| Field | Value |
|-------|-------|
| **Status** | COMPLETE |
| **What is implemented** | All 13 dashboard pages load via AppTest |
| **What is missing** | Nothing |
| **Works in practice?** | Yes — dashboard loads and displays; runs on synthetic data only |

#### VIS-004: 3D visualization

| Field | Value |
|-------|-------|
| **Status** | NOT STARTED |
| **What is implemented** | Nothing |
| **What is missing** | CesiumJS or Kepler.gl integration |
| **What is needed to complete** | Integrate 3D visualization library |
| **Blocker** | 3D visualization not started; no development started |

---

### OUT Requirements (3 total — 3 complete)

#### OUT-001 to OUT-003

| Field | Value |
|-------|-------|
| **Status** | COMPLETE (all 3) |
| **What is implemented** | Report generator; chart generator; data exporter; report numbers verified equal to simulation output |
| **Works in practice?** | Yes — report generation works on synthetic data |

---

### DEC Requirements (2 total — 1 partial, 1 not started)

#### DEC-001: Export findings in RDF

| Field | Value |
|-------|-------|
| **Status** | PARTIAL |
| **What is implemented** | RDF export via KG writer; SPARQL queries return results |
| **What is missing** | RDF export not tested against real data |
| **What is needed to complete** | Test RDF export with real data |
| **Blocker** | No real data to export |

#### DEC-002: Integrate with local platforms

| Field | Value |
|-------|-------|
| **Status** | NOT STARTED |
| **What is implemented** | Nothing |
| **What is missing** | Local platform integration |
| **What is needed to complete** | Integrate with local platforms (e.g., Jal Shakti Abhiyan dashboard) |
| **Blocker** | DEC-002 not started; no integration approach implemented |

---

## 3. Summary by Completion Status

| Category | Total | Complete | Partial | Not Started |
|----------|-------|----------|---------|-------------|
| DATA (7) | 7 | 0 | 7 | 0 |
| PREP (8) | 8 | 0 | 8 | 0 |
| ONTO (9) | 9 | 8 | 1 | 0 |
| AI (10) | 10 | 0 | 10 | 0 |
| SIM (6) | 6 | 6 | 0 | 0 |
| VALID (2) | 2 | 0 | 1 | 1 |
| VIS (4) | 4 | 1 | 0 | 3 |
| OUT (3) | 3 | 3 | 0 | 0 |
| DEC (2) | 2 | 0 | 1 | 1 |
| **TOTAL (51)** | **51** | **10** | **30** | **11** |

**Key finding:** Only 10 of 51 requirements are complete. 30 are partial (implemented but not validated with real data). 11 are not started (VIS-001, VIS-004, DEC-002, plus PREP-001 to PREP-008 which are implemented but blocked by missing data).

---

## 4. Top Priority Incomplete Requirements

| Priority | Requirement ID | Requirement | Blocker |
|----------|---------------|-------------|---------|
| 1 | VALID-001 | Compare predicted water levels with CGWB observations | No field validation performed; CGWB data exists but not used |
| 2 | VALID-002 | Cross-validation across dryland regions | No dryland region data |
| 3 | DATA-003 | Acquire soil type and infiltration data | NBSS&LUP not downloaded |
| 4 | DATA-005 | Acquire elevation and slope data | SRTM DEM not downloaded |
| 5 | AI-001 to AI-010 | All AI models | No real training data available |
| 6 | DEC-002 | Integrate with local platforms | No integration implemented |

---

## 5. Recommendations for Completion

1. **Download SRTM DEM** from USGS EarthExplorer — unblocks preprocessing and watershed delineation
2. **Download NBSS&LUP soil data** from Bhoomi Geoportal — unblocks soil-specific CN values
3. **Use real CGWB data** for validation of AI models and hydrological simulation
4. **Train AI models** on real data once available
5. **Perform field validation** against CGWB observations
6. **Integrate with local platforms** (e.g., Jal Shakti Abhiyan dashboard)
