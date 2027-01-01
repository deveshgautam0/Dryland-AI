"""Study Area selection page for the Dryland Water Harvesting dashboard.

Allows selection of a study area / watershed for simulation. Since TD-001
(watershed selection) is UNRESOLVED, only synthetic test fixtures are
available — clearly labeled as such.
"""

from __future__ import annotations

from typing import Any
import streamlit as st

from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def render() -> None:
    """Render the study area selection page."""
    st.title("Study Area Selection")
    st.caption("Select a study area / watershed for simulation.")

    st.divider()

    # Unresolved decision notice
    st.warning(
        "TD-001 (Watershed Selection) is UNRESOLVED: no specific watershed "
        "has been selected. Only synthetic test fixtures are available. "
        "Results are illustrative and not field-validated."
    )

    # Pre-defined synthetic study areas
    st.subheader("Available Study Areas (Synthetic Test Fixtures)")

    study_areas = {
        "Dryland Watershed A (Rajasthan)": {
            "description": "Synthetic catchment in Rajasthan, semi-arid climate.",
            "catchment_area_km2": 150.0,
            "soil_group": "C",
            "land_use": "agricultural",
            "avg_rainfall_mm_year": 450,
            "groundwater_depth_m": 25.0,
        },
        "Dryland Watershed B (Gujarat)": {
            "description": "Synthetic catchment in Gujarat, arid climate.",
            "catchment_area_km2": 200.0,
            "soil_group": "D",
            "land_use": "wasteland",
            "avg_rainfall_mm_year": 380,
            "groundwater_depth_m": 40.0,
        },
        "Dryland Watershed C (Maharashtra)": {
            "description": "Synthetic catchment in Maharashtra, semi-arid climate.",
            "catchment_area_km2": 120.0,
            "soil_group": "B",
            "land_use": "agricultural",
            "avg_rainfall_mm_year": 520,
            "groundwater_depth_m": 18.0,
        },
    }

    col1, col2 = st.columns([1, 2])

    with col1:
        selected_name = st.radio(
            "Select study area:",
            options=list(study_areas.keys()),
            label_visibility="collapsed",
        )

    with col2:
        area = study_areas[selected_name]
        st.markdown(f"**Description:** {area['description']}")
        st.markdown(f"**Catchment Area:** {area['catchment_area_km2']} km²")
        st.markdown(f"**Soil Group:** {area['soil_group']}")
        st.markdown(f"**Land Use:** {area['land_use']}")
        st.markdown(f"**Avg Annual Rainfall:** {area['avg_rainfall_mm_year']} mm")
        st.markdown(f"**Avg Groundwater Depth:** {area['groundwater_depth_m']} m")

    st.divider()

    # Custom study area
    st.subheader("Or Define a Custom Study Area")
    st.caption("Enter custom parameters for a synthetic study area.")

    col1, col2, col3 = st.columns(3)
    with col1:
        custom_name = st.text_input("Study Area Name", value="Custom Watershed")
        custom_area_km2 = st.number_input(
            "Catchment Area (km²)",
            min_value=1.0,
            max_value=10000.0,
            value=100.0,
            step=10.0,
        )
    with col2:
        custom_soil = st.selectbox("Soil Group", options=["A", "B", "C", "D"], index=2)
        custom_land_use = st.selectbox(
            "Land Use",
            options=["agricultural", "forest", "wasteland", "built_up", "grazing"],
            index=0,
        )
    with col3:
        custom_rainfall = st.number_input(
            "Avg Annual Rainfall (mm)",
            min_value=100.0,
            max_value=2000.0,
            value=500.0,
            step=50.0,
        )
        custom_gw_depth = st.number_input(
            "Groundwater Depth (m)",
            min_value=5.0,
            max_value=100.0,
            value=25.0,
            step=5.0,
        )

    st.divider()

    # Confirm selection
    st.subheader("Confirm Selection")

    selected_area = study_areas.get(selected_name) or {
        "description": custom_name,
        "catchment_area_km2": custom_area_km2,
        "soil_group": custom_soil,
        "land_use": custom_land_use,
        "avg_rainfall_mm_year": custom_rainfall,
        "groundwater_depth_m": custom_gw_depth,
    }

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Select This Study Area", type="primary"):
            st.session_state["study_area"] = {**selected_area, "catchment_area_m2": selected_area["catchment_area_km2"] * 1e6}
            st.session_state["study_area_name"] = (
                selected_name
                if selected_name in study_areas
                else custom_name
            )
            st.session_state["catchment_area_m2"] = (
                selected_area["catchment_area_km2"] * 1e6
            )  # Convert km² to m²
            st.session_state["soil_group"] = selected_area["soil_group"]
            st.session_state["land_use"] = selected_area["land_use"]
            st.success(f"Study area '{st.session_state['study_area_name']}' selected.")
            st.rerun()

    with col2:
        if st.button("Clear Selection"):
            st.session_state["study_area"] = None
            st.session_state["study_area_name"] = None
            st.session_state["catchment_area_m2"] = None
            st.session_state["soil_group"] = None
            st.session_state["land_use"] = None
            st.success("Study area cleared.")
            st.rerun()

    # Show currently selected area
    if st.session_state.get("study_area_name"):
        st.divider()
        st.subheader("Currently Selected")
        sa = st.session_state["study_area"]
        st.info(
            f"**{st.session_state['study_area_name']}** — "
            f"{sa['catchment_area_km2']} km², "
            f"Soil {sa['soil_group']}, "
            f"{sa['land_use']}, "
            f"{sa['avg_rainfall_mm_year']} mm/yr rainfall"
        )


# Allow running this page directly for testing
if __name__ == "__main__":
    render()
