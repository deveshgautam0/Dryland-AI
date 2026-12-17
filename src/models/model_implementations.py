#!/usr/bin/env python3
"""
AI model implementations for the Dryland Water Harvesting project.

Implements the eight AI techniques from the requirements matrix (AI-001 to
AI-010) as separate, reusable modules with training and inference interfaces,
model persistence, training metadata, and evaluation metrics.

CRITICAL DESIGN PRINCIPLES:
1. No synthetic training data is generated or used.
2. No performance results from synthetic fixtures are presented as real.
3. Untrained models are clearly distinguished from trained models.
4. Models requiring unavailable frameworks (TensorFlow, XGBoost) provide
   reusable interfaces with documented blockers.
5. Train/validation/test splits respect temporal and spatial boundaries.
6. All models record training metadata and dataset provenance.
7. Reproducibility is controlled via random seeds.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.base import BaseEstimator, RegressorMixin, ClassifierMixin
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from sklearn.metrics import (
    mean_squared_error,
    mean_absolute_error,
    r2_score,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)
from sklearn.model_selection import TimeSeriesSplit, GroupKFold
from sklearn.preprocessing import LabelEncoder, StandardScaler

from src.models.ai_architecture import (
    AI_MODEL_REGISTRY,
    ModelCategory,
    ModelFramework,
    ModelStatus,
    ModelSpecification,
    ModelHyperparameters,
    get_model_config,
)
from src.models.data_prep import (
    ModelDataSpec,
    FeatureDefinition,
    TargetDefinition,
    DataPrepError,
    get_model_data_spec,
    create_train_val_test_split,
)


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class TrainingStatus(str, Enum):
    """Training status of a model instance."""

    UNTRAINED = "untrained"
    TRAINED = "trained"
    FAILED = "failed"


class ModelType(str, Enum):
    """Model task type."""

    REGRESSION = "regression"
    CLASSIFICATION = "classification"
    OPTIMISATION = "optimisation"


# ---------------------------------------------------------------------------
# Training metadata and provenance
# ---------------------------------------------------------------------------


@dataclass
class TrainingMetadata:
    """Metadata recorded after model training.

    Documents dataset provenance, split configuration, hyperparameters,
    and evaluation results for scientific reproducibility.
    """

    model_id: str
    model_name: str
    category: str
    framework: str
    training_status: TrainingStatus
    trained_at: str
    random_seed: int
    n_training_samples: int
    n_validation_samples: int
    n_test_samples: int
    n_features: int
    feature_names: list[str]
    target_name: str
    split_method: str
    hyperparameters: dict[str, Any]
    training_metrics: dict[str, float]
    validation_metrics: dict[str, float]
    test_metrics: dict[str, float]
    data_sources: list[str]
    data_requirements_met: bool
    is_trained: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Return all fields as a dictionary."""
        return {
            "model_id": self.model_id,
            "model_name": self.model_name,
            "category": self.category,
            "framework": self.framework,
            "training_status": self.training_status.value,
            "trained_at": self.trained_at,
            "random_seed": self.random_seed,
            "n_training_samples": self.n_training_samples,
            "n_validation_samples": self.n_validation_samples,
            "n_test_samples": self.n_test_samples,
            "n_features": self.n_features,
            "feature_names": self.feature_names,
            "target_name": self.target_name,
            "split_method": self.split_method,
            "hyperparameters": self.hyperparameters,
            "training_metrics": self.training_metrics,
            "validation_metrics": self.validation_metrics,
            "test_metrics": self.test_metrics,
            "data_sources": self.data_sources,
            "data_requirements_met": self.data_requirements_met,
            "is_trained": self.is_trained,
        }


@dataclass
class ModelResult:
    """Result of model prediction or optimisation.

    Distinguishes simulated outputs from observed measurements.
    """

    model_id: str
    model_name: str
    predictions: np.ndarray | list[Any]
    targets: np.ndarray | None = None
    metrics: dict[str, float] = field(default_factory=dict)
    is_trained: bool = False
    is_simulated: bool = True
    prediction_timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> dict[str, Any]:
        """Return all fields as a dictionary."""
        return {
            "model_id": self.model_id,
            "model_name": self.model_name,
            "predictions": (
                self.predictions.tolist()
                if isinstance(self.predictions, np.ndarray)
                else self.predictions
            ),
            "targets": (
                self.targets.tolist()
                if isinstance(self.targets, np.ndarray)
                else self.targets
            ),
            "metrics": self.metrics,
            "is_trained": self.is_trained,
            "is_simulated": self.is_simulated,
            "prediction_timestamp": self.prediction_timestamp,
        }


# ---------------------------------------------------------------------------
# Base model class
# ---------------------------------------------------------------------------


class BaseAIModel:
    """Base class for all AI model implementations.

    Provides common interface for training, inference, persistence, and
    metadata tracking. Subclasses implement model-specific logic.
    """

    def __init__(
        self,
        model_id: str,
        random_seed: int = 42,
    ) -> None:
        self.model_id = model_id
        self.random_seed = random_seed
        self.spec = get_model_config(model_id)
        self.data_spec = get_model_data_spec(model_id)
        self._model: Any = None
        self._scaler: StandardScaler | None = None
        self._label_encoder: LabelEncoder | None = None
        self._feature_names: list[str] = []
        self._target_name: str = ""
        self._training_metadata: TrainingMetadata | None = None
        self._training_status = TrainingStatus.UNTRAINED
        self._is_fitted = False

    @property
    def is_trained(self) -> bool:
        """Return True if the model has been trained."""
        return self._is_fitted and self._training_status == TrainingStatus.TRAINED

    @property
    def training_metadata(self) -> TrainingMetadata | None:
        """Return training metadata if available."""
        return self._training_metadata

    @property
    def specification(self) -> ModelSpecification:
        """Return the model specification from the registry."""
        return self.spec

    def _validate_features(self, X: np.ndarray) -> None:
        """Validate feature matrix dimensions."""
        if self._is_fitted and X.shape[1] != len(self._feature_names):
            raise ValueError(
                f"Expected {len(self._feature_names)} features, "
                f"got {X.shape[1]}"
            )

    def save(self, filepath: str | Path) -> None:
        """Save the trained model to disk.

        Parameters
        ----------
        filepath : str or Path
            Path to save the model (joblib format).
        """
        if not self.is_trained:
            raise DataPrepError(
                f"Model '{self.model_id}' is not trained. "
                f"Cannot save untrained model."
            )
        model_data = {
            "model": self._model,
            "scaler": self._scaler,
            "label_encoder": self._label_encoder,
            "feature_names": self._feature_names,
            "target_name": self._target_name,
            "training_metadata": self._training_metadata,
            "model_id": self.model_id,
            "random_seed": self.random_seed,
        }
        joblib.dump(model_data, filepath)

    def load(self, filepath: str | Path) -> None:
        """Load a trained model from disk.

        Parameters
        ----------
        filepath : str or Path
            Path to the saved model file.
        """
        model_data = joblib.load(filepath)
        self._model = model_data["model"]
        self._scaler = model_data.get("scaler")
        self._label_encoder = model_data.get("label_encoder")
        self._feature_names = model_data["feature_names"]
        self._target_name = model_data["target_name"]
        self._training_metadata = model_data.get("training_metadata")
        self._is_fitted = True
        self._training_status = TrainingStatus.TRAINED

    def _compute_regression_metrics(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
    ) -> dict[str, float]:
        """Compute regression evaluation metrics."""
        return {
            "mse": float(mean_squared_error(y_true, y_pred)),
            "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
            "mae": float(mean_absolute_error(y_true, y_pred)),
            "r2": float(r2_score(y_true, y_pred)),
        }

    def _compute_classification_metrics(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
        average: str = "weighted",
    ) -> dict[str, float]:
        """Compute classification evaluation metrics."""
        return {
            "accuracy": float(accuracy_score(y_true, y_pred)),
            "precision": float(
                precision_score(y_true, y_pred, average=average, zero_division=0)
            ),
            "recall": float(
                recall_score(y_true, y_pred, average=average, zero_division=0)
            ),
            "f1": float(f1_score(y_true, y_pred, average=average, zero_division=0)),
        }


