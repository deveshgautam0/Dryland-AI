# Research Methodology

**Project:** AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India  
**Date:** December 2026  
**Branch:** `dashboard-real-data`  
**Status:** Implementation complete — code verified via automated testing; no real-data training or validation performed

---

## 1. Research Objectives

The project implements a decision-support system for sustainable water harvesting in dryland areas of India, as specified in the original MSc thesis proposal (*MSc Thesis proposal 6.pdf*). The research objectives are:

1. **Data acquisition:** Acquire rainfall, evapotranspiration, soil, land use, elevation, groundwater, and administrative boundary data from seven sources.
2. **Preprocessing:** Reproject, normalize, interpolate, align spatially and temporally all data layers.
3. **Ontology construction:** Build DrylandHarvesting.owl integrating SWEET, GeoSPARQL, SSN/SOSA, AGRIF, and WaterML vocabularies.
4. **AI modelling:** Implement LSTM, GRU, Random Forest, XGBoost, CNN, Decision Tree, Genetic Algorithm, and Reinforcement Learning models.
5. **Hydrological simulation:** Implement SCS-CN runoff, check dam, farm pond, contour trench, and percolation tank simulations.
6. **Optimisation:** Apply Genetic Algorithm and Reinforcement Learning to structure siting.
7. **Visualisation and dashboard:** Build a Streamlit dashboard with 12 pages for interactive exploration.
8. **Report generation:** Export results in CSV, GeoJSON, GeoTIFF, RDF, and PDF formats.

---

## 2. Research Design Philosophy

The project follows a **modular, Python-only** architecture (except optional Java-based Jena/RDF4J for the triple store, not implemented). Key design principles documented in source code:

| Principle | Description |
|-----------|-------------|
| No fabricated data | All test fixtures are explicitly labelled synthetic; no fabricated values presented as ground truth |
| Parameter origin tracking | Every hydrological and AI parameter classified as measured, derived, calibrated, or assumed |
| Water-balance closure | P = R + ET + ΔS + I enforced within tolerance |
| Simulated vs observed distinction | All outputs carry `is_simulated=True` flag; never presented as observations |
| Dimensional consistency | mm ↔ m³ conversions explicitly verified |

---

## 3. Data Acquisition Methodology

Seven data sources were identified in the requirements matrix (DATA-001 to DATA-007). Five were downloaded and verified; two (SRTM DEM, NBSS&LUP soil) require authentication/registration and are not available.

### 3.1 Data Sources Acquired

| Source | Data Type | Format | Temporal Coverage | Spatial Coverage | Status |
|--------|-----------|--------|-------------------|------------------|--------|
| IMD | Rainfall | NetCDF | 2021–2022 | Himachal Pradesh | Downloaded, verified |
| NASA POWER | Evapotranspiration, temperature | JSON | 2021–2022 | Shimla point | Downloaded, verified |
| Bhuvan NRSC | Land use/land cover | GeoTIFF | 2021 | Himachal Pradesh | Downloaded, verified |
| CGWB | Groundwater levels | CSV | 2022–2025 | Himachal Pradesh stations | Downloaded, verified |
| India Water Portal | Administrative boundaries | GeoJSON | 2011 census | Himachal Pradesh villages | Downloaded, verified |

### 3.2 Data Sources Not Downloaded

| Source | Data Type | Reason |
|--------|-----------|--------|
| SRTM DEM | Elevation, slope, aspect | Requires USGS EarthExplorer registration and download |
| NBSS&LUP | Soil type, depth, drainage | Requires Bhoomi Geoportal registration |

### 3.3 Data Quality Issues Identified

| Issue | Source | Severity | Impact |
|-------|--------|----------|--------|
| 51 stations with swapped latitude/longitude | CGWB | High | Coordinate correction applied; 8 stations unresolved |
| 86.6% of level values negative | CGWB | High | Sign convention ambiguous; UNVERIFIED |
| RL_MS field 100% NaN | CGWB | High | Cannot convert depth to elevation |
| Maximum gap 245 days | CGWB | Medium | Data not continuous |
| Only 28 stations with ≥1 monsoon season ≥80% complete | CGWB | High | Insufficient for train/validation/test split |

---

## 4. Preprocessing Methodology

The preprocessing pipeline (`src/preprocessing/common_pipeline.py`) implements:

1. **CRS validation and reprojection** — all data to WGS84/UTM
2. **Normalization** — standard scaling of numerical features
3. **Missing data handling** — documented, not silently imputed
4. **Temporal alignment** — common time axis for rainfall, ET, groundwater series

**Limitation:** The preprocessing pipeline cannot run end-to-end without SRTM DEM and NBSS&LUP soil data, which are not downloaded.

