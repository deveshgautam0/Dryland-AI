# Methodology — AI, Simulation, and Optimisation

**Project:** AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India  
**Date:** December 2026  
**Audience:** Researchers, developers, technical reviewers  
**Status:** Implementation complete for code structure; no real-data training or validation performed

---

## 1. Overview

This document describes the methodologies implemented in the Dryland AI project:
- AI model architectures (8 models across 4 categories)
- Hydrological simulation (SCS-CN runoff, check dams, farm ponds, etc.)
- Optimisation (Genetic Algorithm, Reinforcement Learning)
- Validation approaches

**Critical:** All AI models have been implemented as code but have **not** been trained on real observational data. All models have been verified to build, train on synthetic fixtures, produce finite predictions, and save/load identically with a fixed seed — but no accuracy claims are made for real-world performance.

---

## 2. AI Model Architecture

Eight AI models are implemented across four categories:

| ID | Model | Task | Framework | Status |
|----|-------|------|-----------|--------|
| AI-001 | LSTM | Water-yield prediction | TensorFlow | Synthetic only |
| AI-002 | GRU | Water-yield prediction | TensorFlow | Synthetic only |
| AI-003 | Random Forest | Runoff modelling | scikit-learn | Synthetic only |
| AI-004 | XGBoost | Runoff modelling | XGBoost | Synthetic only |
| AI-005 | Random Forest | Recharge modelling | scikit-learn | Synthetic only |
| AI-006 | XGBoost | Recharge modelling | XGBoost | Synthetic only |
| AI-007 | Genetic Algorithm | Structure siting | Custom (numpy) | Synthetic only |
| AI-008 | Reinforcement Learning | Structure siting | Custom (numpy) | Synthetic only |
| AI-009 | CNN | Suitability classification | TensorFlow | Synthetic only |
| AI-010 | Decision Tree | Suitability classification | scikit-learn | Synthetic only |

### 2.1 Model Architecture Pattern

All models follow a common pattern:

```python
class BaseAIModel:
    def __init__(self, model_id, random_seed=42):
        self.model_id = model_id
        self.random_seed = random_seed
        self.is_trained = False
        self._model = None
        self._scaler = None
        self._feature_names = None
        self._target_name = None

    def train(self, X, y, feature_names, target_name, ...):
        """Train the model on input data."""
        ...

    def predict(self, X):
        """Make predictions on input data."""
        ...

    def save(self, filepath):
        """Save the trained model to disk."""
        ...

    def load(self, filepath):
        """Load a trained model from disk."""
        ...

    def evaluate(self, X, y):
        """Evaluate model performance on test data."""
        ...
```

### 2.2 Seeds and Determinism

All models use fixed random seeds for reproducibility:
- Python `random.seed()`
- NumPy `np.random.seed()`
- TensorFlow `tf.random.set_seed()`
- TensorFlow `tf.config.experimental.enable_op_determinism()` (where applicable)

**Important:** Same seed produces identical output across runs. This is verified by test `test_sklearn_model_train_predict_finite_and_deterministic`.

### 2.3 Model Persistence

- **scikit-learn models:** Saved with `joblib.dump()` / `joblib.load()`
- **XGBoost models:** Saved with `xgboost.XGBRegressor.save_model()` / `load_model()`
- **TensorFlow/Keras models:** Saved with `model.save()` (Keras `.keras` format) / `keras.models.load_model()`

**Note:** Keras 3's `.keras` format requires `keras>=3.0,<3.4`. Keras 3.16 raises `ValueError: NoneType copy mode not allowed`. The project pins `keras>=3.0,<3.4`.

### 2.4 Model Metadata

Every trained model saves metadata including:
- Model ID and name
- Training timestamp
- Random seed
- Hyperparameters
- Training/validation/test metrics
- Data sources and checksums
- Training status (trained/untrained)

### 2.5 What Is NOT Implemented

- No model has been trained on real observational data
- No accuracy metrics are reported for real-world performance
- No hyperparameter optimisation has been performed (all hyperparameters are unresolved — see TD-008)
- No cross-validation on real data
- No feature importance analysis on real data

---

## 3. Hydrological Simulation

### 3.1 SCS-CN Runoff Method

The project implements the SCS-CN (Soil Conservation Service Curve Number) method from USDA NRCS TR-55 (1986):

**Equations:**

1. **Potential Retention (S):**
   ```
   S = (1000/CN - 10) × 25.4   [mm]
   ```
   where CN = Curve Number (1–99)

2. **Initial Abstraction (Ia):**
   ```
   Ia = 0.2 × S   [mm]
   ```

3. **Runoff (Q):**
   ```
   Q = (P - Ia)² / (P - Ia + S)   if P > Ia, else 0   [mm]
   ```
   where P = rainfall [mm]

**Hand-Worked Example (CN = 75, P = 50 mm):**
```
S  = (1000/75 - 10) × 25.4 = 84.667 mm
Ia = 0.2 × 84.667 = 16.933 mm
Q  = (50 - 16.933)² / (50 - 16.933 + 84.667)
   = 1093.41 / 117.733
   = 9.29 mm
```

This analytical baseline is verified in `tests/validation/test_water_balance.py::test_regression_scs_cn_cn75`.

**CN Values by Soil Group and Land Use:**

| Soil Group | Agricultural (Fair) | Built-up | Forest (Good) |
|------------|---------------------|----------|---------------|
| A | 62 | — | 30 |
| B | 71 | — | — |
| C | 78 | — | — |
| D | 81 | 92 | — |

*Note: These values are assumed typical values from USDA TR-55 Table 2-2, not locally measured.*

### 3.2 Check Dam Storage

```
Storage Capacity = Catchment Area × Dam Height × Trap Efficiency
```

