#!/usr/bin/env python3
"""
Experiment result recorder for the Dryland Water Harvesting project.

Stores structured experiment results in JSON and CSV formats with full
provenance tracking. All results are clearly marked as simulated outputs
derived from synthetic test fixtures — never presented as real observations.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import csv
import json
import math


@dataclass
class ScenarioResultRecord:
    """Structured record of a single scenario simulation result.

    All fields are simulated outputs from synthetic test fixtures.
    """

    scenario_id: str
    scenario_type: str
    period_start: str
    period_end: str
    total_rainfall_mm: float
    total_runoff_mm: float
    total_evapotranspiration_mm: float
    total_infiltration_mm: float
    total_recharge_m3: float
    total_storage_m3: float
    total_water_captured_m3: float
    total_water_stored_m3: float
    total_water_infiltrated_m3: float
    total_water_losses_m3: float
    water_available_mm: float
    average_structure_utilisation: float
    n_spill_events: int
    is_simulated: bool = True
    data_source: str = "synthetic_test_fixture"

    def to_dict(self) -> dict[str, Any]:
        """Return all fields as a dictionary."""
        return {
            "scenario_id": self.scenario_id,
            "scenario_type": self.scenario_type,
            "period_start": self.period_start,
            "period_end": self.period_end,
            "total_rainfall_mm": self.total_rainfall_mm,
            "total_runoff_mm": self.total_runoff_mm,
            "total_evapotranspiration_mm": self.total_evapotranspiration_mm,
            "total_infiltration_mm": self.total_infiltration_mm,
            "total_recharge_m3": self.total_recharge_m3,
            "total_storage_m3": self.total_storage_m3,
            "total_water_captured_m3": self.total_water_captured_m3,
            "total_water_stored_m3": self.total_water_stored_m3,
            "total_water_infiltrated_m3": self.total_water_infiltrated_m3,
            "total_water_losses_m3": self.total_water_losses_m3,
            "water_available_mm": self.water_available_mm,
            "average_structure_utilisation": self.average_structure_utilisation,
            "n_spill_events": self.n_spill_events,
            "is_simulated": self.is_simulated,
            "data_source": self.data_source,
        }


@dataclass
class OptimisationResultRecord:
    """Structured record of an optimisation experiment result.

    All fields are simulated outputs from synthetic test fixtures.
    """

    method: str  # "genetic_algorithm" or "reinforcement_learning"
    problem_id: str
    best_solution: dict[str, Any]
    best_objective_value: float
    all_objective_values: dict[str, float]
    constraint_violations: list[str]
    n_evaluations: int
    converged: bool
    is_simulated: bool = True
    random_seed: int = 42
    data_source: str = "synthetic_test_fixture"

    def to_dict(self) -> dict[str, Any]:
        """Return all fields as a dictionary."""
        return {
            "method": self.method,
            "problem_id": self.problem_id,
            "best_solution": self.best_solution,
            "best_objective_value": self.best_objective_value,
            "all_objective_values": self.all_objective_values,
            "constraint_violations": self.constraint_violations,
            "n_evaluations": self.n_evaluations,
            "converged": self.converged,
            "is_simulated": self.is_simulated,
            "random_seed": self.random_seed,
            "data_source": self.data_source,
        }


@dataclass
class ExperimentRecord:
    """Complete structured record of an experiment run.

    Attributes
    ----------
    experiment_id : str
    experiment_name : str
    run_timestamp : str
    random_seed : int
    software_versions : dict[str, str]
    data_source : str
        Always "synthetic_test_fixture" — no genuine data available.
    scenario_results : list[ScenarioResultRecord]
    optimisation_results : list[OptimisationResultRecord]
    execution_status : str
        "completed", "partial", or "failed".
    limitations : list[str]
        Documented limitations of the experiment.
    """

    experiment_id: str
    experiment_name: str
    run_timestamp: str
    random_seed: int
    software_versions: dict[str, str]
    data_source: str = "synthetic_test_fixture"
    scenario_results: list[ScenarioResultRecord] = field(default_factory=list)
    optimisation_results: list[OptimisationResultRecord] = field(
        default_factory=list
    )
    execution_status: str = "completed"
    limitations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Return all fields as a dictionary."""
        return {
            "experiment_id": self.experiment_id,
            "experiment_name": self.experiment_name,
            "run_timestamp": self.run_timestamp,
            "random_seed": self.random_seed,
            "software_versions": self.software_versions,
            "data_source": self.data_source,
            "scenario_results": [r.to_dict() for r in self.scenario_results],
            "optimisation_results": [r.to_dict() for r in self.optimisation_results],
            "execution_status": self.execution_status,
            "limitations": self.limitations,
        }


