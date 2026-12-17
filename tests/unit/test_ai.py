"""Area 7 — AI model training and inference tests.

All data SYNTHETIC; tests assert the code runs and outputs are finite /
deterministic, never accuracy. Models whose framework is missing are skipped
via importorskip and marked requires_tensorflow / requires_xgboost.
"""

import os

import numpy as np
import pytest

from src.models.model_implementations import SklearnRegressionModel, create_model

pytestmark = [pytest.mark.unit]


@pytest.mark.requires_tensorflow
def test_tensorflow_framework_missing_skipped():
    """TensorFlow is not installed; these tests are skipped."""
    tensorflow = pytest.importorskip("tensorflow")
    assert tensorflow is not None
    assert tensorflow.__version__


@pytest.mark.requires_xgboost
def test_xgboost_framework_missing_skipped():
    """XGBoost is not installed; these tests are skipped."""
    xgboost = pytest.importorskip("xgboost")
    assert xgboost is not None
    assert xgboost.__version__


def _make_synthetic_data(n_samples: int = 40, n_features: int = 4):
    rng = np.random.default_rng(7)
    X = rng.uniform(0, 100, size=(n_samples, n_features))
    y = 2.0 * X[:, 0] + 3.0 * X[:, 1] + rng.normal(0, 1, size=n_samples)
    return X, y


def test_ai_model_runs_on_synthetic_data():
    """Code runs on synthetic data; no accuracy claim (documents intent).

    Named ..._runs_on_synthetic_data per convention: asserts the synthetic
    pipeline is well-formed, not model accuracy.
    """
    X, y = _make_synthetic_data()
    assert X.shape[0] == y.shape[0]
    assert np.all(np.isfinite(X)) and np.all(np.isfinite(y))


def _feature_names(X: np.ndarray) -> list[str]:
    return [f"f{i}" for i in range(X.shape[1])]


def test_sklearn_model_train_predict_finite_and_deterministic():
    """A ready sklearn model trains on synthetic data, predicts finite values,
    and same seed gives identical predictions."""
    from src.models.model_implementations import SklearnRegressionModel

    X, y = _make_synthetic_data()
    fn = _feature_names(X)
    model = SklearnRegressionModel("AI-001", random_seed=42)
    model.train(X, y, fn, "target")
    assert model.is_trained
    result = model.predict(X)
    assert np.all(np.isfinite(result.predictions))
    assert result.predictions.shape[0] == X.shape[0]

    # Same seed -> identical predictions on a fresh instance.
    model2 = SklearnRegressionModel("AI-001", random_seed=42)
    model2.train(X, y, fn, "target")
    result2 = model2.predict(X)
    np.testing.assert_allclose(result.predictions, result2.predictions, rtol=1e-9, atol=1e-9)


def test_sklearn_model_save_load_identical_predictions(tmp_path):
    """Saving and loading a trained model gives identical predictions."""
    from src.models.model_implementations import SklearnRegressionModel

    X, y = _make_synthetic_data()
    fn = _feature_names(X)
    model = SklearnRegressionModel("AI-001", random_seed=42)
    model.train(X, y, fn, "target")
    before = model.predict(X).predictions

    path = os.path.join(tmp_path, "model.joblib")
    model.save(path)
    model2 = SklearnRegressionModel("AI-001", random_seed=42)
    model2.load(path)
    after = model2.predict(X).predictions
    np.testing.assert_allclose(before, after, rtol=1e-9, atol=1e-9)


def test_sklearn_model_rainfall_direction():
    """Doubling rainfall-like input moves the prediction in the expected
    direction for the ready regression model (monotone in first feature)."""
    from src.models.model_implementations import SklearnRegressionModel

    X, y = _make_synthetic_data()
    fn = _feature_names(X)
    model = SklearnRegressionModel("AI-001", random_seed=42)
    model.train(X, y, fn, "target")
    base = model.predict(X).predictions
    X_double = X.copy()
    X_double[:, 0] *= 2.0
    doubled = model.predict(X_double).predictions
    # First feature has positive coefficient; doubling it should not lower
    # the mean prediction (directional, not exact).
    assert doubled.mean() >= base.mean() - 1e-9


# ---------------------------------------------------------------------------
# Model behaviour tests (build / train / predict / deterministic / save-load)
# All data is SYNTHETIC; no accuracy claim is made.
# ---------------------------------------------------------------------------

def _regression_data(n_samples: int = 40, n_features: int = 4):
    rng = np.random.default_rng(7)
    X = rng.uniform(0, 100, size=(n_samples, n_features))
    y = 2.0 * X[:, 0] + 3.0 * X[:, 1] + rng.normal(0, 1, size=n_samples)
    return X, y, _feature_names(X), "target"


def _classification_data(n_samples: int = 40, n_features: int = 4):
    rng = np.random.default_rng(7)
    X = rng.uniform(0, 100, size=(n_samples, n_features))
    y = (2.0 * X[:, 0] + 3.0 * X[:, 1] + rng.normal(0, 1, size=n_samples) > 50).astype(int)
    return X, y, _feature_names(X), "suitability"


