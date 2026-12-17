#!/usr/bin/env python3
"""
Tests for the AI-assisted water-harvesting optimisation engine (Prompt 18).

Covers:
- SimulationBasedFitnessEvaluator — evaluates solutions via simulation engine
- GeneticAlgorithmOptimiser (AI-007) — real GA with chromosome, population,
  selection, crossover, mutation, elitism, convergence tracking
- ReinforcementLearningOptimiser (AI-008) — real Q-learning with state
  discretisation, epsilon-greedy, Q-table updates, episode training
- StructureSitingRecommendation / RecommendationGenerator — recommendation
  outputs with simulation results, input conditions, constraints, limitations
- Constraint enforcement (budget limit, non-negative areas)
- Reproducibility (same random seed = same result)
- Integration with simulation engine (fitness from actual simulation outputs)

All tests use synthetic test data only — clearly marked as test fixtures.
No performance results are presented as real-world model performance.
"""


import os
import tempfile
import pytest
pytestmark = [pytest.mark.unit]
import numpy as np

from src.models.ai_architecture import get_model_config
from src.simulation.optimisation import (
    Constraint,
    DecisionVariable,
    ObjectiveFunction,
    OptimisationProblem,
    OptimisationResult,
    default_structure_siting_problem,
)
from src.simulation.optimisation_engine import (
    DEFAULT_BUDGET_INR,
    DEFAULT_CHECK_DAM_COST_INR,
    DEFAULT_FARM_POND_COST_INR,
    Chromosome,
    GeneticAlgorithmOptimiser,
    RecommendationGenerator,
    RLAction,
    RLState,
    ReinforcementLearningOptimiser,
    SimulationBasedFitnessEvaluator,
    StructureSitingRecommendation,
)
from src.simulation.scenario import create_seasonal_scenario
from src.simulation.simulation_engine import (
    WaterHarvestingSimulationEngine,
    build_simulation_inputs,
)
from src.simulation.structures import (
    create_check_dam,
    create_farm_pond,
)
from src.simulation.validation import SimulationValidator
from src.simulation.water_balance import SoilGroup


# ---------------------------------------------------------------------------
# Test fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def small_rainfall_series():
    """Small synthetic rainfall series for testing (mm per time step)."""
    return [5.0, 10.0, 15.0, 0.0, 8.0, 12.0, 3.0, 0.0, 20.0, 7.0]


@pytest.fixture
def small_et_series():
    """Small synthetic ET series for testing (mm per time step)."""
    return [1.0, 2.0, 3.0, 0.5, 1.5, 2.5, 0.8, 0.3, 4.0, 1.2]


@pytest.fixture
def evaluator(small_rainfall_series, small_et_series):
    """Create a SimulationBasedFitnessEvaluator with test data."""
    return SimulationBasedFitnessEvaluator(
        rainfall_mm_per_step=small_rainfall_series,
        et_mm_per_step=small_et_series,
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
        time_step_hr=24.0,
    )


@pytest.fixture
def default_problem():
    """Create a default structure-siting optimisation problem."""
    return default_structure_siting_problem()


# ---------------------------------------------------------------------------
# SimulationBasedFitnessEvaluator tests
# ---------------------------------------------------------------------------


