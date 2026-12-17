#!/usr/bin/env python3
"""
Tests for AI model implementations (AI-001 to AI-010).

Covers:
- Random Forest regression (AI-003 runoff, AI-005 recharge)
- Decision Tree classification (AI-010 suitability)
- Genetic Algorithm optimisation (AI-007)
- Reinforcement Learning (AI-008)
- TensorFlow-dependent model interfaces (AI-001 LSTM, AI-002 GRU, AI-009 CNN)
- XGBoost-dependent model interfaces (AI-004, AI-006)
- Model factory, persistence, metadata, evaluation
- Blocker documentation for unavailable frameworks
"""


import os
import tempfile
import pytest
pytestmark = [pytest.mark.unit]
import numpy as np
import pandas as pd

from src.models.ai_architecture import (
    AI_MODEL_REGISTRY,
    ModelCategory,
    ModelFramework,
    ModelStatus,
    get_model_config,
    get_model_summary,
    get_unresolved_models,
    get_ready_models,
)
from src.models.model_implementations import (
    BaseAIModel,
    SklearnRegressionModel,
    SklearnClassificationModel,
    GeneticAlgorithmOptimiser,
    ReinforcementLearningOptimiser,
    TensorFlowModelBase,
    XGBoostModelBase,
    TrainingMetadata,
    ModelResult,
    TrainingStatus,
    ModelType,
    create_model,
    get_available_models,
)
from src.models.data_prep import (
    DataPrepError,
    get_model_data_spec,
    create_train_val_test_split,
)


# ---------------------------------------------------------------------------
# Model registry and configuration tests
# ---------------------------------------------------------------------------


class TestModelRegistry:
    """Tests for the AI model registry and configuration."""

    def test_all_models_registered(self) -> None:
        """All 10 AI models should be registered."""
        expected_ids = {f"AI-{i:03d}" for i in range(1, 11)}
        assert set(AI_MODEL_REGISTRY.keys()) == expected_ids

    def test_model_statuses(self) -> None:
        """All models should be ARCHITECTURE_DEFINED after Prompt 14."""
        for mid, spec in AI_MODEL_REGISTRY.items():
            assert spec.status == ModelStatus.ARCHITECTURE_DEFINED, (
                f"{mid} ({spec.name}) status is {spec.status.value}, "
                f"expected ARCHITECTURE_DEFINED"
            )

    def test_model_frameworks(self) -> None:
        """Model frameworks should be correctly assigned."""
        assert AI_MODEL_REGISTRY["AI-003"].framework == ModelFramework.SCIKIT_LEARN
        assert AI_MODEL_REGISTRY["AI-005"].framework == ModelFramework.SCIKIT_LEARN
        assert AI_MODEL_REGISTRY["AI-010"].framework == ModelFramework.SCIKIT_LEARN
        assert AI_MODEL_REGISTRY["AI-001"].framework == ModelFramework.TENSORFLOW
        assert AI_MODEL_REGISTRY["AI-002"].framework == ModelFramework.TENSORFLOW
        assert AI_MODEL_REGISTRY["AI-009"].framework == ModelFramework.TENSORFLOW
        assert AI_MODEL_REGISTRY["AI-004"].framework == ModelFramework.XGBOOST
        assert AI_MODEL_REGISTRY["AI-006"].framework == ModelFramework.XGBOOST
        assert AI_MODEL_REGISTRY["AI-007"].framework == ModelFramework.CUSTOM
        assert AI_MODEL_REGISTRY["AI-008"].framework == ModelFramework.UNRESOLVED

    def test_model_categories(self) -> None:
        """Model categories should be correctly assigned."""
        assert AI_MODEL_REGISTRY["AI-001"].category == ModelCategory.WATER_YIELD_PREDICTION
        assert AI_MODEL_REGISTRY["AI-002"].category == ModelCategory.WATER_YIELD_PREDICTION
        assert AI_MODEL_REGISTRY["AI-003"].category == ModelCategory.RUNOFF_MODLLING
        assert AI_MODEL_REGISTRY["AI-004"].category == ModelCategory.RUNOFF_MODLLING
        assert AI_MODEL_REGISTRY["AI-005"].category == ModelCategory.RECHARGE_MODELLING
        assert AI_MODEL_REGISTRY["AI-006"].category == ModelCategory.RECHARGE_MODELLING
        assert AI_MODEL_REGISTRY["AI-007"].category == ModelCategory.OPTIMAL_STRUCTURE_SITING
        assert AI_MODEL_REGISTRY["AI-008"].category == ModelCategory.OPTIMAL_STRUCTURE_SITING
        assert AI_MODEL_REGISTRY["AI-009"].category == ModelCategory.SUITABILITY_CLASSIFICATION
        assert AI_MODEL_REGISTRY["AI-010"].category == ModelCategory.SUITABILITY_CLASSIFICATION

    def test_get_model_config(self) -> None:
        """get_model_config should return correct specification."""
        spec = get_model_config("AI-003")
        assert spec.id == "AI-003"
        assert spec.name == "Random Forest"
        assert spec.inputs == ["soil", "slope", "rainfall"]
        assert spec.outputs == ["runoff"]

    def test_get_model_config_invalid(self) -> None:
        """get_model_config should raise KeyError for invalid ID."""
        with pytest.raises(KeyError):
            get_model_config("AI-999")

    def test_get_model_summary(self) -> None:
        """get_model_summary should return summary for all models."""
        summary = get_model_summary()
        assert len(summary) == 10
        for mid, info in summary.items():
            assert "name" in info
            assert "category" in info
            assert "framework" in info
            assert "status" in info
            assert "inputs" in info
            assert "outputs" in info

    def test_get_unresolved_models(self) -> None:
        """get_unresolved_models should return empty dict (all defined)."""
        unresolved = get_unresolved_models()
        assert len(unresolved) == 0

    def test_get_ready_models(self) -> None:
        """get_ready_models should return all 10 models."""
        ready = get_ready_models()
        assert len(ready) == 10


