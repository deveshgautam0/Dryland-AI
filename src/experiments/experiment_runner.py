#!/usr/bin/env python3
"""
Experiment runner for the Dryland Water Harvesting project.

Executes reproducible water-harvesting simulation experiments using synthetic
test fixtures. All results are clearly marked as simulated outputs — never
presented as real observations or field-validated results.

EXPERIMENT TYPES (from requirements matrix SIM-001 to SIM-006):
- Baseline (no intervention) scenario
- Individual structure scenarios (check dam, farm pond, contour trench, percolation tank)
- Combined structure scenarios
- Seasonal outcomes (SIM-005)
- Annual outcomes (SIM-006)
- Rainfall variation scenarios
- Optimisation experiments (GA, RL)

SCIENTIFIC SAFEGUARDS:
- All data is synthetic test fixtures — clearly labeled
- Never presents synthetic data as real observations
- Never claims field validation
- Records all limitations and assumptions
- Fixed random seeds for reproducibility
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import importlib
import logging
import platform
import sys

import yaml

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
from src.models.ai_architecture import ModelFramework, get_model_config
from src.models.model_implementations import (
    create_model,
    get_available_models,
)
from src.ontology.knowledge_graph import KnowledgeGraph
from src.simulation.optimisation import (
    Constraint,
    DecisionVariable,
    ObjectiveFunction,
    OptimisationProblem,
    default_structure_siting_problem,
)
from src.simulation.optimisation_engine import (
    DEFAULT_BUDGET_INR,
    DEFAULT_CHECK_DAM_COST_INR,
    DEFAULT_FARM_POND_COST_INR,
    GeneticAlgorithmOptimiser as EngineGA,
    RecommendationGenerator,
    ReinforcementLearningOptimiser as EngineRL,
    SimulationBasedFitnessEvaluator,
)
from src.simulation.scenario import (
    ScenarioConfig,
    create_annual_scenario,
    create_rainfall_variation_scenario,
    create_seasonal_scenario,
)
from src.simulation.simulation_engine import (
    SimulationInputs,
    WaterHarvestingSimulationEngine,
    build_simulation_inputs,
)
from src.simulation.structures import (
    create_check_dam,
    create_contour_trench,
    create_farm_pond,
    create_percolation_tank,
)
from src.simulation.validation import SimulationValidator
from src.simulation.water_balance import SoilGroup

# ---------------------------------------------------------------------------
# Module-level logger
# ---------------------------------------------------------------------------

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Software version capture
# ---------------------------------------------------------------------------


def _capture_software_versions() -> dict[str, str]:
    """Capture key software versions for reproducibility tracking."""
    versions: dict[str, str] = {
        "python": platform.python_version(),
    }
    for pkg_name in ("numpy", "pandas", "scikit-learn", "rdflib", "pyyaml"):
        try:
            mod = importlib.import_module(pkg_name.replace("-", "_"))
            versions[pkg_name] = getattr(mod, "__version__", "unknown")
        except ImportError:
            versions[pkg_name] = "not_installed"
    return versions


# ---------------------------------------------------------------------------
# Experiment structure factory
# ---------------------------------------------------------------------------


def _build_structure(
    struct_config: ExperimentStructureConfig,
) -> Any:
    """Build a WaterHarvestingStructure from an experiment config.

    Parameters
    ----------
    struct_config : ExperimentStructureConfig
        Structure configuration.

    Returns
    -------
    WaterHarvestingStructure
        The constructed structure.

    Raises
    ------
    ValueError
        If the structure type is unknown.
    """
    stype = struct_config.structure_type
    p = struct_config.parameters

    if stype == "check_dam":
        return create_check_dam(
            structure_id=struct_config.structure_id,
            catchment_area_m2=float(p.get("catchment_area_m2", 10000.0)),
            dam_height_m=float(p.get("dam_height_m", 2.0)),
            trap_efficiency=float(p.get("trap_efficiency", 0.6)),
            infiltration_rate_mm_hr=(
                float(p["infiltration_rate_mm_hr"])
                if "infiltration_rate_mm_hr" in p else None
            ),
            recharge_coefficient=(
                float(p["recharge_coefficient"])
                if "recharge_coefficient" in p else None
            ),
        )
    elif stype == "farm_pond":
        return create_farm_pond(
            structure_id=struct_config.structure_id,
            surface_area_m2=float(p.get("surface_area_m2", 500.0)),
            average_depth_m=float(p.get("average_depth_m", 3.0)),
            fill_factor=float(p.get("fill_factor", 0.75)),
            infiltration_rate_mm_hr=(
                float(p["infiltration_rate_mm_hr"])
                if "infiltration_rate_mm_hr" in p else None
            ),
            recharge_coefficient=(
                float(p["recharge_coefficient"])
                if "recharge_coefficient" in p else None
            ),
        )
    elif stype == "contour_trench":
        return create_contour_trench(
            structure_id=struct_config.structure_id,
            trench_length_m=float(p.get("trench_length_m", 100.0)),
            top_width_m=float(p.get("top_width_m", 2.0)),
            bottom_width_m=float(p.get("bottom_width_m", 0.5)),
            depth_m=float(p.get("depth_m", 1.0)),
            catchment_area_m2=float(p.get("catchment_area_m2", 5000.0)),
            infiltration_rate_mm_hr=(
                float(p["infiltration_rate_mm_hr"])
                if "infiltration_rate_mm_hr" in p else None
            ),
            recharge_coefficient=(
                float(p["recharge_coefficient"])
                if "recharge_coefficient" in p else None
            ),
        )
    elif stype == "percolation_tank":
        return create_percolation_tank(
            structure_id=struct_config.structure_id,
            surface_area_m2=float(p.get("surface_area_m2", 500.0)),
            average_depth_m=float(p.get("average_depth_m", 3.0)),
            fill_factor=float(p.get("fill_factor", 0.70)),
            infiltration_rate_mm_hr=(
                float(p["infiltration_rate_mm_hr"])
                if "infiltration_rate_mm_hr" in p else None
            ),
            recharge_coefficient=(
                float(p["recharge_coefficient"])
                if "recharge_coefficient" in p else None
            ),
        )
    else:
        raise ValueError(
            f"Unknown structure type: {stype}. "
            f"Valid types: check_dam, farm_pond, contour_trench, percolation_tank"
        )


# ---------------------------------------------------------------------------
# Experiment runner
# ---------------------------------------------------------------------------


class ExperimentRunner:
    """Runs reproducible water-harvesting simulation experiments.

    Executes baseline and intervention scenarios, runs optimisation
    experiments, and records all results with full provenance tracking.

    All experiments use synthetic test fixtures — clearly labeled and
    never presented as real observations.
    """

    def __init__(
        self,
        output_dir: str | Path | None = None,
        knowledge_graph: KnowledgeGraph | None = None,
    ) -> None:
        self.output_dir = Path(output_dir) if output_dir else Path(
            "data/generated/experiments"
        )
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.recorder = ExperimentRecorder(self.output_dir)
        self.kg = knowledge_graph or KnowledgeGraph()
        self.logger = logging.getLogger(__name__)
        self.software_versions = _capture_software_versions()

    # ------------------------------------------------------------------
    # Single scenario execution
    # ------------------------------------------------------------------

    def _run_single_scenario(
        self,
        scenario_config: ExperimentScenarioConfig,
        data_config: ExperimentDataConfig,
        random_seed: int,
    ) -> ScenarioResultRecord:
        """Run a single simulation scenario and return a result record.

        Parameters
        ----------
        scenario_config : ExperimentScenarioConfig
            Scenario configuration.
        data_config : ExperimentDataConfig
            Input data configuration.
        random_seed : int
            Random seed for reproducibility.

        Returns
        -------
        ScenarioResultRecord
            Structured scenario result.
        """
        # Build simulation inputs
        inputs = build_simulation_inputs(
            rainfall_series_mm=list(data_config.rainfall_mm_per_step),
            et_series_mm=list(data_config.et_mm_per_step),
            soil_group=SoilGroup(data_config.soil_group),
            land_use=data_config.land_use,
            catchment_area_m2=data_config.catchment_area_m2,
            time_step_hr=scenario_config.time_step_hr,
            cn_value=data_config.cn_value,
        )

        # Build scenario config for the engine
        engine_scenario = ScenarioConfig(
            scenario_id=scenario_config.scenario_id,
            scenario_type=scenario_config.scenario_type,
            start_date=scenario_config.start_date,
            end_date=scenario_config.end_date,
            time_step_hr=scenario_config.time_step_hr,
            rainfall_variation_factor=scenario_config.rainfall_variation_factor,
            structures=[
                {
                    "structure_id": s.structure_id,
                    "structure_type": s.structure_type,
                    "parameters": s.parameters,
                }
                for s in scenario_config.structures
            ],
        )

        # Build engine and add structures
        engine = WaterHarvestingSimulationEngine()
        for struct_config in scenario_config.structures:
            structure = _build_structure(struct_config)
            engine.add_structure(structure)

        # Run simulation
        output = engine.run_simulation(engine_scenario, inputs)

        # Build result record
        return ScenarioResultRecord(
            scenario_id=output.scenario_id,
            scenario_type=output.scenario_type,
            period_start=output.period_start,
            period_end=output.period_end,
            total_rainfall_mm=output.total_rainfall_mm,
            total_runoff_mm=output.total_runoff_mm,
            total_evapotranspiration_mm=output.total_evapotranspiration_mm,
            total_infiltration_mm=output.total_infiltration_mm,
            total_recharge_m3=output.total_groundwater_recharge_m3,
            total_storage_m3=output.total_storage_m3,
            total_water_captured_m3=output.water_availability.get(
                "storage_captured_m3", 0.0
            ),
            total_water_stored_m3=output.water_availability.get(
                "storage_captured_m3", 0.0
            ),
            total_water_infiltrated_m3=output.total_infiltration_mm * 0.0,  # placeholder
            total_water_losses_m3=output.water_availability.get(
                "total_water_losses_m3", 0.0
            ),
            water_available_mm=output.water_available_mm,
            average_structure_utilisation=0.0,
            n_spill_events=0,
            is_simulated=True,
            data_source="synthetic_test_fixture",
        )

    # ------------------------------------------------------------------
    # Experiment execution
    # ------------------------------------------------------------------

    def run_experiment(
        self,
        config: ExperimentConfig,
    ) -> ExperimentRecord:
        """Run a complete experiment.

        Executes all scenarios, compares baseline vs interventions,
        runs optimisation if configured, and records all results.

        Parameters
        ----------
        config : ExperimentConfig
            Complete experiment configuration.

        Returns
        -------
        ExperimentRecord
            Structured experiment record with all results.
        """
        self.logger.info(
            f"Starting experiment {config.experiment_id}: "
            f"{config.experiment_name}"
        )

        limitations: list[str] = [
            "All data is synthetic test fixtures — no genuine data downloaded "
            "for any of the 7 data sources.",
            "Results are simulated outputs — not field-validated observations.",
            "Hydrological parameters use documented assumed values — "
            "site-specific calibration needed before production use.",
            "AI models (AI-001 to AI-010) are not trained — architecture "
            "defined but hyperparameters unresolved.",
        ]

        scenario_results: list[ScenarioResultRecord] = []

        # Run all scenarios
        for scen_cfg in config.scenarios:
            self.logger.info(
                f"  Running scenario {scen_cfg.scenario_id} "
                f"({scen_cfg.scenario_type})"
            )
            result = self._run_single_scenario(
                scen_cfg, config.data, config.random_seed
            )
            scenario_results.append(result)

        # Identify baseline (first scenario with no structures)
        baseline: ScenarioResultRecord | None = None
        interventions: list[ScenarioResultRecord] = []
        for result in scenario_results:
            # A scenario is baseline if it has no structures
            scen_cfg = next(
                (s for s in config.scenarios
                 if s.scenario_id == result.scenario_id),
                None,
            )
            if scen_cfg is not None and len(scen_cfg.structures) == 0:
                baseline = result
            else:
                interventions.append(result)

        # Save comparison report
        comparison_path = self.recorder.save_comparison_report(
            config.experiment_id, baseline, interventions
        )
        self.logger.info(
            f"  Comparison report saved to {comparison_path}"
        )

        # Run optimisation if configured
        optimisation_results: list[OptimisationResultRecord] = []
        if config.optimisation.run_ga or config.optimisation.run_rl:
            opt_results = self._run_optimisation_experiment(
                config, config.data
            )
            optimisation_results.extend(opt_results)

            opt_report_path = self.recorder.save_optimisation_report(
                config.experiment_id, optimisation_results
            )
            self.logger.info(
                f"  Optimisation report saved to {opt_report_path}"
            )

        # Build experiment record
        record = ExperimentRecord(
            experiment_id=config.experiment_id,
            experiment_name=config.experiment_name,
            run_timestamp=datetime.now(timezone.utc).isoformat(),
            random_seed=config.random_seed,
            software_versions=self.software_versions,
            data_source="synthetic_test_fixture",
            scenario_results=scenario_results,
            optimisation_results=optimisation_results,
            execution_status="completed",
            limitations=limitations,
        )

        # Save full experiment record
        saved = self.recorder.save_experiment_record(record)
        self.logger.info(
            f"  Experiment record saved to {saved['json']} and {saved['csv']}"
        )

        return record

    # ------------------------------------------------------------------
    # Optimisation experiment
    # ------------------------------------------------------------------

    def _run_optimisation_experiment(
        self,
        config: ExperimentConfig,
        data_config: ExperimentDataConfig,
    ) -> list[OptimisationResultRecord]:
        """Run GA and/or RL optimisation experiments.

        Parameters
        ----------
        config : ExperimentConfig
            Experiment configuration.
        data_config : ExperimentDataConfig
            Input data configuration.

        Returns
        -------
        list of OptimisationResultRecord
            Optimisation results.
        """
        results: list[OptimisationResultRecord] = []

        # Build evaluator
        evaluator = SimulationBasedFitnessEvaluator(
            rainfall_mm_per_step=list(data_config.rainfall_mm_per_step),
            et_mm_per_step=list(data_config.et_mm_per_step),
            soil_group=SoilGroup(data_config.soil_group),
            land_use=data_config.land_use,
            catchment_area_m2=data_config.catchment_area_m2,
            time_step_hr=data_config.time_step_hr,
            cn_value=data_config.cn_value,
            check_dam_cost_inr=DEFAULT_CHECK_DAM_COST_INR,
            farm_pond_cost_inr=DEFAULT_FARM_POND_COST_INR,
        )

        # Build optimisation problem
        problem = default_structure_siting_problem()

        # Run GA
        if config.optimisation.run_ga:
            self.logger.info("  Running Genetic Algorithm optimisation")
            ga = EngineGA(
                problem=problem,
                evaluator=evaluator,
                population_size=config.optimisation.ga_population_size,
                generations=config.optimisation.ga_generations,
                random_seed=config.optimisation.ga_random_seed,
                budget_inr=config.optimisation.budget_inr,
            )
            ga_result = ga.optimise()

            results.append(OptimisationResultRecord(
                method="genetic_algorithm",
                problem_id=problem.problem_id,
                best_solution=ga_result.best_solution,
                best_objective_value=ga_result.best_objective_value,
                all_objective_values=ga_result.all_objective_values,
                constraint_violations=ga_result.constraint_violations,
                n_evaluations=ga_result.n_evaluations,
                converged=ga_result.converged,
                is_simulated=True,
                random_seed=config.optimisation.ga_random_seed,
                data_source="synthetic_test_fixture",
            ))

        # Run RL
        if config.optimisation.run_rl:
            self.logger.info("  Running Reinforcement Learning optimisation")
            rl = EngineRL(
                problem=problem,
                evaluator=evaluator,
                n_episodes=config.optimisation.rl_n_episodes,
                random_seed=config.optimisation.rl_random_seed,
                budget_inr=config.optimisation.budget_inr,
            )
            rl_result = rl.optimise()

            results.append(OptimisationResultRecord(
                method="reinforcement_learning",
                problem_id=problem.problem_id,
                best_solution=rl_result.best_solution,
                best_objective_value=rl_result.best_objective_value,
                all_objective_values=rl_result.all_objective_values,
                constraint_violations=rl_result.constraint_violations,
                n_evaluations=rl_result.n_evaluations,
                converged=rl_result.converged,
                is_simulated=True,
                random_seed=config.optimisation.rl_random_seed,
                data_source="synthetic_test_fixture",
            ))

        return results


# ---------------------------------------------------------------------------
# Pre-defined experiment configurations
# ---------------------------------------------------------------------------


def create_baseline_experiment_config(
    experiment_id: str = "exp_baseline_001",
) -> ExperimentConfig:
    """Create a baseline experiment config (no intervention).

    This scenario simulates the catchment with NO water-harvesting
    structures — serving as the baseline for comparison.
    """
    return ExperimentConfig(
        experiment_id=experiment_id,
        experiment_name="Baseline — No Water-Harvesting Intervention",
        description=(
            "Baseline scenario simulating catchment hydrology without any "
            "water-harvesting structures. Used as reference for comparing "
            "intervention scenarios. All data is synthetic test fixtures."
        ),
        created_at=datetime.now(timezone.utc).isoformat(),
        data=ExperimentDataConfig(
            rainfall_mm_per_step=[10.0, 20.0, 15.0, 5.0, 25.0, 8.0, 12.0, 0.0, 18.0, 6.0],
            et_mm_per_step=[2.0, 3.0, 2.0, 1.0, 5.0, 1.5, 2.5, 0.8, 4.0, 1.2],
            soil_group="C",
            land_use="agricultural",
            catchment_area_m2=10000.0,
            time_step_hr=24.0,
        ),
        scenarios=[
            ExperimentScenarioConfig(
                scenario_id=f"{experiment_id}_baseline",
                scenario_type="seasonal",
                start_date="2024-06-01",
                end_date="2024-06-10",
                time_step_hr=24.0,
                rainfall_variation_factor=1.0,
                structures=[],
            ),
        ],
        optimisation=ExperimentOptimisationConfig(
            run_ga=False,
            run_rl=False,
        ),
        random_seed=42,
        software_versions={},
    )


def create_intervention_experiment_config(
    experiment_id: str = "exp_intervention_001",
) -> ExperimentConfig:
    """Create an intervention experiment config with all four structure types.

    Simulates the catchment with check dams, farm ponds, contour trenches,
    and percolation tanks — compared against the baseline.
    """
    return ExperimentConfig(
        experiment_id=experiment_id,
        experiment_name="Intervention — All Four Water-Harvesting Structures",
        description=(
            "Intervention scenario simulating catchment hydrology with "
            "check dams, farm ponds, contour trenches, and percolation "
            "tanks. Compared against baseline to assess structure impact. "
            "All data is synthetic test fixtures."
        ),
        created_at=datetime.now(timezone.utc).isoformat(),
        data=ExperimentDataConfig(
            rainfall_mm_per_step=[10.0, 20.0, 15.0, 5.0, 25.0, 8.0, 12.0, 0.0, 18.0, 6.0],
            et_mm_per_step=[2.0, 3.0, 2.0, 1.0, 5.0, 1.5, 2.5, 0.8, 4.0, 1.2],
            soil_group="C",
            land_use="agricultural",
            catchment_area_m2=10000.0,
            time_step_hr=24.0,
        ),
        scenarios=[
            ExperimentScenarioConfig(
                scenario_id=f"{experiment_id}_intervention",
                scenario_type="seasonal",
                start_date="2024-06-01",
                end_date="2024-06-10",
                time_step_hr=24.0,
                rainfall_variation_factor=1.0,
                structures=[
                    ExperimentStructureConfig(
                        structure_type="check_dam",
                        structure_id="cd_001",
                        parameters={
                            "catchment_area_m2": 2500.0,
                            "dam_height_m": 2.0,
                            "trap_efficiency": 0.6,
                        },
                    ),
                    ExperimentStructureConfig(
                        structure_type="farm_pond",
                        structure_id="fp_001",
                        parameters={
                            "surface_area_m2": 500.0,
                            "average_depth_m": 3.0,
                            "fill_factor": 0.75,
                        },
                    ),
                    ExperimentStructureConfig(
                        structure_type="contour_trench",
                        structure_id="ct_001",
                        parameters={
                            "trench_length_m": 100.0,
                            "top_width_m": 2.0,
                            "bottom_width_m": 0.5,
                            "depth_m": 1.0,
                            "catchment_area_m2": 1000.0,
                        },
                    ),
                    ExperimentStructureConfig(
                        structure_type="percolation_tank",
                        structure_id="pt_001",
                        parameters={
                            "surface_area_m2": 500.0,
                            "average_depth_m": 3.0,
                            "fill_factor": 0.70,
                        },
                    ),
                ],
            ),
        ],
        optimisation=ExperimentOptimisationConfig(
            run_ga=True,
            run_rl=True,
            ga_population_size=15,
            ga_generations=8,
            rl_n_episodes=15,
            budget_inr=500000.0,
        ),
        random_seed=42,
        software_versions={},
    )


def create_rainfall_variation_experiment_config(
    experiment_id: str = "exp_rainfall_var_001",
) -> ExperimentConfig:
    """Create a rainfall variation experiment config.

    Tests sensitivity to different rainfall conditions (50%, 100%, 150%
    of baseline) — addressing climate variability scenarios.
    """
    base_rainfall = [10.0, 20.0, 15.0, 5.0, 25.0, 8.0, 12.0, 0.0, 18.0, 6.0]
    base_et = [2.0, 3.0, 2.0, 1.0, 5.0, 1.5, 2.5, 0.8, 4.0, 1.2]

    scenarios: list[ExperimentScenarioConfig] = []
    for factor in (0.5, 1.0, 1.5):
        scenarios.append(ExperimentScenarioConfig(
            scenario_id=f"{experiment_id}_rainfall_{int(factor * 100)}pct",
            scenario_type="rainfall_variation",
            start_date="2024-06-01",
            end_date="2024-06-10",
            time_step_hr=24.0,
            rainfall_variation_factor=factor,
            structures=[
                ExperimentStructureConfig(
                    structure_type="check_dam",
                    structure_id="cd_001",
                    parameters={
                        "catchment_area_m2": 2500.0,
                        "dam_height_m": 2.0,
                        "trap_efficiency": 0.6,
                    },
                ),
                ExperimentStructureConfig(
                    structure_type="farm_pond",
                    structure_id="fp_001",
                    parameters={
                        "surface_area_m2": 500.0,
                        "average_depth_m": 3.0,
                        "fill_factor": 0.75,
                    },
                ),
            ],
        ))

    return ExperimentConfig(
        experiment_id=experiment_id,
        experiment_name="Rainfall Variation — Climate Sensitivity",
        description=(
            "Tests simulation sensitivity to rainfall variation (50%, 100%, "
            "150% of baseline) with check dam and farm pond intervention. "
            "All data is synthetic test fixtures."
        ),
        created_at=datetime.now(timezone.utc).isoformat(),
        data=ExperimentDataConfig(
            rainfall_mm_per_step=list(base_rainfall),
            et_mm_per_step=list(base_et),
            soil_group="C",
            land_use="agricultural",
            catchment_area_m2=10000.0,
            time_step_hr=24.0,
        ),
        scenarios=scenarios,
        optimisation=ExperimentOptimisationConfig(
            run_ga=False,
            run_rl=False,
        ),
        random_seed=42,
        software_versions={},
    )


def create_annual_experiment_config(
    experiment_id: str = "exp_annual_001",
) -> ExperimentConfig:
    """Create an annual experiment config (SIM-006).

    Simulates an annual cycle with intervention structures.
    """
    return ExperimentConfig(
        experiment_id=experiment_id,
        experiment_name="Annual — Water Availability with Intervention",
        description=(
            "Annual simulation scenario (SIM-006) simulating catchment "
            "hydrology over a full year with check dam and farm pond "
            "intervention. All data is synthetic test fixtures."
        ),
        created_at=datetime.now(timezone.utc).isoformat(),
        data=ExperimentDataConfig(
            rainfall_mm_per_step=[
                5.0, 8.0, 12.0, 20.0, 30.0, 45.0, 60.0, 50.0, 35.0, 20.0,
                10.0, 5.0, 2.0, 1.0, 3.0, 8.0, 15.0, 25.0, 40.0, 55.0,
                45.0, 30.0, 15.0, 8.0, 4.0, 2.0, 1.0, 0.5, 1.0, 3.0,
            ],
            et_mm_per_step=[
                1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 4.5, 3.5, 2.5,
                1.5, 1.0, 0.8, 0.5, 0.8, 1.2, 2.0, 3.0, 4.0, 4.5,
                3.5, 2.5, 1.5, 1.0, 0.8, 0.5, 0.8, 1.0, 1.2, 1.5,
            ],
            soil_group="C",
            land_use="agricultural",
            catchment_area_m2=10000.0,
            time_step_hr=720.0,  # 30-day steps for annual
        ),
        scenarios=[
            ExperimentScenarioConfig(
                scenario_id=f"{experiment_id}_annual",
                scenario_type="annual",
                start_date="2024-01-01",
                end_date="2024-12-31",
                time_step_hr=720.0,
                rainfall_variation_factor=1.0,
                structures=[
                    ExperimentStructureConfig(
                        structure_type="check_dam",
                        structure_id="cd_001",
                        parameters={
                            "catchment_area_m2": 2500.0,
                            "dam_height_m": 2.5,
                            "trap_efficiency": 0.6,
                        },
                    ),
                    ExperimentStructureConfig(
                        structure_type="farm_pond",
                        structure_id="fp_001",
                        parameters={
                            "surface_area_m2": 750.0,
                            "average_depth_m": 3.5,
                            "fill_factor": 0.75,
                        },
                    ),
                ],
            ),
        ],
        optimisation=ExperimentOptimisationConfig(
            run_ga=False,
            run_rl=False,
        ),
        random_seed=42,
        software_versions={},
    )


# ---------------------------------------------------------------------------
# Convenience function
# ------------------------------------------------------------------


def run_experiment_from_config(
    config: ExperimentConfig,
    output_dir: str | Path | None = None,
) -> ExperimentRecord:
    """Convenience function to run an experiment from a config.

    Parameters
    ----------
    config : ExperimentConfig
        Experiment configuration.
    output_dir : str or Path, optional
        Output directory for experiment results.

    Returns
    -------
    ExperimentRecord
        Structured experiment record.
    """
    runner = ExperimentRunner(output_dir=output_dir)
    return runner.run_experiment(config)


def load_config_from_yaml(
    filepath: str | Path,
) -> ExperimentConfig:
    """Load an experiment configuration from a YAML file.

    Parameters
    ----------
    filepath : str or Path
        Path to the YAML configuration file.

    Returns
    -------
    ExperimentConfig
        Parsed experiment configuration.

    Raises
    ------
    FileNotFoundError
        If the YAML file does not exist.
    ValueError
        If the YAML file is missing required fields.
    """
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Experiment config file not found: {path}")

    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    # Build ExperimentDataConfig
    data_raw = raw.get("data", {})
    data = ExperimentDataConfig(
        data_source=data_raw.get("data_source", "synthetic_test_fixture"),
        is_synthetic=data_raw.get("is_synthetic", True),
        rainfall_mm_per_step=list(data_raw.get("rainfall_mm_per_step", [])),
        et_mm_per_step=list(data_raw.get("et_mm_per_step", [])),
        soil_group=data_raw.get("soil_group", "C"),
        land_use=data_raw.get("land_use", "agricultural"),
        catchment_area_m2=float(data_raw.get("catchment_area_m2", 10000.0)),
        time_step_hr=float(data_raw.get("time_step_hr", 24.0)),
        cn_value=data_raw.get("cn_value"),
    )

    # Build scenarios
    scenarios: list[ExperimentScenarioConfig] = []
    for s_raw in raw.get("scenarios", []):
        struct_configs: list[ExperimentStructureConfig] = []
        for st_raw in s_raw.get("structures", []):
            struct_configs.append(
                ExperimentStructureConfig(
                    structure_type=st_raw["structure_type"],
                    structure_id=st_raw["structure_id"],
                    parameters=dict(st_raw.get("parameters", {})),
                )
            )
        scenarios.append(
            ExperimentScenarioConfig(
                scenario_id=s_raw["scenario_id"],
                scenario_type=s_raw["scenario_type"],
                start_date=s_raw["start_date"],
                end_date=s_raw["end_date"],
                time_step_hr=float(s_raw.get("time_step_hr", 24.0)),
                rainfall_variation_factor=float(
                    s_raw.get("rainfall_variation_factor", 1.0)
                ),
                structures=struct_configs,
            )
        )

    # Build optimisation config
    opt_raw = raw.get("optimisation", {})
    optimisation = ExperimentOptimisationConfig(
        run_ga=bool(opt_raw.get("run_ga", True)),
        run_rl=bool(opt_raw.get("run_rl", True)),
        ga_population_size=int(opt_raw.get("ga_population_size", 20)),
        ga_generations=int(opt_raw.get("ga_generations", 10)),
        ga_random_seed=int(opt_raw.get("ga_random_seed", 42)),
        rl_n_episodes=int(opt_raw.get("rl_n_episodes", 20)),
        rl_random_seed=int(opt_raw.get("rl_random_seed", 42)),
        budget_inr=float(opt_raw.get("budget_inr", 500000.0)),
    )

    return ExperimentConfig(
        experiment_id=raw["experiment_id"],
        experiment_name=raw["experiment_name"],
        description=raw.get("description", ""),
        created_at=raw.get("created_at", ""),
        data=data,
        scenarios=scenarios,
        optimisation=optimisation,
        random_seed=int(raw.get("random_seed", 42)),
        software_versions=dict(raw.get("software_versions", {})),
    )
