"""Regression tests for hydrological simulation water-balance calculations.

All data is SYNTHETIC test data — never real observations.

Expected values are HAND-WORKED from the synthetic inputs (arithmetic shown in
comments), never copied from the code's own output.

Inputs
------
rainfall_series_mm = [10, 20, 15, 5, 25, 8, 12]   (sum = 95 mm)
et_series_mm       = [2, 3, 2, 1, 5, 1.5, 2.5]
soil_group = SoilGroup.C, land_use = "agricultural", condition "fair"
  -> SCS Curve Number CN = 78  (cn_for_soil_land_use table, water_balance.py:760)
catchment_area_m2 = 10000, dam_height_m = 3.0, trap_efficiency = 0.6

SCS-CN (USDA NRCS TR-55 1986):
  S  = (1000/CN - 10) inches * 25.4 = (1000/78 - 10)*25.4 = 71.641 mm
  Ia = 0.2 * S = 14.328 mm
  Q  = (P - Ia)^2 / (P - Ia + S)  if P > Ia, else 0

Per-step runoff (mm):
  P=10  -> 0        (P <= Ia)
  P=20  -> (20-14.328)^2 / (20-14.328 + 71.641) = 0.4161
  P=15  -> (15-14.328)^2 / (15-14.328 + 71.641) = 0.00624
  P=5   -> 0        (P <= Ia)
  P=25  -> (25-14.328)^2 / (25-14.328 + 71.641) = 1.3836
  P=8   -> 0        (P <= Ia)
  P=12  -> 0        (P <= Ia)
total_runoff_mm = 0 + 0.4161 + 0.00624 + 0 + 1.3836 + 0 + 0 = 1.8059 mm

Runoff volume = 1.8059 mm * 10000 m2 / 1000 = 18.059 m3
Check-dam retained storage = runoff volume * trap_efficiency
  = 18.059 * 0.6 = 10.835 m3  (total_storage_m3)
"""

import pytest

from src.simulation.scenario import create_seasonal_scenario
from src.simulation.simulation_engine import (
    WaterHarvestingSimulationEngine,
    build_simulation_inputs,
)
from src.simulation.water_balance import SoilGroup

pytestmark = [pytest.mark.validation, pytest.mark.regression]

# Hand-worked analytical baselines (see arithmetic in module docstring).
BASELINE_TOTAL_RAINFALL_MM = 95.0
BASELINE_TOTAL_RUNOFF_MM = 1.81        # approx 1.8059 mm
BASELINE_TOTAL_STORAGE_M3 = 10.84      # approx 10.835 m3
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
    assert out.total_runoff_mm == pytest.approx(BASELINE_TOTAL_RUNOFF_MM, abs=0.01)
    assert out.total_storage_m3 == pytest.approx(BASELINE_TOTAL_STORAGE_M3, abs=0.01)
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


def test_regression_scs_cn_cn75():
    """SCS-CN runoff for CN=75, P=50 mm equals hand-worked baseline 9.29 mm.

    ANALYTICAL baseline (see tests/regression/baselines/water_balance_scs_cn.json):
    S = 84.667 mm, Ia = 16.933 mm, Q = 9.29 mm.
    """
    from src.simulation.water_balance import scs_cn_runoff

    q = scs_cn_runoff(50.0, 75.0)
    assert q == pytest.approx(9.29, abs=0.01)