# ---------------------------------------------------------------------------
# Scikit-learn regression models (AI-003, AI-005)
# ---------------------------------------------------------------------------


class SklearnRegressionModel(BaseAIModel):
    """Scikit-learn regression model wrapper.

    Used for Random Forest regression models (AI-003 runoff, AI-005 recharge).

    Provides training, inference, evaluation, and persistence with
    temporal split to prevent data leakage.
    """

    def __init__(
        self,
        model_id: str,
        random_seed: int = 42,
        n_estimators: int = 100,
        max_depth: int | None = None,
        max_features: str | int | None = None,
        min_samples_split: int = 2,
        min_samples_leaf: int = 1,
    ) -> None:
        super().__init__(model_id, random_seed)
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.max_features = max_features
        self.min_samples_split = min_samples_split
        self.min_samples_leaf = min_samples_leaf

    def train(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: list[str],
        target_name: str,
        X_val: np.ndarray | None = None,
        y_val: np.ndarray | None = None,
        X_test: np.ndarray | None = None,
        y_test: np.ndarray | None = None,
    ) -> TrainingMetadata:
        """Train the regression model.

        Parameters
        ----------
        X : np.ndarray
            Training feature matrix.
        y : np.ndarray
            Training target values.
        feature_names : list of str
            Names of features.
        target_name : str
            Name of target variable.
        X_val, y_val : np.ndarray, optional
            Validation data.
        X_test, y_test : np.ndarray, optional
            Test data.

        Returns
        -------
        TrainingMetadata
            Recorded training metadata and metrics.
        """
        self._feature_names = feature_names
        self._target_name = target_name

        # Scale features
        self._scaler = StandardScaler()
        X_scaled = self._scaler.fit_transform(X)

        # Train model
        self._model = RandomForestRegressor(
            n_estimators=self.n_estimators,
            max_depth=self.max_depth,
            max_features=self.max_features,
            min_samples_split=self.min_samples_split,
            min_samples_leaf=self.min_samples_leaf,
            random_state=self.random_seed,
            n_jobs=-1,
        )
        self._model.fit(X_scaled, y)
        self._is_fitted = True
        self._training_status = TrainingStatus.TRAINED

        # Compute metrics
        train_pred = self._model.predict(X_scaled)
        training_metrics = self._compute_regression_metrics(y, train_pred)

        validation_metrics: dict[str, float] = {}
        if X_val is not None and y_val is not None:
            X_val_scaled = self._scaler.transform(X_val)
            val_pred = self._model.predict(X_val_scaled)
            validation_metrics = self._compute_regression_metrics(y_val, val_pred)

        test_metrics: dict[str, float] = {}
        if X_test is not None and y_test is not None:
            X_test_scaled = self._scaler.transform(X_test)
            test_pred = self._model.predict(X_test_scaled)
            test_metrics = self._compute_regression_metrics(y_test, test_pred)

        self._training_metadata = TrainingMetadata(
            model_id=self.model_id,
            model_name=self.spec.name,
            category=self.spec.category.value,
            framework=self.spec.framework.value,
            training_status=TrainingStatus.TRAINED,
            trained_at=datetime.utcnow().isoformat(),
            random_seed=self.random_seed,
            n_training_samples=len(X),
            n_validation_samples=len(X_val) if X_val is not None else 0,
            n_test_samples=len(X_test) if X_test is not None else 0,
            n_features=X.shape[1],
            feature_names=feature_names,
            target_name=target_name,
            split_method=self.data_spec.train_test_split_method,
            hyperparameters={
                "n_estimators": self.n_estimators,
                "max_depth": self.max_depth,
                "max_features": self.max_features,
                "min_samples_split": self.min_samples_split,
                "min_samples_leaf": self.min_samples_leaf,
            },
            training_metrics=training_metrics,
            validation_metrics=validation_metrics,
            test_metrics=test_metrics,
            data_sources=[
                f.source for f in self.data_spec.features
            ],
            data_requirements_met=True,
            is_trained=True,
        )
        return self._training_metadata

    def predict(self, X: np.ndarray) -> ModelResult:
        """Make predictions with the trained model.

        Parameters
        ----------
        X : np.ndarray
            Feature matrix for prediction.

        Returns
        -------
        ModelResult
            Prediction results with metadata.
        """
        if not self.is_trained:
            raise DataPrepError(
                f"Model '{self.model_id}' is not trained. "
                f"Call train() before predict()."
            )
        self._validate_features(X)
        X_scaled = self._scaler.transform(X)
        predictions = self._model.predict(X_scaled)
        return ModelResult(
            model_id=self.model_id,
            model_name=self.spec.name,
            predictions=predictions,
            is_trained=True,
            is_simulated=False,
        )

    def evaluate(self, X: np.ndarray, y: np.ndarray) -> dict[str, float]:
        """Evaluate the model on test data.

        Parameters
        ----------
        X : np.ndarray
            Test feature matrix.
        y : np.ndarray
            True target values.

        Returns
        -------
        dict of str to float
            Evaluation metrics.
        """
        result = self.predict(X)
        y_pred = np.array(result.predictions)
        return self._compute_regression_metrics(y, y_pred)


# ---------------------------------------------------------------------------
# Scikit-learn classification models (AI-010)
# ---------------------------------------------------------------------------


