# Results Summary — Research Documentation

**Project:** AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India  
**Date:** December 2026  
**Branch:** `dashboard-real-data`  
**Status:** Implementation complete; no real-data results available

---

## 1. Important Disclaimer

**No AI model has been trained on real observational data.** All models have been verified to build, train on synthetic test fixtures, produce finite predictions, and save/load identically with a fixed seed — but **no accuracy metrics are reported for real-world performance**.

All results presented below are either:
- **Hand-worked analytical baselines** (SCS-CN runoff calculations), or
- **Synthetic test fixture results** (code correctness verification), or
- **Regression baselines** (change-detection baselines, not scientific truth)

None of these constitute model validation against real observations.

---

## 2. Analytical Baseline Results

### 2.1 SCS-CN Runoff Calculation (USDA NRCS TR-55, 1986)

**Hand-worked example:** CN = 75, Rainfall P = 50 mm

| Parameter | Value | Unit | Calculation |
|-----------|-------|------|-------------|
| Curve Number (CN) | 75 | dimensionless | Assumed typical value |
| Potential Retention (S) | 84.667 | mm | (1000/75 - 10) × 25.4 |
| Initial Abstraction (Ia) | 16.933 | mm | 0.2 × 84.667 |
| Rainfall (P) | 50.0 | mm | Given |
| Runoff (Q) | 9.29 | mm | (P - Ia)² / (P - Ia + S) |

**Verification:** `tests/validation/test_water_balance.py::test_regression_scs_cn_cn75`  
**Status:** Verified analytical baseline (change-detection baseline, not scientific truth)

### 2.2 Regression Baseline: Synthetic Rainfall Series

**Rainfall series:** [10, 20, 15, 5, 25, 8, 12] mm (sum = 95.0 mm)  
**Soil group:** C (agricultural, fair) → CN = 78  
**Catchment area:** 10,000 m²  
**Check dam height:** 3.0 m  
**Trap efficiency:** 0.6

| Metric | Value | Unit | Calculation |
|-----------|-------|------|-------------|
| Total rainfall | 95.0 | mm | Sum of series |
| Total runoff | ~1.81 | mm | SCS-CN per-step sum |
| Runoff volume | ~18.059 | m³ | 1.8059 mm × 10000 m² / 1000 |
| Check dam storage | ~10.84 | m³ | 18.059 m³ × 0.6 trap efficiency |

**Per-step runoff calculation:**
| Step | Rainfall (mm) | Runoff (mm) |
|------|---------------|-------------|
| 1 | 10 | 0.000 (P ≤ Ia) |
| 2 | 20 | 0.416 |
| 3 | 15 | 0.006 |
| 4 | 5 | 0.000 (P ≤ Ia) |
| 5 | 25 | 1.384 |
| 6 | 8 | 0.000 (P ≤ Ia) |
| 7 | 12 | 0.000 (P ≤ Ia) |
| **Total** | **95.0** | **~1.81** |

**Verification:** `tests/regression/test_regression.py::test_regression_baseline_water_balance`  
**Status:** Regression baseline (change-detection, not scientific truth)

---

## 2. AI Model Results — SYNTHETIC DATA ONLY

All AI models have been verified to:
- Build without errors
- Train on synthetic test fixtures
- Produce finite predictions
- Save and load with identical predictions (fixed seed)
- Move output in expected direction for known input changes

**No accuracy metrics are reported** — no model has been evaluated on real observational data.

| Model ID | Task | Framework | Trained On | Accuracy Claim |
|----------|------|-----------|------------|----------------|
| AI-001 | LSTM water yield | TensorFlow | Synthetic fixtures | None |
| AI-002 | GRU water yield | TensorFlow | Synthetic fixtures | None |
| AI-003 | Random Forest runoff | scikit-learn | Synthetic fixtures | None |
| AI-004 | XGBoost runoff | XGBoost | Synthetic fixtures | None |
| AI-005 | Random Forest recharge | scikit-learn | Synthetic fixtures | None |
| AI-006 | XGBoost recharge | XGBoost | Synthetic fixtures | None |
| AI-007 | Genetic Algorithm siting | Custom (numpy) | Synthetic fixtures | None |
| AI-008 | Reinforcement Learning siting | Custom (numpy) | Synthetic fixtures | None |
| AI-009 | CNN suitability | TensorFlow | Synthetic fixtures | None |
| AI-010 | Decision Tree suitability | scikit-learn | Synthetic fixtures | None |

---

## 3. Hydrological Simulation Results — SYNTHETIC DATA ONLY

All structure simulation results are from synthetic inputs. No real catchment data was used.

### 3.1 Check Dam Results (Synthetic)

