#!/usr/bin/env python3
"""
Benchmark: Report generation (Prompt 30, Step 3).

Measures:
- ReportGenerator.generate_report() with simulation output
- ReportGenerator.save_report() to JSON
- Report generation with different numbers of sections

Usage:
    python scripts/benchmarks/bench_reports.py [--quick|--full]

Outputs:
    reports/performance/bench_reports_<iso>.json
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from src.reporting.report_generator import ReportGenerator, generate_report
from src.simulation.scenario import create_seasonal_scenario
from src.simulation.simulation_engine import (
    WaterHarvestingSimulationEngine,
    build_simulation_inputs,
    SimulationOutput,
)
from src.simulation.water_balance import SoilGroup
from scripts.benchmarks.bench_common import bench, save_benchmark


def _make_simulation_output() -> SimulationOutput:
    """Create a SimulationOutput for report generation testing."""
    engine = WaterHarvestingSimulationEngine()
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
    scenario = create_seasonal_scenario(
        scenario_id="bench_sim",
        season_name="monsoon",
        start_date="2021-01-01",
        end_date="2021-12-31",
    )
    inputs = build_simulation_inputs(
        rainfall_series_mm=[10.0, 20.0, 15.0, 0.0, 25.0, 8.0, 12.0] * 52,
        et_series_mm=[2.0, 3.0, 2.0, 1.0, 5.0, 1.5, 2.5] * 52,
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    return engine.run_simulation(scenario, inputs)


def bench_report_generation() -> dict:
    """Benchmark report generation with a simulation output."""
    sim_output = _make_simulation_output()

    def run():
        return generate_report(
            report_id="bench_rep",
            report_title="Benchmark Report",
            simulation_output=sim_output,
        )

    result = bench(run, n_runs=10)
    return {
        "report_generation_s": result,
        "n_sections": 11,
    }


def bench_report_save() -> dict:
    """Benchmark saving a report to JSON file."""
    rep = generate_report(
        report_id="bench_rep_save",
        report_title="Benchmark Report Save",
        simulation_output=_make_simulation_output(),
    )

    def run():
        return ReportGenerator().save_report(rep, filename="bench_report_save.json")

    result = bench(run, n_runs=10)
    return {
        "report_save_s": result,
    }


def bench_report_scaling() -> dict:
    """Benchmark report generation with different numbers of sections."""
    sim_output = _make_simulation_output()

    results = {}
    # generate_report always produces 11 sections; test with different
    # numbers of structure results / time steps to vary output size
    for n_structures in [1, 2, 4]:
        engine = WaterHarvestingSimulationEngine()
        for i in range(n_structures):
            engine.add_check_dam(
                structure_id=f"cd_{i}",
                catchment_area_m2=10000.0,
                dam_height_m=3.0,
            )
        scenario = create_seasonal_scenario(
            scenario_id="bench_scale",
            season_name="monsoon",
            start_date="2021-01-01",
            end_date="2021-12-31",
        )
        inputs = build_simulation_inputs(
            rainfall_series_mm=[10.0, 20.0, 15.0, 0.0, 25.0, 8.0, 12.0] * 52,
            et_series_mm=[2.0, 3.0, 2.0, 1.0, 5.0, 1.5, 2.5] * 52,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        sim_out = engine.run_simulation(scenario, inputs)

        def run():
            return generate_report(
                report_id="bench_scale",
                report_title="Scaling Benchmark",
                simulation_output=sim_out,
            )

        result = bench(run, n_runs=5)
        results[f"n_structures_{n_structures}_s"] = result

    return results


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Benchmark report generation")
    parser.add_argument("--quick", action="store_true", help="Quick run")
    parser.add_argument("--full", action="store_true", help="Full run with scaling")
    args = parser.parse_args()

    all_results = {}

    print("=== Benchmark: Report Generation ===")
    gen = bench_report_generation()
    all_results["report_generation"] = gen
    save_benchmark("bench_reports_generation", gen)

    print("=== Benchmark: Report Save ===")
    save_res = bench_report_save()
    all_results["report_save"] = save_res
    save_benchmark("bench_reports_save", save_res)

    if args.full:
        print("=== Benchmark: Report Scaling ===")
        scaling = bench_report_scaling()
        all_results["report_scaling"] = scaling
        save_benchmark("bench_reports_scaling", scaling)

    print("\nDone. Results saved to reports/performance/")


if __name__ == "__main__":
    main()
