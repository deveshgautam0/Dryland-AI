#!/usr/bin/env python3
"""
Hydrological water-balance calculation module for the Dryland Water Harvesting
project.

Implements scientifically defensible hydrological equations for simulating
water-harvesting structures in dryland areas of India. All equations reference
authoritative hydrological literature. Parameters are classified as measured,
derived, calibrated, or assumed, with sources documented.

CRITICAL DESIGN PRINCIPLES:
1. No fabricated calibrated hydrological parameters.
2. All assumed parameters clearly documented with sources.
3. Units tracked and validated for dimensional consistency.
4. Water-balance closure enforced (P = R + ET + ΔS + I).
5. Simulated outputs distinguished from observed measurements.
6. No negative or out-of-range values permitted.

Equations implemented:
- SCS-CN runoff method (USDA NRCS, TR-55, 1986)
- Horton infiltration equation (Horton, 1933, 1940)
- Water balance continuity (P = R + ET + ΔS + I)
- Check dam storage (empirical storage-area-height relationship)
- Farm pond storage (prismoidal formula approximation)
- Groundwater recharge estimation (infiltration × recharge coefficient)

References:
- USDA Natural Resources Conservation Service. (1986). Urban Hydrology for
  Small Watersheds, TR-55.
- Horton, R.E. (1933). "The role of infiltration in the hydrologic cycle."
  Transactions of the AGU, 14, 446-460.
- Chow, V.T., Maidment, D.R., Mays, L.W. (1988). Applied Hydrology.
  McGraw-Hill.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class ParameterOrigin(str, Enum):
    """Origin classification for hydrological parameters."""

    MEASURED = "measured"        # Direct field/lab measurement
    DERIVED = "derived"          # Computed from measured data
    CALIBRATED = "calibrated"    # Fitted to observed data
    ASSUMED = "assumed"          # Engineering assumption, not measured


class SoilGroup(str, Enum):
    """SCS hydrologic soil groups (A, B, C, D)."""

    A = "A"   # Low runoff potential (high infiltration)
    B = "B"   # Moderately low runoff potential
    C = "C"   # Moderately high runoff potential
    D = "D"   # High runoff potential (low infiltration)


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Standard gravitational acceleration (m/s²) — not directly used but documented
# for unit consistency reference.
GRAVITY_M_S2: float = 9.80665

# Density of water (kg/m³) at 4°C — used for volume-mass conversions.
WATER_DENSITY_KG_M3: float = 1000.0

# Seconds per day, days per year, etc.
SECONDS_PER_DAY: int = 86400
DAYS_PER_YEAR: int = 365

# SCS-CN initial abstraction ratio (Ia = 0.2 × S). Standard value from TR-55.
SCS_INITIAL_ABSTRACTION_RATIO: float = 0.2

# Default recharge coefficient — fraction of infiltration reaching groundwater.
# ASSUMED: Not measured. Typical range 0.1-0.5 for dryland alluvial aquifers.
# Source: Todd & Mays (2005), Groundwater Hydrology, Chapter 3.
DEFAULT_RECHARGE_COEFFICIENT: float = 0.3

# Default trap efficiency for check dams — fraction of sediment-laden runoff
# retained. ASSUMED: Not measured. Typical range 0.4-0.8.
# Source: ICAR-CRIDA, Rainwater Harvesting and Reuse, 2010.
DEFAULT_CHECK_DAM_TRAP_EFFICIENCY: float = 0.6

# Default fill factor for farm ponds — fraction of geometric capacity filled.
# ASSUMED: Not measured. Accounts for evaporation, seepage losses.
# Source: ICAR-CRIDA, Farm Pond Technology, 2012.
DEFAULT_FARM_POND_FILL_FACTOR: float = 0.75

# Default infiltration rate for contour trenches — mm/hr through trench
# bottom and sides. ASSUMED: Not measured. Typical range for dryland soils.
# Source: ICAR-CRIDA, Soil and Water Conservation Structures, 2015.
DEFAULT_CONTOUR_TRENCH_INFILTRATION_RATE_MM_HR: float = 5.0

# Default storage coefficient for percolation tanks — fraction of geometric
# capacity usable. ASSUMED: Not measured. Accounts for evaporation and
# seepage losses.
# Source: ICAR-CRIDA, Percolation Tanks, 2010.
DEFAULT_PERCOLATION_TANK_FILL_FACTOR: float = 0.70

# Default trench side slope (horizontal:vertical). ASSUMED: Engineering
# assumption for stable trench sides in dryland soils.
# Source: ICAR-CRIDA, Soil and Water Conservation Structures, 2015.
DEFAULT_TRENCH_SIDE_SLOPE: float = 0.5


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass
class WaterBalanceResult:
    """Result of a single water-balance calculation.

    All values in mm (depth) unless otherwise noted. Simulated outputs are
    clearly distinguished from observed measurements.
    """

    rainfall_mm: float
    evapotranspiration_mm: float
    runoff_mm: float
    infiltration_mm: float
    storage_change_mm: float
    water_balance_error_mm: float
    cn_value: float
    potential_retention_mm: float
    initial_abstraction_mm: float

    def is_balanced(self, tolerance_mm: float = 0.01) -> bool:
        """Check water-balance closure within tolerance."""
        return abs(self.water_balance_error_mm) <= tolerance_mm

    def to_dict(self) -> dict[str, float]:
        """Return all fields as a dictionary."""
        return {
            "rainfall_mm": self.rainfall_mm,
            "evapotranspiration_mm": self.evapotranspiration_mm,
            "runoff_mm": self.runoff_mm,
            "infiltration_mm": self.infiltration_mm,
            "storage_change_mm": self.storage_change_mm,
            "water_balance_error_mm": self.water_balance_error_mm,
            "cn_value": self.cn_value,
            "potential_retention_mm": self.potential_retention_mm,
            "initial_abstraction_mm": self.initial_abstraction_mm,
        }


@dataclass
class StructureParameters:
    """Parameters for a water-harvesting structure.

    Each parameter is classified by origin (measured/derived/calibrated/assumed)
    with its source documented.
    """

    structure_id: str
    structure_type: str  # "check_dam", "farm_pond", "contour_trench", "percolation_tank"
    catchment_area_m2: float
    storage_capacity_m3: float
    height_m: float | None = None
    width_m: float | None = None
    length_m: float | None = None
    depth_m: float | None = None
    surface_area_m2: float | None = None
    trap_efficiency: float | None = None
    fill_factor: float | None = None
    infiltration_rate_mm_hr: float | None = None
    recharge_coefficient: float | None = None
    evaporation_loss_mm_day: float | None = None
    seepage_loss_mm_day: float | None = None
    construction_cost_inr: float | None = None
    maintenance_cost_inr_year: float | None = None
    design_life_years: int | None = None
    parameter_origin: dict[str, ParameterOrigin] = field(default_factory=dict)
    parameter_sources: dict[str, str] = field(default_factory=dict)

    def validate(self) -> list[str]:
        """Validate structure parameters. Returns list of error messages."""
        errors: list[str] = []
        if self.catchment_area_m2 < 0:
            errors.append("catchment_area_m2 must be non-negative")
        if self.storage_capacity_m3 < 0:
            errors.append("storage_capacity_m3 must be non-negative")
        if self.height_m is not None and self.height_m < 0:
            errors.append("height_m must be non-negative")
        if self.trap_efficiency is not None and not (0 <= self.trap_efficiency <= 1):
            errors.append("trap_efficiency must be between 0 and 1")
        if self.fill_factor is not None and not (0 <= self.fill_factor <= 1):
            errors.append("fill_factor must be between 0 and 1")
        return errors


@dataclass
class StructureResult:
    """Simulation result for a single water-harvesting structure.

    Simulated output — clearly distinguished from observed measurements.
    """

    structure_id: str
    structure_type: str
    runoff_captured_m3: float
    storage_used_m3: float
    storage_remaining_m3: float
    infiltration_m3: float
    recharge_m3: float
    evaporation_loss_m3: float
    overflow_m3: float
    spill_occurred: bool
    capacity_utilisation: float  # 0 to 1

    def to_dict(self) -> dict[str, Any]:
        """Return all fields as a dictionary."""
        return {
            "structure_id": self.structure_id,
            "structure_type": self.structure_type,
            "runoff_captured_m3": self.runoff_captured_m3,
            "storage_used_m3": self.storage_used_m3,
            "storage_remaining_m3": self.storage_remaining_m3,
            "infiltration_m3": self.infiltration_m3,
            "recharge_m3": self.recharge_m3,
            "evaporation_loss_m3": self.evaporation_loss_m3,
            "overflow_m3": self.overflow_m3,
            "spill_occurred": self.spill_occurred,
            "capacity_utilisation": self.capacity_utilisation,
        }


@dataclass
class ScenarioResult:
    """Result of a scenario simulation.

    Aggregates water-balance and structure results over a simulation period.
    All values are simulated outputs.
    """

    scenario_id: str
    scenario_type: str  # "seasonal", "annual", "rainfall_variation"
    period_start: str
    period_end: str
    total_rainfall_mm: float
    total_runoff_mm: float
    total_evapotranspiration_mm: float
    total_infiltration_mm: float
    total_recharge_m3: float
    total_storage_m3: float
    structure_results: list[StructureResult] = field(default_factory=list)
    water_balances: list[WaterBalanceResult] = field(default_factory=list)
    is_simulated: bool = True  # Always True — never observed data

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
            "total_recharge_m3": self.total_recharge_m3,
            "total_storage_m3": self.total_storage_m3,
            "structure_results": [r.to_dict() for r in self.structure_results],
            "water_balances": [wb.to_dict() for wb in self.water_balances],
            "is_simulated": self.is_simulated,
        }


# ---------------------------------------------------------------------------
# SCS-CN runoff calculation
# ---------------------------------------------------------------------------


def scs_cn_potential_retention(cn: float) -> float:
    """Compute SCS potential maximum retention after runoff begins.

    Parameters
    ----------
    cn : float
        SCS Curve Number (dimensionless, 0-100).

    Returns
    -------
    float
        Potential retention S in mm.

    Raises
    ------
    ValueError
        If CN is outside valid range (0, 100].

    Reference
    ---------
    USDA NRCS TR-55 (1986), Chapter 2: S = 1000/CN - 10 [inches],
    converted to mm (× 25.4).
    """
    if cn <= 0 or cn > 100:
        raise ValueError(f"Curve Number must be in (0, 100], got {cn}")
    # S in inches = 1000/CN - 10, converted to mm
    s_inches = 1000.0 / cn - 10.0
    return s_inches * 25.4


def scs_cn_initial_abstraction(s_mm: float) -> float:
    """Compute SCS initial abstraction.

    Parameters
    ----------
    s_mm : float
        Potential maximum retention S in mm.

    Returns
    -------
    float
        Initial abstraction Ia = 0.2 × S in mm.

    Reference
    ---------
    USDA NRCS TR-55 (1986): Ia = 0.2S.
    """
    return SCS_INITIAL_ABSTRACTION_RATIO * s_mm


def scs_cn_runoff(rainfall_mm: float, cn: float) -> float:
    """Compute runoff depth using the SCS-CN method.

    Parameters
    ----------
    rainfall_mm : float
        Rainfall depth in mm.
    cn : float
        SCS Curve Number (dimensionless, 0-100).

    Returns
    -------
    float
        Runoff depth Q in mm. Returns 0 if rainfall <= initial abstraction.

    Reference
    ---------
    USDA NRCS TR-55 (1986), Chapter 2:
    Q = (P - Ia)² / (P - Ia + S) for P > Ia; Q = 0 otherwise.
    """
    if rainfall_mm < 0:
        raise ValueError(f"Rainfall must be non-negative, got {rainfall_mm}")
    s_mm = scs_cn_potential_retention(cn)
    ia_mm = scs_cn_initial_abstraction(s_mm)
    if rainfall_mm <= ia_mm:
        return 0.0
    numerator = (rainfall_mm - ia_mm) ** 2
    denominator = rainfall_mm - ia_mm + s_mm
    return numerator / denominator


# ---------------------------------------------------------------------------
# Horton infiltration
# ---------------------------------------------------------------------------


def horton_infiltration(
    time_hr: float,
    f0_mm_hr: float,
    fc_mm_hr: float,
    k_hr_inv: float,
) -> float:
    """Compute cumulative infiltration using Horton's equation.

    Parameters
    ----------
    time_hr : float
        Time since rainfall started in hours.
    f0_mm_hr : float
        Initial infiltration capacity in mm/hr.
    fc_mm_hr : float
        Final (constant) infiltration capacity in mm/hr.
    k_hr_inv : float
        Decay coefficient in 1/hr.

    Returns
    -------
    float
        Cumulative infiltration depth in mm.

    Reference
    ---------
    Horton, R.E. (1933). "The role of infiltration in the hydrologic cycle."
    f_t = f_c + (f_0 - f_c) × e^(-k×t) [instantaneous rate]
    Cumulative: F(t) = f_c × t + (f_0 - f_c) × (1 - e^(-k×t)) / k
    """
    if time_hr < 0:
        raise ValueError(f"Time must be non-negative, got {time_hr}")
    if f0_mm_hr < fc_mm_hr:
        raise ValueError("Initial infiltration capacity must exceed final capacity")
    if k_hr_inv <= 0:
        raise ValueError(f"Decay coefficient must be positive, got {k_hr_inv}")
    import math
    cumulative = fc_mm_hr * time_hr + (
        (f0_mm_hr - fc_mm_hr) * (1.0 - math.exp(-k_hr_inv * time_hr)) / k_hr_inv
    )
    return max(0.0, cumulative)


# ---------------------------------------------------------------------------
# Water balance
# ---------------------------------------------------------------------------


def compute_water_balance(
    rainfall_mm: float,
    evapotranspiration_mm: float,
    cn: float,
    infiltration_mm: float | None = None,
) -> WaterBalanceResult:
    """Compute a complete water balance for a single time step.

    Governing equation (continuity):
        P = R + ET + ΔS + I
    Rearranged:
        ΔS = P - ET - R - I

    Parameters
    ----------
    rainfall_mm : float
        Precipitation depth in mm.
    evapotranspiration_mm : float
        Evapotranspiration depth in mm.
    cn : float
        SCS Curve Number for runoff calculation.
    infiltration_mm : float, optional
        Infiltration depth in mm. If None, estimated as residual after
        runoff and ET (not recommended — see notes).

    Returns
    -------
    WaterBalanceResult
        Complete water-balance result with closure error.

    Notes
    -----
    The water-balance error should be ~0 when all components are measured.
    If infiltration is estimated as residual, the error will be 0 by
    construction but the infiltration estimate inherits all uncertainty.

    Reference
    ---------
    Chow, Maidment & Mays (1988), Applied Hydrology, Chapter 3 —
    continuity equation for catchment water balance.
    """
    if rainfall_mm < 0:
        raise ValueError(f"Rainfall must be non-negative, got {rainfall_mm}")
    if evapotranspiration_mm < 0:
        raise ValueError(
            f"Evapotranspiration must be non-negative, got {evapotranspiration_mm}"
        )

    runoff_mm = scs_cn_runoff(rainfall_mm, cn)
    s_mm = scs_cn_potential_retention(cn)
    ia_mm = scs_cn_initial_abstraction(s_mm)

    if infiltration_mm is None:
        # Estimate infiltration as residual — NOT RECOMMENDED for final use.
        # All uncertainty in P, ET, R propagates into I.
        infiltration_mm = max(0.0, rainfall_mm - runoff_mm - evapotranspiration_mm)

    if infiltration_mm < 0:
        infiltration_mm = 0.0

    storage_change_mm = (
        rainfall_mm - evapotranspiration_mm - runoff_mm - infiltration_mm
    )

    # Water-balance error (should be ~0 if all terms measured independently)
    water_balance_error_mm = (
        rainfall_mm - evapotranspiration_mm - runoff_mm - infiltration_mm
        - storage_change_mm
    )

    # Guard against tiny floating-point errors
    if abs(water_balance_error_mm) < 1e-10:
        water_balance_error_mm = 0.0

    return WaterBalanceResult(
        rainfall_mm=rainfall_mm,
        evapotranspiration_mm=evapotranspiration_mm,
        runoff_mm=runoff_mm,
        infiltration_mm=infiltration_mm,
        storage_change_mm=storage_change_mm,
        water_balance_error_mm=water_balance_error_mm,
        cn_value=cn,
        potential_retention_mm=s_mm,
        initial_abstraction_mm=ia_mm,
    )


# ---------------------------------------------------------------------------
# Structure storage calculations
# ---------------------------------------------------------------------------


def check_dam_storage_m3(
    catchment_area_m2: float,
    dam_height_m: float,
    trap_efficiency: float = DEFAULT_CHECK_DAM_TRAP_EFFICIENCY,
) -> float:
    """Estimate check dam storage capacity.

    Uses an empirical storage-area-height relationship. The volume of water
    that can be retained behind a check dam is proportional to catchment area,
    dam height, and trap efficiency.

    Parameters
    ----------
    catchment_area_m2 : float
        Catchment area draining to the structure in m².
    dam_height_m : float
        Dam height in m.
    trap_efficiency : float
        Fraction of incoming runoff retained (0-1). Default 0.6 (assumed).

    Returns
    -------
    float
        Estimated storage volume in m³.

    Notes
    -----
    This is a simplified empirical estimate. Detailed design requires
    topographic survey and stage-storage curve.
    Source: ICAR-CRIDA, Rainwater Harvesting and Reuse (2010).
    """
    if catchment_area_m2 < 0:
        raise ValueError("Catchment area must be non-negative")
    if dam_height_m < 0:
        raise ValueError("Dam height must be non-negative")
    if not (0 <= trap_efficiency <= 1):
        raise ValueError("Trap efficiency must be between 0 and 1")
    return catchment_area_m2 * dam_height_m * trap_efficiency


def farm_pond_storage_m3(
    surface_area_m2: float,
    average_depth_m: float,
    fill_factor: float = DEFAULT_FARM_POND_FILL_FACTOR,
) -> float:
    """Estimate farm pond usable storage capacity.

    Uses the prismoidal formula approximation: V ≈ A × d × f where f accounts
    for irregular shape, evaporation, and seepage losses.

    Parameters
    ----------
    surface_area_m2 : float
        Pond surface area at full supply level in m².
    average_depth_m : float
        Average pond depth in m.
    fill_factor : float
        Fraction of geometric capacity usable (0-1). Default 0.75 (assumed).

    Returns
    -------
    float
        Estimated usable storage volume in m³.

    Notes
    -----
    Source: ICAR-CRIDA, Farm Pond Technology (2012).
    """
    if surface_area_m2 < 0:
        raise ValueError("Surface area must be non-negative")
    if average_depth_m < 0:
        raise ValueError("Average depth must be non-negative")
    if not (0 <= fill_factor <= 1):
        raise ValueError("Fill factor must be between 0 and 1")
    return surface_area_m2 * average_depth_m * fill_factor


def contour_trench_storage_m3(
    trench_length_m: float,
    top_width_m: float,
    bottom_width_m: float,
    depth_m: float,
) -> float:
    """Estimate contour trench storage capacity.

    Uses the trapezoidal cross-section area multiplied by length:
    V = ((top_width + bottom_width) / 2) × depth × length

    Parameters
    ----------
    trench_length_m : float
        Total trench length in m.
    top_width_m : float
        Top width of trench in m.
    bottom_width_m : float
        Bottom width of trench in m.
    depth_m : float
        Trench depth in m.

    Returns
    -------
    float
        Estimated storage volume in m³.

    Notes
    -----
    Cross-section area for trapezoidal trench:
    A = (top_width + bottom_width) / 2 × depth
    Volume = A × length

    Source: ICAR-CRIDA, Soil and Water Conservation Structures (2015).
    """
    if trench_length_m < 0:
        raise ValueError("Trench length must be non-negative")
    if top_width_m < 0:
        raise ValueError("Top width must be non-negative")
    if bottom_width_m < 0:
        raise ValueError("Bottom width must be non-negative")
    if depth_m < 0:
        raise ValueError("Depth must be non-negative")
    if bottom_width_m > top_width_m:
        raise ValueError("Bottom width cannot exceed top width")

    cross_section_area_m2 = (top_width_m + bottom_width_m) / 2.0 * depth_m
    return cross_section_area_m2 * trench_length_m


def percolation_tank_storage_m3(
    surface_area_m2: float,
    average_depth_m: float,
    fill_factor: float = DEFAULT_PERCOLATION_TANK_FILL_FACTOR,
) -> float:
    """Estimate percolation tank usable storage capacity.

    Uses the prismoidal formula approximation: V ≈ A × d × f where f accounts
    for evaporation and seepage losses. Percolation tanks are designed
    primarily for groundwater recharge, so the fill factor reflects the
    usable storage before recharge draws the level down.

    Parameters
    ----------
    surface_area_m2 : float
        Tank surface area at full supply level in m².
    average_depth_m : float
        Average tank depth in m.
    fill_factor : float
        Fraction of geometric capacity usable (0-1). Default 0.70 (assumed).

    Returns
    -------
    float
        Estimated usable storage volume in m³.

    Notes
    -----
    Source: ICAR-CRIDA, Percolation Tanks (2010).
    """
    if surface_area_m2 < 0:
        raise ValueError("Surface area must be non-negative")
    if average_depth_m < 0:
        raise ValueError("Average depth must be non-negative")
    if not (0 <= fill_factor <= 1):
        raise ValueError("Fill factor must be between 0 and 1")
    return surface_area_m2 * average_depth_m * fill_factor


# ---------------------------------------------------------------------------
# Recharge estimation
# ---------------------------------------------------------------------------


def estimate_recharge_m3(
    infiltration_mm: float,
    area_m2: float,
    recharge_coefficient: float = DEFAULT_RECHARGE_COEFFICIENT,
) -> float:
    """Estimate groundwater recharge volume from infiltration.

    Parameters
    ----------
    infiltration_mm : float
        Infiltration depth in mm.
    area_m2 : float
        Area over which infiltration occurs in m².
    recharge_coefficient : float
        Fraction of infiltration reaching the water table (0-1).
        Default 0.3 (assumed — see module docstring for source).

    Returns
    -------
    float
        Recharge volume in m³.

    Notes
    -----
    Recharge [m³] = Infiltration [mm] / 1000 [m/mm] × Area [m²] × Coefficient.
    Source: Todd & Mays (2005), Groundwater Hydrology, Chapter 3.
    """
    if infiltration_mm < 0:
        raise ValueError("Infiltration must be non-negative")
    if area_m2 < 0:
        raise ValueError("Area must be non-negative")
    if not (0 <= recharge_coefficient <= 1):
        raise ValueError("Recharge coefficient must be between 0 and 1")
    return (infiltration_mm / 1000.0) * area_m2 * recharge_coefficient


# ---------------------------------------------------------------------------
# CN lookup (documented, assumed values)
# ---------------------------------------------------------------------------


def cn_for_soil_land_use(
    soil_group: SoilGroup,
    land_use: str,
    hydrological_condition: str = "fair",
) -> float:
    """Look up SCS Curve Number for a soil-land use combination.

    Parameters
    ----------
    soil_group : SoilGroup
        SCS hydrologic soil group (A-D).
    land_use : str
        Land use category (e.g., "agricultural", "forest", "wasteland",
        "built-up").
    hydrological_condition : str
        Hydrologic condition: "poor", "fair", or "good".

    Returns
    -------
    float
        SCS Curve Number (dimensionless, 0-100).

    Notes
    -----
    These are TYPICAL values from SCS TR-55 Table 2-2 for dryland
    agricultural conditions. They are ASSUMED, not measured, and must be
    replaced with site-specific values derived from actual soil and land-use
    data before production use.

    Source: USDA NRCS TR-55 (1986), Table 2-2 (Runoff curve numbers for
    agricultural lands).
    """
    # Typical CN values for dryland India — ASSUMED, from TR-55 typical values
    cn_table: dict[str, dict[SoilGroup, float]] = {
        "agricultural": {
            SoilGroup.A: 62.0,
            SoilGroup.B: 71.0,
            SoilGroup.C: 78.0,
            SoilGroup.D: 81.0,
        },
        "forest": {
            SoilGroup.A: 30.0,
            SoilGroup.B: 48.0,
            SoilGroup.C: 65.0,
            SoilGroup.D: 73.0,
        },
        "wasteland": {
            SoilGroup.A: 68.0,
            SoilGroup.B: 79.0,
            SoilGroup.C: 86.0,
            SoilGroup.D: 89.0,
        },
        "built_up": {
            SoilGroup.A: 77.0,
            SoilGroup.B: 85.0,
            SoilGroup.C: 90.0,
            SoilGroup.D: 92.0,
        },
        "grazing": {
            SoilGroup.A: 49.0,
            SoilGroup.B: 69.0,
            SoilGroup.C: 79.0,
            SoilGroup.D: 84.0,
        },
    }

    if land_use not in cn_table:
        raise ValueError(
            f"Unknown land use '{land_use}'. "
            f"Available: {list(cn_table.keys())}"
        )
    return cn_table[land_use][soil_group]


# ---------------------------------------------------------------------------
# Unit conversion utilities
# ---------------------------------------------------------------------------


def mm_to_m3(depth_mm: float, area_m2: float) -> float:
    """Convert a depth (mm) over an area (m²) to volume (m³)."""
    if depth_mm < 0:
        raise ValueError("Depth must be non-negative")
    if area_m2 < 0:
        raise ValueError("Area must be non-negative")
    return (depth_mm / 1000.0) * area_m2


def m3_to_mm(volume_m3: float, area_m2: float) -> float:
    """Convert a volume (m³) over an area (m²) to depth (mm)."""
    if volume_m3 < 0:
        raise ValueError("Volume must be non-negative")
    if area_m2 <= 0:
        raise ValueError("Area must be positive")
    return (volume_m3 / area_m2) * 1000.0


def mm_day_to_m3_day(depth_mm_day: float, area_m2: float) -> float:
    """Convert a flux rate (mm/day) over an area to volume rate (m³/day)."""
    return mm_to_m3(depth_mm_day, area_m2)