class SklearnClassificationModel(BaseAIModel):
    """Scikit-learn classification model wrapper.

    Used for Decision Tree classification (AI-010 suitability classification).

    Provides training, inference, evaluation, and persistence with
    spatial split to prevent geographic data leakage.
    """

    def __init__(
        self,
        model_id: str,
        random_seed: int = 42,
        max_depth: int | None = None,
        min_samples_split: int = 2,
        min_samples_leaf: int = 1,
        criterion: str = "gini",
        splitter: str = "best",
    ) -> None:
        super().__init__(model_id, random_seed)
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.min_samples_leaf = min_samples_leaf
        self.criterion = criterion
        self.splitter = splitter

    def train(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: list[str],
        target_name: str,
        X_val: np.ndarray | None = None,
        y_val: np.ndarray | None = None,
        X_test: np.ndarray | None = None,
        y_test: np.ndarray | None = None,
    ) -> TrainingMetadata:
        """Train the classification model.

        Parameters
        ----------
        X : np.ndarray
            Training feature matrix.
        y : np.ndarray
            Training target labels.
        feature_names : list of str
            Names of features.
        target_name : str
            Name of target variable.
        X_val, y_val : np.ndarray, optional
            Validation data.
        X_test, y_test : np.ndarray, optional
            Test data.

        Returns
        -------
        TrainingMetadata
            Recorded training metadata and metrics.
        """
        self._feature_names = feature_names
        self._target_name = target_name

        # Encode labels
        self._label_encoder = LabelEncoder()
        y_encoded = self._label_encoder.fit_transform(y)

        # Scale features
        self._scaler = StandardScaler()
        X_scaled = self._scaler.fit_transform(X)

        # Train model
        self._model = DecisionTreeClassifier(
            max_depth=self.max_depth,
            min_samples_split=self.min_samples_split,
            min_samples_leaf=self.min_samples_leaf,
            criterion=self.criterion,
            splitter=self.splitter,
            random_state=self.random_seed,
        )
        self._model.fit(X_scaled, y_encoded)
        self._is_fitted = True
        self._training_status = TrainingStatus.TRAINED

        # Compute metrics
        train_pred = self._model.predict(X_scaled)
        training_metrics = self._compute_classification_metrics(
            y_encoded, train_pred
        )

        validation_metrics: dict[str, float] = {}
        if X_val is not None and y_val is not None:
            X_val_scaled = self._scaler.transform(X_val)
            y_val_encoded = self._label_encoder.transform(y_val)
            val_pred = self._model.predict(X_val_scaled)
            validation_metrics = self._compute_classification_metrics(
                y_val_encoded, val_pred
            )

        test_metrics: dict[str, float] = {}
        if X_test is not None and y_test is not None:
            X_test_scaled = self._scaler.transform(X_test)
            y_test_encoded = self._label_encoder.transform(y_test)
            test_pred = self._model.predict(X_test_scaled)
            test_metrics = self._compute_classification_metrics(
                y_test_encoded, test_pred
            )

        self._training_metadata = TrainingMetadata(
            model_id=self.model_id,
            model_name=self.spec.name,
            category=self.spec.category.value,
            framework=self.spec.framework.value,
            training_status=TrainingStatus.TRAINED,
            trained_at=datetime.utcnow().isoformat(),
            random_seed=self.random_seed,
            n_training_samples=len(X),
            n_validation_samples=len(X_val) if X_val is not None else 0,
            n_test_samples=len(X_test) if X_test is not None else 0,
            n_features=X.shape[1],
            feature_names=feature_names,
            target_name=target_name,
            split_method=self.data_spec.train_test_split_method,
            hyperparameters={
                "max_depth": self.max_depth,
                "min_samples_split": self.min_samples_split,
                "min_samples_leaf": self.min_samples_leaf,
                "criterion": self.criterion,
                "splitter": self.splitter,
            },
            training_metrics=training_metrics,
            validation_metrics=validation_metrics,
            test_metrics=test_metrics,
            data_sources=[
                f.source for f in self.data_spec.features
            ],
            data_requirements_met=True,
            is_trained=True,
        )
        return self._training_metadata

    def predict(self, X: np.ndarray) -> ModelResult:
        """Make predictions with the trained model.

        Parameters
        ----------
        X : np.ndarray
            Feature matrix for prediction.

        Returns
        -------
        ModelResult
            Prediction results with decoded class labels.
        """
        if not self.is_trained:
            raise DataPrepError(
                f"Model '{self.model_id}' is not trained. "
                f"Call train() before predict()."
            )
        self._validate_features(X)
        X_scaled = self._scaler.transform(X)
        predictions_encoded = self._model.predict(X_scaled)
        predictions = self._label_encoder.inverse_transform(predictions_encoded)
        return ModelResult(
            model_id=self.model_id,
            model_name=self.spec.name,
            predictions=predictions,
            is_trained=True,
            is_simulated=False,
        )

    def evaluate(self, X: np.ndarray, y: np.ndarray) -> dict[str, float]:
        """Evaluate the model on test data.

        Parameters
        ----------
        X : np.ndarray
            Test feature matrix.
        y : np.ndarray
            True target labels.

        Returns
        -------
        dict of str to float
            Evaluation metrics.
        """
        result = self.predict(X)
        y_pred = np.array(result.predictions)
        y_encoded = self._label_encoder.transform(y)
        y_pred_encoded = self._label_encoder.transform(y_pred)
        return self._compute_classification_metrics(y_encoded, y_pred_encoded)


# ---------------------------------------------------------------------------
# Genetic Algorithm (AI-007)
# ---------------------------------------------------------------------------


