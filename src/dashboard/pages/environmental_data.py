"""Environmental Data page for the Dryland Water Harvesting dashboard.

Displays rainfall, evapotranspiration, soil, land use, terrain, and
groundwater data layers. All data is synthetic test fixtures — clearly
labeled and never presented as real observations.
"""

from __future__ import annotations

from typing import Any
import logging

import numpy as np
import pandas as pd
import streamlit as st

from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def _render_data_table(title: str, df: pd.DataFrame, units: dict[str, str]) -> None:
    """Render a data table with units in column headers."""
    st.subheader(title)
    if df.empty:
        st.warning("No data available.")
        return

    # Add units to column names where available
    display_df = df.copy()
    for col in display_df.columns:
        if col in units:
            display_df = display_df.rename(columns={col: f"{col} ({units[col]})"})

    st.dataframe(display_df, use_container_width=True, hide_index=True)


def _render_metric_cards(title: str, metrics: list[tuple[str, str, str]]) -> None:
    """Render metric cards (value, label, help text)."""
    st.subheader(title)
    cols = st.columns(min(4, len(metrics)))
    for i, (label, value, help_text) in enumerate(metrics):
        with cols[i % 4]:
            st.metric(label, value, help=help_text)


def render() -> None:
    """Render the environmental data page."""
    st.title("Environmental Data")
    st.caption("Explore rainfall, evapotranspiration, soil, land use, terrain, and groundwater data.")

    st.divider()

    # Check if study area is selected
    if not st.session_state.get("study_area_name"):
        st.warning(
            "No study area selected. Please go to 'Study Area' to select one "
            "before viewing environmental data."
        )
        return

    sa = st.session_state["study_area"]
    st.info(
        f"Study Area: {st.session_state['study_area_name']} — "
        f"{sa['catchment_area_km2']} km², Soil {sa['soil_group']}, {sa['land_use']}"
    )

    # Generate synthetic environmental data
    n_points = 50
    np.random.seed(42)  # Reproducible

    # Rainfall data (monthly)
    months = [
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
    ]
    monthly_rainfall = np.random.uniform(5, 150, size=12).round(1)
    rainfall_df = pd.DataFrame({
        "Month": months,
        "Rainfall (mm)": monthly_rainfall,
    })

    # ET data (monthly)
    monthly_et = np.random.uniform(50, 200, size=12).round(1)
    et_df = pd.DataFrame({
        "Month": months,
        "ET (mm)": monthly_et,
    })

    # Soil characteristics
    soil_data = pd.DataFrame({
        "Property": ["Field Capacity", "Wilting Point", "Saturation", "Bulk Density", "Organic Matter"],
        "Value (m³/m³)": [0.27, 0.15, 0.41, 1.45, 0.02],
        "Source": ["NBSS&LUP", "NBSS&LUP", "NBSS&LUP", "NBSS&LUP", "NBSS&LUP"],
    })

    # Land use distribution
    land_use_data = pd.DataFrame({
        "Land Use": ["Agricultural", "Forest", "Wasteland", "Built-up", "Grazing"],
        "Area (ha)": [450.0, 200.0, 150.0, 50.0, 150.0],
        "Percentage": [45.0, 20.0, 15.0, 5.0, 15.0],
    })

    # Terrain characteristics
    terrain_data = pd.DataFrame({
        "Property": ["Mean Elevation", "Mean Slope", "Mean Aspect", "Min Elevation", "Max Elevation"],
        "Value": [350.0, 8.5, 180.0, 280.0, 420.0],
        "Unit": ["m", "degrees", "degrees", "m", "m"],
    })

    # Groundwater observations
    gw_data = pd.DataFrame({
        "Station ID": ["GW001", "GW002", "GW003", "GW004", "GW005"],
        "Depth to Water (m)": [15.2, 18.5, 12.8, 22.1, 16.7],
        "Latitude": [22.15, 22.30, 22.35, 22.10, 22.20],
        "Longitude": [77.15, 77.30, 77.20, 77.10, 77.25],
    })

    # Render sections
    st.subheader("Rainfall Data")
    _render_data_table("Monthly Rainfall", rainfall_df, {"Rainfall (mm)": "mm"})
    st.bar_chart(rainfall_df.set_index("Month"))

    st.divider()

    st.subheader("Evapotranspiration Data")
    _render_data_table("Monthly ET", et_df, {"ET (mm)": "mm"})
    st.bar_chart(et_df.set_index("Month"))

    st.divider()

    st.subheader("Soil Characteristics")
    _render_data_table("Soil Properties", soil_data, {"Value (m³/m³)": "m³/m³"})

    st.divider()

    st.subheader("Land Use / Land Cover")
    _render_data_table("Land Use Distribution", land_use_data, {"Area (ha)": "ha", "Percentage": "%"})
    st.bar_chart(land_use_data.set_index("Land Use")["Area (ha)"])

    st.divider()

    st.subheader("Terrain Characteristics")
    _render_data_table("Terrain Properties", terrain_data, {})

    st.divider()

    st.subheader("Groundwater Observations")
    _render_data_table("Groundwater Levels", gw_data, {"Depth to Water (m)": "m"})

    st.divider()

    # Data provenance notice
    st.subheader("Data Provenance Notice")
    st.info(
        "All environmental data is **synthetic test fixture data**. "
        "No genuine data has been downloaded for any data source. "
        "Values are generated for demonstration purposes only and "
        "should not be used for decision-making without real data."
    )


# Allow running this page directly for testing
if __name__ == "__main__":
    render()
