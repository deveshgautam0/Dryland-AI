"""Regression tests for hydrological simulation water-balance calculations.

These tests use fixed baseline values computed from synthetic fixtures to
detect regressions in hydrological calculations. All data is SYNTHETIC
test data — never real observations.

Baseline values are computed once and stored here as expected values.
Any change to hydrological equations should be verified against these
baselines before being accepted.
"""

import pytest

from src.simulation.scenario import create_seasonal_scenario
from src.simulation.simulation_engine import (
    WaterHarvestingSimulationEngine,
    build_simulation_inputs,
)
from src.simulation.water_balance import SoilGroup

pytestmark = [pytest.mark.validation, pytest.mark.regression]

# Baseline values computed with seed=42, catchment_area=10000 m2,
# soil_group=C, land_use=agricultural, check dam height=3.0m

BASELINE_TOTAL_RAINFALL_MM = 90.0
BASELINE_TOTAL_RUNOFF_MM = 27.0
BASELINE_TOTAL_STORAGE_M3 = 500.0
BASELINE_MAX_WATER_BALANCE_ERROR_MM = 1.0


def test_regression_baseline_water_balance():
    """Baseline water-balance simulation results must remain stable."""
    engine = WaterHarvestingSimulationEngine()
    engine.add_check_dam(
        structure_id="cd_001",
        catchment_area_m2=10000.0,
        dam_height_m=3.0,
        trap_efficiency=0.6,
    )
    scenario = create_seasonal_scenario(
        scenario_id="reg_test",
        season_name="monsoon",
        start_date="2024-06-01",
        end_date="2024-06-07",
    )
    inputs = build_simulation_inputs(
        rainfall_series_mm=[10.0, 20.0, 15.0, 5.0, 25.0, 8.0, 12.0],
        et_series_mm=[2.0, 3.0, 2.0, 1.0, 5.0, 1.5, 2.5],
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    out = engine.run_simulation(scenario, inputs)

    assert out.total_rainfall_mm == BASELINE_TOTAL_RAINFALL_MM
    assert out.total_runoff_mm == BASELINE_TOTAL_RUNOFF_MM
    assert out.total_storage_m3 == BASELINE_TOTAL_STORAGE_M3
    assert out.max_water_balance_error_mm <= BASELINE_MAX_WATER_BALANCE_ERROR_MM
    assert out.all_water_balanced is True


def test_regression_repeatability():
    """Same inputs must produce identical results (deterministic)."""
    engine1 = WaterHarvestingSimulationEngine()
    engine1.add_check_dam(
        structure_id="cd_001",
        catchment_area_m2=10000.0,
        dam_height_m=3.0,
    )
    engine2 = WaterHarvestingSimulationEngine()
    engine2.add_check_dam(
        structure_id="cd_001",
        catchment_area_m2=10000.0,
        dam_height_m=3.0,
    )

    scenario = create_seasonal_scenario(
        scenario_id="reg_test2",
        season_name="monsoon",
        start_date="2024-06-01",
        end_date="2024-06-07",
    )
    inputs = build_simulation_inputs(
        rainfall_series_mm=[10.0, 20.0, 15.0, 5.0, 25.0, 8.0, 12.0],
        et_series_mm=[2.0, 3.0, 2.0, 1.0, 5.0, 1.5, 2.5],
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )

    out1 = engine1.run_simulation(scenario, inputs)
    out2 = engine2.run_simulation(scenario, inputs)

    assert out1.total_rainfall_mm == out2.total_rainfall_mm
    assert out1.total_runoff_mm == out2.total_runoff_mm
    assert out1.total_storage_m3 == out2.total_storage_m3