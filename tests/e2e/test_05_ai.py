"""Stage 5 — AI model execution end-to-end tests.

Real signatures (copied from source):
- create_model(model_id, random_seed=42, **kwargs) -> BaseAIModel
- SklearnRegressionModel (AI-003, AI-005): train(X, y, feature_names,
  target_name, ...) -> TrainingMetadata; predict(X) -> ModelResult
- SklearnClassificationModel (AI-010): train(...) / predict(X) -> ModelResult
- GeneticAlgorithmOptimiser (AI-007): train(variable_bounds, variable_types,
  ...) -> TrainingMetadata; predict() -> ModelResult (predictions=dict)
- ReinforcementLearningOptimiser (AI-008): train(...) / predict(state=None)
  -> ModelResult (predictions=dict)
- TensorFlowModelBase (AI-001, AI-002, AI-009): train/predict on synthetic data
- XGBoostModelBase (AI-004, AI-006): train/predict on synthetic data
- get_model_config(model_id) -> ModelSpecification
- get_available_models() -> dict

pytest.importorskip used where frameworks are optional. All data is SYNTHETIC
test fixtures — proves code runs only; NOT trained or validated on real data.
"""

import numpy as np
import pytest

from src.models.model_implementations import (
    create_model,
    get_available_models,
)
from src.models.ai_architecture import get_model_config

pytestmark = pytest.mark.e2e

# TensorFlow and XGBoost are installed; all models train and predict on
# synthetic data. No optional import guard is needed here.


def test_create_model_returns_correct_type():
    model = create_model("AI-003", random_seed=42)
    from src.models.model_implementations import SklearnRegressionModel
    assert isinstance(model, SklearnRegressionModel)
    assert model.model_id == "AI-003"
    assert not model.is_trained


def test_get_model_config():
    spec = get_model_config("AI-003")
    assert spec.id == "AI-003"
    assert spec.name == "Random Forest"
    assert spec.framework.value == "scikit-learn"
    assert spec.inputs == ["soil", "slope", "rainfall"]
    assert spec.outputs == ["runoff"]


def test_random_forest_regressor_train_predict_finite_shaped():
    """AI-003: train then predict on synthetic data; outputs finite, right shape."""
    model = create_model("AI-003", random_seed=42)
    X = np.array([
        [10.0, 2.0, 78.0, 5.0],
        [20.0, 3.0, 78.0, 5.0],
        [5.0, 1.0, 78.0, 5.0],
        [30.0, 4.0, 78.0, 5.0],
        [15.0, 2.5, 78.0, 5.0],
        [25.0, 3.5, 78.0, 5.0],
        [8.0, 1.5, 78.0, 5.0],
        [12.0, 2.0, 78.0, 5.0],
    ])
    y = np.array([2.0, 4.0, 1.0, 5.0, 3.0, 4.5, 1.5, 2.5])
    meta = model.train(
        X=X, y=y,
        feature_names=["rainfall_mm", "et_mm", "soil_cn", "slope_percent"],
        target_name="runoff",
    )
    assert model.is_trained
    assert meta.training_status.value == "trained"
    result = model.predict(X)
    assert result.is_trained is True
    preds = np.asarray(result.predictions, dtype=float)
    assert preds.shape == (8,)
    assert np.all(np.isfinite(preds))
    assert result.metrics == {} or all(np.isfinite(v) for v in result.metrics.values())


def test_random_forest_recharge_train_predict():
    """AI-005: recharge Random Forest runs with fixed seed."""
    model = create_model("AI-005", random_seed=42)
    X = np.array([
        [10.0, 2.0, 78.0, 5.0],
        [20.0, 3.0, 78.0, 5.0],
        [5.0, 1.0, 78.0, 5.0],
        [30.0, 4.0, 78.0, 5.0],
    ])
    y = np.array([1.0, 2.0, 0.5, 3.0])
    model.train(
        X=X, y=y,
        feature_names=["rainfall_mm", "et_mm", "soil_cn", "slope_percent"],
        target_name="recharge",
    )
    result = model.predict(X)
    preds = np.asarray(result.predictions, dtype=float)
    assert preds.shape == (4,)
    assert np.all(np.isfinite(preds))


