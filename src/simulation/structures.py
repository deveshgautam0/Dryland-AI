#!/usr/bin/env python3
"""
Water-harvesting structure simulation components.

Represents check dams and farm ponds (the structures specified in SIM-001
and SIM-002 of the requirements matrix) with their relevant parameters:
storage capacity, catchment area, runoff contribution, infiltration,
percolation behaviour, water losses, recharge contribution, and construction
constraints.

Each structure type has:
- Storage capacity [m³] — maximum volume the structure can hold
- Catchment area [m²] — area draining to the structure
- Runoff contribution [m³] — runoff captured from the catchment
- Infiltration/percolation [m³] — water lost to soil infiltration
- Water losses [m³] — evaporation and seepage losses
- Recharge contribution [m³] — groundwater recharge from infiltration
- Design constraints — height, width, dimensions, cost, design life

All structure parameters classified by origin (measured/derived/calibrated/
assumed) with sources documented.

CRITICAL: No fabricated calibrated parameters. Assumed parameters clearly
documented. Simulated outputs distinguished from observed measurements.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.simulation.water_balance import (
    DEFAULT_CHECK_DAM_TRAP_EFFICIENCY,
    DEFAULT_CONTOUR_TRENCH_INFILTRATION_RATE_MM_HR,
    DEFAULT_FARM_POND_FILL_FACTOR,
    DEFAULT_PERCOLATION_TANK_FILL_FACTOR,
    DEFAULT_RECHARGE_COEFFICIENT,
    DEFAULT_TRENCH_SIDE_SLOPE,
    ParameterOrigin,
    StructureParameters,
    StructureResult,
    check_dam_storage_m3,
    contour_trench_storage_m3,
    estimate_recharge_m3,
    farm_pond_storage_m3,
    m3_to_mm,
    mm_to_m3,
    percolation_tank_storage_m3,
)


# ---------------------------------------------------------------------------
# Base structure class
# ---------------------------------------------------------------------------


class WaterHarvestingStructure:
    """Base class for water-harvesting structures.

    Provides common interface for simulating structure behaviour during a
    simulation time step. Subclasses implement structure-specific storage,
    capture, and loss calculations.

    Attributes
    ----------
    params : StructureParameters
        Structure parameters with origin classifications and sources.
    current_storage_m3 : float
        Current volume of water stored in the structure [m³].
    """

    def __init__(self, params: StructureParameters) -> None:
        validation_errors = params.validate()
        if validation_errors:
            raise ValueError(
                f"Invalid structure parameters: {'; '.join(validation_errors)}"
            )
        self.params = params
        self.current_storage_m3 = 0.0

    @property
    def structure_id(self) -> str:
        """Return the structure identifier."""
        return self.params.structure_id

    @property
    def structure_type(self) -> str:
        """Return the structure type."""
        return self.params.structure_type

    @property
    def storage_capacity_m3(self) -> float:
        """Return the structure storage capacity [m³]."""
        return self.params.storage_capacity_m3

    @property
    def catchment_area_m2(self) -> float:
        """Return the catchment area [m²]."""
        return self.params.catchment_area_m2

    @property
    def is_full(self) -> bool:
        """Check if structure is at storage capacity."""
        return self.current_storage_m3 >= self.params.storage_capacity_m3

    @property
    def available_capacity_m3(self) -> float:
        """Return remaining storage capacity [m³]."""
        return max(0.0, self.params.storage_capacity_m3 - self.current_storage_m3)

    @property
    def fill_ratio(self) -> float:
        """Return current fill ratio (0-1)."""
        if self.params.storage_capacity_m3 <= 0:
            return 0.0
        return min(1.0, self.current_storage_m3 / self.params.storage_capacity_m3)

    def reset_storage(self) -> None:
        """Reset stored water to zero."""
        self.current_storage_m3 = 0.0

    def to_dict(self) -> dict[str, Any]:
        """Return structure parameters and state as a dictionary."""
        return {
            "structure_id": self.params.structure_id,
            "structure_type": self.params.structure_type,
            "catchment_area_m2": self.params.catchment_area_m2,
            "storage_capacity_m3": self.params.storage_capacity_m3,
            "height_m": self.params.height_m,
            "width_m": self.params.width_m,
            "length_m": self.params.length_m,
            "depth_m": self.params.depth_m,
            "surface_area_m2": self.params.surface_area_m2,
            "trap_efficiency": self.params.trap_efficiency,
            "fill_factor": self.params.fill_factor,
            "infiltration_rate_mm_hr": self.params.infiltration_rate_mm_hr,
            "recharge_coefficient": self.params.recharge_coefficient,
            "evaporation_loss_mm_day": self.params.evaporation_loss_mm_day,
            "seepage_loss_mm_day": self.params.seepage_loss_mm_day,
            "construction_cost_inr": self.params.construction_cost_inr,
            "maintenance_cost_inr_year": self.params.maintenance_cost_inr_year,
            "design_life_years": self.params.design_life_years,
            "parameter_origin": {
                k: v.value for k, v in self.params.parameter_origin.items()
            },
            "parameter_sources": self.params.parameter_sources,
            "current_storage_m3": self.current_storage_m3,
            "fill_ratio": self.fill_ratio,
        }


# ---------------------------------------------------------------------------
# Check Dam
# ---------------------------------------------------------------------------


class CheckDam(WaterHarvestingStructure):
    """Check dam structure for water-harvesting simulation.

    A check dam is a small barrier constructed across a drainage channel to
    reduce runoff velocity, capture sediment, and create temporary storage
    that infiltrates to recharge groundwater.

    Parameters (from SIM-001 requirements):
    - Storage capacity [m³]
    - Catchment area [m²]
    - Runoff contribution [m³]
    - Infiltration/percolation behaviour
    - Water losses (evaporation, seepage)
    - Recharge contribution [m³]
    - Design constraints (height, width, cost, design life)

    Storage estimate uses empirical area-height relationship
    (ICAR-CRIDA, 2010).
    """

    def simulate_time_step(
        self,
        runoff_m3: float,
        duration_hr: float,
        evaporation_loss_m3: float = 0.0,
        seepage_loss_m3: float = 0.0,
    ) -> StructureResult:
        """Simulate one time step of check dam operation.

        Parameters
        ----------
        runoff_m3 : float
        Runoff volume entering the structure in m³.
        duration_hr : float
        Duration of the time step in hours.
        evaporation_loss_m3 : float
        Evaporation loss volume in m³ (default 0).
        seepage_loss_m3 : float
        Seepage loss volume in m³ (default 0).

        Returns
        -------
        StructureResult
        Simulation result for this time step.
        """
        if runoff_m3 < 0:
            raise ValueError("Runoff must be non-negative")
        if duration_hr < 0:
            raise ValueError("Duration must be non-negative")
        if evaporation_loss_m3 < 0:
            raise ValueError("Evaporation loss must be non-negative")
        if seepage_loss_m3 < 0:
            raise ValueError("Seepage loss must be non-negative")

        trap_eff = self.params.trap_efficiency
        if trap_eff is None:
            trap_eff = DEFAULT_CHECK_DAM_TRAP_EFFICIENCY

        # Runoff captured by the structure (trap efficiency applied)
        runoff_captured_m3 = runoff_m3 * trap_eff

        # Available capacity
        available = self.available_capacity_m3

        # Storage used (limited by available capacity and captured runoff)
        storage_used_m3 = min(runoff_captured_m3, available)

        # Overflow if captured runoff exceeds available capacity
        overflow_m3 = max(0.0, runoff_captured_m3 - available)

        # Spill occurred if any overflow
        spill_occurred = overflow_m3 > 0

        # Update storage
        self.current_storage_m3 += storage_used_m3
        storage_remaining_m3 = self.current_storage_m3

        # Infiltration from stored water
        infiltration_rate = self.params.infiltration_rate_mm_hr
        if infiltration_rate is not None:
            # Convert mm/hr over catchment area to m³ for this time step
            infiltration_m3 = mm_to_m3(
                infiltration_rate * duration_hr, self.params.catchment_area_m2
            )
            # Cannot infiltrate more than stored
            infiltration_m3 = min(infiltration_m3, self.current_storage_m3)
        else:
            infiltration_m3 = 0.0

        # Apply losses (evaporation + seepage) from storage
        total_losses_m3 = evaporation_loss_m3 + seepage_loss_m3
        losses_applied_m3 = min(total_losses_m3, self.current_storage_m3)
        self.current_storage_m3 -= losses_applied_m3

        # Recharge from infiltration
        recharge_coeff = self.params.recharge_coefficient
        if recharge_coeff is None:
            recharge_coeff = DEFAULT_RECHARGE_COEFFICIENT
        recharge_m3 = infiltration_m3 * recharge_coeff

        # Capacity utilisation
        capacity_utilisation = self.fill_ratio

        return StructureResult(
            structure_id=self.params.structure_id,
            structure_type=self.params.structure_type,
            runoff_captured_m3=runoff_captured_m3,
            storage_used_m3=storage_used_m3,
            storage_remaining_m3=storage_remaining_m3,
            infiltration_m3=infiltration_m3,
            recharge_m3=recharge_m3,
            evaporation_loss_m3=evaporation_loss_m3,
            overflow_m3=overflow_m3,
            spill_occurred=spill_occurred,
            capacity_utilisation=capacity_utilisation,
        )


# ---------------------------------------------------------------------------
# Farm Pond
# ---------------------------------------------------------------------------


class FarmPond(WaterHarvestingStructure):
    """Farm pond structure for water-harvesting simulation.

    A farm pond is an excavated or embankment water storage structure that
    collects runoff for irrigation and groundwater recharge.

    Parameters (from SIM-002 requirements):
    - Storage capacity [m³]
    - Catchment area [m²]
    - Runoff contribution [m³]
    - Infiltration/percolation behaviour
    - Water losses (evaporation, seepage)
    - Recharge contribution [m³]
    - Design constraints (surface area, depth, cost, design life)

    Storage estimate uses prismoidal approximation (ICAR-CRIDA, 2012).
    """

    def simulate_time_step(
        self,
        runoff_m3: float,
        duration_hr: float,
        evaporation_loss_m3: float = 0.0,
        seepage_loss_m3: float = 0.0,
    ) -> StructureResult:
        """Simulate one time step of farm pond operation.

        Parameters
        ----------
        runoff_m3 : float
        Runoff volume entering the structure in m³.
        duration_hr : float
        Duration of the time step in hours.
        evaporation_loss_m3 : float
        Evaporation loss volume in m³ (default 0).
        seepage_loss_m3 : float
        Seepage loss volume in m³ (default 0).

        Returns
        -------
        StructureResult
        Simulation result for this time step.
        """
        if runoff_m3 < 0:
            raise ValueError("Runoff must be non-negative")
        if duration_hr < 0:
            raise ValueError("Duration must be non-negative")
        if evaporation_loss_m3 < 0:
            raise ValueError("Evaporation loss must be non-negative")
        if seepage_loss_m3 < 0:
            raise ValueError("Seepage loss must be non-negative")

        fill_factor = self.params.fill_factor
        if fill_factor is None:
            fill_factor = DEFAULT_FARM_POND_FILL_FACTOR

        # Effective capacity accounts for fill factor
        effective_capacity_m3 = self.params.storage_capacity_m3 * fill_factor
        available = max(0.0, effective_capacity_m3 - self.current_storage_m3)

        # All runoff captured (ponds typically capture nearly all inflow)
        runoff_captured_m3 = runoff_m3

        # Storage used (limited by effective capacity)
        storage_used_m3 = min(runoff_captured_m3, available)

        # Overflow if captured exceeds available
        overflow_m3 = max(0.0, runoff_captured_m3 - available)
        spill_occurred = overflow_m3 > 0

        # Update storage
        self.current_storage_m3 += storage_used_m3
        storage_remaining_m3 = self.current_storage_m3

        # Infiltration from stored water (through pond bottom)
        infiltration_rate = self.params.infiltration_rate_mm_hr
        if infiltration_rate is not None and self.params.surface_area_m2 is not None:
            infiltration_m3 = mm_to_m3(
                infiltration_rate * duration_hr,
                self.params.surface_area_m2,
            )
            infiltration_m3 = min(infiltration_m3, self.current_storage_m3)
        else:
            infiltration_m3 = 0.0

        # Apply losses
        total_losses_m3 = evaporation_loss_m3 + seepage_loss_m3
        losses_applied_m3 = min(total_losses_m3, self.current_storage_m3)
        self.current_storage_m3 -= losses_applied_m3

        # Recharge from infiltration
        recharge_coeff = self.params.recharge_coefficient
        if recharge_coeff is None:
            recharge_coeff = DEFAULT_RECHARGE_COEFFICIENT
        recharge_m3 = infiltration_m3 * recharge_coeff

        # Capacity utilisation relative to effective capacity
        capacity_utilisation = (
            self.current_storage_m3 / effective_capacity_m3
            if effective_capacity_m3 > 0 else 0.0
        )
        capacity_utilisation = min(1.0, max(0.0, capacity_utilisation))

        return StructureResult(
            structure_id=self.params.structure_id,
            structure_type=self.params.structure_type,
            runoff_captured_m3=runoff_captured_m3,
            storage_used_m3=storage_used_m3,
            storage_remaining_m3=storage_remaining_m3,
            infiltration_m3=infiltration_m3,
            recharge_m3=recharge_m3,
            evaporation_loss_m3=evaporation_loss_m3,
            overflow_m3=overflow_m3,
            spill_occurred=spill_occurred,
            capacity_utilisation=capacity_utilisation,
        )


# ---------------------------------------------------------------------------
# Contour Trench
# ---------------------------------------------------------------------------


class ContourTrench(WaterHarvestingStructure):
    """Contour trench structure for water-harvesting simulation.

    A contour trench is a trench dug along contour lines to intercept runoff,
    reduce flow velocity, and promote infiltration into the soil. Contour
    trenches are typically small, distributed structures used in dryland
    areas for soil and water conservation.

    Parameters (from SIM requirements):
    - Storage capacity [m³] — trench volume
    - Catchment area [m²] — area draining to the trench
    - Runoff contribution [m³] — runoff intercepted by trench
    - Infiltration/percolation behaviour — through trench bottom and sides
    - Water losses — minimal evaporation (small surface area)
    - Recharge contribution [m³] — groundwater recharge from infiltration
    - Design constraints — trench dimensions, side slope

    Storage estimate uses trapezoidal cross-section area × length
    (ICAR-CRIDA, 2015).

    Infiltration occurs through trench bottom surface area and side wall
    area exposed to stored water.
    """

    def simulate_time_step(
        self,
        runoff_m3: float,
        duration_hr: float,
        evaporation_loss_m3: float = 0.0,
        seepage_loss_m3: float = 0.0,
    ) -> StructureResult:
        """Simulate one time step of contour trench operation.

        Parameters
        ----------
        runoff_m3 : float
            Runoff volume entering the trench in m³.
        duration_hr : float
            Duration of the time step in hours.
        evaporation_loss_m3 : float
            Evaporation loss volume in m³ (default 0).
        seepage_loss_m3 : float
            Seepage loss volume in m³ (default 0).

        Returns
        -------
        StructureResult
            Simulation result for this time step.
        """
        if runoff_m3 < 0:
            raise ValueError("Runoff must be non-negative")
        if duration_hr < 0:
            raise ValueError("Duration must be non-negative")
        if evaporation_loss_m3 < 0:
            raise ValueError("Evaporation loss must be non-negative")
        if seepage_loss_m3 < 0:
            raise ValueError("Seepage loss must be non-negative")

        # Contour trenches capture essentially all incoming runoff
        # (they are small, distributed interception structures)
        runoff_captured_m3 = runoff_m3

        # Available capacity
        available = self.available_capacity_m3

        # Storage used (limited by available capacity)
        storage_used_m3 = min(runoff_captured_m3, available)

        # Overflow if captured runoff exceeds capacity
        overflow_m3 = max(0.0, runoff_captured_m3 - available)
        spill_occurred = overflow_m3 > 0

        # Update storage
        self.current_storage_m3 += storage_used_m3
        storage_remaining_m3 = self.current_storage_m3

        # Infiltration through trench bottom and side surfaces
        infiltration_rate = self.params.infiltration_rate_mm_hr
        if infiltration_rate is not None:
            # Compute wetted surface area from current storage depth
            # For a trapezoidal trench, estimate surface area from storage
            trench_params = self.params
            top_width = trench_params.width_m or 1.0
            bottom_width = trench_params.length_m or 0.5  # use length as proxy
            depth = trench_params.depth_m or 1.0
            length = trench_params.surface_area_m2 or 100.0  # use surface_area as length proxy

            # Cross-section dimensions
            cross_area = (top_width + bottom_width) / 2.0 * depth
            if cross_area > 0:
                current_depth = min(
                    depth,
                    self.current_storage_m3 / (cross_area / depth * length)
                    if cross_area / depth * length > 0 else depth,
                )
                # Wetted perimeter approximation
                side_slope = trench_params.height_m or DEFAULT_TRENCH_SIDE_SLOPE
                wetted_width = bottom_width + 2 * side_slope * current_depth
                bottom_area = bottom_width * length
                side_area = 2 * length * (current_depth**2 + (side_slope * current_depth) ** 2) ** 0.5
                wetted_area_m2 = bottom_area + side_area
            else:
                wetted_area_m2 = 0.0

            infiltration_depth_mm = infiltration_rate * duration_hr
            infiltration_m3 = mm_to_m3(infiltration_depth_mm, wetted_area_m2)
            infiltration_m3 = min(infiltration_m3, self.current_storage_m3)
        else:
            infiltration_m3 = 0.0

        # Apply losses (evaporation + seepage) from storage
        total_losses_m3 = evaporation_loss_m3 + seepage_loss_m3
        losses_applied_m3 = min(total_losses_m3, self.current_storage_m3)
        self.current_storage_m3 -= losses_applied_m3

        # Recharge from infiltration
        recharge_coeff = self.params.recharge_coefficient
        if recharge_coeff is None:
            recharge_coeff = DEFAULT_RECHARGE_COEFFICIENT
        recharge_m3 = infiltration_m3 * recharge_coeff

        # Capacity utilisation
        capacity_utilisation = self.fill_ratio

        return StructureResult(
            structure_id=self.params.structure_id,
            structure_type=self.params.structure_type,
            runoff_captured_m3=runoff_captured_m3,
            storage_used_m3=storage_used_m3,
            storage_remaining_m3=storage_remaining_m3,
            infiltration_m3=infiltration_m3,
            recharge_m3=recharge_m3,
            evaporation_loss_m3=evaporation_loss_m3,
            overflow_m3=overflow_m3,
            spill_occurred=spill_occurred,
            capacity_utilisation=capacity_utilisation,
        )


# ---------------------------------------------------------------------------
# Percolation Tank
# ---------------------------------------------------------------------------


class PercolationTank(WaterHarvestingStructure):
    """Percolation tank structure for water-harvesting simulation.

    A percolation tank is a larger storage structure designed primarily for
    groundwater recharge. It collects runoff and allows it to percolate
    through the tank bottom to recharge the aquifer. Percolation tanks are
    typically larger than farm ponds and have less emphasis on direct
    water storage for use.

    Parameters (from SIM requirements):
    - Storage capacity [m³] — tank volume
    - Catchment area [m²] — area draining to the tank
    - Runoff contribution [m³] — runoff captured by tank
    - Infiltration/percolation behaviour — through tank bottom
    - Water losses — evaporation from surface, seepage
    - Recharge contribution [m³] — groundwater recharge from infiltration
    - Design constraints — surface area, depth, fill factor

    Storage estimate uses prismoidal approximation (ICAR-CRIDA, 2010).

    Percolation tanks prioritize recharge over storage — water is allowed
    to infiltrate quickly to recharge groundwater.
    """

    def simulate_time_step(
        self,
        runoff_m3: float,
        duration_hr: float,
        evaporation_loss_m3: float = 0.0,
        seepage_loss_m3: float = 0.0,
    ) -> StructureResult:
        """Simulate one time step of percolation tank operation.

        Parameters
        ----------
        runoff_m3 : float
            Runoff volume entering the tank in m³.
        duration_hr : float
            Duration of the time step in hours.
        evaporation_loss_m3 : float
            Evaporation loss volume in m³ (default 0).
        seepage_loss_m3 : float
            Seepage loss volume in m³ (default 0).

        Returns
        -------
        StructureResult
            Simulation result for this time step.
        """
        if runoff_m3 < 0:
            raise ValueError("Runoff must be non-negative")
        if duration_hr < 0:
            raise ValueError("Duration must be non-negative")
        if evaporation_loss_m3 < 0:
            raise ValueError("Evaporation loss must be non-negative")
        if seepage_loss_m3 < 0:
            raise ValueError("Seepage loss must be non-negative")

        fill_factor = self.params.fill_factor
        if fill_factor is None:
            fill_factor = DEFAULT_PERCOLATION_TANK_FILL_FACTOR

        # Effective capacity accounts for fill factor
        effective_capacity_m3 = self.params.storage_capacity_m3 * fill_factor
        available = max(0.0, effective_capacity_m3 - self.current_storage_m3)

        # Percolation tanks capture essentially all incoming runoff
        runoff_captured_m3 = runoff_m3

        # Storage used (limited by effective capacity)
        storage_used_m3 = min(runoff_captured_m3, available)

        # Overflow if captured exceeds available
        overflow_m3 = max(0.0, runoff_captured_m3 - available)
        spill_occurred = overflow_m3 > 0

        # Update storage
        self.current_storage_m3 += storage_used_m3
        storage_remaining_m3 = self.current_storage_m3

        # Infiltration through tank bottom surface
        infiltration_rate = self.params.infiltration_rate_mm_hr
        if infiltration_rate is not None and self.params.surface_area_m2 is not None:
            infiltration_m3 = mm_to_m3(
                infiltration_rate * duration_hr,
                self.params.surface_area_m2,
            )
            infiltration_m3 = min(infiltration_m3, self.current_storage_m3)
        else:
            infiltration_m3 = 0.0

        # Apply losses
        total_losses_m3 = evaporation_loss_m3 + seepage_loss_m3
        losses_applied_m3 = min(total_losses_m3, self.current_storage_m3)
        self.current_storage_m3 -= losses_applied_m3

        # Recharge from infiltration
        recharge_coeff = self.params.recharge_coefficient
        if recharge_coeff is None:
            recharge_coeff = DEFAULT_RECHARGE_COEFFICIENT
        recharge_m3 = infiltration_m3 * recharge_coeff

        # Capacity utilisation relative to effective capacity
        capacity_utilisation = (
            self.current_storage_m3 / effective_capacity_m3
            if effective_capacity_m3 > 0 else 0.0
        )
        capacity_utilisation = min(1.0, max(0.0, capacity_utilisation))

        return StructureResult(
            structure_id=self.params.structure_id,
            structure_type=self.params.structure_type,
            runoff_captured_m3=runoff_captured_m3,
            storage_used_m3=storage_used_m3,
            storage_remaining_m3=storage_remaining_m3,
            infiltration_m3=infiltration_m3,
            recharge_m3=recharge_m3,
            evaporation_loss_m3=evaporation_loss_m3,
            overflow_m3=overflow_m3,
            spill_occurred=spill_occurred,
            capacity_utilisation=capacity_utilisation,
        )


# ---------------------------------------------------------------------------
# Structure factory
# ---------------------------------------------------------------------------


def create_check_dam(
    structure_id: str,
    catchment_area_m2: float,
    dam_height_m: float,
    trap_efficiency: float | None = None,
    infiltration_rate_mm_hr: float | None = None,
    recharge_coefficient: float | None = None,
    evaporation_loss_mm_day: float | None = None,
    seepage_loss_mm_day: float | None = None,
    construction_cost_inr: float | None = None,
    maintenance_cost_inr_year: float | None = None,
    design_life_years: int | None = None,
    width_m: float | None = None,
    length_m: float | None = None,
    ) -> CheckDam:
    """Create a CheckDam with estimated storage capacity.

    Storage capacity estimated from catchment area and dam height using
    empirical relationship (ICAR-CRIDA, 2010).

    Parameters
    ----------
    structure_id : str
        Unique structure identifier.
    catchment_area_m2 : float
        Catchment area draining to the check dam [m²].
    dam_height_m : float
        Dam height [m].
    trap_efficiency : float, optional
        Fraction of runoff retained (0-1). Default uses assumed value.
    infiltration_rate_mm_hr : float, optional
        Infiltration rate through structure base [mm/hr].
    recharge_coefficient : float, optional
        Fraction of infiltration reaching groundwater (0-1).
    evaporation_loss_mm_day : float, optional
        Evaporation loss rate [mm/day].
    seepage_loss_mm_day : float, optional
        Seepage loss rate [mm/day].
    construction_cost_inr : float, optional
        Construction cost in Indian Rupees.
    maintenance_cost_inr_year : float, optional
        Annual maintenance cost in INR.
    design_life_years : int, optional
        Design life in years.
    width_m : float, optional

    Raises
    ------
    ValueError
        If catchment_area_m2 or dam_height_m is not positive.
    """
    if catchment_area_m2 <= 0:
        raise ValueError(
            f"catchment_area_m2 must be positive, got {catchment_area_m2}"
        )
    if dam_height_m <= 0:
        raise ValueError(
            f"dam_height_m must be positive, got {dam_height_m}"
        )
    storage_m3 = check_dam_storage_m3(
        catchment_area_m2, dam_height_m,
        trap_efficiency if trap_efficiency is not None
        else DEFAULT_CHECK_DAM_TRAP_EFFICIENCY,
    )

    params = StructureParameters(
        structure_id=structure_id,
        structure_type="check_dam",
        catchment_area_m2=catchment_area_m2,
        storage_capacity_m3=storage_m3,
        height_m=dam_height_m,
        width_m=width_m,
        length_m=length_m,
        trap_efficiency=trap_efficiency,
        infiltration_rate_mm_hr=infiltration_rate_mm_hr,
        recharge_coefficient=recharge_coefficient,
        evaporation_loss_mm_day=evaporation_loss_mm_day,
        seepage_loss_mm_day=seepage_loss_mm_day,
        construction_cost_inr=construction_cost_inr,
        maintenance_cost_inr_year=maintenance_cost_inr_year,
        design_life_years=design_life_years,
        parameter_origin={
            "catchment_area_m2": ParameterOrigin.DERIVED,
            "storage_capacity_m3": ParameterOrigin.ASSUMED,
            "dam_height_m": ParameterOrigin.ASSUMED,
            "trap_efficiency": ParameterOrigin.ASSUMED,
            "recharge_coefficient": ParameterOrigin.ASSUMED,
        },
        parameter_sources={
            "storage_capacity_m3": (
                "ICAR-CRIDA, Rainwater Harvesting and Reuse (2010) — "
                "empirical area-height relationship"
            ),
            "trap_efficiency": (
                "ICAR-CRIDA, Rainwater Harvesting and Reuse (2010) — "
                "typical range 0.4-0.8, assumed 0.6"
            ),
            "recharge_coefficient": (
                "Todd & Mays (2005), Groundwater Hydrology — "
                "typical range 0.1-0.5, assumed 0.3"
            ),
        },
    )
    return CheckDam(params)


def create_farm_pond(
    structure_id: str,
    surface_area_m2: float,
    average_depth_m: float,
    fill_factor: float | None = None,
    infiltration_rate_mm_hr: float | None = None,
    recharge_coefficient: float | None = None,
    evaporation_loss_mm_day: float | None = None,
    seepage_loss_mm_day: float | None = None,
    construction_cost_inr: float | None = None,
    maintenance_cost_inr_year: float | None = None,
    design_life_years: int | None = None,
    depth_m: float | None = None,
    length_m: float | None = None,
    width_m: float | None = None,
) -> FarmPond:
    """Create a FarmPond with estimated storage capacity.

    Storage capacity estimated using prismoidal approximation
    (ICAR-CRIDA, 2012).

    Parameters
    ----------
    structure_id : str
        Unique structure identifier.
    surface_area_m2 : float
        Pond surface area at full supply [m²].
    average_depth_m : float
        Average pond depth [m].
    fill_factor : float, optional
        Fraction of geometric capacity usable (0-1). Default uses assumed value.
    infiltration_rate_mm_hr : float, optional
        Infiltration rate through pond bottom [mm/hr].
    recharge_coefficient : float, optional
        Fraction of infiltration reaching groundwater (0-1).
    evaporation_loss_mm_day : float, optional
        Evaporation loss rate [mm/day].
    seepage_loss_mm_day : float, optional
        Seepage loss rate [mm/day].
    construction_cost_inr : float, optional
        Construction cost in INR.
    maintenance_cost_inr_year : float, optional
        Annual maintenance cost in INR.
    design_life_years : int, optional
        Design life in years.
    depth_m : float, optional
        Maximum depth [m] (alias for average_depth_m if not provided).
    length_m : float, optional
        Pond length [m].
    width_m : float, optional
        Pond width [m].

    Returns
    -------
    FarmPond
        Configured farm pond structure.
    """
    storage_m3 = farm_pond_storage_m3(
        surface_area_m2,
        average_depth_m,
        fill_factor if fill_factor is not None else DEFAULT_FARM_POND_FILL_FACTOR,
    )

    params = StructureParameters(
        structure_id=structure_id,
        structure_type="farm_pond",
        catchment_area_m2=surface_area_m2,
        storage_capacity_m3=storage_m3,
        surface_area_m2=surface_area_m2,
        depth_m=depth_m or average_depth_m,
        length_m=length_m,
        width_m=width_m,
        fill_factor=fill_factor,
        infiltration_rate_mm_hr=infiltration_rate_mm_hr,
        recharge_coefficient=recharge_coefficient,
        evaporation_loss_mm_day=evaporation_loss_mm_day,
        seepage_loss_mm_day=seepage_loss_mm_day,
        construction_cost_inr=construction_cost_inr,
        maintenance_cost_inr_year=maintenance_cost_inr_year,
        design_life_years=design_life_years,
        parameter_origin={
            "surface_area_m2": ParameterOrigin.DERIVED,
            "storage_capacity_m3": ParameterOrigin.ASSUMED,
            "average_depth_m": ParameterOrigin.ASSUMED,
            "fill_factor": ParameterOrigin.ASSUMED,
            "recharge_coefficient": ParameterOrigin.ASSUMED,
        },
        parameter_sources={
            "storage_capacity_m3": (
                "ICAR-CRIDA, Farm Pond Technology (2012) — "
                "prismoidal approximation with fill factor"
            ),
            "fill_factor": (
                "ICAR-CRIDA, Farm Pond Technology (2012) — "
                "typical range 0.6-0.9, assumed 0.75"
            ),
            "recharge_coefficient": (
                "Todd & Mays (2005), Groundwater Hydrology — "
                "typical range 0.1-0.5, assumed 0.3"
            ),
        },
    )
    return FarmPond(params)


def create_contour_trench(
    structure_id: str,
    trench_length_m: float,
    top_width_m: float,
    bottom_width_m: float,
    depth_m: float,
    catchment_area_m2: float | None = None,
    infiltration_rate_mm_hr: float | None = None,
    recharge_coefficient: float | None = None,
    evaporation_loss_mm_day: float | None = None,
    seepage_loss_mm_day: float | None = None,
    construction_cost_inr: float | None = None,
    maintenance_cost_inr_year: float | None = None,
    design_life_years: int | None = None,
    width_m: float | None = None,
    length_m: float | None = None,
) -> ContourTrench:
    """Create a ContourTrench with estimated storage capacity.

    Storage capacity estimated from trench dimensions using trapezoidal
    cross-section area × length (ICAR-CRIDA, 2015).

    Parameters
    ----------
    structure_id : str
        Unique structure identifier.
    trench_length_m : float
        Total trench length in m.
    top_width_m : float
        Top width of trench in m.
    bottom_width_m : float
        Bottom width of trench in m.
    depth_m : float
        Trench depth in m.
    catchment_area_m2 : float, optional
        Catchment area draining to the trench [m²]. If None, estimated
        from trench length and a typical contributing width.
    infiltration_rate_mm_hr : float, optional
        Infiltration rate through trench bottom and sides [mm/hr].
    recharge_coefficient : float, optional
        Fraction of infiltration reaching groundwater (0-1).
    evaporation_loss_mm_day : float, optional
        Evaporation loss rate [mm/day].
    seepage_loss_mm_day : float, optional
        Seepage loss rate [mm/day].
    construction_cost_inr : float, optional
        Construction cost in Indian Rupees.
    maintenance_cost_inr_year : float, optional
        Annual maintenance cost in INR.
    design_life_years : int, optional
        Design life in years.
    width_m : float, optional
        Trench top width [m] (alias for top_width_m).
    length_m : float, optional
        Trench length [m] (alias for trench_length_m).

    Returns
    -------
    ContourTrench
        Configured contour trench structure.
    """
    storage_m3 = contour_trench_storage_m3(
        trench_length_m, top_width_m, bottom_width_m, depth_m
    )

    if catchment_area_m2 is None:
        # Estimate catchment area from trench length × typical contributing width
        catchment_area_m2 = trench_length_m * 10.0  # 10 m contributing width per m of trench

    params = StructureParameters(
        structure_id=structure_id,
        structure_type="contour_trench",
        catchment_area_m2=catchment_area_m2,
        storage_capacity_m3=storage_m3,
        height_m=depth_m,
        width_m=width_m or top_width_m,
        length_m=length_m or trench_length_m,
        depth_m=depth_m,
        surface_area_m2=bottom_width_m * trench_length_m,
        infiltration_rate_mm_hr=infiltration_rate_mm_hr,
        recharge_coefficient=recharge_coefficient,
        evaporation_loss_mm_day=evaporation_loss_mm_day,
        seepage_loss_mm_day=seepage_loss_mm_day,
        construction_cost_inr=construction_cost_inr,
        maintenance_cost_inr_year=maintenance_cost_inr_year,
        design_life_years=design_life_years,
        parameter_origin={
            "catchment_area_m2": ParameterOrigin.DERIVED,
            "storage_capacity_m3": ParameterOrigin.ASSUMED,
            "trench_length_m": ParameterOrigin.ASSUMED,
            "top_width_m": ParameterOrigin.ASSUMED,
            "bottom_width_m": ParameterOrigin.ASSUMED,
            "depth_m": ParameterOrigin.ASSUMED,
            "infiltration_rate_mm_hr": ParameterOrigin.ASSUMED,
            "recharge_coefficient": ParameterOrigin.ASSUMED,
        },
        parameter_sources={
            "storage_capacity_m3": (
                "ICAR-CRIDA, Soil and Water Conservation Structures (2015) — "
                "trapezoidal cross-section area × trench length"
            ),
            "infiltration_rate_mm_hr": (
                "ICAR-CRIDA, Soil and Water Conservation Structures (2015) — "
                "typical range 2-10 mm/hr for dryland soils, assumed 5.0"
            ),
            "recharge_coefficient": (
                "Todd & Mays (2005), Groundwater Hydrology — "
                "typical range 0.1-0.5, assumed 0.3"
            ),
        },
    )
    return ContourTrench(params)


def create_percolation_tank(
    structure_id: str,
    surface_area_m2: float,
    average_depth_m: float,
    fill_factor: float | None = None,
    infiltration_rate_mm_hr: float | None = None,
    recharge_coefficient: float | None = None,
    evaporation_loss_mm_day: float | None = None,
    seepage_loss_mm_day: float | None = None,
    construction_cost_inr: float | None = None,
    maintenance_cost_inr_year: float | None = None,
    design_life_years: int | None = None,
    depth_m: float | None = None,
    length_m: float | None = None,
    width_m: float | None = None,
) -> PercolationTank:
    """Create a PercolationTank with estimated storage capacity.

    Storage capacity estimated using prismoidal approximation
    (ICAR-CRIDA, 2010).

    Parameters
    ----------
    structure_id : str
        Unique structure identifier.
    surface_area_m2 : float
        Tank surface area at full supply [m²].
    average_depth_m : float
        Average tank depth in m.
    fill_factor : float, optional
        Fraction of geometric capacity usable (0-1). Default uses assumed value.
    infiltration_rate_mm_hr : float, optional
        Infiltration rate through tank bottom [mm/hr].
    recharge_coefficient : float, optional
        Fraction of infiltration reaching groundwater (0-1).
    evaporation_loss_mm_day : float, optional
        Evaporation loss rate [mm/day].
    seepage_loss_mm_day : float, optional
        Seepage loss rate [mm/day].
    construction_cost_inr : float, optional
        Construction cost in Indian Rupees.
    maintenance_cost_inr_year : float, optional
        Annual maintenance cost in INR.
    design_life_years : int, optional
        Design life in years.
    depth_m : float, optional
        Tank depth [m] (alias for average_depth_m).
    length_m : float, optional
        Tank length [m].
    width_m : float, optional
        Tank width [m].

    Returns
    -------
    PercolationTank
        Configured percolation tank structure.
    """
    storage_m3 = percolation_tank_storage_m3(
        surface_area_m2,
        average_depth_m,
        fill_factor if fill_factor is not None else DEFAULT_PERCOLATION_TANK_FILL_FACTOR,
    )

    params = StructureParameters(
        structure_id=structure_id,
        structure_type="percolation_tank",
        catchment_area_m2=surface_area_m2,
        storage_capacity_m3=storage_m3,
        surface_area_m2=surface_area_m2,
        depth_m=depth_m or average_depth_m,
        length_m=length_m,
        width_m=width_m,
        fill_factor=fill_factor,
        infiltration_rate_mm_hr=infiltration_rate_mm_hr,
        recharge_coefficient=recharge_coefficient,
        evaporation_loss_mm_day=evaporation_loss_mm_day,
        seepage_loss_mm_day=seepage_loss_mm_day,
        construction_cost_inr=construction_cost_inr,
        maintenance_cost_inr_year=maintenance_cost_inr_year,
        design_life_years=design_life_years,
        parameter_origin={
            "surface_area_m2": ParameterOrigin.DERIVED,
            "storage_capacity_m3": ParameterOrigin.ASSUMED,
            "average_depth_m": ParameterOrigin.ASSUMED,
            "fill_factor": ParameterOrigin.ASSUMED,
            "recharge_coefficient": ParameterOrigin.ASSUMED,
        },
        parameter_sources={
            "storage_capacity_m3": (
                "ICAR-CRIDA, Percolation Tanks (2010) — "
                "prismoidal approximation with fill factor"
            ),
            "fill_factor": (
                "ICAR-CRIDA, Percolation Tanks (2010) — "
                "typical range 0.6-0.8, assumed 0.70"
            ),
            "recharge_coefficient": (
                "Todd & Mays (2005), Groundwater Hydrology — "
                "typical range 0.1-0.5, assumed 0.3"
            ),
        },
    )
    return PercolationTank(params)


# ---------------------------------------------------------------------------
# Structure registry
# ---------------------------------------------------------------------------


class StructureRegistry:
    """Registry of water-harvesting structures for a watershed simulation."""

    def __init__(self) -> None:
        self._structures: dict[str, WaterHarvestingStructure] = {}

    def add(self, structure: WaterHarvestingStructure) -> None:
        """Add a structure to the registry."""
        if structure.structure_id in self._structures:
            raise ValueError(
                f"Structure '{structure.structure_id}' already registered"
            )
        self._structures[structure.structure_id] = structure

    def get(self, structure_id: str) -> WaterHarvestingStructure | None:
        """Get a structure by ID."""
        return self._structures.get(structure_id)

    def list(self) -> list[str]:
        """List all structure IDs."""
        return list(self._structures.keys())

    def by_type(self, structure_type: str) -> list[WaterHarvestingStructure]:
        """Get all structures of a given type."""
        return [
            s for s in self._structures.values()
            if s.structure_type == structure_type
        ]

    def total_capacity_m3(self) -> float:
        """Return total storage capacity of all structures [m³]."""
        return sum(s.storage_capacity_m3 for s in self._structures.values())

    def reset_all_storage(self) -> None:
        """Reset all structures' storage to zero."""
        for s in self._structures.values():
            s.reset_storage()

    def to_dict(self) -> dict[str, Any]:
        """Return all structures as a dictionary."""
        return {sid: s.to_dict() for sid, s in self._structures.items()}