class ExperimentRecorder:
    """Records experiment results to structured files (JSON and CSV).

    Results are written to the experiments output directory with
    experiment ID in the filename for traceability.
    """

    def __init__(self, output_dir: str | Path | None = None) -> None:
        self.output_dir = Path(output_dir) if output_dir else Path(
            "data/generated/experiments"
        )
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def save_experiment_record(
        self, record: ExperimentRecord
    ) -> dict[str, Path]:
        """Save an experiment record to JSON and CSV files.

        Parameters
        ----------
        record : ExperimentRecord
            The experiment record to save.

        Returns
        -------
        dict of str to Path
            Paths to the saved JSON and CSV files.
        """
        json_path = self.output_dir / f"{record.experiment_id}.json"
        csv_path = self.output_dir / f"{record.experiment_id}_scenarios.csv"

        # Save full JSON record
        json_content = json.dumps(record.to_dict(), indent=2, ensure_ascii=False, default=str)
        json_path.write_text(json_content, encoding="utf-8")

        # Save scenario results as CSV
        self._save_scenarios_csv(record, csv_path)

        return {"json": json_path, "csv": csv_path}

    def _save_scenarios_csv(
        self, record: ExperimentRecord, csv_path: Path
    ) -> None:
        """Save scenario results to a CSV file."""
        if not record.scenario_results:
            # Write header-only CSV
            csv_path.write_text(
                "scenario_id,scenario_type,total_rainfall_mm,total_runoff_mm,"
                "total_recharge_m3,total_storage_m3,water_available_mm\n",
                encoding="utf-8",
            )
            return

        fieldnames = [
            "scenario_id", "scenario_type", "period_start", "period_end",
            "total_rainfall_mm", "total_runoff_mm",
            "total_evapotranspiration_mm", "total_infiltration_mm",
            "total_recharge_m3", "total_storage_m3",
            "total_water_captured_m3", "total_water_stored_m3",
            "total_water_infiltrated_m3", "total_water_losses_m3",
            "water_available_mm", "average_structure_utilisation",
            "n_spill_events", "is_simulated", "data_source",
        ]
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for result in record.scenario_results:
                writer.writerow(result.to_dict())

    def save_comparison_report(
        self,
        experiment_id: str,
        baseline_result: ScenarioResultRecord | None,
        intervention_results: list[ScenarioResultRecord],
    ) -> Path:
        """Save a comparison report between baseline and intervention scenarios.

        Parameters
        ----------
        experiment_id : str
            Experiment identifier.
        baseline_result : ScenarioResultRecord | None
            Baseline (no intervention) scenario result, if available.
        intervention_results : list of ScenarioResultRecord
            Intervention scenario results.

        Returns
        -------
        Path
            Path to the saved comparison report JSON file.
        """
        report: dict[str, Any] = {
            "experiment_id": experiment_id,
            "report_timestamp": datetime.now(timezone.utc).isoformat(),
            "data_source": "synthetic_test_fixture",
            "is_simulated": True,
            "baseline": None,
            "interventions": [],
            "comparisons": [],
        }

        if baseline_result is not None:
            report["baseline"] = baseline_result.to_dict()
            baseline_recharge = baseline_result.total_recharge_m3
            baseline_storage = baseline_result.total_storage_m3
            baseline_captured = baseline_result.total_water_captured_m3
            baseline_available = baseline_result.water_available_mm

            for intervention in intervention_results:
                interp = intervention.to_dict()
                report["interventions"].append(interp)

                # Compute improvements over baseline
                improvement: dict[str, Any] = {
                    "scenario_id": intervention.scenario_id,
                    "recharge_improvement_m3": (
                        intervention.total_recharge_m3 - baseline_recharge
                    ),
                    "storage_improvement_m3": (
                        intervention.total_storage_m3 - baseline_storage
                    ),
                    "captured_improvement_m3": (
                        intervention.total_water_captured_m3 - baseline_captured
                    ),
                    "available_improvement_mm": (
                        intervention.water_available_mm - baseline_available
                    ),
                }
                # Percentage improvements (guard against division by zero)
                if baseline_recharge != 0:
                    improvement[
                        "recharge_improvement_percent"
                    ] = (
                        improvement["recharge_improvement_m3"]
                        / abs(baseline_recharge)
                    ) * 100.0
                else:
                    improvement["recharge_improvement_percent"] = 0.0
                if baseline_storage != 0:
                    improvement[
                        "storage_improvement_percent"
                    ] = (
                        improvement["storage_improvement_m3"]
                        / abs(baseline_storage)
                    ) * 100.0
                else:
                    improvement["storage_improvement_percent"] = 0.0
                if baseline_captured != 0:
                    improvement[
                        "captured_improvement_percent"
                    ] = (
                        improvement["captured_improvement_m3"]
                        / abs(baseline_captured)
                    ) * 100.0
                else:
                    improvement["captured_improvement_percent"] = 0.0
                if baseline_available != 0:
                    improvement[
                        "available_improvement_percent"
                    ] = (
                        improvement["available_improvement_mm"]
                        / abs(baseline_available)
                    ) * 100.0
                else:
                    improvement["available_improvement_percent"] = 0.0

                report["comparisons"].append(improvement)

        report_path = self.output_dir / f"{experiment_id}_comparison.json"
        report_path.write_text(
            json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
        )
        return report_path

    def save_optimisation_report(
        self,
        experiment_id: str,
        results: list[OptimisationResultRecord],
    ) -> Path:
        """Save an optimisation results report.

        Parameters
        ----------
        experiment_id : str
            Experiment identifier.
        results : list of OptimisationResultRecord
            Optimisation results.

        Returns
        -------
        Path
            Path to the saved report JSON file.
        """
        report: dict[str, Any] = {
            "experiment_id": experiment_id,
            "report_timestamp": datetime.now(timezone.utc).isoformat(),
            "data_source": "synthetic_test_fixture",
            "is_simulated": True,
            "results": [r.to_dict() for r in results],
        }

        report_path = self.output_dir / f"{experiment_id}_optimisation.json"
        report_path.write_text(
            json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
        )
        return report_path

    def list_saved_experiments(self) -> list[str]:
        """List all saved experiment JSON files."""
        return sorted(
            p.stem for p in self.output_dir.glob("*.json")
            if not p.stem.endswith("_comparison")
            and not p.stem.endswith("_optimisation")
        )
