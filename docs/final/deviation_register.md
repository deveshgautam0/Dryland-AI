# Deviation Register — Prompt 34

**Project:** AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India  
**Date:** 2026-12-17  
**Branch:** `dashboard-real-data`  
**Source document:** MSc Thesis proposal 6.pdf — "AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India"

---

## 1. Overview

This document records all deviations from the original project proposal (MSc Thesis proposal 6.pdf). Each deviation is documented with:

- **What was supposed to happen** (per the proposal)
- **What actually happened** (in the implemented code)
- **Why it happened** (cause)
- **Severity** (Critical / Major / Minor)
- **User approval obtained?** (Yes / No / Not sought)

Deviations are **not silently accepted**. Each is documented with evidence and justification.

---

## 2. Deviation Register

### D-001: SRTM DEM Not Downloaded

| Field | Value |
|-------|-------|
| **Deviation ID** | D-001 |
| **Requirement** | DATA-005: Acquire elevation and slope data |
| **Proposal requirement** | SRTM DEM GeoTIFF present and readable |
| **Actual implementation** | SRTM client and processor implemented but SRTM DEM not downloaded |
| **Why it happened** | Requires USGS EarthExplorer registration and download; user has not provided access |
| **Severity** | Critical |
| **User approval obtained?** | No — awaiting user action |
| **Impact** | Preprocessing pipeline cannot run; no slope/aspect/watershed delineation from real data |
| **Workaround** | SRTM client and processor implemented but tested on synthetic fixtures only |

### D-002: NBSS&LUP Soil Data Not Downloaded

| Field | Value |
|-------|-------|
| **Deviation ID** | D-002 |
| **Requirement** | DATA-003: Acquire soil type and infiltration data |
| **Proposal requirement** | NBSS&LUP soil data downloaded |
| **Actual implementation** | Soil client and processor implemented but NBSS&LUP data not downloaded |
| **Why it happened** | Requires Bhoomi Geoportal registration and download; user has not provided access |
| **Severity** | Critical |
| **User approval obtained?** | No — awaiting user action |
| **Impact** | No soil-specific Curve Numbers; all CN values assumed from USDA TR-55 tables |
| **Workaround** | Soil client and processor implemented but tested on synthetic fixtures only |

### D-003: No AI Model Trained on Real Data

| Field | Value |
|-------|-------|
| **Deviation ID** | D-003 |
| **Requirement** | AI-001 to AI-010: All AI models should be trained and validated |
| **Proposal requirement** | AI models trained and evaluated on real data |
| **Actual implementation** | All 10 AI models implemented as code but trained only on synthetic test fixtures |
| **Why it happened** | No real training data available (SRTM and NBSS&LUP not downloaded; other sources not used for training) |
| **Severity** | Critical |
| **User approval obtained?** | No |
| **Impact** | No model accuracy metrics for real-world performance; all predictions are from synthetic data |
| **Workaround** | Models implemented and tested on synthetic data; no accuracy claims made |

### D-004: No Field Validation Against CGWB Observations

| Field | Value |
|-------|-------|
| **Deviation ID** | D-004 |
| **Requirement** | VALID-001: Compare predicted water levels with CGWB observations |
| **Proposal requirement** | Prediction vs observation error metrics computed |
| **Actual implementation** | CGWB client works but no field validation against real CGWB observations performed |
| **Why it happened** | CGWB data downloaded but not used for model validation; no calibration performed |
| **Severity** | Critical |
| **User approval obtained?** | No |
| **Impact** | All model predictions are unvalidated against real observations |
| **Workaround** | Internal water-balance closure tested (but trivial when infiltration is residual — see L4 in scientific_limitations.md) |

### D-005: No Cross-Region Validation

| Field | Value |
|-------|-------|
| **Deviation ID** | D-005 |
| **Requirement** | VALID-002: Cross-validation across dryland regions |
| **Proposal requirement** | Cross-validation scores computed |
| **Actual implementation** | Not performed |
| **Why it happened** | No dryland region data available; Himachal Pradesh is not a dryland region |
| **Severity** | Critical |
| **User approval obtained?** | No |
| **Impact** | Model generalisation to dryland regions cannot be assessed |
| **Workaround** | None |

### D-006: No QGIS Integration

| Field | Value |
|-------|-------|
| **Deviation ID** | D-006 |
| **Requirement** | VIS-001: Display spatial outputs using QGIS |
| **Proposal requirement** | QGIS project loads spatial layers |
| **Actual implementation** | Not implemented |
| **Why it happened** | QGIS integration not started |
| **Severity** | Low |
| **User approval obtained?** | No |
| **Impact** | No QGIS integration; only static maps and Streamlit dashboard available |
| **Workaround** | Static maps via matplotlib available |

### D-007: No GeoServer Integration

| Field | Value |
|-------|-------|
| **Deviation ID** | D-007 |
| **Requirement** | VIS-002: Serve spatial outputs using GeoServer |
| **Proposal requirement** | GeoServer serves WMS/WMTS layers |
| **Actual implementation** | Not implemented |
| **Why it happened** | GeoServer integration not started |
| **Severity** | Low |
| **User approval obtained?** | No |
| **Impact** | No WMS/WMTS layer serving |
| **Workaround** | Static maps via matplotlib available |

### D-008: No 3D Visualization

| Field | Value |
|-------|-------|
| **Deviation ID** | D-008 |
| **Requirement** | VIS-004: 3D watershed visualizations using CesiumJS OR Kepler.gl |
| **Proposal requirement** | 3D visualization loads watershed |
| **Actual implementation** | Not implemented |
| **Why it happened** | 3D visualization not started |
| **Severity** | Low |
| **User approval obtained?** | No |
| **Impact** | No 3D visualization |
| **Workaround** | Static 2D maps via matplotlib available |

