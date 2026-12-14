#!/usr/bin/env python3
"""
Scenario framework for water-harvesting simulation.

Supports seasonal, annual, and rainfall-variation scenarios (SIM-005,
SIM-006 of the requirements matrix). Each scenario type defines the temporal
resolution, input requirements, and output aggregation for a simulation run.

Also provides scenario comparison capabilities for evaluating water-harvesting
alternatives (SIM-003, SIM-004):
- No additional harvesting intervention (baseline)
- Individual harvesting structures
- Combinations of structures
- Different structure parameters
- Different rainfall conditions

All scenario results are simulated outputs — clearly distinguished from
observed measurements.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ScenarioConfig:
    """Configuration for a simulation scenario.

    Attributes
    ----------
    scenario_id : str
        Unique scenario identifier.
    scenario_type : str
        Type: "seasonal", "annual", or "rainfall_variation".
    start_date : str
        Simulation start date (ISO 8601).
    end_date : str
        Simulation end date (ISO 8601).
    time_step_hr : float
        Simulation time step in hours.
    rainfall_variation_factor : float
        Multiplier applied to baseline rainfall (1.0 = baseline).
        Used for rainfall-variation scenarios.
    structures : list[dict]
        List of structure configurations to simulate.
    """

    scenario_id: str
    scenario_type: str
    start_date: str
    end_date: str
    time_step_hr: float = 24.0
    rainfall_variation_factor: float = 1.0
    structures: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        valid_types = {"seasonal", "annual", "rainfall_variation"}
        if self.scenario_type not in valid_types:
            raise ValueError(
                f"Invalid scenario type '{self.scenario_type}'. "
                f"Valid types: {valid_types}"
            )
        if self.time_step_hr <= 0:
            raise ValueError(f"Time step must be positive, got {self.time_step_hr}")
        if self.rainfall_variation_factor < 0:
            raise ValueError(
                f"Rainfall variation factor must be non-negative, "
                f"got {self.rainfall_variation_factor}"
            )


@dataclass
class ScenarioResult:
    """Result of a scenario simulation.

    Attributes
    ----------
    scenario_id : str
    scenario_type : str
    period_start : str
    period_end : str
    total_rainfall_mm : float
        Total rainfall over the simulation period [mm].
    total_runoff_mm : float
        Total runoff over the period [mm].
    total_evapotranspiration_mm : float
        Total ET over the period [mm].
    total_infiltration_mm : float
        Total infiltration over the period [mm].
    total_recharge_m3 : float
        Total groundwater recharge [m³].
    total_storage_m3 : float
        Total structure storage at end of period [m³].
    structure_results : list[dict]
        Per-structure simulation results.
    water_balances : list[dict]
        Per-time-step water balance results.
    is_simulated : bool
        Always True — results are simulated, not observed.

    Comparison output fields (SIM-003, SIM-004):
    total_water_captured_m3 : float
        Total water captured by all structures [m³].
    total_water_stored_m3 : float
        Total water stored in all structures at end of period [m³].
    total_water_infiltrated_m3 : float
        Total water infiltrated through all structures [m³].
    total_water_losses_m3 : float
        Total water losses (evaporation + seepage + overflow) [m³].
    water_available_mm : float
        Remaining water availability after losses [mm].
    average_structure_utilisation : float
        Average capacity utilisation across all structures (0-1).
    n_spill_events : int
        Total number of spill events across all structures.
    """

    scenario_id: str
    scenario_type: str
    period_start: str
    period_end: str
    total_rainfall_mm: float
    total_runoff_mm: float
    total_evapotranspiration_mm: float
    total_infiltration_mm: float
    total_recharge_m3: float
    total_storage_m3: float
    structure_results: list[dict[str, Any]] = field(default_factory=list)
    water_balances: list[dict[str, Any]] = field(default_factory=list)
    is_simulated: bool = True
    total_water_captured_m3: float = 0.0
    total_water_stored_m3: float = 0.0
    total_water_infiltrated_m3: float = 0.0
    total_water_losses_m3: float = 0.0
    water_available_mm: float = 0.0
    average_structure_utilisation: float = 0.0
    n_spill_events: int = 0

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
            "total_water_captured_m3": self.total_water_captured_m3,
            "total_water_stored_m3": self.total_water_stored_m3,
            "total_water_infiltrated_m3": self.total_water_infiltrated_m3,
            "total_water_losses_m3": self.total_water_losses_m3,
            "water_available_mm": self.water_available_mm,
            "average_structure_utilisation": self.average_structure_utilisation,
            "n_spill_events": self.n_spill_events,
            "structure_results": self.structure_results,
            "water_balances": self.water_balances,
            "is_simulated": self.is_simulated,
        }


# ---------------------------------------------------------------------------
# Scenario builders
# ---------------------------------------------------------------------------


def create_seasonal_scenario(
    scenario_id: str,
    season_name: str,
    start_date: str,
    end_date: str,
    structures: list[dict[str, Any]] | None = None,
    time_step_hr: float = 24.0,
) -> ScenarioConfig:
    """Create a seasonal simulation scenario (SIM-005).

    Parameters
    ----------
    scenario_id : str
        Unique scenario identifier.
    season_name : str
        Name of the season (e.g., "monsoon", "post-monsoon", "summer").
    start_date : str
        Season start date (ISO 8601).
    end_date : str
        Season end date (ISO 8601).
    structures : list of dict, optional
        Structure configurations.
    time_step_hr : float
        Time step in hours (default 24 = daily).

    Returns
    -------
    ScenarioConfig
        Seasonal scenario configuration.
    """
    return ScenarioConfig(
        scenario_id=scenario_id,
        scenario_type="seasonal",
        start_date=start_date,
        end_date=end_date,
        time_step_hr=time_step_hr,
        rainfall_variation_factor=1.0,
        structures=structures or [],
    )


def create_annual_scenario(
    scenario_id: str,
    year: int,
    start_date: str,
    end_date: str,
    structures: list[dict[str, Any]] | None = None,
    time_step_hr: float = 24.0,
) -> ScenarioConfig:
    """Create an annual simulation scenario (SIM-006).

    Parameters
    ----------
    scenario_id : str
        Unique scenario identifier.
    year : int
        Calendar year being simulated.
    start_date : str
        Year start date (ISO 8601).
    end_date : str
        Year end date (ISO 8601).
    structures : list of dict, optional
        Structure configurations.
    time_step_hr : float
        Time step in hours (default 24 = daily).

    Returns
    -------
    ScenarioConfig
        Annual scenario configuration.
    """
    return ScenarioConfig(
        scenario_id=scenario_id,
        scenario_type="annual",
        start_date=start_date,
        end_date=end_date,
        time_step_hr=time_step_hr,
        rainfall_variation_factor=1.0,
        structures=structures or [],
    )


def create_rainfall_variation_scenario(
    scenario_id: str,
    base_scenario: ScenarioConfig,
    variation_factor: float,
) -> ScenarioConfig:
    """Create a rainfall-variation scenario.

    Modifies baseline rainfall by a factor to assess sensitivity to
    rainfall changes (climate variability scenarios).

    Parameters
    ----------
    scenario_id : str
        Unique scenario identifier.
    base_scenario : ScenarioConfig
        Base scenario to vary.
    variation_factor : float
        Multiplier on baseline rainfall (0.5 = 50% of baseline,
        1.5 = 150% of baseline).

    Returns
    -------
    ScenarioConfig
        Rainfall-variation scenario configuration.
    """
    return ScenarioConfig(
        scenario_id=scenario_id,
        scenario_type="rainfall_variation",
        start_date=base_scenario.start_date,
        end_date=base_scenario.end_date,
        time_step_hr=base_scenario.time_step_hr,
        rainfall_variation_factor=variation_factor,
        structures=base_scenario.structures,
    )


# ---------------------------------------------------------------------------
# Scenario comparison
# ---------------------------------------------------------------------------


@dataclass
class ScenarioComparison:
    """Comparison between two or more scenario results.

    Used for comparing water-harvesting alternatives (SIM-003, SIM-004)
    and evaluating structure effectiveness.

    Attributes
    ----------
    comparison_id : str
    scenario_results : list[ScenarioResult]
    metric : str
        Metric used to determine best scenario (e.g., "total_recharge_m3",
        "total_storage_m3", "water_available_mm").
    best_scenario_id : str | None
    best_value : float | None
    improvement_over_baseline : dict[str, float] | None
        Percentage improvement of each scenario over the baseline
        (no-intervention) scenario, keyed by scenario_id.
    """

    comparison_id: str
    scenario_results: list[ScenarioResult]
    metric: str
    best_scenario_id: str | None = None
    best_value: float | None = None
    improvement_over_baseline: dict[str, float] | None = None

    def to_dict(self) -> dict[str, Any]:
        """Return all fields as a dictionary."""
        return {
            "comparison_id": self.comparison_id,
            "scenario_results": [r.to_dict() for r in self.scenario_results],
            "metric": self.metric,
            "best_scenario_id": self.best_scenario_id,
            "best_value": self.best_value,
            "improvement_over_baseline": self.improvement_over_baseline,
        }


# ---------------------------------------------------------------------------
# Scenario comparator
# ---------------------------------------------------------------------------


class ScenarioComparator:
    """Compares water-harvesting scenarios for structure selection.

    Supports comparison of:
    - No additional harvesting intervention (baseline)
    - Individual harvesting structures
    - Combinations of structures
    - Different structure parameters
    - Different rainfall conditions

    All outputs are simulated — clearly distinguished from observed measurements.
    """

    def __init__(self) -> None:
        self.comparisons: list[ScenarioComparison] = []

    def compare(
        self,
        comparison_id: str,
        results: list[ScenarioResult],
        metric: str = "total_recharge_m3",
        baseline_scenario_id: str | None = None,
    ) -> ScenarioComparison:
        """Compare multiple scenario results.

        Parameters
        ----------
        comparison_id : str
            Unique comparison identifier.
        results : list of ScenarioResult
            Scenario results to compare.
        metric : str
            Metric to rank scenarios by.
        baseline_scenario_id : str, optional
            Scenario ID of the baseline (no-intervention) scenario.
            If None, the first result is treated as baseline.

        Returns
        -------
        ScenarioComparison
            Comparison result with best scenario and improvement metrics.
        """
        if not results:
            raise ValueError("At least one scenario result required")

        # Determine baseline
        baseline_id = baseline_scenario_id or results[0].scenario_id
        baseline_result = None
        for r in results:
            if r.scenario_id == baseline_id:
                baseline_result = r
                break

        # Find best scenario by metric
        best = None
        best_value = None
        for r in results:
            value = getattr(r, metric, None)
            if value is None:
                continue
            if best_value is None or value > best_value:
                best_value = value
                best = r.scenario_id

        # Compute improvement over baseline
        improvement: dict[str, float] = {}
        if baseline_result is not None:
            baseline_value = getattr(baseline_result, metric, None)
            if baseline_value is not None and baseline_value != 0:
                for r in results:
                    value = getattr(r, metric, None)
                    if value is not None:
                        improvement[r.scenario_id] = (
                            (value - baseline_value) / abs(baseline_value)
                        ) * 100.0

        comparison = ScenarioComparison(
            comparison_id=comparison_id,
            scenario_results=results,
            metric=metric,
            best_scenario_id=best,
            best_value=best_value,
            improvement_over_baseline=improvement if improvement else None,
        )
        self.comparisons.append(comparison)
        return comparison

    def get_summary_table(self, comparison_id: str) -> list[dict[str, Any]]:
        """Get a summary table of scenario comparison results.

        Parameters
        ----------
        comparison_id : str
            Comparison identifier.

        Returns
        -------
        list of dict
            Summary table rows, one per scenario.
        """
        for comp in self.comparisons:
            if comp.comparison_id == comparison_id:
                rows = []
                for r in comp.scenario_results:
                    rows.append({
                        "scenario_id": r.scenario_id,
                        "scenario_type": r.scenario_type,
                        "total_rainfall_mm": r.total_rainfall_mm,
                        "total_runoff_mm": r.total_runoff_mm,
                        "total_water_captured_m3": r.total_water_captured_m3,
                        "total_water_stored_m3": r.total_water_stored_m3,
                        "total_water_infiltrated_m3": r.total_water_infiltrated_m3,
                        "total_recharge_m3": r.total_recharge_m3,
                        "total_water_losses_m3": r.total_water_losses_m3,
                        "water_available_mm": r.water_available_mm,
                        "average_structure_utilisation": r.average_structure_utilisation,
                        "n_spill_events": r.n_spill_events,
                        "is_best": r.scenario_id == comp.best_scenario_id,
                    })
                return rows
        raise ValueError(f"Comparison '{comparison_id}' not found")

    def to_dict(self, comparison_id: str) -> dict[str, Any]:
        """Get a specific comparison as a dictionary."""
        for comp in self.comparisons:
            if comp.comparison_id == comparison_id:
                return comp.to_dict()
        raise ValueError(f"Comparison '{comparison_id}' not found")
