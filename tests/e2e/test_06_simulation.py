"""Stage 6 — Water-harvesting simulation execution end-to-end tests.

Real signatures (copied from source):
- build_simulation_inputs(rainfall_series_mm, et_series_mm, soil_group,
  land_use, catchment_area_m2, ...) -> SimulationInputs
- WaterHarvestingSimulationEngine.__init__()
- add_check_dam(structure_id, catchment_area_m2, dam_height_m, ...) -> None
- add_farm_pond(structure_id, surface_area_m2, average_depth_m, ...) -> None
- run_simulation(scenario_config, inputs, ai_model_ids=None) -> SimulationOutput
- run_scenario(scenario_config, inputs, ai_model_ids=None) -> ScenarioResult
- scs_cn_runoff(rainfall_mm, cn) -> runoff depth (water_balance)
- SimulationOutput.all_water_balanced, max_water_balance_error_mm,
  total_storage_m3, structure_results, total_runoff_mm

Test data is SYNTHETIC (small fixed series) — proves code runs; NOT a
real hydrological validation. Parameters (CN, trap efficiency) are
documented ASSUMED values.
"""

import pytest

from src.simulation.scenario import create_seasonal_scenario
from src.simulation.simulation_engine import (
    WaterHarvestingSimulationEngine,
    build_simulation_inputs,
)
from src.simulation.water_balance import SoilGroup

pytestmark = pytest.mark.e2e

RAINFALL = [10.0, 20.0, 15.0, 0.0, 25.0, 8.0, 12.0]
ET = [2.0, 3.0, 2.0, 1.0, 5.0, 1.5, 2.5]


def _engine_with_structures():
    eng = WaterHarvestingSimulationEngine()
    eng.add_check_dam(
        structure_id="cd_001",
        catchment_area_m2=10000.0,
        dam_height_m=3.0,
        trap_efficiency=0.6,
    )
    eng.add_farm_pond(
        structure_id="fp_001",
        surface_area_m2=500.0,
        average_depth_m=2.0,
        fill_factor=0.75,
    )
    return eng


def test_zero_rainfall_creates_no_runoff():
    """With zero rainfall, runoff must be zero (no fabricated runoff)."""
    eng = WaterHarvestingSimulationEngine()
    scenario = create_seasonal_scenario(
        scenario_id="zero_rain", season_name="summer",
        start_date="2024-06-01", end_date="2024-06-07",
    )
    inputs = build_simulation_inputs(
        rainfall_series_mm=[0.0] * 7,
        et_series_mm=ET,
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    out = eng.run_simulation(scenario, inputs)
    assert out.total_runoff_mm == 0.0


def test_storage_never_negative_or_above_capacity():
    """Structure storage stays within [0, capacity] at every step."""
    eng = _engine_with_structures()
    scenario = create_seasonal_scenario(
        scenario_id="storage_check", season_name="monsoon",
        start_date="2024-06-01", end_date="2024-06-07",
    )
    inputs = build_simulation_inputs(
        rainfall_series_mm=RAINFALL, et_series_mm=ET,
        soil_group=SoilGroup.C, land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    out = eng.run_simulation(scenario, inputs)
    for sid, results in out.structure_results.items():
        for step in results:
            stored = step["storage_remaining_m3"]
            util = step["capacity_utilisation"]
            assert -1e-9 <= stored, f"{sid} storage negative: {stored}"
            assert 0.0 - 1e-9 <= util <= 1.0 + 1e-9, (
                f"{sid} capacity utilisation out of [0,1]: {util}"
            )


def test_water_balance_closes_within_tolerance():
    """Water balance closes; all_water_balanced True, max error small."""
    eng = _engine_with_structures()
    scenario = create_seasonal_scenario(
        scenario_id="wb_check", season_name="monsoon",
        start_date="2024-06-01", end_date="2024-06-07",
    )
    inputs = build_simulation_inputs(
        rainfall_series_mm=RAINFALL, et_series_mm=ET,
        soil_group=SoilGroup.C, land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    out = eng.run_simulation(scenario, inputs)
    assert out.all_water_balanced is True
    assert out.max_water_balance_error_mm < 1.0, (
        f"max balance error {out.max_water_balance_error_mm} mm too large"
    )


def test_run_scenario_returns_shaped_result():
    """run_scenario returns a ScenarioResult with expected numeric fields."""
    eng = _engine_with_structures()
    scenario = create_seasonal_scenario(
        scenario_id="scenario_shape", season_name="monsoon",
        start_date="2024-06-01", end_date="2024-06-07",
    )
    inputs = build_simulation_inputs(
        rainfall_series_mm=RAINFALL, et_series_mm=ET,
        soil_group=SoilGroup.C, land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    result = eng.run_scenario(scenario, inputs)
    assert result.scenario_id == "scenario_shape"
    assert result.scenario_type == "seasonal"
    assert result.total_rainfall_mm == sum(RAINFALL)
    assert result.total_runoff_mm >= 0
    assert result.total_recharge_m3 >= 0
    assert result.total_storage_m3 >= 0
    assert result.is_simulated is True


def test_missing_rainfall_step_skipped_without_crash():
    """Missing rainfall/ET (None) steps are skipped and flagged."""
    eng = WaterHarvestingSimulationEngine()
    eng.add_check_dam(
        structure_id="cd_001", catchment_area_m2=10000.0, dam_height_m=3.0,
    )
    scenario = create_seasonal_scenario(
        scenario_id="missing_data", season_name="monsoon",
        start_date="2024-06-01", end_date="2024-06-07",
    )
    inputs = build_simulation_inputs(
        rainfall_series_mm=[10.0, None, 15.0, 0.0, 25.0, 8.0, 12.0],
        et_series_mm=[2.0, 3.0, 2.0, 1.0, 5.0, None, 2.5],
        soil_group=SoilGroup.C, land_use="agricultural",
        catchment_area_m2=10000.0,
        handle_missing="skip",
    )
    out = eng.run_simulation(scenario, inputs)
    assert out.n_missing_steps == 2
    assert set(out.missing_steps) == {1, 5}