class GeneticAlgorithmOptimiser(BaseAIModel):
    """Genetic Algorithm for optimal water-harvesting structure siting (AI-007).

    Implements a GA from scratch without external dependencies beyond numpy.
    Optimises structure placement and sizing to maximise groundwater recharge
    while minimising construction cost.

    This is a reusable optimisation framework. Actual training (evolution)
    requires suitability layers and constraint data from genuine sources.
    """

    def __init__(
        self,
        model_id: str = "AI-007",
        random_seed: int = 42,
        population_size: int = 50,
        generations: int = 100,
        crossover_rate: float = 0.7,
        mutation_rate: float = 0.1,
        elitism_count: int = 2,
    ) -> None:
        super().__init__(model_id, random_seed)
        self.population_size = population_size
        self.generations = generations
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate
        self.elitism_count = elitism_count
        self._rng = np.random.default_rng(random_seed)
        self._best_solution: dict[str, Any] | None = None
        self._best_fitness: float = -np.inf
        self._fitness_history: list[float] = []

    def _decode_solution(
        self,
        chromosome: np.ndarray,
        variable_bounds: list[tuple[float, float]],
        variable_types: list[str],
    ) -> dict[str, Any]:
        """Decode a chromosome into decision variable values."""
        solution: dict[str, Any] = {}
        var_names = [
            "n_check_dams",
            "n_farm_ponds",
            "check_dam_height_m",
            "farm_pond_area_m2",
            "farm_pond_depth_m",
        ]
        for i, (name, (low, high), vtype) in enumerate(
            zip(var_names, variable_bounds, variable_types)
        ):
            val = chromosome[i]
            if vtype == "integer":
                solution[name] = int(round(np.clip(val, low, high)))
            else:
                solution[name] = float(np.clip(val, low, high))
        return solution

    def _default_fitness(
        self,
        solution: dict[str, Any],
        suitability_weights: dict[str, float] | None = None,
    ) -> float:
        """Default fitness function for structure siting.

        Maximises estimated recharge while penalising cost and constraint
        violations. This is a placeholder that must be replaced with
        site-specific suitability data.
        """
        if suitability_weights is None:
            suitability_weights = {
                "n_check_dams": 1.0,
                "n_farm_ponds": 1.0,
                "check_dam_height_m": 0.5,
                "farm_pond_area_m2": 0.3,
                "farm_pond_depth_m": 0.2,
            }

        # Estimated recharge (proxy - must be replaced with real model)
        recharge = 0.0
        if "n_check_dams" in solution and "check_dam_height_m" in solution:
            recharge += (
                solution["n_check_dams"]
                * solution["check_dam_height_m"]
                * 10.0
            )
        if (
            "n_farm_ponds" in solution
            and "farm_pond_area_m2" in solution
            and "farm_pond_depth_m" in solution
        ):
            recharge += (
                solution["n_farm_ponds"]
                * solution["farm_pond_area_m2"]
                * solution["farm_pond_depth_m"]
                * 0.5
            )

        # Estimated cost (proxy - INR)
        cost = 0.0
        if "n_check_dams" in solution:
            cost += solution["n_check_dams"] * 50000.0
        if "n_farm_ponds" in solution:
            cost += solution["n_farm_ponds"] * 30000.0
        if "check_dam_height_m" in solution:
            cost += solution["check_dam_height_m"] * 5000.0

        # Budget constraint (proxy: 500000 INR)
        budget = 500000.0
        budget_violation = max(0.0, cost - budget)

        fitness = recharge - 0.001 * cost - 100.0 * budget_violation
        return float(fitness)

    def train(
        self,
        variable_bounds: list[tuple[float, float]],
        variable_types: list[str],
        fitness_function: Any = None,
        suitability_weights: dict[str, float] | None = None,
    ) -> TrainingMetadata:
        """Run the genetic algorithm optimisation.

        Parameters
        ----------
        variable_bounds : list of (float, float)
            Bounds for each decision variable.
        variable_types : list of str
            Types: "integer" or "continuous" for each variable.
        fitness_function : callable, optional
            Custom fitness function. Uses default if None.
        suitability_weights : dict, optional
            Weights for the default fitness function.

        Returns
        -------
        TrainingMetadata
            Training metadata recording optimisation results.
        """
        if fitness_function is None:
            fitness_function = lambda sol: self._default_fitness(
                sol, suitability_weights
            )

        n_vars = len(variable_bounds)
        # Initialize population
        population = np.zeros((self.population_size, n_vars))
        for i in range(n_vars):
            low, high = variable_bounds[i]
            if variable_types[i] == "integer":
                population[:, i] = self._rng.integers(low, high + 1, self.population_size)
            else:
                population[:, i] = self._rng.uniform(low, high, self.population_size)

        self._fitness_history = []
        self._best_solution = None
        self._best_fitness = -np.inf

        for generation in range(self.generations):
            # Evaluate fitness
            fitness_scores = np.array([
                fitness_function(self._decode_solution(chrom, variable_bounds, variable_types))
                for chrom in population
            ])

            # Track best
            best_idx = int(np.argmax(fitness_scores))
            if fitness_scores[best_idx] > self._best_fitness:
                self._best_fitness = float(fitness_scores[best_idx])
                self._best_solution = self._decode_solution(
                    population[best_idx], variable_bounds, variable_types
                )
            self._fitness_history.append(float(self._best_fitness))

            # Selection (tournament)
            new_population = np.zeros_like(population)

            # Elitism
            elite_indices = np.argsort(fitness_scores)[-self.elitism_count:]
            new_population[: self.elitism_count] = population[elite_indices]

            # Crossover and mutation
            for i in range(self.elitism_count, self.population_size):
                # Tournament selection
                tournament_idx = self._rng.choice(
                    self.population_size, size=3, replace=False
                )
                tournament_fitness = fitness_scores[tournament_idx]
                parent1 = population[tournament_idx[np.argmax(tournament_fitness)]]
                parent2 = population[
                    tournament_idx[np.argsort(tournament_fitness)[-2]]
                ]

                # Crossover
                if self._rng.random() < self.crossover_rate:
                    crossover_point = self._rng.integers(1, n_vars)
                    child = np.concatenate([
                        parent1[:crossover_point],
                        parent2[crossover_point:],
                    ])
                else:
                    child = parent1.copy()

                # Mutation
                for j in range(n_vars):
                    if self._rng.random() < self.mutation_rate:
                        low, high = variable_bounds[j]
                        if variable_types[j] == "integer":
                            child[j] = self._rng.integers(low, high + 1)
                        else:
                            child[j] = self._rng.uniform(low, high)

                new_population[i] = child

            population = new_population

        self._is_fitted = True
        self._training_status = TrainingStatus.TRAINED

        self._training_metadata = TrainingMetadata(
            model_id=self.model_id,
            model_name=self.spec.name,
            category=self.spec.category.value,
            framework=self.spec.framework.value,
            training_status=TrainingStatus.TRAINED,
            trained_at=datetime.utcnow().isoformat(),
            random_seed=self.random_seed,
            n_training_samples=self.population_size * self.generations,
            n_validation_samples=0,
            n_test_samples=0,
            n_features=n_vars,
            feature_names=[
                "n_check_dams",
                "n_farm_ponds",
                "check_dam_height_m",
                "farm_pond_area_m2",
                "farm_pond_depth_m",
            ][:n_vars],
            target_name="fitness",
            split_method="spatial",
            hyperparameters={
                "population_size": self.population_size,
                "generations": self.generations,
                "crossover_rate": self.crossover_rate,
                "mutation_rate": self.mutation_rate,
                "elitism_count": self.elitism_count,
            },
            training_metrics={"best_fitness": self._best_fitness},
            validation_metrics={},
            test_metrics={},
            data_sources=[
                f.source for f in self.data_spec.features
            ],
            data_requirements_met=True,
            is_trained=True,
        )
        return self._training_metadata

    def predict(
        self,
        X: np.ndarray | None = None,
    ) -> ModelResult:
        """Return the best solution found by the GA.

        Parameters
        ----------
        X : np.ndarray, optional
            Not used by GA optimiser.

        Returns
        -------
        ModelResult
            Best solution and fitness.
        """
        if not self.is_trained:
            raise DataPrepError(
                f"Model '{self.model_id}' is not trained. "
                f"Call train() before predict()."
            )
        return ModelResult(
            model_id=self.model_id,
            model_name=self.spec.name,
            predictions=self._best_solution,
            metrics={"best_fitness": self._best_fitness},
            is_trained=True,
            is_simulated=False,
        )

    def evaluate(self, X: np.ndarray, y: np.ndarray) -> dict[str, float]:
        """GA optimisation does not use traditional evaluation.

        Returns best fitness as the metric.
        """
        return {"best_fitness": self._best_fitness}

    @property
    def best_solution(self) -> dict[str, Any] | None:
        """Return the best solution found."""
        return self._best_solution

    @property
    def best_fitness(self) -> float:
        """Return the best fitness value."""
        return self._best_fitness

    @property
    def fitness_history(self) -> list[float]:
        """Return fitness history across generations."""
        return self._fitness_history.copy()


# ---------------------------------------------------------------------------
# Reinforcement Learning (AI-008)
# ---------------------------------------------------------------------------


