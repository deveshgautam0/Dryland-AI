# AI Model Evaluation and Performance Validation

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-15
Environment: Python 3.11.15 (venv `.venv/`)

## 1. Statement on Field Validation

**No field validation was performed.** No genuine data exists for any of the 7 data sources
(IMD, NASA POWER, NBSS&LUP, Bhuvan NRSC, SRTM DEM, CGWB, India Water Portal). All
`data/raw/*` and `data/processed/*` directories contain only `.gitkeep`.

**No AI model has been trained on real data.** All models are untrained. The existing
test suite (`tests/test_ai_models.py`) trains models on small synthetic numpy arrays
solely to verify code correctness — these are NOT performance evaluations and MUST NOT
be presented as real-world model performance.

## 2. Required AI Algorithms (from requirements matrix)

The original MSc research proposal specifies 10 AI techniques (AI-001 to AI-010):

| ID | Algorithm | Category | Framework | Trainable? | Trained on real data? |
|----|-----------|----------|-----------|------------|-----------------------|
| AI-001 | LSTM | Water yield prediction | TensorFlow | Yes (TF installed) | No — synthetic only |
| AI-002 | GRU | Water yield prediction | TensorFlow | Yes (TF installed) | No — synthetic only |
| AI-003 | Random Forest | Runoff modelling | scikit-learn | Yes | No — synthetic only |
| AI-004 | XGBoost | Runoff modelling | XGBoost | Yes (XGB installed) | No — synthetic only |
| AI-005 | Random Forest | Recharge modelling | scikit-learn | Yes | No — synthetic only |
| AI-006 | XGBoost | Recharge modelling | XGBoost | Yes (XGB installed) | No — synthetic only |
| AI-007 | Genetic Algorithm | Optimal structure siting | Custom (from scratch) | Yes | No — synthetic only |
| AI-008 | Reinforcement Learning | Optimal structure siting | Custom (from scratch) | Yes | No — synthetic only |
| AI-009 | CNN | Suitability classification | TensorFlow | Yes (TF installed) | No — synthetic only |
| AI-010 | Decision Tree | Suitability classification | scikit-learn | Yes | No — synthetic only |

## 3. Model-by-Model Evaluation Status

### AI-001 — LSTM (Water yield prediction)

| Field | Value |
|-------|-------|
| **Algorithm** | Long Short-Term Memory recurrent neural network |
| **Purpose** | Predict daily water yield from rainfall and evapotranspiration time series |
| **Input variables** | Rainfall (mm/day), Evapotranspiration (mm/day), time series |
| **Target variable** | Water yield (mm) |
| **Dataset** | None available — no genuine IMD/NASA POWER data downloaded |
| **Training configuration** | TensorFlow installed (2.16.2, keras 3.3.3); hyperparameters unresolved (TD-008) |
| **Evaluation method** | RMSE, MAE, R², NSE (per architecture spec) — cannot be computed on real data |
| **Results** | None — model untrained on real data. Code correctness verified on synthetic numpy arrays. |
| **Limitations** | No time-series training data; no sequence windowing applied to real data |
| **Training status** | Implementation ready — trains on synthetic data, NOT trained on real data |

### AI-002 — GRU (Water yield prediction)

| Field | Value |
|-------|-------|
| **Algorithm** | Gated Recurrent Unit recurrent neural network |
| **Purpose** | Predict daily water yield from rainfall and evapotranspiration time series |
| **Input variables** | Rainfall (mm/day), Evapotranspiration (mm/day), time series |
| **Target variable** | Water yield (mm) |
| **Dataset** | None available |
| **Training configuration** | TensorFlow installed (2.16.2, keras 3.3.3); hyperparameters unresolved (TD-008) |
| **Evaluation method** | RMSE, MAE, R², NSE — cannot be computed on real data |
| **Results** | None — model untrained on real data. Code correctness verified on synthetic numpy arrays. |
| **Limitations** | TensorFlow installed; no time-series training data |
| **Training status** | Implementation ready — trains on synthetic data, NOT trained on real data |

### AI-003 — Random Forest (Runoff modelling)

| Field | Value |
|-------|-------|
| **Algorithm** | Random Forest regressor (scikit-learn) |
| **Purpose** | Predict daily runoff from soil, slope, and rainfall features |
| **Input variables** | Soil texture/depth/drainage class, Slope, Aspect, Elevation, Rainfall |
| **Target variable** | Runoff (mm/day) |
| **Dataset** | None available — no genuine IMD/NBSS&LUP/SRTM data downloaded |
| **Training configuration** | n_estimators=100, max_depth=None, max_features=None, min_samples_split=2, min_samples_leaf=1, random_seed=42 |
| **Evaluation method** | MSE, RMSE, MAE, R² — cannot be computed on real data |
| **Results** | None — model untrained on real data. Code correctness verified on synthetic numpy arrays in `tests/test_ai_models.py`. |
| **Limitations** | No genuine training data; temporal split not applied to real data; hyperparameters unresolved (TD-008) |
| **Training status** | UNTRAINED — implementation ready, no data |

