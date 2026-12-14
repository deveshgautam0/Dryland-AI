#!/usr/bin/env python3
"""
Experiment module for the Dryland Water Harvesting project.

Executes reproducible water-harvesting simulation experiments using synthetic
test fixtures. Provides experiment configuration, execution, result recording,
and comparison reporting.

All experiments use synthetic test fixtures — clearly labeled and never
presented as real observations or field-validated results.
"""

from src.experiments.experiment_config import (
    ExperimentConfig,
    ExperimentDataConfig,
    ExperimentOptimisationConfig,
    ExperimentScenarioConfig,
    ExperimentStructureConfig,
)
from src.experiments.experiment_recorder import (
    ExperimentRecorder,
    ExperimentRecord,
    OptimisationResultRecord,
    ScenarioResultRecord,
)
from src.experiments.experiment_runner import (
    create_annual_experiment_config,
    create_baseline_experiment_config,
    create_intervention_experiment_config,
    create_rainfall_variation_experiment_config,
    ExperimentRunner,
    load_config_from_yaml,
    run_experiment_from_config,
)

__all__ = [
    "ExperimentConfig",
    "ExperimentDataConfig",
    "ExperimentOptimisationConfig",
    "ExperimentScenarioConfig",
    "ExperimentStructureConfig",
    "ExperimentRecorder",
    "ExperimentRecord",
    "OptimisationResultRecord",
    "ScenarioResultRecord",
    "ExperimentRunner",
    "run_experiment_from_config",
    "load_config_from_yaml",
    "create_baseline_experiment_config",
    "create_intervention_experiment_config",
    "create_rainfall_variation_experiment_config",
    "create_annual_experiment_config",
]
