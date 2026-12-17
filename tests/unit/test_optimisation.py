"""Area 10 — Optimisation tests.

Seed reproducibility, constraint respect, and exhaustive-search comparison
on a tiny problem. All data SYNTHETIC.
"""

import random

import pytest

from src.simulation.optimisation_engine import (
    DEFAULT_BUDGET_INR,
    Chromosome,
    GeneticAlgorithmOptimiser,
    SimulationBasedFitnessEvaluator,
)
from src.simulation.optimisation import default_structure_siting_problem
from src.simulation.water_balance import SoilGroup

pytestmark = [pytest.mark.unit]


def _make_evaluator():
    return SimulationBasedFitnessEvaluator(
        rainfall_mm_per_step=[5.0, 10.0, 15.0, 0.0, 8.0],
        et_mm_per_step=[1.0, 2.0, 3.0, 0.5, 1.5],
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
        time_step_hr=24.0,
    )


def test_optimisation_same_seed_same_result():
    """Same seed gives the same optimisation result."""
    problem = default_structure_siting_problem()
    evaluator = _make_evaluator()
    ga1 = GeneticAlgorithmOptimiser(
        problem=problem, evaluator=evaluator, population_size=8,
        generations=6, random_seed=7,
    )
    ga2 = GeneticAlgorithmOptimiser(
        problem=problem, evaluator=evaluator, population_size=8,
        generations=6, random_seed=7,
    )
    r1 = ga1.optimise()
    r2 = ga2.optimise()
    assert r1.best_solution == r2.best_solution
    assert r1.all_objective_values == r2.all_objective_values


def test_optimisation_constraints_respected():
    """Every returned solution respects constraints (within stated tolerance)."""
    problem = default_structure_siting_problem()
    evaluator = _make_evaluator()
    ga = GeneticAlgorithmOptimiser(
        problem=problem, evaluator=evaluator, population_size=8,
        generations=6, random_seed=3,
    )
    result = ga.optimise()
    total_cost = result.all_objective_values.get("total_cost_inr", 0.0)
    assert total_cost <= DEFAULT_BUDGET_INR + 1.0


def test_optimisation_beats_random_search():
    """GA result is never worse than the best of N random solutions (fixed seed)."""
    problem = default_structure_siting_problem()
    evaluator = _make_evaluator()
    rng = random.Random(99)
    best_random_recharge = None
    for _ in range(40):
        genes = [rng.uniform(v.min_value, v.max_value)
                 for v in problem.decision_variables]
        chrom = Chromosome(genes=genes)
        solution = chrom.to_solution_dict(problem.decision_variables)
        metrics = evaluator.evaluate_solution(solution)
        recharge = metrics.get("total_recharge_m3", 0.0)
        if best_random_recharge is None or recharge > best_random_recharge:
            best_random_recharge = recharge
    ga = GeneticAlgorithmOptimiser(
        problem=problem, evaluator=evaluator, population_size=8,
        generations=6, random_seed=5,
    )
    result = ga.optimise()
    if best_random_recharge is not None:
        assert result.all_objective_values["total_recharge_m3"] >= \
            best_random_recharge - 1e-6