### AI-004 — XGBoost (Runoff modelling)

| Field | Value |
|-------|-------|
| **Algorithm** | XGBoost regressor |
| **Purpose** | Predict daily runoff from soil, slope, and rainfall features |
| **Input variables** | Soil texture/depth/drainage class, Slope, Aspect, Elevation, Rainfall |
| **Target variable** | Runoff (mm/day) |
| **Dataset** | None available |
| **Training configuration** | XGBoost installed (2.1.4); hyperparameters unresolved (TD-008) |
| **Evaluation method** | RMSE, MAE, R² — cannot be computed on real data |
| **Results** | None — model untrained on real data. Code correctness verified on synthetic numpy arrays. |
| **Limitations** | XGBoost installed; no genuine training data |
| **Training status** | Implementation ready — trains on synthetic data, NOT trained on real data |

### AI-005 — Random Forest (Recharge modelling)

| Field | Value |
|-------|-------|
| **Algorithm** | Random Forest regressor (scikit-learn) |
| **Purpose** | Predict daily groundwater recharge from soil, slope, and rainfall features |
| **Input variables** | Soil texture/depth/drainage class, Slope, Aspect, Elevation, Rainfall |
| **Target variable** | Recharge (mm/day) |
| **Dataset** | None available |
| **Training configuration** | n_estimators=100, max_depth=None, max_features=None, min_samples_split=2, min_samples_leaf=1, random_seed=42 |
| **Evaluation method** | MSE, RMSE, MAE, R² — cannot be computed on real data |
| **Results** | None — model untrained on real data |
| **Limitations** | No genuine training data; temporal split not applied to real data; hyperparameters unresolved (TD-008) |
| **Training status** | UNTRAINED — implementation ready, no data |

### AI-006 — XGBoost (Recharge modelling)

| Field | Value |
|-------|-------|
| **Algorithm** | XGBoost regressor |
| **Purpose** | Predict daily groundwater recharge from soil, slope, and rainfall features |
| **Input variables** | Soil texture/depth/drainage class, Slope, Aspect, Elevation, Rainfall |
| **Target variable** | Recharge (mm/day) |
| **Dataset** | None available |
| **Training configuration** | XGBoost installed (2.1.4); hyperparameters unresolved (TD-008) |
| **Evaluation method** | RMSE, MAE, R² — cannot be computed on real data |
| **Results** | None — model untrained on real data. Code correctness verified on synthetic numpy arrays. |
| **Limitations** | XGBoost installed; no genuine training data |
| **Training status** | Implementation ready — trains on synthetic data, NOT trained on real data |

### AI-007 — Genetic Algorithm (Optimal structure siting)

| Field | Value |
|-------|-------|
| **Algorithm** | Genetic Algorithm (from scratch, numpy only) |
| **Purpose** | Optimise water-harvesting structure placement and sizing to maximise recharge while minimising cost |
| **Input variables** | Suitability layers, structure constraints (budget, spacing) |
| **Target variable** | Siting recommendations (n_check_dams, n_farm_ponds, check_dam_height_m, farm_pond_area_m2, farm_pond_depth_m) |
| **Dataset** | None available — no genuine suitability/constraint data |
| **Training configuration** | population_size=50, generations=100, crossover_rate=0.7, mutation_rate=0.1, elitism_count=2, random_seed=42 |
| **Evaluation method** | Best fitness, convergence generations — cannot be validated on real data |
| **Results** | None — model untrained on real data. Code correctness verified on synthetic bounds in `tests/test_ai_models.py`. |
| **Limitations** | Default fitness function is a proxy (not site-specific); no genuine suitability layers; no budget constraint data |
| **Training status** | UNTRAINED — implementation ready, no data |

### AI-008 — Reinforcement Learning (Optimal structure siting)

| Field | Value |
|-------|-------|
| **Algorithm** | Q-learning (from scratch, numpy only) |
| **Purpose** | Learn a policy for placing water-harvesting structures to maximise cumulative reward |
| **Input variables** | Rainfall, soil group, slope, land use, groundwater depth, budget remaining (state space) |
| **Target variable** | Siting policy (place_check_dam / place_farm_pond / do_nothing) |
| **Dataset** | None available |
| **Training configuration** | learning_rate=0.1, discount_factor=0.95, exploration_rate=0.1, n_episodes=1000, random_seed=42 |
| **Evaluation method** | Mean episode reward, final episode reward, Q-table size — cannot be validated on real data |
| **Results** | None — model untrained on real data |
| **Limitations** | Default reward function is a proxy; default environment is synthetic; no genuine state/reward data |
| **Training status** | UNTRAINED — implementation ready, no data |

### AI-009 — CNN (Suitability classification)

