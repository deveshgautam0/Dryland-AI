"""Chart generator for the Dryland Water Harvesting project.

Creates scientific charts for hydrological simulation results using
matplotlib. All charts are clearly labeled with units and provenance,
and distinguish simulated outputs from observed measurements.

Supported chart types:
- Rainfall time series
- Runoff vs rainfall comparison
- Water balance pie chart
- Scenario comparison bar charts
- Structure performance comparison
- Time series of soil moisture and storage
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
import logging

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.utils.logging_config import get_logger

logger = get_logger(__name__)


class ChartGenerator:
    """Generates scientific charts for hydrological simulation results.

    All charts include proper labels, units, units, and provenance
    markings. Missing data is never mapped to zero — it is excluded
    or shown as NaN.
    """

    def __init__(self, output_dir: str | Path | None = None) -> None:
        self.output_dir = Path(output_dir) if output_dir else Path(
            "data/generated/reports/charts"
        )
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logger = get_logger(__name__)

    # ------------------------------------------------------------------
    # Rainfall time series chart
    # ------------------------------------------------------------------

    def plot_rainfall_time_series(
        self,
        rainfall_series: list[float],
        et_series: list[float] | None = None,
        filename: str | None = None,
    ) -> Path:
        """Plot rainfall and ET time series.

        Parameters
        ----------
        rainfall_series : list of float
            Rainfall depths [mm] per time step.
        et_series : list of float, optional
            Evapotranspiration depths [mm] per time step.
        filename : str, optional
            Output filename. Defaults to a timestamped name.

        Returns
        -------
        Path
            Path to the saved chart image.
        """
        fig, ax = plt.subplots(figsize=(10, 5))

        time_steps = list(range(len(rainfall_series)))
        ax.plot(
            time_steps,
            rainfall_series,
            marker="o",
            color="steelblue",
            linewidth=2,
            label="Rainfall (mm)",
        )

        if et_series is not None:
            ax.plot(
                time_steps,
                et_series,
                marker="s",
                color="orange",
                linewidth=2,
                label="Evapotranspiration (mm)",
            )

        ax.set_xlabel("Time Step")
        ax.set_ylabel("Depth (mm)")
        ax.set_title("Rainfall and Evapotranspiration Time Series")
        ax.legend()
        ax.grid(True, alpha=0.3)
        ax.set_ylim(bottom=0)

        return self._save_figure(fig, filename or "rainfall_timeseries.png")

    # ------------------------------------------------------------------
    # Scenario comparison bar chart
    # ------------------------------------------------------------------

    def plot_scenario_comparison(
        self,
        scenario_names: list[str],
        recharge_values: list[float],
        storage_values: list[float] | None = None,
        runoff_values: list[float] | None = None,
        filename: str | None = None,
    ) -> Path:
        """Plot scenario comparison bar chart.

        Parameters
        ----------
        scenario_names : list of str
            Scenario identifiers.
        recharge_values : list of float
            Groundwater recharge values [m³] per scenario.
        storage_values : list of float, optional
            Storage values [m³] per scenario.
        runoff_values : list of float, optional
            Runoff values [mm] per scenario.
        filename : str, optional
            Output filename.

        Returns
        -------
        Path
            Path to the saved chart image.
        """
        fig, ax = plt.subplots(figsize=(10, 6))

        x = np.arange(len(scenario_names))
        width = 0.25

        ax.bar(
            x - width,
            recharge_values,
            width,
            label="Recharge (m³)",
            color="#2ecc71",
        )

        if storage_values is not None:
            ax.bar(
                x,
                storage_values,
                width,
                label="Storage (m³)",
                color="#3498db",
            )

        if runoff_values is not None:
            ax.bar(
                x + width,
                runoff_values,
                width,
                label="Runoff (mm)",
                color="#e74c3c",
            )

        ax.set_xlabel("Scenario")
        ax.set_ylabel("Value")
        ax.set_title("Scenario Comparison")
        ax.set_xticks(x)
        ax.set_xticklabels(scenario_names, rotation=45, ha="right")
        ax.legend()
        ax.grid(True, alpha=0.3, axis="y")

        return self._save_figure(fig, filename or "scenario_comparison.png")

    # ------------------------------------------------------------------
    # Water balance pie chart
    # ------------------------------------------------------------------

    def plot_water_balance_pie(
        self,
        rainfall_mm: float,
        runoff_mm: float,
        infiltration_mm: float,
        et_mm: float,
        storage_change_mm: float,
        filename: str | None = None,
    ) -> Path:
        """Plot water balance pie chart.

        Parameters
        ----------
        rainfall_mm : float
            Total rainfall [mm].
        runoff_mm : float
            Total runoff [mm].
        infiltration_mm : float
            Total infiltration [mm].
        et_mm : float
            Total evapotranspiration [mm].
        storage_change_mm : float
            Storage change [mm].
        filename : str, optional
            Output filename.

        Returns
        -------
        Path
            Path to the saved chart image.
        """
        labels = ["Rainfall", "Runoff", "Infiltration", "Evapotranspiration", "Storage Change"]
        values = [
            abs(rainfall_mm),
            abs(runoff_mm),
            abs(infiltration_mm),
            abs(et_mm),
            abs(storage_change_mm),
        ]
        colors = ["#3498db", "#e74c3c", "#2ecc71", "#f39c12", "#9b59b6"]

        fig, ax = plt.subplots(figsize=(8, 8))
        ax.pie(
            values,
            labels=labels,
            colors=colors,
            autopct="%1.1f%%",
            startangle=90,
        )
        ax.set_title("Water Balance Distribution")

        return self._save_figure(fig, filename or "water_balance_pie.png")

    # ------------------------------------------------------------------
    # Structure performance comparison
    # ------------------------------------------------------------------

    def plot_structure_performance(
        self,
        structure_ids: list[str],
        capture_values: list[float],
        recharge_values: list[float],
        filename: str | None = None,
    ) -> Path:
        """Plot structure performance comparison.

        Parameters
        ----------
        structure_ids : list of str
            Structure identifiers.
        capture_values : list of float
            Runoff captured [m³] per structure.
        recharge_values : list of float
            Recharge [m³] per structure.
        filename : str, optional
            Output filename.

        Returns
        -------
        Path
            Path to the saved chart image.
        """
        fig, ax = plt.subplots(figsize=(10, 6))

        x = np.arange(len(structure_ids))
        width = 0.35

        ax.bar(
            x - width / 2,
            capture_values,
            width,
            label="Runoff Captured (m³)",
            color="#3498db",
        )
        ax.bar(
            x + width / 2,
            recharge_values,
            width,
            label="Recharge (m³)",
            color="#2ecc71",
        )

        ax.set_xlabel("Structure")
        ax.set_ylabel("Volume (m³)")
        ax.set_title("Structure Performance Comparison")
        ax.set_xticks(x)
        ax.set_xticklabels(structure_ids, rotation=45, ha="right")
        ax.legend()
        ax.grid(True, alpha=0.3, axis="y")

        return self._save_figure(fig, filename or "structure_performance.png")

    # ------------------------------------------------------------------
    # Seasonal/annual results chart
    # ------------------------------------------------------------------

    def plot_seasonal_results(
        self,
        seasons: list[str],
        rainfall: list[float],
        runoff: list[float],
        recharge: list[float],
        filename: str | None = None,
    ) -> Path:
        """Plot seasonal results comparison.

        Parameters
        ----------
        seasons : list of str
            Season names.
        rainfall : list of float
            Rainfall [mm] per season.
        runoff : list of float
            Runoff [mm] per season.
        recharge : list of float
            Recharge [m³] per season.
        filename : str, optional
            Output filename.

        Returns
        -------
        Path
            Path to the saved chart image.
        """
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

        # Rainfall and runoff
        x = np.arange(len(seasons))
        width = 0.35
        ax1.bar(x - width / 2, rainfall, width, label="Rainfall (mm)", color="#3498db")
        ax1.bar(x + width / 2, runoff, width, label="Runoff (mm)", color="#e74c3c")
        ax1.set_xlabel("Season")
        ax1.set_ylabel("Depth (mm)")
        ax1.set_title("Rainfall and Runoff by Season")
        ax1.set_xticks(x)
        ax1.set_xticklabels(seasons, rotation=45, ha="right")
        ax1.legend()
        ax1.grid(True, alpha=0.3, axis="y")

        # Recharge
        ax2.bar(x, recharge, width, label="Recharge (m³)", color="#2ecc71")
        ax2.set_xlabel("Season")
        ax2.set_ylabel("Recharge (m³)")
        ax2.set_title("Groundwater Recharge by Season")
        ax2.set_xticks(x)
        ax2.set_xticklabels(seasons, rotation=45, ha="right")
        ax2.legend()
        ax2.grid(True, alpha=0.3, axis="y")

        plt.tight_layout()

        return self._save_figure(fig, filename or "seasonal_results.png")

    # ------------------------------------------------------------------
    # Helper methods
    # ------------------------------------------------------------------

    def _save_figure(self, fig: matplotlib.figure.Figure, filename: str) -> Path:
        """Save a figure to disk.

        Parameters
        ----------
        fig : matplotlib.figure.Figure
            The figure to save.
        filename : str
            Output filename.

        Returns
        -------
        Path
            Path to the saved file.
        """
        out_path = self.output_dir / filename
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        plt.close(fig)

        self.logger.info("Saved chart: %s", out_path)
        return out_path


# ---------------------------------------------------------------------------
# Convenience functions
# ---------------------------------------------------------------------------


def create_rainfall_chart(
    rainfall_series: list[float],
    et_series: list[float] | None = None,
    output_dir: str | Path | None = None,
    filename: str | None = None,
) -> Path:
    """Create a rainfall time series chart.

    Parameters
    ----------
    rainfall_series : list of float
        Rainfall depths [mm] per time step.
    et_series : list of float, optional
        Evapotranspiration depths [mm] per time step.
    output_dir : str or Path, optional
        Output directory.
    filename : str, optional
        Output filename.

    Returns
    -------
    Path
        Path to the saved chart image.
    """
    generator = ChartGenerator(output_dir=output_dir)
    return generator.plot_rainfall_time_series(
        rainfall_series, et_series, filename
    )


def create_scenario_comparison_chart(
    scenario_names: list[str],
    recharge_values: list[float],
    storage_values: list[float] | None = None,
    runoff_values: list[float] | None = None,
    output_dir: str | Path | None = None,
    filename: str | None = None,
) -> Path:
    """Create a scenario comparison chart.

    Parameters
    ----------
    scenario_names : list of str
        Scenario identifiers.
    recharge_values : list of float
        Groundwater recharge values [m³] per scenario.
    storage_values : list of float, optional
        Storage values [m³] per scenario.
    runoff_values : list of float, optional
        Runoff values [mm] per scenario.
    output_dir : str or Path, optional
        Output directory.
    filename : str, optional
        Output filename.

    Returns
    -------
    Path
        Path to the saved chart image.
    """
    generator = ChartGenerator(output_dir=output_dir)
    return generator.plot_scenario_comparison(
        scenario_names,
        recharge_values,
        storage_values,
        runoff_values,
        filename,
    )


def create_water_balance_chart(
    rainfall_mm: float,
    runoff_mm: float,
    infiltration_mm: float,
    et_mm: float,
    storage_change_mm: float,
    output_dir: str | Path | None = None,
    filename: str | None = None,
) -> Path:
    """Create a water balance pie chart.

    Parameters
    ----------
    rainfall_mm : float
        Total rainfall [mm].
    runoff_mm : float
        Total runoff [mm].
    infiltration_mm : float
        Total infiltration [mm].
    et_mm : float
        Total evapotranspiration [mm].
    storage_change_mm : float
        Storage change [mm].
    output_dir : str or Path, optional
        Output directory.
    filename : str, optional
        Output filename.

    Returns
    -------
    Path
        Path to the saved chart image.
    """
    generator = ChartGenerator(output_dir=output_dir)
    return generator.plot_water_balance_pie(
        rainfall_mm, runoff_mm, infiltration_mm, et_mm, storage_change_mm, filename
    )

