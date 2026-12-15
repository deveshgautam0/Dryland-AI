#!/usr/bin/env python3
"""
Reproducible AI model evaluation script for Prompt 27.

This script demonstrates how to train and evaluate the AI models implemented
in the Dryland AI project. It uses synthetic data solely for code-correctness
verification — NO real-world performance is claimed.

Usage:
    python scripts/evaluate_ai_models.py

Outputs:
    Prints evaluation results for each trainable model to stdout.
    All results are labelled as synthetic code-correctness tests.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

# Ensure project root is on the path so `src` is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

from src.models.ai_architecture import get_model_config, get_model_summary
from src.models.data_prep import create_train_val_test_split, get_model_data_spec
from src.models.model_implementations import (
    create_model,
    get_available_models,
)

# Models that can be trained with installed dependencies
TRAINABLE_MODELS = ["AI-003", "AI-005", "AI-007", "AI-008", "AI-010"]

# Blocked models (missing frameworks)
BLOCKED_MODELS = ["AI-001", "AI-002", "AI-004", "AI-006", "AI-009"]

RANDOM_SEED = 42


def make_regression_data(n_samples: int = 100, n_features: int = 5, seed: int = 42):
    """Generate synthetic regression data for code-correctness testing."""
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n_samples, n_features))
    y = (
        2.0 * X[:, 0]
        + 1.5 * X[:, 1]
        - 0.5 * X[:, 2]
        + rng.normal(scale=0.1, size=n_samples)
    )
    feature_names = [f"feature_{i}" for i in range(n_features)]
    return X, y, feature_names, "target"


def make_classification_data(n_samples: int = 100, n_features: int = 5, seed: int = 42):
    """Generate synthetic classification data for code-correctness testing."""
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n_samples, n_features))
    y = (X[:, 0] + X[:, 1] > 0).astype(int)
    y = np.where(y == 0, "unsuitable", "suitable")
    feature_names = [f"feature_{i}" for i in range(n_features)]
    return X, y, feature_names, "suitability_class"


def split_dataframe(X, y, feature_names, target_name, split_method="temporal"):
    """Convert to DataFrame/Series and create a split."""
    X_df = pd.DataFrame(X, columns=feature_names)
    y_series = pd.Series(y, name=target_name)
    return create_train_val_test_split(
        X_df, y_series, split_method=split_method, test_size=0.2,
        validation_size=0.2,
    )


def evaluate_regression_model(model_id: str) -> dict:
    """Train and evaluate a regression model on synthetic data."""
    model = create_model(model_id, random_seed=RANDOM_SEED)
    X, y, feature_names, target_name = make_regression_data()
    split = split_dataframe(X, y, feature_names, target_name)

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

    eval_metrics = model.evaluate(split["X_test"], split["y_test"])

    return {
        "model_id": model_id,
        "model_name": model.spec.name,
        "framework": model.spec.framework.value,
        "category": model.spec.category.value,
        "training_status": "trained_on_synthetic_data",
        "is_trained": model.is_trained,
        "n_training_samples": metadata.n_training_samples,
        "n_validation_samples": metadata.n_validation_samples,
        "n_test_samples": metadata.n_test_samples,
        "training_metrics": metadata.training_metrics,
        "validation_metrics": metadata.validation_metrics,
        "test_metrics": metadata.test_metrics,
        "evaluation_metrics": eval_metrics,
        "split_method": metadata.split_method,
        "data_sources": metadata.data_sources,
        "data_requirements_met": metadata.data_requirements_met,
        "NOTE": "Trained on synthetic data for code-correctness only. "
                "NOT real-world performance.",
    }


def evaluate_classification_model(model_id: str) -> dict:
    """Train and evaluate a classification model on synthetic data."""
    model = create_model(model_id, random_seed=RANDOM_SEED)
    X, y, feature_names, target_name = make_classification_data()
    split = split_dataframe(X, y, feature_names, target_name)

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

    eval_metrics = model.evaluate(split["X_test"], split["y_test"])

    return {
        "model_id": model_id,
        "model_name": model.spec.name,
        "framework": model.spec.framework.value,
        "category": model.spec.category.value,
        "training_status": "trained_on_synthetic_data",
        "is_trained": model.is_trained,
        "n_training_samples": metadata.n_training_samples,
        "n_validation_samples": metadata.n_validation_samples,
        "n_test_samples": metadata.n_test_samples,
        "training_metrics": metadata.training_metrics,
        "validation_metrics": metadata.validation_metrics,
        "test_metrics": metadata.test_metrics,
        "evaluation_metrics": eval_metrics,
        "split_method": metadata.split_method,
        "data_sources": metadata.data_sources,
        "data_requirements_met": metadata.data_requirements_met,
        "NOTE": "Trained on synthetic data for code-correctness only. "
                "NOT real-world performance.",
    }


def evaluate_ga_model(model_id: str) -> dict:
    """Train and evaluate the Genetic Algorithm on synthetic bounds."""
    model = create_model(model_id, random_seed=RANDOM_SEED)
    variable_bounds = [
        (0, 10),      # n_check_dams (integer)
        (0, 10),      # n_farm_ponds (integer)
        (1.0, 5.0),   # check_dam_height_m (continuous)
        (100.0, 5000.0),  # farm_pond_area_m2 (continuous)
        (1.0, 5.0),   # farm_pond_depth_m (continuous)
    ]
    variable_types = [
        "integer", "integer", "continuous", "continuous", "continuous",
    ]

    metadata = model.train(
        variable_bounds=variable_bounds,
        variable_types=variable_types,
    )

    result = model.predict()

    return {
        "model_id": model_id,
        "model_name": model.spec.name,
        "framework": model.spec.framework.value,
        "category": model.spec.category.value,
        "training_status": "trained_on_synthetic_data",
        "is_trained": model.is_trained,
        "n_training_samples": metadata.n_training_samples,
        "training_metrics": metadata.training_metrics,
        "best_solution": result.predictions,
        "best_fitness": result.metrics["best_fitness"],
        "fitness_history_length": len(model.fitness_history),
        "NOTE": "Trained on synthetic bounds for code-correctness only. "
                "NOT real-world performance.",
    }


def evaluate_rl_model(model_id: str) -> dict:
    """Train and evaluate the RL optimiser on synthetic episodes."""
    model = create_model(model_id, random_seed=RANDOM_SEED)
    metadata = model.train(n_episodes=100)

    result = model.predict()

    return {
        "model_id": model_id,
        "model_name": model.spec.name,
        "framework": model.spec.framework.value,
        "category": model.spec.category.value,
        "training_status": "trained_on_synthetic_data",
        "is_trained": model.is_trained,
        "n_training_samples": metadata.n_training_samples,
        "training_metrics": metadata.training_metrics,
        "predicted_action": result.predictions["action"],
        "q_values": result.predictions["q_values"],
        "NOTE": "Trained on synthetic episodes for code-correctness only. "
                "NOT real-world performance.",
    }


def print_blocked_model_status():
    """Print status of blocked models."""
    print("\n" + "=" * 70)
    print("BLOCKED MODELS (missing frameworks — cannot train or evaluate)")
    print("=" * 70)
    status = get_available_models()
    for mid in BLOCKED_MODELS:
        info = status[mid]
        print(f"\n{mid} — {info['name']}")
        print(f"  Framework: {info['framework']}")
        print(f"  Architecture status: {info['architecture_status']}")
        print(f"  Implementation ready: {info['implementation_ready']}")
        print(f"  Blocker: {info['blocker']}")


def main():
    print("=" * 70)
    print("AI Model Evaluation — Dryland Water Harvesting Project")
    print("=" * 70)
    print(f"Date: {datetime.utcnow().isoformat()}")
    print("\nWARNING: All evaluations below use SYNTHETIC data for")
    print("code-correctness verification only. NO real-world performance")
    print("is claimed. No model has been trained on genuine observations.")
    print("=" * 70)

    results = []

    # Evaluate regression models
    print("\n" + "-" * 70)
    print("REGRESSION MODELS (MSE, RMSE, MAE, R²)")
    print("-" * 70)
    for mid in ["AI-003", "AI-005"]:
        result = evaluate_regression_model(mid)
        results.append(result)
        print(f"\n{mid} — {result['model_name']} ({result['framework']})")
        print(f"  Category: {result['category']}")
        print(f"  Training samples: {result['n_training_samples']}")
        print(f"  Test samples: {result['n_test_samples']}")
        print(f"  Split method: {result['split_method']}")
        print(f"  Training metrics: {result['training_metrics']}")
        print(f"  Test metrics: {result['evaluation_metrics']}")
        print(f"  Data sources: {result['data_sources']}")
        print(f"  Data requirements met: {result['data_requirements_met']}")
        print(f"  NOTE: {result['NOTE']}")

    # Evaluate classification model
    print("\n" + "-" * 70)
    print("CLASSIFICATION MODEL (accuracy, precision, recall, F1)")
    print("-" * 70)
    result = evaluate_classification_model("AI-010")
    results.append(result)
    print(f"\nAI-010 — {result['model_name']} ({result['framework']})")
    print(f"  Category: {result['category']}")
    print(f"  Training samples: {result['n_training_samples']}")
    print(f"  Test samples: {result['n_test_samples']}")
    print(f"  Split method: {result['split_method']}")
    print(f"  Training metrics: {result['training_metrics']}")
    print(f"  Test metrics: {result['evaluation_metrics']}")
    print(f"  Data sources: {result['data_sources']}")
    print(f"  Data requirements met: {result['data_requirements_met']}")
    print(f"  NOTE: {result['NOTE']}")

    # Evaluate optimisation models
    print("\n" + "-" * 70)
    print("OPTIMISATION MODELS (best fitness, episode reward)")
    print("-" * 70)
    for mid in ["AI-007", "AI-008"]:
        if mid == "AI-007":
            result = evaluate_ga_model(mid)
        else:
            result = evaluate_rl_model(mid)
        results.append(result)
        print(f"\n{mid} — {result['model_name']} ({result['framework']})")
        print(f"  Category: {result['category']}")
        print(f"  Training samples: {result['n_training_samples']}")
        print(f"  Training metrics: {result['training_metrics']}")
        if "best_solution" in result:
            print(f"  Best solution: {result['best_solution']}")
            print(f"  Best fitness: {result['best_fitness']}")
        if "predicted_action" in result:
            print(f"  Predicted action: {result['predicted_action']}")
        print(f"  NOTE: {result['NOTE']}")

    # Blocked model status
    print_blocked_model_status()

    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total models in registry: {len(get_model_summary())}")
    print(f"Trainable with installed dependencies: {len(TRAINABLE_MODELS)}")
    print(f"Blocked by missing frameworks: {len(BLOCKED_MODELS)}")
    print(f"Models trained on real data: 0")
    print(f"Models with real-world performance metrics: 0")
    print("\nNo field validation was performed. No genuine data exists for")
    print("any of the 7 data sources. All results are synthetic and labelled")
    print(f"as such. See docs/validation/ai_model_validation.md for details.")
    print("=" * 70)

    # Save results to file
    output_path = Path("data/generated/ai_model_evaluation_results.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(
            {
                "evaluation_date": datetime.utcnow().isoformat(),
                "synthetic_data_only": True,
                "no_real_data": True,
                "results": results,
            },
            f,
            indent=2,
        )
    print(f"\nResults saved to: {output_path}")


if __name__ == "__main__":
    main()