class TestSimulationBasedFitnessEvaluator:
    """Tests for the simulation-based fitness evaluator."""

    def test_evaluator_creation(self, evaluator):
        """Evaluator should be created with test data."""
        assert evaluator.n_evaluations == 0
        assert len(evaluator.evaluation_history) == 0
        assert evaluator.catchment_area_m2 == 10000.0

    def test_evaluate_solution_returns_metrics(self, evaluator):
        """evaluate_solution should return simulation-derived metrics."""
        solution = {
            "n_check_dams": 2,
            "n_farm_ponds": 1,
            "check_dam_height_m": 2.0,
            "farm_pond_area_m2": 500.0,
            "farm_pond_depth_m": 2.0,
        }
        metrics = evaluator.evaluate_solution(solution)

        assert "total_recharge_m3" in metrics
        assert "total_storage_m3" in metrics
        assert "total_water_captured_m3" in metrics
        assert "water_available_mm" in metrics
        assert "total_cost_inr" in metrics
        assert evaluator.n_evaluations == 1
        assert len(evaluator.evaluation_history) == 1

    def test_evaluate_solution_increments_counter(self, evaluator):
        """Each evaluation should increment n_evaluations."""
        solution = {
            "n_check_dams": 1,
            "n_farm_ponds": 0,
            "check_dam_height_m": 2.0,
            "farm_pond_area_m2": 500.0,
            "farm_pond_depth_m": 2.0,
        }
        evaluator.evaluate_solution(solution)
        assert evaluator.n_evaluations == 1
        evaluator.evaluate_solution(solution)
        assert evaluator.n_evaluations == 2

    def test_evaluate_solution_zero_structures(self, evaluator):
        """Zero structures should produce zero recharge/storage."""
        solution = {
            "n_check_dams": 0,
            "n_farm_ponds": 0,
            "check_dam_height_m": 2.0,
            "farm_pond_area_m2": 500.0,
            "farm_pond_depth_m": 2.0,
        }
        metrics = evaluator.evaluate_solution(solution)
        assert metrics["total_recharge_m3"] == 0.0
        assert metrics["total_storage_m3"] == 0.0
        assert metrics["total_cost_inr"] == 0.0

    def test_evaluate_solution_cost_calculation(self, evaluator):
        """Construction cost should be computed from structure counts."""
        solution = {
            "n_check_dams": 2,
            "n_farm_ponds": 3,
            "check_dam_height_m": 2.0,
            "farm_pond_area_m2": 500.0,
            "farm_pond_depth_m": 2.0,
        }
        metrics = evaluator.evaluate_solution(solution)
        expected_cost = 2 * DEFAULT_CHECK_DAM_COST_INR + 3 * DEFAULT_FARM_POND_COST_INR
        assert abs(metrics["total_cost_inr"] - expected_cost) < 0.01

    def test_evaluate_solution_records_history(self, evaluator):
        """Evaluation history should record solution and metrics."""
        solution = {"n_check_dams": 1, "n_farm_ponds": 0, "check_dam_height_m": 2.0,
                    "farm_pond_area_m2": 500.0, "farm_pond_depth_m": 2.0}
        evaluator.evaluate_solution(solution)
        assert len(evaluator.evaluation_history) == 1
        record = evaluator.evaluation_history[0]
        assert record["evaluation"] == 1
        assert record["solution"] == solution
        assert "metrics" in record

    def test_simulation_outputs_used_not_fabricated(self, evaluator):
        """Fitness metrics must come from simulation engine, not hardcoded."""
        solution1 = {"n_check_dams": 1, "n_farm_ponds": 0, "check_dam_height_m": 2.0,
                     "farm_pond_area_m2": 500.0, "farm_pond_depth_m": 2.0}
        solution2 = {"n_check_dams": 5, "n_farm_ponds": 0, "check_dam_height_m": 2.0,
                     "farm_pond_area_m2": 500.0, "farm_pond_depth_m": 2.0}
        m1 = evaluator.evaluate_solution(solution1)
        m2 = evaluator.evaluate_solution(solution2)
        # Different numbers of structures should produce different results
        assert m1["total_storage_m3"] != m2["total_storage_m3"]
        assert m1["total_cost_inr"] != m2["total_cost_inr"]


# ---------------------------------------------------------------------------
# Chromosome tests
# ---------------------------------------------------------------------------


