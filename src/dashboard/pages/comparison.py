"""Scenario Comparison page for the Dryland Water Harvesting dashboard.

Compares simulation scenarios side by side using data from previous
simulation runs.
"""

from __future__ import annotations

from typing import Any
import logging

import pandas as pd
import streamlit as st

from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def render() -> None:
    """Render the scenario comparison page."""
    st.title("Scenario Comparison")
    st.caption("Compare simulation scenarios side by side.")

    st.divider()

    # Check prerequisites
    scenarios = st.session_state.get("scenarios", [])
    if not scenarios:
        st.warning(
            "No scenarios configured. Please go to 'Scenario Configuration' "
            "to create scenarios first."
        )
        return

    if "simulation_output" not in st.session_state or st.session_state["simulation_output"] is None:
        st.warning(
            "No simulation results available. Please go to 'Simulation Execution' "
            "to run a simulation first."
        )
        return

    output = st.session_state["simulation_output"]

    st.info(f"Comparing scenario: {output.scenario_id}")

    st.divider()

    # Single scenario results summary
    st.subheader("Current Scenario Results")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Rainfall", f"{output.total_rainfall_mm:.1f} mm")
    with col2:
        st.metric("Total Runoff", f"{output.total_runoff_mm:.1f} mm")
    with col3:
        st.metric("Total Recharge", f"{output.total_groundwater_recharge_m3:.1f} m³")
    with col4:
        st.metric("Water Available", f"{output.water_available_mm:.1f} mm")

    # Structure comparison if multiple structures
    if output.structure_results:
        st.subheader("Structure Comparison")
        structure_data = []
        for sid, results in output.structure_results.items():
            if results:
                last = results[-1]
                structure_data.append({
                    "Structure ID": sid,
                    "Type": results[0].get("structure_type", "structure"),
                    "Runoff Captured (m³)": last.get("runoff_captured_m3", 0),
                    "Storage Used (m³)": last.get("storage_used_m3", 0),
                    "Storage Remaining (m³)": last.get("storage_remaining_m3", 0),
                    "Infiltration (m³)": last.get("infiltration_m3", 0),
                    "Recharge (m³)": last.get("recharge_m3", 0),
                    "Overflow (m³)": last.get("overflow_m3", 0),
                    "Capacity Utilisation": last.get("capacity_utilisation", 0),
                })
        if structure_data:
            st.dataframe(pd.DataFrame(structure_data), use_container_width=True, hide_index=True)

    st.divider()

    # Scenario comparison (if multiple scenarios exist)
    st.subheader("Compare Multiple Scenarios")
    st.caption(
        "Run multiple scenarios and compare their results. "
        "Currently only one scenario result is available. "
        "Run additional scenarios to enable comparison."
    )

    if st.button("Run Baseline Scenario (No Structures)"):
        _run_baseline_comparison(sa, scenarios, rainfall_series=None)

    # Export comparison
    st.divider()
    st.subheader("Export Comparison")
    if st.button("Export Comparison as CSV"):
        _export_comparison_csv(output)


def _run_baseline_comparison(
    sa: dict[str, Any],
    scenarios: list[dict[str, Any]],
    rainfall_series: list[float] | None,
) -> None:
    """Run a baseline (no structures) scenario for comparison."""
    try:
        from src.simulation.simulation_engine import (
            WaterHarvestingSimulationEngine,
            build_simulation_inputs,
        )
        from src.simulation.scenario import ScenarioConfig
        from src.simulation.water_balance import SoilGroup

        # Create baseline scenario (no structures)
        baseline_scenario = ScenarioConfig(
            scenario_id="baseline_comparison",
            scenario_type="seasonal",
            start_date="2024-06-01",
            end_date="2024-06-10",
            time_step_hr=24.0,
            rainfall_variation_factor=1.0,
            structures=[],
        )

        # Use synthetic rainfall/ET if not available
        import numpy as np
        np.random.seed(42)
        n_steps = 10
        rainfall = np.random.uniform(0, 50, size=n_steps).round(1).tolist()
        et = np.random.uniform(0, 10, size=n_steps).round(1).tolist()

        inputs = build_simulation_inputs(
            rainfall_mm_per_step=rainfall,
            et_mm_per_step=et,
            soil_group=SoilGroup(sa.get("soil_group", "C")),
            land_use=sa.get("land_use", "agricultural"),
            catchment_area_m2=sa["catchment_area_m2"],
            time_step_hr=24.0,
        )

        engine = WaterHarvestingSimulationEngine()
        output = engine.run_simulation(baseline_scenario, inputs)

        # Store baseline result
        st.session_state["baseline_output"] = output

        st.success("Baseline scenario completed!")
        st.json({
            "scenario_id": output.scenario_id,
            "total_rainfall_mm": output.total_rainfall_mm,
            "total_runoff_mm": output.total_runoff_mm,
            "total_recharge_m3": output.total_groundwater_recharge_m3,
            "total_storage_m3": output.total_storage_m3,
            "water_available_mm": output.water_available_mm,
        })

    except Exception as exc:  # noqa: BLE001
        logger.exception("Baseline comparison failed")
        st.error(f"Baseline comparison failed: {exc}")


def _export_comparison_csv(output: Any) -> None:
    """Export comparison results as CSV."""
    import io

    data = {
        "scenario_id": [output.scenario_id],
        "total_rainfall_mm": [output.total_rainfall_mm],
        "total_runoff_mm": [output.total_runoff_mm],
        "total_recharge_m3": [output.total_groundwater_recharge_m3],
        "total_storage_m3": [output.total_storage_m3],
        "water_available_mm": [output.water_available_mm],
        "is_simulated": [output.is_simulated],
    }
    df = pd.DataFrame(data)
    csv = df.to_csv(index=False)
    st.download_button(
        label="Download Comparison CSV",
        data=csv,
        file_name="scenario_comparison.csv",
        mime="text/csv",
    )


# Allow running this page directly for testing
if __name__ == "__main__":
    render()
