#!/usr/bin/env python3
"""
Benchmark: Optimisation methods (Prompt 30, Step 3).

Measures:
- GeneticAlgorithmOptimiser: train + optimise
- ReinforcementLearningOptimiser: train + optimise

Uses SimulationBasedFitnessEvaluator with real rainfall/ET data from NASA POWER.

Usage:
    python scripts/benchmarks/bench_optimisation.py [--quick|--full]

Outputs:
    reports/performance/bench_optimisation_<iso>.json
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from src.simulation.optimisation import default_structure_siting_problem
from src.simulation.optimisation_engine import (
    GeneticAlgorithmOptimiser,
    ReinforcementLearningOptimiser,
    SimulationBasedFitnessEvaluator,
)
from src.simulation.water_balance import SoilGroup
from scripts.benchmarks.bench_common import bench, save_benchmark

RAW_DIR = Path("data/raw")


def _load_nasa_power_rainfall() -> list[float]:
    """Load NASA POWER rainfall data as a list of daily values (mm/day)."""
    import json

    path = RAW_DIR / "nasa_power" / "nasa_power_shimla_2021_2022_daily.json"
    with open(path) as f:
        data = json.load(f)
    props = data["properties"]["parameter"]["PRECTOTCORR"]
    return [v for v in props.values() if v is not None and v != -999.0]


def bench_genetic_algorithm(n_generations: int, pop_size: int) -> dict:
    """Benchmark GA optimisation."""
    rainfall = _load_nasa_power_rainfall()
    et = [2.0] * len(rainfall)

    evaluator = SimulationBasedFitnessEvaluator(
        rainfall_mm_per_step=rainfall,
        et_mm_per_step=et,
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    problem = default_structure_siting_problem(random_seed=42)
    ga = GeneticAlgorithmOptimiser(
        problem=problem,
        evaluator=evaluator,
        population_size=pop_size,
        generations=n_generations,
        random_seed=42,
        budget_inr=500000.0,
    )

    def run():
        ga.optimise()

    result = bench(run, n_runs=3)
    return {
        "method": "genetic_algorithm",
        "n_generations": n_generations,
        "population_size": pop_size,
        "n_evaluations": n_generations * pop_size,
        **result,
    }


def bench_reinforcement_learning(n_episodes: int, max_steps: int) -> dict:
    """Benchmark RL optimisation."""
    rainfall = _load_nasa_power_rainfall()
    et = [2.0] * len(rainfall)

    evaluator = SimulationBasedFitnessEvaluator(
        rainfall_mm_per_step=rainfall,
        et_mm_per_step=et,
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    problem = default_structure_siting_problem(random_seed=42)
    rl = ReinforcementLearningOptimiser(
        problem=problem,
        evaluator=evaluator,
        n_episodes=n_episodes,
        max_steps_per_episode=max_steps,
        random_seed=42,
        budget_inr=500000.0,
    )

    def run():
        rl.optimise()

    result = bench(run, n_runs=3)
    return {
        "method": "reinforcement_learning",
        "n_episodes": n_episodes,
        "max_steps_per_episode": max_steps,
        "n_evaluations": n_episodes * max_steps,
        **result,
    }


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Benchmark optimisation")
    parser.add_argument("--quick", action="store_true", help="Quick run")
    parser.add_argument("--full", action="store_true", help="Full run")
    args = parser.parse_args()

    all_results = {}

    print("=== Benchmark: Genetic Algorithm ===")
    ga_results = {}
    for n_gen, pop in [(5, 12), (10, 20), (20, 30)]:
        key = f"ga_gen{n_gen}_pop{pop}"
        ga_results[key] = bench_genetic_algorithm(n_gen, pop)
    all_results["genetic_algorithm"] = ga_results
    save_benchmark("bench_optimisation_ga", ga_results)

    print("=== Benchmark: Reinforcement Learning ===")
    rl_results = {}
    for n_ep, n_steps in [(5, 5), (10, 10), (20, 20)]:
        key = f"rl_ep{n_ep}_steps{n_steps}"
        rl_results[key] = bench_reinforcement_learning(n_ep, n_steps)
    all_results["reinforcement_learning"] = rl_results
    save_benchmark("bench_optimisation_rl", rl_results)

    if args.full:
        print("=== Benchmark: Optimisation Scaling ===")
        scaling = {}
        for n_gen in [10, 20, 50]:
            key = f"ga_gen{n_gen}_pop20"
            scaling[key] = bench_genetic_algorithm(n_gen, 20)
        for n_ep in [10, 20, 50]:
            key = f"rl_ep{n_ep}_steps10"
            scaling[key] = bench_reinforcement_learning(n_ep, 10)
        all_results["scaling"] = scaling
        save_benchmark("bench_optimisation_scaling", scaling)

    print("\nDone. Results saved to reports/performance/")


if __name__ == "__main__":
    main()
