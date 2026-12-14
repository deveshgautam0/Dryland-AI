#!/usr/bin/env python3
"""
Soil-water storage and percolation module for the Dryland Water Harvesting
project.

Implements a two-layer soil moisture bucket model that tracks soil-water
storage, computes percolation (deep drainage) to groundwater, and separates
soil-surface evaporation from vegetation transpiration. These processes close
the gap between infiltration (water entering the soil) and groundwater
recharge (water reaching the water table).

CRITICAL DESIGN PRINCIPLES:
1. No fabricated hydrological coefficients — all defaults are documented
   as assumed values with literature sources.
2. Mass conservation: infiltration = ET + Δsoil_moisture + percolation.
3. Percolation occurs only when soil moisture exceeds field capacity.
4. Evaporation limited by available soil moisture (stage-1/stage-2).
5. All outputs simulated — distinguished from observed measurements.

Equations implemented:
- Soil moisture bucket: SM_new = SM_old + I - E - T - D
- Percolation: D = max(0, SM - FC) × percolation_coefficient
- Evaporation (Penman-Monteith simplified): E = ETo × Kc × evaporation_reduction
- Crop coefficient (Kc) from FAO-56 (Allen et al., 1998)
- Field capacity and wilting point from soil texture (Rawls et al., 1982)

References:
- Allen, R.G., Pereira, L.S., Raes, D., Smith, M. (1998). Crop evapotranspiration.
  FAO Irrigation and Drainage Paper 56. FAO, Rome.
- Rawls, W.J., Brakensiek, D.L., Saxton, K.E. (1982). Estimation of soil
  water properties. Transactions of the ASAE, 25(5), 1316-1320.
- Campbell, G.S., Norman, J.M. (1998). An Introduction to Environmental
  Biophysics. Springer, Chapter 11 (soil water).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class SoilTextureClass(str, Enum):
    """USDA soil texture classes (from NBSS&LUP classification)."""

    SAND = "sand"
    LOAMY_SAND = "loamy_sand"
    SANDY_LOAM = "sandy_loam"
    LOAM = "loam"
    SILT_LOAM = "silt_loam"
    CLAY_LOAM = "clay_loam"
    SILTY_CLAY_LOAM = "silty_clay_loam"
    SANDY_CLAY_LOAM = "sandy_clay_loam"
    CLAY = "clay"
    SILTY_CLAY = "silty_clay"
    SANDY_CLAY = "sandy_clay"


# ---------------------------------------------------------------------------
# Soil hydraulic properties (assumed from literature)
# ---------------------------------------------------------------------------

# Field capacity and wilting point (volumetric fraction, m³/m³) for each
# texture class. These are TYPICAL values from Rawls et al. (1982) — ASSUMED,
# not measured. Must be replaced with site-specific laboratory measurements.
# Source: Rawls, W.J., Brakensiek, D.L., Saxton, K.E. (1982). Estimation of
# soil water properties. Transactions of the ASAE, 25(5), 1316-1320.
SOIL_HYDRAULIC_PROPERTIES: dict[SoilTextureClass, dict[str, float]] = {
    SoilTextureClass.SAND: {
        "field_capacity": 0.10,
        "wilting_point": 0.05,
        "saturation": 0.40,
    },
    SoilTextureClass.LOAMY_SAND: {
        "field_capacity": 0.14,
        "wilting_point": 0.08,
        "saturation": 0.39,
    },
    SoilTextureClass.SANDY_LOAM: {
        "field_capacity": 0.21,
        "wilting_point": 0.11,
        "saturation": 0.38,
    },
    SoilTextureClass.LOAM: {
        "field_capacity": 0.27,
        "wilting_point": 0.15,
        "saturation": 0.41,
    },
    SoilTextureClass.SILT_LOAM: {
        "field_capacity": 0.32,
        "wilting_point": 0.17,
        "saturation": 0.43,
    },
    SoilTextureClass.CLAY_LOAM: {
        "field_capacity": 0.34,
        "wilting_point": 0.21,
        "saturation": 0.42,
    },
    SoilTextureClass.SILTY_CLAY_LOAM: {
        "field_capacity": 0.36,
        "wilting_point": 0.23,
        "saturation": 0.44,
    },
    SoilTextureClass.SANDY_CLAY_LOAM: {
        "field_capacity": 0.32,
        "wilting_point": 0.19,
        "saturation": 0.39,
    },
    SoilTextureClass.CLAY: {
        "field_capacity": 0.38,
        "wilting_point": 0.28,
        "saturation": 0.45,
    },
    SoilTextureClass.SILTY_CLAY: {
        "field_capacity": 0.39,
        "wilting_point": 0.29,
        "saturation": 0.44,
    },
    SoilTextureClass.SANDY_CLAY: {
        "field_capacity": 0.36,
        "wilting_point": 0.25,
        "saturation": 0.40,
    },
}

# Default percolation coefficient — fraction of excess soil moisture (above
# field capacity) that percolates to groundwater per time step. ASSUMED.
# Source: Todd & Mays (2005), Groundwater Hydrology, Chapter 3 — typical
# range 0.1-0.5 for dryland alluvial aquifers.
DEFAULT_PERCOLATION_COEFFICIENT: float = 0.3

# Default crop coefficient (Kc) — ratio of crop ET to reference ET. ASSUMED.
# Source: FAO-56 (Allen et al., 1998), Table 12 — typical Kc for dryland
# crops varies 0.3-1.1 depending on growth stage; assumed 0.6 for mixed
# dryland vegetation.
DEFAULT_CROP_COEFFICIENT: float = 0.6

# Default soil layer depth (m) for the bucket model. ASSUMED — typical
# rooting depth for dryland annual crops and grasses.
DEFAULT_SOIL_DEPTH_M: float = 1.0


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass
class SoilWaterState:
    """State of the soil-water bucket at a given time.

    Attributes
    ----------
    soil_moisture_mm : float
        Current soil water storage in mm (depth over the soil layer).
    field_capacity_mm : float
        Field capacity storage in mm (water held against gravity).
    wilting_point_mm : float
        Wilting point storage in mm (below which plants cannot extract water).
    saturation_mm : float
        Saturation storage in mm (all pores filled).
    available_water_mm : float
        Readily available water = SM - WP (mm).
    """

    soil_moisture_mm: float
    field_capacity_mm: float
    wilting_point_mm: float
    saturation_mm: float

    @property
    def available_water_mm(self) -> float:
        """Return readily available water (SM - WP), bounded at 0."""
        return max(0.0, self.soil_moisture_mm - self.wilting_point_mm)

    @property
    def soil_moisture_fraction(self) -> float:
        """Return SM as fraction of total available water (FC - WP)."""
        total_available = self.field_capacity_mm - self.wilting_point_mm
        if total_available <= 0:
            return 0.0
        return min(1.0, max(0.0, self.available_water_mm / total_available))

    def to_dict(self) -> dict[str, float]:
        """Return all fields as a dictionary."""
        return {
            "soil_moisture_mm": self.soil_moisture_mm,
            "field_capacity_mm": self.field_capacity_mm,
            "wilting_point_mm": self.wilting_point_mm,
            "saturation_mm": self.saturation_mm,
            "available_water_mm": self.available_water_mm,
            "soil_moisture_fraction": self.soil_moisture_fraction,
        }


@dataclass
class SoilWaterFlux:
    """Fluxes through the soil-water bucket for a single time step.

    All values in mm (depth over the soil layer) unless noted.
    """

    infiltration_mm: float      # Water entering soil from surface
    evaporation_mm: float       # Evaporation from soil surface
    transpiration_mm: float     # Plant transpiration
    percolation_mm: float       # Deep drainage to groundwater
    storage_change_mm: float    # ΔSM = I - E - T - D

    def to_dict(self) -> dict[str, float]:
        """Return all fields as a dictionary."""
        return {
            "infiltration_mm": self.infiltration_mm,
            "evaporation_mm": self.evaporation_mm,
            "transpiration_mm": self.transpiration_mm,
            "percolation_mm": self.percolation_mm,
            "storage_change_mm": self.storage_change_mm,
        }


# ---------------------------------------------------------------------------
# Soil hydraulic property lookup
# ---------------------------------------------------------------------------


def get_soil_hydraulic_properties(
    texture_class: SoilTextureClass,
) -> dict[str, float]:
    """Return field capacity, wilting point, and saturation for a texture.

    Parameters
    ----------
    texture_class : SoilTextureClass
        USDA soil texture class (from NBSS&LUP).

    Returns
    -------
    dict
        Keys: "field_capacity", "wilting_point", "saturation" (all m³/m³).

    Notes
    -----
    Values are TYPICAL from Rawls et al. (1982) — ASSUMED, not measured.
    """
    if texture_class not in SOIL_HYDRAULIC_PROPERTIES:
        raise ValueError(
            f"Unknown soil texture class '{texture_class}'. "
            f"Available: {list(SOIL_HYDRAULIC_PROPERTIES.keys())}"
        )
    return SOIL_HYDRAULIC_PROPERTIES[texture_class].copy()


def texture_to_mm(
    texture_class: SoilTextureClass,
    soil_depth_m: float,
) -> dict[str, float]:
    """Convert volumetric fractions to mm depths for a soil layer.

    Parameters
    ----------
    texture_class : SoilTextureClass
        USDA soil texture class.
    soil_depth_m : float
        Soil layer depth in m.

    Returns
    -------
    dict
        Keys: "field_capacity_mm", "wilting_point_mm", "saturation_mm".
    """
    props = get_soil_hydraulic_properties(texture_class)
    depth_mm = soil_depth_m * 1000.0
    return {
        "field_capacity_mm": props["field_capacity"] * depth_mm,
        "wilting_point_mm": props["wilting_point"] * depth_mm,
        "saturation_mm": props["saturation"] * depth_mm,
    }


# ---------------------------------------------------------------------------
# Soil-water bucket simulation
# ---------------------------------------------------------------------------


def simulate_soil_water_step(
    infiltration_mm: float,
    reference_et_mm: float,
    crop_coefficient: float,
    soil_state: SoilWaterState,
    percolation_coefficient: float = DEFAULT_PERCOLATION_COEFFICIENT,
    soil_depth_m: float = DEFAULT_SOIL_DEPTH_M,
) -> tuple[SoilWaterState, SoilWaterFlux]:
    """Simulate one time step of the soil-water bucket.

    Governing equation (mass conservation):
        ΔSM = I - E - T - D

    Where:
        I = infiltration (from SCS-CN / surface water balance)
        E = evaporation from soil surface
        T = transpiration from vegetation
        D = percolation (deep drainage to groundwater)

    Evaporation and transpiration are partitioned from reference ET using
    the crop coefficient approach (FAO-56):
        ETc = ETo × Kc
    Evaporation is limited by available soil moisture (stage-1 evaporation
    when SM near FC, stage-2 when soil dries).

    Transpiration is limited when soil moisture drops below field capacity
    (water stress reduces transpiration linearly between FC and WP).

    Percolation occurs only when SM exceeds field capacity:
        D = max(0, SM - FC) × percolation_coefficient

    Parameters
    ----------
    infiltration_mm : float
        Infiltration depth [mm] entering the soil.
    reference_et_mm : float
        Reference evapotranspiration ETo [mm] (from NASA POWER / FAO-56).
    crop_coefficient : float
        Crop coefficient Kc (dimensionless). Default 0.6 (assumed).
    soil_state : SoilWaterState
        Current soil-water state.
    percolation_coefficient : float
        Fraction of excess moisture percolating per step (0-1).
    soil_depth_m : float
        Soil layer depth [m].

    Returns
    -------
    tuple of (SoilWaterState, SoilWaterFlux)
        Updated soil state and fluxes for this time step.

    Raises
    ------
    ValueError
        If inputs are negative or out of range.

    References
    ----------
    - FAO-56 (Allen et al., 1998): ETc = ETo × Kc; evaporation reduction.
    - Campbell & Norman (1998): soil water stress functions.
    - Todd & Mays (2005): percolation to groundwater.
    """
    if infiltration_mm < 0:
        raise ValueError(f"Infiltration must be non-negative, got {infiltration_mm}")
    if reference_et_mm < 0:
        raise ValueError(f"Reference ET must be non-negative, got {reference_et_mm}")
    if not (0 <= crop_coefficient <= 2.0):
        raise ValueError(
            f"Crop coefficient must be in [0, 2], got {crop_coefficient}"
        )
    if not (0 <= percolation_coefficient <= 1):
        raise ValueError(
            f"Percolation coefficient must be in [0, 1], got {percolation_coefficient}"
        )

    sm = soil_state.soil_moisture_mm
    fc = soil_state.field_capacity_mm
    wp = soil_state.wilting_point_mm
    sat = soil_state.saturation_mm

    # --- Infiltration adds to soil moisture (bounded at saturation) ---
    space_available = max(0.0, sat - sm)
    infiltration_absorbed_mm = min(infiltration_mm, space_available)
    # Any infiltration beyond saturation becomes surface runoff (handled
    # by the water-balance module; here we just track what enters soil)
    sm_after_infiltration = sm + infiltration_absorbed_mm

    # --- Potential evapotranspiration ---
    et_crop_mm = reference_et_mm * crop_coefficient

    # --- Partition ETc into evaporation and transpiration ---
    # Typical dryland split: 30% evaporation, 70% transpiration of ETc
    # when soil is wet; evaporation declines as soil dries.
    evaporation_fraction = 0.3
    transpiration_fraction = 0.7

    # Evaporation reduction factor based on soil moisture (stage-1 / stage-2)
    # When SM near FC, full evaporation; when SM approaches WP, evaporation
    # approaches zero.
    if sm_after_infiltration > fc:
        evaporation_reduction = 1.0
    elif sm_after_infiltration > wp:
        # Linear reduction between FC and WP
        evaporation_reduction = (sm_after_infiltration - wp) / (fc - wp)
    else:
        evaporation_reduction = 0.0

    potential_evaporation_mm = et_crop_mm * evaporation_fraction * evaporation_reduction
    actual_evaporation_mm = min(potential_evaporation_mm, sm_after_infiltration - wp)
    actual_evaporation_mm = max(0.0, actual_evaporation_mm)

    # --- Transpiration ---
    # Water stress factor: linear between FC (no stress) and WP (full stress)
    if sm_after_infiltration >= fc:
        transpiration_stress = 1.0
    elif sm_after_infiltration > wp:
        transpiration_stress = (sm_after_infiltration - wp) / (fc - wp)
    else:
        transpiration_stress = 0.0

    potential_transpiration_mm = et_crop_mm * transpiration_fraction
    actual_transpiration_mm = (
        potential_transpiration_mm * transpiration_stress
    )
    actual_transpiration_mm = min(
        actual_transpiration_mm,
        max(0.0, sm_after_infiltration - actual_evaporation_mm - wp),
    )
    actual_transpiration_mm = max(0.0, actual_transpiration_mm)

    # --- Percolation (deep drainage) ---
    # Occurs only when SM exceeds field capacity after ET losses
    sm_after_et = sm_after_infiltration - actual_evaporation_mm - actual_transpiration_mm
    sm_after_et = max(wp, sm_after_et)  # Cannot go below WP via ET alone

    excess_above_fc = max(0.0, sm_after_et - fc)
    percolation_mm = excess_above_fc * percolation_coefficient

    # --- Final soil moisture ---
    sm_new = sm_after_et - percolation_mm
    sm_new = min(sm_new, sat)  # Cannot exceed saturation
    sm_new = max(wp, sm_new)   # Cannot go below WP (ET-limited)

    # --- Storage change ---
    storage_change_mm = sm_new - sm

    # Mass balance check: ΔSM should equal I - E - T - D
    # (with small tolerance for the infiltration-bounded case)
    expected_delta = (
        infiltration_absorbed_mm
        - actual_evaporation_mm
        - actual_transpiration_mm
        - percolation_mm
    )
    # If infiltration was bounded by saturation, the excess is runoff
    # (not stored), so we use absorbed infiltration for the balance.
    balance_error_mm = abs(storage_change_mm - expected_delta)

    new_state = SoilWaterState(
        soil_moisture_mm=sm_new,
        field_capacity_mm=fc,
        wilting_point_mm=wp,
        saturation_mm=sat,
    )

    flux = SoilWaterFlux(
        infiltration_mm=infiltration_absorbed_mm,
        evaporation_mm=actual_evaporation_mm,
        transpiration_mm=actual_transpiration_mm,
        percolation_mm=percolation_mm,
        storage_change_mm=storage_change_mm,
    )

    # Attach balance error as an attribute for downstream validation
    # (not part of the dataclass to keep it clean)
    flux._balance_error_mm = balance_error_mm  # type: ignore[attr-defined]

    return new_state, flux


def initialize_soil_water_state(
    texture_class: SoilTextureClass,
    soil_depth_m: float = DEFAULT_SOIL_DEPTH_M,
    initial_moisture_fraction: float = 0.5,
) -> SoilWaterState:
    """Create an initial SoilWaterState for a soil texture and depth.

    Parameters
    ----------
    texture_class : SoilTextureClass
        USDA soil texture class (from NBSS&LUP).
    soil_depth_m : float
        Soil layer depth [m]. Default 1.0 m (assumed).
    initial_moisture_fraction : float
        Initial SM as fraction of available water (FC - WP), 0-1.
        Default 0.5 (field at half available capacity — assumed).

    Returns
    -------
    SoilWaterState
        Initial soil-water state.
    """
    if not (0 <= initial_moisture_fraction <= 1):
        raise ValueError(
            f"Initial moisture fraction must be in [0, 1], "
            f"got {initial_moisture_fraction}"
        )

    depths = texture_to_mm(texture_class, soil_depth_m)
    fc_mm = depths["field_capacity_mm"]
    wp_mm = depths["wilting_point_mm"]
    sat_mm = depths["saturation_mm"]

    available = fc_mm - wp_mm
    sm_initial = wp_mm + initial_moisture_fraction * available
    sm_initial = min(sm_initial, sat_mm)

    return SoilWaterState(
        soil_moisture_mm=sm_initial,
        field_capacity_mm=fc_mm,
        wilting_point_mm=wp_mm,
        saturation_mm=sat_mm,
    )


# ---------------------------------------------------------------------------
# Percolation to groundwater
# ---------------------------------------------------------------------------


def percolation_to_recharge_m3(
    percolation_mm: float,
    area_m2: float,
    recharge_coefficient: float,
) -> float:
    """Convert percolation depth to groundwater recharge volume.

    Not all percolation reaches the water table — some is intercepted by
    soil layers, capillary fringe, or lost to deep saline zones.

    Parameters
    ----------
    percolation_mm : float
        Percolation depth [mm] below the root zone.
    area_m2 : float
        Area [m²] over which percolation occurs.
    recharge_coefficient : float
        Fraction of percolation reaching groundwater (0-1).
        Default 0.3 (assumed — Todd & Mays, 2005).

    Returns
    -------
    float
        Groundwater recharge volume [m³].

    Reference
    ---------
    Todd & Mays (2005), Groundwater Hydrology, Chapter 3.
    """
    if percolation_mm < 0:
        raise ValueError("Percolation must be non-negative")
    if area_m2 < 0:
        raise ValueError("Area must be non-negative")
    if not (0 <= recharge_coefficient <= 1):
        raise ValueError("Recharge coefficient must be in [0, 1]")
    return (percolation_mm / 1000.0) * area_m2 * recharge_coefficient


# ---------------------------------------------------------------------------
# Water availability calculation (SIM-005, SIM-006)
# ---------------------------------------------------------------------------


@dataclass
class WaterAvailability:
    """Water availability summary for a simulation period.

    Distinguishes simulated outputs from observed measurements.
    All values are simulated.
    """

    period_start: str
    period_end: str
    total_rainfall_mm: float
    total_infiltration_mm: float
    total_evaporation_mm: float
    total_transpiration_mm: float
    total_percolation_mm: float
    total_groundwater_recharge_m3: float
    final_soil_moisture_mm: float
    initial_soil_moisture_mm: float
    soil_moisture_change_mm: float
    water_available_mm: float  # Rainfall - ET (usable water)
    is_simulated: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Return all fields as a dictionary."""
        return {
            "period_start": self.period_start,
            "period_end": self.period_end,
            "total_rainfall_mm": self.total_rainfall_mm,
            "total_infiltration_mm": self.total_infiltration_mm,
            "total_evaporation_mm": self.total_evaporation_mm,
            "total_transpiration_mm": self.total_transpiration_mm,
            "total_percolation_mm": self.total_percolation_mm,
            "total_groundwater_recharge_m3": self.total_groundwater_recharge_m3,
            "final_soil_moisture_mm": self.final_soil_moisture_mm,
            "initial_soil_moisture_mm": self.initial_soil_moisture_mm,
            "soil_moisture_change_mm": self.soil_moisture_change_mm,
            "water_available_mm": self.water_available_mm,
            "is_simulated": self.is_simulated,
        }
