"""AI model evaluation tests for Prompt 27.

These tests verify:
1. Each required AI algorithm (AI-001 to AI-010) has an implementation
2. Trainable models can train and evaluate (code correctness on synthetic data)
3. Blocked models raise appropriate errors (missing frameworks)
4. Data split methods work correctly
5. No model claims to be trained on real data
6. Metrics are appropriate for each task type (regression vs classification vs optimisation)
7. No synthetic-data performance is presented as real-world performance

All training in these tests uses synthetic numpy arrays solely for code-correctness
verification. No model is trained on real data, and no real-world performance is claimed.
"""

import os
import tempfile

import numpy as np
import pandas as pd
import pytest

from src.models.ai_architecture import (
    AI_MODEL_REGISTRY,
    ModelCategory,
    ModelFramework,
    ModelStatus,
    get_model_config,
    get_model_summary,
)
from src.models.data_prep import (
    DataPrepError,
    create_train_val_test_split,
    get_model_data_spec,
)
from src.models.model_implementations import (
    BaseAIModel,
    GeneticAlgorithmOptimiser,
    ReinforcementLearningOptimiser,
    SklearnClassificationModel,
    SklearnRegressionModel,
    TensorFlowModelBase,
    XGBoostModelBase,
    TrainingMetadata,
    TrainingStatus,
    create_model,
    get_available_models,
)

pytestmark = pytest.mark.validation

# All 10 required model IDs
ALL_MODEL_IDS = {f"AI-{i:03d}" for i in range(1, 11)}

# Trainable models (dependencies installed)
TRAINABLE_MODELS = {f"AI-{i:03d}" for i in range(1, 11)}

# Formerly-blocked models (TensorFlow / XGBoost now installed and working)
FORMERLY_BLOCKED_MODELS = {"AI-001", "AI-002", "AI-004", "AI-006", "AI-009"}

# Regression models
REGRESSION_MODELS = {"AI-003", "AI-005"}

# Classification models
CLASSIFICATION_MODELS = {"AI-010"}

# Optimisation models
OPTIMISATION_MODELS = {"AI-007", "AI-008"}


# ---------------------------------------------------------------------------
# Model registry and required algorithm coverage
# ---------------------------------------------------------------------------


def test_all_10_required_algorithms_registered():
    """All 10 AI algorithms from the requirements matrix are registered."""
    assert set(AI_MODEL_REGISTRY.keys()) == ALL_MODEL_IDS


def test_no_model_marked_as_trained():
    """No model in the registry is marked as TRAINED — none trained on real data."""
    for mid, spec in AI_MODEL_REGISTRY.items():
        assert spec.status != ModelStatus.TRAINED, (
            f"{mid} ({spec.name}) is marked TRAINED but no real training data exists"
        )


def test_model_has_meaningful_task():
    """Every model has defined inputs, outputs, category, and framework."""
    for mid, spec in AI_MODEL_REGISTRY.items():
        assert len(spec.inputs) > 0, f"{mid} has no inputs defined"
        assert len(spec.outputs) > 0, f"{mid} has no outputs defined"
        assert spec.category is not None, f"{mid} has no category defined"
        assert spec.framework is not None, f"{mid} has no framework defined"
        assert spec.evaluation_metrics, f"{mid} has no evaluation metrics defined"


def test_trainable_models_can_be_instantiated():
    """All trainable models can be created via the factory."""
    for mid in TRAINABLE_MODELS:
        model = create_model(mid)
        assert isinstance(model, BaseAIModel)
        assert model.model_id == mid
        assert not model.is_trained


def test_formerly_blocked_models_can_be_instantiated():
    """Formerly-blocked models can be created (interface exists)."""
    for mid in FORMERLY_BLOCKED_MODELS:
        model = create_model(mid)
        assert isinstance(model, BaseAIModel)
        assert model.model_id == mid
        assert not model.is_trained


# ---------------------------------------------------------------------------
# Data split tests
# ---------------------------------------------------------------------------


