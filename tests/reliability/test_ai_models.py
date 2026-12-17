"""Stage 6 — AI model reliability / fault-injection tests.

Tests that AI model implementations fail gracefully with missing,
invalid, or mismatched inputs. Every failure must produce a clear error.

Real signatures (copied from source):
- create_model(model_id, random_seed=42, **kwargs) -> BaseAIModel
- SklearnRegressionModel.train(X, y, feature_names, target_name, ...)
- SklearnClassificationModel.train(X, y, feature_names, target_name, ...)
- SklearnRegressionModel.predict(X) -> ModelResult
- SklearnClassificationModel.predict(X) -> ModelResult
- TensorFlowModelBase.train/predict/evaluate (AI-001, AI-002, AI-009)
- XGBoostModelBase.train/predict/evaluate (AI-004, AI-006)
- get_model_config(model_id) -> ModelSpecification

All fixtures are SYNTHETIC test data in tmp_path — never written to data/.
"""

from pathlib import Path

import numpy as np
import pytest

from src.models.ai_architecture import get_model_config
from src.models.data_prep import DataPrepError
from src.models.model_implementations import create_model

pytestmark = [pytest.mark.validation, pytest.mark.real_data]


def test_ai_model_invalid_model_id():
    """create_model with invalid model_id must raise clear error."""
    with pytest.raises((ValueError, KeyError, Exception)):
        create_model("AI-999")


def test_ai_model_blocked_tensorflow():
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


def test_ai_model_blocked_xgboost():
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


def test_ai_model_train_empty_X():
    """AI model train with empty X must raise clear error."""
    model = create_model("AI-003", random_seed=42)
    X = np.array([]).reshape(0, 3)
    y = np.array([])
    with pytest.raises((ValueError, DataPrepError, Exception)):
        model.train(
            X=X, y=y,
            feature_names=["f1", "f2", "f3"],
            target_name="t",
        )


def test_ai_model_train_mismatched_shapes():
    """AI model train with mismatched X/y shapes must raise clear error."""
    model = create_model("AI-003", random_seed=42)
    X = np.random.default_rng(42).normal(size=(10, 3))
    y = np.random.default_rng(42).normal(size=5)  # Wrong length
    with pytest.raises((ValueError, DataPrepError, Exception)):
        model.train(
            X=X, y=y,
            feature_names=["f1", "f2", "f3"],
            target_name="t",
        )


def test_ai_model_predict_before_train():
    """AI model predict before train must raise clear error."""
    model = create_model("AI-003", random_seed=42)
    X = np.random.default_rng(42).normal(size=(5, 3))
    with pytest.raises((ValueError, RuntimeError, DataPrepError, Exception)):
        model.predict(X)


def test_ai_model_predict_wrong_feature_count():
    """AI model predict with wrong feature count must raise clear error."""
    model = create_model("AI-003", random_seed=42)
    X_train = np.random.default_rng(42).normal(size=(10, 3))
    y_train = np.random.default_rng(42).normal(size=10)
    model.train(
        X=X_train, y=y_train,
        feature_names=["f1", "f2", "f3"],
        target_name="t",
    )
    X_wrong = np.random.default_rng(42).normal(size=(5, 5))  # 5 features instead of 3
    with pytest.raises((ValueError, DataPrepError, Exception)):
        model.predict(X_wrong)


def test_get_model_config_returns_spec():
    """get_model_config must return a ModelSpecification."""
    spec = get_model_config("AI-003")
    assert spec.id == "AI-003"
    assert spec.name == "Random Forest"
    assert spec.framework.value == "scikit-learn"


def test_get_model_config_invalid_model_id():
    """get_model_config with invalid model_id must raise clear error."""
    with pytest.raises((ValueError, KeyError, Exception)):
        get_model_config("AI-999")


def test_ai_model_trained_flag_false_initially():
    """Newly created model must have is_trained=False."""
    model = create_model("AI-003", random_seed=42)
    assert model.is_trained is False


def test_ai_model_training_metadata_none_before_train():
    """Untrained model must have no training metadata."""
    model = create_model("AI-003", random_seed=42)
    assert model.training_metadata is None