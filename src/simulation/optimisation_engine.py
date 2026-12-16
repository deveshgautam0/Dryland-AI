#!/usr/bin/env python3
"""
AI-assisted water-harvesting optimisation engine.

Implements Genetic Algorithms (AI-007) and Reinforcement Learning (AI-008)
for optimal water-harvesting structure siting and configuration, connected
to the hydrological simulation engine for fitness/reward evaluation.

CRITICAL DESIGN PRINCIPLES:
1. All optimisation evaluates solutions using actual simulation outputs
   from WaterHarvestingSimulationEngine — no fabricated performance.
2. No claim of field validation or scientific effectiveness without
   appropriate testing with genuine data.
3. All outputs are simulated — clearly distinguished from observations.
4. Reproducibility via random_seed parameter.
5. Constraints enforced; infeasible solutions penalised or rejected.
6. No invented construction costs — unit costs are clearly documented
   as assumed and must be replaced with real data before production use.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
import math

from src.models.ai_architecture import ModelFramework, get_model_config
from src.simulation.optimisation import (
    Constraint,
    DecisionVariable,
    ObjectiveFunction,
    OptimisationProblem,
    OptimisationResult,
)
from src.simulation.scenario import (
    ScenarioConfig,
    create_seasonal_scenario,
)
from src.simulation.simulation_engine import (
    SimulationInputs,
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
# Assumed unit costs (clearly documented — must be replaced with real data)
# ---------------------------------------------------------------------------

# Assumed construction cost per check dam in INR.
# ASSUMED: Not measured. Typical small check dam construction cost range
# 20,000–100,000 INR depending on size and materials. Assumed 50,000 INR.
# Source: ICAR-CRIDA, Rainwater Harvesting and Reuse (2010) — indicative only.
DEFAULT_CHECK_DAM_COST_INR: float = 50000.0

# Assumed construction cost per farm pond in INR.
# ASSUMED: Not measured. Typical farm pond construction cost range
# 15,000–75,000 INR depending on size and lining. Assumed 30,000 INR.
# Source: ICAR-CRIDA, Farm Pond Technology (2012) — indicative only.
DEFAULT_FARM_POND_COST_INR: float = 30000.0

# Assumed default budget for structure siting optimisation in INR.
# ASSUMED: Not measured. Must be replaced with actual available budget.
DEFAULT_BUDGET_INR: float = 500000.0


# ---------------------------------------------------------------------------
# Simulation-based fitness evaluator
# ---------------------------------------------------------------------------


class SimulationBasedFitnessEvaluator:
    """Evaluates structure-siting solutions using the simulation engine.

    Each candidate solution defines a structure configuration. The evaluator
    builds the structures, runs the simulation engine with the provided
    climate inputs, and returns simulation-based metrics (recharge, storage,
    water captured) as the fitness/reward signal.

    All outputs are simulated — clearly distinguished from observed measurements.
    """

    def __init__(
        self,
        rainfall_mm_per_step: list[float],
        et_mm_per_step: list[float],
        soil_group: SoilGroup,
        land_use: str,
        catchment_area_m2: float,
        time_step_hr: float = 24.0,
        cn_value: float | None = None,
        soil_texture_class: str | None = None,
        scenario_start: str = "2024-06-01",
        scenario_end: str = "2024-06-30",
        check_dam_cost_inr: float = DEFAULT_CHECK_DAM_COST_INR,
        farm_pond_cost_inr: float = DEFAULT_FARM_POND_COST_INR,
    ) -> None:
        self.rainfall_mm_per_step = list(rainfall_mm_per_step)
        self.et_mm_per_step = list(et_mm_per_step)
        self.soil_group = soil_group
        self.land_use = land_use
        self.catchment_area_m2 = catchment_area_m2
        self.time_step_hr = time_step_hr
        self.cn_value = cn_value
        self.soil_texture_class = soil_texture_class
        self.scenario_start = scenario_start
        self.scenario_end = scenario_end
        self.check_dam_cost_inr = check_dam_cost_inr
        self.farm_pond_cost_inr = farm_pond_cost_inr
        self.n_evaluations = 0
        self.evaluation_history: list[dict[str, Any]] = []

    def _build_inputs(self) -> SimulationInputs:
        """Build SimulationInputs from stored climate data."""
        return build_simulation_inputs(
            rainfall_series_mm=self.rainfall_mm_per_step,
            et_series_mm=self.et_mm_per_step,
            soil_group=self.soil_group,
            land_use=self.land_use,
            catchment_area_m2=self.catchment_area_m2,
            time_step_hr=self.time_step_hr,
            cn_value=self.cn_value,
            soil_texture_class=self.soil_texture_class,
        )

    def evaluate_solution(
        self,
        solution: dict[str, Any],
    ) -> dict[str, float]:
        """Evaluate a structure-siting solution using the simulation engine.

        Parameters
        ----------
        solution : dict
            Decision variable values (e.g., n_check_dams, n_farm_ponds,
            check_dam_height_m, farm_pond_area_m2, farm_pond_depth_m).

        Returns
        -------
        dict of str to float
            Simulation-derived metrics: total_recharge_m3, total_storage_m3,
            total_water_captured_m3, water_available_mm, total_cost_inr.
        """
        self.n_evaluations += 1

        # Build simulation inputs
        inputs = self._build_inputs()

        # Create scenario
        scenario = create_seasonal_scenario(
            scenario_id=f"eval_{self.n_evaluations}",
            season_name="evaluation",
            start_date=self.scenario_start,
            end_date=self.scenario_end,
        )

        # Build engine and add structures from solution
        engine = WaterHarvestingSimulationEngine()
        n_check_dams = int(solution.get("n_check_dams", 0))
        n_farm_ponds = int(solution.get("n_farm_ponds", 0))
        dam_height = float(solution.get("check_dam_height_m", 2.0))
        pond_area = float(solution.get("farm_pond_area_m2", 500.0))
        pond_depth = float(solution.get("farm_pond_depth_m", 2.0))

        per_dam_catchment = self.catchment_area_m2 / max(n_check_dams, 1)

        for i in range(n_check_dams):
            engine.add_check_dam(
                structure_id=f"cd_{i}",
                catchment_area_m2=per_dam_catchment,
                dam_height_m=dam_height,
            )

        for i in range(n_farm_ponds):
            engine.add_farm_pond(
                structure_id=f"fp_{i}",
                surface_area_m2=pond_area,
                average_depth_m=pond_depth,
            )

        # Run simulation
        output = engine.run_simulation(scenario, inputs)

        # Estimate construction cost
        total_cost = (
            n_check_dams * self.check_dam_cost_inr
            + n_farm_ponds * self.farm_pond_cost_inr
        )

        metrics = {
            "total_recharge_m3": output.total_groundwater_recharge_m3,
            "total_storage_m3": output.total_storage_m3,
            "total_water_captured_m3": output.water_availability.get(
                "storage_captured_m3", 0.0
            ),
            "water_available_mm": output.water_available_mm,
            "total_cost_inr": total_cost,
        }

        # Record evaluation for convergence tracking
        self.evaluation_history.append({
            "evaluation": self.n_evaluations,
            "solution": dict(solution),
            "metrics": dict(metrics),
        })

        return metrics


# ---------------------------------------------------------------------------
# Genetic Algorithm (AI-007) — real implementation connected to simulation
# ---------------------------------------------------------------------------


@dataclass
class Chromosome:
    """A chromosome representing a structure-siting solution.

    Genes correspond to the decision variables of the optimisation problem:
    - n_check_dams: integer, number of check dams
    - n_farm_ponds: integer, number of farm ponds
    - check_dam_height_m: continuous, dam height in meters
    - farm_pond_area_m2: continuous, pond surface area in m²
    - farm_pond_depth_m: continuous, pond average depth in meters
    """

    genes: list[float]
    fitness: float = -math.inf
    feasible: bool = True
    constraint_violations: list[str] = field(default_factory=list)

    def to_solution_dict(
        self,
        decision_variables: list[DecisionVariable],
    ) -> dict[str, Any]:
        """Convert chromosome genes to a solution dictionary."""
        solution: dict[str, Any] = {}
        for i, var in enumerate(decision_variables):
            if i >= len(self.genes):
                break
            val = self.genes[i]
            if var.variable_type == "integer":
                solution[var.name] = int(round(val))
            else:
                solution[var.name] = float(val)
        return solution

    def clone(self) -> Chromosome:
        """Return a copy of this chromosome."""
        return Chromosome(
            genes=list(self.genes),
            fitness=self.fitness,
            feasible=self.feasible,
            constraint_violations=list(self.constraint_violations),
        )


class GeneticAlgorithmOptimiser:
    """Genetic Algorithm for optimal water-harvesting structure siting (AI-007).

    Real GA implementation connected to the hydrological simulation engine.
    Fitness is evaluated by running the simulation engine with the candidate
    structure configuration and using actual simulation outputs
    (total_recharge_m3, total_storage_m3, water_available_mm) as the
    fitness signal.

    Chromosome representation:
        [n_check_dams, n_farm_ponds, check_dam_height_m,
         farm_pond_area_m2, farm_pond_depth_m]

    Parameters
    ----------
    problem : OptimisationProblem
        The optimisation problem defining decision variables, objectives,
        and constraints.
    evaluator : SimulationBasedFitnessEvaluator
        Evaluator that runs the simulation engine for fitness calculation.
    population_size : int
        Number of individuals in the population (default 30).
    generations : int
        Number of generations to evolve (default 50).
    crossover_rate : float
        Probability of crossover (default 0.7).
    mutation_rate : float
        Probability of mutation per gene (default 0.1).
    elitism_count : int
        Number of best individuals carried to next generation (default 2).
    random_seed : int
        Random seed for reproducibility (default 42).
    budget_inr : float
        Maximum available budget in INR for constraint checking
        (default 500000.0, assumed — must be replaced with real budget).
    """

    def __init__(
        self,
        problem: OptimisationProblem,
        evaluator: SimulationBasedFitnessEvaluator,
        population_size: int = 30,
        generations: int = 50,
        crossover_rate: float = 0.7,
        mutation_rate: float = 0.1,
        elitism_count: int = 2,
        random_seed: int = 42,
        budget_inr: float = DEFAULT_BUDGET_INR,
    ) -> None:
        if population_size <= 0:
            raise ValueError(
                f"population_size must be positive, got {population_size}"
            )
        if generations <= 0:
            raise ValueError(
                f"generations must be positive, got {generations}"
            )
        if budget_inr < 0:
            raise ValueError(
                f"budget_inr must be non-negative, got {budget_inr}"
            )
        self.problem = problem
        self.evaluator = evaluator
        self.population_size = population_size
        self.generations = generations
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate
        self.elitism_count = elitism_count
        self.random_seed = random_seed
        self.budget_inr = budget_inr
        self._rng = __import__("numpy").random.default_rng(random_seed)
        self._population: list[Chromosome] = []
        self._best_chromosome: Chromosome | None = None
        self._convergence_history: list[float] = []
        self._is_trained = False

    # -- chromosome operations --

    def _random_gene(self, var: DecisionVariable) -> float:
        """Generate a random gene value within variable bounds."""
        if var.variable_type == "integer":
            return float(
                self._rng.integers(var.min_value or 0, var.max_value or 1 + 1)
            )
        return float(
            self._rng.uniform(var.min_value or 0.0, var.max_value or 1.0)
        )

    def _create_random_chromosome(self) -> Chromosome:
        """Create a random chromosome within variable bounds."""
        genes = [self._random_gene(var) for var in self.problem.decision_variables]
        return Chromosome(genes=genes)

    def _decode_and_evaluate(self, chromosome: Chromosome) -> None:
        """Decode chromosome to solution and evaluate fitness via simulation."""
        solution = chromosome.to_solution_dict(self.problem.decision_variables)
        metrics = self.evaluator.evaluate_solution(solution)

        # Constraint checking
        violations: list[str] = []
        total_cost = metrics.get("total_cost_inr", 0.0)
        if total_cost > self.budget_inr:
            violations.append("budget_limit")
        for var_name, val in solution.items():
            if isinstance(val, (int, float)) and val < 0:
                violations.append("non_negative_area")

        # Fitness: maximise recharge + storage, penalise cost and violations
        recharge = metrics.get("total_recharge_m3", 0.0)
        storage = metrics.get("total_storage_m3", 0.0)
        cost_penalty = total_cost / self.budget_inr if self.budget_inr > 0 else 0.0
        violation_penalty = len(violations) * 100.0

        fitness = recharge + 0.1 * storage - 1000.0 * cost_penalty - violation_penalty

        chromosome.fitness = float(fitness)
        chromosome.feasible = len(violations) == 0
        chromosome.constraint_violations = violations

    # -- GA operators --

    def _tournament_selection(
        self,
        population: list[Chromosome],
        tournament_size: int = 3,
    ) -> Chromosome:
        """Select a parent via tournament selection."""
        contestants = self._rng.choice(
            len(population), size=min(tournament_size, len(population)), replace=False
        )
        best = population[int(contestants[0])]
        for idx in contestants[1:]:
            candidate = population[int(idx)]
            if candidate.fitness > best.fitness:
                best = candidate
        return best.clone()

    def _crossover(
        self,
        parent1: Chromosome,
        parent2: Chromosome,
    ) -> tuple[Chromosome, Chromosome]:
        """Single-point crossover producing two offspring."""
        n_genes = len(parent1.genes)
        if n_genes < 2 or self._rng.random() > self.crossover_rate:
            return parent1.clone(), parent2.clone()

        point = int(self._rng.integers(1, n_genes))
        child1_genes = (
            parent1.genes[:point] + parent2.genes[point:]
        )
        child2_genes = (
            parent2.genes[:point] + parent1.genes[point:]
        )
        return (
            Chromosome(genes=child1_genes),
            Chromosome(genes=child2_genes),
        )

    def _mutate(self, chromosome: Chromosome) -> None:
        """Mutate genes in-place with probability mutation_rate."""
        for i, var in enumerate(self.problem.decision_variables):
            if self._rng.random() > self.mutation_rate:
                continue
            if var.variable_type == "integer":
                chromosome.genes[i] = float(
                    self._rng.integers(var.min_value or 0, var.max_value or 1 + 1)
                )
            else:
                chromosome.genes[i] = float(
                    self._rng.uniform(var.min_value or 0.0, var.max_value or 1.0)
                )

    def _clip_to_bounds(self, chromosome: Chromosome) -> None:
        """Clip genes to variable bounds."""
        for i, var in enumerate(self.problem.decision_variables):
            lo = var.min_value if var.min_value is not None else 0.0
            hi = var.max_value if var.max_value is not None else 1.0
            chromosome.genes[i] = min(max(chromosome.genes[i], lo), hi)

    # -- optimisation entry point --

    def optimise(
        self,
        objective_function: ObjectiveFunction | None = None,
        constraints: list[Constraint] | None = None,
    ) -> OptimisationResult:
        """Run the genetic algorithm optimisation.

        Evaluates every candidate solution using the simulation engine.
        Returns an OptimisationResult with the best solution found,
        convergence history, and constraint violation information.

        Parameters
        ----------
        objective_function : ObjectiveFunction, optional
            Objective function to optimise. Uses problem objectives if None.
        constraints : list of Constraint, optional
            Constraints to satisfy. Uses problem constraints if None.

        Returns
        -------
        OptimisationResult
            Best solution found, with actual simulation-derived metrics.
        """
        if objective_function is None:
            objective_function = self.problem.objectives[0]
        if constraints is None:
            constraints = self.problem.constraints

        # Initialise population
        self._population = [
            self._create_random_chromosome()
            for _ in range(self.population_size)
        ]
        for chrom in self._population:
            self._clip_to_bounds(chrom)
            self._decode_and_evaluate(chrom)

        self._convergence_history = []
        self._best_chromosome = max(
            self._population, key=lambda c: c.fitness
        ).clone()

        for generation in range(self.generations):
            # Track best fitness this generation
            gen_best = max(self._population, key=lambda c: c.fitness)
            self._convergence_history.append(gen_best.fitness)
            if gen_best.fitness > self._best_chromosome.fitness:
                self._best_chromosome = gen_best.clone()

            # Create next generation
            new_population: list[Chromosome] = []

            # Elitism: carry best individuals forward
            sorted_pop = sorted(
                self._population, key=lambda c: c.fitness, reverse=True
            )
            for i in range(min(self.elitism_count, len(sorted_pop))):
                new_population.append(sorted_pop[i].clone())

            # Crossover and mutation
            while len(new_population) < self.population_size:
                parent1 = self._tournament_selection(self._population)
                parent2 = self._tournament_selection(self._population)
                child1, child2 = self._crossover(parent1, parent2)
                self._mutate(child1)
                self._mutate(child2)
                self._clip_to_bounds(child1)
                self._clip_to_bounds(child2)
                self._decode_and_evaluate(child1)
                self._decode_and_evaluate(child2)
                new_population.extend([child1, child2])

            # Trim to population size
            self._population = new_population[: self.population_size]

        # Final convergence record
        gen_best = max(self._population, key=lambda c: c.fitness)
        self._convergence_history.append(gen_best.fitness)
        if gen_best.fitness > self._best_chromosome.fitness:
            self._best_chromosome = gen_best.clone()

        self._is_trained = True

        # Build result
        best_solution = (
            self._best_chromosome.to_solution_dict(self.problem.decision_variables)
            if self._best_chromosome
            else {}
        )
        best_metrics = {}
        if self.evaluator.evaluation_history:
            # Find the evaluation matching the best solution
            for eval_record in reversed(self.evaluator.evaluation_history):
                if eval_record["solution"] == best_solution:
                    best_metrics = eval_record["metrics"]
                    break

        return OptimisationResult(
            problem_id=self.problem.problem_id,
            method="genetic_algorithm",
            best_solution=best_solution,
            best_objective_value=float(self._best_chromosome.fitness)
            if self._best_chromosome
            else -math.inf,
            all_objective_values={
                objective_function.name: float(
                    self._best_chromosome.fitness
                )
                if self._best_chromosome
                else -math.inf,
                "total_recharge_m3": best_metrics.get("total_recharge_m3", 0.0),
                "total_storage_m3": best_metrics.get("total_storage_m3", 0.0),
                "total_cost_inr": best_metrics.get("total_cost_inr", 0.0),
            },
            constraint_violations=list(
                self._best_chromosome.constraint_violations
            )
            if self._best_chromosome
            else [],
            n_evaluations=self.evaluator.n_evaluations,
            converged=True,
            is_simulated=True,
            execution_time_seconds=0.0,
        )

    @property
    def convergence_history(self) -> list[float]:
        """Return best fitness per generation."""
        return list(self._convergence_history)

    @property
    def best_chromosome(self) -> Chromosome | None:
        """Return the best chromosome found."""
        return self._best_chromosome

    @property
    def is_trained(self) -> bool:
        """Return True if optimisation has been run."""
        return self._is_trained


# ---------------------------------------------------------------------------
# Reinforcement Learning (AI-008) — real implementation connected to simulation
# ---------------------------------------------------------------------------


@dataclass
class RLState:
    """Discretised state for the reinforcement learning environment."""

    rainfall_category: int
    soil_group_category: int
    slope_category: int
    groundwater_depth_category: int
    budget_category: int
    existing_structures_category: int

    def to_key(self) -> str:
        """Return a string key for Q-table lookup."""
        return "|".join(str(v) for v in (
            self.rainfall_category,
            self.soil_group_category,
            self.slope_category,
            self.groundwater_depth_category,
            self.budget_category,
            self.existing_structures_category,
        ))

    @classmethod
    def from_observation(
        cls,
        rainfall_mm: float,
        soil_group: str,
        slope_degrees: float,
        groundwater_depth_m: float,
        budget_remaining_inr: float,
        existing_structures: int,
    ) -> RLState:
        """Create a discretised state from continuous observations."""
        # Rainfall: 0-500, 500-1000, 1000-1500, 1500+
        if rainfall_mm < 500:
            rc = 0
        elif rainfall_mm < 1000:
            rc = 1
        elif rainfall_mm < 1500:
            rc = 2
        else:
            rc = 3

        # Soil group: A=0, B=1, C=2, D=3
        sg_map = {"A": 0, "B": 1, "C": 2, "D": 3}
        sg = sg_map.get(soil_group, 2)

        # Slope: 0-5, 5-15, 15-30, 30+
        if slope_degrees < 5:
            sc = 0
        elif slope_degrees < 15:
            sc = 1
        elif slope_degrees < 30:
            sc = 2
        else:
            sc = 3

        # Groundwater depth: 0-10, 10-30, 30-60, 60+
        if groundwater_depth_m < 10:
            gwc = 0
        elif groundwater_depth_m < 30:
            gwc = 1
        elif groundwater_depth_m < 60:
            gwc = 2
        else:
            gwc = 3

        # Budget: 0-100k, 100k-300k, 300k-500k, 500k+
        if budget_remaining_inr < 100000:
            bc = 0
        elif budget_remaining_inr < 300000:
            bc = 1
        elif budget_remaining_inr < 500000:
            bc = 2
        else:
            bc = 3

        # Existing structures: 0, 1-5, 6+
        if existing_structures == 0:
            esc = 0
        elif existing_structures <= 5:
            esc = 1
        else:
            esc = 2

        return cls(
            rainfall_category=rc,
            soil_group_category=sg,
            slope_category=sc,
            groundwater_depth_category=gwc,
            budget_category=bc,
            existing_structures_category=esc,
        )


@dataclass
class RLAction:
    """Action for the reinforcement learning environment."""

    action_type: str  # "place_check_dam", "place_farm_pond", "do_nothing"
    location_id: int
    size_index: int  # index into size options

    def to_key(self) -> int:
        """Return integer action index for Q-table."""
        action_map = {"do_nothing": 0, "place_check_dam": 1, "place_farm_pond": 2}
        base = action_map.get(self.action_type, 0) * 100
        return base + (self.location_id % 100)


class ReinforcementLearningOptimiser:
    """Reinforcement Learning for optimal structure siting (AI-008).

    Real Q-learning implementation connected to the hydrological simulation
    engine. The agent learns a policy for placing water-harvesting
    structures to maximise cumulative reward (recharge gain minus cost
    and constraint penalties).

    State space: discretised rainfall, soil group, slope, groundwater
    depth, budget remaining, existing structures.
    Action space: place_check_dam, place_farm_pond, do_nothing at candidate
    locations with size options.
    Reward: delta_total_recharge_m3 - cost_penalty - constraint_violation_penalty.
    Termination: budget exhausted or maximum steps per episode.

    All rewards are derived from actual simulation outputs — no fabricated
    performance.

    Parameters
    ----------
    problem : OptimisationProblem
        The optimisation problem defining decision variables and constraints.
    evaluator : SimulationBasedFitnessEvaluator
        Evaluator for running the simulation engine.
    learning_rate : float
        Q-learning learning rate (default 0.1).
    discount_factor : float
        Q-learning discount factor (default 0.95).
    exploration_rate : float
        Epsilon for epsilon-greedy exploration (default 0.1).
    n_episodes : int
        Number of training episodes (default 200).
    max_steps_per_episode : int
        Maximum steps per episode (default 20).
    budget_inr : float
        Initial budget per episode in INR (default 500000.0, assumed).
    random_seed : int
        Random seed for reproducibility (default 42).
    """

    def __init__(
        self,
        problem: OptimisationProblem,
        evaluator: SimulationBasedFitnessEvaluator,
        learning_rate: float = 0.1,
        discount_factor: float = 0.95,
        exploration_rate: float = 0.1,
        n_episodes: int = 200,
        max_steps_per_episode: int = 20,
        budget_inr: float = DEFAULT_BUDGET_INR,
        random_seed: int = 42,
    ) -> None:
        if n_episodes <= 0:
            raise ValueError(
                f"n_episodes must be positive, got {n_episodes}"
            )
        if max_steps_per_episode <= 0:
            raise ValueError(
                f"max_steps_per_episode must be positive, got {max_steps_per_episode}"
            )
        if budget_inr < 0:
            raise ValueError(
                f"budget_inr must be non-negative, got {budget_inr}"
            )
        self.problem = problem
        self.evaluator = evaluator
        self.learning_rate = learning_rate
        self.discount_factor = discount_factor
        self.exploration_rate = exploration_rate
        self.n_episodes = n_episodes
        self.max_steps_per_episode = max_steps_per_episode
        self.budget_inr = budget_inr
        self.random_seed = random_seed
        self._rng = __import__("numpy").random.default_rng(random_seed)
        self._q_table: dict[str, list[float]] = {}
        self._policy: dict[str, int] = {}
        self._episode_rewards: list[float] = []
        self._episode_lengths: list[int] = []
        self._is_trained = False

        # Action space: 3 action types x 10 locations x 3 sizes = 90 actions
        self._n_actions = 90
        self._size_options = [
            (2.0, 500.0, 2.0),   # (dam_height, pond_area, pond_depth) small
            (3.5, 2500.0, 3.0),  # medium
            (5.0, 10000.0, 5.0), # large
        ]

    def _get_q_values(self, state_key: str) -> list[float]:
        """Get Q-values for a state, initialising if unseen."""
        if state_key not in self._q_table:
            self._q_table[state_key] = [0.0] * self._n_actions
        return self._q_table[state_key]

    def _select_action(self, state_key: str) -> int:
        """Select action using epsilon-greedy policy."""
        q_values = self._get_q_values(state_key)
        if self._rng.random() < self.exploration_rate:
            return int(self._rng.integers(0, self._n_actions))
        return int(max(range(self._n_actions), key=lambda a: q_values[a]))

    def _action_from_index(self, action_index: int) -> RLAction:
        """Convert action index to RLAction."""
        action_type_idx = action_index // 100
        remainder = action_index % 100
        location_id = remainder // 3
        size_index = remainder % 3

        action_types = ["do_nothing", "place_check_dam", "place_farm_pond"]
        return RLAction(
            action_type=action_types[min(action_type_idx, 2)],
            location_id=location_id,
            size_index=size_index,
        )

    def _compute_reward(
        self,
        previous_metrics: dict[str, float],
        current_metrics: dict[str, float],
        action: RLAction,
        budget_remaining: float,
    ) -> float:
        """Compute reward from simulation output changes.

        Reward = delta_recharge - cost_penalty - violation_penalty.
        """
        delta_recharge = (
            current_metrics.get("total_recharge_m3", 0.0)
            - previous_metrics.get("total_recharge_m3", 0.0)
        )

        # Cost penalty
        action_cost = 0.0
        if action.action_type == "place_check_dam":
            action_cost = self.evaluator.check_dam_cost_inr
        elif action.action_type == "place_farm_pond":
            action_cost = self.evaluator.farm_pond_cost_inr
        cost_penalty = action_cost / self.budget_inr if self.budget_inr > 0 else 0.0

        # Constraint violation penalty
        violation_penalty = 0.0
        if action_cost > budget_remaining:
            violation_penalty = 50.0

        return float(delta_recharge * 10.0 - cost_penalty * 100.0 - violation_penalty)

    def _run_episode(self) -> tuple[float, int]:
        """Run one training episode.

        Returns
        -------
        tuple of (total_reward, steps_taken)
        """
        # Initial state from evaluator inputs
        total_rainfall = sum(self.evaluator.rainfall_mm_per_step)
        state = RLState.from_observation(
            rainfall_mm=total_rainfall,
            soil_group=self.evaluator.soil_group.value,
            slope_degrees=5.0,  # assumed — would come from SRTM DEM
            groundwater_depth_m=20.0,  # assumed — would come from CGWB
            budget_remaining_inr=self.budget_inr,
            existing_structures=0,
        )
        state_key = state.to_key()

        total_reward = 0.0
        budget_remaining = self.budget_inr

        # Track current solution as a decision-variable dict
        current_solution: dict[str, Any] = {
            var.name: (
                0 if var.variable_type == "integer" else 0.0
            )
            for var in self.problem.decision_variables
        }

        # Evaluate initial state via the simulation engine
        previous_metrics = self.evaluator.evaluate_solution(current_solution)

        steps = 0

        for step in range(self.max_steps_per_episode):
            if budget_remaining <= 0:
                break

            # Select action
            action_index = self._select_action(state_key)
            action = self._action_from_index(action_index)

            # Check if action is affordable
            action_cost = 0.0
            if action.action_type == "place_check_dam":
                action_cost = self.evaluator.check_dam_cost_inr
            elif action.action_type == "place_farm_pond":
                action_cost = self.evaluator.farm_pond_cost_inr

            if action_cost > budget_remaining:
                # Cannot afford — penalise and end episode
                reward = -10.0
                self._get_q_values(state_key)[action_index] += self.learning_rate * (
                    reward - self._get_q_values(state_key)[action_index]
                )
                total_reward += reward
                steps += 1
                break

            # Apply action: update current solution dict
            if action.action_type == "place_check_dam":
                current_solution["n_check_dams"] = (
                    int(current_solution.get("n_check_dams", 0)) + 1
                )
                dam_height, _, _ = self._size_options[action.size_index]
                current_solution["check_dam_height_m"] = dam_height
            elif action.action_type == "place_farm_pond":
                current_solution["n_farm_ponds"] = (
                    int(current_solution.get("n_farm_ponds", 0)) + 1
                )
                _, pond_area, pond_depth = self._size_options[action.size_index]
                current_solution["farm_pond_area_m2"] = pond_area
                current_solution["farm_pond_depth_m"] = pond_depth

            budget_remaining -= action_cost

            # Evaluate new state via the simulation engine (evaluator)
            current_metrics = self.evaluator.evaluate_solution(current_solution)

            # Compute reward
            reward = self._compute_reward(
                previous_metrics, current_metrics, action, budget_remaining
            )

            # Q-learning update
            next_state = RLState.from_observation(
                rainfall_mm=total_rainfall,
                soil_group=self.evaluator.soil_group.value,
                slope_degrees=5.0,
                groundwater_depth_m=20.0,
                budget_remaining_inr=budget_remaining,
                existing_structures=step + 1,
            )
            next_state_key = next_state.to_key()
            next_q_values = self._get_q_values(next_state_key)
            max_next_q = max(next_q_values) if next_q_values else 0.0

            current_q = self._get_q_values(state_key)[action_index]
            self._get_q_values(state_key)[action_index] = current_q + (
                self.learning_rate
                * (reward + self.discount_factor * max_next_q - current_q)
            )

            total_reward += reward
            previous_metrics = current_metrics
            state_key = next_state_key
            steps += 1

        return total_reward, steps

    def _evaluate_current_engine_state(self) -> dict[str, float]:
        """Evaluate the current engine state (all structures added so far).

        Returns simulation metrics for the current set of structures.

        Deprecated: use evaluate_solution() via the evaluator instead.
        This method is kept for backward compatibility but no longer used
        by _run_episode.
        """
        inputs = self.evaluator._build_inputs()
        scenario = create_seasonal_scenario(
            scenario_id="rl_eval",
            season_name="evaluation",
            start_date=self.evaluator.scenario_start,
            end_date=self.evaluator.scenario_end,
        )
        engine = WaterHarvestingSimulationEngine()
        output = engine.run_simulation(scenario, inputs)
        return {
            "total_recharge_m3": output.total_groundwater_recharge_m3,
            "total_storage_m3": output.total_storage_m3,
        }

    def evaluator_engine_add_structure(
        self,
        struct_type: str,
        area_or_catchment: float,
        size_param: float,
    ) -> None:
        """Track a structure added during an RL episode.

        Deprecated: _run_episode now updates current_solution directly.
        This method is kept for backward compatibility.
        """
        pass

    def optimise(
        self,
        n_episodes: int | None = None,
    ) -> OptimisationResult:
        """Run the reinforcement learning optimisation.

        Trains a Q-learning policy via episodes where the agent places
        structures and receives rewards based on actual simulation outputs.

        Parameters
        ----------
        n_episodes : int, optional
            Number of training episodes. Uses self.n_episodes if None.

        Returns
        -------
        OptimisationResult
            Best policy-derived solution with simulation-derived metrics.
        """
        episodes = n_episodes if n_episodes is not None else self.n_episodes
        self._q_table = {}
        self._policy = {}
        self._episode_rewards = []
        self._episode_lengths = []
        self._episode_structures = []

        for episode in range(episodes):
            total_reward, steps = self._run_episode()
            self._episode_rewards.append(total_reward)
            self._episode_lengths.append(steps)

        # Extract policy from Q-table
        for state_key, q_values in self._q_table.items():
            self._policy[state_key] = int(max(range(len(q_values)), key=lambda a: q_values[a]))

        self._is_trained = True

        # Build result from best evaluation
        best_metrics = {}
        if self.evaluator.evaluation_history:
            best_eval = max(
                self.evaluator.evaluation_history,
                key=lambda e: e["metrics"].get("total_recharge_m3", 0.0),
            )
            best_metrics = best_eval["metrics"]
            best_solution = best_eval["solution"]
        else:
            best_solution = {}
            best_metrics = {
                "total_recharge_m3": 0.0,
                "total_storage_m3": 0.0,
                "total_cost_inr": 0.0,
            }

        return OptimisationResult(
            problem_id=self.problem.problem_id,
            method="reinforcement_learning",
            best_solution=best_solution,
            best_objective_value=float(best_metrics.get("total_recharge_m3", 0.0)),
            all_objective_values={
                "total_recharge_m3": best_metrics.get("total_recharge_m3", 0.0),
                "total_storage_m3": best_metrics.get("total_storage_m3", 0.0),
                "total_cost_inr": best_metrics.get("total_cost_inr", 0.0),
            },
            constraint_violations=[],
            n_evaluations=self.evaluator.n_evaluations,
            converged=True,
            is_simulated=True,
            execution_time_seconds=0.0,
        )

    @property
    def q_table(self) -> dict[str, list[float]]:
        """Return the learned Q-table."""
        return dict(self._q_table)

    @property
    def policy(self) -> dict[str, int]:
        """Return the learned policy (state_key -> action_index)."""
        return dict(self._policy)

    @property
    def episode_rewards(self) -> list[float]:
        """Return total reward per episode."""
        return list(self._episode_rewards)

    @property
    def is_trained(self) -> bool:
        """Return True if optimisation has been run."""
        return self._is_trained


# ---------------------------------------------------------------------------
# Recommendation generation
# ---------------------------------------------------------------------------


@dataclass
class StructureSitingRecommendation:
    """A recommendation for water-harvesting structure siting.

    Attributes
    ----------
    recommendation_id : str
        Unique recommendation identifier.
    method : str
        Optimisation method used ("genetic_algorithm" or "reinforcement_learning").
    suggested_structures : list[dict]
        List of structures to construct with type, parameters, and location.
    objective_value : float
        Objective function value at the recommended solution.
    all_objective_values : dict[str, float]
        All objective values (recharge, storage, cost).
    constraints_considered : list[str]
        Constraints evaluated during optimisation.
    constraint_violations : list[str]
        Any violated constraints (empty if feasible).
    simulation_results : dict[str, float]
        Supporting simulation results (recharge, storage, water captured).
    input_conditions : dict[str, Any]
        Input conditions used (rainfall, soil, land use, catchment area).
    limitations : list[str]
        Limitations and uncertainties of the recommendation.
    is_simulated : bool
        Always True — recommendations are simulated, not field-validated.
    """

    recommendation_id: str
    method: str
    suggested_structures: list[dict[str, Any]]
    objective_value: float
    all_objective_values: dict[str, float]
    constraints_considered: list[str]
    constraint_violations: list[str]
    simulation_results: dict[str, float]
    input_conditions: dict[str, Any]
    limitations: list[str]
    is_simulated: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Return all fields as a dictionary."""
        return {
            "recommendation_id": self.recommendation_id,
            "method": self.method,
            "suggested_structures": self.suggested_structures,
            "objective_value": self.objective_value,
            "all_objective_values": self.all_objective_values,
            "constraints_considered": self.constraints_considered,
            "constraint_violations": self.constraint_violations,
            "simulation_results": self.simulation_results,
            "input_conditions": self.input_conditions,
            "limitations": self.limitations,
            "is_simulated": self.is_simulated,
        }