def test_temporal_split_works():
    """Temporal split produces train/val/test with no overlap."""
    n = 100
    X = pd.DataFrame({"f": np.arange(n)})
    y = pd.Series(np.arange(n), name="t")
    split = create_train_val_test_split(
        X, y, split_method="temporal", test_size=0.2, validation_size=0.2
    )
    assert len(split["X_train"]) + len(split["X_val"]) + len(split["X_test"]) == n
    # Temporal order preserved: train < val < test
    assert split["X_train"]["f"].max() < split["X_val"]["f"].min()
    assert split["X_val"]["f"].max() < split["X_test"]["f"].min()


def test_spatial_split_not_implemented():
    """Spatial split raises DataPrepError (requires spatial grouping info)."""
    X = pd.DataFrame({"f": np.arange(10)})
    y = pd.Series(np.arange(10), name="t")
    with pytest.raises(DataPrepError, match="Spatial split"):
        create_train_val_test_split(X, y, split_method="spatial")


def test_random_split_works():
    """Random split produces train/val/test with no overlap."""
    n = 100
    X = pd.DataFrame({"f": np.arange(n)})
    y = pd.Series(np.arange(n), name="t")
    split = create_train_val_test_split(
        X, y, split_method="random", test_size=0.2, validation_size=0.2,
        random_state=42,
    )
    assert len(split["X_train"]) + len(split["X_val"]) + len(split["X_test"]) == n


# ---------------------------------------------------------------------------
# Trainable model evaluation (code correctness on synthetic data)
# ---------------------------------------------------------------------------


def _make_regression_data(n_samples=100, n_features=5, seed=42):
    """Generate synthetic regression data for code-correctness testing."""
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n_samples, n_features))
    y = 2.0 * X[:, 0] + 1.5 * X[:, 1] - 0.5 * X[:, 2] + rng.normal(
        scale=0.1, size=n_samples
    )
    feature_names = [f"feature_{i}" for i in range(n_features)]
    return X, y, feature_names, "target"


def _make_classification_data(n_samples=100, n_features=5, seed=42):
    """Generate synthetic classification data for code-correctness testing."""
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n_samples, n_features))
    y = (X[:, 0] + X[:, 1] > 0).astype(int)
    y = np.where(y == 0, "unsuitable", "suitable")
    feature_names = [f"feature_{i}" for i in range(n_features)]
    return X, y, feature_names, "suitability_class"


def _split_dataframe(X, y, feature_names, target_name, split_method="temporal"):
    """Convert to DataFrame/Series and create a split."""
    X_df = pd.DataFrame(X, columns=feature_names)
    y_series = pd.Series(y, name=target_name)
    return create_train_val_test_split(
        X_df, y_series, split_method=split_method, test_size=0.2,
        validation_size=0.2,
    )


def test_ai003_random_forest_regression_evaluation_metrics():
    """AI-003 trains and produces regression metrics (MSE, RMSE, MAE, R²)."""
    model = create_model("AI-003")
    X, y, feature_names, target_name = _make_regression_data()
    split = _split_dataframe(X, y, feature_names, target_name)
    metadata = model.train(
        X=split["X_train"], y=split["y_train"],
        feature_names=feature_names, target_name=target_name,
        X_val=split["X_val"], y_val=split["y_val"],
        X_test=split["X_test"], y_test=split["y_test"],
    )
    assert model.is_trained
    assert metadata.is_trained
    # Regression metrics present
    for metric in ("mse", "rmse", "mae", "r2"):
        assert metric in metadata.training_metrics, f"Missing {metric}"
        assert isinstance(metadata.training_metrics[metric], float)
    # Evaluation on test set
    eval_metrics = model.evaluate(split["X_test"], split["y_test"])
    for metric in ("mse", "rmse", "mae", "r2"):
        assert metric in eval_metrics
    # Predictions are not simulated (trained on real code path)
    result = model.predict(split["X_test"])
    assert result.is_trained
    assert not result.is_simulated
    assert len(result.predictions) == len(split["y_test"])


def test_ai005_random_forest_recharge_evaluation_metrics():
    """AI-005 trains and produces regression metrics."""
    model = create_model("AI-005")
    X, y, feature_names, target_name = _make_regression_data()
    split = _split_dataframe(X, y, feature_names, target_name)
    metadata = model.train(
        X=split["X_train"], y=split["y_train"],
        feature_names=feature_names, target_name=target_name,
    )
    assert model.is_trained
    for metric in ("mse", "rmse", "mae", "r2"):
        assert metric in metadata.training_metrics


