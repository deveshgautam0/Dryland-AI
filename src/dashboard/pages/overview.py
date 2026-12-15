"""Overview / Home page for the Dryland Water Harvesting dashboard.

Displays project status, data availability, and quick access to key
capabilities. All information is based on implemented components and
synthetic test fixtures — never presented as real observations.
"""

from __future__ import annotations

from typing import Any
import streamlit as st

from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def render() -> None:
    """Render the overview page."""
    st.title("Overview")
    st.caption("AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India")

    st.divider()

    # Project status summary
    st.subheader("Project Status")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Data Acquisition", "Partial", help="All 7 data source connectors implemented; no genuine data downloaded")
    with col2:
        st.metric("Ontology", "Complete", help="DrylandHarvesting.owl with 55 classes, 60 object properties, 26 datatype properties")
    with col3:
        st.metric("Simulation", "Complete", help="SCS-CN runoff, Horton infiltration, water-balance closure, check dams, farm ponds, contour trenches, percolation tanks")
    with col4:
        st.metric("AI Models", "Partial", help="5 of 10 models trainable; 3 blocked by missing TensorFlow/XGBoost")

    st.divider()

    # Capabilities
    st.subheader("Available Capabilities")
    st.write("Use the sidebar navigation to access each capability:")

    capabilities = [
        ("Study Area", "Select a study area / watershed for simulation (synthetic test fixtures)."),
        ("Geographic Map", "View spatial layers: study area, watersheds, rainfall, soil, land use, elevation, slope, groundwater, structures, simulation outputs."),
        ("Environmental Data", "Explore rainfall, evapotranspiration, soil, land use, terrain, and groundwater data layers."),
        ("Structures", "Configure and view water-harvesting structures: check dams, farm ponds, contour trenches, percolation tanks."),
        ("Scenario Configuration", "Create seasonal, annual, and rainfall-variation simulation scenarios."),
        ("Simulation Execution", "Run hydrological simulations with water-balance calculations and structure interactions."),
        ("AI Predictions", "View AI model outputs (where implemented and trained)."),
        ("Optimisation", "Run Genetic Algorithm and Reinforcement Learning for optimal structure siting."),
        ("Scenario Comparison", "Compare baseline vs intervention scenarios side by side."),
        ("Export Results", "Download simulation outputs, optimisation results, and maps as PNG, PDF, GeoTIFF, CSV, JSON."),
    ]

    for title, description in capabilities:
        with st.container():
            st.markdown(f"**{title}** — {description}")

    st.divider()

    # Data provenance notice
    st.subheader("Data Provenance Notice")
    st.info(
        "All data used in this dashboard is **synthetic test fixture data**. "
        "No genuine data has been downloaded for any of the 7 data sources "
        "(IMD, NASA POWER, NBSS&LUP, Bhuvan NRSC, SRTM DEM, CGWB, India Water Portal). "
        "All outputs are **simulated** — not field-validated observations. "
        "Do not present results as real-world measurements."
    )

    # Current session state
    st.subheader("Current Session State")
    if st.session_state.get("study_area_name"):
        st.success(f"Study area selected: {st.session_state['study_area_name']}")
    else:
        st.warning("No study area selected. Go to 'Study Area' to select one.")

    data_items = [
        ("Rainfall", st.session_state.get("rainfall_series") is not None),
        ("Evapotranspiration", st.session_state.get("et_series") is not None),
        ("Soil Group", st.session_state.get("soil_group") is not None),
        ("Land Use", st.session_state.get("land_use") is not None),
        ("Catchment Area", st.session_state.get("catchment_area_m2") is not None),
        ("Groundwater", st.session_state.get("groundwater_data") is not None),
    ]
    cols = st.columns(3)
    for i, (name, available) in enumerate(data_items):
        with cols[i % 3]:
            icon = "OK" if available else "MISSING"
            st.caption(f"{icon} {name}")

    st.divider()
    st.caption("For technical details, see docs/system_architecture.md and docs/requirements_matrix.md")


# Allow running this page directly for testing
if __name__ == "__main__":
    render()