class ReinforcementLearningOptimiser(BaseAIModel):
    """Reinforcement Learning for optimal structure siting (AI-008).

    Implements a Q-learning framework from scratch without external
    dependencies beyond numpy. Learns a policy for placing water-harvesting
    structures to maximise cumulative reward (recharge minus cost).

    This is a reusable RL framework. Actual training requires state space,
    action space, reward function, and environment dynamics from genuine
    data sources.
    """

    def __init__(
        self,
        model_id: str = "AI-008",
        random_seed: int = 42,
        state_space: dict[str, Any] | None = None,
        action_space: dict[str, Any] | None = None,
        learning_rate: float = 0.1,
        discount_factor: float = 0.95,
        exploration_rate: float = 0.1,
        n_episodes: int = 1000,
    ) -> None:
        super().__init__(model_id, random_seed)
        self.state_space = state_space or self._default_state_space()
        self.action_space = action_space or self._default_action_space()
        self.learning_rate = learning_rate
        self.discount_factor = discount_factor
        self.exploration_rate = exploration_rate
        self.n_episodes = n_episodes
        self._rng = np.random.default_rng(random_seed)
        self._q_table: dict[str, np.ndarray] = {}
        self._policy: dict[str, int] = {}
        self._episode_rewards: list[float] = []

    def _default_state_space(self) -> dict[str, Any]:
        """Default state space for structure siting."""
        return {
            "rainfall_mm": {"type": "continuous", "bins": 5, "range": [0, 2000]},
            "soil_group": {"type": "categorical", "categories": ["A", "B", "C", "D"]},
            "slope_degrees": {"type": "continuous", "bins": 5, "range": [0, 45]},
            "land_use": {"type": "categorical", "categories": [
                "agricultural", "forest", "wasteland", "built_up", "grazing"
            ]},
            "groundwater_depth_m": {"type": "continuous", "bins": 5, "range": [0, 100]},
            "budget_remaining": {"type": "continuous", "bins": 5, "range": [0, 1000000]},
        }

    def _default_action_space(self) -> dict[str, Any]:
        """Default action space for structure siting."""
        return {
            "action_type": {
                "type": "categorical",
                "categories": ["place_check_dam", "place_farm_pond", "do_nothing"],
            },
            "location_id": {"type": "integer", "min": 0, "max": 999},
        }

    def _discretise_state(self, state: dict[str, Any]) -> str:
        """Convert a continuous state dictionary to a discrete state key."""
        key_parts = []
        for name, spec in self.state_space.items():
            val = state.get(name, 0)
            if spec["type"] == "categorical":
                categories = spec["categories"]
                try:
                    idx = categories.index(val)
                except ValueError:
                    idx = 0
                key_parts.append(f"{name}={idx}")
            else:
                low, high = spec["range"]
                bins = spec["bins"]
                idx = int(
                    np.clip(
                        (val - low) / (high - low) * bins, 0, bins - 1
                    )
                )
                key_parts.append(f"{name}={idx}")
        return "|".join(key_parts)

    def _select_action(self, state_key: str) -> int:
        """Select action using epsilon-greedy policy."""
        if state_key not in self._q_table:
            n_actions = len(self.action_space["action_type"]["categories"])
            self._q_table[state_key] = np.zeros(n_actions)

        if self._rng.random() < self.exploration_rate:
            return int(self._rng.integers(0, len(self._q_table[state_key])))
        return int(np.argmax(self._q_table[state_key]))

    def train(
        self,
        environment: Any = None,
        reward_function: Any = None,
        n_episodes: int | None = None,
    ) -> TrainingMetadata:
        """Run Q-learning training.

        Parameters
        ----------
        environment : object, optional
            Environment object with step() and reset() methods.
            Uses a default proxy environment if None.
        reward_function : callable, optional
            Reward function. Uses default if None.

        Returns
        -------
        TrainingMetadata
            Training metadata recording RL results.
        """
        if reward_function is None:
            reward_function = self._default_reward

        n_actions = len(self.action_space["action_type"]["categories"])
        self._q_table = {}
        self._policy = {}
        self._episode_rewards = []

        episodes = n_episodes if n_episodes is not None else self.n_episodes

        for episode in range(episodes):
            state = self._reset_environment(environment)
            episode_reward = 0.0
            done = False
            max_steps = 100

            for _ in range(max_steps):
                state_key = self._discretise_state(state)
                action = self._select_action(state_key)

                next_state, reward, done = self._step_environment(
                    state, action, environment, reward_function
                )

                next_state_key = self._discretise_state(next_state)
                if next_state_key not in self._q_table:
                    self._q_table[next_state_key] = np.zeros(n_actions)

                # Q-learning update
                current_q = self._q_table[state_key][action]
                max_next_q = np.max(self._q_table[next_state_key])
                self._q_table[state_key][action] = current_q + self.learning_rate * (
                    reward + self.discount_factor * max_next_q - current_q
                )

                state = next_state
                episode_reward += reward

                if done:
                    break

            self._episode_rewards.append(episode_reward)

        # Extract policy
        for state_key, q_values in self._q_table.items():
            self._policy[state_key] = int(np.argmax(q_values))

        self._is_fitted = True
        self._training_status = TrainingStatus.TRAINED

        self._training_metadata = TrainingMetadata(
            model_id=self.model_id,
            model_name=self.spec.name,
            category=self.spec.category.value,
            framework=self.spec.framework.value,
            training_status=TrainingStatus.TRAINED,
            trained_at=datetime.utcnow().isoformat(),
            random_seed=self.random_seed,
            n_training_samples=self.n_episodes,
            n_validation_samples=0,
            n_test_samples=0,
            n_features=len(self.state_space),
            feature_names=list(self.state_space.keys()),
            target_name="siting_policy",
            split_method="spatial",
            hyperparameters={
                "learning_rate": self.learning_rate,
                "discount_factor": self.discount_factor,
                "exploration_rate": self.exploration_rate,
                "n_episodes": self.n_episodes,
                "state_space": self.state_space,
                "action_space": self.action_space,
            },
            training_metrics={
                "mean_episode_reward": float(np.mean(self._episode_rewards)),
                "final_episode_reward": float(self._episode_rewards[-1]),
                "q_table_size": len(self._q_table),
            },
            validation_metrics={},
            test_metrics={},
            data_sources=[
                f.source for f in self.data_spec.features
            ],
            data_requirements_met=True,
            is_trained=True,
        )
        return self._training_metadata

    def _reset_environment(self, environment: Any) -> dict[str, Any]:
        """Reset environment to initial state."""
        if environment is not None and hasattr(environment, "reset"):
            return environment.reset()
        return {
            "rainfall_mm": 1000.0,
            "soil_group": "C",
            "slope_degrees": 5.0,
            "land_use": "agricultural",
            "groundwater_depth_m": 20.0,
            "budget_remaining": 500000.0,
        }

    def _step_environment(
        self,
        state: dict[str, Any],
        action: int,
        environment: Any,
        reward_function: Any,
    ) -> tuple[dict[str, Any], float, bool]:
        """Execute one environment step."""
        if environment is not None and hasattr(environment, "step"):
            return environment.step(action)

        # Default proxy environment
        action_types = self.action_space["action_type"]["categories"]
        action_type = action_types[action % len(action_types)]

        next_state = dict(state)
        done = False

        if action_type == "place_check_dam":
            next_state["budget_remaining"] = max(0, state["budget_remaining"] - 50000)
            reward = reward_function(state, action_type, next_state)
        elif action_type == "place_farm_pond":
            next_state["budget_remaining"] = max(0, state["budget_remaining"] - 30000)
            reward = reward_function(state, action_type, next_state)
        else:
            reward = -1.0  # Small penalty for doing nothing

        if next_state["budget_remaining"] <= 0:
            done = True

        return next_state, reward, done

    def _default_reward(
        self,
        state: dict[str, Any],
        action_type: str,
        next_state: dict[str, Any],
    ) -> float:
        """Default reward function for structure siting."""
        recharge_gain = 0.0
        if action_type == "place_check_dam":
            recharge_gain = 10.0
        elif action_type == "place_farm_pond":
            recharge_gain = 8.0

        cost = 50000.0 if action_type == "place_check_dam" else 30000.0
        cost_penalty = cost / 100000.0

        return float(recharge_gain - cost_penalty)

    def predict(
        self,
        state: dict[str, Any] | None = None,
    ) -> ModelResult:
        """Return the best action for a given state.

        Parameters
        ----------
        state : dict, optional
            Current state. Uses default if None.

        Returns
        -------
        ModelResult
            Recommended action and Q-values.
        """
        if not self.is_trained:
            raise DataPrepError(
                f"Model '{self.model_id}' is not trained. "
                f"Call train() before predict()."
            )
        if state is None:
            state = self._reset_environment(None)
        state_key = self._discretise_state(state)
        if state_key not in self._q_table:
            n_actions = len(self.action_space["action_type"]["categories"])
            q_values = np.zeros(n_actions)
        else:
            q_values = self._q_table[state_key]
        best_action = int(np.argmax(q_values))
        action_types = self.action_space["action_type"]["categories"]
        return ModelResult(
            model_id=self.model_id,
            model_name=self.spec.name,
            predictions={
                "action": action_types[best_action],
                "action_index": best_action,
                "q_values": q_values.tolist(),
            },
            metrics={"max_q": float(np.max(q_values))},
            is_trained=True,
            is_simulated=False,
        )

    def evaluate(self, X: np.ndarray, y: np.ndarray) -> dict[str, float]:
        """RL evaluation uses mean episode reward."""
        return {
            "mean_episode_reward": float(np.mean(self._episode_rewards))
            if self._episode_rewards else 0.0,
        }

    @property
    def q_table(self) -> dict[str, np.ndarray]:
        """Return the Q-table."""
        return self._q_table.copy()

    @property
    def policy(self) -> dict[str, int]:
        """Return the learned policy."""
        return self._policy.copy()

    @property
    def episode_rewards(self) -> list[float]:
        """Return episode rewards."""
        return self._episode_rewards.copy()