# ---------------------------------------------------------------------------
# Model factory tests
# ---------------------------------------------------------------------------


class TestModelFactory:
    """Tests for the model factory function."""

    def test_create_sklearn_regression_models(self) -> None:
        """Should create sklearn regression models for AI-003 and AI-005."""
        for mid in ("AI-003", "AI-005"):
            model = create_model(mid)
            assert isinstance(model, SklearnRegressionModel)
            assert model.model_id == mid
            assert not model.is_trained

    def test_create_sklearn_classification_model(self) -> None:
        """Should create sklearn classification model for AI-010."""
        model = create_model("AI-010")
        assert isinstance(model, SklearnClassificationModel)
        assert model.model_id == "AI-010"
        assert not model.is_trained

    def test_create_genetic_algorithm(self) -> None:
        """Should create Genetic Algorithm optimiser for AI-007."""
        model = create_model("AI-007")
        assert isinstance(model, GeneticAlgorithmOptimiser)
        assert model.model_id == "AI-007"
        assert not model.is_trained

    def test_create_reinforcement_learning(self) -> None:
        """Should create RL optimiser for AI-008."""
        model = create_model("AI-008")
        assert isinstance(model, ReinforcementLearningOptimiser)
        assert model.model_id == "AI-008"
        assert not model.is_trained

    def test_create_tensorflow_models_blocked(self) -> None:
        """TensorFlow models should be creatable but training blocked."""
        for mid in ("AI-001", "AI-002", "AI-009"):
            model = create_model(mid)
            assert isinstance(model, TensorFlowModelBase)
            assert not model.is_trained

    def test_create_xgboost_models_blocked(self) -> None:
        """XGBoost models should be creatable but training blocked."""
        for mid in ("AI-004", "AI-006"):
            model = create_model(mid)
            assert isinstance(model, XGBoostModelBase)
            assert not model.is_trained

    def test_create_invalid_model_id(self) -> None:
        """Creating invalid model ID should raise ValueError."""
        with pytest.raises(ValueError):
            create_model("AI-999")

    def test_get_available_models(self) -> None:
        """get_available_models should return status for all 10 models."""
        status = get_available_models()
        assert len(status) == 10
        for mid in AI_MODEL_REGISTRY:
            assert mid in status
            assert "implementation_ready" in status[mid]
            assert "blocker" in status[mid]


# ---------------------------------------------------------------------------
# Random Forest regression tests (AI-003, AI-005)
# ---------------------------------------------------------------------------