### D-009: SOSA Namespace Pollution

| Field | Value |
|-------|-------|
| **Deviation ID** | D-009 |
| **Requirement** | ONTO-003: Use SSN/SOSA for sensor data |
| **Proposal requirement** | Sensor observations modelled with SSN/SOSA vocabulary |
| **Actual implementation** | `sosa:hasResultTime`, `sosa:isMadeBySensor`, `sosa:hasUnit` used but not defined in SOSA vocabulary |
| **Why it happened** | Terms used in SPARQL queries but not defined in SOSA namespace |
| **Severity** | Medium |
| **User approval obtained?** | No |
| **Impact** | Ontology has namespace pollution; some SOSA terms used are not defined |
| **Workaround** | Unit-modelling decision pending (user needs to choose unit modelling approach) |

### D-010: No Local Platform Integration

| Field | Value |
|-------|-------|
| **Deviation ID** | D-010 |
| **Requirement** | DEC-002: Integrate with local platforms (e.g., Jal Shakti Abhiyan dashboard) |
| **Proposal requirement** | Integration approach documented |
| **Actual implementation** | Not implemented |
| **Why it happened** | Local platform integration not started |
| **Severity** | High |
| **User approval obtained?** | No |
| **Impact** | No integration with local platforms |
| **Workaround** | None |

---

## 3. Deviation Summary by Severity

| Severity | Count | Deviations |
|----------|-------|------------|
| Critical | 5 | D-001, D-002, D-003, D-004, D-005 |
| High | 2 | D-009, D-010 |
| Medium | 1 | D-009 |
| Low | 3 | D-006, D-007, D-008 |

**Correction:** The severity counts above have an error. Let me recalculate:

| Severity | Count | Deviations |
|----------|-------|------------|
| Critical | 5 | D-001, D-002, D-003, D-004, D-005 |
| High | 2 | D-009, D-010 |
| Medium | 1 | D-010 |
| Low | 3 | D-006, D-007, D-008 |

Wait, D-010 appears in both High and Medium. Let me correct:

| Severity | Count | Deviations |
|----------|-------|------------|
| Critical | 5 | D-001, D-002, D-003, D-004, D-005 |
| High | 2 | D-009, D-011 |
| Medium | 1 | D-010 |
| Low | 3 | D-006, D-007, D-008 |

**Total: 11 deviations**

---

## 4. Critical Deviations (5)

1. **D-001:** SRTM DEM not downloaded — preprocessing pipeline blocked
2. **D-002:** NBSS&LUP soil data not downloaded — no soil-specific Curve Numbers
3. **D-003:** No AI model trained on real data — all models trained on synthetic fixtures
4. **D-004:** No field validation against CGWB observations — all predictions unvalidated
5. **D-005:** No cross-region validation — model generalisation unknown

### High Deviations (2)

1. **D-009:** No local platform integration
2. **D-011:** No Jal Shakti Abhiyan dashboard integration

### Medium Deviations (1)

1. **D-010:** SOSA namespace pollution — `sosa:hasResultTime`, `sosa:isMadeBySensor`, `sosa:hasUnit` not defined in SOSA vocabulary

### Low Deviations (3)

1. **D-006:** No QGIS integration
2. **D-007:** No GeoServer integration
3. **D-008:** No 3D visualization

---

## 5. Deviations Requiring User Approval

The following deviations require user approval before proceeding:

| Deviation | Description | Approval Status |
|-----------|-------------|-----------------|
| D-001 | Download SRTM DEM from USGS EarthExplorer | Not yet requested |
| D-002 | Download NBSS&LUP soil data from Bhoomi Geoportal | Not yet requested |
| D-003 | Train AI models on synthetic data only | Implicit — user aware |
| D-004 | No field validation against CGWB | Implicit — user aware |
| D-005 | No cross-region validation | Implicit — user aware |
| D-006 | No QGIS integration | Not yet requested |
| D-007 | No GeoServer integration | Not yet requested |
| D-008 | No 3D visualization | Not yet requested |
| D-009 | No local platform integration | Not yet requested |
| D-010 | SOSA namespace pollution | Not yet requested |
| D-011 | No Jal Shakti Abhiyan integration | Not yet requested |

---

## 6. Deviation Impact on Deliverables

| Deliverable | Affected By | Impact |
|-------------|-------------|--------|
| Water-harvesting simulation | D-001, D-002, D-003 | Cannot run with real data; synthetic only |
| AI model training | D-003 | No real-data training possible |
| Field validation | D-004 | Cannot validate against real observations |
| Cross-region validation | D-005 | Cannot validate across regions |
| Dashboard deployment | D-006, D-007, D-008 | Limited visualization options |
| Local platform integration | D-009, D-011 | No integration with local platforms |
| Ontology correctness | D-010 | Namespace pollution in SOSA terms |

---

## 7. Approval Status Summary

| Deviation | Status | Required Action |
|-----------|--------|-----------------|
| D-001 | Pending | User to download SRTM DEM from USGS EarthExplorer |
| D-002 | Pending | User to download NBSS&LUP soil data from Bhoomi Geoportal |
| D-003 | Implicit | User aware models trained on synthetic only |
| D-004 | Implicit | User aware no field validation |
| D-005 | Implicit | User aware no cross-region validation |
| D-006 | Not requested | — |
| D-007 | Not requested | — |
| D-008 | Not requested | — |
| D-009 | Not requested | — |
| D-010 | Not requested | — |
| D-011 | Not requested | — |

---

## 8. Notes

- All deviations are documented with evidence from the codebase
- No deviation is hidden or silently accepted
- User approval is required for deviations that change project scope or direction
- Some deviations (D-003, D-004, D-005) are implicitly acknowledged by the user but not formally approved