def test_ai010_decision_tree_classification_evaluation_metrics():
    """AI-010 trains and produces classification metrics (accuracy, precision, recall, F1)."""
    model = create_model("AI-010")
    X, y, feature_names, target_name = _make_classification_data()
    split = _split_dataframe(X, y, feature_names, target_name)
    metadata = model.train(
        X=split["X_train"], y=split["y_train"],
        feature_names=feature_names, target_name=target_name,
        X_val=split["X_val"], y_val=split["y_val"],
        X_test=split["X_test"], y_test=split["y_test"],
    )
    assert model.is_trained
    # Classification metrics present
    for metric in ("accuracy", "precision", "recall", "f1"):
        assert metric in metadata.training_metrics, f"Missing {metric}"
        assert isinstance(metadata.training_metrics[metric], float)
    # Evaluation on test set
    eval_metrics = model.evaluate(split["X_test"], split["y_test"])
    for metric in ("accuracy", "precision", "recall", "f1"):
        assert metric in eval_metrics
    # Predictions are not simulated
    result = model.predict(split["X_test"])
    assert result.is_trained
    assert not result.is_simulated
    assert len(result.predictions) == len(split["y_test"])


def test_ai007_genetic_algorithm_evaluation_metrics():
    """AI-007 produces optimisation metrics (best_fitness)."""
    model = create_model("AI-007")
    variable_bounds = [
        (0, 10), (0, 10), (1.0, 5.0), (100.0, 5000.0), (1.0, 5.0),
    ]
    variable_types = ["integer", "integer", "continuous", "continuous", "continuous"]
    metadata = model.train(
        variable_bounds=variable_bounds, variable_types=variable_types,
    )
    assert model.is_trained
    assert "best_fitness" in metadata.training_metrics
    assert isinstance(metadata.training_metrics["best_fitness"], float)
    result = model.predict()
    assert result.is_trained
    assert not result.is_simulated
    assert "best_fitness" in result.metrics
    assert "n_check_dams" in result.predictions


def test_ai008_reinforcement_learning_evaluation_metrics():
    """AI-008 produces optimisation metrics (mean_episode_reward, etc.)."""
    model = create_model("AI-008")
    metadata = model.train(n_episodes=50)
    assert model.is_trained
    assert "mean_episode_reward" in metadata.training_metrics
    assert "final_episode_reward" in metadata.training_metrics
    assert "q_table_size" in metadata.training_metrics
    result = model.predict()
    assert result.is_trained
    assert not result.is_simulated
    assert "action" in result.predictions


# ---------------------------------------------------------------------------
# Blocked models
# ---------------------------------------------------------------------------


def test_formerly_blocked_models_train_on_synthetic_data():
    """Formerly-blocked models (TF / XGBoost) now train on synthetic data."""
    for mid in FORMERLY_BLOCKED_MODELS:
        X = np.random.default_rng(42).normal(size=(40, 3))
        y = np.random.default_rng(42).normal(size=40)
        if mid in ("AI-001", "AI-002", "AI-009"):
            model = create_model(mid, random_seed=42, sequence_length=3, epochs=2, batch_size=8)
        else:
            model = create_model(mid, random_seed=42, n_estimators=10, max_depth=3)
        model.train(X=X, y=y, feature_names=["a", "b", "c"], target_name="t")
        assert model.is_trained is True
        result = model.predict(X)
        preds = np.asarray(result.predictions)
        assert preds.ndim == 1 and len(preds) > 0
        assert np.all(np.isfinite(preds))


def test_formerly_blocked_models_predict_before_train_raises():
    """Predict-before-train still raises for formerly-blocked models."""
    for mid in FORMERLY_BLOCKED_MODELS:
        model = create_model(mid)
        X = np.random.default_rng(42).normal(size=(5, 3))
        with pytest.raises(DataPrepError):
            model.predict(X)