def test_decision_tree_classifier_train_predict():
    """AI-010: suitability Decision Tree train/predict with fixed seed."""
    model = create_model("AI-010", random_seed=42)
    X = np.array([
        [10.0, 78.0, 5.0, 1.0, 20.0],
        [30.0, 78.0, 5.0, 2.0, 15.0],
        [5.0, 62.0, 2.0, 3.0, 10.0],
        [25.0, 81.0, 5.0, 1.0, 25.0],
    ])
    y = ["suitable", "suitable", "not_suitable", "suitable"]
    model.train(
        X=X, y=y,
        feature_names=["rainfall_mm", "soil_cn", "slope_percent", "land_use_code", "groundwater_depth_m"],
        target_name="suitability_class",
    )
    assert model.is_trained
    result = model.predict(X)
    preds = list(result.predictions)
    assert len(preds) == 4
    assert all(p in ("suitable", "not_suitable") for p in preds)


def test_genetic_algorithm_train_predict():
    """AI-007: GA train with fixed seed returns a bounded best solution."""
    model = create_model("AI-007", random_seed=42,
                         population_size=12, generations=6)
    variable_bounds = [(0, 5), (0, 5), (1.0, 4.0), (100.0, 1000.0), (1.0, 5.0)]
    variable_types = ["integer", "integer", "continuous", "continuous", "continuous"]
    meta = model.train(
        variable_bounds=variable_bounds,
        variable_types=variable_types,
    )
    assert model.is_trained
    result = model.predict()
    sol = result.predictions
    assert isinstance(sol, dict)
    assert set(sol.keys()) == {
        "n_check_dams", "n_farm_ponds", "check_dam_height_m",
        "farm_pond_area_m2", "farm_pond_depth_m",
    }
    assert 0 <= sol["n_check_dams"] <= 5
    assert 0 <= sol["n_farm_ponds"] <= 5
    assert 1.0 <= sol["check_dam_height_m"] <= 4.0
    assert np.isfinite(result.metrics["best_fitness"])


def test_reinforcement_learning_train_predict():
    """AI-008: RL train with fixed seed returns an action."""
    model = create_model("AI-008", random_seed=42,
                         n_episodes=5, exploration_rate=0.0)
    meta = model.train()
    assert model.is_trained
    result = model.predict(state=None)
    pred = result.predictions
    assert "action" in pred
    assert pred["action"] in ("place_check_dam", "place_farm_pond", "do_nothing")
    assert "q_values" in pred
    assert np.all(np.isfinite(pred["q_values"]))


def test_tensorflow_model_blocked_raises_data_prep_error():
    """AI-001/002/009 now train (TensorFlow installed); previously raised
    DataPrepError because TensorFlow was missing."""
    for mid in ("AI-001", "AI-002", "AI-009"):
        model = create_model(mid, random_seed=42, sequence_length=2, epochs=2, batch_size=4)
        X = np.random.default_rng(42).normal(size=(8, 3))
        y = np.random.default_rng(42).normal(size=8)
        model.train(
            X=X, y=y,
            feature_names=["f1", "f2", "f3"],
            target_name="t",
        )
        assert model.is_trained is True
        result = model.predict(X)
        preds = np.asarray(result.predictions)
        assert preds.ndim == 1 and len(preds) > 0
        assert np.all(np.isfinite(preds))


def test_xgboost_model_blocked_raises_data_prep_error():
    """AI-004/006 now train (XGBoost installed); previously raised
    DataPrepError because XGBoost was missing."""
    for mid in ("AI-004", "AI-006"):
        model = create_model(mid, random_seed=42, n_estimators=10, max_depth=3)
        X = np.random.default_rng(42).normal(size=(8, 3))
        y = np.random.default_rng(42).normal(size=8)
        model.train(
            X=X, y=y,
            feature_names=["f1", "f2", "f3"],
            target_name="t",
        )
        assert model.is_trained is True
        result = model.predict(X)
        preds = np.asarray(result.predictions)
        assert preds.ndim == 1 and len(preds) == 8
        assert np.all(np.isfinite(preds))


def test_get_available_models_reports_blockers():
    """All models are implementation-ready now that TensorFlow and XGBoost
    are installed; none report a blocker."""
    status = get_available_models()
    for mid in (
        "AI-001", "AI-002", "AI-003", "AI-004", "AI-005",
        "AI-006", "AI-007", "AI-008", "AI-009", "AI-010",
    ):
        assert status[mid]["implementation_ready"] is True, mid
        assert status[mid]["blocker"] is None, mid