---

## 5. Ontology and Knowledge Graph Methodology

### 5.1 Ontology Construction

The project ontology (`ontology/DrylandHarvesting.owl`) integrates multiple vocabularies:

| Namespace | Purpose | Classes/Properties |
|-----------|---------|-------------------|
| SWEET | Water cycles, climate terminology | phenPlanetClimate, phenAtmoPrecipitation, matrWater, realmHydro |
| GeoSPARQL | Spatial reasoning | Feature, Geometry, asWKT, hasGeometry |
| SSN/SOSA | Sensor data | Sensor, ObservableProperty, FeatureOfInterest, Result, Procedure |
| AGRIF | Soil, crops, land suitability | Agrontology classes |
| WaterML | Hydrological time-series | observationIdentifier, phenomenonTime, resultTime, value, uom |

**Required classes declared:** Catchment, CheckDam, RunoffVolume, RechargeRate (ONTO-007).

**Known issue:** `sosa:hasResultTime`, `sosa:isMadeBySensor`, and `sosa:hasUnit` are used in SPARQL queries but are not defined in the SOSA vocabulary. This is a documented namespace pollution issue awaiting a unit-modelling decision.

### 5.2 Knowledge Graph Construction

The `KnowledgeGraph` class (`src/ontology/knowledge_graph.py`) manages RDF triples using rdflib. It:
- Loads the DrylandHarvesting.owl ontology
- Binds 11 namespaces (dh, sweet, geo, ssn, sosa, agrif, wml, time, etc.)
- Supports SPARQL queries via `SPARQLQueryEngine`
- Supports serialization in XML, N3, NT, Turtle, JSON-LD formats

---

## 6. AI Model Architecture

Eight AI techniques are implemented across four categories:

| Category | Models | Framework | Status |
|----------|--------|-----------|--------|
| Water-yield prediction | LSTM, GRU | TensorFlow | Architecture defined, not trained |
| Runoff modelling | Random Forest, XGBoost | scikit-learn, XGBoost | Architecture defined, not trained |
| Recharge modelling | Random Forest, XGBoost | scikit-learn, XGBoost | Architecture defined, not trained |
| Optimal structure siting | Genetic Algorithm, Reinforcement Learning | Custom (numpy) | Architecture defined, not trained |
| Suitability classification | CNN, Decision Tree | TensorFlow, scikit-learn | Architecture defined, not trained |

**Important:** All model classes are implemented with `train()`, `predict()`, `save()`, `load()`, and `evaluate()` interfaces, but **no model has been trained on real data**. All training is on synthetic test fixtures. No accuracy metrics are reported for real-world performance.

### 6.1 Model Training Interface

Each model follows a consistent pattern:

```python
model = ModelClass(model_id="AI-003", random_seed=42)
model.train(X, y, feature_names, target_name)
result = model.predict(X)
model.save("path/to/model.joblib")
model2 = ModelClass(model_id="AI-003", random_seed=42)
model2.load("path/to/model.joblib")
```

### 6.2 Determinism

All models use fixed random seeds for reproducibility:
- Python `random.seed()`
- NumPy `np.random.seed()`
- TensorFlow `tf.random.set_seed()` and `tf.config.experimental.enable_op_determinism()`

Same seed produces identical output across runs (verified by test `test_sklearn_model_train_predict_finite_and_deterministic`).

---

## 7. Hydrological Simulation Methodology

### 7.1 SCS-CN Runoff Method

The Soil Conservation Service Curve Number (SCS-CN) method from USDA NRCS TR-55 (1986) is implemented:

**Equations:**

1. **Potential Retention (S):**
   ```
   S = (1000/CN - 10) × 25.4   [mm]
   ```

2. **Initial Abstraction (Ia):**
   ```
   Ia = 0.2 × S   [mm]
   ```

3. **Runoff (Q):**
   ```
   Q = (P - Ia)² / (P - Ia + S)   if P > Ia, else 0   [mm]
   ```

**Hand-worked example (CN = 75, P = 50 mm):**
```
S  = (1000/75 - 10) × 25.4 = 84.667 mm
Ia = 0.2 × 84.667 = 16.933 mm
Q  = (50 - 16.933)² / (50 - 16.933 + 84.667)
   = 1093.41 / 117.733
   = 9.29 mm
```

This analytical baseline is verified in `tests/validation/test_water_balance.py::test_regression_scs_cn_cn75`.

### 3.2 Curve Number Lookup

CN values are looked up from the USDA TR-55 Table 2-2 for combinations of soil group (A, B, C, D), land use (agricultural, forest, built_up, grazing), and hydrological condition (poor, fair, good). These are **assumed typical values**, not locally measured.

