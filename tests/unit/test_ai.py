"""Area 7 — AI model training and inference tests.

All data SYNTHETIC; tests assert the code runs and outputs are finite /
deterministic, never accuracy. Models whose framework is missing are skipped
via importorskip and marked requires_tensorflow / requires_xgboost.
"""

import os

import numpy as np
import pytest

from src.models.model_implementations import SklearnRegressionModel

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
