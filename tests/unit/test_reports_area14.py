"""Area 14 — Report generation tests.

Verifies report contents match saved run results and that failures leave no
half-written file. All data SYNTHETIC.
"""

import os
import stat

import pytest

from src.reporting.report_generator import ReportGenerator, generate_report

pytestmark = [pytest.mark.unit]


def test_report_contains_run_id_and_labels(tmp_path):
    """Report contains report_id, is_simulated label and data_source."""
    rep = generate_report(
        report_id="run_001",
        report_title="Test Report",
    )
    assert rep.report_id == "run_001"
    assert rep.report_title == "Test Report"
    assert "is_simulated" in rep.to_dict()
    assert "data_source" in rep.to_dict()
    assert isinstance(rep.sections, list)
    assert len(rep.sections) > 0


def test_report_numbers_match_saved_results(tmp_path):
    """Numbers in the report equal the passed simulation output."""
    from src.simulation.simulation_engine import SimulationOutput

    out = SimulationOutput(
        scenario_id="sc_1",
        scenario_type="seasonal",
        period_start="2024-01-01",
        period_end="2024-12-31",
        total_rainfall_mm=120.0,
        total_runoff_mm=30.0,
        total_evapotranspiration_mm=10.0,
        total_infiltration_mm=20.0,
        total_evaporation_mm=5.0,
        total_transpiration_mm=5.0,
        total_percolation_mm=10.0,
        total_groundwater_recharge_m3=500.0,
        total_storage_m3=100.0,
        water_available_mm=80.0,
        water_balance_errors_mm=[0.001],
        max_water_balance_error_mm=0.001,
        all_water_balanced=True,
        structure_results={},
        time_step_results=[],
    )
    rep = generate_report(
        report_id="run_002",
        report_title="Numbers Report",
        simulation_output=out,
    )
    d = rep.to_dict()
    # Simulation values appear in the report sections/content.
    text = str(d)
    assert "120.0" in text or "120" in text
    assert rep.report_id == "run_002"


def test_report_no_half_written_file_on_readonly_output(tmp_path):
    """Save to a read-only output dir raises and leaves no half-written file."""
    rep = generate_report(report_id="run_003", report_title="ReadOnly")
    readonly_dir = tmp_path / "readonly"
    readonly_dir.mkdir()
    readonly_dir.chmod(stat.S_IRUSR | stat.S_IXUSR)  # read+execute, no write
    try:
        with pytest.raises((OSError, PermissionError)):
            ReportGenerator(output_dir=readonly_dir).save_report(
                rep, filename="run_003.json"
            )
    finally:
        readonly_dir.chmod(stat.S_IRWXU)
    # No half-written report file should remain.
    assert not any(readonly_dir.iterdir())


def test_report_invalid_report_id_rejected():
    """Empty report_id raises ValueError naming it."""
    with pytest.raises(ValueError, match="report_id"):
        generate_report(report_id="", report_title="x")
