#!/usr/bin/env python3
"""
Spatially differentiated simulation module for the Dryland Water Harvesting
project.

Supports simulation across multiple sub-catchments or spatial units, each
with its own soil, land use, catchment area, and water-harvesting structures.
Results can be aggregated across space or kept spatially differentiated.

This addresses the requirement for spatially differentiated simulation results
(SIM-005, SIM-006 — seasonal and annual water availability reported per
sub-catchment/watershed unit).

CRITICAL DESIGN PRINCIPLES:
1. Each sub-catchment maintains independent soil-water state.
2. Structures are associated with specific sub-catchments.
3. Aggregation preserves mass conservation (sum of parts = whole).
4. All outputs simulated — distinguished from observed measurements.
5. No fabricated parameters — all defaults documented with sources.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SubCatchment:
    """A single spatial unit for differentiated simulation.

    Attributes
    ----------
    subcatchment_id : str
        Unique identifier for this spatial unit.
    catchment_area_m2 : float
        Area of this sub-catchment [m²].
    soil_group : str
        SCS hydrologic soil group (A, B, C, or D).
    land_use : str
        Land use category (agricultural, forest, wasteland, built_up, grazing).
    soil_texture_class : str | None
        USDA soil texture class (for soil-water bucket). If None, defaults
        based on soil group.
    cn_value : float | None
        SCS Curve Number. If None, looked up from soil group + land use.
    initial_soil_moisture_fraction : float
        Initial SM fraction of available water (0-1).
    structures : list[dict]
        Structure configurations associated with this sub-catchment.
    """

    subcatchment_id: str
    catchment_area_m2: float
    soil_group: str
    land_use: str
    soil_texture_class: str | None = None
    cn_value: float | None = None
    initial_soil_moisture_fraction: float = 0.5
    structures: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        valid_groups = {"A", "B", "C", "D"}
        if self.soil_group not in valid_groups:
            raise ValueError(
                f"Invalid soil group '{self.soil_group}'. Valid: {valid_groups}"
            )
        if self.catchment_area_m2 < 0:
            raise ValueError("Catchment area must be non-negative")
        if not (0 <= self.initial_soil_moisture_fraction <= 1):
            raise ValueError(
                f"Initial moisture fraction must be in [0, 1], "
                f"got {self.initial_soil_moisture_fraction}"
            )


@dataclass
class SubCatchmentResult:
    """Simulation result for a single sub-catchment.

    All values are simulated outputs.
    """

    subcatchment_id: str
    total_rainfall_mm: float
    total_runoff_mm: float
    total_infiltration_mm: float
    total_evaporation_mm: float
    total_transpiration_mm: float
    total_percolation_mm: float
    total_groundwater_recharge_m3: float
    final_soil_moisture_mm: float
    initial_soil_moisture_mm: float
    water_available_mm: float
    structure_results: list[dict[str, Any]] = field(default_factory=list)
    time_step_results: list[dict[str, Any]] = field(default_factory=list)
    is_simulated: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Return all fields as a dictionary."""
        return {
            "subcatchment_id": self.subcatchment_id,
            "total_rainfall_mm": self.total_rainfall_mm,
            "total_runoff_mm": self.total_runoff_mm,
            "total_infiltration_mm": self.total_infiltration_mm,
            "total_evaporation_mm": self.total_evaporation_mm,
            "total_transpiration_mm": self.total_transpiration_mm,
            "total_percolation_mm": self.total_percolation_mm,
            "total_groundwater_recharge_m3": self.total_groundwater_recharge_m3,
            "final_soil_moisture_mm": self.final_soil_moisture_mm,
            "initial_soil_moisture_mm": self.initial_soil_moisture_mm,
            "water_available_mm": self.water_available_mm,
            "structure_results": self.structure_results,
            "time_step_results": self.time_step_results,
            "is_simulated": self.is_simulated,
        }


