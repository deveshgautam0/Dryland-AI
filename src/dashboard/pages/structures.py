"""Water-Harvesting Structures page for the Dryland Water Harvesting dashboard.

Allows configuration of water-harvesting structures: check dams, farm ponds,
contour trenches, and percolation tanks. All parameters use documented,
assumed values with sources cited.
"""

from __future__ import annotations

from typing import Any
import logging

import streamlit as st

from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def render() -> None:
    """Render the water-harvesting structures page."""
    st.title("Water-Harvesting Structures")
    st.caption("Configure and view water-harvesting structures for simulation.")

    st.divider()

    # Parameter source notice
    st.info(
        "All structure parameters use **documented assumed values** with "
        "literature sources (ICAR-CRIDA, Todd & Mays). These are not "
        "measured/calibrated values. Site-specific calibration is required "
        "before production use."
    )

    # Check if study area is selected
    if not st.session_state.get("study_area_name"):
        st.warning(
            "No study area selected. Please go to 'Study Area' to select one "
            "before configuring structures."
        )
        return

    sa = st.session_state["study_area"]
    catchment_area_m2 = sa["catchment_area_m2"]

    st.info(
        f"Study Area: {st.session_state['study_area_name']} — "
        f"{sa['catchment_area_km2']} km² ({catchment_area_m2:,.0f} m²)"
    )

    # Initialize structures in session state if not present
    if "structures" not in st.session_state:
        st.session_state["structures"] = []

    # Structure type tabs
    st.subheader("Add New Structure")
    tab1, tab2, tab3, tab4 = st.tabs(
        ["Check Dam", "Farm Pond", "Contour Trench", "Percolation Tank"]
    )

    with tab1:
        _render_check_dam_form(catchment_area_m2)

    with tab2:
        _render_farm_pond_form(catchment_area_m2)

    with tab3:
        _render_contour_trench_form(catchment_area_m2)

    with tab4:
        _render_percolation_tank_form(catchment_area_m2)

    st.divider()

    # Existing structures
    st.subheader("Configured Structures")
    structures = st.session_state.get("structures", [])
    if not structures:
        st.info("No structures configured yet. Add structures using the tabs above.")
    else:
        # Display structures as a table
        import pandas as pd

        df = pd.DataFrame(structures)
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Total capacity
        total_capacity = sum(s.get("storage_capacity_m3", 0) for s in structures)
        st.metric("Total Storage Capacity", f"{total_capacity:,.0f} m³")

        # Delete structure
        st.subheader("Remove Structure")
        struct_to_remove = st.selectbox(
            "Select structure to remove:",
            options=[f"{s['structure_id']} ({s['structure_type']})" for s in structures],
        )
        if st.button("Remove Selected Structure"):
            struct_id = struct_to_remove.split(" ")[0]
            st.session_state["structures"] = [
                s for s in structures if s["structure_id"] != struct_id
            ]
            st.success(f"Removed {struct_id}.")
            st.rerun()


def _render_check_dam_form(catchment_area_m2: float) -> None:
    """Render check dam configuration form."""
    with st.form("check_dam_form"):
        st.markdown("**Check Dam Parameters**")
        col1, col2, col3 = st.columns(3)
        with col1:
            structure_id = st.text_input("Structure ID", value="CD001", key="cd_id")
            catchment_area = st.number_input(
                "Catchment Area (m²)",
                min_value=100.0,
                max_value=float(catchment_area_m2),
                value=min(2500.0, catchment_area_m2),
                step=100.0,
                key="cd_catchment",
            )
            dam_height = st.number_input(
                "Dam Height (m)",
                min_value=1.0,
                max_value=10.0,
                value=2.0,
                step=0.5,
                key="cd_height",
            )
        with col2:
            trap_efficiency = st.number_input(
                "Trap Efficiency (0-1)",
                min_value=0.0,
                max_value=1.0,
                value=0.6,
                step=0.05,
                key="cd_trap",
                help="Fraction of runoff retained. Typical range 0.4-0.8 (ICAR-CRIDA, 2010).",
            )
            infiltration_rate = st.number_input(
                "Infiltration Rate (mm/hr)",
                min_value=0.0,
                max_value=20.0,
                value=5.0,
                step=0.5,
                key="cd_infil",
                help="Typical range 2-10 mm/hr for dryland soils (ICAR-CRIDA, 2015).",
            )
        with col3:
            recharge_coeff = st.number_input(
                "Recharge Coefficient (0-1)",
                min_value=0.0,
                max_value=1.0,
                value=0.3,
                step=0.05,
                key="cd_recharge",
                help="Fraction of infiltration reaching groundwater. Typical range 0.1-0.5 (Todd & Mays, 2005).",
            )
            evaporation_loss = st.number_input(
                "Evaporation Loss (mm/day)",
                min_value=0.0,
                max_value=20.0,
                value=3.0,
                step=0.5,
                key="cd_evap",
            )

        submitted = st.form_submit_button("Add Check Dam")
        if submitted:
            # Calculate storage capacity using empirical relationship
            storage_capacity = catchment_area * dam_height * trap_efficiency

            new_structure = {
                "structure_id": structure_id,
                "structure_type": "check_dam",
                "catchment_area_m2": catchment_area,
                "dam_height_m": dam_height,
                "trap_efficiency": trap_efficiency,
                "infiltration_rate_mm_hr": infiltration_rate,
                "recharge_coefficient": recharge_coeff,
                "evaporation_loss_mm_day": evaporation_loss,
                "storage_capacity_m3": storage_capacity,
                "parameter_origin": {
                    "storage_capacity_m3": "assumed (ICAR-CRIDA, 2010)",
                    "trap_efficiency": "assumed (ICAR-CRIDA, 2010)",
                    "recharge_coefficient": "assumed (Todd & Mays, 2005)",
                    "infiltration_rate_mm_hr": "assumed (ICAR-CRIDA, 2015)",
                },
            }
            st.session_state["structures"].append(new_structure)
            st.success(f"Added check dam '{structure_id}' (capacity: {storage_capacity:,.0f} m³).")
            st.rerun()