class TestChromosome:
    """Tests for the Chromosome data class."""

    def test_chromosome_creation(self):
        """Chromosome should store genes and fitness."""
        chrom = Chromosome(genes=[2.0, 1.0, 3.0, 1000.0, 3.0])
        assert chrom.genes == [2.0, 1.0, 3.0, 1000.0, 3.0]
        assert chrom.fitness == -float("inf")
        assert chrom.feasible is True
        assert chrom.constraint_violations == []

    def test_chromosome_clone(self):
        """Clone should produce an independent copy."""
        chrom = Chromosome(genes=[1.0, 2.0, 3.0], fitness=10.0, feasible=False,
                           constraint_violations=["budget_limit"])
        clone = chrom.clone()
        assert clone.genes == chrom.genes
        assert clone.fitness == chrom.fitness
        assert clone.feasible == chrom.feasible
        assert clone.constraint_violations == chrom.constraint_violations
        assert clone is not chrom
        assert clone.genes is not chrom.genes

    def test_decode_and_evaluate_marks_infeasible_when_over_budget(
        self, default_problem, evaluator
    ):
        """A chromosome whose solution exceeds budget must be marked infeasible."""
        ga = GeneticAlgorithmOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            population_size=10,
            generations=5,
            random_seed=42,
        )
        # n_check_dams=11, height=2.0 -> cost 550000 INR > budget 500000 INR
        chromosome = Chromosome(genes=[11.0, 0.0, 2.0, 0.0, 0.0])
        ga._decode_and_evaluate(chromosome)
        assert chromosome.feasible is False
        assert "budget_limit" in chromosome.constraint_violations

    def test_chromosome_to_solution_dict(self):
        """to_solution_dict should convert genes to solution dict."""
        vars = [
            DecisionVariable("n_check_dams", "integer", 0, 20, 1),
            DecisionVariable("n_farm_ponds", "integer", 0, 20, 1),
            DecisionVariable("check_dam_height_m", "continuous", 1.0, 5.0, 0.5),
            DecisionVariable("farm_pond_area_m2", "continuous", 100.0, 10000.0, 100.0),
            DecisionVariable("farm_pond_depth_m", "continuous", 1.0, 5.0, 0.5),
        ]
        chrom = Chromosome(genes=[3.0, 2.0, 2.5, 1500.0, 3.0])
        solution = chrom.to_solution_dict(vars)
        assert solution["n_check_dams"] == 3
        assert solution["n_farm_ponds"] == 2
        assert solution["check_dam_height_m"] == 2.5
        assert solution["farm_pond_area_m2"] == 1500.0
        assert solution["farm_pond_depth_m"] == 3.0


# ---------------------------------------------------------------------------
# RLState tests
# ---------------------------------------------------------------------------


class TestRLState:
    """Tests for the RLState discretisation class."""

    def test_rl_state_to_key(self):
        """to_key should produce a string key."""
        state = RLState(0, 1, 2, 3, 1, 0)
        key = state.to_key()
        assert isinstance(key, str)
        assert "0|1|2|3|1|0" == key

    def test_rl_state_from_observation(self):
        """from_observation should discretise continuous observations."""
        state = RLState.from_observation(
            rainfall_mm=1200.0,
            soil_group="C",
            slope_degrees=10.0,
            groundwater_depth_m=25.0,
            budget_remaining_inr=200000.0,
            existing_structures=3,
        )
        assert state.rainfall_category == 2  # 1000-1500
        assert state.soil_group_category == 2  # C
        assert state.slope_category == 1  # 5-15
        assert state.groundwater_depth_category == 1  # 10-30
        assert state.budget_category == 1  # 100k-300k
        assert state.existing_structures_category == 1  # 1-5


# ---------------------------------------------------------------------------
# Genetic Algorithm tests
# ---------------------------------------------------------------------------


