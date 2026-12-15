"""Simulation Execution page for the Dryland Water Harvesting dashboard.

Runs hydrological simulations using the WaterHarvestingSimulationEngine.
All outputs are simulated — clearly distinguished from observed measurements.
"""

from __future__ import annotations

from typing import Any
import logging

import pandas as pd
import streamlit as st

from src.simulation.scenario import create_seasonal_scenario, create_annual_scenario, create_rainfall_variation_scenario
from src.simulation.simulation_engine import (
    WaterHarvestingSimulationEngine,
    SimulationInputs,
    build_simulation_inputs,
)
from src.simulation.structures import (
    create_check_dam,
    create_farm_pond,
    create_contour_trench,
    create_percolation_tank,
)
from src.simulation.water_balance import SoilGroup
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def render() -> None:
    """Render the simulation execution page."""
    st.title("Simulation Execution")
    st.caption("Run hydrological simulations using the simulation engine.")

    st.divider()

    # Check prerequisites
    if not st.session_state.get("study_area_name"):
        st.warning(
            "No study area selected. Please go to 'Study Area' to select one "
            "before running simulations."
        )
        return

    scenarios = st.session_state.get("scenarios", [])
    if not scenarios:
        st.warning(
            "No scenarios configured. Please go to 'Scenario Configuration' "
            "to create at least one scenario."
        )
        return

    sa = st.session_state["study_area"]
    structures = st.session_state.get("structures", [])

    st.info(
        f"Study Area: {st.session_state['study_area_name']} — "
        f"{sa['catchment_area_km2']} km², "
        f"{len(scenarios)} scenario(s), {len(structures)} structure(s)"
    )

    # Synthetic climate data input
    st.subheader("Simulation Inputs")
    st.caption("Synthetic rainfall and ET series for demonstration purposes.")

    col1, col2 = st.columns(2)
    with col1:
        n_steps = st.number_input(
            "Number of Time Steps",
            min_value=1,
            max_value=365,
            value=10,
            step=1,
            key="sim_n_steps",
        )
        soil_group = st.selectbox(
            "Soil Group",
            options=["A", "B", "C", "D"],
            index=["A", "B", "C", "D"].index(sa.get("soil_group", "C")),
            key="sim_soil_group",
        )
    with col2:
        land_use = st.selectbox(
            "Land Use",
            options=["agricultural", "forest", "wasteland", "built_up", "grazing"],
            index=["agricultural", "forest", "wasteland", "built_up", "grazing"].index(sa.get("land_use", "agricultural")),
            key="sim_land_use",
        )

    # Generate synthetic rainfall and ET series
    import numpy as np
    np.random.seed(42)
    rainfall_series = np.random.uniform(0, 50, size=n_steps).round(1).tolist()
    et_series = np.random.uniform(0, 10, size=n_steps).round(1).tolist()

    st.caption(
        f"Generated {n_steps} time steps of synthetic rainfall and ET data. "
        f"Total rainfall: {sum(rainfall_series):.1f} mm, Total ET: {sum(et_series):.1f} mm."
    )

    # Scenario selector
    st.subheader("Select Scenario to Run")
    scenario_options = [s["scenario_id"] for s in scenarios]
    selected_scenario_id = st.selectbox(
        "Scenario:",
        options=scenario_options,
        key="sim_scenario_select",
    )

    selected_scenario = next(s for s in scenarios if s["scenario_id"] == selected_scenario_id)

    # Show scenario details
    with st.expander("Scenario Details"):
        st.json(selected_scenario)

    # Run simulation button
    st.divider()
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown("**Run Simulation**")
        st.caption("Runs the hydrological simulation engine with SCS-CN runoff, "
                   "soil-water bucket, structure simulation, and water-balance closure checks.")
    with col2:
        run_button = st.button("Run Simulation", type="primary", key="sim_run")

    if run_button:
        _execute_simulation(
            selected_scenario,
            sa,
            structures,
            rainfall_series,
            et_series,
            soil_group,
            land_use,
            n_steps,
        )


