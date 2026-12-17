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

The data-origin banner is generated from `src.utils.data_status` and is
shown on every page. It is never hard-coded in any page module.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
import logging

import streamlit as st

from src.utils.data_status import build_data_status, generate_banner
from src.utils.logging_config import get_logger
from src.utils.path_manager import OUTPUTS_DIR
from src.utils.provenance import DataMode, set_data_mode
from src.dashboard.real_data_demo import (
    get_available_stations,
    get_data_mode_label,
    is_real_mode_available,
)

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
        "data_mode": DataMode.TEST.value,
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
    """Render the data status panel in the sidebar.

    The banner text is generated from `src.utils.data_status.build_data_status`,
    which inspects files on disk and their provenance sidecars. It is never
    hard-coded in any page module.

    Includes a data-mode selector (synthetic test data vs real data demo).
    """
    st.sidebar.divider()
    st.sidebar.subheader("Data Status")

    status = build_data_status()

    # Banner (generated, never hard-coded)
    banner = generate_banner(status)
    if status.data_mode == "real":
        st.sidebar.success(banner)
    else:
        st.sidebar.info(banner)

    # Data-mode selector
    st.sidebar.divider()
    st.sidebar.subheader("Data Mode")

    real_available = is_real_mode_available()
    current_mode = st.session_state.get("data_mode", DataMode.TEST.value)

    # Determine if real mode is disabled
    real_disabled = not real_available

    selected_mode = st.sidebar.radio(
        "Data source:",
        options=["Synthetic test data", "Real data (demo)"],
        index=0 if current_mode == DataMode.TEST.value else 1,
        disabled=not real_available,
        help="Synthetic test data uses fixtures. Real data (demo) uses verified "
        "observations from data/raw/ (PIPELINE DEMO, NOT DRYLAND).",
    )

    # Update mode and provenance module if changed
    new_mode = DataMode.REAL.value if selected_mode == "Real data (demo)" else DataMode.TEST.value
    if new_mode != current_mode:
        set_data_mode(new_mode)
        st.session_state["data_mode"] = new_mode

    if real_disabled:
        st.sidebar.caption(
            "Real data disabled: no verified data sources found in data/raw/. "
            "Download IMD, NASA POWER, CGWB, Bhuvan NRSC, or India Water Portal "
            "data first."
        )

    # Checksums and run ID
    st.sidebar.caption(f"Run ID: {status.run_id}")
    if status.dataset_checksums:
        st.sidebar.caption("Dataset checksums (SHA-256):")
        for name, checksum in status.dataset_checksums.items():
            st.sidebar.caption(f"  {name}: {checksum[:16]}...")

    # Source summary
    real_count = status.real_source_count
    total_count = status.total_source_count
    st.sidebar.caption(
        f"Verified real sources: {real_count}/{total_count}"
    )
    if status.unverified_sources:
        st.sidebar.caption(
            f"Unverified: {', '.join(status.unverified_sources)}"
        )
    if status.missing_sources:
        st.sidebar.caption(
            f"Not downloaded: {', '.join(status.missing_sources)}"
        )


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
