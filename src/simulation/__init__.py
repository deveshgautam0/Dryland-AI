#!/usr/bin/env python3
"""
Hydrological simulation package for the Dryland Water Harvesting project.

Provides water-harvesting simulation engine, structure models, scenario
framework, optimisation interfaces, and validation safeguards.

Implements SIM-001 through SIM-006 from the requirements matrix:
- SIM-001: Check dam simulation
- SIM-002: Farm pond simulation
- SIM-003: Water retention prediction
- SIM-004: Groundwater recharge impact prediction
- SIM-005: Seasonal outcome evaluation
- SIM-006: Annual outcome evaluation

All outputs are simulated — clearly distinguished from observed measurements.
No fabricated calibrated hydrological parameters.
"""

from src.simulation.optimisation import (
    Constraint,
    DecisionVariable,
    GeneticAlgorithmOptimiser,
    ObjectiveFunction,
    OptimisationProblem,
    OptimisationResult,
    ReinforcementLearningOptimiser,
    default_structure_siting_problem,
)
from src.simulation.optimisation_engine import (
    DEFAULT_BUDGET_INR,
    DEFAULT_CHECK_DAM_COST_INR,
    DEFAULT_FARM_POND_COST_INR,
    Chromosome,
    GeneticAlgorithmOptimiser as EngineGeneticAlgorithmOptimiser,
    RecommendationGenerator,
    RLAction,
    RLState,
    ReinforcementLearningOptimiser as EngineReinforcementLearningOptimiser,
    SimulationBasedFitnessEvaluator,
    StructureSitingRecommendation,
)
from src.simulation.scenario import (
    ScenarioComparison,
    ScenarioComparator,
    ScenarioConfig,
    ScenarioResult,
    create_annual_scenario,
    create_rainfall_variation_scenario,
    create_seasonal_scenario,
)
from src.simulation.simulation_engine import (
    SimulationInputs,
    SimulationOutput,
    WaterHarvestingSimulationEngine,
    build_simulation_inputs,
)
from src.simulation.structures import (
    StructureParameters,
    StructureRegistry,
    StructureResult,
    CheckDam,
    ContourTrench,
    FarmPond,
    PercolationTank,
    WaterHarvestingStructure,
    create_check_dam,
    create_contour_trench,
    create_farm_pond,
    create_percolation_tank,
)
from src.simulation.validation import (
    SimulationValidator,
    ValidationResult,
)
from src.simulation.water_balance import (
    DEFAULT_CHECK_DAM_TRAP_EFFICIENCY,
    DEFAULT_CONTOUR_TRENCH_INFILTRATION_RATE_MM_HR,
    DEFAULT_FARM_POND_FILL_FACTOR,
    DEFAULT_PERCOLATION_TANK_FILL_FACTOR,
    DEFAULT_RECHARGE_COEFFICIENT,
    DEFAULT_TRENCH_SIDE_SLOPE,
    GRAVITY_M_S2,
    SCS_INITIAL_ABSTRACTION_RATIO,
    SECONDS_PER_DAY,
    WATER_DENSITY_KG_M3,
    ParameterOrigin,
    SoilGroup,
    WaterBalanceResult,
    check_dam_storage_m3,
    compute_water_balance,
    contour_trench_storage_m3,
    cn_for_soil_land_use,
    estimate_recharge_m3,
    farm_pond_storage_m3,
    horton_infiltration,
    m3_to_mm,
    mm_day_to_m3_day,
    mm_to_m3,
    percolation_tank_storage_m3,
    scs_cn_initial_abstraction,
    scs_cn_potential_retention,
    scs_cn_runoff,
)

__all__ = [
    # Water balance
    "WaterBalanceResult",
    "StructureParameters",
    "StructureResult",
    "ParameterOrigin",
    "SoilGroup",
    "compute_water_balance",
    "scs_cn_runoff",
    "scs_cn_potential_retention",
    "scs_cn_initial_abstraction",
    "horton_infiltration",
    "estimate_recharge_m3",
    "check_dam_storage_m3",
    "contour_trench_storage_m3",
    "farm_pond_storage_m3",
    "cn_for_soil_land_use",
    "mm_to_m3",
    "m3_to_mm",
    "mm_day_to_m3_day",
    "percolation_tank_storage_m3",
    # Constants
    "SCS_INITIAL_ABSTRACTION_RATIO",
    "DEFAULT_RECHARGE_COEFFICIENT",
    "DEFAULT_CHECK_DAM_TRAP_EFFICIENCY",
    "DEFAULT_FARM_POND_FILL_FACTOR",
    "DEFAULT_CONTOUR_TRENCH_INFILTRATION_RATE_MM_HR",
    "DEFAULT_PERCOLATION_TANK_FILL_FACTOR",
    "DEFAULT_TRENCH_SIDE_SLOPE",
    "GRAVITY_M_S2",
    "WATER_DENSITY_KG_M3",
    "SECONDS_PER_DAY",
    # Structures
    "WaterHarvestingStructure",
    "CheckDam",
    "ContourTrench",
    "FarmPond",
    "PercolationTank",
    "StructureRegistry",
    "create_check_dam",
    "create_contour_trench",
    "create_farm_pond",
    "create_percolation_tank",
    # Scenario
    "ScenarioConfig",
    "ScenarioResult",
    "ScenarioComparison",
    "ScenarioComparator",
    "create_seasonal_scenario",
    "create_annual_scenario",
    "create_rainfall_variation_scenario",
    # Engine
    "SimulationInputs",
    "SimulationOutput",
    "WaterHarvestingSimulationEngine",
    "build_simulation_inputs",
    # Optimisation
    "DecisionVariable",
    "Constraint",
    "ObjectiveFunction",
    "OptimisationProblem",
    "OptimisationResult",
    "GeneticAlgorithmOptimiser",
    "ReinforcementLearningOptimiser",
    "default_structure_siting_problem",
    # Optimisation engine (real implementations connected to simulation)
    "SimulationBasedFitnessEvaluator",
    "Chromosome",
    "RLState",
    "RLAction",
    "StructureSitingRecommendation",
    "RecommendationGenerator",
    "EngineGeneticAlgorithmOptimiser",
    "EngineReinforcementLearningOptimiser",
    "DEFAULT_CHECK_DAM_COST_INR",
    "DEFAULT_FARM_POND_COST_INR",
    "DEFAULT_BUDGET_INR",
    # Validation
    "SimulationValidator",
    "ValidationResult",
]