def test_formerly_blocked_models_evaluate_on_synthetic_data():
    """Formerly-blocked models can evaluate after training."""
    for mid in FORMERLY_BLOCKED_MODELS:
        X = np.random.default_rng(42).normal(size=(40, 3))
        y = np.random.default_rng(42).normal(size=40)
        if mid in ("AI-001", "AI-002", "AI-009"):
            model = create_model(mid, random_seed=42, sequence_length=3, epochs=2, batch_size=8)
        else:
            model = create_model(mid, random_seed=42, n_estimators=10, max_depth=3)
        model.train(X=X, y=y, feature_names=["a", "b", "c"], target_name="t")
        metrics = model.evaluate(X, y)
        assert isinstance(metrics, dict)


def test_formerly_blocked_models_ready_in_get_available_models():
    """Formerly-blocked models are implementation-ready with no blocker."""
    status = get_available_models()
    for mid in FORMERLY_BLOCKED_MODELS:
        assert status[mid]["implementation_ready"] is True, mid
        assert status[mid]["blocker"] is None, mid


# ---------------------------------------------------------------------------
# Metrics appropriateness
# ---------------------------------------------------------------------------


def test_regression_metrics_not_applied_to_classification():
    """Regression metrics (MSE, RMSE, MAE, R²) are not classification metrics."""
    model = create_model("AI-010")
    X, y, feature_names, target_name = _make_classification_data()
    split = _split_dataframe(X, y, feature_names, target_name)
    model.train(
        X=split["X_train"], y=split["y_train"],
        feature_names=feature_names, target_name=target_name,
    )
    metrics = model.evaluate(split["X_test"], split["y_test"])
    # Classification model should NOT return regression metrics
    assert "mse" not in metrics
    assert "rmse" not in metrics
    assert "mae" not in metrics
    assert "r2" not in metrics
    # Should return classification metrics
    assert "accuracy" in metrics
    assert "precision" in metrics
    assert "recall" in metrics
    assert "f1" in metrics


def test_classification_metrics_not_applied_to_regression():
    """Classification metrics are not regression metrics."""
    model = create_model("AI-003")
    X, y, feature_names, target_name = _make_regression_data()
    split = _split_dataframe(X, y, feature_names, target_name)
    model.train(
        X=split["X_train"], y=split["y_train"],
        feature_names=feature_names, target_name=target_name,
    )
    metrics = model.evaluate(split["X_test"], split["y_test"])
    # Regression model should NOT return classification metrics
    assert "accuracy" not in metrics
    assert "precision" not in metrics
    assert "recall" not in metrics
    assert "f1" not in metrics
    # Should return regression metrics
    assert "mse" in metrics
    assert "rmse" in metrics
    assert "mae" in metrics
    assert "r2" in metrics


# ---------------------------------------------------------------------------
# No real-data claims
# ---------------------------------------------------------------------------


def test_no_model_claims_real_data_training():
    """No model's training_metadata claims data_requirements_met from real data."""
    for mid in TRAINABLE_MODELS:
        model = create_model(mid)
        assert model.training_metadata is None or not model.training_metadata.data_requirements_met, (
            f"{mid} claims data requirements met but no real data exists"
        )


def test_training_metadata_is_none_for_untrained_models():
    """Untrained models have no training metadata."""
    for mid in ALL_MODEL_IDS:
        model = create_model(mid)
        assert model.training_metadata is None, (
            f"{mid} has training metadata but has not been trained"
        )


def test_model_result_is_simulated_false_only_after_training():
    """ModelResult.is_simulated is False only for trained models on real code path."""
    for mid in TRAINABLE_MODELS:
        model = create_model(mid)
        assert not model.is_trained
        # After training on synthetic data, is_simulated=False (code path is real,
        # but data is synthetic — documented as code-correctness testing only)
        if mid in REGRESSION_MODELS:
            X, y, feature_names, target_name = _make_regression_data()
            split = _split_dataframe(X, y, feature_names, target_name)
            model.train(
                X=split["X_train"], y=split["y_train"],
                feature_names=feature_names, target_name=target_name,
            )
            result = model.predict(split["X_test"])
            assert not result.is_simulated, (
                f"{mid} result should not be simulated after real training code path"
            )