class TestRandomForestRegression:
    """Tests for Random Forest regression models."""

    def _make_regression_data(self, n_samples=100, n_features=5, seed=42):
        """Generate regression test data."""
        rng = np.random.default_rng(seed)
        X = rng.normal(size=(n_samples, n_features))
        y = 2.0 * X[:, 0] + 1.5 * X[:, 1] - 0.5 * X[:, 2] + rng.normal(scale=0.1, size=n_samples)
        feature_names = [f"feature_{i}" for i in range(n_features)]
        return X, y, feature_names, "target"

    def _split_data(self, X, y, feature_names, target_name, test_size=0.2, validation_size=0.2):
        """Convert to DataFrame/Series and create temporal split."""
        X_df = pd.DataFrame(X, columns=feature_names)
        y_series = pd.Series(y, name=target_name)
        return create_train_val_test_split(
            X_df, y_series, split_method="temporal",
            test_size=test_size, validation_size=validation_size
        )

    def test_ai003_train_and_predict(self) -> None:
        """AI-003 Random Forest should train and predict."""
        model = create_model("AI-003")
        X, y, feature_names, target_name = self._make_regression_data()
        split = self._split_data(X, y, feature_names, target_name)
        metadata = model.train(
            X=split["X_train"],
            y=split["y_train"],
            feature_names=feature_names,
            target_name=target_name,
            X_val=split["X_val"],
            y_val=split["y_val"],
            X_test=split["X_test"],
            y_test=split["y_test"],
        )
        assert model.is_trained
        assert metadata.is_trained
        assert metadata.n_training_samples > 0
        assert "r2" in metadata.training_metrics

        result = model.predict(split["X_test"])
        assert result.is_trained
        assert not result.is_simulated
        assert len(result.predictions) == len(split["y_test"])

    def test_ai003_evaluate(self) -> None:
        """AI-003 should compute evaluation metrics."""
        model = create_model("AI-003")
        X, y, feature_names, target_name = self._make_regression_data()
        split = self._split_data(X, y, feature_names, target_name)
        model.train(
            X=split["X_train"],
            y=split["y_train"],
            feature_names=feature_names,
            target_name=target_name,
        )
        metrics = model.evaluate(split["X_test"], split["y_test"])
        assert "mse" in metrics
        assert "rmse" in metrics
        assert "mae" in metrics
        assert "r2" in metrics
        assert metrics["r2"] > 0.5  # Should learn the linear relationship

    def test_ai003_predict_before_train_raises(self) -> None:
        """Predicting before training should raise DataPrepError."""
        model = create_model("AI-003")
        X = np.random.default_rng(42).normal(size=(5, 3))
        with pytest.raises(DataPrepError):
            model.predict(X)

    def test_ai003_wrong_feature_count_raises(self) -> None:
        """Wrong feature count should raise ValueError."""
        model = create_model("AI-003")
        X, y, feature_names, target_name = self._make_regression_data(n_features=5)
        split = self._split_data(X, y, feature_names, target_name)
        model.train(
            X=split["X_train"],
            y=split["y_train"],
            feature_names=feature_names,
            target_name=target_name,
        )
        X_wrong = np.random.default_rng(42).normal(size=(5, 3))
        with pytest.raises(ValueError):
            model.predict(X_wrong)

    def test_ai005_train_and_predict(self) -> None:
        """AI-005 Random Forest (recharge) should train and predict."""
        model = create_model("AI-005")
        X, y, feature_names, target_name = self._make_regression_data()
        split = self._split_data(X, y, feature_names, target_name)
        model.train(
            X=split["X_train"],
            y=split["y_train"],
            feature_names=feature_names,
            target_name=target_name,
            X_test=split["X_test"],
            y_test=split["y_test"],
        )
        assert model.is_trained
        result = model.predict(split["X_test"])
        assert result.is_trained

    def test_training_metadata_complete(self) -> None:
        """Training metadata should contain all required fields."""
        model = create_model("AI-003")
        X, y, feature_names, target_name = self._make_regression_data()
        split = self._split_data(X, y, feature_names, target_name)
        metadata = model.train(
            X=split["X_train"],
            y=split["y_train"],
            feature_names=feature_names,
            target_name=target_name,
        )
        d = metadata.to_dict()
        assert d["model_id"] == "AI-003"
        assert d["model_name"] == "Random Forest"
        assert d["category"] == "runoff_modelling"
        assert d["framework"] == "scikit-learn"
        assert d["training_status"] == "trained"
        assert d["is_trained"] is True
        assert d["n_features"] == 5
        assert d["feature_names"] == feature_names
        assert d["target_name"] == target_name
        assert "r2" in d["training_metrics"]
        assert set(d["data_sources"]) == {"IMD", "NBSS&LUP", "SRTM DEM"}

    def test_save_and_load(self) -> None:
        """Model should save and load correctly."""
        model = create_model("AI-003")
        X, y, feature_names, target_name = self._make_regression_data()
        split = self._split_data(X, y, feature_names, target_name)
        model.train(
            X=split["X_train"],
            y=split["y_train"],
            feature_names=feature_names,
            target_name=target_name,
        )

        preds_before = model.predict(split["X_test"]).predictions

        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "model.joblib")
            model.save(filepath)

            # Create new model and load
            model2 = create_model("AI-003")
            model2.load(filepath)
            assert model2.is_trained
            preds_after = model2.predict(split["X_test"]).predictions

        np.testing.assert_array_almost_equal(preds_before, preds_after)