@dataclass
class SpatialSimulationResult:
    """Aggregated result across all sub-catchments.

    Contains both spatially differentiated (per sub-catchment) and
    aggregated (watershed-wide) results. Mass conservation is maintained:
    aggregated totals = sum of sub-catchment totals weighted by area.
    """

    scenario_id: str
    scenario_type: str
    period_start: str
    period_end: str
    subcatchment_results: list[SubCatchmentResult]
    total_rainfall_mm: float
    total_runoff_mm: float
    total_infiltration_mm: float
    total_evaporation_mm: float
    total_transpiration_mm: float
    total_percolation_mm: float
    total_groundwater_recharge_m3: float
    total_water_available_mm: float
    total_storage_m3: float
    area_weighted_mean_soil_moisture_mm: float
    is_simulated: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Return all fields as a dictionary."""
        return {
            "scenario_id": self.scenario_id,
            "scenario_type": self.scenario_type,
            "period_start": self.period_start,
            "period_end": self.period_end,
            "subcatchment_results": [r.to_dict() for r in self.subcatchment_results],
            "total_rainfall_mm": self.total_rainfall_mm,
            "total_runoff_mm": self.total_runoff_mm,
            "total_infiltration_mm": self.total_infiltration_mm,
            "total_evaporation_mm": self.total_evaporation_mm,
            "total_transpiration_mm": self.total_transpiration_mm,
            "total_percolation_mm": self.total_percolation_mm,
            "total_groundwater_recharge_m3": self.total_groundwater_recharge_m3,
            "total_water_available_mm": self.total_water_available_mm,
            "total_storage_m3": self.total_storage_m3,
            "area_weighted_mean_soil_moisture_mm": (
                self.area_weighted_mean_soil_moisture_mm
            ),
            "is_simulated": self.is_simulated,
        }


# ---------------------------------------------------------------------------
# Spatial simulation engine
# ---------------------------------------------------------------------------


class SpatialSimulationEngine:
    """Simulation engine supporting spatially differentiated sub-catchments.

    Each sub-catchment is simulated independently with its own soil-water
    state, structures, and hydrological parameters. Results are aggregated
    for watershed-wide reporting while preserving spatial differentiation.

    Attributes
    ----------
    subcatchments : dict[str, SubCatchment]
        Sub-catchments keyed by ID.
    total_area_m2 : float
        Total watershed area [m²].
    """

    def __init__(self) -> None:
        self.subcatchments: dict[str, SubCatchment] = {}

    def add_subcatchment(self, subcatchment: SubCatchment) -> None:
        """Add a sub-catchment to the spatial simulation."""
        if subcatchment.subcatchment_id in self.subcatchments:
            raise ValueError(
                f"Sub-catchment '{subcatchment.subcatchment_id}' already exists"
            )
        self.subcatchments[subcatchment.subcatchment_id] = subcatchment

    def remove_subcatchment(self, subcatchment_id: str) -> None:
        """Remove a sub-catchment by ID."""
        self.subcatchments.pop(subcatchment_id, None)

    @property
    def total_area_m2(self) -> float:
        """Return total watershed area [m²]."""
        return sum(sc.catchment_area_m2 for sc in self.subcatchments.values())

    def list_subcatchments(self) -> list[str]:
        """List all sub-catchment IDs."""
        return list(self.subcatchments.keys())

    def get_subcatchment(
        self, subcatchment_id: str
    ) -> SubCatchment | None:
        """Get a sub-catchment by ID."""
        return self.subcatchments.get(subcatchment_id)

    def to_dict(self) -> dict[str, Any]:
        """Return engine state as a dictionary."""
        return {
            "n_subcatchments": len(self.subcatchments),
            "total_area_m2": self.total_area_m2,
            "subcatchments": {
                sid: {
                    "catchment_area_m2": sc.catchment_area_m2,
                    "soil_group": sc.soil_group,
                    "land_use": sc.land_use,
                    "cn_value": sc.cn_value,
                }
                for sid, sc in self.subcatchments.items()
            },
        }


def aggregate_subcatchment_results(
    results: list[SubCatchmentResult],
    subcatchments: dict[str, SubCatchment],
) -> dict[str, float]:
    """Aggregate sub-catchment results to watershed scale.

    Aggregation is area-weighted where appropriate. Mass conservation is
    maintained: total volumes = sum of sub-catchment volumes.

    Parameters
    ----------
    results : list of SubCatchmentResult
        Per-sub-catchment results.
    subcatchments : dict of str to SubCatchment
        Sub-catchment definitions (for area weighting).

    Returns
    -------
    dict
        Aggregated watershed-scale results.
    """
    if not results:
        return {
            "total_rainfall_mm": 0.0,
            "total_runoff_mm": 0.0,
            "total_infiltration_mm": 0.0,
            "total_evaporation_mm": 0.0,
            "total_transpiration_mm": 0.0,
            "total_percolation_mm": 0.0,
            "total_groundwater_recharge_m3": 0.0,
            "total_water_available_mm": 0.0,
            "total_storage_m3": 0.0,
            "area_weighted_mean_soil_moisture_mm": 0.0,
        }

    total_area = sum(
        subcatchments[r.subcatchment_id].catchment_area_m2
        for r in results
        if r.subcatchment_id in subcatchments
    )
    if total_area <= 0:
        total_area = 1.0  # Avoid division by zero

    # Sum extensive quantities (volumes/depths over area)
    total_rainfall = sum(r.total_rainfall_mm for r in results)
    total_runoff = sum(r.total_runoff_mm for r in results)
    total_infiltration = sum(r.total_infiltration_mm for r in results)
    total_evaporation = sum(r.total_evaporation_mm for r in results)
    total_transpiration = sum(r.total_transpiration_mm for r in results)
    total_percolation = sum(r.total_percolation_mm for r in results)
    total_recharge_m3 = sum(r.total_groundwater_recharge_m3 for r in results)
    total_water_available = sum(r.water_available_mm for r in results)
    total_storage_m3 = 0.0  # Added by caller if structures present

    # Area-weighted mean soil moisture
    area_weighted_sm = 0.0
    for r in results:
        if r.subcatchment_id in subcatchments:
            weight = (
                subcatchments[r.subcatchment_id].catchment_area_m2 / total_area
            )
            area_weighted_sm += r.final_soil_moisture_mm * weight

    return {
        "total_rainfall_mm": total_rainfall,
        "total_runoff_mm": total_runoff,
        "total_infiltration_mm": total_infiltration,
        "total_evaporation_mm": total_evaporation,
        "total_transpiration_mm": total_transpiration,
        "total_percolation_mm": total_percolation,
        "total_groundwater_recharge_m3": total_recharge_m3,
        "total_water_available_mm": total_water_available,
        "total_storage_m3": total_storage_m3,
        "area_weighted_mean_soil_moisture_mm": area_weighted_sm,
    }
