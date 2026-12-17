"""Report generator for the Dryland Water Harvesting project.

Creates comprehensive hydrological simulation reports with all required
sections: study-area information, dataset sources and coverage, input
assumptions, simulation configuration, water-harvesting structure details,
AI model outputs, scenario comparison, optimisation results, key
water-resource indicators, limitations and uncertainty, and data provenance.

All reports are clearly marked as simulated outputs derived from synthetic
test fixtures — never presented as real observations.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import json
import logging

from src.experiments.experiment_recorder import (
    ExperimentRecord,
    OptimisationResultRecord,
    ScenarioResultRecord,
)
from src.simulation.optimisation_engine import SimulationBasedFitnessEvaluator
from src.simulation.simulation_engine import SimulationOutput
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class ReportSection:
    """A single report section with title, content, and optional chart."""

    title: str
    content: dict[str, Any]
    chart_path: str | None = None
    is_simulated: bool = True


@dataclass
class ReportOutput:
    """Complete report output with all generated files."""

    report_id: str
    report_timestamp: str
    report_title: str
    is_simulated: bool
    data_source: str
    sections: list[ReportSection]
    exported_files: dict[str, str]
    limitations: list[str]

    def to_dict(self) -> dict[str, Any]:
        """Return all fields as a dictionary."""
        return {
            "report_id": self.report_id,
            "report_timestamp": self.report_timestamp,
            "report_title": self.report_title,
            "is_simulated": self.is_simulated,
            "data_source": self.data_source,
            "sections": [
                {
                    "title": s.title,
                    "content": s.content,
                    "chart_path": s.chart_path,
                    "is_simulated": s.is_simulated,
                }
                for s in self.sections
            ],
            "exported_files": self.exported_files,
            "limitations": self.limitations,
        }


class ReportGenerator:
    """Generates comprehensive hydrological simulation reports.

    Creates reports containing all required sections from the requirements
    matrix (OUT-001 to OUT-003): study-area information, dataset sources
    and coverage, input assumptions, simulation configuration,
    water-harvesting structure details, AI model outputs, scenario
    comparison, optimisation results, key water-resource indicators,
    limitations and uncertainty, and data provenance.

    All outputs are clearly marked as simulated outputs derived from
    synthetic test fixtures — never presented as real observations.
    """

    def __init__(self, output_dir: str | Path | None = None) -> None:
        self.output_dir = Path(output_dir) if output_dir else Path(
            "data/generated/reports"
        )
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logger = get_logger(__name__)

    def generate_report(
        self,
        report_id: str,
        report_title: str,
        experiment_record: ExperimentRecord | None = None,
        simulation_output: SimulationOutput | None = None,
        study_area_info: dict[str, Any] | None = None,
        dataset_sources: dict[str, Any] | None = None,
        input_assumptions: dict[str, Any] | None = None,
        structure_details: dict[str, Any] | None = None,
        ai_model_outputs: dict[str, Any] | None = None,
        limitations: list[str] | None = None,
    ) -> ReportOutput:
        """Generate a complete simulation report.

        Parameters
        ----------
        report_id : str
            Unique report identifier.
        report_title : str
            Human-readable report title.
        experiment_record : ExperimentRecord, optional
            Complete experiment record with scenario and optimisation results.
        simulation_output : SimulationOutput, optional
            Latest simulation output.
        study_area_info : dict, optional
            Study-area information (name, location, area, coordinates).
        dataset_sources : dict, optional
            Dataset sources and coverage information.
        input_assumptions : dict, optional
            Input assumptions used in the simulation.
        structure_details : dict, optional
            Water-harvesting structure details.
        ai_model_outputs : dict, optional
            AI model outputs (where available).
        limitations : list of str, optional
            Documented limitations and uncertainty.

        Returns
        -------
        ReportOutput
            Complete report output with all sections and exported files.
        """
    """
    """
        if not report_id or not report_id.strip():
            raise ValueError("report_id must be a non-empty string")

        self.logger.info("Generating report: %s", report_id)

        # Build report sections
        sections: list[ReportSection] = []

        # 1. Study-area information
        sections.append(self._build_study_area_section(study_area_info))

        # 2. Dataset sources and coverage
        sections.append(
            self._build_dataset_sources_section(dataset_sources)
        )

        # 3. Input assumptions
        sections.append(
            self._build_input_assumptions_section(input_assumptions)
        )

        # 4. Simulation configuration
        sections.append(
            self._build_simulation_config_section(simulation_output, experiment_record)
        )

        # 5. Water-harvesting structure details
        sections.append(
            self._build_structure_details_section(structure_details, simulation_output)
        )

        # 6. AI model outputs
        sections.append(
            self._build_ai_model_outputs_section(ai_model_outputs, experiment_record)
        )

        # 7. Scenario comparison
        sections.append(
            self._build_scenario_comparison_section(experiment_record)
        )

        # 8. Optimisation results
        sections.append(
            self._build_optimisation_results_section(experiment_record)
        )

        # 9. Key water-resource indicators
        sections.append(
            self._build_water_resource_indicators_section(simulation_output)
        )

        # 10. Limitations and uncertainty
        sections.append(
            self._build_limitations_section(limitations, experiment_record)
        )

        # 11. Data provenance
        sections.append(
            self._build_data_provenance_section(experiment_record)
        )

        # Create report output
        report_output = ReportOutput(
            report_id=report_id,
            report_timestamp=datetime.now(timezone.utc).isoformat(),
            report_title=report_title,
            is_simulated=True,
            data_source="synthetic_test_fixture",
            sections=sections,
            exported_files={},
            limitations=limitations or [],
        )

        self.logger.info(
            "Report generated: %s with %d sections", report_id, len(sections)
        )
        return report_output

    # ------------------------------------------------------------------
    # Section builders
    # ------------------------------------------------------------------

    def _build_study_area_section(
        self, study_area_info: dict[str, Any] | None
    ) -> ReportSection:
        """Build the study-area information section."""
        if study_area_info is None:
            study_area_info = {
                "name": "Not specified",
                "location": "Not specified",
                "area_km2": None,
                "coordinates": None,
                "watershed_boundary": "Not defined",
            }

        return ReportSection(
            title="Study Area Information",
            content={
                "name": study_area_info.get("name", "Not specified"),
                "location": study_area_info.get("location", "Not specified"),
                "area_km2": study_area_info.get("area_km2"),
                "coordinates": study_area_info.get("coordinates"),
                "watershed_boundary": study_area_info.get(
                    "watershed_boundary", "Not defined"
                ),
                "data_source": "synthetic_test_fixture",
                "is_simulated": True,
            },
        )

    def _build_dataset_sources_section(
        self, dataset_sources: dict[str, Any] | None
    ) -> ReportSection:
        """Build the dataset sources section."""
        if dataset_sources is None:
            dataset_sources = {
                "rainfall": {
                    "source": "IMD",
                    "format": "CSV",
                    "available": False,
                    "coverage": "No data available",
                },
                "evapotranspiration": {
                    "source": "NASA POWER",
                    "format": "CSV, GeoTIFF",
                    "available": False,
                    "coverage": "No data available",
                },
                "soil": {
                    "source": "NBSS&LUP (ICAR)",
                    "format": "Shapefile",
                    "available": False,
                    "coverage": "No data available",
                },
                "land_use": {
                    "source": "Bhuvan NRSC",
                    "format": "GeoTIFF",
                    "available": False,
                    "coverage": "No data available",
                },
                "elevation": {
                    "source": "SRTM DEM",
                    "format": "GeoTIFF",
                    "available": False,
                    "coverage": "No data available",
                },
                "groundwater": {
                    "source": "CGWB",
                    "format": "CSV",
                    "available": False,
                    "coverage": "No data available",
                },
                "administrative_units": {
                    "source": "India Water Portal",
                    "format": "Shapefile, GeoJSON",
                    "available": False,
                    "coverage": "No data available",
                },
            }

        return ReportSection(
            title="Dataset Sources and Coverage",
            content={
                "sources": dataset_sources,
                "data_source": "synthetic_test_fixture",
                "is_simulated": True,
                "note": "All dataset sources are synthetic test fixtures. "
                "No genuine data has been downloaded for any source.",
            },
        )

    def _build_input_assumptions_section(
        self, input_assumptions: dict[str, Any] | None
    ) -> ReportSection:
        """Build the input assumptions section."""
        if input_assumptions is None:
            input_assumptions = {
                "scenario_type": "seasonal",
                "time_step_hr": 24.0,
                "rainfall_variation_factor": 1.0,
                "soil_group": "Not specified",
                "land_use": "Not specified",
                "catchment_area_m2": None,
                "cn_value": "Not specified (SCS-CN lookup from soil/land use)",
                "trap_efficiency": "0.6 (assumed, ICAR-CRIDA 2010)",
                "fill_factor": "0.75 (assumed, ICAR-CRIDA 2012)",
                "recharge_coefficient": "0.3 (assumed, Todd & Mays 2005)",
            }

        return ReportSection(
            title="Input Assumptions",
            content={
                "assumptions": input_assumptions,
                "data_source": "synthetic_test_fixture",
                "is_simulated": True,
                "note": "All parameters are assumed values with documented "
                "sources. Site-specific calibration is required before "
                "production use.",
            },
        )

    def _build_simulation_config_section(
        self,
        simulation_output: SimulationOutput | None,
        experiment_record: ExperimentRecord | None,
    ) -> ReportSection:
        """Build the simulation configuration section."""
        config: dict[str, Any] = {}

        if simulation_output is not None:
            config.update({
                "scenario_id": simulation_output.scenario_id,
                "scenario_type": simulation_output.scenario_type,
                "period_start": simulation_output.period_start,
                "period_end": simulation_output.period_end,
                "time_step_hr": 24.0,
                "total_rainfall_mm": simulation_output.total_rainfall_mm,
                "total_runoff_mm": simulation_output.total_runoff_mm,
                "total_evapotranspiration_mm": simulation_output.total_evapotranspiration_mm,
                "total_infiltration_mm": simulation_output.total_infiltration_mm,
                "total_storage_m3": simulation_output.total_storage_m3,
                "water_available_mm": simulation_output.water_available_mm,
            })

        if experiment_record is not None:
            config["experiment_id"] = experiment_record.experiment_id
            config["experiment_name"] = experiment_record.experiment_name
            config["random_seed"] = experiment_record.random_seed
            config["software_versions"] = experiment_record.software_versions

        return ReportSection(
            title="Simulation Configuration",
            content={
                "configuration": config,
                "data_source": "synthetic_test_fixture",
                "is_simulated": True,
            },
        )

    def _build_structure_details_section(
        self,
        structure_details: dict[str, Any] | None,
        simulation_output: SimulationOutput | None,
    ) -> ReportSection:
        """Build the water-harvesting structure details section."""
        structures: list[dict[str, Any]] = []

        if structure_details is not None:
            structures = structure_details.get("structures", [])

        # Add structure results from simulation if available
        if simulation_output is not None and simulation_output.structure_results:
            for sid, results in simulation_output.structure_results.items():
                if results:
                    last = results[-1]
                    structures.append({
                        "structure_id": sid,
                        "structure_type": results[0].get(
                            "structure_type", "structure"
                        ),
                        "storage_capacity_m3": last.get(
                            "storage_capacity_m3", 0
                        ),
                        "runoff_captured_m3": last.get(
                            "runoff_captured_m3", 0
                        ),
                        "storage_remaining_m3": last.get(
                            "storage_remaining_m3", 0
                        ),
                        "infiltration_m3": last.get("infiltration_m3", 0),
                        "recharge_m3": last.get("recharge_m3", 0),
                        "overflow_m3": last.get("overflow_m3", 0),
                        "capacity_utilisation": last.get(
                            "capacity_utilisation", 0
                        ),
                    })

        return ReportSection(
            title="Water-Harvesting Structure Details",
            content={
                "structures": structures,
                "total_structures": len(structures),
                "data_source": "synthetic_test_fixture",
                "is_simulated": True,
                "note": "Structure parameters use documented assumed values "
                "with literature sources. Site-specific calibration required.",
            },
        )

    def _build_ai_model_outputs_section(
        self,
        ai_model_outputs: dict[str, Any] | None,
        experiment_record: ExperimentRecord | None,
    ) -> ReportSection:
        """Build the AI model outputs section."""
        model_outputs: dict[str, Any] = {}

        if ai_model_outputs is not None:
            model_outputs = ai_model_outputs

        if experiment_record is not None:
            for opt_result in experiment_record.optimisation_results:
                model_outputs[opt_result.method] = {
                    "best_objective_value": opt_result.best_objective_value,
                    "all_objective_values": opt_result.all_objective_values,
                    "constraint_violations": opt_result.constraint_violations,
                    "n_evaluations": opt_result.n_evaluations,
                    "converged": opt_result.converged,
                    "is_simulated": opt_result.is_simulated,
                }

        return ReportSection(
            title="AI Model Outputs",
            content={
                "models": model_outputs,
                "data_source": "synthetic_test_fixture",
                "is_simulated": True,
                "note": "AI model outputs are simulated predictions from "
                "untrained model architectures. Not field-validated.",
            },
        )

    def _build_scenario_comparison_section(
        self, experiment_record: ExperimentRecord | None
    ) -> ReportSection:
        """Build the scenario comparison section."""
        comparisons: list[dict[str, Any]] = []

        if experiment_record is not None:
            for sr in experiment_record.scenario_results:
                comparisons.append({
                    "scenario_id": sr.scenario_id,
                    "scenario_type": sr.scenario_type,
                    "period_start": sr.period_start,
                    "period_end": sr.period_end,
                    "total_rainfall_mm": sr.total_rainfall_mm,
                    "total_runoff_mm": sr.total_runoff_mm,
                    "total_recharge_m3": sr.total_recharge_m3,
                    "total_storage_m3": sr.total_storage_m3,
                    "water_available_mm": sr.water_available_mm,
                })

        return ReportSection(
            title="Scenario Comparison",
            content={
                "scenarios": comparisons,
                "data_source": "synthetic_test_fixture",
                "is_simulated": True,
                "note": "Scenario results are simulated outputs from "
                "synthetic test fixtures.",
            },
        )

    def _build_optimisation_results_section(
        self, experiment_record: ExperimentRecord | None
    ) -> ReportSection:
        """Build the optimisation results section."""
        results: list[dict[str, Any]] = []

        if experiment_record is not None:
            for opt_result in experiment_record.optimisation_results:
                results.append({
                    "method": opt_result.method,
                    "problem_id": opt_result.problem_id,
                    "best_solution": opt_result.best_solution,
                    "best_objective_value": opt_result.best_objective_value,
                    "all_objective_values": opt_result.all_objective_values,
                    "constraint_violations": opt_result.constraint_violations,
                    "n_evaluations": opt_result.n_evaluations,
                    "converged": opt_result.converged,
                    "is_simulated": opt_result.is_simulated,
                })

        return ReportSection(
            title="Optimisation Results",
            content={
                "results": results,
                "data_source": "synthetic_test_fixture",
                "is_simulated": True,
                "note": "Optimisation results are simulated outputs from "
                "untrained model architectures. Not field-validated.",
            },
        )

    def _build_water_resource_indicators_section(
        self, simulation_output: SimulationOutput | None
    ) -> ReportSection:
        """Build the key water-resource indicators section."""
        indicators: dict[str, Any] = {}

        if simulation_output is not None:
            indicators = {
                "total_rainfall_mm": simulation_output.total_rainfall_mm,
                "total_runoff_mm": simulation_output.total_runoff_mm,
                "total_evapotranspiration_mm": simulation_output.total_evapotranspiration_mm,
                "total_infiltration_mm": simulation_output.total_infiltration_mm,
                "total_recharge_m3": simulation_output.total_groundwater_recharge_m3,
                "total_storage_m3": simulation_output.total_storage_m3,
                "water_available_mm": simulation_output.water_available_mm,
                "water_balance_error_mm": simulation_output.max_water_balance_error_mm,
                "water_balanced": simulation_output.all_water_balanced,
            }

        return ReportSection(
            title="Key Water-Resource Indicators",
            content={
                "indicators": indicators,
                "data_source": "synthetic_test_fixture",
                "is_simulated": True,
                "note": "All indicators are simulated outputs from "
                "synthetic test fixtures.",
            },
        )

    def _build_limitations_section(
        self,
        limitations: list[str] | None,
        experiment_record: ExperimentRecord | None,
    ) -> ReportSection:
        """Build the limitations and uncertainty section."""
        limitations_list: list[str] = list(limitations or [])

        # Add default limitations
        default_limitations = [
            "All data is synthetic test fixture data — no genuine data "
            "has been downloaded for any of the 7 data sources.",
            "All outputs are simulated — not field-validated observations.",
            "Hydrological parameters use documented assumed values — "
            "site-specific calibration is required before production use.",
            "AI model architectures are defined but hyperparameters are "
            "unresolved; models are not trained.",
            "Simulation results should not be used for decision-making "
            "without genuine data and validation.",
        ]
        limitations_list.extend(default_limitations)

        if experiment_record is not None:
            limitations_list.extend(experiment_record.limitations)

        return ReportSection(
            title="Limitations and Uncertainty",
            content={
                "limitations": limitations_list,
                "data_source": "synthetic_test_fixture",
                "is_simulated": True,
            },
        )

    def _build_data_provenance_section(
        self, experiment_record: ExperimentRecord | None
    ) -> ReportSection:
        """Build the data provenance section."""
        provenance: dict[str, Any] = {
            "data_source": "synthetic_test_fixture",
            "is_simulated": True,
            "all_outputs_simulated": True,
            "not_field_validated": True,
            "sources": {
                "rainfall": "IMD (synthetic fixture)",
                "evapotranspiration": "NASA POWER (synthetic fixture)",
                "soil": "NBSS&LUP (synthetic fixture)",
                "land_use": "Bhuvan NRSC (synthetic fixture)",
                "elevation": "SRTM DEM (synthetic fixture)",
                "groundwater": "CGWB (synthetic fixture)",
                "administrative_units": "India Water Portal (synthetic fixture)",
            },
        }

        if experiment_record is not None:
            provenance["experiment_id"] = experiment_record.experiment_id
            provenance["experiment_name"] = experiment_record.experiment_name
            provenance["run_timestamp"] = experiment_record.run_timestamp
            provenance["random_seed"] = experiment_record.random_seed
            provenance["software_versions"] = experiment_record.software_versions

        return ReportSection(
            title="Data Provenance",
            content=provenance,
        )

    def save_report(
        self,
        report_output: ReportOutput,
        filename: str | None = None,
    ) -> Path:
        """Save the report as a JSON file.

        Parameters
        ----------
        report_output : ReportOutput
            The report output to save.
        filename : str, optional
            Output filename. Defaults to a timestamped name.

        Returns
        -------
        Path
            Path to the saved report file.
        """
        if filename is None:
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            filename = f"report_{report_output.report_id}_{timestamp}.json"

        report_path = self.output_dir / filename
        report_path.write_text(
            json.dumps(report_output.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        self.logger.info("Report saved: %s", report_path)
        return report_path


# ---------------------------------------------------------------------------
# Convenience function
# ---------------------------------------------------------------------------


def generate_report(
    report_id: str,
    report_title: str,
    experiment_record: ExperimentRecord | None = None,
    simulation_output: SimulationOutput | None = None,
    study_area_info: dict[str, Any] | None = None,
    dataset_sources: dict[str, Any] | None = None,
    input_assumptions: dict[str, Any] | None = None,
    structure_details: dict[str, Any] | None = None,
    ai_model_outputs: dict[str, Any] | None = None,
    limitations: list[str] | None = None,
    output_dir: str | Path | None = None,
) -> ReportOutput:
    """Generate a comprehensive simulation report.

    Parameters
    ----------
    report_id : str
        Unique report identifier.
    report_title : str
        Human-readable report title.
    experiment_record : ExperimentRecord, optional
        Complete experiment record with scenario and optimisation results.
    simulation_output : SimulationOutput, optional
        Latest simulation output.
    study_area_info : dict, optional
        Study-area information.
    dataset_sources : dict, optional
        Dataset sources and coverage information.
    input_assumptions : dict, optional
        Input assumptions used in the simulation.
    structure_details : dict, optional
        Water-harvesting structure details.
    ai_model_outputs : dict, optional
        AI model outputs (where available).
    limitations : list[str], optional
        Documented limitations and uncertainty.
    output_dir : str or Path, optional
        Output directory for report files.
    Returns
    -------
    if not report_id:
        raise ValueError("report_id must be a non-empty string")

    return generator.generate_report(
        report_id=report_id,
        report_title=report_title,
        experiment_record=experiment_record,
        simulation_output=simulation_output,
        study_area_info=study_area_info,
        dataset_sources=dataset_sources,
        input_assumptions=input_assumptions,
        structure_details=structure_details,
        ai_model_outputs=ai_model_outputs,
        limitations=limitations,
        )
    )

    report_id: str,
    report_title: str,
    experiment_record: ExperimentRecord | None = None,
    simulation_output: SimulationOutput | None = None,
    study_area_info: dict[str, Any] | None = None,
    dataset_sources: dict[str, Any] | None = None,
    input_assumptions: dict[str, Any] | None = None,
    structure_details: dict[str, Any] | None = None,
    ai_model_outputs: dict[str, Any] | None = None,
    limitations: list[str] | None = None,
    output_dir: str | Path | None = None,
) -> ReportOutput:
    """Generate a comprehensive simulation report.

        Parameters
        ----------
        report_id : str
            Unique report identifier.
        report_title : str
            Human-readable report title.
        experiment_record : ExperimentRecord, optional
            Complete experiment record with scenario and optimisation results.
        simulation_output : SimulationOutput, optional
            Latest simulation output.
        study_area_info : dict, optional
            Study-area information.
        dataset_sources : dict, optional
            Dataset sources and coverage information.
        input_assumptions : dict, optional
            Input assumptions used in the simulation.
        structure_details : dict, optional
            Water-harvesting structure details.
        ai_model_outputs : dict, optional
            AI model outputs (where available).
        limitations : list of str, optional
            Documented limitations and uncertainty.
        output_dir : str or Path, optional
            Output directory for report files.

        Returns
        -------
        ReportOutput
    if not report_id:
        raise ValueError("report_id must be a non-empty string")
    if not report_id or not report_id.strip():
    generator = ReportGenerator(output_dir=output_dir)

        generator = ReportGenerator(output_dir=output_dir)
    return generator.generate_report(
        report_id=report_id,
        report_title=report_title,
        experiment_record=experiment_record,
        simulation_output=simulation_output,
        study_area_info=study_area_info,
        dataset_sources=dataset_sources,
        input_assumptions=input_assumptions,
        structure_details=structure_details,
        ai_model_outputs=ai_model_outputs,
        limitations=limitations,
    )

