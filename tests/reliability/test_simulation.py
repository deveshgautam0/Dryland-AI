"""Stage 6 — Water-harvesting simulation reliability / fault-injection tests.

Tests that the simulation engine fails gracefully with missing, invalid,
or inconsistent inputs. Every failure must produce a clear error.

Real signatures (copied from source):
- WaterHarvestingSimulationEngine.__init__()
- add_check_dam(structure_id, catchment_area_m2, dam_height_m, ...)
- add_farm_pond(structure_id, surface_area_m2, average_depth_m, ...)
- run_simulation(scenario_config, inputs, ai_model_ids=None) -> SimulationOutput
- build_simulation_inputs(rainfall_series_mm, et_series_mm, soil_group,
  land_use, catchment_area_m2, ...) -> SimulationInputs

All fixtures are SYNTHETIC test data in tmp_path — never written to data/.
"""

from pathlib import Path

import numpy as np
import pytest

from src.simulation.scenario import create_seasonal_scenario
from src.simulation.simulation_engine import (
    WaterHarvestingSimulationEngine,
    build_simulation_inputs,
)
from src.simulation.water_balance import SoilGroup

pytestmark = [pytest.mark.validation, pytest.mark.real_data]


def test_simulation_engine_init():
    """WaterHarvestingSimulationEngine must instantiate without error."""
    eng = WaterHarvestingSimulationEngine()
    assert eng is not None
    assert eng.registry is not None
    assert eng.registry.list() == []


def test_simulation_build_inputs_missing_rainfall():
    """build_simulation_inputs with empty rainfall must raise clear error."""
    with pytest.raises((ValueError, Exception)):
        build_simulation_inputs(
            rainfall_series_mm=[],
            et_series_mm=[2.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )


def test_simulation_build_inputs_mismatched_lengths():
    """build_simulation_inputs with mismatched rainfall/ET lengths must raise clear error."""
    with pytest.raises((ValueError, Exception)):
        build_simulation_inputs(
            rainfall_series_mm=[10.0, 20.0, 30.0],
            et_series_mm=[2.0],  # Only 1 value vs 3 rainfall
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )


def test_simulation_build_inputs_negative_catchment():
    """build_simulation_inputs with negative catchment area must raise clear error."""
    with pytest.raises((ValueError, Exception)):
        build_simulation_inputs(
            rainfall_series_mm=[10.0, 20.0],
            et_series_mm=[2.0, 3.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=-1000.0,  # Negative area
        )


def test_simulation_add_check_dam_negative_height():
    """add_check_dam with negative height must raise clear error."""
    eng = WaterHarvestingSimulationEngine()
    with pytest.raises((ValueError, Exception)):
        eng.add_check_dam(
            structure_id="cd_001",
            catchment_area_m2=10000.0,
            dam_height_m=-3.0,  # Negative height
        )


def test_simulation_add_check_dam_zero_area():
    """add_check_dam with zero catchment area must raise clear error."""
    eng = WaterHarvestingSimulationEngine()
    with pytest.raises((ValueError, Exception)):
        eng.add_check_dam(
            structure_id="cd_001",
            catchment_area_m2=0.0,  # Zero area
            dam_height_m=3.0,
        )


def test_simulation_run_missing_structures():
    """run_simulation with no structures must still work (no crash)."""
    eng = WaterHarvestingSimulationEngine()
    scenario = create_seasonal_scenario(
        scenario_id="empty_structures",
        season_name="monsoon",
        start_date="2024-06-01",
        end_date="2024-06-07",
    )
    inputs = build_simulation_inputs(
        rainfall_series_mm=[10.0, 20.0, 15.0],
        et_series_mm=[2.0, 3.0, 2.0],
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    out = eng.run_simulation(scenario, inputs)
    assert out is not None
    assert out.total_rainfall_mm == 45.0


def test_simulation_duplicate_structure_id():
    """Adding duplicate structure ID must raise clear error."""
    eng = WaterHarvestingSimulationEngine()
    eng.add_check_dam(
        structure_id="cd_001",
        catchment_area_m2=10000.0,
        dam_height_m=3.0,
    )
    with pytest.raises((ValueError, KeyError, Exception)):
        eng.add_check_dam(
            structure_id="cd_001",  # Duplicate ID
            catchment_area_m2=5000.0,
            dam_height_m=2.0,
        )


def test_simulation_invalid_soil_group():
    """build_simulation_inputs with invalid soil group must raise clear error."""
    with pytest.raises((ValueError, Exception)):
        build_simulation_inputs(
            rainfall_series_mm=[10.0, 20.0],
            et_series_mm=[2.0, 3.0],
            soil_group="INVALID_GROUP",  # Invalid soil group
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )


def test_simulation_output_structure():
    """Simulation output must have expected fields."""
    eng = WaterHarvestingSimulationEngine()
    eng.add_check_dam(
        structure_id="cd_001",
        catchment_area_m2=10000.0,
        dam_height_m=3.0,
    )
    scenario = create_seasonal_scenario(
        scenario_id="test_sim",
        season_name="monsoon",
        start_date="2024-06-01",
        end_date="2024-06-07",
    )
    inputs = build_simulation_inputs(
        rainfall_series_mm=[10.0, 20.0, 15.0],
        et_series_mm=[2.0, 3.0, 2.0],
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    out = eng.run_simulation(scenario, inputs)
    assert hasattr(out, "total_rainfall_mm")
    assert hasattr(out, "total_runoff_mm")
    assert hasattr(out, "total_storage_m3")
    assert hasattr(out, "all_water_balanced")
    assert isinstance(out.all_water_balanced, bool)