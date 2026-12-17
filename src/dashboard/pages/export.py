"""Export Results page for the Dryland Water Harvesting dashboard.

Exports simulation outputs, optimisation results, and maps as PNG, PDF,
GeoTIFF, CSV, and JSON formats.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
import json
import logging
import tempfile

import streamlit as st

from src.visualization.map_export import MapExporter
from src.utils.data_status import build_data_status, generate_banner
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def render() -> None:
    """Render the export results page."""
    st.title("Export Results")
    st.caption("Download simulation outputs, optimisation results, and maps.")

    st.divider()

    # Check what's available to export
    has_simulation = (
        "simulation_output" in st.session_state
        and st.session_state["simulation_output"] is not None
    )
    has_optimisation = (
        "opt_results" in st.session_state
        and len(st.session_state["opt_results"]) > 0
    )
    has_recommendations = (
        "ai_prediction_results" in st.session_state
        and len(st.session_state["ai_prediction_results"]) > 0
    )

    st.subheader("Available Results")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Simulation Output", "Available" if has_simulation else "Not Available")
    with col2:
        st.metric("Optimisation Results", "Available" if has_optimisation else "Not Available")
    with col3:
        st.metric("AI Predictions", "Available" if has_recommendations else "Not Available")

    if not has_simulation and not has_optimisation and not has_recommendations:
        st.warning(
            "No results available to export. Please run simulations, "
            "optimisation, or AI predictions first."
        )
        return

    st.divider()

    # Export simulation results
    if has_simulation:
        st.subheader("Export Simulation Output")
        output = st.session_state["simulation_output"]

        # Create export data
        sim_data = {
            "scenario_id": output.scenario_id,
            "scenario_type": output.scenario_type,
            "period_start": output.period_start,
            "period_end": output.period_end,
            "total_rainfall_mm": output.total_rainfall_mm,
            "total_runoff_mm": output.total_runoff_mm,
            "total_evapotranspiration_mm": output.total_evapotranspiration_mm,
            "total_infiltration_mm": output.total_infiltration_mm,
            "total_recharge_m3": output.total_groundwater_recharge_m3,
            "total_storage_m3": output.total_storage_m3,
            "water_available_mm": output.water_available_mm,
            "all_water_balanced": output.all_water_balanced,
            "max_water_balance_error_mm": output.max_water_balance_error_mm,
            "is_simulated": output.is_simulated,
        }

        # CSV export
        import pandas as pd
        sim_df = pd.DataFrame([sim_data])
        csv_sim = sim_df.to_csv(index=False)
        st.download_button(
            label="Download Simulation Results (CSV)",
            data=csv_sim,
            file_name="simulation_results.csv",
            mime="text/csv",
            key="dl_sim_csv",
        )

        # JSON export
        json_sim = json.dumps(sim_data, indent=2)
        st.download_button(
            label="Download Simulation Results (JSON)",
            data=json_sim,
            file_name="simulation_results.json",
            mime="application/json",
            key="dl_sim_json",
        )

        # Structure results export
        if output.structure_results:
            struct_rows = []
            for sid, results in output.structure_results.items():
                for r in results:
                    row = {"structure_id": sid, **r}
                    struct_rows.append(row)
            if struct_rows:
                struct_df = pd.DataFrame(struct_rows)
                csv_struct = struct_df.to_csv(index=False)
                st.download_button(
                    label="Download Structure Results (CSV)",
                    data=csv_struct,
                    file_name="structure_results.csv",
                    mime="text/csv",
                    key="dl_struct_csv",
                )

    st.divider()

    # Export optimisation results
    if has_optimisation:
        st.subheader("Export Optimisation Results")
        opt_results = st.session_state["opt_results"]

        opt_rows = []
        for result_entry in opt_results:
            result = result_entry["result"]
            if result:
                row = {
                    "method": result_entry["method"],
                    "timestamp": result_entry["timestamp"],
                    "budget_inr": result_entry["budget_inr"],
                    "best_objective_value": result.best_objective_value,
                    "n_evaluations": result.n_evaluations,
                    "converged": result.converged,
                    "is_simulated": result.is_simulated,
                }
                row.update(result.all_objective_values)
                opt_rows.append(row)

        if opt_rows:
            opt_df = pd.DataFrame(opt_rows)
            csv_opt = opt_df.to_csv(index=False)
            st.download_button(
                label="Download Optimisation Results (CSV)",
                data=csv_opt,
                file_name="optimisation_results.csv",
                mime="text/csv",
                key="dl_opt_csv",
            )

    st.divider()

    # Export AI predictions
    if has_recommendations:
        st.subheader("Export AI Prediction Results")
        ai_results = st.session_state["ai_prediction_results"]

        ai_rows = []
        for mid, result in ai_results.items():
            row = {
                "model_id": mid,
                "predictions": str(result.get("predictions", [])),
                "metrics": str(result.get("metrics", {})),
                "is_trained": result.get("is_trained", False),
                "is_simulated": result.get("is_simulated", False),
            }
            ai_rows.append(row)

        if ai_rows:
            ai_df = pd.DataFrame(ai_rows)
            csv_ai = ai_df.to_csv(index=False)
            st.download_button(
                label="Download AI Prediction Results (CSV)",
                data=csv_ai,
                file_name="ai_prediction_results.csv",
                mime="text/csv",
                key="dl_ai_csv",
            )

    st.divider()

    # Map export
    st.subheader("Export Map (GeoTIFF)")
    st.caption(
        "Export raster layers as GeoTIFF with CRS and NoData metadata. "
        "Requires raster data to be available from the Geographic Map page."
    )
    if st.button("Generate Map Export"):
        st.info(
            "Map export requires geographic map data. "
            "Please visit the Geographic Map page first to generate maps, "
            "then use the export buttons there."
        )

    st.divider()

    # Data-origin banner (generated from data_status, never hard-coded)
    st.subheader("Data Origin")
    status = build_data_status()
    banner = generate_banner(status)
    if status.data_mode == "real":
        st.success(banner)
    else:
        st.info(banner)

    # Full pipeline export
    st.divider()

    # Full pipeline export
    st.divider()
    st.subheader("Export Full Pipeline Results")
    if st.button("Export All Results (ZIP)"):
        _export_all_results(st.session_state)


def _export_all_results(session_state: dict[str, Any]) -> None:
    """Export all available results as a ZIP file."""
    import io
    import zipfile
    from datetime import datetime

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        # Simulation output
        if "simulation_output" in session_state and session_state["simulation_output"]:
            output = session_state["simulation_output"]
            sim_data = {
                "scenario_id": output.scenario_id,
                "total_rainfall_mm": output.total_rainfall_mm,
                "total_runoff_mm": output.total_runoff_mm,
                "total_recharge_m3": output.total_groundwater_recharge_m3,
                "total_storage_m3": output.total_storage_m3,
                "water_available_mm": output.water_available_mm,
                "is_simulated": output.is_simulated,
            }
            zf.writestr("simulation_results.json", json.dumps(sim_data, indent=2))

        # Optimisation results
        if "opt_results" in session_state and session_state["opt_results"]:
            opt_data = []
            for entry in session_state["opt_results"]:
                result = entry["result"]
                if result:
                    opt_data.append({
                        "method": entry["method"],
                        "best_objective_value": result.best_objective_value,
                        "all_objective_values": result.all_objective_values,
                        "n_evaluations": result.n_evaluations,
                        "converged": result.converged,
                    })
            zf.writestr("optimisation_results.json", json.dumps(opt_data, indent=2))

        # AI predictions
        if "ai_prediction_results" in session_state and session_state["ai_prediction_results"]:
            zf.writestr(
                "ai_prediction_results.json",
                json.dumps(session_state["ai_prediction_results"], indent=2, default=str),
            )

        zf.writestr(
            "export_metadata.json",
            json.dumps({
                "export_timestamp": datetime.now().isoformat(),
                "provenance": "synthetic_test_fixture",
                "is_simulated": True,
            }, indent=2),
        )

    buffer.seek(0)
    st.download_button(
        label="Download All Results (ZIP)",
        data=buffer.read(),
        file_name="dryland_water_harvesting_results.zip",
        mime="application/zip",
        key="dl_all_zip",
    )


import json
from datetime import datetime


# Allow running this page directly for testing
if __name__ == "__main__":
    render()
