#!/usr/bin/env python3
"""
Optimisation interfaces for water-harvesting structure siting.

Implements interface definitions for the two optimisation methods required
by the project:
- Genetic Algorithms (AI-007) — optimal structure siting
- Reinforcement Learning (AI-008) — optimal structure siting

Both methods are currently UNRESOLVED (architecture defined in
src/models/ai_architecture.py, hyperparameters None, models not trained).
This module provides the optimisation framework — objective functions,
decision variables, constraints, feasibility checks, and evaluation
criteria — but does NOT execute untrained models.

CRITICAL: No claim is made that these optimisation methods are scientifically
effective. They are interface definitions awaiting trained models and
validation data (TD-008 unresolved, TD-001 unresolved).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


# ---------------------------------------------------------------------------
# Decision variables
# ---------------------------------------------------------------------------


@dataclass
class DecisionVariable:
    """A single decision variable for optimisation.

    Attributes
    ----------
    name : str
        Variable name (e.g., "check_dam_count", "farm_pond_area_m2").
    variable_type : str
        "continuous", "integer", or "categorical".
    min_value : float | None
        Lower bound (for continuous/integer).
    max_value : float | None
        Upper bound (for continuous/integer).
    categories : list[str] | None
        Valid categories (for categorical).
    step : float | None
        Step size (for discrete variables).
    description : str
        Human-readable description.
    """

    name: str
    variable_type: str
    min_value: float | None = None
    max_value: float | None = None
    categories: list[str] | None = None
    step: float | None = None
    description: str = ""

    def __post_init__(self) -> None:
        valid_types = {"continuous", "integer", "categorical"}
        if self.variable_type not in valid_types:
            raise ValueError(
                f"Invalid variable type '{self.variable_type}'. "
                f"Valid types: {valid_types}"
            )
        if self.variable_type == "categorical" and not self.categories:
            raise ValueError("Categorical variables require categories")
        if self.variable_type in ("continuous", "integer"):
            if self.min_value is None or self.max_value is None:
                raise ValueError(
                    f"Continuous/integer variables require min_value and max_value"
                )
            if self.min_value >= self.max_value:
                raise ValueError(
                    f"min_value must be < max_value for {self.name}"
                )


# ---------------------------------------------------------------------------
# Constraints
# ---------------------------------------------------------------------------


@dataclass
class Constraint:
    """A constraint for the optimisation problem.

    Attributes
    ----------
    name : str
        Constraint name.
    constraint_type : str
        "inequality" (<= 0) or "equality" (== 0).
    description : str
        Human-readable description.
    """

    name: str
    constraint_type: str
    description: str = ""

    def __post_init__(self) -> None:
        if self.constraint_type not in ("inequality", "equality"):
            raise ValueError(
                f"Invalid constraint type '{self.constraint_type}'. "
                f"Valid types: 'inequality', 'equality'"
            )


# ---------------------------------------------------------------------------
# Objective function definition
# ---------------------------------------------------------------------------


@dataclass
class ObjectiveFunction:
    """Definition of an optimisation objective function.

    Attributes
    ----------
    name : str
        Objective name (e.g., "maximise_recharge", "minimise_cost").
    sense : str
        "maximise" or "minimise".
    description : str
        Human-readable description.
    """

    name: str
    sense: str
    description: str = ""

    def __post_init__(self) -> None:
        if self.sense not in ("maximise", "minimise"):
            raise ValueError(
                f"Invalid objective sense '{self.sense}'. "
                f"Valid senses: 'maximise', 'minimise'"
            )


# ---------------------------------------------------------------------------
# Optimisation problem definition
# ---------------------------------------------------------------------------


@dataclass
class OptimisationProblem:
    """Complete optimisation problem definition for structure siting.

    Defines decision variables, objective functions, and constraints
    for optimising water-harvesting structure placement and design.

    Attributes
    ----------
    problem_id : str
        Unique problem identifier.
    decision_variables : list[DecisionVariable]
        Variables to optimise.
    objectives : list[ObjectiveFunction]
        Objectives to optimise.
    constraints : list[Constraint]
        Constraints to satisfy.
    random_seed : int
        Seed for reproducibility.
    """

    problem_id: str
    decision_variables: list[DecisionVariable]
    objectives: list[ObjectiveFunction]
    constraints: list[Constraint]
    random_seed: int = 42

    def __post_init__(self) -> None:
        if not self.decision_variables:
            raise ValueError("At least one decision variable required")
        if not self.objectives:
            raise ValueError("At least one objective required")


# ---------------------------------------------------------------------------
# Optimisation result
# ---------------------------------------------------------------------------


@dataclass
class OptimisationResult:
    """Result of an optimisation run.

    Attributes
    ----------
    problem_id : str
    method : str
        Optimisation method used ("genetic_algorithm" or "reinforcement_learning").
    best_solution : dict[str, Any]
        Best decision variable values found.
    best_objective_value : float
        Best objective function value.
    all_objective_values : dict[str, float]
        All objective values at best solution.
    constraint_violations : list[str]
        List of violated constraints (empty if feasible).
    n_evaluations : int
        Number of objective function evaluations.
    converged : bool
        Whether optimisation converged.
    is_simulated : bool
        Always True — results are from interface, not trained model.
    execution_time_seconds : float
        Time taken for optimisation.
    """

    problem_id: str
    method: str
    best_solution: dict[str, Any]
    best_objective_value: float
    all_objective_values: dict[str, float]
    constraint_violations: list[str]
    n_evaluations: int
    converged: bool
    is_simulated: bool = True
    execution_time_seconds: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        """Return all fields as a dictionary."""
        return {
            "problem_id": self.problem_id,
            "method": self.method,
            "best_solution": self.best_solution,
            "best_objective_value": self.best_objective_value,
            "all_objective_values": self.all_objective_values,
            "constraint_violations": self.constraint_violations,
            "n_evaluations": self.n_evaluations,
            "converged": self.converged,
            "is_simulated": self.is_simulated,
            "execution_time_seconds": self.execution_time_seconds,
        }

    @property
    def is_feasible(self) -> bool:
        """Check if the best solution satisfies all constraints."""
        return len(self.constraint_violations) == 0


# ---------------------------------------------------------------------------
# Genetic Algorithm interface (AI-007)
# ---------------------------------------------------------------------------


class GeneticAlgorithmOptimiser:
    """Genetic Algorithm interface for optimal structure siting (AI-007).

    This is an INTERFACE DEFINITION only. The GA model architecture is
    defined in src/models/ai_architecture.py but hyperparameters are
    unresolved (None) and the model is not trained. This class provides
    the problem definition, objective function, and constraint interface
    awaiting a trained GA implementation.

    Parameters
    ----------
    problem : OptimisationProblem
        The optimisation problem to solve.
    population_size : int
        GA population size (ASSUMED default — unresolved per TD-008).
    generations : int
        Number of generations (ASSUMED default — unresolved per TD-008).
    crossover_rate : float
        Crossover rate (ASSUMED default — unresolved per TD-008).
    mutation_rate : float
        Mutation rate (ASSUMED default — unresolved per TD-008).
    random_seed : int
        Random seed for reproducibility.
    """

    def __init__(
        self,
        problem: OptimisationProblem,
        population_size: int = 50,
        generations: int = 100,
        crossover_rate: float = 0.7,
        mutation_rate: float = 0.1,
        random_seed: int = 42,
    ) -> None:
        self.problem = problem
        self.population_size = population_size
        self.generations = generations
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate
        self.random_seed = random_seed

    def define_objective_function(self) -> ObjectiveFunction:
        """Define the default objective function for structure siting.

        Objective: Maximise total groundwater recharge while minimising
        construction cost. This is a multi-objective problem; the
        implementation combines them into a weighted scalar objective.

        Returns
        -------
        ObjectiveFunction
        The defined objective function.
        """
        return ObjectiveFunction(
            name="maximise_recharge_minimise_cost",
            sense="maximise",
            description=(
                "Maximise total groundwater recharge from water-harvesting "
                "structures while minimising construction cost. "
                "Multi-objective combined into weighted scalar."
            ),
        )

    def define_constraints(self) -> list[Constraint]:
        """Define default constraints for structure siting.

        Returns
        -------
        list of Constraint
        Default constraints: budget limit, minimum spacing, maximum
        structures per catchment, non-negative areas.
        """
        return [
            Constraint(
                name="budget_limit",
                constraint_type="inequality",
                description=(
                    "Total construction cost must not exceed available budget"
                ),
            ),
            Constraint(
                name="min_spacing",
                constraint_type="inequality",
                description=(
                    "Minimum distance between structures to avoid interference"
                ),
            ),
            Constraint(
                name="max_structures_per_catchment",
                constraint_type="inequality",
                description=(
                    "Maximum number of structures per catchment based on "
                    "catchment area"
                ),
            ),
            Constraint(
                name="non_negative_area",
                constraint_type="inequality",
                description=(
                    "Structure catchment areas must be non-negative"
                ),
            ),
        ]

    def check_feasibility(
        self,
        solution: dict[str, Any],
    ) -> list[str]:
        """Check if a solution satisfies all constraints.

        Parameters
        ----------
        solution : dict
            Decision variable values.

        Returns
        -------
        list of str
            List of violated constraint names (empty if feasible).
        """
        violations: list[str] = []
        for constraint in self.problem.constraints:
            # Interface placeholder — actual constraint evaluation requires
            # a trained GA model and site-specific constraint functions.
            # For now, perform basic sanity checks.
            if constraint.name == "non_negative_area":
                for var_name, val in solution.items():
                    if isinstance(val, (int, float)) and val < 0:
                        violations.append(constraint.name)
                        break
        return violations

    def optimise(
        self,
        objective_function: ObjectiveFunction | None = None,
        constraints: list[Constraint] | None = None,
    ) -> OptimisationResult:
        """Run the genetic algorithm optimisation.

        CRITICAL: This is an INTERFACE STUB. The GA model is not trained
        (TD-008 unresolved). This method returns a result indicating that
        optimisation could not be executed, rather than fabricating results.

        Parameters
        ----------
        objective_function : ObjectiveFunction, optional
            Objective function to optimise. Uses default if None.
        constraints : list of Constraint, optional
            Constraints to satisfy. Uses problem constraints if None.

        Returns
        -------
        OptimisationResult
            Result indicating optimisation was not executed (model untrained).
        """
        if objective_function is None:
            objective_function = self.define_objective_function()
        if constraints is None:
            constraints = self.define_constraints()

        # Default solution: all decision variables at their mid-point
        best_solution: dict[str, Any] = {}
        for var in self.problem.decision_variables:
            if var.variable_type == "categorical":
                best_solution[var.name] = var.categories[0]
            elif var.min_value is not None and var.max_value is not None:
                best_solution[var.name] = (var.min_value + var.max_value) / 2.0

        all_objective_values: dict[str, float] = {
            objective_function.name: 0.0
        }

        constraint_violations = self.check_feasibility(best_solution)

        return OptimisationResult(
            problem_id=self.problem.problem_id,
            method="genetic_algorithm",
            best_solution=best_solution,
            best_objective_value=0.0,
            all_objective_values=all_objective_values,
            constraint_violations=constraint_violations,
            n_evaluations=0,
            converged=False,
            is_simulated=True,
            execution_time_seconds=0.0,
        )


# ---------------------------------------------------------------------------
# Reinforcement Learning interface (AI-008)
# ---------------------------------------------------------------------------


class ReinforcementLearningOptimiser:
    """Reinforcement Learning interface for optimal structure siting (AI-008).

    This is an INTERFACE DEFINITION only. The RL model architecture is
    defined in src/models/ai_architecture.py but hyperparameters are
    unresolved (None, framework UNRESOLVED) and the model is not trained.
    This class provides the state/action/reward interface awaiting a
    trained RL implementation.

    Parameters
    ----------
    problem : OptimisationProblem
        The optimisation problem to solve.
    state_space : dict | None
        State space definition (ASSUMED — unresolved per TD-008).
    action_space : dict | None
        Action space definition (ASSUMED — unresolved per TD-008).
    reward_function : str | None
        Reward function definition (ASSUMED — unresolved per TD-008).
    algorithm : str | None
        RL algorithm name (ASSUMED — unresolved per TD-008).
    random_seed : int
        Random seed for reproducibility.
    """

    def __init__(
        self,
        problem: OptimisationProblem,
        state_space: dict[str, Any] | None = None,
        action_space: dict[str, Any] | None = None,
        reward_function: str | None = None,
        algorithm: str | None = None,
        random_seed: int = 42,
    ) -> None:
        self.problem = problem
        self.state_space = state_space
        self.action_space = action_space
        self.reward_function = reward_function
        self.algorithm = algorithm
        self.random_seed = random_seed

    def define_state_space(self) -> dict[str, Any]:
        """Define the state space for the RL environment.

        State includes: rainfall, soil type, slope, land use, groundwater
        depth, existing structure locations, remaining budget.

        Returns
        -------
        dict
        State space definition.
        """
        return {
            "rainfall_mm": {"type": "continuous", "min": 0, "max": 2000},
            "soil_group": {"type": "categorical", "categories": ["A", "B", "C", "D"]},
            "slope_degrees": {"type": "continuous", "min": 0, "max": 45},
            "land_use": {"type": "categorical", "categories": [
                "agricultural", "forest", "wasteland", "built_up", "grazing"
            ]},
            "groundwater_depth_m": {"type": "continuous", "min": 0, "max": 100},
            "existing_structures": {"type": "integer", "min": 0, "max": 100},
            "remaining_budget_inr": {"type": "continuous", "min": 0},
        }

    def define_action_space(self) -> dict[str, Any]:
        """Define the action space for the RL environment.

        Actions include: place check dam, place farm pond, do nothing,
        at candidate locations.

        Returns
        -------
        dict
        Action space definition.
        """
        return {
            "action_type": {"type": "categorical", "categories": [
                "place_check_dam", "place_farm_pond", "do_nothing"
            ]},
            "location_id": {"type": "integer", "min": 0, "max": 999},
            "structure_size": {"type": "continuous", "min": 0.1, "max": 10.0},
        }

    def define_reward_function(self) -> str:
        """Define the reward function for the RL agent.

        Returns
        -------
        str
        Reward function description.
        """
        return (
            "reward = w1 * recharge_gain - w2 * construction_cost "
            "- w3 * constraint_violation_penalty"
        )

    def check_feasibility(
        self,
        solution: dict[str, Any],
    ) -> list[str]:
        """Check if a solution satisfies all constraints.

        Parameters
        ----------
        solution : dict
            Decision variable values.

        Returns
        -------
        list of str
            List of violated constraint names (empty if feasible).
        """
        violations: list[str] = []
        for constraint in self.problem.constraints:
            if constraint.name == "non_negative_area":
                for var_name, val in solution.items():
                    if isinstance(val, (int, float)) and val < 0:
                        violations.append(constraint.name)
                        break
        return violations

    def optimise(
        self,
        n_episodes: int = 1000,
    ) -> OptimisationResult:
        """Run the reinforcement learning optimisation.

        CRITICAL: This is an INTERFACE STUB. The RL model is not trained
        (TD-008 unresolved, framework UNRESOLVED). This method returns a
        result indicating optimisation could not be executed, rather than
        fabricating results.

        Parameters
        ----------
        n_episodes : int
            Number of training episodes (interface parameter only).

        Returns
        -------
        OptimisationResult
            Result indicating optimisation was not executed (model untrained).
        """
        best_solution: dict[str, Any] = {}
        for var in self.problem.decision_variables:
            if var.variable_type == "categorical":
                best_solution[var.name] = var.categories[0]
            elif var.min_value is not None and var.max_value is not None:
                best_solution[var.name] = (var.min_value + var.max_value) / 2.0

        constraint_violations = self.check_feasibility(best_solution)

        return OptimisationResult(
            problem_id=self.problem.problem_id,
            method="reinforcement_learning",
            best_solution=best_solution,
            best_objective_value=0.0,
            all_objective_values={},
            constraint_violations=constraint_violations,
            n_evaluations=0,
            converged=False,
            is_simulated=True,
            execution_time_seconds=0.0,
        )


# ---------------------------------------------------------------------------
# Default optimisation problem for structure siting
# ---------------------------------------------------------------------------


def default_structure_siting_problem(
    problem_id: str = "structure_siting_default",
    random_seed: int = 42,
) -> OptimisationProblem:
    """Create a default optimisation problem for structure siting.

    Defines decision variables for check dam and farm pond placement
    and sizing, with objectives for maximising recharge and minimising
    cost, subject to budget and spacing constraints.

    Parameters
    ----------
    problem_id : str
        Unique problem identifier.
    random_seed : int
        Random seed for reproducibility.

    Returns
    -------
    OptimisationProblem
    Default structure-siting optimisation problem.
    """
    decision_variables = [
        DecisionVariable(
            name="n_check_dams",
            variable_type="integer",
            min_value=0,
            max_value=20,
            step=1,
            description="Number of check dams to construct",
        ),
        DecisionVariable(
            name="n_farm_ponds",
            variable_type="integer",
            min_value=0,
            max_value=20,
            step=1,
            description="Number of farm ponds to construct",
        ),
        DecisionVariable(
            name="check_dam_height_m",
            variable_type="continuous",
            min_value=1.0,
            max_value=5.0,
            step=0.5,
            description="Check dam height in meters",
        ),
        DecisionVariable(
            name="farm_pond_area_m2",
            variable_type="continuous",
            min_value=100.0,
            max_value=10000.0,
            step=100.0,
            description="Farm pond surface area in square meters",
        ),
        DecisionVariable(
            name="farm_pond_depth_m",
            variable_type="continuous",
            min_value=1.0,
            max_value=5.0,
            step=0.5,
            description="Farm pond average depth in meters",
        ),
    ]

    objectives = [
        ObjectiveFunction(
            name="maximise_total_recharge_m3",
            sense="maximise",
            description="Maximise total groundwater recharge from all structures",
        ),
        ObjectiveFunction(
            name="minimise_total_cost_inr",
            sense="minimise",
            description="Minimise total construction cost",
        ),
    ]

    constraints = [
        Constraint(
            name="budget_limit",
            constraint_type="inequality",
            description="Total construction cost must not exceed available budget",
        ),
        Constraint(
            name="min_spacing_m",
            constraint_type="inequality",
            description="Minimum distance between structures",
        ),
        Constraint(
            name="non_negative_area",
            constraint_type="inequality",
            description="All structure areas must be non-negative",
        ),
    ]

    return OptimisationProblem(
        problem_id=problem_id,
        decision_variables=decision_variables,
        objectives=objectives,
        constraints=constraints,
        random_seed=random_seed,
    )