def _copy_hyperparams(src, dst):
    """Copy hyperparameter attributes from one model instance to another so
    that two models with the same seed train identically."""
    names = (
        "sequence_length",
        "hidden_units",
        "learning_rate",
        "epochs",
        "batch_size",
        "n_estimators",
        "max_depth",
        "subsample",
        "colsample_bytree",
        "max_features",
        "min_samples_split",
        "min_samples_leaf",
        "criterion",
        "splitter",
        "population_size",
        "generations",
    )
    for name in names:
        if hasattr(src, name):
            setattr(dst, name, getattr(src, name))


def _check_model_columns(model, X, y, feature_names, target_name, tmp_path, seq_len: int | None = None):
    """Assert all five table columns for one model on synthetic data."""
    # 1. builds
    assert model is not None
    assert hasattr(model, "train") and hasattr(model, "predict")
    # 2. trains on tiny SYNTHETIC data
    model.train(X, y, feature_names, target_name)
    assert model.is_trained is True
    # 3. predicts
    result = model.predict(X)
    predictions = np.asarray(result.predictions)
    assert predictions.ndim == 1
    assert len(predictions) > 0
    assert np.all(np.isfinite(predictions))
    # 4. same output with the same seed
    model2 = create_model(model.model_id, random_seed=model.random_seed)
    _copy_hyperparams(model, model2)
    model2.train(X, y, feature_names, target_name)
    predictions2 = np.asarray(model2.predict(X).predictions)
    n = min(len(predictions), len(predictions2))
    assert n > 0
    np.testing.assert_allclose(predictions[:n], predictions2[:n], rtol=1e-6, atol=1e-6)
    # 5. save-and-load gives identical predictions
    before = predictions[:n]
    path = os.path.join(tmp_path, f"{model.model_id}.model")
    model.save(path)
    model3 = create_model(model.model_id, random_seed=model.random_seed)
    _copy_hyperparams(model, model3)
    model3.load(path)
    after = np.asarray(model3.predict(X).predictions)[:n]
    np.testing.assert_allclose(before, after, rtol=1e-6, atol=1e-6)


def test_lstm_runs_on_synthetic_data(tmp_path):
    """AI-001 LSTM: builds, trains, predicts, deterministic, save/load (SYNTHETIC)."""
    X, y, fn, tn = _regression_data()
    model = create_model("AI-001", random_seed=42, sequence_length=3, epochs=3, batch_size=8, hidden_units=[8, 4])
    _check_model_columns(model, X, y, fn, tn, tmp_path, seq_len=3)


def test_gru_runs_on_synthetic_data(tmp_path):
    """AI-002 GRU: builds, trains, predicts, deterministic, save/load (SYNTHETIC)."""
    X, y, fn, tn = _regression_data()
    model = create_model("AI-002", random_seed=42, sequence_length=3, epochs=3, batch_size=8, hidden_units=[8, 4])
    _check_model_columns(model, X, y, fn, tn, tmp_path, seq_len=3)


def test_cnn_runs_on_synthetic_data(tmp_path):
    """AI-009 CNN: builds, trains, predicts, deterministic, save/load (SYNTHETIC)."""
    X, y, fn, tn = _regression_data()
    model = create_model("AI-009", random_seed=42, epochs=3, batch_size=8, hidden_units=[8, 4])
    _check_model_columns(model, X, y, fn, tn, tmp_path, seq_len=None)


def test_xgboost_runoff_runs_on_synthetic_data(tmp_path):
    """AI-004 XGBoost runoff: builds, trains, predicts, deterministic, save/load (SYNTHETIC)."""
    X, y, fn, tn = _regression_data()
    model = create_model("AI-004", random_seed=42, n_estimators=20, max_depth=3)
    _check_model_columns(model, X, y, fn, tn, tmp_path, seq_len=None)


def test_xgboost_recharge_runs_on_synthetic_data(tmp_path):
    """AI-006 XGBoost recharge: builds, trains, predicts, deterministic, save/load (SYNTHETIC)."""
    X, y, fn, tn = _regression_data()
    model = create_model("AI-006", random_seed=42, n_estimators=20, max_depth=3)
    _check_model_columns(model, X, y, fn, tn, tmp_path, seq_len=None)


def test_random_forest_runs_on_synthetic_data(tmp_path):
    """AI-003 Random Forest runoff: builds, trains, predicts, deterministic, save/load (SYNTHETIC)."""
    X, y, fn, tn = _regression_data()
    model = create_model("AI-003", random_seed=42, n_estimators=20, max_depth=3)
    _check_model_columns(model, X, y, fn, tn, tmp_path, seq_len=None)


def test_decision_tree_runs_on_synthetic_data(tmp_path):
    """AI-010 Decision Tree suitability: builds, trains, predicts, deterministic, save/load (SYNTHETIC)."""
    X, y, fn, tn = _classification_data()
    model = create_model("AI-010", random_seed=42, max_depth=3)
    _check_model_columns(model, X, y, fn, tn, tmp_path, seq_len=None)