def _execute_simulation(
    scenario: dict[str, Any],
    study_area: dict[str, Any],
    structures: list[dict[str, Any]],
    rainfall_series: list[float],
    et_series: list[float],
    soil_group: str,
    land_use: str,
    n_steps: int,
) -> None:
    """Execute the simulation and display results."""
    from src.simulation.water_balance import cn_for_soil_land_use

    catchment_area_m2 = study_area["catchment_area_m2"]

    # Build simulation inputs
    inputs = build_simulation_inputs(
        rainfall_mm_per_step=rainfall_series,
        et_mm_per_step=et_series,
        soil_group=SoilGroup(soil_group),
        land_use=land_use,
        catchment_area_m2=catchment_area_m2,
        time_step_hr=scenario["time_step_hr"],
    )

    # Build engine and add structures
    engine = WaterHarvestingSimulationEngine()
    for s in structures:
        if s["structure_type"] == "check_dam":
            engine.add_check_dam(
                structure_id=s["structure_id"],
                catchment_area_m2=s.get("catchment_area_m2", catchment_area_m2 / len(structures) if structures else catchment_area_m2),
                dam_height_m=s.get("dam_height_m", 2.0),
                trap_efficiency=s.get("trap_efficiency", 0.6),
            )
        elif s["structure_type"] == "farm_pond":
            engine.add_farm_pond(
                structure_id=s["structure_id"],
                surface_area_m2=s.get("surface_area_m2", 500.0),
                average_depth_m=s.get("average_depth_m", 3.0),
                fill_factor=s.get("fill_factor", 0.75),
            )
        elif s["structure_type"] == "contour_trench":
            from src.simulation.structures import create_contour_trench
            ct = create_contour_trench(
                structure_id=s["structure_id"],
                trench_length_m=s.get("trench_length_m", 100.0),
                top_width_m=s.get("top_width_m", 2.0),
                bottom_width_m=s.get("bottom_width_m", 0.5),
                depth_m=s.get("depth_m", 1.0),
                catchment_area_m2=s.get("catchment_area_m2", catchment_area_m2 / 10),
            )
            engine.registry.add(ct)
        elif s["structure_type"] == "percolation_tank":
            from src.simulation.structures import create_percolation_tank
            pt = create_percolation_tank(
                structure_id=s["structure_id"],
                surface_area_m2=s.get("surface_area_m2", 500.0),
                average_depth_m=s.get("average_depth_m", 3.0),
                fill_factor=s.get("fill_factor", 0.70),
            )
            engine.registry.add(pt)

    # Create scenario config
    from src.simulation.scenario import ScenarioConfig
    scenario_config = ScenarioConfig(
        scenario_id=scenario["scenario_id"],
        scenario_type=scenario["scenario_type"],
        start_date=scenario["start_date"] or "2024-01-01",
        end_date=scenario["end_date"] or "2024-12-31",
        time_step_hr=scenario["time_step_hr"],
        rainfall_variation_factor=scenario["rainfall_variation_factor"],
    )

    # Run simulation with progress indicator
    progress_bar = st.progress(0)
    status_text = st.empty()

    try:
        status_text.text("Running simulation...")
        progress_bar.progress(50)

        output = engine.run_simulation(scenario_config, inputs)

        progress_bar.progress(100)
        status_text.text("Simulation complete!")

        # Store results
        st.session_state["simulation_output"] = output
        st.session_state["simulation_running"] = False

        # Display results
        _display_simulation_results(output)

    except Exception as exc:  # noqa: BLE001
        logger.exception("Simulation failed")
        st.session_state["simulation_error"] = str(exc)
        st.session_state["simulation_running"] = False
        st.error(f"Simulation failed: {exc}")
        progress_bar.empty()
        status_text.empty()


def _display_simulation_results(output: Any) -> None:
    """Display simulation results."""
    st.divider()
    st.subheader("Simulation Results")

    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Rainfall", f"{output.total_rainfall_mm:.1f} mm")
    with col2:
        st.metric("Total Runoff", f"{output.total_runoff_mm:.1f} mm")
    with col3:
        st.metric("Total Recharge", f"{output.total_groundwater_recharge_m3:.1f} m³")
    with col4:
        st.metric("Water Available", f"{output.water_available_mm:.1f} mm")

    # Additional metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Infiltration", f"{output.total_infiltration_mm:.1f} mm")
    with col2:
        st.metric("Total Storage", f"{output.total_storage_m3:.1f} m³")
    with col3:
        st.metric("Water Balance Error", f"{output.max_water_balance_error_mm:.4f} mm")
    with col4:
        st.metric("Water Balanced", "Yes" if output.all_water_balanced else "No")

    # Water availability breakdown
    st.subheader("Water Availability Breakdown")
    wa = output.water_availability
    if wa:
        st.json(wa)

    # Structure results
    st.subheader("Structure Results")
    if output.structure_results:
        for sid, results in output.structure_results.items():
            if results:
                last = results[-1]
                with st.expander(f"{sid} ({results[0].get('structure_type', 'structure')})"):
                    st.json(last)
    else:
        st.info("No structures in simulation.")

    # Time series
    st.subheader("Time Series Results")
    if output.time_step_results:
        ts_df = pd.DataFrame(output.time_step_results)
        # Filter out missing steps
        ts_df_clean = ts_df.dropna(subset=["rainfall_mm"])
        if not ts_df_clean.empty:
            st.line_chart(
                ts_df_clean.set_index("step")[["rainfall_mm", "runoff_mm", "infiltration_mm"]]
            )
        else:
            st.info("No valid time step data to display.")

    # Soil water states
    st.subheader("Soil Water States")
    if output.soil_water_states:
        sw_df = pd.DataFrame(output.soil_water_states)
        sw_df_clean = sw_df.dropna(subset=["soil_moisture_mm"])
        if not sw_df_clean.empty:
            st.line_chart(
                sw_df_clean.set_index("step")["soil_moisture_mm"]
            )
        else:
            st.info("No soil water data available.")

    # Water balance validation
    st.subheader("Water Balance Validation")
    validator_result = output.all_water_balanced
    if validator_result:
        st.success("All time steps satisfy water-balance closure.")
    else:
        st.warning(
            f"Some time steps exceed water-balance tolerance "
            f"(max error: {output.max_water_balance_error_mm:.4f} mm)."
        )

    st.divider()
    st.caption(
        "All results are simulated outputs — not observed measurements. "
        "Water-balance closure: P = R + ET + ΔS + I (within tolerance)."
    )


# Allow running this page directly for testing
if __name__ == "__main__":
    render()
