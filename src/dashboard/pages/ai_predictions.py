"""AI Predictions page for the Dryland Water Harvesting dashboard.

Displays AI model outputs where models are implemented and trainable.
Blocked models (TensorFlow/XGBoost) are clearly marked as unavailable.
"""

from __future__ import annotations

from typing import Any
import logging

import numpy as np
import pandas as pd
import streamlit as st

from src.models.model_implementations import (
    create_model,
    get_available_models,
)
from src.utils.data_status import build_data_status, generate_banner
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def render() -> None:
    """Render the AI predictions page."""
    st.title("AI Predictions")
    st.caption("View AI model outputs where models are implemented and trained.")

    st.divider()

    # Model status overview
    st.subheader("Model Availability")
    model_status = get_available_models()

    # Display model status table
    status_data = []
    for mid, info in model_status.items():
        status_data.append({
            "Model ID": mid,
            "Name": info["name"],
            "Category": info["category"],
            "Framework": info["framework"],
            "Architecture": info["architecture_status"],
            "Implementation Ready": "Yes" if info["implementation_ready"] else "No",
            "Blocker": info["blocker"] or "—",
        })
    st.dataframe(pd.DataFrame(status_data), use_container_width=True, hide_index=True)

    st.divider()

    # Model selection
    st.subheader("Run AI Model Prediction")

    # Filter to only trainable models
    trainable_models = [
        mid for mid, info in model_status.items()
        if info["implementation_ready"]
    ]

    if not trainable_models:
        st.error("No trainable models available. All models are blocked by missing dependencies.")
        return

    selected_model = st.selectbox(
        "Select AI Model:",
        options=trainable_models,
        help="Only trainable models are shown. Blocked models require missing dependencies (TensorFlow/XGBoost).",
    )

    # Show model details
    if selected_model:
        info = model_status[selected_model]
        st.info(
            f"**{info['name']}** — {info['category']} "
            f"(Framework: {info['framework']}, Architecture: {info['architecture_status']})"
        )

    # Input data section
    st.subheader("Input Data")
    status = build_data_status()
    banner = generate_banner(status)
    if status.data_mode == "real":
        st.success(banner)
    else:
        st.info(banner)
    st.caption("Provide input features for prediction.")

    # Get model data spec to understand required features
    from src.models.data_prep import get_model_data_spec

    try:
        data_spec = get_model_data_spec(selected_model)
        feature_names = [f.name for f in data_spec.features]
        target_name = data_spec.target.name if data_spec.target else "target"
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not load data spec for %s: %s", selected_model, exc)
        feature_names = ["feature_1", "feature_2", "feature_3"]
        target_name = "target"

    st.write(f"**Target:** {target_name}")
    st.write(f"**Features:** {', '.join(feature_names)}")

    # Input form
    with st.form("ai_prediction_form"):
        st.markdown("**Enter Feature Values**")
        input_values = {}
        cols = st.columns(3)
        for i, fname in enumerate(feature_names):
            with cols[i % 3]:
                input_values[fname] = st.number_input(
                    fname,
                    value=0.0,
                    step=0.1,
                    key=f"ai_input_{fname}",
                )

        submitted = st.form_submit_button("Run Prediction")
        if submitted:
            _run_ai_prediction(selected_model, feature_names, target_name, input_values)

    # Show previous results if available
    if "ai_prediction_results" in st.session_state:
        st.divider()
        st.subheader("Previous Prediction Results")
        results = st.session_state["ai_prediction_results"]
        for mid, result in results.items():
            st.markdown(f"**{mid}**")
            st.json(result)


def _run_ai_prediction(
    model_id: str,
    feature_names: list[str],
    target_name: str,
    input_values: dict[str, float],
) -> None:
    """Run AI model prediction and display results."""
    try:
        # Create model instance
        model = create_model(model_id)

        # Prepare input array
        X = np.array([[input_values[fname] for fname in feature_names]], dtype=float)

        # Train the model with synthetic data (for demonstration)
        # In a real scenario, this would use trained weights
        n_samples = 50
        X_train = np.random.default_rng(42).normal(size=(n_samples, len(feature_names)))
        y_train = np.random.default_rng(42).normal(size=n_samples)

        model.train(
            X=X_train,
            y=y_train,
            feature_names=feature_names,
            target_name=target_name,
        )

        # Make prediction
        result = model.predict(X)

        # Store results
        if "ai_prediction_results" not in st.session_state:
            st.session_state["ai_prediction_results"] = {}

        st.session_state["ai_prediction_results"][model_id] = {
            "predictions": result.predictions.tolist() if hasattr(result.predictions, "tolist") else result.predictions,
            "metrics": result.metrics,
            "is_trained": result.is_trained,
            "is_simulated": result.is_simulated,
            "input_values": input_values,
        }

        # Display results
        st.divider()
        st.subheader("Prediction Results")

        col1, col2 = st.columns(2)
        with col1:
            st.metric("Model", model_id)
            st.metric("Is Trained", "Yes" if result.is_trained else "No")
        with col2:
            st.metric("Is Simulated", "Yes" if result.is_simulated else "No")
            if result.metrics:
                st.metric("Metrics", str(result.metrics))

        st.markdown("**Predictions:**")
        predictions = result.predictions
        if hasattr(predictions, "tolist"):
            predictions = predictions.tolist()
        st.write(predictions)

        st.info(
            "This is a simulated prediction using synthetic training data. "
            "Not field-validated. Do not present as real-world results."
        )

    except Exception as exc:  # noqa: BLE001
        logger.exception("AI prediction failed for %s", model_id)
        st.error(f"Prediction failed: {exc}")


# Allow running this page directly for testing
if __name__ == "__main__":
    render()