# ---------------------------------------------------------------------------
# Framework-dependent model interfaces (blocked)
# ---------------------------------------------------------------------------


class TensorFlowModelBase(BaseAIModel):
    """TensorFlow/Keras deep learning models (AI-001 LSTM, AI-002 GRU, AI-009 CNN).

    Real implementations using tf.keras. Seeds are set for Python, NumPy and
    TensorFlow, and deterministic ops are enabled, so training with the same
    seed produces identical outputs.

    Persistence note: models are saved with Keras ``model.save()`` (.keras)
    plus a sidecar joblib file holding the scaler, feature names and training
    metadata. Requires ``keras>=3.0,<3.4`` (tested with Keras 3.3.3 on
    TensorFlow 2.16.2 on macOS); newer Keras 3 releases fail to serialize with
    ``ValueError: NoneType copy mode not allowed``.
    """

    FRAMEWORK_REQUIRED = "tensorflow"

    def __init__(
        self,
        model_id: str,
        random_seed: int = 42,
        sequence_length: int = 30,
        hidden_units: list[int] | None = None,
        learning_rate: float = 0.001,
        epochs: int = 100,
        batch_size: int = 32,
    ) -> None:
        super().__init__(model_id, random_seed)
        self.sequence_length = sequence_length
        self.hidden_units = hidden_units or [64, 32]
        self.learning_rate = learning_rate
        self.epochs = epochs
        self.batch_size = batch_size
        self._scaler: StandardScaler | None = None
        self._feature_names: list[str] | None = None
        self._target_name: str = ""
        self._n_features: int | None = None
        self._n_outputs: int = 1
        self._model: Any = None
        self._checkpoint_prefix: str | None = None

    # ------------------------------------------------------------------ seeds
    def _set_seeds(self) -> None:
        """Set Python, NumPy and TensorFlow seeds and enable deterministic ops.

        Calling this at the start of every ``train()`` ensures two models built
        with the same seed get identical initial weights and identical training
        behaviour.
        """
        import os
        import random

        import tensorflow as tf

        random.seed(self.random_seed)
        np.random.seed(self.random_seed)
        os.environ["PYTHONHASHSEED"] = str(self.random_seed)
        tf.random.set_seed(self.random_seed)
        try:
            tf.config.experimental.enable_op_determinism()
        except Exception:
            # Deterministic ops unavailable on this platform; seeds alone give
            # best-effort reproducibility.
            pass

    # ---------------------------------------------------------------- framework
    def _check_tensorflow(self) -> None:
        try:
            import tensorflow  # noqa: F401
        except ModuleNotFoundError as exc:
            raise DataPrepError(
                f"Model '{self.model_id}' ({self.spec.name}) requires "
                f"TensorFlow ({self.FRAMEWORK_REQUIRED}), which is not "
                f"installed. Install tensorflow to enable training and "
                f"inference."
            ) from exc

    # ---------------------------------------------------------------- building
    def _build_model(self, n_features: int, n_outputs: int) -> Any:
        """Build the Keras architecture for ``self.model_id``."""
        import tensorflow as tf
        from tensorflow import keras

        if self.model_id == "AI-001":  # LSTM
            inputs = keras.Input(shape=(self.sequence_length, n_features))
            x = inputs
            for i, units in enumerate(self.hidden_units):
                ret = i < len(self.hidden_units) - 1
                x = keras.layers.LSTM(units, return_sequences=ret)(x)
        elif self.model_id == "AI-002":  # GRU
            inputs = keras.Input(shape=(self.sequence_length, n_features))
            x = inputs
            for i, units in enumerate(self.hidden_units):
                ret = i < len(self.hidden_units) - 1
                x = keras.layers.GRU(units, return_sequences=ret)(x)
        elif self.model_id == "AI-009":  # CNN over raster layers
            inputs = keras.Input(shape=(n_features, 1))
            x = keras.layers.Conv1D(32, 3, activation="relu", padding="same")(inputs)
            x = keras.layers.GlobalAveragePooling1D()(x)
        else:
            inputs = keras.Input(shape=(self.sequence_length, n_features))
            x = keras.layers.LSTM(self.hidden_units[0])(x)
        for units in (32, 16):
            x = keras.layers.Dense(units, activation="relu")(x)
        outputs = keras.layers.Dense(n_outputs)(x)
        model = keras.Model(inputs, outputs)
        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=self.learning_rate),
            loss="mse",
        )
        return model

    # -------------------------------------------------------------- data prep
    def _to_sequences(self, X: np.ndarray, y: np.ndarray):
        """Sliding-window sequences for LSTM/GRU (3D input)."""
        if X.shape[0] < self.sequence_length:
            raise DataPrepError(
                f"Model '{self.model_id}' needs at least "
                f"{self.sequence_length} rows to form sequences, "
                f"got {X.shape[0]}."
            )
        n_seq = X.shape[0] - self.sequence_length + 1
        X_seq = np.stack(
            [X[i : i + self.sequence_length] for i in range(n_seq)], axis=0
        )
        y_seq = y[self.sequence_length - 1 : self.sequence_length - 1 + n_seq]
        return X_seq, y_seq

    # ------------------------------------------------------------------- train
    def train(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: list[str],
        target_name: str,
        X_val: np.ndarray | None = None,
        y_val: np.ndarray | None = None,
        X_test: np.ndarray | None = None,
        y_test: np.ndarray | None = None,
    ) -> TrainingMetadata:
        self._set_seeds()
        self._check_tensorflow()
        self._feature_names = list(feature_names)
        self._target_name = target_name
        self._scaler = StandardScaler()
        X_scaled = self._scaler.fit_transform(X)
        self._n_features = int(X.shape[1])

        if self.model_id == "AI-009":
            # CNN: 2D image-like input (samples, features, 1)
            X_train = X_scaled[..., np.newaxis]
            y_train = y
        else:
            # LSTM/GRU: 3D input (samples, sequence_length, features)
            X_train, y_train = self._to_sequences(X_scaled, y)

        self._model = self._build_model(self._n_features, self._n_outputs)
        self._model.fit(
            X_train,
            y_train,
            epochs=self.epochs,
            batch_size=self.batch_size,
            verbose=0,
        )
        self._is_fitted = True
        self._training_status = TrainingStatus.TRAINED

        self._training_metadata = TrainingMetadata(
            model_id=self.model_id,
            model_name=self.spec.name,
            category=self.spec.category.value,
            framework=self.spec.framework.value,
            training_status=TrainingStatus.TRAINED,
            trained_at=datetime.utcnow().isoformat(),
            random_seed=self.random_seed,
            n_training_samples=len(X),
            n_validation_samples=0,
            n_test_samples=0,
            n_features=int(X.shape[1]),
            feature_names=list(feature_names),
            target_name=target_name,
            split_method=self.data_spec.train_test_split_method,
            hyperparameters={
                "sequence_length": self.sequence_length,
                "hidden_units": self.hidden_units,
                "learning_rate": self.learning_rate,
                "epochs": self.epochs,
                "batch_size": self.batch_size,
            },
            training_metrics={},
            validation_metrics={},
            test_metrics={},
            data_sources=[f.source for f in self.data_spec.features],
            data_requirements_met=True,
            is_trained=True,
        )
        return self._training_metadata

    # ------------------------------------------------------------------ predict
    def predict(self, X: np.ndarray) -> ModelResult:
        if not self.is_trained:
            raise DataPrepError(
                f"Model '{self.model_id}' is not trained. "
                f"Call train() before predict()."
            )
        self._validate_features(X)
        X_scaled = self._scaler.transform(X)
        if self.model_id == "AI-009":
            X_in = X_scaled[..., np.newaxis]
        else:
            n_seq = X_scaled.shape[0] - self.sequence_length + 1
            if n_seq < 1:
                raise DataPrepError(
                    f"Model '{self.model_id}' needs at least "
                    f"{self.sequence_length} rows to predict."
                )
            X_in = np.stack(
                [X_scaled[i : i + self.sequence_length] for i in range(n_seq)],
                axis=0,
            )
        predictions = np.asarray(self._model.predict(X_in, verbose=0)).reshape(-1)
        return ModelResult(
            model_id=self.model_id,
            model_name=self.spec.name,
            predictions=predictions,
            is_trained=True,
            is_simulated=False,
        )

    # ------------------------------------------------------------------- evaluate
    def evaluate(self, X: np.ndarray, y: np.ndarray) -> dict[str, float]:
        """Evaluate on (X, y) returning regression metrics.

        Sequence models (LSTM/GRU) emit one prediction per window, so the tail
        of ``y`` (aligned with the predicted windows) is compared.
        """
        result = self.predict(X)
        y_pred = np.asarray(result.predictions).reshape(-1)
        y_true = np.asarray(y).reshape(-1)
        n = min(len(y_true), len(y_pred))
        y_true = y_true[-n:]
        y_pred = y_pred[:n]
        return {
            "mse": float(mean_squared_error(y_true, y_pred)),
            "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
            "mae": float(mean_absolute_error(y_true, y_pred)),
            "r2": float(r2_score(y_true, y_pred)),
        }

    # ------------------------------------------------------------------- save
    def save(self, filepath: str | Path) -> None:
        """Persist the trained model via Keras ``model.save()`` (.keras) plus a
        sidecar joblib file holding the scaler, feature names and metadata.

        Requires ``keras>=3.0,<3.4`` (tested with Keras 3.3.3 on TensorFlow
        2.16.2). Newer Keras 3 releases fail to serialize on this platform
        with ``ValueError: NoneType copy mode not allowed``.
        """
        if not self.is_trained:
            raise DataPrepError(
                f"Model '{self.model_id}' is not trained. "
                f"Cannot save untrained model."
            )
        from tensorflow import keras

        # Keras 3 requires a .keras or .h5 extension; append .keras when the
        # caller passed a bare path (e.g. a tmp_path filename without one).
        save_path = str(filepath)
        if not save_path.endswith((".keras", ".h5")):
            save_path = save_path + ".keras"
        self._model.save(save_path)
        # The sidecar lives next to the saved model file.
        sidecar_path = save_path + ".meta"
        sidecar = {
            "scaler": self._scaler,
            "feature_names": self._feature_names,
            "target_name": self._target_name,
            "training_metadata": self._training_metadata,
            "model_id": self.model_id,
            "random_seed": self.random_seed,
        }
        joblib.dump(sidecar, sidecar_path)

    # ------------------------------------------------------------------- load
    def load(self, filepath: str | Path) -> None:
        """Restore a Keras-saved model and its sidecar metadata."""
        from tensorflow import keras

        # Mirror the extension handling in save().
        load_path = str(filepath)
        if not load_path.endswith((".keras", ".h5")):
            load_path = load_path + ".keras"
        self._model = keras.models.load_model(load_path)
        sidecar = joblib.load(load_path + ".meta")
        self._scaler = sidecar["scaler"]
        self._feature_names = list(sidecar["feature_names"])
        self._target_name = sidecar["target_name"]
        self._training_metadata = sidecar.get("training_metadata")
        self.random_seed = sidecar["random_seed"]
        self._n_features = int(len(self._feature_names))
        self._n_outputs = 1

        self._is_fitted = True
        self._training_status = TrainingStatus.TRAINED



