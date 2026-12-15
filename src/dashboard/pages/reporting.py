"""Reports page for the Dryland Water Harvesting dashboard.

Provides report generation, chart creation, and multi-format export
capabilities (CSV, GeoJSON, GeoTIFF, RDF, PDF).

All outputs are clearly marked as simulated outputs derived from synthetic
test fixtures — never presented as real observations.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
import json
import logging

import streamlit as st

from src.experiments.experiment_recorder import (
    ExperimentRecord,
    ExperimentRecorder,
    OptimisationResultRecord,
    ScenarioResultRecord,
)
from src.reporting import (
    ReportGenerator,
    ReportOutput,
    export_to_csv,
    export_to_geojson,
    export_to_geotiff,
    export_to_rdf,
    generate_report,
)
from src.reporting.chart_generator import (
    ChartGenerator,
    create_rainfall_chart,
    create_scenario_comparison_chart,
    create_water_balance_chart,
)
from src.simulation.simulation_engine import SimulationOutput
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def render() -> None:
    """Render the reporting and export page."""
    st.title("Reports & Export")
    st.caption(
        "Generate reports, charts, and export simulation results in multiple formats."
    )

    st.divider()

    # Check what's available
    has_simulation = (
        "simulation_output" in st.session_state
        and st.session_state["simulation_output"] is not None
    )
    has_experiment = (
        "experiment_record" in st.session_state
        and st.session_state["experiment_record"] is not None
    )

    st.subheader("Available Data for Reporting")

    col1, col2 = st.columns(2)
    with col1:
        st.metric(
            "Simulation Output",
            "Available" if has_simulation else "Not Available",
        )
    with col2:
        st.metric(
            "Experiment Record",
            "Available" if has_experiment else "Not Available",
        )

    if not has_simulation and not has_experiment:
        st.warning(
            "No data available for reporting. Please run simulations, "
            "experiments, or optimisation first."
        )
        return

    st.divider()

    # Report generation section
    st.subheader("Generate Report")

    report_id = st.text_input(
        "Report ID",
        value="report_001",
        key="report_id",
    )
    report_title = st.text_input(
        "Report Title",
        value="Water Harvesting Simulation Report",
        key="report_title",
    )

    col1, col2 = st.columns(2)
    with col1:
        include_study_area = st.checkbox(
            "Include study area information",
            value=True,
            key="include_study_area",
        )
        include_dataset_sources = st.checkbox(
            "Include dataset sources",
            value=True,
            key="include_dataset_sources",
        )
    with col2:
        include_input_assumptions = st.checkbox(
            "Include input assumptions",
            value=True,
            key="include_input_assumptions",
        )
        include_limitations = st.checkbox(
            "Include limitations",
            value=True,
            key="include_limitations",
        )

    if st.button("Generate Report", type="primary", key="gen_report"):
        try:
            # Build report inputs
            study_area_info = None
            if st.session_state.get("study_area_name"):
                study_area_info = {
                    "name": st.session_state["study_area_name"],
                    "area_km2": (
                        st.session_state.get("catchment_area_m2", 0) / 1e6
                    ),
                    "soil_group": st.session_state.get("soil_group"),
                    "land_use": st.session_state.get("land_use"),
                }

            dataset_sources = {
                "rainfall": {
                    "source": "IMD (synthetic fixture)",
                    "available": st.session_state.get(
                        "rainfall_series"
                    )
                    is not None,
                },
                "evapotranspiration": {
                    "source": "NASA POWER (synthetic fixture)",
                    "available": st.session_state.get("et_series")
                    is not None,
                },
                "soil": {
                    "source": "NBSS&LUP (synthetic fixture)",
                    "available": st.session_state.get("soil_group")
                    is not None,
                },
                "land_use": {
                    "source": "Bhuvan NRSC (synthetic fixture)",
                    "available": st.session_state.get("land_use")
                    is not None,
                },
            }

            input_assumptions = {
                "time_step_hr": 24.0,
                "rainfall_variation_factor": 1.0,
                "soil_group": st.session_state.get("soil_group"),
                "land_use": st.session_state.get("land_use"),
            }

            report = generate_report(
                report_id=report_id,
                report_title=report_title,
                experiment_record=st.session_state.get("experiment_record"),
                simulation_output=st.session_state.get("simulation_output"),
                study_area_info=study_area_info,
                dataset_sources=dataset_sources,
                input_assumptions=input_assumptions,
                structure_details=None,
                ai_model_outputs=None,
                limitations=[
                    "All data is synthetic test fixture data.",
                    "No genuine data downloaded for any data source.",
                    "All outputs are simulated — not field-validated.",
                ],
            )

            # Save report
            report_path = generator.save_report(report)
            st.success(f"Report generated: {report_path.name}")

            # Display report summary
            st.subheader("Report Summary")
            st.json(report.to_dict())

            # Download button
            with open(report_path, "rb") as f:
                st.download_button(
                    label="Download Report (JSON)",
                    data=f.read(),
                    file_name=report_path.name,
                    mime="application/json",
                    key="dl_report_json",
                )

        except Exception as exc:  # noqa: BLE001
            logger.exception("Report generation failed")
            st.error(f"Report generation failed: {exc}")

    st.divider()

    # Chart generation section
    st.subheader("Generate Charts")

    chart_type = st.selectbox(
        "Chart Type",
        options=[
            "Rainfall Time Series",
            "Scenario Comparison",
            "Water Balance Pie Chart",
            "Structure Performance Comparison",
        ],
        key="chart_type",
    )

    if chart_type == "Rainfall Time Series":
        st.markdown("**Rainfall Time Series Chart**")
        rainfall_values = st.text_input(
            "Rainfall values (mm, comma-separated)",
            value="10.0, 20.0, 15.0, 5.0, 25.0, 8.0, 12.0",
            key="chart_rainfall",
        )
        et_values = st.text_input(
            "ET values (mm, comma-separated, optional)",
            value="2.0, 3.0, 2.0, 1.0, 5.0, 1.5, 2.5",
            key="chart_et",
        )
        if st.button("Generate Rainfall Chart", key="gen_rainfall_chart"):
            try:
                rainfall_list = [
                    float(x.strip()) for x in rainfall_values.split(",")
                ]
                et_list = (
                    [float(x.strip()) for x in et_values.split(",")]
                    if et_values.strip()
                    else None
                )
                chart_path = create_rainfall_chart(
                    rainfall_list, et_list
                )
                st.image(str(chart_path), caption="Rainfall Time Series")
                with open(chart_path, "rb") as f:
                    st.download_button(
                        label="Download Chart (PNG)",
                        data=f.read(),
                        file_name=chart_path.name,
                        mime="image/png",
                        key="dl_rainfall_chart",
                    )
            except Exception as exc:
                st.error(f"Chart generation failed: {exc}")

    elif chart_type == "Scenario Comparison":
        st.markdown("**Scenario Comparison Chart**")
        scenario_names = st.text_input(
            "Scenario names (comma-separated)",
            value="Baseline, Check Dam, Farm Pond, Combined",
            key="chart_scenarios",
        )
        recharge_values = st.text_input(
            "Recharge values (m³, comma-separated)",
            value="5.0, 15.0, 12.0, 20.0",
            key="chart_recharge",
        )
        if st.button("Generate Comparison Chart", key="gen_comp_chart"):
            try:
                names = [x.strip() for x in scenario_names.split(",")]
                values = [float(x.strip()) for x in recharge_values.split(",")]
                chart_path = create_scenario_comparison_chart(
                    names, values
                )
                st.image(str(chart_path), caption="Scenario Comparison")
                with open(chart_path, "rb") as f:
                    st.download_button(
                        label="Download Chart (PNG)",
                        data=f.read(),
                        file_name=chart_path.name,
                        mime="image/png",
                        key="dl_comp_chart",
                    )
            except Exception as exc:
                st.error(f"Chart generation failed: {exc}")

    elif chart_type == "Water Balance Pie Chart":
        st.markdown("**Water Balance Pie Chart**")
        col1, col2, col3 = st.columns(3)
        with col1:
            rainfall_val = st.number_input(
                "Rainfall (mm)", value=100.0, key="wb_rainfall"
            )
            runoff_val = st.number_input(
                "Runoff (mm)", value=30.0, key="wb_runoff"
            )
        with col2:
            infiltration_val = st.number_input(
                "Infiltration (mm)", value=40.0, key="wb_infiltration"
            )
            et_val = st.number_input(
                "ET (mm)", value=20.0, key="wb_et"
            )
        with col3:
            storage_val = st.number_input(
                "Storage Change (mm)", value=10.0, key="wb_storage"
            )
        if st.button("Generate Water Balance Chart", key="gen_wb_chart"):
            try:
                chart_path = create_water_balance_chart(
                    rainfall_val,
                    runoff_val,
                    infiltration_val,
                    et_val,
                    storage_val,
                )
                st.image(str(chart_path), caption="Water Balance Distribution")
                with open(chart_path, "rb") as f:
                    st.download_button(
                        label="Download Chart (PNG)",
                        data=f.read(),
                        file_name=chart_path.name,
                        mime="image/png",
                        key="dl_wb_chart",
                    )
            except Exception as exc:
                st.error(f"Chart generation failed: {exc}")

    st.divider()

    # Export section
    st.subheader("Export Data")

    export_format = st.selectbox(
        "Export Format",
        options=["CSV", "GeoJSON", "GeoTIFF", "RDF"],
        key="export_format",
    )

    if export_format == "CSV":
        st.markdown("**Export Tabular Data as CSV**")
        csv_data = st.text_area(
            "CSV data (JSON format)",
            value='[{"scenario_id": "scen_001", "total_rainfall_mm": 100.0, "total_runoff_mm": 30.0}]',
            key="csv_data",
        )
        if st.button("Export CSV", key="export_csv"):
            try:
                data = json.loads(csv_data)
                exporter = DataExporter()
                csv_path = exporter.export_csv(data, "exported_data.csv")
                with open(csv_path, "rb") as f:
                    st.download_button(
                        label="Download CSV",
                        data=f.read(),
                        file_name=csv_path.name,
                        mime="text/csv",
                        key="dl_csv",
                    )
            except Exception as exc:
                st.error(f"CSV export failed: {exc}")

    elif export_format == "GeoJSON":
        st.markdown("**Export Vector Data as GeoJSON**")
        geojson_data = st.text_area(
            "GeoJSON features (JSON format)",
            value='[{"type": "Feature", "geometry": {"type": "Point", "coordinates": [77.25, 22.25]}, "properties": {"name": "Check Dam 1"}}]',
            key="geojson_data",
        )
        if st.button("Export GeoJSON", key="export_geojson"):
            try:
                features = json.loads(geojson_data)
                exporter = DataExporter()
                geojson_path = exporter.export_geojson(
                    features, "exported_data.geojson"
                )
                with open(geojson_path, "rb") as f:
                    st.download_button(
                        label="Download GeoJSON",
                        data=f.read(),
                        file_name=geojson_path.name,
                        mime="application/geo+json",
                        key="dl_geojson",
                    )
            except Exception as exc:
                st.error(f"GeoJSON export failed: {exc}")

    elif export_format == "GeoTIFF":
        st.markdown("**Export Raster Data as GeoTIFF**")
        st.info(
            "GeoTIFF export requires raster data. "
            "Use the Geographic Map page to generate raster data first, "
            "then export from there."
        )

    elif export_format == "RDF":
        st.markdown("**Export Data as RDF**")
        rdf_triples = st.text_area(
            "RDF triples (JSON format, list of [subject, predicate, object])",
            value='[["http://example.org/Result_001", "http://dryland-water-harvesting.org/ontology#totalRainfallMM", "100.0"]]',
            key="rdf_data",
        )
        if st.button("Export RDF", key="export_rdf"):
            try:
                triples = json.loads(rdf_triples)
                exporter = DataExporter()
                rdf_path = exporter.export_rdf(
                    triples, "exported_data.ttl"
                )
                with open(rdf_path, "rb") as f:
                    st.download_button(
                        label="Download RDF (Turtle)",
                        data=f.read(),
                        file_name=rdf_path.name,
                        mime="text/turtle",
                        key="dl_rdf",
                    )
            except Exception as exc:
                st.error(f"RDF export failed: {exc}")

    st.divider()

    # Data provenance notice
    st.subheader("Data Provenance Notice")
    st.info(
        "All exported data is **synthetic test fixture data**. "
        "All outputs are marked as **simulated** — not field-validated "
        "observations. Do not present exported results as real-world "
        "measurements."
    )


# Allow running this page directly for testing
if __name__ == "__main__":
    render()