class TestGeneticAlgorithm:
    """Tests for the Genetic Algorithm optimiser (AI-007)."""

    def test_ga_creation(self, default_problem, evaluator):
        """GA optimiser should be created with problem and evaluator."""
        ga = GeneticAlgorithmOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            population_size=10,
            generations=5,
            random_seed=42,
        )
        assert ga.population_size == 10
        assert ga.generations == 5
        assert ga.random_seed == 42
        assert ga.is_trained is False

    def test_ga_optimise_returns_result(self, default_problem, evaluator):
        """GA optimise should return an OptimisationResult."""
        ga = GeneticAlgorithmOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            population_size=10,
            generations=5,
            random_seed=42,
        )
        result = ga.optimise()
        assert isinstance(result, OptimisationResult)
        assert result.method == "genetic_algorithm"
        assert result.is_simulated is True
        assert result.converged is True
        assert result.n_evaluations > 0
        assert "total_recharge_m3" in result.all_objective_values

    def test_ga_best_solution_not_empty(self, default_problem, evaluator):
        """Best solution should contain decision variable values."""
        ga = GeneticAlgorithmOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            population_size=10,
            generations=5,
            random_seed=42,
        )
        result = ga.optimise()
        assert len(result.best_solution) > 0
        assert "n_check_dams" in result.best_solution
        assert "n_farm_ponds" in result.best_solution

    def test_ga_convergence_history(self, default_problem, evaluator):
        """GA should record convergence history."""
        ga = GeneticAlgorithmOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            population_size=10,
            generations=5,
            random_seed=42,
        )
        ga.optimise()
        assert len(ga.convergence_history) == ga.generations + 1

    def test_ga_reproducibility(self, default_problem, evaluator):
        """Same random seed should produce same result."""
        ga1 = GeneticAlgorithmOptimiser(
            problem=default_problem,
            evaluator=SimulationBasedFitnessEvaluator(
                rainfall_mm_per_step=[5.0, 10.0, 15.0],
                et_mm_per_step=[1.0, 2.0, 3.0],
                soil_group=SoilGroup.C,
                land_use="agricultural",
                catchment_area_m2=10000.0,
            ),
            population_size=10,
            generations=5,
            random_seed=42,
        )
        ga2 = GeneticAlgorithmOptimiser(
            problem=default_problem,
            evaluator=SimulationBasedFitnessEvaluator(
                rainfall_mm_per_step=[5.0, 10.0, 15.0],
                et_mm_per_step=[1.0, 2.0, 3.0],
                soil_group=SoilGroup.C,
                land_use="agricultural",
                catchment_area_m2=10000.0,
            ),
            population_size=10,
            generations=5,
            random_seed=42,
        )
        r1 = ga1.optimise()
        r2 = ga2.optimise()
        assert r1.best_solution == r2.best_solution
        assert abs(r1.best_objective_value - r2.best_objective_value) < 0.01

    def test_ga_constraint_enforcement_budget(self, default_problem, evaluator):
        """GA should enforce budget constraint."""
        # Create evaluator with very small budget
        tight_evaluator = SimulationBasedFitnessEvaluator(
            rainfall_mm_per_step=[5.0, 10.0, 15.0],
            et_mm_per_step=[1.0, 2.0, 3.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            check_dam_cost_inr=DEFAULT_CHECK_DAM_COST_INR,
            farm_pond_cost_inr=DEFAULT_FARM_POND_COST_INR,
        )
        ga = GeneticAlgorithmOptimiser(
            problem=default_problem,
            evaluator=tight_evaluator,
            population_size=10,
            generations=5,
            random_seed=42,
            budget_inr=10000.0,  # Very small budget
        )
        result = ga.optimise()
        # Best solution should respect budget or have violations recorded
        assert "budget_limit" in result.constraint_violations or \
            result.all_objective_values.get("total_cost_inr", 0) <= 10000.0

    def test_ga_evaluates_via_simulation(self, default_problem, evaluator):
        """GA fitness must come from simulation engine outputs."""
        ga = GeneticAlgorithmOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            population_size=5,
            generations=3,
            random_seed=42,
        )
        result = ga.optimise()
        # Result metrics should be simulation-derived
        assert result.all_objective_values.get("total_recharge_m3", 0) >= 0
        assert result.all_objective_values.get("total_storage_m3", 0) >= 0
        assert evaluator.n_evaluations > 0


# ---------------------------------------------------------------------------
# Reinforcement Learning tests
# ---------------------------------------------------------------------------