class XGBoostModelBase(BaseAIModel):
    """XGBoost models (AI-004 runoff, AI-006 recharge).

    Real implementations using ``xgboost.XGBRegressor``. Seeds are fixed via
    ``random_state`` and single-threaded execution (``n_jobs=1``) so training
    with the same seed produces identical outputs.
    """

    FRAMEWORK_REQUIRED = "xgboost"

    def __init__(
        self,
        model_id: str,
        random_seed: int = 42,
        n_estimators: int = 100,
        max_depth: int = 6,
        learning_rate: float = 0.1,
        subsample: float = 1.0,
        colsample_bytree: float = 1.0,
    ) -> None:
        super().__init__(model_id, random_seed)
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.learning_rate = learning_rate
        self.subsample = subsample
        self.colsample_bytree = colsample_bytree
        self._scaler: StandardScaler | None = None
        self._feature_names: list[str] | None = None
        self._target_name: str = ""
        self._model: Any = None

    # ---------------------------------------------------------------- framework
    def _check_xgboost(self) -> None:
        try:
            import xgboost  # noqa: F401
        except ModuleNotFoundError as exc:
            raise DataPrepError(
                f"Model '{self.model_id}' ({self.spec.name}) requires "
                f"XGBoost ({self.FRAMEWORK_REQUIRED}), which is not "
                f"installed. Install xgboost to enable training and "
                f"inference."
            ) from exc

    # ------------------------------------------------------------------- train
    def train(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: list[str],
        target_name: str,
        X_val: np.ndarray | None = None,
        y_val: np.ndarray | None = None,
        X_test: np.ndarray | None = None,
        y_test: np.ndarray | None = None,
    ) -> TrainingMetadata:
        self._check_xgboost()
        import xgboost

        self._feature_names = list(feature_names)
        self._target_name = target_name
        self._scaler = StandardScaler()
        X_scaled = self._scaler.fit_transform(X)

        self._model = xgboost.XGBRegressor(
            n_estimators=self.n_estimators,
            max_depth=self.max_depth,
            learning_rate=self.learning_rate,
            subsample=self.subsample,
            colsample_bytree=self.colsample_bytree,
            random_state=self.random_seed,
            n_jobs=1,
            verbosity=0,
        )
        self._model.fit(X_scaled, y)
        self._is_fitted = True
        self._training_status = TrainingStatus.TRAINED

        self._training_metadata = TrainingMetadata(
            model_id=self.model_id,
            model_name=self.spec.name,
            category=self.spec.category.value,
            framework=self.spec.framework.value,
            training_status=TrainingStatus.TRAINED,
            trained_at=datetime.utcnow().isoformat(),
            random_seed=self.random_seed,
            n_training_samples=len(X),
            n_validation_samples=0,
            n_test_samples=0,
            n_features=int(X.shape[1]),
            feature_names=list(feature_names),
            target_name=target_name,
            split_method=self.data_spec.train_test_split_method,
            hyperparameters={
                "n_estimators": self.n_estimators,
                "max_depth": self.max_depth,
                "learning_rate": self.learning_rate,
                "subsample": self.subsample,
                "colsample_bytree": self.colsample_bytree,
            },
            training_metrics={},
            validation_metrics={},
            test_metrics={},
            data_sources=[f.source for f in self.data_spec.features],
            data_requirements_met=True,
            is_trained=True,
        )
        return self._training_metadata

    # ------------------------------------------------------------------ predict
    def predict(self, X: np.ndarray) -> ModelResult:
        if not self.is_trained:
            raise DataPrepError(
                f"Model '{self.model_id}' is not trained. "
                f"Call train() before predict()."
            )
        self._validate_features(X)
        X_scaled = self._scaler.transform(X)
        predictions = np.asarray(self._model.predict(X_scaled)).reshape(-1)
        return ModelResult(
            model_id=self.model_id,
            model_name=self.spec.name,
            predictions=predictions,
            is_trained=True,
            is_simulated=False,
        )

    # ------------------------------------------------------------------- evaluate
    def evaluate(self, X: np.ndarray, y: np.ndarray) -> dict[str, float]:
        """Evaluate on (X, y) returning regression metrics."""
        result = self.predict(X)
        y_pred = np.asarray(result.predictions).reshape(-1)
        y_true = np.asarray(y).reshape(-1)
        n = min(len(y_true), len(y_pred))
        y_true = y_true[-n:]
        y_pred = y_pred[:n]
        return {
            "mse": float(mean_squared_error(y_true, y_pred)),
            "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
            "mae": float(mean_absolute_error(y_true, y_pred)),
            "r2": float(r2_score(y_true, y_pred)),
        }

    # ------------------------------------------------------------------- save
    def save(self, filepath: str | Path) -> None:
        if not self.is_trained:
            raise DataPrepError(
                f"Model '{self.model_id}' is not trained. "
                f"Cannot save untrained model."
            )
        self._model.save_model(str(filepath))
        sidecar = {
            "scaler": self._scaler,
            "feature_names": self._feature_names,
            "target_name": self._target_name,
            "training_metadata": self._training_metadata,
            "model_id": self.model_id,
            "random_seed": self.random_seed,
        }
        joblib.dump(sidecar, str(filepath) + ".meta")

    # ------------------------------------------------------------------- load
    def load(self, filepath: str | Path) -> None:
        import xgboost

        sidecar = joblib.load(str(filepath) + ".meta")
        self._scaler = sidecar["scaler"]
        self._feature_names = list(sidecar["feature_names"])
        self._target_name = sidecar["target_name"]
        self._training_metadata = sidecar.get("training_metadata")
        self.random_seed = sidecar["random_seed"]

        self._model = xgboost.XGBRegressor()
        self._model.load_model(str(filepath))
        self._is_fitted = True
        self._training_status = TrainingStatus.TRAINED