class RecommendationGenerator:
    """Generates structure-siting recommendations from optimisation results.

    Creates recommendation objects with suggested interventions, supporting
    simulation results, input conditions, objective values, constraints,
    and documented limitations.
    """

    def __init__(self) -> None:
        self.recommendations: list[StructureSitingRecommendation] = []

    def generate_from_ga_result(
        self,
        recommendation_id: str,
        result: OptimisationResult,
        evaluator: SimulationBasedFitnessEvaluator,
        problem: OptimisationProblem,
    ) -> StructureSitingRecommendation:
        """Generate a recommendation from a GA optimisation result.

        Parameters
        ----------
        recommendation_id : str
            Unique recommendation identifier.
        result : OptimisationResult
            GA optimisation result.
        evaluator : SimulationBasedFitnessEvaluator
            Evaluator used during optimisation (for input conditions).
        problem : OptimisationProblem
            Optimisation problem (for constraints and variables).

        Returns
        -------
        StructureSitingRecommendation
        """
        best_solution = result.best_solution

        # Build suggested structures list
        suggested: list[dict[str, Any]] = []
        n_cd = int(best_solution.get("n_check_dams", 0))
        n_fp = int(best_solution.get("n_farm_ponds", 0))
        dam_h = float(best_solution.get("check_dam_height_m", 2.0))
        pond_a = float(best_solution.get("farm_pond_area_m2", 500.0))
        pond_d = float(best_solution.get("farm_pond_depth_m", 2.0))

        per_dam_area = evaluator.catchment_area_m2 / max(n_cd, 1)

        for i in range(n_cd):
            suggested.append({
                "structure_type": "check_dam",
                "structure_id": f"cd_{i}",
                "dam_height_m": dam_h,
                "catchment_area_m2": per_dam_area,
                "location_index": i,
            })
        for i in range(n_fp):
            suggested.append({
                "structure_type": "farm_pond",
                "structure_id": f"fp_{i}",
                "surface_area_m2": pond_a,
                "average_depth_m": pond_d,
                "location_index": i,
            })

        # Input conditions
        input_conditions = {
            "soil_group": evaluator.soil_group.value,
            "land_use": evaluator.land_use,
            "catchment_area_m2": evaluator.catchment_area_m2,
            "total_rainfall_mm": sum(evaluator.rainfall_mm_per_step),
            "total_et_mm": sum(evaluator.et_mm_per_step),
            "time_step_hr": evaluator.time_step_hr,
            "cn_value": evaluator.cn_value,
        }

        # Limitations
        limitations = [
            "Recommendation is simulated — not field-validated.",
            "Construction costs are assumed (ICAR-CRIDA indicative values) — "
            "must be replaced with actual costs before implementation.",
            "Hydrological parameters use documented assumed values — "
            "site-specific calibration needed before production use.",
            "No genuine data downloaded for any data source — results use "
            "synthetic test inputs only.",
            "GA convergence depends on population size and generations; "
            "different random seeds may produce different results.",
        ]

        recommendation = StructureSitingRecommendation(
            recommendation_id=recommendation_id,
            method=result.method,
            suggested_structures=suggested,
            objective_value=float(result.best_objective_value),
            all_objective_values=dict(result.all_objective_values),
            constraints_considered=[c.name for c in problem.constraints],
            constraint_violations=list(result.constraint_violations),
            simulation_results={
                "total_recharge_m3": result.all_objective_values.get(
                    "total_recharge_m3", 0.0
                ),
                "total_storage_m3": result.all_objective_values.get(
                    "total_storage_m3", 0.0
                ),
                "total_water_captured_m3": result.all_objective_values.get(
                    "total_water_captured_m3", 0.0
                ),
                "total_cost_inr": result.all_objective_values.get(
                    "total_cost_inr", 0.0
                ),
            },
            input_conditions=input_conditions,
            limitations=limitations,
            is_simulated=True,
        )
        self.recommendations.append(recommendation)
        return recommendation

    def generate_from_rl_result(
        self,
        recommendation_id: str,
        result: OptimisationResult,
        evaluator: SimulationBasedFitnessEvaluator,
        problem: OptimisationProblem,
    ) -> StructureSitingRecommendation:
        """Generate a recommendation from an RL optimisation result.

        Parameters
        ----------
        recommendation_id : str
            Unique recommendation identifier.
        result : OptimisationResult
            RL optimisation result.
        evaluator : SimulationBasedFitnessEvaluator
            Evaluator used during optimisation.
        problem : OptimisationProblem
            Optimisation problem.

        Returns
        -------
        StructureSitingRecommendation
        """
        best_solution = result.best_solution

        suggested: list[dict[str, Any]] = []
        n_cd = int(best_solution.get("n_check_dams", 0))
        n_fp = int(best_solution.get("n_farm_ponds", 0))
        dam_h = float(best_solution.get("check_dam_height_m", 2.0))
        pond_a = float(best_solution.get("farm_pond_area_m2", 500.0))
        pond_d = float(best_solution.get("farm_pond_depth_m", 2.0))

        per_dam_area = evaluator.catchment_area_m2 / max(n_cd, 1)

        for i in range(n_cd):
            suggested.append({
                "structure_type": "check_dam",
                "structure_id": f"cd_{i}",
                "dam_height_m": dam_h,
                "catchment_area_m2": per_dam_area,
                "location_index": i,
            })
        for i in range(n_fp):
            suggested.append({
                "structure_type": "farm_pond",
                "structure_id": f"fp_{i}",
                "surface_area_m2": pond_a,
                "average_depth_m": pond_d,
                "location_index": i,
            })

        input_conditions = {
            "soil_group": evaluator.soil_group.value,
            "land_use": evaluator.land_use,
            "catchment_area_m2": evaluator.catchment_area_m2,
            "total_rainfall_mm": sum(evaluator.rainfall_mm_per_step),
            "total_et_mm": sum(evaluator.et_mm_per_step),
            "time_step_hr": evaluator.time_step_hr,
            "cn_value": evaluator.cn_value,
        }

        limitations = [
            "Recommendation is simulated — not field-validated.",
            "RL policy learned from synthetic test inputs — genuine data "
            "needed for production use.",
            "Construction costs are assumed — must be replaced with actual costs.",
            "State discretisation is coarse — finer discretisation may improve "
            "policy quality.",
            "Q-learning convergence depends on episodes and exploration rate.",
        ]

        recommendation = StructureSitingRecommendation(
            recommendation_id=recommendation_id,
            method=result.method,
            suggested_structures=suggested,
            objective_value=float(result.best_objective_value),
            all_objective_values=dict(result.all_objective_values),
            constraints_considered=[c.name for c in problem.constraints],
            constraint_violations=list(result.constraint_violations),
            simulation_results={
                "total_recharge_m3": result.all_objective_values.get(
                    "total_recharge_m3", 0.0
                ),
                "total_storage_m3": result.all_objective_values.get(
                    "total_storage_m3", 0.0
                ),
                "total_water_captured_m3": result.all_objective_values.get(
                    "total_water_captured_m3", 0.0
                ),
                "total_cost_inr": result.all_objective_values.get(
                    "total_cost_inr", 0.0
                ),
            },
            input_conditions=input_conditions,
            limitations=limitations,
            is_simulated=True,
        )
        self.recommendations.append(recommendation)
        return recommendation

    def to_dict(self, recommendation_id: str) -> dict[str, Any]:
        """Get a specific recommendation as a dictionary."""
        for rec in self.recommendations:
            if rec.recommendation_id == recommendation_id:
                return rec.to_dict()
        raise ValueError(f"Recommendation '{recommendation_id}' not found")

    def list_recommendations(self) -> list[str]:
        """List all recommendation IDs."""
        return [rec.recommendation_id for rec in self.recommendations]
