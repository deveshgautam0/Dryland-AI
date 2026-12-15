"""Main dashboard entry point for the Dryland Water Harvesting project.

Provides a Streamlit-based interactive dashboard with page routing for:
- Overview / Home
- Study Area Selection
- Geographic Map Visualization
- Environmental Data (rainfall, soil, land use, terrain, groundwater)
- Water-Harvesting Structures
- Scenario Configuration
- Simulation Execution
- AI Prediction Results
- Optimisation Recommendations
- Scenario Comparison
- Export / Download

The dashboard delegates all scientific computation to existing service
modules (simulation engine, optimisation engine, integration pipeline,
visualization modules) and does not duplicate calculations in the UI.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
import logging

import streamlit as st

from src.utils.logging_config import get_logger
from src.utils.path_manager import OUTPUTS_DIR

logger = get_logger(__name__)

# Page import order determines sidebar order
PAGES: list[dict[str, str]] = [
    {"key": "overview", "title": "Overview", "module": "src.dashboard.pages.overview", "func": "render"},
    {"key": "study_area", "title": "Study Area", "module": "src.dashboard.pages.study_area", "func": "render"},
    {"key": "geographic_map", "title": "Geographic Map", "module": "src.dashboard.pages.geographic_map", "func": "render"},
    {"key": "environmental_data", "title": "Environmental Data", "module": "src.dashboard.pages.environmental_data", "func": "render"},
    {"key": "structures", "title": "Structures", "module": "src.dashboard.pages.structures", "func": "render"},
    {"key": "scenarios", "title": "Scenario Configuration", "module": "src.dashboard.pages.scenarios", "func": "render"},
    {"key": "simulation", "title": "Simulation Execution", "module": "src.dashboard.pages.simulation", "func": "render"},
    {"key": "ai_predictions", "title": "AI Predictions", "module": "src.dashboard.pages.ai_predictions", "func": "render"},
    {"key": "optimisation", "title": "Optimisation", "module": "src.dashboard.pages.optimisation", "func": "render"},
    {"key": "comparison", "title": "Scenario Comparison", "module": "src.dashboard.pages.comparison", "func": "render"},
    {"key": "export", "title": "Export Results", "module": "src.dashboard.pages.export", "func": "render"},
    {"key": "reporting", "title": "Reports & Export", "module": "src.dashboard.pages.reporting", "func": "render"},
]


def _init_session_state() -> None:
    """Initialize Streamlit session state with default values."""
    defaults: dict[str, Any] = {
        "dashboard_initialized": True,
        "study_area": None,
        "study_area_name": None,
        "rainfall_series": None,
        "et_series": None,
        "soil_group": None,
        "land_use": None,
        "catchment_area_m2": None,
        "groundwater_data": None,
        "simulation_output": None,
        "simulation_running": False,
        "simulation_error": None,
        "optimisation_output": None,
        "optimisation_running": False,
        "optimisation_error": None,
        "comparison_results": None,
        "export_ready": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _render_sidebar() -> str:
    """Render the sidebar navigation and return the selected page key."""
    st.sidebar.title("Dryland Water Harvesting")
    st.sidebar.caption("AI-Based Sustainable Water Harvesting Simulation")
    st.sidebar.divider()

    st.sidebar.subheader("Navigation")
    page_titles = [p["title"] for p in PAGES]
    selected_title = st.sidebar.radio("Go to", page_titles, label_visibility="collapsed")

    selected_page = next(p for p in PAGES if p["title"] == selected_title)
    return selected_page["key"]


def _render_data_status() -> None:
    """Render the data availability status panel in the sidebar."""
    st.sidebar.divider()
    st.sidebar.subheader("Data Status")

    # Check which data sources are available
    data_items = [
        ("Rainfall (IMD)", st.session_state.get("rainfall_series") is not None),
        ("Evapotranspiration (NASA POWER)", st.session_state.get("et_series") is not None),
        ("Soil (NBSS&LUP)", st.session_state.get("soil_group") is not None),
        ("Land Use (Bhuvan NRSC)", st.session_state.get("land_use") is not None),
        ("Catchment Area (SRTM DEM)", st.session_state.get("catchment_area_m2") is not None),
        ("Groundwater (CGWB)", st.session_state.get("groundwater_data") is not None),
    ]

    for name, available in data_items:
        icon = "OK" if available else "MISSING"
        st.sidebar.caption(f"{icon} {name}")

    if st.session_state.get("study_area_name"):
        st.sidebar.caption(f"Study Area: {st.session_state['study_area_name']}")


def _render_provenance_legend() -> None:
    """Render a provenance legend in the sidebar."""
    st.sidebar.divider()
    st.sidebar.subheader("Data Provenance")
    st.sidebar.caption("OK Observed (measured)")
    st.sidebar.caption("PREDICTED (AI model output)")
    st.sidebar.caption("SIMULATED (simulation output)")
    st.sidebar.caption("SYNTHETIC (test fixture - not real)")


def main() -> None:
    """Main entry point for the Streamlit dashboard."""
    st.set_page_config(
        page_title="Dryland Water Harvesting Dashboard",
        page_icon="OK",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    _init_session_state()

    page_key = _render_sidebar()
    _render_data_status()
    _render_provenance_legend()

    # Route to the selected page
    page_module_name = next(p["module"] for p in PAGES if p["key"] == page_key)
    page_func_name = next(p["func"] for p in PAGES if p["key"] == page_key)

    try:
        module = __import__(page_module_name, fromlist=[page_func_name])
        page_func = getattr(module, page_func_name)
        page_func()
    except Exception as exc:  # noqa: BLE001 - show error in UI
        logger.exception("Error rendering page %s", page_key)
        st.error(f"Error loading page '{page_key}': {exc}")
        st.exception(exc)


if __name__ == "__main__":
    main()
