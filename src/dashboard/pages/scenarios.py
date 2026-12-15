"""Scenario Configuration page for the Dryland Water Harvesting dashboard.

Allows creation of seasonal, annual, and rainfall-variation simulation
scenarios. All data is synthetic test fixtures — clearly labeled.
"""

from __future__ import annotations

from typing import Any
import logging

import streamlit as st

from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def render() -> None:
    """Render the scenario configuration page."""
    st.title("Scenario Configuration")
    st.caption("Create seasonal, annual, and rainfall-variation simulation scenarios.")

    st.divider()

    # Check if study area is selected
    if not st.session_state.get("study_area_name"):
        st.warning(
            "No study area selected. Please go to 'Study Area' to select one "
            "before configuring scenarios."
        )
        return

    sa = st.session_state["study_area"]
    structures = st.session_state.get("structures", [])

    st.info(
        f"Study Area: {st.session_state['study_area_name']} — "
        f"{sa['catchment_area_km2']} km², "
        f"{len(structures)} structure(s) configured"
    )

    # Scenario type selector
    st.subheader("Create New Scenario")
    scenario_type = st.selectbox(
        "Scenario Type:",
        options=["Seasonal", "Annual", "Rainfall Variation"],
        help="Seasonal: monsoon/post-monsoon/summer period. "
             "Annual: full year. "
             "Rainfall Variation: sensitivity to rainfall changes (50%, 100%, 150%).",
    )

    # Scenario configuration form
    with st.form("scenario_form"):
        st.markdown("**Scenario Parameters**")
        col1, col2, col3 = st.columns(3)
        with col1:
            scenario_id = st.text_input(
                "Scenario ID",
                value="scen_001",
                key="scen_id",
            )
            scenario_name = st.text_input(
                "Scenario Name",
                value="My Scenario",
                key="scen_name",
            )
            start_date = st.date_input(
                "Start Date",
                value=None,
                key="scen_start",
            )
        with col2:
            end_date = st.date_input(
                "End Date",
                value=None,
                key="scen_end",
            )
            time_step = st.selectbox(
                "Time Step (hours)",
                options=[24, 48, 72, 168, 720],
                index=0,
                key="scen_timestep",
                help="24 = daily, 168 = weekly, 720 = monthly.",
            )
        with col3:
            rainfall_factor = st.number_input(
                "Rainfall Variation Factor",
                min_value=0.1,
                max_value=2.0,
                value=1.0,
                step=0.1,
                key="scen_rainfall_factor",
                help="1.0 = baseline rainfall. 0.5 = 50% of baseline. 1.5 = 150%.",
            )
            structures_to_include = st.multiselect(
                "Include Structures:",
                options=[s["structure_id"] for s in structures],
                default=[s["structure_id"] for s in structures],
                key="scen_structures",
            )

        submitted = st.form_submit_button("Create Scenario")
        if submitted:
            if not scenario_id:
                st.error("Scenario ID is required.")
            elif start_date and end_date and start_date > end_date:
                st.error("Start date must be before end date.")
            else:
                new_scenario = {
                    "scenario_id": scenario_id,
                    "scenario_name": scenario_name,
                    "scenario_type": scenario_type,
                    "start_date": str(start_date) if start_date else None,
                    "end_date": str(end_date) if end_date else None,
                    "time_step_hr": time_step,
                    "rainfall_variation_factor": rainfall_factor,
                    "structures": [
                        s for s in structures if s["structure_id"] in structures_to_include
                    ],
                }
                if "scenarios" not in st.session_state:
                    st.session_state["scenarios"] = []
                st.session_state["scenarios"].append(new_scenario)
                st.success(f"Scenario '{scenario_id}' created.")
                st.rerun()

    st.divider()

    # Existing scenarios
    st.subheader("Configured Scenarios")
    scenarios = st.session_state.get("scenarios", [])
    if not scenarios:
        st.info("No scenarios configured yet. Create one using the form above.")
    else:
        import pandas as pd

        df = pd.DataFrame([
            {
                "Scenario ID": s["scenario_id"],
                "Name": s["scenario_name"],
                "Type": s["scenario_type"],
                "Period": f"{s['start_date']} to {s['end_date']}",
                "Time Step (hr)": s["time_step_hr"],
                "Rainfall Factor": s["rainfall_variation_factor"],
                "Structures": len(s["structures"]),
            }
            for s in scenarios
        ])
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Delete scenario
        st.subheader("Remove Scenario")
        scen_to_remove = st.selectbox(
            "Select scenario to remove:",
            options=[f"{s['scenario_id']} ({s['scenario_name']})" for s in scenarios],
        )
        if st.button("Remove Selected Scenario"):
            scen_id = scen_to_remove.split(" ")[0]
            st.session_state["scenarios"] = [
                s for s in scenarios if s["scenario_id"] != scen_id
            ]
            st.success(f"Removed scenario '{scenic_id}'.")
            st.rerun()


# Allow running this page directly for testing
if __name__ == "__main__":
    render()
