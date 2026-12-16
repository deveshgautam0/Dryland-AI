#!/usr/bin/env python3
"""
Hydrological simulation engine for water-harvesting structures.

Orchestrates water-balance calculations, soil-water storage, percolation,
structure simulation, and scenario execution to produce seasonal, annual,
and rainfall-variation simulation results (SIM-001 through SIM-006 of the
requirements matrix).

The engine connects rainfall, soil, land-use, terrain, and groundwater
information through the water-balance framework. AI model outputs can be
integrated where their implementation status permits (currently all AI
models are UNRESOLVED — architecture defined but not trained — so the
engine provides integration interfaces without executing untrained models).

All outputs are simulated — clearly distinguished from observed measurements.

Hydrological processes represented:
- Rainfall → runoff (SCS-CN)
- Rainfall → infiltration (soil-water bucket)
- Infiltration → evaporation + transpiration + soil moisture storage
- Soil moisture → percolation (deep drainage)
- Percolation → groundwater recharge
- Surface water storage in check dams and farm ponds
- Water losses (evaporation, seepage, overflow)
- Water availability (rainfall minus ET, per SIM-005/SIM-006)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

import math

from src.models.ai_architecture import (
    AI_MODEL_REGISTRY,
    ModelCategory,
    ModelFramework,
    get_model_config,
)
from src.simulation.scenario import (
    ScenarioConfig,
    ScenarioResult,
    ScenarioComparison,
)
from src.simulation.spatial import (
    SubCatchment,
    SubCatchmentResult,
    SpatialSimulationResult,
    SpatialSimulationEngine,
    aggregate_subcatchment_results,
)
from src.simulation.structures import (
    StructureRegistry,
    WaterHarvestingStructure,
    create_check_dam,
    create_farm_pond,
)
from src.simulation.soil_water import (
    DEFAULT_CROP_COEFFICIENT,
    DEFAULT_PERCOLATION_COEFFICIENT,
    DEFAULT_SOIL_DEPTH_M,
    SoilTextureClass,
    SoilWaterFlux,
    SoilWaterState,
    get_soil_hydraulic_properties,
    initialize_soil_water_state,
    percolation_to_recharge_m3,
    simulate_soil_water_step,
    texture_to_mm,
)
from src.simulation.validation import (
    SimulationValidator,
    ValidationResult,
)
from src.simulation.water_balance import (
    DEFAULT_RECHARGE_COEFFICIENT,
    SoilGroup,
    compute_water_balance,
    cn_for_soil_land_use,
    estimate_recharge_m3,
    mm_to_m3,
    scs_cn_runoff,
)


# ---------------------------------------------------------------------------
# Simulation inputs
# ---------------------------------------------------------------------------


@dataclass
class SimulationInputs:
    """All inputs required for a water-harvesting simulation.

    Connects data from all six original sources:
    - Rainfall (IMD)
    - Evapotranspiration (NASA POWER)
    - Soil (NBSS&LUP) — for CN lookup and soil-water bucket
    - Land use (Bhuvan NRSC) — for CN lookup
    - Terrain (SRTM DEM) — for catchment characteristics
    - Groundwater (CGWB) — for baseline/validation context

    Missing data handling:
    - Missing values (None or NaN) in rainfall or ET series are explicitly
      handled: the time step is skipped and flagged as missing.
    - Missing CN value is resolved via soil group + land use lookup.
    """

    rainfall_mm_per_step: list[float | None]
    evapotranspiration_mm_per_step: list[float | None]
    soil_group: SoilGroup
    land_use: str
    catchment_area_m2: float
    cn_value: float | None = None
    groundwater_depth_m: float | None = None
    time_step_hr: float = 24.0
    soil_texture_class: str | None = None
    crop_coefficient: float = DEFAULT_CROP_COEFFICIENT
    percolation_coefficient: float = DEFAULT_PERCOLATION_COEFFICIENT
    soil_depth_m: float = DEFAULT_SOIL_DEPTH_M
    initial_soil_moisture_fraction: float = 0.5
    handle_missing: str = "skip"  # "skip" or "interpolate"

    def __post_init__(self) -> None:
        if len(self.rainfall_mm_per_step) != len(self.evapotranspiration_mm_per_step):
            raise ValueError(
                "Rainfall and ET series must have equal length"
            )
        if self.catchment_area_m2 < 0:
            raise ValueError("Catchment area must be non-negative")
        if self.time_step_hr <= 0:
            raise ValueError("Time step must be positive")
        if self.handle_missing not in ("skip", "interpolate"):
            raise ValueError(
                f"handle_missing must be 'skip' or 'interpolate', "
                f"got '{self.handle_missing}'"
            )
        if not (0 <= self.crop_coefficient <= 2.0):
            raise ValueError(
                f"Crop coefficient must be in [0, 2], got {self.crop_coefficient}"
            )
        if not (0 <= self.percolation_coefficient <= 1):
            raise ValueError(
                f"Percolation coefficient must be in [0, 1], "
                f"got {self.percolation_coefficient}"
            )
        if not (0 <= self.initial_soil_moisture_fraction <= 1):
            raise ValueError(
                f"Initial moisture fraction must be in [0, 1], "
                f"got {self.initial_soil_moisture_fraction}"
            )
        if not isinstance(self.soil_group, SoilGroup):
            raise ValueError(
                f"soil_group must be a SoilGroup enum value, "
                f"got {type(self.soil_group).__name__}: {self.soil_group}"
            )

    @property
    def n_steps(self) -> int:
        """Return number of time steps."""
        return len(self.rainfall_mm_per_step)

    @property
    def total_rainfall_mm(self) -> float:
        """Return total rainfall over all steps [mm], excluding missing."""
        return sum(
            r for r in self.rainfall_mm_per_step if r is not None
        )

    @property
    def total_et_mm(self) -> float:
        """Return total evapotranspiration over all steps [mm], excluding missing."""
        return sum(
            e for e in self.evapotranspiration_mm_per_step if e is not None
        )

    @property
    def n_missing_steps(self) -> int:
        """Return number of time steps with missing rainfall or ET."""
        return sum(
            1 for r, e in zip(self.rainfall_mm_per_step, self.evapotranspiration_mm_per_step)
            if r is None or e is None
        )

    def is_step_missing(self, step_idx: int) -> bool:
        """Check if a time step has missing rainfall or ET."""
        return (
            self.rainfall_mm_per_step[step_idx] is None
            or self.evapotranspiration_mm_per_step[step_idx] is None
        )

    def get_rainfall(self, step_idx: int) -> float:
        """Get rainfall at step, raising if missing."""
        val = self.rainfall_mm_per_step[step_idx]
        if val is None:
            raise ValueError(f"Rainfall missing at step {step_idx}")
        return val

    def get_et(self, step_idx: int) -> float:
        """Get ET at step, raising if missing."""
        val = self.evapotranspiration_mm_per_step[step_idx]
        if val is None:
            raise ValueError(f"ET missing at step {step_idx}")
        return val


# ---------------------------------------------------------------------------
# Simulation outputs
# ---------------------------------------------------------------------------


@dataclass
class SimulationOutput:
    """Complete output from a simulation run.

    All values are simulated outputs — not observed measurements.
    Includes water availability (SIM-005, SIM-006), soil-water storage,
    percolation, and groundwater recharge.
    """

    scenario_id: str
    scenario_type: str
    period_start: str
    period_end: str
    total_rainfall_mm: float
    total_runoff_mm: float
    total_evapotranspiration_mm: float
    total_infiltration_mm: float
    total_evaporation_mm: float
    total_transpiration_mm: float
    total_percolation_mm: float
    total_groundwater_recharge_m3: float
    total_storage_m3: float
    water_available_mm: float
    water_balance_errors_mm: list[float]
    max_water_balance_error_mm: float
    all_water_balanced: bool
    structure_results: dict[str, list[dict[str, Any]]]
    time_step_results: list[dict[str, Any]]
    soil_water_states: list[dict[str, Any]] = field(default_factory=list)
    percolation_series_mm: list[float] = field(default_factory=list)
    water_availability: dict[str, Any] = field(default_factory=dict)
    missing_steps: list[int] = field(default_factory=list)
    n_missing_steps: int = 0
    ai_model_integration: dict[str, Any] = field(default_factory=dict)
    is_simulated: bool = True

    @property
    def total_recharge_m3(self) -> float:
        """Backward-compatible alias for total_groundwater_recharge_m3."""
        return self.total_groundwater_recharge_m3

    def to_dict(self) -> dict[str, Any]:
        """Return all fields as a dictionary."""
        return {
            "scenario_id": self.scenario_id,
            "scenario_type": self.scenario_type,
            "period_start": self.period_start,
            "period_end": self.period_end,
            "total_rainfall_mm": self.total_rainfall_mm,
            "total_runoff_mm": self.total_runoff_mm,
            "total_evapotranspiration_mm": self.total_evapotranspiration_mm,
            "total_infiltration_mm": self.total_infiltration_mm,
            "total_evaporation_mm": self.total_evaporation_mm,
            "total_transpiration_mm": self.total_transpiration_mm,
            "total_percolation_mm": self.total_percolation_mm,
            "total_groundwater_recharge_m3": self.total_groundwater_recharge_m3,
            "total_storage_m3": self.total_storage_m3,
            "water_available_mm": self.water_available_mm,
            "water_balance_errors_mm": self.water_balance_errors_mm,
            "max_water_balance_error_mm": self.max_water_balance_error_mm,
            "all_water_balanced": self.all_water_balanced,
            "structure_results": self.structure_results,
            "time_step_results": self.time_step_results,
            "soil_water_states": self.soil_water_states,
            "percolation_series_mm": self.percolation_series_mm,
            "water_availability": self.water_availability,
            "missing_steps": self.missing_steps,
            "n_missing_steps": self.n_missing_steps,
            "ai_model_integration": self.ai_model_integration,
            "is_simulated": self.is_simulated,
        }


# ---------------------------------------------------------------------------
# Simulation engine
# ---------------------------------------------------------------------------


class WaterHarvestingSimulationEngine:
    """Core simulation engine for water-harvesting structures.

    Orchestrates water-balance calculations, structure simulation, and
    scenario execution. Provides integration points for AI model outputs
    where implementation status permits.

    Attributes
    ----------
    registry : StructureRegistry
        Registry of water-harvesting structures.
    validator : SimulationValidator
        Validator for water-balance and safeguard checks.
    """

    def __init__(self) -> None:
        self.registry = StructureRegistry()
        self.validator = SimulationValidator()

    def add_structure(self, structure: WaterHarvestingStructure) -> None:
        """Add a structure to the simulation."""
        self.registry.add(structure)

    def add_check_dam(self, **kwargs: Any) -> None:
        """Add a check dam to the simulation (convenience method)."""
        self.registry.add(create_check_dam(**kwargs))

    def add_farm_pond(self, **kwargs: Any) -> None:
        """Add a farm pond to the simulation (convenience method)."""
        self.registry.add(create_farm_pond(**kwargs))

    def _resolve_cn(
        self,
        inputs: SimulationInputs,
        land_use_hydrological_condition: str = "fair",
    ) -> float:
        """Resolve the Curve Number for the simulation.

        Uses the provided cn_value if set, otherwise looks it up from
        soil group and land use using typical SCS values (ASSUMED — must
        be replaced with site-specific values).
        """
        if inputs.cn_value is not None:
            return inputs.cn_value
        return cn_for_soil_land_use(
            inputs.soil_group, inputs.land_use, land_use_hydrological_condition
        )

    def _evaporation_loss_m3(
        self,
        structure: WaterHarvestingStructure,
        duration_hr: float,
    ) -> float:
        """Compute evaporation loss volume for a structure over a time step."""
        rate = structure.params.evaporation_loss_mm_day
        if rate is None:
            return 0.0
        # Convert mm/day to mm for this time step, then to m³ over surface area
        depth_mm = rate * (duration_hr / 24.0)
        area = structure.params.surface_area_m2 or structure.params.catchment_area_m2
        return mm_to_m3(depth_mm, area)

    def _seepage_loss_m3(
        self,
        structure: WaterHarvestingStructure,
        duration_hr: float,
    ) -> float:
        """Compute seepage loss volume for a structure over a time step."""
        rate = structure.params.seepage_loss_mm_day
        if rate is None:
            return 0.0
        depth_mm = rate * (duration_hr / 24.0)
        area = structure.params.surface_area_m2 or structure.params.catchment_area_m2
        return mm_to_m3(depth_mm, area)

    def _runoff_m3(
        self,
        rainfall_mm: float,
        cn: float,
        catchment_area_m2: float,
    ) -> float:
        """Convert rainfall to runoff volume [m³] using SCS-CN."""
        runoff_depth_mm = scs_cn_runoff(rainfall_mm, cn)
        return mm_to_m3(runoff_depth_mm, catchment_area_m2)

    def _integrate_ai_model(
        self,
        model_id: str,
        inputs: SimulationInputs,
    ) -> dict[str, Any]:
        """Attempt to integrate an AI model output.

        AI models have architecture defined (ARCHITECTURE_DEFINED) but
        hyperparameters unresolved and models not trained. The engine
        provides the integration interface but does NOT execute untrained
        models. Models requiring unavailable frameworks (TensorFlow,
        XGBoost) are reported as blocked.

        Returns a placeholder indicating integration status.
        """
        try:
            config = get_model_config(model_id)
        except KeyError:
            return {
                "model_id": model_id,
                "integrated": False,
                "reason": f"Model ID '{model_id}' not found in registry",
            }

        # Check if the required framework is available
        framework_blocked = False
        blocker_reason = ""
        if config.framework == ModelFramework.TENSORFLOW:
            try:
                import tensorflow  # noqa: F401
            except ModuleNotFoundError:
                framework_blocked = True
                blocker_reason = (
                    "TensorFlow not installed. Install tensorflow to enable "
                    "training and inference. Model architecture defined but "
                    "untrained per TD-008."
                )
        elif config.framework == ModelFramework.XGBOOST:
            try:
                import xgboost  # noqa: F401
            except ModuleNotFoundError:
                framework_blocked = True
                blocker_reason = (
                    "XGBoost not installed. Install xgboost to enable "
                    "training and inference. Model architecture defined but "
                    "untrained per TD-008."
                )

        if framework_blocked:
            return {
                "model_id": model_id,
                "name": config.name,
                "category": config.category.value,
                "framework": config.framework.value,
                "status": config.status.value,
                "integrated": False,
                "reason": blocker_reason,
                "inputs": config.inputs,
                "outputs": config.outputs,
            }

        # Framework available but model not trained
        return {
            "model_id": model_id,
            "name": config.name,
            "category": config.category.value,
            "framework": config.framework.value,
            "status": config.status.value,
            "integrated": False,
            "reason": (
                "Model architecture defined but hyperparameters unresolved "
                "and model not trained. No genuine training data available. "
                "Integration interface ready; execution blocked until "
                "model is trained with genuine data (TD-008)."
            ),
            "inputs": config.inputs,
            "outputs": config.outputs,
        }

    def _interpolate_missing(
        self,
        series: list[float | None],
        idx: int,
    ) -> float | None:
        """Linearly interpolate a missing value from neighboring valid steps.

        Searches backward and forward for the nearest non-None values and
        performs linear interpolation. Returns None if no valid neighbors
        exist (e.g., missing at the start or end of the series).

        Parameters
        ----------
        series : list of float or None
            Time series with possible missing values.
        idx : int
            Index of the missing value to interpolate.

        Returns
        -------
        float or None
            Interpolated value, or None if interpolation not possible.
        """
        # Find nearest valid value before idx
        prev_idx = None
        for i in range(idx - 1, -1, -1):
            if series[i] is not None:
                prev_idx = i
                break

        # Find nearest valid value after idx
        next_idx = None
        for i in range(idx + 1, len(series)):
            if series[i] is not None:
                next_idx = i
                break

        if prev_idx is None and next_idx is None:
            return None
        if prev_idx is None:
            return series[next_idx]
        if next_idx is None:
            return series[prev_idx]

        # Linear interpolation between prev_idx and next_idx
        prev_val = series[prev_idx]
        next_val = series[next_idx]
        fraction = (idx - prev_idx) / (next_idx - prev_idx)
        return prev_val + fraction * (next_val - prev_val)

    def run_simulation(
        self,
        scenario_config: ScenarioConfig,
        inputs: SimulationInputs,
        ai_model_ids: list[str] | None = None,
    ) -> SimulationOutput:
        """Run a complete water-harvesting simulation.

        Parameters
        ----------
        scenario_config : ScenarioConfig
            Scenario configuration (seasonal, annual, or rainfall variation).
        inputs : SimulationInputs
            Simulation inputs (rainfall, ET, soil, land use, catchment,
            soil-water parameters).
        ai_model_ids : list of str, optional
            AI model IDs to attempt integration with. Models that are
            unresolved are reported but not executed.

        Returns
        -------
        SimulationOutput
        Complete simulation results — all simulated outputs.

        Raises
        ------
        ValueError
        If inputs are invalid or water-balance validation fails.
        """
        cn = self._resolve_cn(inputs)
        variation = scenario_config.rainfall_variation_factor
        dt_hr = scenario_config.time_step_hr
        dt_days = dt_hr / 24.0

        # Initialize soil-water bucket state
        soil_texture: SoilTextureClass | None = None
        if inputs.soil_texture_class is not None:
            try:
                soil_texture = SoilTextureClass(inputs.soil_texture_class)
            except ValueError:
                soil_texture = None

        soil_state: SoilWaterState | None = None
        if soil_texture is not None:
            soil_state = initialize_soil_water_state(
                soil_texture,
                soil_depth_m=inputs.soil_depth_m,
                initial_moisture_fraction=inputs.initial_soil_moisture_fraction,
            )

        # Reset all structures for a fresh simulation
        self.registry.reset_all_storage()

        total_rainfall = 0.0
        total_runoff = 0.0
        total_et = 0.0
        total_infiltration = 0.0
        total_evaporation = 0.0
        total_transpiration = 0.0
        total_percolation = 0.0
        total_recharge_m3 = 0.0
        water_balance_errors: list[float] = []
        all_balanced = True
        time_step_results: list[dict[str, Any]] = []
        soil_water_states: list[dict[str, Any]] = []
        percolation_series_mm: list[float] = []
        structure_time_results: dict[str, list[dict[str, Any]]] = {
            sid: [] for sid in self.registry.list()
        }
        missing_steps: list[int] = []

        for step_idx in range(inputs.n_steps):
            # --- Missing data handling ---
            if inputs.is_step_missing(step_idx):
                if inputs.handle_missing == "skip":
                    missing_steps.append(step_idx)
                    # Record missing step but do not advance simulation
                    time_step_results.append({
                        "step": step_idx,
                        "rainfall_mm": None,
                        "et_mm": None,
                        "runoff_mm": None,
                        "infiltration_mm": None,
                        "storage_change_mm": None,
                        "water_balance_error_mm": None,
                        "is_balanced": None,
                        "runoff_m3": None,
                        "missing": True,
                    })
                    soil_water_states.append({
                        "step": step_idx,
                        "soil_moisture_mm": (
                            soil_state.soil_moisture_mm if soil_state else None
                        ),
                        "missing": True,
                    })
                    percolation_series_mm.append(None)
                    continue
                elif inputs.handle_missing == "interpolate":
                    # Simple linear interpolation from neighboring valid steps
                    rainfall = self._interpolate_missing(
                        inputs.rainfall_mm_per_step, step_idx
                    )
                    et = self._interpolate_missing(
                        inputs.evapotranspiration_mm_per_step, step_idx
                    )
                    if rainfall is None or et is None:
                        # Cannot interpolate at boundaries — skip
                        missing_steps.append(step_idx)
                        time_step_results.append({
                            "step": step_idx,
                            "rainfall_mm": None,
                            "et_mm": None,
                            "runoff_mm": None,
                            "infiltration_mm": None,
                            "storage_change_mm": None,
                            "water_balance_error_mm": None,
                            "is_balanced": None,
                            "runoff_m3": None,
                            "missing": True,
                        })
                        continue
                else:
                    raise ValueError(
                        f"Unknown handle_missing strategy: {inputs.handle_missing}"
                    )
            else:
                rainfall = inputs.get_rainfall(step_idx)
                et = inputs.get_et(step_idx)

            rainfall = rainfall * variation

            total_rainfall += rainfall
            total_et += et

            # --- Water balance for this time step ---
            wb = compute_water_balance(rainfall, et, cn)

            total_runoff += wb.runoff_mm
            total_infiltration += wb.infiltration_mm

            water_balance_errors.append(wb.water_balance_error_mm)
            if not wb.is_balanced():
                all_balanced = False

            # --- Soil-water bucket ---
            if soil_state is not None:
                new_state, flux = simulate_soil_water_step(
                    infiltration_mm=wb.infiltration_mm,
                    reference_et_mm=et,
                    crop_coefficient=inputs.crop_coefficient,
                    soil_state=soil_state,
                    percolation_coefficient=inputs.percolation_coefficient,
                    soil_depth_m=inputs.soil_depth_m,
                )
                soil_state = new_state

                total_evaporation += flux.evaporation_mm
                total_transpiration += flux.transpiration_mm
                total_percolation += flux.percolation_mm

                # Percolation to groundwater recharge
                recharge_m3 = percolation_to_recharge_m3(
                    percolation_mm=flux.percolation_mm,
                    area_m2=inputs.catchment_area_m2,
                    recharge_coefficient=inputs.percolation_coefficient,
                )
                total_recharge_m3 += recharge_m3

                soil_water_states.append({
                    "step": step_idx,
                    "soil_moisture_mm": soil_state.soil_moisture_mm,
                    "field_capacity_mm": soil_state.field_capacity_mm,
                    "wilting_point_mm": soil_state.wilting_point_mm,
                    "available_water_mm": soil_state.available_water_mm,
                    "soil_moisture_fraction": soil_state.soil_moisture_fraction,
                    "infiltration_mm": flux.infiltration_mm,
                    "evaporation_mm": flux.evaporation_mm,
                    "transpiration_mm": flux.transpiration_mm,
                    "percolation_mm": flux.percolation_mm,
                    "storage_change_mm": flux.storage_change_mm,
                    "missing": False,
                })
                percolation_series_mm.append(flux.percolation_mm)
            else:
                percolation_series_mm.append(None)

            # --- Runoff volume over catchment ---
            runoff_m3 = mm_to_m3(wb.runoff_mm, inputs.catchment_area_m2)

            # --- Simulate each structure ---
            for structure in [
                self.registry.get(sid) for sid in self.registry.list()
            ]:
                if structure is None:
                    continue
                evap_loss = self._evaporation_loss_m3(structure, dt_hr)
                seep_loss = self._seepage_loss_m3(structure, dt_hr)
                result = structure.simulate_time_step(
                    runoff_m3, dt_hr, evap_loss, seep_loss
                )
                structure_time_results[structure.structure_id].append(
                    result.to_dict()
                )
                # Structure recharge is separate from soil percolation recharge
                # (structure recharge goes to groundwater via infiltration)
                # Note: total_recharge_m3 already includes soil percolation;
                # structure recharge is tracked in structure results.

            time_step_results.append({
                "step": step_idx,
                "rainfall_mm": rainfall,
                "et_mm": et,
                "runoff_mm": wb.runoff_mm,
                "infiltration_mm": wb.infiltration_mm,
                "storage_change_mm": wb.storage_change_mm,
                "water_balance_error_mm": wb.water_balance_error_mm,
                "is_balanced": wb.is_balanced(),
                "runoff_m3": runoff_m3,
                "missing": False,
            })

        # --- Aggregate structure results ---
        structure_results: dict[str, list[dict[str, Any]]] = {}
        total_storage = 0.0
        for sid in self.registry.list():
            struct = self.registry.get(sid)
            if struct is None:
                continue
            structure_results[sid] = structure_time_results.get(sid, [])
            total_storage += struct.current_storage_m3

        # --- Water availability (SIM-005, SIM-006) ---
        # Water available = rainfall - ET (what remains after losses)
        # This is the water that could potentially be harvested or stored
        water_available_mm = total_rainfall - total_et

        # Water availability breakdown
        water_availability = {
            "total_rainfall_mm": total_rainfall,
            "total_et_mm": total_et,
            "water_available_mm": water_available_mm,
            "runoff_fraction_of_available": (
                total_runoff / water_available_mm if water_available_mm > 0 else 0.0
            ),
            "infiltration_fraction_of_available": (
                total_infiltration / water_available_mm if water_available_mm > 0 else 0.0
            ),
            "percolation_fraction_of_available": (
                total_percolation / water_available_mm if water_available_mm > 0 else 0.0
            ),
            "storage_captured_m3": total_storage,
            "groundwater_recharge_m3": total_recharge_m3,
            "n_steps_simulated": inputs.n_steps - len(missing_steps),
            "n_steps_missing": len(missing_steps),
        }

        # AI model integration
        ai_integration: dict[str, Any] = {}
        if ai_model_ids:
            for mid in ai_model_ids:
                ai_integration[mid] = self._integrate_ai_model(mid, inputs)

        max_error = (
            max(abs(e) for e in water_balance_errors if e is not None)
            if water_balance_errors
            else 0.0
        )

        return SimulationOutput(
            scenario_id=scenario_config.scenario_id,
            scenario_type=scenario_config.scenario_type,
            period_start=scenario_config.start_date,
            period_end=scenario_config.end_date,
            total_rainfall_mm=total_rainfall,
            total_runoff_mm=total_runoff,
            total_evapotranspiration_mm=total_et,
            total_infiltration_mm=total_infiltration,
            total_evaporation_mm=total_evaporation,
            total_transpiration_mm=total_transpiration,
            total_percolation_mm=total_percolation,
            total_groundwater_recharge_m3=total_recharge_m3,
            total_storage_m3=total_storage,
            water_available_mm=water_available_mm,
            water_balance_errors_mm=water_balance_errors,
            max_water_balance_error_mm=max_error,
            all_water_balanced=all_balanced,
            structure_results=structure_results,
            time_step_results=time_step_results,
            soil_water_states=soil_water_states,
            percolation_series_mm=percolation_series_mm,
            water_availability=water_availability,
            missing_steps=missing_steps,
            n_missing_steps=len(missing_steps),
            ai_model_integration=ai_integration,
            is_simulated=True,
        )

    def run_scenario(
        self,
        scenario_config: ScenarioConfig,
        inputs: SimulationInputs,
        ai_model_ids: list[str] | None = None,
    ) -> ScenarioResult:
        """Run a scenario and return a ScenarioResult.

        Wrapper around run_simulation that returns the scenario-result
        format used for comparison and reporting.
        """
        output = self.run_simulation(scenario_config, inputs, ai_model_ids)

        # Aggregate per-structure final results
        structure_summaries: list[dict[str, Any]] = []
        for sid in self.registry.list():
            struct = self.registry.get(sid)
            if struct is None:
                continue
            results = output.structure_results.get(sid, [])
            last = results[-1] if results else {}
            structure_summaries.append({
                "structure_id": sid,
                "structure_type": struct.structure_type,
                "final_storage_m3": struct.current_storage_m3,
                "fill_ratio": struct.fill_ratio,
                "capacity_m3": struct.storage_capacity_m3,
                "total_runoff_captured_m3": sum(
                    r.get("runoff_captured_m3", 0) for r in results
                ),
                "total_recharge_m3": sum(
                    r.get("recharge_m3", 0) for r in results
                ),
                "total_infiltration_m3": sum(
                    r.get("infiltration_m3", 0) for r in results
                ),
                "spill_events": sum(
                    1 for r in results if r.get("spill_occurred", False)
                ),
                **last,
            })

        return ScenarioResult(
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
            structure_results=structure_summaries,
            water_balances=output.time_step_results,
            is_simulated=True,
        )

    def compare_scenarios(
        self,
        comparison_id: str,
        results: list[ScenarioResult],
        metric: str = "total_recharge_m3",
    ) -> ScenarioComparison:
        """Compare multiple scenario results by a given metric.

        Used for evaluating water-harvesting alternatives (SIM-003, SIM-004).

        Parameters
        ----------
        comparison_id : str
            Unique comparison identifier.
        results : list of ScenarioResult
            Scenario results to compare.
        metric : str
            Metric to compare (e.g., "total_recharge_m3", "total_storage_m3",
            "total_runoff_mm").

        Returns
        -------
        ScenarioComparison
        Comparison result with best scenario identified.
        """
        if not results:
            raise ValueError("At least one scenario result required")

        best = None
        best_value = None
        for r in results:
            value = getattr(r, metric, None)
            if value is None:
                continue
            if best_value is None or value > best_value:
                best_value = value
                best = r.scenario_id

        return ScenarioComparison(
            comparison_id=comparison_id,
            scenario_results=results,
            metric=metric,
            best_scenario_id=best,
            best_value=best_value,
        )

    def to_dict(self) -> dict[str, Any]:
        """Return engine state as a dictionary."""
        return {
            "structures": self.registry.to_dict(),
            "total_capacity_m3": self.registry.total_capacity_m3(),
        }


# ---------------------------------------------------------------------------
# Convenience: build standard simulation inputs from data sources
# ---------------------------------------------------------------------------


def build_simulation_inputs(
    rainfall_series_mm: list[float | None],
    et_series_mm: list[float | None],
    soil_group: SoilGroup,
    land_use: str,
    catchment_area_m2: float,
    time_step_hr: float = 24.0,
    cn_value: float | None = None,
    groundwater_depth_m: float | None = None,
    soil_texture_class: str | None = None,
    crop_coefficient: float = DEFAULT_CROP_COEFFICIENT,
    percolation_coefficient: float = DEFAULT_PERCOLATION_COEFFICIENT,
    soil_depth_m: float = DEFAULT_SOIL_DEPTH_M,
    initial_soil_moisture_fraction: float = 0.5,
    handle_missing: str = "skip",
) -> SimulationInputs:
    """Build SimulationInputs from raw data series.

    This is the connection point between preprocessed data from the six
    original sources and the simulation engine.

    Parameters
    ----------
    rainfall_series_mm : list of float or None
        Rainfall depths per time step [mm]. None indicates missing data.
    et_series_mm : list of float or None
        Evapotranspiration depths per time step [mm]. None indicates missing.
    soil_group : SoilGroup
        SCS hydrologic soil group (from NBSS&LUP).
    land_use : str
        Land use category (from Bhuvan NRSC).
    catchment_area_m2 : float
        Catchment area [m²] (from SRTM DEM / watershed boundary).
    time_step_hr : float
        Time step in hours.
    cn_value : float, optional
        Override Curve Number. If None, looked up from soil + land use.
    groundwater_depth_m : float, optional
        Depth to groundwater [m] (from CGWB).
    soil_texture_class : str, optional
        USDA soil texture class (for soil-water bucket). Examples: "loam",
        "sandy_loam", "clay". If None, soil-water bucket is not used.
    crop_coefficient : float
        Crop coefficient Kc (dimensionless). Default 0.6 (assumed — FAO-56).
    percolation_coefficient : float
        Fraction of excess soil moisture percolating per step (0-1).
        Default 0.3 (assumed — Todd & Mays, 2005).
    soil_depth_m : float
        Soil layer depth [m]. Default 1.0 (assumed).
    initial_soil_moisture_fraction : float
        Initial SM as fraction of available water (0-1). Default 0.5.
    handle_missing : str
        How to handle missing data: "skip" (skip time step) or
        "interpolate" (linear interpolation). Default "skip".

    Returns
    -------
    SimulationInputs
    """
    return SimulationInputs(
        rainfall_mm_per_step=rainfall_series_mm,
        evapotranspiration_mm_per_step=et_series_mm,
        soil_group=soil_group,
        land_use=land_use,
        catchment_area_m2=catchment_area_m2,
        cn_value=cn_value,
        groundwater_depth_m=groundwater_depth_m,
        time_step_hr=time_step_hr,
        soil_texture_class=soil_texture_class,
        crop_coefficient=crop_coefficient,
        percolation_coefficient=percolation_coefficient,
        soil_depth_m=soil_depth_m,
        initial_soil_moisture_fraction=initial_soil_moisture_fraction,
        handle_missing=handle_missing,
    )
