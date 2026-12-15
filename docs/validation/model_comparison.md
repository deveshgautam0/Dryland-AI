# Model Comparison — AI Model Comparative Evaluation

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-15
Environment: Python 3.11.15 (venv `.venv/`)

## 1. Statement on Comparative Evaluation

**No comparative model evaluation has been performed on real data.** No genuine training data
exists for any of the 7 data sources. No AI model has been trained on real observations.

The existing test suite (`tests/test_ai_models.py`) trains models on small synthetic numpy
arrays to verify code correctness. These synthetic training runs produce metrics (R², accuracy,
best fitness, etc.) that are **code-correctness results only** — they reflect the synthetic
data's structure, not real-world predictive performance. They MUST NOT be used for model
comparison or selection.

## 2. Model Comparison — What Can and Cannot Be Compared

### Algorithms that share the same task category

| Category | Models | Comparable? | Basis for comparison | Real-data comparison? |
|----------|--------|-------------|----------------------|----------------------|
| Water yield prediction | AI-001 (LSTM), AI-002 (GRU) | No | Both blocked (TensorFlow not installed); no training data | No |
| Runoff modelling | AI-003 (RF), AI-004 (XGBoost) | Partially | AI-003 trainable (sklearn); AI-004 blocked (XGB not installed) | No |
| Recharge modelling | AI-005 (RF), AI-005 (XGBoost) | Partially | AI-005 trainable (sklearn); AI-006 blocked (XGB not installed) | No |
| Optimal structure siting | AI-007 (GA), AI-008 (RL) | Yes (code level) | Both trainable from scratch; different optimisation paradigms | No |
| Suitability classification | AI-009 (CNN), AI-010 (DT) | Partially | AI-010 trainable (sklearn); AI-009 blocked (TF not installed) | No |

### Cross-category comparison

Not meaningful — different tasks (regression vs classification vs optimisation) require
different metrics. Regression metrics (RMSE, MAE, R²) cannot be compared with classification
metrics (accuracy, precision, recall, F1) or optimisation metrics (best fitness).

## 3. Trainable Models Available for Code-Level Comparison

Five models can be trained with installed dependencies:

| Model | Task | Framework | Metrics available |
|-------|------|-----------|-------------------|
| AI-003 | Runoff regression | scikit-learn | MSE, RMSE, MAE, R² |
| AI-005 | Recharge regression | scikit-learn | MSE, RMSE, MAE, R² |
| AI-007 | Structure siting optimisation | Custom (numpy) | Best fitness, convergence generations |
| AI-008 | Structure siting optimisation | Custom (numpy) | Mean episode reward, Q-table size |
| AI-010 | Suitability classification | scikit-learn | Accuracy, precision, recall, F1 |

These models can be compared **only on synthetic data** for code-correctness purposes.
Such comparisons tell us nothing about real-world performance.

## 4. Baselines

No baseline methods are implemented. The project requirements do not specify baseline
models (e.g., persistence, climatology, linear regression) for comparison. Without baselines
and without real data, no comparative evaluation against baselines is possible.

## 5. Performance Across Geographic or Temporal Conditions

Not possible — no real data exists for any geographic region or temporal period. All models
are untrained on real data.

## 6. Overfitting and Underfitting Analysis

Not possible — no models have been trained on real data. The synthetic training runs in the
test suite use small synthetic datasets (50-100 samples) and are not evaluated for
overfitting/underfitting.

## 7. Model Stability

Not possible — no models have been trained on real data. Model stability across
geographic or temporal conditions cannot be assessed.

## 8. Computational Requirements

| Model | Framework | Training compute | Inference compute | Notes |
|-------|-----------|-----------------|-------------------|-------|
| AI-003 (RF) | scikit-learn | Low (n_estimators=100 trees) | Low | n_jobs=-1 uses all cores |
| AI-005 (RF) | scikit-learn | Low (n_estimators=100 trees) | Low | n_jobs=-1 uses all cores |
| AI-007 (GA) | Custom numpy | Low-Medium (pop=50, gen=100) | Low | 5000 fitness evaluations per run |
| AI-008 (RL) | Custom numpy | Low-Medium (1000 episodes × 100 steps) | Low | Q-table lookup is O(1) |
| AI-010 (DT) | scikit-learn | Low (single tree) | Low | Fast inference |

AI-001, AI-002, AI-004, AI-006, AI-009 computational requirements cannot be assessed
because TensorFlow/XGBoost are not installed.

## 9. Summary of Comparative Evaluation Status

| Comparison type | Possible? | Reason |
|-----------------|-----------|--------|
| RF vs XGBoost (runoff) | No | XGBoost not installed; no real data |
| RF vs XGBoost (recharge) | No | XGBoost not installed; no real data |
| GA vs RL (structure siting) | Code-level only | Both trainable from scratch; no real data; different objectives |
| CNN vs Decision Tree (suitability) | No | TensorFlow not installed; no real data |
| All models vs baselines | No | No baselines implemented; no real data |
| Performance across conditions | No | No real data for any region or period |

## 10. What Is Required for Meaningful Comparison

1. **Genuine training data** must be downloaded for at least one study area
2. **Missing frameworks** (TensorFlow, XGBoost) must be installed
3. **Hyperparameters** must be resolved through experimentation (TD-008)
4. **Baseline methods** must be implemented (e.g., persistence, climatology)
5. **Spatial split** must be implemented for AI-007, AI-008, AI-009, AI-010