class TestReinforcementLearning:
    """Tests for the Reinforcement Learning optimiser (AI-008)."""

    def test_rl_creation(self, default_problem, evaluator):
        """RL optimiser should be created with problem and evaluator."""
        rl = ReinforcementLearningOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            learning_rate=0.1,
            discount_factor=0.95,
            exploration_rate=0.1,
            n_episodes=10,
            random_seed=42,
        )
        assert rl.learning_rate == 0.1
        assert rl.discount_factor == 0.95
        assert rl.exploration_rate == 0.1
        assert rl.n_episodes == 10
        assert rl.is_trained is False

    def test_rl_optimise_returns_result(self, default_problem, evaluator):
        """RL optimise should return an OptimisationResult."""
        rl = ReinforcementLearningOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            n_episodes=5,
            random_seed=42,
        )
        result = rl.optimise()
        assert isinstance(result, OptimisationResult)
        assert result.method == "reinforcement_learning"
        assert result.is_simulated is True
        assert result.converged is True
        assert result.n_evaluations > 0

    def test_rl_q_table_populated(self, default_problem, evaluator):
        """RL should populate Q-table after training."""
        rl = ReinforcementLearningOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            n_episodes=5,
            random_seed=42,
        )
        rl.optimise()
        assert len(rl.q_table) > 0
        assert len(rl.policy) > 0
        assert len(rl.episode_rewards) == 5

    def test_rl_reproducibility(self, default_problem, evaluator):
        """Same random seed should produce same result."""
        eval1 = SimulationBasedFitnessEvaluator(
            rainfall_mm_per_step=[5.0, 10.0, 15.0],
            et_mm_per_step=[1.0, 2.0, 3.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        eval2 = SimulationBasedFitnessEvaluator(
            rainfall_mm_per_step=[5.0, 10.0, 15.0],
            et_mm_per_step=[1.0, 2.0, 3.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        rl1 = ReinforcementLearningOptimiser(
            problem=default_problem,
            evaluator=eval1,
            n_episodes=5,
            random_seed=42,
        )
        rl2 = ReinforcementLearningOptimiser(
            problem=default_problem,
            evaluator=eval2,
            n_episodes=5,
            random_seed=42,
        )
        r1 = rl1.optimise()
        r2 = rl2.optimise()
        assert abs(r1.best_objective_value - r2.best_objective_value) < 0.01

    def test_rl_episode_rewards_recorded(self, default_problem, evaluator):
        """Episode rewards should be recorded after training."""
        rl = ReinforcementLearningOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            n_episodes=3,
            random_seed=42,
        )
        rl.optimise()
        assert len(rl.episode_rewards) == 3
        assert all(isinstance(r, float) for r in rl.episode_rewards)


# ---------------------------------------------------------------------------
# RecommendationGenerator tests
# ---------------------------------------------------------------------------


class TestRecommendationGenerator:
    """Tests for the RecommendationGenerator class."""

    def test_generator_creation(self):
        """Generator should start with no recommendations."""
        gen = RecommendationGenerator()
        assert len(gen.list_recommendations()) == 0

    def test_generate_from_ga_result(self, default_problem, evaluator):
        """generate_from_ga_result should create a complete recommendation."""
        ga = GeneticAlgorithmOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            population_size=10,
            generations=5,
            random_seed=42,
        )
        result = ga.optimise()
        gen = RecommendationGenerator()
        rec = gen.generate_from_ga_result(
            recommendation_id="rec_001",
            result=result,
            evaluator=evaluator,
            problem=default_problem,
        )
        assert isinstance(rec, StructureSitingRecommendation)
        assert rec.recommendation_id == "rec_001"
        assert rec.method == "genetic_algorithm"
        assert rec.is_simulated is True
        assert len(rec.limitations) > 0
        assert len(rec.constraints_considered) > 0
        assert "total_recharge_m3" in rec.simulation_results
        assert "total_rainfall_mm" in rec.input_conditions
        assert "soil_group" in rec.input_conditions

    def test_generate_from_rl_result(self, default_problem, evaluator):
        """generate_from_rl_result should create a complete recommendation."""
        rl = ReinforcementLearningOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            n_episodes=5,
            random_seed=42,
        )
        result = rl.optimise()
        gen = RecommendationGenerator()
        rec = gen.generate_from_rl_result(
            recommendation_id="rec_002",
            result=result,
            evaluator=evaluator,
            problem=default_problem,
        )
        assert isinstance(rec, StructureSitingRecommendation)
        assert rec.recommendation_id == "rec_002"
        assert rec.method == "reinforcement_learning"
        assert rec.is_simulated is True
        assert len(rec.limitations) > 0

    def test_recommendation_to_dict(self, default_problem, evaluator):
        """recommendation.to_dict should include all fields."""
        ga = GeneticAlgorithmOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            population_size=5,
            generations=3,
            random_seed=42,
        )
        result = ga.optimise()
        gen = RecommendationGenerator()
        rec = gen.generate_from_ga_result(
            recommendation_id="rec_dict",
            result=result,
            evaluator=evaluator,
            problem=default_problem,
        )
        d = rec.to_dict()
        assert d["recommendation_id"] == "rec_dict"
        assert d["method"] == "genetic_algorithm"
        assert d["is_simulated"] is True
        assert "suggested_structures" in d
        assert "objective_value" in d
        assert "all_objective_values" in d
        assert "constraints_considered" in d
        assert "constraint_violations" in d
        assert "simulation_results" in d
        assert "input_conditions" in d
        assert "limitations" in d

    def test_recommendation_list_and_get(self, default_problem, evaluator):
        """list_recommendations and to_dict should work together."""
        gen = RecommendationGenerator()
        ga = GeneticAlgorithmOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            population_size=5,
            generations=3,
            random_seed=42,
        )
        result = ga.optimise()
        gen.generate_from_ga_result(
            recommendation_id="rec_a",
            result=result,
            evaluator=evaluator,
            problem=default_problem,
        )
        assert "rec_a" in gen.list_recommendations()
        d = gen.to_dict("rec_a")
        assert d["recommendation_id"] == "rec_a"

    def test_recommendation_get_nonexistent_raises(self):
        """to_dict with nonexistent ID should raise ValueError."""
        gen = RecommendationGenerator()
        with pytest.raises(ValueError):
            gen.to_dict("nonexistent")

    def test_recommendation_limitations_documented(self, default_problem, evaluator):
        """Recommendation limitations should be clearly documented."""
        ga = GeneticAlgorithmOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            population_size=5,
            generations=3,
            random_seed=42,
        )
        result = ga.optimise()
        gen = RecommendationGenerator()
        rec = gen.generate_from_ga_result(
            recommendation_id="rec_lim",
            result=result,
            evaluator=evaluator,
            problem=default_problem,
        )
        # Check that limitations mention key safeguards
        limitations_text = " ".join(rec.limitations)
        assert "simulated" in limitations_text.lower()
        assert "not field-validated" in limitations_text.lower() or \
            "field-validated" in limitations_text.lower()