def _render_farm_pond_form(catchment_area_m2: float) -> None:
    """Render farm pond configuration form."""
    with st.form("farm_pond_form"):
        st.markdown("**Farm Pond Parameters**")
        col1, col2, col3 = st.columns(3)
        with col1:
            structure_id = st.text_input("Structure ID", value="FP001", key="fp_id")
            surface_area = st.number_input(
                "Surface Area (m²)",
                min_value=100.0,
                max_value=float(catchment_area_m2),
                value=min(500.0, catchment_area_m2),
                step=50.0,
                key="fp_area",
            )
            avg_depth = st.number_input(
                "Average Depth (m)",
                min_value=1.0,
                max_value=10.0,
                value=3.0,
                step=0.5,
                key="fp_depth",
            )
        with col2:
            fill_factor = st.number_input(
                "Fill Factor (0-1)",
                min_value=0.0,
                max_value=1.0,
                value=0.75,
                step=0.05,
                key="fp_fill",
                help="Typical range 0.6-0.9 (ICAR-CRIDA, 2012).",
            )
            infiltration_rate = st.number_input(
                "Infiltration Rate (mm/hr)",
                min_value=0.0,
                max_value=20.0,
                value=5.0,
                step=0.5,
                key="fp_infil",
            )
        with col3:
            recharge_coeff = st.number_input(
                "Recharge Coefficient (0-1)",
                min_value=0.0,
                max_value=1.0,
                value=0.3,
                step=0.05,
                key="fp_recharge",
            )
            evaporation_loss = st.number_input(
                "Evaporation Loss (mm/day)",
                min_value=0.0,
                max_value=20.0,
                value=4.0,
                step=0.5,
                key="fp_evap",
            )

        submitted = st.form_submit_button("Add Farm Pond")
        if submitted:
            # Storage capacity using prismoidal approximation
            storage_capacity = surface_area * avg_depth * fill_factor

            new_structure = {
                "structure_id": structure_id,
                "structure_type": "farm_pond",
                "surface_area_m2": surface_area,
                "average_depth_m": avg_depth,
                "fill_factor": fill_factor,
                "infiltration_rate_mm_hr": infiltration_rate,
                "recharge_coefficient": recharge_coeff,
                "evaporation_loss_mm_day": evaporation_loss,
                "storage_capacity_m3": storage_capacity,
                "parameter_origin": {
                    "storage_capacity_m3": "assumed (ICAR-CRIDA, 2012)",
                    "fill_factor": "assumed (ICAR-CRIDA, 2012)",
                    "recharge_coefficient": "assumed (Todd & Mays, 2005)",
                    "infiltration_rate_mm_hr": "assumed (ICAR-CRIDA, 2015)",
                },
            }
            st.session_state["structures"].append(new_structure)
            st.success(f"Added farm pond '{structure_id}' (capacity: {storage_capacity:,.0f} m³).")
            st.rerun()


