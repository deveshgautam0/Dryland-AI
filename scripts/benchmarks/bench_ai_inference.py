#!/usr/bin/env python3
"""
Benchmark: AI model inference and training (Prompt 30, Step 3).

Measures:
- AI-003 Random Forest (runoff): train + predict + evaluate
- AI-005 Random Forest (recharge): train + predict + evaluate
- AI-010 Decision Tree (suitability): train + predict + evaluate
- AI-007 Genetic Algorithm: train + predict
- AI-008 Reinforcement Learning: train + predict

Note: AI-001/002/009 require TensorFlow (not installed); AI-004/006 require
XGBoost (not installed). These are NOT tested here.

All training uses SYNTHETIC data only - for code-correctness and performance
measurement only. No real-world performance is claimed.

Usage:
    python scripts/benchmarks/bench_ai_inference.py [--quick|--full]

Outputs:
    reports/performance/bench_ai_inference_<iso>.json
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from src.models.model_implementations import create_model
from scripts.benchmarks.bench_common import bench, save_benchmark


def _make_regression_data(n_samples: int, n_features: int, seed: int = 42):
    """Generate synthetic regression data for code-correctness testing."""
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n_samples, n_features))
    y = 2.0 * X[:, 0] + 1.5 * X[:, 1] - 0.5 * X[:, 2] + rng.normal(
        scale=0.1, size=n_samples
    )
    feature_names = [f"feature_{i}" for i in range(n_features)]
    return X, y, feature_names, "target"


def _make_classification_data(n_samples: int, n_features: int, seed: int = 42):
    """Generate synthetic classification data for code-correctness testing."""
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n_samples, n_features))
    y = (X[:, 0] + X[:, 1] > 0).astype(int)
    y = np.where(y == 0, "unsuitable", "suitable")
    feature_names = [f"feature_{i}" for i in range(n_features)]
    return X, y, feature_names, "suitability_class"


def bench_model_train_predict(model_id: str, n_samples: int, n_features: int) -> dict:
    """Train and predict with a model, returning timing results."""
    model = create_model(model_id, random_seed=42)

    if model_id in ("AI-003", "AI-005"):
        # Regression model
        X, y, feature_names, target_name = _make_regression_data(
            n_samples, n_features
        )
        split = int(0.8 * n_samples)
        X_train, X_test = X[:split], X[split:]
        y_train, y_test = y[:split], y[split:]

        def train():
            model.train(
                X=X_train,
                y=y_train,
                feature_names=feature_names,
                target_name=target_name,
            )

        def predict():
            model.predict(X_train)

        def evaluate():
            model.evaluate(X_test, y_test)

        train_result = bench(train, n_runs=3)
        predict_result = bench(predict, n_runs=10)
        eval_result = bench(evaluate, n_runs=5)

        return {
            "model_id": model_id,
            "model_type": "regression",
            "n_samples": n_samples,
            "n_features": n_features,
            "train_s": train_result,
            "predict_s": predict_result,
            "evaluate_s": eval_result,
        }

    elif model_id == "AI-010":
        # Classification model
        X, y, feature_names, target_name = _make_classification_data(
            n_samples, n_features
        )
        split = int(0.8 * n_samples)
        X_train, X_test = X[:split], X[split:]
        y_train, y_test = y[:split], y[split:]

        def train():
            model.train(
                X=X_train,
                y=y_train,
                feature_names=feature_names,
                target_name=target_name,
            )

        def predict():
            model.predict(X_train)

        def evaluate():
            model.evaluate(X_test, y_test)

        train_result = bench(train, n_runs=3)
        predict_result = bench(predict, n_runs=10)
        eval_result = bench(evaluate, n_runs=5)

        return {
            "model_id": model_id,
            "model_type": "classification",
            "n_samples": n_samples,
            "n_features": n_features,
            "train_s": train_result,
            "predict_s": predict_result,
            "evaluate_s": eval_result,
        }

    elif model_id == "AI-007":
        # Genetic Algorithm
        variable_bounds = [
            (0, 10),
            (0, 10),
            (1.0, 5.0),
            (100.0, 5000.0),
            (1.0, 5.0),
        ]
        variable_types = [
            "integer",
            "integer",
            "continuous",
            "continuous",
            "continuous",
        ]

        def train():
            model.train(
                variable_bounds=variable_bounds,
                variable_types=variable_types,
            )

        def predict():
            model.predict()

        train_result = bench(train, n_runs=3)
        predict_result = bench(predict, n_runs=5)

        return {
            "model_id": model_id,
            "model_type": "optimisation",
            "n_samples": n_samples,
            "n_features": n_features,
            "train_s": train_result,
            "predict_s": predict_result,
        }

    elif model_id == "AI-008":
        # Reinforcement Learning

        def train():
            model.train(n_episodes=50)

        def predict():
            model.predict()

        train_result = bench(train, n_runs=3)
        predict_result = bench(predict, n_runs=5)

        return {
            "model_id": model_id,
            "model_type": "optimisation",
            "n_samples": n_samples,
            "n_features": n_features,
            "train_s": train_result,
            "predict_s": predict_result,
        }

    else:
        raise ValueError(f"Unknown model ID: {model_id}")


def bench_all_models() -> dict:
    """Benchmark all trainable models at multiple sizes."""
    results = {}

    # Regression models (AI-003, AI-005)
    for model_id in ("AI-003", "AI-005"):
        for n_samples, n_features in [(100, 4), (1000, 4), (5000, 4)]:
            key = f"{model_id}_n{n_samples}_f{n_features}"
            results[key] = bench_model_train_predict(
                model_id, n_samples, n_features
            )

    # Classification model (AI-010)
    for n_samples, n_features in [(100, 4), (1000, 4), (5000, 4)]:
        key = f"AI-010_n{n_samples}_f{n_features}"
        results[key] = bench_model_train_predict("AI-010", n_samples, n_features)

    # Optimisation models (AI-007, AI-008)
    for model_id in ("AI-007", "AI-008"):
        key = f"{model_id}_n{100}_f{4}"
        results[key] = bench_model_train_predict(model_id, 100, 4)

    return results


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Benchmark AI models")
    parser.add_argument("--quick", action="store_true", help="Quick run")
    parser.add_argument("--full", action="store_true", help="Full run with more sizes")
    args = parser.parse_args()

    all_results = {}

    print("=== Benchmark: AI Model Inference & Training ===")
    results = bench_all_models()
    all_results["ai_models"] = results
    save_benchmark("bench_ai_inference", results)

    print("\nDone. Results saved to reports/performance/")


if __name__ == "__main__":
    main()