# ---------------------------------------------------------------------------
# Decision Tree classification tests (AI-010)
# ---------------------------------------------------------------------------


class TestDecisionTreeClassification:
    """Tests for Decision Tree classification model (AI-010)."""

    def _make_classification_data(self, n_samples=100, n_features=5, seed=42):
        """Generate classification test data."""
        rng = np.random.default_rng(seed)
        X = rng.normal(size=(n_samples, n_features))
        y = (X[:, 0] + X[:, 1] > 0).astype(int)
        y = np.where(y == 0, "unsuitable", "suitable")
        feature_names = [f"feature_{i}" for i in range(n_features)]
        return X, y, feature_names, "suitability_class"

    def _split_data(self, X, y, feature_names, target_name, test_size=0.2, validation_size=0.2):
        """Convert to DataFrame/Series and create temporal split."""
        X_df = pd.DataFrame(X, columns=feature_names)
        y_series = pd.Series(y, name=target_name)
        return create_train_val_test_split(
            X_df, y_series, split_method="temporal",
            test_size=test_size, validation_size=validation_size
        )

    def test_ai010_train_and_predict(self) -> None:
        """AI-010 Decision Tree should train and predict."""
        model = create_model("AI-010")
        X, y, feature_names, target_name = self._make_classification_data()
        split = self._split_data(X, y, feature_names, target_name)
        metadata = model.train(
            X=split["X_train"],
            y=split["y_train"],
            feature_names=feature_names,
            target_name=target_name,
            X_val=split["X_val"],
            y_val=split["y_val"],
            X_test=split["X_test"],
            y_test=split["y_test"],
        )
        assert model.is_trained
        assert metadata.is_trained
        assert "accuracy" in metadata.training_metrics

        result = model.predict(split["X_test"])
        assert result.is_trained
        assert not result.is_simulated
        assert len(result.predictions) == len(split["y_test"])

    def test_ai010_evaluate(self) -> None:
        """AI-010 should compute classification metrics."""
        model = create_model("AI-010")
        X, y, feature_names, target_name = self._make_classification_data()
        split = self._split_data(X, y, feature_names, target_name)
        model.train(
            X=split["X_train"],
            y=split["y_train"],
            feature_names=feature_names,
            target_name=target_name,
        )
        metrics = model.evaluate(split["X_test"], split["y_test"])
        assert "accuracy" in metrics
        assert "precision" in metrics
        assert "recall" in metrics
        assert "f1" in metrics
        assert metrics["accuracy"] > 0.5

    def test_ai010_predict_before_train_raises(self) -> None:
        """Predicting before training should raise DataPrepError."""
        model = create_model("AI-010")
        X = np.random.default_rng(42).normal(size=(5, 3))
        with pytest.raises(DataPrepError):
            model.predict(X)


# ---------------------------------------------------------------------------
# Genetic Algorithm tests (AI-007)
# ---------------------------------------------------------------------------