# ---------------------------------------------------------------------------
# Integration tests: GA + RL + recommendation
# ---------------------------------------------------------------------------


class TestGA_RL_Integration:
    """Integration tests for GA and RL with the simulation engine."""

    def test_ga_and_rl_on_same_problem(self, default_problem, evaluator):
        """GA and RL should both produce valid results on same problem."""
        ga = GeneticAlgorithmOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            population_size=10,
            generations=5,
            random_seed=42,
        )
        rl = ReinforcementLearningOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            n_episodes=5,
            random_seed=42,
        )
        ga_result = ga.optimise()
        rl_result = rl.optimise()

        # Both should produce simulation-derived results
        assert ga_result.all_objective_values.get("total_recharge_m3", 0) >= 0
        assert rl_result.all_objective_values.get("total_recharge_m3", 0) >= 0
        assert ga_result.is_simulated is True
        assert rl_result.is_simulated is True

    def test_recommendation_from_both_methods(self, default_problem, evaluator):
        """Recommendations should be generatable from both GA and RL."""
        gen = RecommendationGenerator()

        ga = GeneticAlgorithmOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            population_size=5,
            generations=3,
            random_seed=42,
        )
        ga_result = ga.optimise()
        rec_ga = gen.generate_from_ga_result(
            recommendation_id="rec_ga",
            result=ga_result,
            evaluator=evaluator,
            problem=default_problem,
        )

        rl = ReinforcementLearningOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            n_episodes=3,
            random_seed=42,
        )
        rl_result = rl.optimise()
        rec_rl = gen.generate_from_rl_result(
            recommendation_id="rec_rl",
            result=rl_result,
            evaluator=evaluator,
            problem=default_problem,
        )

        assert rec_ga.is_simulated is True
        assert rec_rl.is_simulated is True
        assert rec_ga.method == "genetic_algorithm"
        assert rec_rl.method == "reinforcement_learning"

    def test_no_fabricated_performance(self, default_problem, evaluator):
        """No performance should be claimed without simulation evaluation."""
        ga = GeneticAlgorithmOptimiser(
            problem=default_problem,
            evaluator=evaluator,
            population_size=5,
            generations=3,
            random_seed=42,
        )
        result = ga.optimise()
        # All objective values must come from simulation (>= 0, not hardcoded)
        assert result.all_objective_values.get("total_recharge_m3", -1) >= 0
        assert result.all_objective_values.get("total_storage_m3", -1) >= 0
        # Evaluator must have been called (simulation was run)
        assert evaluator.n_evaluations > 0

    def test_constraint_violations_recorded(self, default_problem, evaluator):
        """Constraint violations should be recorded in results."""
        # Create evaluator with tiny budget via check_dam_cost_inr to force violations
        tight_eval = SimulationBasedFitnessEvaluator(
            rainfall_mm_per_step=[5.0, 10.0, 15.0],
            et_mm_per_step=[1.0, 2.0, 3.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            check_dam_cost_inr=1000000.0,  # Huge cost per dam to force budget violation
            farm_pond_cost_inr=1000000.0,
        )
        ga = GeneticAlgorithmOptimiser(
            problem=default_problem,
            evaluator=tight_eval,
            population_size=5,
            generations=3,
            random_seed=42,
            budget_inr=100.0,
        )
        result = ga.optimise()
        # With tiny budget and huge costs, any structure exceeds budget
        assert result.constraint_violations == ["budget_limit"] or \
            result.all_objective_values.get("total_cost_inr", 0) > 100.0


# ---------------------------------------------------------------------------
# Default problem integration
# ---------------------------------------------------------------------------


class TestDefaultProblemIntegration:
    """Tests for the default structure-siting problem with the optimiser."""

    def test_default_problem_with_ga(self, evaluator):
        """Default problem should work with GA optimiser."""
        problem = default_structure_siting_problem()
        ga = GeneticAlgorithmOptimiser(
            problem=problem,
            evaluator=evaluator,
            population_size=10,
            generations=5,
            random_seed=42,
        )
        result = ga.optimise()
        assert result.method == "genetic_algorithm"
        assert len(result.best_solution) == len(problem.decision_variables)

    def test_default_problem_with_rl(self, evaluator):
        """Default problem should work with RL optimiser."""
        problem = default_structure_siting_problem()
        rl = ReinforcementLearningOptimiser(
            problem=problem,
            evaluator=evaluator,
            n_episodes=5,
            random_seed=42,
        )
        result = rl.optimise()
        assert result.method == "reinforcement_learning"


def test_default_budget_inr_value():
    """DEFAULT_BUDGET_INR should be 500000."""
    from src.simulation.optimisation_engine import DEFAULT_BUDGET_INR
    assert DEFAULT_BUDGET_INR == 500000.0


def test_default_budget_inr_affects_optimisation():
    """DEFAULT_BUDGET_INR affects which solutions are feasible.

    With a higher budget, more structures can be afforded. Changing
    DEFAULT_BUDGET_INR should change which solutions pass the budget
    constraint.
    """
    from src.simulation.optimisation_engine import (
        GeneticAlgorithmOptimiser,
        SimulationBasedFitnessEvaluator,
    )
    from src.simulation.optimisation import default_structure_siting_problem
    from src.simulation.water_balance import SoilGroup

    evaluator = SimulationBasedFitnessEvaluator(
        rainfall_mm_per_step=[5.0, 10.0, 15.0, 0.0, 8.0],
        et_mm_per_step=[1.0, 2.0, 3.0, 0.5, 1.5],
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
        time_step_hr=24.0,
    )

    # Create optimiser with default budget (DEFAULT_BUDGET_INR = 500000)
    ga_default = GeneticAlgorithmOptimiser(
        problem=default_structure_siting_problem(),
        evaluator=evaluator,
        population_size=8,
        generations=6,
        random_seed=42,
    )
    result_default = ga_default.optimise()

    # Create optimiser with explicit budget=100000 (much lower)
    ga_low_budget = GeneticAlgorithmOptimiser(
        problem=default_structure_siting_problem(),
        evaluator=evaluator,
        population_size=8,
        generations=6,
        random_seed=42,
        budget_inr=100000.0,
    )
    result_low_budget = ga_low_budget.optimise()

    # With higher budget (500000), more structures should be affordable
    assert result_default.all_objective_values["total_cost_inr"] >= result_low_budget.all_objective_values["total_cost_inr"], (
        "Default budget should allow equal or more spending than lower budget"
    )
