"""Stage 10 — Report generation end-to-end tests.

Real signatures (copied from source):
- ReportGenerator.__init__(output_dir=None)
- ReportGenerator.generate_report(report_id, report_title,
  experiment_record=None, simulation_output=None, study_area_info=None,
  dataset_sources=None, input_assumptions=None, structure_details=None,
  ai_model_outputs=None, limitations=None) -> ReportOutput
- generate_report(...) (convenience function) -> ReportOutput
- ReportGenerator.save_report(report_output, filename=None) -> Path
- ReportOutput: report_id, report_title, is_simulated, data_source,
  sections (list[ReportSection]), exported_files

Test verifies report files are created and their numbers equal the
simulation results (Step 6 consistency). All data SYNTHETIC.
"""

import json
import pytest

from src.experiments.experiment_recorder import ExperimentRecord
from src.reporting.report_generator import (
    ReportGenerator,
    generate_report,
)
from src.simulation.simulation_engine import SimulationOutput

pytestmark = pytest.mark.e2e


def _simulation_output() -> SimulationOutput:
    return SimulationOutput(
        scenario_id="sim_001",
        scenario_type="seasonal",
        period_start="2024-06-01",
        period_end="2024-06-07",
        total_rainfall_mm=90.0,
        total_runoff_mm=27.0,
        total_evapotranspiration_mm=14.0,
        total_infiltration_mm=49.0,
        total_evaporation_mm=5.0,
        total_transpiration_mm=9.0,
        total_percolation_mm=10.0,
        total_groundwater_recharge_m3=100.0,
        total_storage_m3=500.0,
        water_available_mm=40.0,
        water_balance_errors_mm=[0.001, -0.002],
        max_water_balance_error_mm=0.002,
        all_water_balanced=True,
        structure_results={},
        time_step_results=[],
        is_simulated=True,
    )


def _experiment_record() -> ExperimentRecord:
    return ExperimentRecord(
        experiment_id="exp_001",
        experiment_name="E2E demo experiment",
        run_timestamp="2024-06-07T12:00:00Z",
        random_seed=42,
        software_versions={"python": "3.9.6"},
        scenario_results=[],
        optimisation_results=[],
        limitations=[],
    )


def test_generate_report_has_eleven_sections():
    """generate_report returns a ReportOutput with 11 sections."""
    rep = generate_report(
        report_id="rep_001",
        report_title="E2E demonstration report",
        experiment_record=_experiment_record(),
        simulation_output=_simulation_output(),
    )
    assert rep.report_id == "rep_001"
    assert rep.report_title == "E2E demonstration report"
    assert rep.is_simulated is True
    assert rep.data_source == "synthetic_test_fixture"
    assert len(rep.sections) == 11
    titles = [s.title for s in rep.sections]
    assert "Study Area Information" in titles
    assert "Simulation Configuration" in titles
    assert "Scenario Comparison" in titles
    assert "Optimisation Results" in titles
    assert "Key Water-Resource Indicators" in titles
    assert "Limitations and Uncertainty" in titles
    assert "Data Provenance" in titles


def test_report_numbers_match_simulation_output():
    """Report simulation-config numbers equal the SimulationOutput values."""
    sim = _simulation_output()
    rep = generate_report(
        report_id="rep_002",
        report_title="Consistency check",
        simulation_output=sim,
    )
    sim_section = next(s for s in rep.sections if s.title == "Simulation Configuration")
    cfg = sim_section.content["configuration"]
    assert cfg["total_rainfall_mm"] == sim.total_rainfall_mm
    assert cfg["total_runoff_mm"] == sim.total_runoff_mm
    assert cfg["total_storage_m3"] == sim.total_storage_m3
    assert cfg["water_available_mm"] == sim.water_available_mm
    assert sim_section.content["is_simulated"] is True


def test_save_report_creates_non_empty_json(tmp_path):
    """save_report writes a parseable, non-empty JSON file matching the sim."""
    sim = _simulation_output()
    rep = generate_report(
        report_id="rep_003",
        report_title="Saved report",
        simulation_output=sim,
    )
    path = ReportGenerator(output_dir=tmp_path).save_report(
        rep, filename="rep_003.json"
    )
    assert path.exists()
    assert path.stat().st_size > 0
    data = json.loads(path.read_text())
    assert data["report_id"] == "rep_003"
    assert data["is_simulated"] is True
    # Numbers in the saved report equal the simulation output.
    sim_cfg = next(s for s in data["sections"] if s["title"] == "Simulation Configuration")
    assert sim_cfg["content"]["configuration"]["total_storage_m3"] == sim.total_storage_m3
    assert sim_cfg["content"]["configuration"]["total_rainfall_mm"] == sim.total_rainfall_mm