class TestGeneticAlgorithm:
    """Tests for Genetic Algorithm optimiser (AI-007)."""

    def test_ga_train(self) -> None:
        """GA should run optimisation and find a best solution."""
        model = create_model("AI-007")
        variable_bounds = [
            (0, 10),   # n_check_dams (integer)
            (0, 10),   # n_farm_ponds (integer)
            (1.0, 5.0),  # check_dam_height_m (continuous)
            (100.0, 5000.0),  # farm_pond_area_m2 (continuous)
            (1.0, 5.0),  # farm_pond_depth_m (continuous)
        ]
        variable_types = ["integer", "integer", "continuous", "continuous", "continuous"]

        metadata = model.train(
            variable_bounds=variable_bounds,
            variable_types=variable_types,
        )
        assert model.is_trained
        assert metadata.is_trained
        assert model.best_solution is not None
        assert model.best_fitness != -np.inf
        assert len(model.fitness_history) == 100  # generations
        assert "best_fitness" in metadata.training_metrics

    def test_ga_predict(self) -> None:
        """GA predict should return best solution."""
        model = create_model("AI-007")
        variable_bounds = [(0, 5), (0, 5), (1.0, 3.0)]
        variable_types = ["integer", "integer", "continuous"]
        model.train(variable_bounds=variable_bounds, variable_types=variable_types)
        result = model.predict()
        assert result.is_trained
        assert not result.is_simulated
        assert "n_check_dams" in result.predictions
        assert "best_fitness" in result.metrics

    def test_ga_predict_before_train_raises(self) -> None:
        """GA predict before training should raise DataPrepError."""
        model = create_model("AI-007")
        with pytest.raises(DataPrepError):
            model.predict()

    def test_ga_custom_fitness(self) -> None:
        """GA should accept custom fitness function."""
        model = create_model("AI-007")
        variable_bounds = [(0, 5), (0, 5)]
        variable_types = ["integer", "integer"]

        def custom_fitness(sol):
            return sol["n_check_dams"] * 2.0 + sol["n_farm_ponds"] * 1.5

        metadata = model.train(
            variable_bounds=variable_bounds,
            variable_types=variable_types,
            fitness_function=custom_fitness,
        )
        assert model.is_trained
        assert model.best_solution["n_check_dams"] == 5  # Maximise check dams
        assert model.best_solution["n_farm_ponds"] == 5  # Maximise farm ponds


# ---------------------------------------------------------------------------
# Reinforcement Learning tests (AI-008)
# ---------------------------------------------------------------------------


class TestReinforcementLearning:
    """Tests for Reinforcement Learning optimiser (AI-008)."""

    def test_rl_train(self) -> None:
        """RL should run Q-learning training."""
        model = create_model("AI-008")
        metadata = model.train(n_episodes=100)
        assert model.is_trained
        assert metadata.is_trained
        assert len(model.episode_rewards) == 100
        assert model.q_table is not None
        assert len(model.q_table) > 0
        assert "mean_episode_reward" in metadata.training_metrics

    def test_rl_predict(self) -> None:
        """RL predict should return recommended action."""
        model = create_model("AI-008")
        model.train(n_episodes=50)
        state = {
            "rainfall_mm": 1000.0,
            "soil_group": "C",
            "slope_degrees": 5.0,
            "land_use": "agricultural",
            "groundwater_depth_m": 20.0,
            "budget_remaining": 500000.0,
        }
        result = model.predict(state)
        assert result.is_trained
        assert not result.is_simulated
        assert "action" in result.predictions
        assert "action_index" in result.predictions
        assert "q_values" in result.predictions
        assert result.predictions["action"] in (
            "place_check_dam", "place_farm_pond", "do_nothing"
        )

    def test_rl_predict_before_train_raises(self) -> None:
        """RL predict before training should raise DataPrepError."""
        model = create_model("AI-008")
        with pytest.raises(DataPrepError):
            model.predict()

    def test_rl_evaluate(self) -> None:
        """RL evaluate should return episode reward metrics."""
        model = create_model("AI-008")
        model.train(n_episodes=50)
        metrics = model.evaluate(np.array([]), np.array([]))
        assert "mean_episode_reward" in metrics


# ---------------------------------------------------------------------------
# TensorFlow-dependent model tests (AI-001, AI-002, AI-009)
# ---------------------------------------------------------------------------


class TestTensorFlowModels:
    """Tests for TensorFlow-dependent model interfaces (blocked)."""

    def test_tf_models_creatable(self) -> None:
        """TF models should be creatable but untrained."""
        for mid in ("AI-001", "AI-002", "AI-009"):
            model = create_model(mid)
            assert isinstance(model, TensorFlowModelBase)
            assert not model.is_trained
            assert model.training_metadata is None

    def test_tf_train_raises(self) -> None:
        """TF models now train on synthetic data (TensorFlow installed)."""
        for mid in ("AI-001", "AI-002", "AI-009"):
            model = create_model(mid, random_seed=42, sequence_length=3, epochs=2, batch_size=8)
            X = np.random.default_rng(42).normal(size=(40, 3))
            y = np.random.default_rng(42).normal(size=40)
            model.train(X=X, y=y, feature_names=["a", "b", "c"], target_name="t")
            assert model.is_trained is True
            preds = np.asarray(model.predict(X).predictions)
            assert preds.ndim == 1 and len(preds) > 0
            assert np.all(np.isfinite(preds))

    def test_tf_predict_raises(self) -> None:
        """TF model predict before training still raises DataPrepError."""
        for mid in ("AI-001", "AI-002", "AI-009"):
            model = create_model(mid)
            X = np.random.default_rng(42).normal(size=(5, 3))
            with pytest.raises(DataPrepError):
                model.predict(X)

    def test_tf_blocker_documented(self) -> None:
        """TF models are implementation-ready with no blocker (TF installed)."""
        status = get_available_models()
        for mid in ("AI-001", "AI-002", "AI-009"):
            assert status[mid]["implementation_ready"] is True
            assert status[mid]["blocker"] is None


