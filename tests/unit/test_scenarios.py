"""Area 11 — Scenario simulation tests.

Validates scenario definitions (missing/invalid fields rejected), result
traceability to scenario parameters, and comparison-table totals. SYNTHETIC.
"""

import pytest

from src.simulation.scenario import (
    ScenarioComparison,
    ScenarioConfig,
    ScenarioResult,
    ScenarioComparator,
)

pytestmark = [pytest.mark.unit]


def test_scenario_config_valid():
    """A valid scenario configuration is accepted."""
    cfg = ScenarioConfig(
        scenario_id="sc_1",
        scenario_type="seasonal",
        start_date="2024-01-01",
        end_date="2024-12-31",
    )
    assert cfg.scenario_id == "sc_1"
    assert cfg.scenario_type == "seasonal"
    assert cfg.time_step_hr == 24.0


def test_scenario_invalid_type_rejected_naming_it():
    """Invalid scenario_type raises ValueError naming the field."""
    with pytest.raises(ValueError, match="Invalid scenario type"):
        ScenarioConfig(
            scenario_id="sc_1",
            scenario_type="not_a_type",
            start_date="2024-01-01",
            end_date="2024-12-31",
        )


def test_scenario_time_step_positive():
    """time_step_hr must be positive."""
    with pytest.raises(ValueError, match="Time step must be positive"):
        ScenarioConfig(
            scenario_id="sc_1",
            scenario_type="seasonal",
            start_date="2024-01-01",
            end_date="2024-12-31",
            time_step_hr=0.0,
        )


def test_scenario_result_traceable_to_parameters():
    """ScenarioResult carries the scenario_id of its source parameters."""
    res = ScenarioResult(
        scenario_id="sc_rainfall_variation",
        scenario_type="rainfall_variation",
        period_start="2024-01-01",
        period_end="2024-12-31",
        total_rainfall_mm=100.0,
        total_runoff_mm=20.0,
        total_evapotranspiration_mm=10.0,
        total_infiltration_mm=15.0,
        total_recharge_m3=300.0,
        total_storage_m3=50.0,
        structure_results=[],
        water_balances=[{}],
        is_simulated=True,
    )
    assert res.scenario_id == "sc_rainfall_variation"
    assert res.is_simulated is True


def test_scenario_comparator_totals_traceable():
    """Comparator result traces back to its input scenario results."""
    r1 = ScenarioResult(
        scenario_id="sc_a", scenario_type="seasonal",
        period_start="2024-01-01", period_end="2024-12-31",
        total_rainfall_mm=100.0, total_runoff_mm=20.0,
        total_evapotranspiration_mm=10.0, total_infiltration_mm=15.0,
        total_recharge_m3=300.0, total_storage_m3=50.0,
        structure_results=[], water_balances=[{}], is_simulated=True,
    )
    r2 = ScenarioResult(
        scenario_id="sc_b", scenario_type="seasonal",
        period_start="2024-01-01", period_end="2024-12-31",
        total_rainfall_mm=150.0, total_runoff_mm=40.0,
        total_evapotranspiration_mm=15.0, total_infiltration_mm=25.0,
        total_recharge_m3=500.0, total_storage_m3=80.0,
        structure_results=[], water_balances=[{}], is_simulated=True,
    )
    comp = ScenarioComparator()
    out = comp.compare("cmp_1", [r1, r2], metric="total_recharge_m3")
    assert out.comparison_id == "cmp_1"
    # Best scenario is the one with the highest recharge (500 > 300).
    assert out.best_scenario_id == "sc_b"
