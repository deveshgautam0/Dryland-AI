"""Stage 7 — Optimisation execution end-to-end tests.

Real signatures (copied from source):
- default_structure_siting_problem(problem_id="structure_siting_default",
  random_seed=42) -> OptimisationProblem
  (has .define_objective_function(), .define_constraints())
- SimulationBasedFitnessEvaluator(rainfall_mm_per_step, et_mm_per_step,
  soil_group, land_use, catchment_area_m2, ...)
- GeneticAlgorithmOptimiser(problem, evaluator, population_size=30,
  generations=50, crossover_rate=0.7, mutation_rate=0.1, elitism_count=2,
  random_seed=42, budget_inr=DEFAULT_BUDGET_INR)
  -> .optimise(objective_function=None, constraints=None) -> OptimisationResult
- ReinforcementLearningOptimiser(problem, evaluator, learning_rate=0.1,
  discount_factor=0.95, exploration_rate=0.1, n_episodes=200,
  max_steps_per_episode=20, budget_inr=DEFAULT_BUDGET_INR, random_seed=42)
  -> .optimise(n_episodes=None) -> OptimisationResult
- OptimisationResult: best_solution (dict), best_objective_value (float),
  constraint_violations (list[str]), n_evaluations (int), converged (bool),
  is_simulated (bool), is_feasible (property)

Test data is SYNTHETIC — proves code runs; NOT field-validated. Costs are
documented ASSUMED values (INR).
"""

import pytest

from src.simulation.optimisation import default_structure_siting_problem
from src.simulation.optimisation_engine import (
    GeneticAlgorithmOptimiser,
    ReinforcementLearningOptimiser,
    SimulationBasedFitnessEvaluator,
)
from src.simulation.water_balance import SoilGroup

pytestmark = pytest.mark.e2e

RAINFALL = [10.0, 20.0, 15.0, 0.0, 25.0, 8.0, 12.0]
ET = [2.0, 3.0, 2.0, 1.0, 5.0, 1.5, 2.5]


def _evaluator():
    return SimulationBasedFitnessEvaluator(
        rainfall_mm_per_step=RAINFALL,
        et_mm_per_step=ET,
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )


def _problem():
    return default_structure_siting_problem(
        problem_id="e2e_test", random_seed=42
    )


def test_genetic_algorithm_optimise_runs_within_budget():
    """GA optimisation runs with fixed seed; solution meets variable bounds."""
    problem = _problem()
    evaluator = _evaluator()
    ga = GeneticAlgorithmOptimiser(
        problem=problem,
        evaluator=evaluator,
        population_size=12,
        generations=5,
        random_seed=42,
        budget_inr=500000.0,
    )
    result = ga.optimise()
    assert result.is_simulated is True
    assert isinstance(result.best_solution, dict)
    assert "n_check_dams" in result.best_solution
    assert "n_farm_ponds" in result.best_solution
    assert 0 <= result.best_solution["n_check_dams"] <= 20
    assert 0 <= result.best_solution["n_farm_ponds"] <= 20
    assert isinstance(result.best_objective_value, float)
    assert result.n_evaluations > 0
    assert isinstance(result.constraint_violations, list)
    assert result.is_feasible is (len(result.constraint_violations) == 0)


def test_reinforcement_learning_optimise_runs_within_budget():
    """RL optimisation runs with fixed seed; returns bounded solution."""
    problem = _problem()
    evaluator = _evaluator()
    rl = ReinforcementLearningOptimiser(
        problem=problem,
        evaluator=evaluator,
        n_episodes=8,
        max_steps_per_episode=5,
        random_seed=42,
        budget_inr=500000.0,
    )
    result = rl.optimise()
    assert result.is_simulated is True
    assert isinstance(result.best_solution, dict)
    assert "n_check_dams" in result.best_solution
    assert "n_farm_ponds" in result.best_solution
    assert 0 <= result.best_solution["n_check_dams"] <= 20
    assert 0 <= result.best_solution["n_farm_ponds"] <= 20
    assert isinstance(result.best_objective_value, float)
    assert result.n_evaluations >= 0
    assert isinstance(result.constraint_violations, list)


def test_optimisation_result_is_simulated_flag():
    """Both optimisers mark results as simulated, not real."""
    problem = _problem()
    evaluator = _evaluator()
    for opt_cls, kwargs in [
        (GeneticAlgorithmOptimiser, dict(population_size=8, generations=3)),
        (ReinforcementLearningOptimiser, dict(n_episodes=5, max_steps_per_episode=3)),
    ]:
        opt = opt_cls(problem=problem, evaluator=evaluator, random_seed=42,
                      budget_inr=500000.0, **kwargs)
        if opt_cls is GeneticAlgorithmOptimiser:
            result = opt.optimise()
        else:
            result = opt.optimise()
        assert result.is_simulated is True