# ---------------------------------------------------------------------------
# XGBoost-dependent model tests (AI-004, AI-006)
# ---------------------------------------------------------------------------


class TestXGBoostModels:
    """Tests for XGBoost-dependent model interfaces (blocked)."""

    def test_xgb_models_creatable(self) -> None:
        """XGB models should be creatable but untrained."""
        for mid in ("AI-004", "AI-006"):
            model = create_model(mid)
            assert isinstance(model, XGBoostModelBase)
            assert not model.is_trained

    def test_xgb_train_raises(self) -> None:
        """XGB models now train on synthetic data (XGBoost installed)."""
        for mid in ("AI-004", "AI-006"):
            model = create_model(mid, random_seed=42, n_estimators=10, max_depth=3)
            X = np.random.default_rng(42).normal(size=(40, 3))
            y = np.random.default_rng(42).normal(size=40)
            model.train(X=X, y=y, feature_names=["a", "b", "c"], target_name="t")
            assert model.is_trained is True
            preds = np.asarray(model.predict(X).predictions)
            assert preds.ndim == 1 and len(preds) > 0
            assert np.all(np.isfinite(preds))

    def test_xgb_predict_raises(self) -> None:
        """XGB model predict before training still raises DataPrepError."""
        for mid in ("AI-004", "AI-006"):
            model = create_model(mid)
            X = np.random.default_rng(42).normal(size=(5, 3))
            with pytest.raises(DataPrepError):
                model.predict(X)

    def test_xgb_blocker_documented(self) -> None:
        """XGB models are implementation-ready with no blocker (XGBoost installed)."""
        status = get_available_models()
        for mid in ("AI-004", "AI-006"):
            assert status[mid]["implementation_ready"] is True
            assert status[mid]["blocker"] is None


# ---------------------------------------------------------------------------
# Training metadata tests
# ---------------------------------------------------------------------------


class TestTrainingMetadata:
    """Tests for training metadata and provenance."""

    def test_training_metadata_to_dict(self) -> None:
        """TrainingMetadata.to_dict should include all fields."""
        metadata = TrainingMetadata(
            model_id="AI-003",
            model_name="Random Forest",
            category="runoff_modelling",
            framework="scikit-learn",
            training_status=TrainingStatus.TRAINED,
            trained_at="2024-01-01T00:00:00",
            random_seed=42,
            n_training_samples=80,
            n_validation_samples=10,
            n_test_samples=10,
            n_features=5,
            feature_names=["f1", "f2", "f3", "f4", "f5"],
            target_name="runoff",
            split_method="temporal",
            hyperparameters={"n_estimators": 100},
            training_metrics={"r2": 0.85},
            validation_metrics={"r2": 0.82},
            test_metrics={"r2": 0.80},
            data_sources=["IMD", "NBSS&LUP", "SRTM DEM"],
            data_requirements_met=True,
            is_trained=True,
        )
        d = metadata.to_dict()
        assert d["model_id"] == "AI-003"
        assert d["is_trained"] is True
        assert d["data_requirements_met"] is True
        assert d["n_training_samples"] == 80


# ---------------------------------------------------------------------------
# Model result tests
# ---------------------------------------------------------------------------


class TestModelResult:
    """Tests for ModelResult."""

    def test_model_result_to_dict(self) -> None:
        """ModelResult.to_dict should include all fields."""
        result = ModelResult(
            model_id="AI-003",
            model_name="Random Forest",
            predictions=np.array([1.0, 2.0, 3.0]),
            targets=np.array([1.1, 2.1, 2.9]),
            metrics={"r2": 0.95},
            is_trained=True,
            is_simulated=False,
        )
        d = result.to_dict()
        assert d["model_id"] == "AI-003"
        assert d["predictions"] == [1.0, 2.0, 3.0]
        assert d["targets"] == [1.1, 2.1, 2.9]
        assert d["metrics"] == {"r2": 0.95}
        assert d["is_trained"] is True
        assert d["is_simulated"] is False
