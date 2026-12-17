# Training Data Audit — AI Model Training Data

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-15
Environment: Python 3.11.15 (venv `.venv/`)

## 1. Statement on Training Data

**No genuine training data exists for any AI model.** All `data/raw/*` and
`data/processed/*` directories contain only `.gitkeep`. No data has been downloaded
from any of the 7 data sources.

All feature extraction functions in `src/models/data_prep.py` raise `DataPrepError`
because no genuine data is available in the knowledge graph:
- `extract_rainfall_features()` — requires genuine IMD data
- `extract_soil_features()` — requires genuine NBSS&LUP data
- `extract_terrain_features()` — requires genuine SRTM DEM data
- `extract_land_use_features()` — requires genuine Bhuvan NRSC data
- `extract_groundwater_features()` — requires genuine CGWB data
- `prepare_model_dataset()` — requires genuine data from multiple sources

## 2. Required Training Data per Model

The model data specifications (`MODEL_DATA_SPECS` in `data_prep.py`) define the data
required for each model:

| Model | Category | Features (sources) | Target (source) | Min samples | Split method | Data available? |
|-------|----------|-------------------|-----------------|-------------|--------------|-----------------|
| AI-001 | Water yield | Rainfall (IMD), ET (NASA POWER) | Water yield (derived) | 365 | Temporal | No |
| AI-002 | Water yield | Rainfall (IMD), ET (NASA POWER) | Water yield (derived) | 365 | Temporal | No |
| AI-003 | Runoff | Soil (NBSS&LUP), Terrain (SRTM), Rainfall (IMD) | Runoff (derived) | 100 | Temporal | No |
| AI-004 | Runoff | Soil (NBSS&LUP), Terrain (SRTM), Rainfall (IMD) | Runoff (derived) | 100 | Temporal | No |
| AI-005 | Recharge | Soil (NBSS&LUP), Terrain (SRTM), Rainfall (IMD) | Recharge (derived) | 100 | Temporal | No |
| AI-006 | Recharge | Soil (NBSS&LUP), Terrain (SRTM), Rainfall (IMD) | Recharge (derived) | 100 | Temporal | No |
| AI-007 | Structure siting | Soil, Terrain, Land Use, Groundwater | Suitability (derived) | 50 | Spatial | No |
| AI-008 | Structure siting | Soil, Terrain, Land Use, Groundwater | Suitability (derived) | 50 | Spatial | No |
| AI-009 | Suitability | Soil, Terrain, Land Use, Groundwater | Suitability (derived) | 100 | Spatial | No |
| AI-010 | Suitability | Soil, Terrain, Land Use, Groundwater | Suitability (derived) | 100 | Spatial | No |

## 3. Data Source Availability

| Source | Data type | Status | Downloaded? | Location |
|--------|-----------|--------|-------------|----------|
| IMD | Daily rainfall (mm/day) | Not downloaded | No | `data/raw/imd/` (.gitkeep only) |
| NASA POWER | ET, temperature, humidity, wind, solar, pressure (daily) | Not downloaded | No | `data/raw/nasa_power/` (.gitkeep only) |
| NBSS&LUP | Soil texture/depth/drainage class | Not downloaded | No | `data/raw/nbss_lup/` (.gitkeep only) |
| Bhuvan NRSC | Land use/land cover class | Not downloaded | No | `data/raw/bhuvan/` (.gitkeep only) |
| SRTM DEM | Elevation, slope, aspect | Not downloaded | No | `data/raw/srtm/` (.gitkeep only) |
| CGWB | Groundwater level (m below ground) | Not downloaded | No | `data/raw/cgwb/` (.gitkeep only) |
| India Water Portal | Administrative/watershed boundaries | Not downloaded | No | `data/raw/india_water_portal/` (.gitkeep only) |

## 4. Target Variable Derivation

All target variables are marked as `source="derived"` in the data specifications:

| Target | Source | Derivation method | Data required? |
|--------|--------|-------------------|----------------|
| Water yield (mm/day) | Derived | Not specified in code | Yes — rainfall + ET + catchment data |
| Runoff (mm/day) | Derived | SCS-CN method (see `water_balance.py`) | Yes — rainfall + CN |
| Recharge (mm/day) | Derived | Infiltration × recharge coefficient | Yes — rainfall + soil + recharge coefficient |
| Suitability class | Derived | Not specified in code | Yes — multi-criteria suitability assessment |

The target variables are NOT computed from any actual data — they are definitions only.

## 5. Data Split Methods

The `create_train_val_test_split()` function in `data_prep.py` supports three methods:

| Method | Implementation status | Models designated | Applied to real data? |
|--------|----------------------|-------------------|----------------------|
| Temporal | Implemented (`_temporal_split`) | AI-001, AI-002, AI-003, AI-004, AI-005, AI-006 | No |
| Spatial | **Not implemented** — raises `DataPrepError` | AI-007, AI-008, AI-009, AI-010 | No |
| Random | Implemented (`_random_split`) | All (fallback) | No |

**Spatial split is not implemented** — `_spatial_split()` raises `DataPrepError` because
spatial grouping information (e.g., watershed ID) is not available in the feature matrix.
This means AI-007, AI-008, AI-009, and AI-010 cannot use their designated spatial split
method on real data.

## 6. Data Leakage Prevention

Leakage prevention methods documented per model:

| Model | Leakage prevention methods | Implemented? |
|-------|---------------------------|--------------|
| AI-001, AI-002 | temporal_split_no_leakage, no_future_data_in_training | Partially (temporal split exists) |
| AI-003, AI-004, AI-005, AI-006 | temporal_split_no_leakage, no_spatial_leakage | Partially (temporal split exists) |
| AI-007, AI-008 | spatial_split_no_leakage, no_adjacent_pixels_in_train_test | No — spatial split not implemented |
| AI-009, AI-010 | spatial_split_no_leakage, no_adjacent_pixels_in_train_test | No — spatial split not implemented |

**Assessment:** Temporal leakage prevention is partially addressed (temporal split function
exists but is untested on real data). Spatial leakage prevention is NOT implemented — the
spatial split function raises an error, meaning models requiring spatial splits cannot be
trained with leakage protection.

## 7. Data Quality and Preprocessing

All feature definitions specify `missing_value_handling="identified_not_interpolated"` —
missing values are flagged, not filled. No preprocessing pipeline for AI training data has
been executed because no data exists.

Feature preprocessing requirements documented per model:
- Categorical encoding (soil type, land use class)
- Feature scaling (optional for tree-based models)
- Temporal alignment to common time axis (for time-series models)
- Sequence windowing (for LSTM/GRU)
- Raster stack alignment to common grid (for CNN)

None of these preprocessing steps have been applied to any data.

## 8. Summary

| Item | Status |
|------|--------|
| Genuine training data available | **None** — 0 of 7 sources downloaded |
| Models that can be trained with installed dependencies | **10 of 10** (all frameworks installed: tensorflow 2.16.2, keras 3.3.3, xgboost 2.1.4, scikit-learn) |
| Models blocked by missing frameworks | **0 of 10** |
| Models trained on real data | **0 of 10** |
| Temporal split implemented and tested | Yes — but not applied to real data |
| Spatial split implemented | **No** — raises DataPrepError |
| Data leakage prevention verified | **No** — no real data to test |
| Hyperparameters resolved (TD-008) | **No** — all unresolved |

## 9. What Is Required for AI Model Training

1. Download genuine data from at least the sources needed for one model category
2. Extract features into the knowledge graph or a DataFrame
3. Compute/derive target variables from the data
4. Install missing frameworks (TensorFlow, XGBoost) for blocked models — **DONE** (tensorflow 2.16.2, keras 3.3.3, xgboost 2.1.4 installed; no model blocked by framework)
5. Implement spatial split for AI-007, AI-008, AI-009, AI-010
6. Resolve hyperparameters through experimentation (TD-008)
7. Train and evaluate models on the real data