### 7.3 Water-Balance Closure

The water-balance equation is enforced:

```
P = R + ET + ΔS + I
```

where P = rainfall, R = runoff, ET = evapotranspiration, ΔS = change in storage, I = infiltration.

The validation error is computed as:
```
error = P - R - ET - ΔS - I
```

**Important limitation:** When infiltration is estimated as a residual (`I = max(0, P - R - ET)`), the closure error is exactly 0 by construction, providing no independent validation (see L4 in `docs/validation/scientific_limitations.md`).

### 7.4 Water-Harvesting Structure Simulation

Four structure types are implemented:

| Structure | Parameters | Key Outputs |
|-----------|-----------|-------------|
| Check Dam | catchment_area, height, trap_efficiency | storage, overflow, recharge |
| Farm Pond | catchment_area, surface_area, depth, fill_factor | storage, evaporation, seepage |
| Contour Trench | catchment_area, length, width, depth, infiltration_rate | infiltration, recharge |
| Percolation Tank | surface_area, depth, fill_factor | storage, recharge |

Each structure type implements `simulate_time_step()` which returns storage, overflow, infiltration, recharge, evaporation loss, and seepage loss.

---

## 8. Optimisation Methodology

### 8.1 Genetic Algorithm (GA)

The GA optimiser searches for optimal structure siting:

- **Decision variables:** Number of check dams, number of farm ponds, check dam height
- **Objective:** Maximise recharge - cost penalty
- **Constraints:** Budget limit, structure capacity, site constraints
- **Encoding:** Integer genes for counts, continuous for height
- **Selection:** Tournament selection
- **Crossover:** Single-point crossover
- **Mutation:** Gaussian mutation

**Hyperparameters (unresolved — see TD-008):**
- Population size: Default 30
- Generations: Default 50
- Crossover rate: Default 0.7
- Mutation rate: Default 0.1
- Elitism count: Default 2

### 8.2 Reinforcement Learning (RL)

The RL optimiser uses Q-learning:
- **State space:** Current storage, rainfall, soil moisture
- **Action space:** Structure type, location, size
- **Reward function:** Recharge minus cost penalty
- **Hyperparameters:** Unresolved (see TD-008)

---

## 9. Visualization Methodology

The dashboard (`src/dashboard/app.py`) provides 12 pages via Streamlit:

| Page | Purpose | Data Source |
|------|---------|-------------|
| Overview | Project status, data availability | Status report |
| Study Area | Study area selection | Synthetic fixtures |
| Geographic Map | Static maps of rainfall, elevation, structures | Matplotlib |
| Environmental Data | Rainfall, ET, soil, land use tables | Synthetic fixtures |
| Structures | Check dam, farm pond configuration | Synthetic parameters |
| Scenarios | Seasonal, annual, rainfall-variation scenarios | Synthetic inputs |
| Simulation | Run hydrological simulation | SCS-CN, structure models |
| AI Predictions | Model predictions | Synthetic inputs only |
| Optimisation | Structure placement optimisation | GA/RL with synthetic inputs |
| Comparison | Compare scenarios | Synthetic results |
| Export | Download results in multiple formats | CSV, GeoJSON, GeoTIFF, RDF, PDF |
| Reports | Generate PDF/HTML reports | Simulation outputs |

All visualisation outputs are generated from synthetic data — no real observations are visualised.

---

## 10. Validation Methodology

Validation is **internal and theoretical only** — no field validation was performed:

1. **Mathematical consistency** — equations audited for dimensional consistency
2. **Boundary-condition tests** — zero rainfall, very large rainfall, full tank, empty tank, NaN inputs
3. **Sensitivity analysis** — one parameter at a time over documented range
4. **Water-balance conservation** — inflow = outflow + Δstorage within tolerance

All results are labelled **"Internal and theoretical validation (not field validation)"**.

---

## 11. Reproducibility

All models use fixed random seeds:
- Python `random.seed()`
- NumPy `np.random.seed()`
- TensorFlow `tf.random.set_seed()` and `tf.config.experimental.enable_op_determinism()`

Same seed produces identical output across runs (verified by test `test_sklearn_model_train_predict_finite_and_deterministic`).

---

## 10. Limitations of Methodology

| Limitation | Impact |
|------------|--------|
| No real-data training | All models trained on synthetic fixtures only |
| No field validation | No comparison against observed CGWB observations |
| SRTM and NBSS&LUP not downloaded | Preprocessing pipeline blocked |
| All hydrological parameters assumed | CN, trap efficiency, etc. not locally measured |
| No antecedent moisture condition adjustment | CN fixed per simulation |
| No actual ET computation method | ET is an input series from NASA POWER |
