#!/usr/bin/env python3
"""
AI Modelling Architecture Module for Dryland Water Harvesting Project.

This module defines the complete AI model architecture specification for all
eight AI techniques required by the original MSc research proposal
(MSc Thesis proposal 6.pdf, Section 4.1).

CRITICAL DESIGN PRINCIPLES:
1. No model is trained or evaluated in this module - this is architecture
   design only.
2. No training data is downloaded, generated, or fabricated here.
3. All model configurations are documented as "unresolved" until actual
   training data and validation criteria are available.
4. Each algorithm's inputs, outputs, training requirements, and evaluation
   metrics are documented per the requirements matrix.

AI Techniques (from requirements matrix AI-001 to AI-010):

Water-Yield Prediction:
  - AI-001: LSTM (time series)
  - AI-002: GRU (time series)

Runoff & Recharge Modelling:
  - AI-003: Random Forest (runoff)
  - AI-004: XGBoost (runoff)
  - AI-005: Random Forest (recharge)
  - AI-006: XGBoost (recharge)

Optimal Structure Siting:
  - AI-007: Genetic Algorithms
  - AI-008: Reinforcement Learning

Suitability Classification:
  - AI-009: CNN over raster layers
  - AI-010: Decision Trees
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ModelCategory(str, Enum):
    """AI model category as defined in requirements matrix."""

    WATER_YIELD_PREDICTION = "water_yield_prediction"
    RUNOFF_MODLLING = "runoff_modelling"
    RECHARGE_MODELLING = "recharge_modelling"
    OPTIMAL_STRUCTURE_SITING = "optimal_structure_siting"
    SUITABILITY_CLASSIFICATION = "suitability_classification"


class ModelFramework(str, Enum):
    """ML framework options."""
    TENSORFLOW = "tensorflow"
    SCIKIT_LEARN = "scikit-learn"
    XGBOOST = "xgboost"
    CUSTOM = "custom"
    UNRESOLVED = "unresolved"


class ModelStatus(str, Enum):
    """Model implementation status."""
    UNRESOLVED = "unresolved"
    ARCHITECTURE_DEFINED = "architecture_defined"
    TRAINING_CONFIGURED = "training_configured"
    TRAINED = "trained"
    VALIDATED = "validated"


@dataclass
class ModelHyperparameters:
    """Hyperparameter configuration for an AI model.

    All fields are initially None (unresolved). Actual values must be
    determined through experimentation with real training data.
    """

    layers: list[int] | None = None
    units: list[int] | None = None
    sequence_length: int | None = None
    loss_function: str | None = None
    optimizer: str | None = None
    learning_rate: float | None = None
    epochs: int | None = None
    batch_size: int | None = None
    n_estimators: int | None = None
    max_depth: int | None = None
    max_features: str | int | None = None
    min_samples_split: int | None = None
    min_samples_leaf: int | None = None
    subsample: float | None = None
    colsample_bytree: float | None = None
    crossover_rate: float | None = None
    mutation_rate: float | None = None
    population_size: int | None = None
    generations: int | None = None
    fitness_function: str | None = None
    state_space: dict | None = None
    action_space: dict | None = None
    reward_function: str | None = None
    algorithm: str | None = None
    discount_factor: float | None = None
    random_state: int | None = None
    criterion: str | None = None
    splitter: str | None = None


@dataclass
class ModelSpecification:
    """Complete specification for a single AI model technique.

    All fields are populated from the requirements matrix. Architecture
    hyperparameters are initially None (unresolved) and must be populated
    through experimentation with real training data.
    """

    id: str
    name: str
    category: ModelCategory
    framework: ModelFramework
    status: ModelStatus = ModelStatus.ARCHITECTURE_DEFINED
    parameters: ModelHyperparameters = field(default_factory=ModelHyperparameters)
    inputs: list[str] = field(default_factory=list)
    outputs: list[str] = field(default_factory=list)
    evaluation_metrics: list[str] = field(default_factory=list)
    training_data_requirements: str = ""
    preprocessing_requirements: list[str] = field(default_factory=list)

    def is_implemented(self) -> bool:
        """Check if model architecture is fully specified."""
        return (
            self.status == ModelStatus.ARCHITECTURE_DEFINED
            and all(p is not None for p in self.parameters.__dict__.values()
                    if p is not None)
        )


# ---------------------------------------------------------------------------
# Model Registry
# ---------------------------------------------------------------------------

# Complete registry of all 8 AI techniques from requirements matrix.
# All are initially UNRESOLVED - no architectures or hyperparameters
# have been determined yet.
AI_MODEL_REGISTRY: dict[str, ModelSpecification] = {
    # Water-yield prediction
    "AI-001": ModelSpecification(
        id="AI-001",
        name="LSTM",
        category=ModelCategory.WATER_YIELD_PREDICTION,
        framework=ModelFramework.TENSORFLOW,
        status=ModelStatus.ARCHITECTURE_DEFINED,
        parameters=ModelHyperparameters(),
        inputs=["rainfall", "evapotranspiration", "time_series"],
        outputs=["water_yield_prediction"],
        evaluation_metrics=["rmse", "mae", "r2", "nse"],
        training_data_requirements=(
            "Multi-year daily rainfall and evapotranspiration time series "
            "aligned to common temporal axis. Requires sufficient temporal "
            "depth for LSTM sequence training."
        ),
        preprocessing_requirements=[
            "Temporal alignment to common time axis",
            "Feature scaling (standardization or min-max)",
            "Sequence windowing (sequence_length parameter)",
            "Train/validation/test split with temporal ordering preserved",
        ],
    ),
    "AI-002": ModelSpecification(
        id="AI-002",
        name="GRU",
        category=ModelCategory.WATER_YIELD_PREDICTION,
        framework=ModelFramework.TENSORFLOW,
        status=ModelStatus.ARCHITECTURE_DEFINED,
        parameters=ModelHyperparameters(),
        inputs=["rainfall", "evapotranspiration", "time_series"],
        outputs=["water_yield_prediction"],
        evaluation_metrics=["rmse", "mae", "r2", "nse"],
        training_data_requirements=(
            "Multi-year daily rainfall and evapotranspiration time series "
            "aligned to common temporal axis. Requires sufficient temporal "
            "depth for GRU sequence training."
        ),
        preprocessing_requirements=[
            "Temporal alignment to common time axis",
            "Feature scaling (standardization or min-max)",
            "Sequence windowing (sequence_length parameter)",
            "Train/validation/test split with temporal ordering preserved",
        ],
    ),
    # Runoff modelling
    "AI-003": ModelSpecification(
        id="AI-003",
        name="Random Forest",
        category=ModelCategory.RUNOFF_MODLLING,
        framework=ModelFramework.SCIKIT_LEARN,
        status=ModelStatus.ARCHITECTURE_DEFINED,
        parameters=ModelHyperparameters(),
        inputs=["soil", "slope", "rainfall"],
        outputs=["runoff"],
        evaluation_metrics=["rmse", "mae", "r2"],
        training_data_requirements=(
            "Tabular data with soil type, slope, and rainfall features "
            "paired with runoff target values. Requires sufficient samples "
            "for tree-based ensemble training."
        ),
        preprocessing_requirements=[
            "Feature encoding for categorical soil type",
            "Feature scaling (optional for tree-based models)",
            "Train/validation/test split with stratification if needed",
        ],
    ),
    "AI-004": ModelSpecification(
        id="AI-004",
        name="XGBoost",
        category=ModelCategory.RUNOFF_MODLLING,
        framework=ModelFramework.XGBOOST,
        status=ModelStatus.ARCHITECTURE_DEFINED,
        parameters=ModelHyperparameters(),
        inputs=["soil", "slope", "rainfall"],
        outputs=["runoff"],
        evaluation_metrics=["rmse", "mae", "r2"],
        training_data_requirements=(
            "Tabular data with soil type, slope, and rainfall features "
            "paired with runoff target values. Requires sufficient samples "
            "for gradient boosting training."
        ),
        preprocessing_requirements=[
            "Feature encoding for categorical soil type",
            "Feature scaling (optional for tree-based models)",
            "Train/validation/test split with stratification if needed",
        ],
    ),
    # Recharge modelling
    "AI-005": ModelSpecification(
        id="AI-005",
        name="Random Forest",
        category=ModelCategory.RECHARGE_MODELLING,
        framework=ModelFramework.SCIKIT_LEARN,
        status=ModelStatus.ARCHITECTURE_DEFINED,
        parameters=ModelHyperparameters(),
        inputs=["soil", "slope", "rainfall"],
        outputs=["recharge"],
        evaluation_metrics=["rmse", "mae", "r2"],
        training_data_requirements=(
            "Tabular data with soil type, slope, and rainfall features "
            "paired with groundwater recharge target values. Requires "
            "sufficient samples for tree-based ensemble training."
        ),
        preprocessing_requirements=[
            "Feature encoding for categorical soil type",
            "Feature scaling (optional for tree-based models)",
            "Train/validation/test split with stratification if needed",
        ],
    ),
    "AI-006": ModelSpecification(
        id="AI-006",
        name="XGBoost",
        category=ModelCategory.RECHARGE_MODELLING,
        framework=ModelFramework.XGBOOST,
        status=ModelStatus.ARCHITECTURE_DEFINED,
        parameters=ModelHyperparameters(),
        inputs=["soil", "slope", "rainfall"],
        outputs=["recharge"],
        evaluation_metrics=["rmse", "mae", "r2"],
        training_data_requirements=(
            "Tabular data with soil type, slope, and rainfall features "
            "paired with groundwater recharge target values. Requires "
            "sufficient samples for gradient boosting training."
        ),
        preprocessing_requirements=[
            "Feature encoding for categorical soil type",
            "Feature scaling (optional for tree-based models)",
            "Train/validation/test split with stratification if needed",
        ],
    ),
    # Optimal structure siting
    "AI-007": ModelSpecification(
        id="AI-007",
        name="Genetic Algorithms",
        category=ModelCategory.OPTIMAL_STRUCTURE_SITING,
        framework=ModelFramework.CUSTOM,
        status=ModelStatus.ARCHITECTURE_DEFINED,
        parameters=ModelHyperparameters(),
        inputs=["suitability_layers", "structure_constraints"],
        outputs=["siting_recommendations"],
        evaluation_metrics=["best_fitness", "convergence_generations"],
        training_data_requirements=(
            "Suitability raster layers and structure constraints. "
            "Requires fitness function definition and constraint definition."
        ),
        preprocessing_requirements=[
            "Raster stack alignment to common grid",
            "Structure constraint definition (budget, spacing, etc.)",
            "Fitness function definition",
        ],
    ),
    "AI-008": ModelSpecification(
        id="AI-008",
        name="Reinforcement Learning",
        category=ModelCategory.OPTIMAL_STRUCTURE_SITING,
        framework=ModelFramework.UNRESOLVED,
        status=ModelStatus.ARCHITECTURE_DEFINED,
        parameters=ModelHyperparameters(),
        inputs=["suitability_layers", "structure_constraints"],
        outputs=["siting_policy"],
        evaluation_metrics=["mean_episode_reward", "final_episode_reward", "q_table_size"],
        training_data_requirements=(
            "Suitability raster layers and structure constraints. "
            "Requires state space, action space, and reward function "
            "definition for RL training."
        ),
        preprocessing_requirements=[
            "Raster stack alignment to common grid",
            "State space definition",
            "Action space definition",
            "Reward function definition",
        ],
    ),
    # Suitability classification
    "AI-009": ModelSpecification(
        id="AI-009",
        name="CNN",
        category=ModelCategory.SUITABILITY_CLASSIFICATION,
        framework=ModelFramework.TENSORFLOW,
        status=ModelStatus.ARCHITECTURE_DEFINED,
        parameters=ModelHyperparameters(),
        inputs=["raster_stack"],
        outputs=["suitability_class"],
        evaluation_metrics=["accuracy", "precision", "recall", "f1"],
        training_data_requirements=(
            "Raster stack with multiple input layers paired with "
            "suitability class labels. Requires sufficient training "
            "samples for CNN training."
        ),
        preprocessing_requirements=[
            "Raster stack alignment to common grid",
            "Raster normalization",
            "Train/validation/test split with spatial stratification",
        ],
    ),
    "AI-010": ModelSpecification(
        id="AI-010",
        name="Decision Trees",
        category=ModelCategory.SUITABILITY_CLASSIFICATION,
        framework=ModelFramework.SCIKIT_LEARN,
        status=ModelStatus.ARCHITECTURE_DEFINED,
        parameters=ModelHyperparameters(),
        inputs=["tabular_suitability_features"],
        outputs=["suitability_class"],
        evaluation_metrics=["accuracy", "precision", "recall", "f1"],
        training_data_requirements=(
            "Tabular suitability features paired with suitability class "
            "labels. Requires sufficient samples for Decision Tree training."
        ),
        preprocessing_requirements=[
            "Feature encoding for categorical features",
            "Feature scaling (optional for tree-based models)",
            "Train/validation/test split with stratification if needed",
        ],
    ),
}


def get_model_config(model_id: str) -> ModelSpecification:
    """Get model configuration by ID.

    Parameters
    ----------
    model_id : str
        Model ID (e.g., "AI-001").

    Returns
    -------
    ModelSpecification
        Model configuration.

    Raises
    ------
    KeyError
        If model_id is not found in the registry.
    """
    if model_id not in AI_MODEL_REGISTRY:
        raise KeyError(f"Model ID '{model_id}' not found in model registry")
    return AI_MODEL_REGISTRY[model_id]


def get_models_by_category(
    category: ModelCategory,
) -> dict[str, ModelSpecification]:
    """Get all model configurations for a given category.

    Parameters
    ----------
    category : ModelCategory
        Model category.

    Returns
    -------
    dict[str, ModelSpecification]
        Dictionary mapping model ID to ModelSpecification.
    """
    return {
        mid: cfg
        for mid, cfg in AI_MODEL_REGISTRY.items()
        if cfg.category == category
    }


def get_unresolved_models() -> dict[str, ModelSpecification]:
    """Get all models with unresolved architecture configuration.

    Returns
    -------
    dict[str, ModelSpecification]
        Dictionary of unresolved model IDs to ModelSpecification.
    """
    return {
        mid: cfg
        for mid, cfg in AI_MODEL_REGISTRY.items()
        if cfg.status == ModelStatus.UNRESOLVED
    }


def get_ready_models() -> dict[str, ModelSpecification]:
    """Get all models with resolved architecture configuration.

    Returns
    -------
    dict[str, ModelSpecification]
        Dictionary of resolved model IDs to ModelSpecification.
    """
    return {
        mid: cfg
        for mid, cfg in AI_MODEL_REGISTRY.items()
        if cfg.status != ModelStatus.UNRESOLVED
    }


def get_model_summary() -> dict[str, dict[str, str | bool]]:
    """Get summary of all model configurations.

    Returns
    -------
    dict[str, dict[str, str | bool]]
        Dictionary mapping model ID to summary information.
    """
    return {
        mid: {
            "name": cfg.name,
            "category": cfg.category.value,
            "framework": cfg.framework.value,
            "status": cfg.status.value,
            "inputs": cfg.inputs,
            "outputs": cfg.outputs,
            "is_resolved": cfg.is_implemented(),
        }
        for mid, cfg in AI_MODEL_REGISTRY.items()
    }