| Field | Value |
|-------|-------|
| **Algorithm** | Convolutional Neural Network over raster layers |
| **Purpose** | Classify suitability for water harvesting structures from raster stack |
| **Input variables** | Raster stack (soil, slope, land use, elevation, groundwater) |
| **Target variable** | Suitability class |
| **Dataset** | None available |
| **Training configuration** | TensorFlow installed (2.16.2, keras 3.3.3); hyperparameters unresolved (TD-008) |
| **Evaluation method** | Accuracy, precision, recall, F1 — cannot be computed on real data |
| **Results** | None — model untrained on real data. Code correctness verified on synthetic numpy arrays. |
| **Limitations** | TensorFlow installed; no genuine raster stack data; no class labels |
| **Training status** | Implementation ready — trains on synthetic data, NOT trained on real data |

### AI-010 — Decision Tree (Suitability classification)

| Field | Value |
|-------|-------|
| **Algorithm** | Decision Tree classifier (scikit-learn) |
| **Purpose** | Classify suitability for water harvesting structures from tabular features |
| **Input variables** | Soil texture/depth/drainage class, Slope, Aspect, Elevation, Groundwater level, Land use class |
| **Target variable** | Suitability class (categorical) |
| **Dataset** | None available — no genuine NBSS&LUP/SRTM/CGWB/Bhuvan data downloaded |
| **Training configuration** | max_depth=None, min_samples_split=2, min_samples_leaf=1, criterion=gini, splitter=best, random_seed=42 |
| **Evaluation method** | Accuracy, precision, recall, F1 — cannot be computed on real data |
| **Results** | None — model untrained on real data. Code correctness verified on synthetic numpy arrays in `tests/test_ai_models.py`. |
| **Limitations** | No genuine training data; spatial split not applied to real data; hyperparameters unresolved (TD-008) |
| **Training status** | UNTRAINED — implementation ready, no data |

## 4. Models That Have Been Trained

**None.** No AI model has been trained on real data.

The following models have been trained **only on synthetic numpy arrays** in the existing test suite (`tests/test_ai_models.py`) for code-correctness verification:
- AI-001 (LSTM) — trained on synthetic time-series data (code-correctness only)
- AI-002 (GRU) — trained on synthetic time-series data (code-correctness only)
- AI-003 (Random Forest runoff) — trained on synthetic linear regression data
- AI-004 (XGBoost runoff) — trained on synthetic linear regression data
- AI-005 (Random Forest recharge) — trained on synthetic linear regression data
- AI-006 (XGBoost recharge) — trained on synthetic linear regression data
- AI-007 (Genetic Algorithm) — trained on synthetic variable bounds
- AI-008 (Reinforcement Learning) — trained on synthetic episodes
- AI-009 (CNN) — trained on synthetic raster data (code-correctness only)
- AI-010 (Decision Tree suitability) — trained on synthetic classification data

These synthetic training runs are **code-correctness tests only** and MUST NOT be presented as model performance evaluations.

## 5. Models Blocked by Missing Frameworks

**None.** All required frameworks are installed (tensorflow 2.16.2, keras 3.3.3, xgboost 2.1.4, scikit-learn). All 10 models can be trained on synthetic data. No model is blocked by a missing framework.

**No model has been trained on real data.** There is no genuine training data in `data/raw/` or `data/processed/` (both contain only `.gitkeep`).

The data preparation module (`src/models/data_prep.py`) defines three split methods:

| Split method | Used by models | Implemented? | Applied to real data? |
|--------------|---------------|--------------|----------------------|
| Temporal | AI-001, AI-002, AI-003, AI-004, AI-005, AI-006 | Yes (`_temporal_split`) | No — no real data |
| Spatial | AI-007, AI-008, AI-009, AI-010 | **No** — raises `DataPrepError` (requires spatial grouping info) | No — no real data |
| Random | All (fallback) | Yes (`_random_split`) | No — no real data |

**Spatial split is not implemented** — `_spatial_split()` raises `DataPrepError` because spatial grouping information (e.g., watershed ID) is not available. This means AI-007, AI-008, AI-009, and AI-010 cannot use their designated spatial split method.

**Temporal/data leakage:** No temporal leakage can occur because no temporal data exists. The temporal split function assumes data is sorted by time and splits chronologically, which is appropriate for time-series data but has not been exercised on real data.

## 7. Unresolved Issues (TD-008)

All model hyperparameters are unresolved per TD-008:
- LSTM/GRU/CNN: layers, units, sequence_length, loss_function, optimizer, learning_rate, epochs, batch_size
- Random Forest/XGBoost: n_estimators, max_depth, max_features, min_samples_split, min_samples_leaf, subsample, colsample_bytree
- GA: population_size, generations, crossover_rate, mutation_rate, elitism_count, fitness_function
- RL: state_space, action_space, learning_rate, discount_factor, exploration_rate, reward_function
- Decision Tree: criterion, splitter

These cannot be resolved without genuine training data and experimentation.
