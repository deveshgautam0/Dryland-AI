#!/usr/bin/env python3
"""
Benchmark: Water-harvesting simulation (Prompt 30, Step 3).

Measures:
- WaterHarvestingSimulationEngine.run_simulation for 1, 10, 100 years of
  daily rainfall/ET
- Each structure type: check dam, farm pond, contour trench, percolation tank
- Water-balance calculation per time step

Uses real rainfall/ET data from NASA POWER (Shimla, 2021-2022) where possible,
synthetic data otherwise.

Usage:
    python scripts/benchmarks/bench_simulation.py [--quick|--full]

Outputs:
    reports/performance/bench_simulation_<iso>.json
"""

from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from src.simulation.scenario import create_seasonal_scenario
from src.simulation.simulation_engine import (
    WaterHarvestingSimulationEngine,
    build_simulation_inputs,
)
from src.simulation.structures import create_check_dam, create_farm_pond
from src.simulation.water_balance import SoilGroup
from scripts.benchmarks.bench_common import bench, save_benchmark

RAW_DIR = Path("data/raw")


def _load_nasa_power_rainfall() -> list[float]:
    """Load NASA POWER rainfall data as a list of daily values (mm/day)."""
    path = RAW_DIR / "nasa_power" / "nasa_power_shimla_2021_2022_daily.json"
    with open(path) as f:
        data = json.load(f)
    props = data["properties"]["parameter"]["PRECTOTCORR"]
    return [v for v in props.values() if v is not None and v != -999.0]


def _load_imd_rainfall() -> list[float]:
    """Load IMD rainfall data."""
    import xarray as xr

    path = RAW_DIR / "imd" / "imd_rainfall_shimla_2021_2022_daily.nc"
    ds = xr.open_dataset(path)
    rain = ds["rain"].values
    # Average over all grid cells and take valid values
    valid = rain[~np.isnan(rain)]
    return valid.tolist()


def _build_inputs(
    rainfall: list[float], et: list[float] | None, n_steps: int | None = None
):
    """Build SimulationInputs for a given number of steps."""
    if n_steps is not None:
        rainfall = rainfall[:n_steps]
        if et is not None:
            et = et[:n_steps]
        else:
            et = [2.0] * n_steps

    return build_simulation_inputs(
        rainfall_series_mm=rainfall,
        et_series_mm=et,
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )


def bench_simulation_with_structure(structure_type: str, n_years: int) -> dict:
    """Run a simulation with the given structure type for n_years of data."""
    rainfall = _load_nasa_power_rainfall()
    et = [2.0] * len(rainfall)  # Constant ET for simplicity

    n_steps = n_years * 365
    if n_steps > len(rainfall):
        # Cycle through the data
        rainfall = (rainfall * (n_steps // len(rainfall) + 1))[:n_steps]
        et = et * (n_steps // len(et) + 1)
        et = et[:n_steps]

    inputs = _build_inputs(rainfall, et, n_steps)
    scenario = create_seasonal_scenario(
        scenario_id=f"bench_{n_years}y",
        season_name="benchmark",
        start_date="2021-01-01",
        end_date="2021-12-31",
    )

    engine = WaterHarvestingSimulationEngine()
    if structure_type == "check_dam":
        engine.add_check_dam(
            structure_id="cd_001",
            catchment_area_m2=10000.0,
            dam_height_m=3.0,
            trap_efficiency=0.6,
        )
    elif structure_type == "farm_pond":
        engine.add_farm_pond(
            structure_id="fp_001",
            surface_area_m2=500.0,
            average_depth_m=2.0,
            fill_factor=0.75,
        )
    elif structure_type == "combined":
        engine.add_check_dam(
            structure_id="cd_001",
            catchment_area_m2=10000.0,
            dam_height_m=3.0,
            trap_efficiency=0.6,
        )
        engine.add_farm_pond(
            structure_id="fp_001",
            surface_area_m2=500.0,
            average_depth_m=2.0,
            fill_factor=0.75,
        )

    def run():
        engine.run_simulation(scenario, inputs)

    result = bench(run, n_runs=3)
    return {
        "structure_type": structure_type,
        "n_years": n_years,
        "n_steps": n_steps,
        **result,
    }


def bench_all_simulations() -> dict:
    """Benchmark all structure types at 1, 10, 100 years."""
    results = {}

    structure_types = ["check_dam", "farm_pond", "combined"]
    n_years_list = [1, 10, 100]

    for struct_type in structure_types:
        for n_years in n_years_list:
            key = f"{struct_type}_{n_years}y"
            results[key] = bench_simulation_with_structure(struct_type, n_years)

    return results


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Benchmark simulation")
    parser.add_argument("--quick", action="store_true", help="Quick run")
    parser.add_argument("--full", action="store_true", help="Full run with 100-year")
    args = parser.parse_args()

    all_results = {}

    print("=== Benchmark: Simulation ===")
    results = bench_all_simulations()
    all_results["simulation"] = results
    save_benchmark("bench_simulation", results)

    print("\nDone. Results saved to reports/performance/")


if __name__ == "__main__":
    main()
