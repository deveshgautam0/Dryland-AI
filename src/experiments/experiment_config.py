#!/usr/bin/env python3
"""
Experiment configuration dataclasses for the Dryland Water Harvesting project.

Defines configuration structures for reproducible simulation experiments.
All data used in experiments is synthetic test fixtures — clearly labeled
as such and never presented as real observations.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ExperimentDataConfig:
    """Configuration for experiment input data.

    Attributes
    ----------
    data_source : str
        Source identifier. Must be "synthetic_test_fixture" — no genuine
        data sources are available for experiment execution.
    is_synthetic : bool
        Always True — experiments use synthetic fixtures only.
    rainfall_mm_per_step : list[float]
        Synthetic rainfall series [mm] per time step.
    et_mm_per_step : list[float]
        Synthetic evapotranspiration series [mm] per time step.
    soil_group : str
        SCS hydrologic soil group (A, B, C, or D).
    land_use : str
        Land use category.
    catchment_area_m2 : float
        Catchment area [m²].
    time_step_hr : float
        Simulation time step in hours.
    cn_value : float | None
        SCS Curve Number override. If None, looked up from soil + land use.
    """

    data_source: str = "synthetic_test_fixture"
    is_synthetic: bool = True
    rainfall_mm_per_step: list[float] = field(default_factory=list)
    et_mm_per_step: list[float] = field(default_factory=list)
    soil_group: str = "C"
    land_use: str = "agricultural"
    catchment_area_m2: float = 10000.0
    time_step_hr: float = 24.0
    cn_value: float | None = None


@dataclass
class ExperimentStructureConfig:
    """Configuration for a water-harvesting structure in an experiment.

    Attributes
    ----------
    structure_type : str
        Type: "check_dam", "farm_pond", "contour_trench", "percolation_tank".
    structure_id : str
        Unique structure identifier.
    parameters : dict[str, Any]
        Structure-specific parameters (dimensions, efficiency, etc.).
    """

    structure_type: str
    structure_id: str
    parameters: dict[str, Any] = field(default_factory=dict)


@dataclass
class ExperimentScenarioConfig:
    """Configuration for a simulation scenario within an experiment.

    Attributes
    ----------
    scenario_id : str
        Unique scenario identifier.
    scenario_type : str
        Type: "seasonal", "annual", or "rainfall_variation".
    start_date : str
        Scenario start date (ISO 8601).
    end_date : str
        Scenario end date (ISO 8601).
    time_step_hr : float
        Simulation time step in hours.
    rainfall_variation_factor : float
        Multiplier on baseline rainfall (1.0 = baseline).
    structures : list[ExperimentStructureConfig]
        Structures to include in this scenario.
    """

    scenario_id: str
    scenario_type: str
    start_date: str
    end_date: str
    time_step_hr: float = 24.0
    rainfall_variation_factor: float = 1.0
    structures: list[ExperimentStructureConfig] = field(default_factory=list)


@dataclass
class ExperimentOptimisationConfig:
    """Configuration for optimisation experiments (GA, RL).

    Attributes
    ----------
    run_ga : bool
        Whether to run Genetic Algorithm optimisation.
    run_rl : bool
        Whether to run Reinforcement Learning optimisation.
    ga_population_size : int
        GA population size.
    ga_generations : int
        GA number of generations.
    ga_random_seed : int
        GA random seed for reproducibility.
    rl_n_episodes : int
        RL number of training episodes.
    rl_random_seed : int
        RL random seed for reproducibility.
    budget_inr : float
        Available budget in INR (assumed — must be replaced with real data).
    """

    run_ga: bool = True
    run_rl: bool = True
    ga_population_size: int = 20
    ga_generations: int = 10
    ga_random_seed: int = 42
    rl_n_episodes: int = 20
    rl_random_seed: int = 42
    budget_inr: float = 500000.0


@dataclass
class ExperimentConfig:
    """Complete experiment configuration.

    Attributes
    ----------
    experiment_id : str
        Unique experiment identifier.
    experiment_name : str
        Human-readable experiment name.
    description : str
        Description of experiment purpose and assumptions.
    created_at : str
        ISO 8601 timestamp when configuration was created.
    data : ExperimentDataConfig
        Input data configuration.
    scenarios : list[ExperimentScenarioConfig]
        Scenarios to execute.
    optimisation : ExperimentOptimisationConfig
        Optimisation configuration.
    random_seed : int
        Master random seed for reproducibility.
    software_versions : dict[str, str]
        Software versions used (Python, key packages).
    """

    experiment_id: str
    experiment_name: str
    description: str
    created_at: str
    data: ExperimentDataConfig
    scenarios: list[ExperimentScenarioConfig]
    optimisation: ExperimentOptimisationConfig
    random_seed: int = 42
    software_versions: dict[str, str] = field(default_factory=dict)