| Parameter | Value | Unit | Notes |
|-----------|-------|------|-------|
| Catchment area | 10,000 | m² | Synthetic input |
| Dam height | 3.0 | m | Synthetic input |
| Storage capacity | 1,800 | m³ | 10,000 × 3.0 × 0.6 |
| Trap efficiency | 0.6 | dimensionless | Assumed |
| Max storage | 1,800 | m³ | Capacity limit |
| Overflow | Excess volume only | m³ | Excess over capacity |
| Evaporation | Never exceeds stored water | m³/day | Clamped |
| Seepage | Never exceeds stored water | m³/day | Clamped |

**Conservation check:** Empty → full → empty cycle conserves water (verified in `tests/unit/test_structures.py`)

### 3.2 Farm Pond Results (Synthetic)

| Parameter | Value | Unit | Notes |
|-----------|-------|------|-------|
| Surface area | Variable | m² | Synthetic input |
| Average depth | Variable | m | Synthetic input |
| Fill factor | 0.75 | dimensionless | Assumed |
| Usable capacity | Surface area × depth × 0.75 | m³ | Prismoidal approximation |

### 3.3 Contour Trench Results (Synthetic)

| Parameter | Value | Unit | Notes |
|-----------|-------|------|-------|
| Trench length | Variable | m | Synthetic input |
| Top width | Variable | m | Synthetic input |
| Bottom width | Variable | m | Synthetic input |
| Depth | Variable | m | Synthetic input |
| Cross-section area | (top + bottom) / 2 × depth | m² | Trapezoidal |
| Volume | Cross-section × length | m³ | Trapezoidal prism |

### 3.4 Percolation Tank Results (Synthetic)

| Parameter | Value | Unit | Notes |
|-----------|-------|------|-------|
| Surface area | Variable | m² | Synthetic input |
| Average depth | Variable | m | Synthetic input |
| Fill factor | 0.70 | dimensionless | Assumed |
| Usable capacity | Surface area × depth × 0.75 | m³ | Prismoidal approximation |

---

## 4. Optimisation Results — SYNTHETIC DATA ONLY

### 4.1 Genetic Algorithm (GA)

| Parameter | Value | Notes |
|-----------|-------|-------|
| Population size | 30 | Assumed |
| Generations | 50 | Assumed |
| Crossover rate | 0.7 | Assumed |
| Mutation rate | 0.1 | Assumed |
| Elitism count | 2 | Assumed |

**Results:** GA produces siting recommendations on synthetic inputs. No real-world validation.

### 4.2 Reinforcement Learning (RL)

| Parameter | Value | Notes |
|-----------|-------|-------|
| State space | Not defined | Unresolved (TD-008) |
| Action space | Not defined | Unresolved (TD-008) |
| Reward function | Not defined | Unresolved (TD-008) |
| Algorithm | Not selected | Unresolved (TD-008) |

**Status:** RL architecture defined but not trained or evaluated.

---

## 5. Visualization Results — SYNTHETIC DATA ONLY

All visualization outputs are generated from synthetic test fixtures:

| Output Type | Format | Status |
|-------------|--------|--------|
| Rainfall maps | PNG (matplotlib) | Synthetic data |
| Elevation maps | PNG (matplotlib) | Synthetic data |
| Land use maps | PNG (matplotlib) | Synthetic data |
| Structure location maps | PNG (matplotlib) | Synthetic data |
| Report PDFs | PDF | Synthetic data |
| Report CSVs | CSV | Synthetic data |
| Report GeoJSON | GeoJSON | Synthetic data |
| Report RDF | RDF/Turtle | Synthetic data |

**No real data has been visualised.**

---

## 6. Summary: What Has and Has Not Been Produced

| Category | Produced | Based On | Validated Against Real Data? |
|-----------|----------|----------|------------------------------|
| Data acquisition clients | Yes | 5 of 7 sources downloaded | No |
| Preprocessing pipeline | Implemented | Blocked (missing SRTM, NBSS&LUP) | No |
| Ontology (DrylandHarvesting.owl) | Yes | 51 classes, 60 properties | N/A (structural) |
| Knowledge graph (SPARQL) | Yes | Synthetic graph | N/A (structural) |
| AI models (8 types) | Built, trained on synthetic | Synthetic fixtures only | No |
| Hydrological simulation | Implemented | SCS-CN, structures | Analytical baselines only |
| Optimisation (GA, RL) | Implemented | Synthetic inputs | No |
| Dashboard (12 pages) | Implemented | Synthetic inputs | No |
| Report generation | Implemented | Synthetic outputs | No |
| Water-balance closure | Verified | Analytical examples | Yes (internal consistency) |
| Field validation | Not performed | No real data | No |

---

## 7. Key Finding

**No AI model, hydrological simulation result, or optimisation output has been validated against real observational data.** All results are either:
1. Hand-worked analytical baselines (SCS-CN runoff calculations), or
2. Synthetic test fixture results (code correctness verification)

Any use of these results for real-world water harvesting decisions would require:
1. Downloading SRTM DEM and NBSS&LUP soil data
2. Running the preprocessing pipeline
3. Training AI models on real CGWB groundwater observations
4. Validating model predictions against observed groundwater levels
5. Field validation of structure performance