def _render_contour_trench_form(catchment_area_m2: float) -> None:
    """Render contour trench configuration form."""
    with st.form("contour_trench_form"):
        st.markdown("**Contour Trench Parameters**")
        col1, col2, col3 = st.columns(3)
        with col1:
            structure_id = st.text_input("Structure ID", value="CT001", key="ct_id")
            trench_length = st.number_input(
                "Trench Length (m)",
                min_value=10.0,
                max_value=5000.0,
                value=100.0,
                step=10.0,
                key="ct_length",
            )
            top_width = st.number_input(
                "Top Width (m)",
                min_value=0.5,
                max_value=5.0,
                value=2.0,
                step=0.5,
                key="ct_top_width",
            )
        with col2:
            bottom_width = st.number_input(
                "Bottom Width (m)",
                min_value=0.3,
                max_value=3.0,
                value=0.5,
                step=0.5,
                key="ct_bottom_width",
            )
            depth = st.number_input(
                "Depth (m)",
                min_value=0.5,
                max_value=3.0,
                value=1.0,
                step=0.5,
                key="ct_depth",
            )
        with col3:
            infiltration_rate = st.number_input(
                "Infiltration Rate (mm/hr)",
                min_value=0.0,
                max_value=20.0,
                value=5.0,
                step=0.5,
                key="ct_infil",
            )
            recharge_coeff = st.number_input(
                "Recharge Coefficient (0-1)",
                min_value=0.0,
                max_value=1.0,
                value=0.3,
                step=0.05,
                key="ct_recharge",
            )

        submitted = st.form_submit_button("Add Contour Trench")
        if submitted:
            # Storage capacity: trapezoidal cross-section × length
            cross_section_area = (top_width + bottom_width) / 2.0 * depth
            storage_capacity = cross_section_area * trench_length

            new_structure = {
                "structure_id": structure_id,
                "structure_type": "contour_trench",
                "trench_length_m": trench_length,
                "top_width_m": top_width,
                "bottom_width_m": bottom_width,
                "depth_m": depth,
                "catchment_area_m2": catchment_area_m2,
                "infiltration_rate_mm_hr": infiltration_rate,
                "recharge_coefficient": recharge_coeff,
                "storage_capacity_m3": storage_capacity,
                "parameter_origin": {
                    "storage_capacity_m3": "assumed (ICAR-CRIDA, 2015)",
                    "infiltration_rate_mm_hr": "assumed (ICAR-CRIDA, 2015)",
                    "recharge_coefficient": "assumed (Todd & Mays, 2005)",
                },
            }
            st.session_state["structures"].append(new_structure)
            st.success(
                f"Added contour trench '{structure_id}' "
                f"(capacity: {storage_capacity:,.0f} m³)."
            )
            st.rerun()


def _render_percolation_tank_form(catchment_area_m2: float) -> None:
    """Render percolation tank configuration form."""
    with st.form("percolation_tank_form"):
        st.markdown("**Percolation Tank Parameters**")
        col1, col2, col3 = st.columns(3)
        with col1:
            structure_id = st.text_input("Structure ID", value="PT001", key="pt_id")
            surface_area = st.number_input(
                "Surface Area (m²)",
                min_value=100.0,
                max_value=float(catchment_area_m2),
                value=min(500.0, catchment_area_m2),
                step=50.0,
                key="pt_area",
            )
            avg_depth = st.number_input(
                "Average Depth (m)",
                min_value=1.0,
                max_value=10.0,
                value=3.0,
                step=0.5,
                key="pt_depth",
            )
        with col2:
            fill_factor = st.number_input(
                "Fill Factor (0-1)",
                min_value=0.0,
                max_value=1.0,
                value=0.70,
                step=0.05,
                key="pt_fill",
                help="Typical range 0.6-0.8 (ICAR-CRIDA, 2010).",
            )
            infiltration_rate = st.number_input(
                "Infiltration Rate (mm/hr)",
                min_value=0.0,
                max_value=20.0,
                value=5.0,
                step=0.5,
                key="pt_infil",
            )
        with col3:
            recharge_coeff = st.number_input(
                "Recharge Coefficient (0-1)",
                min_value=0.0,
                max_value=1.0,
                value=0.3,
                step=0.05,
                key="pt_recharge",
            )
            evaporation_loss = st.number_input(
                "Evaporation Loss (mm/day)",
                min_value=0.0,
                max_value=20.0,
                value=4.0,
                step=0.5,
                key="pt_evap",
            )

        submitted = st.form_submit_button("Add Percolation Tank")
        if submitted:
            # Storage capacity using prismoidal approximation
            storage_capacity = surface_area * avg_depth * fill_factor

            new_structure = {
                "structure_id": structure_id,
                "structure_type": "percolation_tank",
                "surface_area_m2": surface_area,
                "average_depth_m": avg_depth,
                "fill_factor": fill_factor,
                "infiltration_rate_mm_hr": infiltration_rate,
                "recharge_coefficient": recharge_coeff,
                "evaporation_loss_mm_day": evaporation_loss,
                "storage_capacity_m3": storage_capacity,
                "parameter_origin": {
                    "storage_capacity_m3": "assumed (ICAR-CRIDA, 2010)",
                    "fill_factor": "assumed (ICAR-CRIDA, 2010)",
                    "recharge_coefficient": "assumed (Todd & Mays, 2005)",
                    "infiltration_rate_mm_hr": "assumed (ICAR-CRIDA, 2015)",
                },
            }
            st.session_state["structures"].append(new_structure)
            st.success(
                f"Added percolation tank '{structure_id}' "
                f"(capacity: {storage_capacity:,.0f} m³)."
            )
            st.rerun()


# Allow running this page directly for testing
if __name__ == "__main__":
    render()