- **Units:** m² × m × dimensionless = m³
- **Trap Efficiency:** Fraction of runoff captured (0–1)
- **Example:** 10,000 m² × 3.0 m × 0.6 = 18,000 m³

### 3.3 Farm Pond Storage

Same formula as check dam with different default parameters.

### 3.4 Soil-Water Bucket Model

The soil water balance follows:
```
Infiltration = Rainfall - Runoff
Soil Moisture = Previous Storage + Infiltration - Evapotranspiration - Percolation
Percolation = Infiltration × Percolation Coefficient
Recharge = Percolation × Recharge Coefficient
```

### 3.5 Water-Balance Closure

All simulations enforce water-balance closure:
```
P = Runoff + ET + ΔS + Infiltration
```
where P = rainfall, ET = evapotranspiration, ΔS = change in storage.

Validation checks ensure mass conservation within a stated tolerance (default: 1.0 mm).

---

## 4. Optimisation

### 4.1 Genetic Algorithm (GA)

The GA optimiser searches for optimal structure placement given:
- Decision variables: Number of check dams, farm ponds, check dam height
- Objective: Maximise groundwater recharge
- Constraints: Budget limit, structure capacity, site constraints

**Algorithm:**
1. Initialise population of random solutions
2. Evaluate fitness (recharge - cost penalty)
3. Select parents (tournament selection)
4. Apply crossover and mutation
5. Evaluate offspring
6. Select next generation (elitism)
7. Repeat for N generations

**Hyperparameters (unresolved):**
- Population size: Default 30
- Generations: Default 50
- Crossover rate: Default 0.7
- Mutation rate: Default 0.1
- Elitism count: Default 2

### 4.2 Reinforcement Learning (RL)

The RL optimiser uses Q-learning to learn structure placement policies:
- **State space:** Current storage, rainfall, soil moisture
- **Action space:** Structure type, location, size
- **Reward function:** Recharge minus cost penalty
- **Hyperparameters:** Unresolved (see TD-008)

---

## 5. Validation

### 5.1 Water-Balance Validation

The `SimulationValidator` class checks:
- Runoff ≤ Rainfall (mass conservation)
- Runoff ≥ 0 (no negative runoff)
- Storage ≤ Capacity (capacity constraint)
- Water-balance closure within tolerance

### 5.2 Analytical Baselines

| Baseline | Expected Value | Tolerance | Source |
|----------|---------------|-----------|--------|
| SCS-CN CN=75, P=50mm | Q = 9.29 mm | abs=0.01 | USDA NRCS TR-55 (1986) |
| Rainfall series sum | 95.0 mm | exact | Synthetic fixture |
| Runoff total | 1.81 mm | abs=0.01 | Hand-worked SCS-CN |
| Storage total | 10.84 m³ | abs=0.01 | Hand-worked (runoff × trap efficiency) |

### 5.3 What Is NOT Validated

- No model has been evaluated against real observations
- No cross-validation across dryland regions
- No field measurements for comparison
- No accuracy metrics for real-world performance

---

## 6. Optimisation Methods

### 6.1 Genetic Algorithm

The GA optimiser searches the structure siting space:
- **Decision Variables:** Number of check dams, farm ponds, check dam height
- **Objective:** Maximise recharge - cost penalty
- **Constraints:** Budget limit, structure capacity, site constraints
- **Encoding:** Integer genes for counts, continuous for height
- **Selection:** Tournament selection
- **Crossover:** Single-point crossover
- **Mutation:** Gaussian mutation

### 6.2 Reinforcement Learning

The RL optimiser uses Q-learning:
- **State:** Current storage, rainfall, soil moisture
- **Action:** Structure type, location, size
- **Reward:** Recharge minus cost penalty
- **Algorithm:** Q-learning with fixed seed

---

## 7. Data Flow

```
Raw Data (data/raw/)
    ↓
Preprocessing (src/preprocessing/)
    ↓
Processed Data (data/processed/)
    ↓
Simulation (src/simulation/)
    ↓
Simulation Output (data/generated/)
    ↓
Visualization (src/visualization/)
    ↓
Maps and Charts
    ↓
Dashboard (src/dashboard/)
    ↓
User Interface (http://localhost:8501)
    ↓
Report Generation (src/reporting/)
    ↓
Reports (PDF, CSV, GeoJSON, GeoTIFF, RDF)
```

---

## 8. Data Quality Rules

1. **No fabricated data** — All data must come from verified sources with provenance records
2. **No synthetic data in production** — Synthetic data is used only in test fixtures
3. **Checksum validation** — All downloaded files must match their provenance checksums
4. **CRS documentation** — All spatial outputs must record their CRS
5. **Missing data documentation** — Missing values must be documented, not silently imputed
6. **No unvalidated claims** — No accuracy claims without real-data validation

---

## 9. References

1. USDA NRCS. (1986). *Urban Hydrology for Small Watersheds, TR-55, Chapter 2.*
2. Horton, R.E. (1933). "The role of infiltration in the hydrologic cycle." Transactions of the AGU, 14, 446-460.
3. Chow, V.T., Maidment, D.R., Mays, L.W. (1988). *Applied Hydrology.* McGraw-Hill.
4. MSc Thesis proposal 6.pdf — Authoritative project specification
5. `docs/technical_decisions.md` — Unresolved technical decisions
6. `docs/requirements_matrix.md` — Requirements traceability matrix

---

## 7. Limitations

1. **No real-data training:** All AI models trained on synthetic fixtures only
2. **No accuracy claims:** No model accuracy metrics for real-world performance
3. **Limited geographic scope:** All data is for Himachal Pradesh (not a dryland region)
4. **Missing SRTM and NBSS&LUP data:** Preprocessing pipeline cannot run
5. **No field validation:** No comparison against real observations