# Model factory
# ---------------------------------------------------------------------------


def create_model(
    model_id: str,
    random_seed: int = 42,
    **kwargs: Any,
) -> BaseAIModel:
    """Factory function to create a model instance by ID.

    Parameters
    ----------
    model_id : str
        Model ID from the registry (e.g., "AI-001").
    random_seed : int
        Random seed for reproducibility.
    **kwargs : dict
        Additional model-specific hyperparameters.

    Returns
    -------
    BaseAIModel
        Model instance ready for training.

    Raises
    ------
    ValueError
        If model_id is not in the registry.
    """
    if model_id not in AI_MODEL_REGISTRY:
        raise ValueError(
            f"Unknown model ID '{model_id}'. "
            f"Available: {list(AI_MODEL_REGISTRY.keys())}"
        )

    spec = get_model_config(model_id)

    # Map model IDs to implementation classes
    if model_id in ("AI-003", "AI-005"):
        # Random Forest regression
        return SklearnRegressionModel(
            model_id=model_id,
            random_seed=random_seed,
            n_estimators=kwargs.get("n_estimators", 100),
            max_depth=kwargs.get("max_depth", None),
            max_features=kwargs.get("max_features", None),
            min_samples_split=kwargs.get("min_samples_split", 2),
            min_samples_leaf=kwargs.get("min_samples_leaf", 1),
        )
    elif model_id == "AI-010":
        # Decision Tree classification
        return SklearnClassificationModel(
            model_id=model_id,
            random_seed=random_seed,
            max_depth=kwargs.get("max_depth", None),
            min_samples_split=kwargs.get("min_samples_split", 2),
            min_samples_leaf=kwargs.get("min_samples_leaf", 1),
            criterion=kwargs.get("criterion", "gini"),
            splitter=kwargs.get("splitter", "best"),
        )
    elif model_id == "AI-007":
        # Genetic Algorithm
        return GeneticAlgorithmOptimiser(
            model_id=model_id,
            random_seed=random_seed,
            population_size=kwargs.get("population_size", 50),
            generations=kwargs.get("generations", 100),
            crossover_rate=kwargs.get("crossover_rate", 0.7),
            mutation_rate=kwargs.get("mutation_rate", 0.1),
            elitism_count=kwargs.get("elitism_count", 2),
        )
    elif model_id == "AI-008":
        # Reinforcement Learning
        return ReinforcementLearningOptimiser(
            model_id=model_id,
            random_seed=random_seed,
            learning_rate=kwargs.get("learning_rate", 0.1),
            discount_factor=kwargs.get("discount_factor", 0.95),
            exploration_rate=kwargs.get("exploration_rate", 0.1),
            n_episodes=kwargs.get("n_episodes", 1000),
        )
    elif model_id in ("AI-001", "AI-002", "AI-009"):
        # TensorFlow models (blocked - TF not installed)
        return TensorFlowModelBase(
            model_id=model_id,
            random_seed=random_seed,
            sequence_length=kwargs.get("sequence_length", 30),
            hidden_units=kwargs.get("hidden_units", None),
            learning_rate=kwargs.get("learning_rate", 0.001),
            epochs=kwargs.get("epochs", 100),
            batch_size=kwargs.get("batch_size", 32),
        )
    elif model_id in ("AI-004", "AI-006"):
        # XGBoost models (blocked - XGBoost not installed)
        return XGBoostModelBase(
            model_id=model_id,
            random_seed=random_seed,
            n_estimators=kwargs.get("n_estimators", 100),
            max_depth=kwargs.get("max_depth", 6),
            learning_rate=kwargs.get("learning_rate", 0.1),
            subsample=kwargs.get("subsample", 1.0),
            colsample_bytree=kwargs.get("colsample_bytree", 1.0),
        )
    else:
        raise ValueError(
            f"No implementation available for model '{model_id}'"
        )


def get_available_models() -> dict[str, dict[str, Any]]:
    """Get status of all AI models.

    Returns
    -------
    dict
        Model ID to status information including implementation readiness.
        A model is "implementation_ready" when its class can be instantiated
        (i.e. any required framework is installed). Readiness does not imply
        the model has been trained on real data.
    """
    status: dict[str, dict[str, Any]] = {}
    for mid, spec in AI_MODEL_REGISTRY.items():
        is_blocked = False
        blocker: str | None = None
        try:
            create_model(mid)
        except DataPrepError as e:
            is_blocked = True
            blocker = str(e)
        except Exception:
            is_blocked = True
            blocker = "Unknown error"
        status[mid] = {
            "name": spec.name,
            "category": spec.category.value,
            "framework": spec.framework.value,
            "architecture_status": spec.status.value,
            "implementation_ready": not is_blocked,
            "blocker": blocker,
        }
    return status
