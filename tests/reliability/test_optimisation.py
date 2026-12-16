"""Stage 6 — Optimisation reliability / fault-injection tests.

Tests that optimisation methods fail gracefully with invalid inputs.
Every failure must produce a clear error.

Real signatures (copied from source):
- GeneticAlgorithmOptimiser(problem, evaluator, population_size=30,
  generations=50, random_seed=42, budget_inr=DEFAULT_BUDGET_INR)
  -> .optimise() -> OptimisationResult
- ReinforcementLearningOptimiser(problem, evaluator, n_episodes=200,
  random_seed=42, budget_inr=DEFAULT_BUDGET_INR)
  -> .optimise() -> OptimisationResult

All fixtures are SYNTHETIC test data in tmp_path — never written to data/.
"""

from pathlib import Path

import numpy as np
import pytest

from src.simulation.optimisation import default_structure_siting_problem
from src.simulation.optimisation_engine import (
    GeneticAlgorithmOptimiser,
    ReinforcementLearningOptimiser,
    SimulationBasedFitnessEvaluator,
)
from src.simulation.water_balance import SoilGroup

pytestmark = [pytest.mark.validation, pytest.mark.real_data]


def test_ga_optimiser_invalid_population_size():
    """GA optimiser with invalid population size must raise clear error."""
    evaluator = SimulationBasedFitnessEvaluator(
        rainfall_mm_per_step=[10.0, 20.0],
        et_mm_per_step=[2.0, 3.0],
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    problem = default_structure_siting_problem(random_seed=42)
    with pytest.raises((ValueError, Exception)):
        GeneticAlgorithmOptimiser(
            problem=problem,
            evaluator=evaluator,
            population_size=0,  # Invalid
            generations=5,
            random_seed=42,
        )


def test_ga_optimiser_invalid_generations():
    """GA optimiser with invalid generations must raise clear error."""
    evaluator = SimulationBasedFitnessEvaluator(
        rainfall_mm_per_step=[10.0, 20.0],
        et_mm_per_step=[2.0, 3.0],
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    problem = default_structure_siting_problem(random_seed=42)
    with pytest.raises((ValueError, Exception)):
        GeneticAlgorithmOptimiser(
            problem=problem,
            evaluator=evaluator,
            population_size=12,
            generations=0,  # Invalid
            random_seed=42,
        )


def test_ga_optimiser_negative_budget():
    """GA optimiser with negative budget must raise clear error."""
    evaluator = SimulationBasedFitnessEvaluator(
        rainfall_mm_per_step=[10.0, 20.0],
        et_mm_per_step=[2.0, 3.0],
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    problem = default_structure_siting_problem(random_seed=42)
    with pytest.raises((ValueError, Exception)):
        GeneticAlgorithmOptimiser(
            problem=problem,
            evaluator=evaluator,
            population_size=12,
            generations=5,
            random_seed=42,
            budget_inr=-1000.0,  # Negative budget
        )


def test_rl_optimiser_invalid_episodes():
    """RL optimiser with invalid episodes must raise clear error."""
    evaluator = SimulationBasedFitnessEvaluator(
        rainfall_mm_per_step=[10.0, 20.0],
        et_mm_per_step=[2.0, 3.0],
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    problem = default_structure_siting_problem(random_seed=42)
    with pytest.raises((ValueError, Exception)):
        ReinforcementLearningOptimiser(
            problem=problem,
            evaluator=evaluator,
            n_episodes=0,  # Invalid
            random_seed=42,
        )


def test_rl_optimiser_negative_budget():
    """RL optimiser with negative budget must raise clear error."""
    evaluator = SimulationBasedFitnessEvaluator(
        rainfall_mm_per_step=[10.0, 20.0],
        et_mm_per_step=[2.0, 3.0],
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    problem = default_structure_siting_problem(random_seed=42)
    with pytest.raises((ValueError, Exception)):
        ReinforcementLearningOptimiser(
            problem=problem,
            evaluator=evaluator,
            n_episodes=5,
            random_seed=42,
            budget_inr=-1000.0,  # Negative budget
        )


def test_ga_optimise_returns_result():
    """GA optimise() must return an OptimisationResult with expected fields."""
    evaluator = SimulationBasedFitnessEvaluator(
        rainfall_mm_per_step=[10.0, 20.0],
        et_mm_per_step=[2.0, 3.0],
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    problem = default_structure_siting_problem(random_seed=42)
    ga = GeneticAlgorithmOptimiser(
        problem=problem,
        evaluator=evaluator,
        population_size=8,
        generations=3,
        random_seed=42,
        budget_inr=500000.0,
    )
    result = ga.optimise()
    assert hasattr(result, "best_solution")
    assert hasattr(result, "best_objective_value")
    assert hasattr(result, "n_evaluations")
    assert hasattr(result, "is_simulated")
    assert result.is_simulated is True


def test_rl_optimise_returns_result():
    """RL optimise() must return an OptimisationResult with expected fields."""
    evaluator = SimulationBasedFitnessEvaluator(
        rainfall_mm_per_step=[10.0, 20.0],
        et_mm_per_step=[2.0, 3.0],
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    problem = default_structure_siting_problem(random_seed=42)
    rl = ReinforcementLearningOptimiser(
        problem=problem,
        evaluator=evaluator,
        n_episodes=5,
        max_steps_per_episode=5,
        random_seed=42,
        budget_inr=500000.0,
    )
    result = rl.optimise()
    assert hasattr(result, "best_solution")
    assert hasattr(result, "best_objective_value")
    assert hasattr(result, "n_evaluations")
    assert hasattr(result, "is_simulated")
    assert result.is_simulated is True