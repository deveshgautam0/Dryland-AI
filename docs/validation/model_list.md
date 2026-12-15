# Model List — Training Status and Evaluation

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-15
Study Area: Shimla, Himachal Pradesh
Analysis Period: 2021-2022

## Summary

| ID | Algorithm | Category | Framework | Trainable? | Trained on real data? | Training samples | Split method | Hyperparameters source | Held-out metrics | Baseline metrics | Limitations |
|----|-----------|----------|-----------|------------|----------------------|------------------|--------------|----------------------|------------------|------------------|-------------|
| AI-001 | LSTM | Water yield prediction | TensorFlow | No | No | — | — | TD-008 unresolved | — | — | TensorFlow not installed; no training data |
| AI-002 | GRU | Water yield prediction | TensorFlow | No | No | — | — | TD-008 unresolved | — | — | TensorFlow not installed; no training data |
| AI-003 | Random Forest | Runoff modelling | scikit-learn | Yes | No | 50 (synthetic proxy) | Temporal | TD-008 unresolved | MSE, RMSE, MAE, R² (synthetic) | Not computed | No real training data; hyperparameters unresolved |
| AI-004 | XGBoost | Runoff modelling | XGBoost | No | No | — | — | TD-008 unresolved | — | — | XGBoost not installed; no training data |
| AI-005 | Random Forest | Recharge modelling | scikit-learn | Yes | No | 50 (synthetic proxy) | Temporal | TD-008 unresolved | MSE, RMSE, MAE, R² (synthetic) | Not computed | No real training data; hyperparameters unresolved |
| AI-006 | XGBoost | Recharge modelling | XGBoost | No | No | — | — | TD-008 unresolved | — | — | XGBoost not installed; no training data |
| AI-007 | Genetic Algorithm | Optimal structure siting | Custom (numpy) | Yes | No | 5000 fitness evals (synthetic) | — | TD-008 unresolved | Best fitness (synthetic) | Not computed | No real suitability data; fitness function is proxy |
| AI-008 | Reinforcement Learning | Optimal structure siting | Custom (numpy) | Yes | No | 1000 episodes (synthetic) | — | TD-008 unresolved | Mean episode reward (synthetic) | Not computed | No real environment/reward function |
| AI-009 | CNN | Suitability classification | TensorFlow | No | No | — | — | TD-008 unresolved | — | — | TensorFlow not installed; no training data |
| AI-010 | Decision Tree | Suitability classification | scikit-learn | Yes | No | 100 (synthetic proxy) | Temporal | TD-008 unresolved | Accuracy, precision, recall, F1 (synthetic) | Not computed | No real training data; hyperparameters unresolved |

## Models That Have Been Trained

**Zero models have been trained on real data.**

Five models have been trained on **synthetic proxy data** for code-correctness verification only:
- AI-003 (Random Forest runoff) — trained on synthetic numpy arrays
- AI-005 (Random Forest recharge) — trained on synthetic numpy arrays
- AI-007 (Genetic Algorithm) — trained on synthetic variable bounds
- AI-008 (Reinforcement Learning) — trained on synthetic episodes
- AI-010 (Decision Tree) — trained on synthetic numpy arrays

These training runs verify that the code executes without errors. They do NOT constitute model training or validation on real data.

## Models Blocked by Missing Frameworks

| Model | Framework | Blocker |
|-------|-----------|---------|
| AI-001 (LSTM) | TensorFlow | `ModuleNotFoundError: No module named 'tensorflow'` |
| AI-002 (GRU) | TensorFlow | `ModuleNotFoundError: No module named 'tensorflow'` |
| AI-004 (XGBoost) | XGBoost | `ModuleNotFoundError: No module named 'xgboost'` |
| AI-006 (XGBoost) | XGBoost | `ModuleNotFoundError: No module named 'xgboost'` |
| AI-009 (CNN) | TensorFlow | `ModuleNotFoundError: No module named 'tensorflow'` |

## Optional Frameworks Installation

`python -m pip install -r requirements-optional.txt` was checked. TensorFlow and XGBoost are not installable in this environment without additional configuration. They remain blocked.

## Data Splits

| Model Category | Split Method | Implemented? | Applied to Real Data? |
|---------------|-------------|--------------|----------------------|
| AI-001, AI-002 (LSTM, GRU) | Temporal | Yes | No |
| AI-003, AI-004, AI-005, AI-006 (RF, XGB) | Temporal | Yes | No |
| AI-007, AI-008 (GA, RL) | Spatial | **No** — raises `DataPrepError` | No |
| AI-009, AI-010 (CNN, DT) | Spatial | **No** — raises `DataPrepError` | No |

**Spatial split is not implemented** — `_spatial_split()` in `src/models/data_prep.py` raises `DataPrepError` because spatial grouping information (watershed ID) is not available.

## Data Leakage Prevention

| Method | Status |
|--------|--------|
| Temporal split (no future data in training) | Implemented, not tested on real data |
| Spatial split (no adjacent pixels in train/test) | **Not implemented** |
| Train/validation/test separation | Implemented for trainable models |

## Hyperparameters (TD-008 — Unresolved)

All model hyperparameters are unresolved per TD-008:
- **LSTM/GRU/CNN**: layers, units, sequence_length, loss_function, optimizer, learning_rate, epochs, batch_size
- **Random Forest/XGBoost**: n_estimators, max_depth, max_features, min_samples_split, min_samples_leaf, subsample, colsample_bytree
- **GA**: population_size, generations, crossover_rate, mutation_rate, elitism_count, fitness_function
- **RL**: state_space, action_space, learning_rate, discount_factor, exploration_rate, reward_function
- **Decision Tree**: criterion, splitter

These cannot be resolved without genuine training data and experimentation.
