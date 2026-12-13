"""Rainfall visualization for IMD gridded data.

Creates:
- Daily rainfall time series plots
- Monthly rainfall totals plots
- Annual rainfall totals plots
- Spatial rainfall maps (where data supports them)

All plots use matplotlib. No data is modified - visualizations are
read-only representations of the rainfall dataset.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import xarray as xr

from src.utils.logging_config import get_logger


class RainfallVisualizer:
    """Visualizer for IMD rainfall datasets.

    Parameters
    ----------
    output_dir : str or Path, optional
        Directory for saving figures. Defaults to data/outputs/imd/.
    """

    def __init__(self, output_dir: Optional[str | Path] = None) -> None:
        self.logger = get_logger(__name__)

        if output_dir is None:
            from src.utils.path_manager import OUTPUTS_DIR
            self.output_dir = OUTPUTS_DIR / "imd"
        else:
            self.output_dir = Path(output_dir)

        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logger.info("RainfallVisualizer initialized: output_dir=%s", self.output_dir)

    # ------------------------------------------------------------------
    # Daily rainfall plot
    # ------------------------------------------------------------------

    def plot_daily_rainfall(
        self,
        ds: xr.Dataset,
        filename: str = "daily_rainfall.png",
        spatial_mean: bool = True,
        show: bool = False,
    ) -> Path:
        """Plot daily rainfall time series.

        Parameters
        ----------
        ds : xr.Dataset
            Rainfall dataset with 'rainfall' variable (mm/day).
        filename : str
            Output filename.
        spatial_mean : bool
            If True, plot spatial mean. If False, plot spatial max.
        show : bool
            If True, display the plot interactively.

        Returns
        -------
        Path
            Path to the saved figure.
        """
        if "rainfall" not in ds.data_vars:
            raise ValueError("Dataset must contain 'rainfall' variable")

        rainfall = ds["rainfall"]

        if spatial_mean:
            series = rainfall.mean(dim=["lat", "lon"], skipna=True)
            label = "Spatial mean rainfall"
        else:
            series = rainfall.max(dim=["lat", "lon"], skipna=True)
            label = "Spatial max rainfall"

        fig, ax = plt.subplots(figsize=(12, 5))
        series.plot(ax=ax, color="steelblue", linewidth=1)
        ax.set_ylabel("Rainfall (mm/day)")
        ax.set_xlabel("Date")
        ax.set_title(f"Daily {label} - IMD Gridded Rainfall")
        ax.grid(True, alpha=0.3)

        out_path = self.output_dir / filename
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        self.logger.info("Saved daily rainfall plot: %s", out_path)

        if show:
            plt.show()
        plt.close(fig)

        return out_path

    # ------------------------------------------------------------------
    # Monthly rainfall plot
    # ------------------------------------------------------------------

    def plot_monthly_rainfall(
        self,
        ds: xr.Dataset,
        filename: str = "monthly_rainfall.png",
        show: bool = False,
    ) -> Path:
        """Plot monthly rainfall totals.

        Parameters
        ----------
        ds : xr.Dataset
            Daily rainfall dataset.
        filename : str
            Output filename.
        show : bool
            If True, display the plot interactively.

        Returns
        -------
        Path
            Path to the saved figure.
        """
        if "rainfall" not in ds.data_vars:
            raise ValueError("Dataset must contain 'rainfall' variable")

        monthly = ds["rainfall"].resample(time="1ME").sum(skipna=False)

        fig, ax = plt.subplots(figsize=(12, 5))
        monthly.plot(ax=ax, color="darkgreen", linewidth=1.5)
        ax.set_ylabel("Rainfall (mm/month)")
        ax.set_xlabel("Date")
        ax.set_title("Monthly Total Rainfall - IMD Gridded Data")
        ax.grid(True, alpha=0.3)

        out_path = self.output_dir / filename
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        self.logger.info("Saved monthly rainfall plot: %s", out_path)

        if show:
            plt.show()
        plt.close(fig)

        return out_path

    # ------------------------------------------------------------------
    # Annual rainfall plot
    # ------------------------------------------------------------------

    def plot_annual_rainfall(
        self,
        ds: xr.Dataset,
        filename: str = "annual_rainfall.png",
        show: bool = False,
    ) -> Path:
        """Plot annual rainfall totals as a bar chart.

        Parameters
        ----------
        ds : xr.Dataset
            Daily rainfall dataset.
        filename : str
            Output filename.
        show : bool
            If True, display the plot interactively.

        Returns
        -------
        Path
            Path to the saved figure.
        """
        if "rainfall" not in ds.data_vars:
            raise ValueError("Dataset must contain 'rainfall' variable")

        annual = ds["rainfall"].resample(time="1YE").sum(skipna=False)
        years = [np.datetime_as_string(t, unit="Y") for t in annual.time.values]
        values = annual.values

        fig, ax = plt.subplots(figsize=(12, 5))
        ax.bar(years, values, color="darkgreen", alpha=0.7)
        ax.set_ylabel("Rainfall (mm/year)")
        ax.set_xlabel("Year")
        ax.set_title("Annual Total Rainfall - IMD Gridded Data")
        ax.grid(True, alpha=0.3, axis="y")
        plt.xticks(rotation=45)

        out_path = self.output_dir / filename
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        self.logger.info("Saved annual rainfall plot: %s", out_path)

        if show:
            plt.show()
        plt.close(fig)

        return out_path

    # ------------------------------------------------------------------
    # Spatial rainfall map
    # ------------------------------------------------------------------

    def plot_spatial_rainfall_map(
        self,
        ds: xr.Dataset,
        time_index: int = 0,
        filename: Optional[str] = None,
        cmap: str = "YlGnBu",
        show: bool = False,
    ) -> Path:
        """Plot a spatial rainfall map for a single time step.

        Parameters
        ----------
        ds : xr.Dataset
            Rainfall dataset with 2D spatial dimensions (lat, lon).
        time_index : int
            Index of the time step to plot.
        filename : str, optional
            Output filename. Defaults to spatial_rainfall_t{time_index}.png.
        cmap : str
            Colormap for the map.
        show : bool
            If True, display the plot interactively.

        Returns
        -------
        Path
            Path to the saved figure.
        """
        if "rainfall" not in ds.data_vars:
            raise ValueError("Dataset must contain 'rainfall' variable")

        if filename is None:
            filename = f"spatial_rainfall_t{time_index}.png"

        rainfall_2d = ds["rainfall"].isel(time=time_index)
        time_str = np.datetime_as_string(rainfall_2d.time.values, unit="D")

        fig, ax = plt.subplots(figsize=(10, 8))

        # Use pcolormesh for spatial plot
        rainfall_2d.plot(
            ax=ax,
            cmap=cmap,
            add_colorbar=True,
            cbar_kwargs={"label": "Rainfall (mm/day)"},
        )

        ax.set_title(f"Spatial Rainfall Map - {time_str} - IMD Gridded Data")
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")

        out_path = self.output_dir / filename
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        self.logger.info("Saved spatial rainfall map: %s", out_path)

        if show:
            plt.show()
        plt.close(fig)

        return out_path

    # ------------------------------------------------------------------
    # Summary figure
    # ------------------------------------------------------------------

    def plot_summary(
        self,
        ds: xr.Dataset,
        filename: str = "rainfall_summary.png",
        show: bool = False,
    ) -> Path:
        """Create a summary figure with daily, monthly, and annual plots.

        Parameters
        ----------
        ds : xr.Dataset
            Daily rainfall dataset.
        filename : str
            Output filename.
        show : bool
            If True, display the plot interactively.

        Returns
        -------
        Path
            Path to the saved figure.
        """
        if "rainfall" not in ds.data_vars:
            raise ValueError("Dataset must contain 'rainfall' variable")

        daily_mean = ds["rainfall"].mean(dim=["lat", "lon"], skipna=True)
        monthly = ds["rainfall"].resample(time="1ME").sum(skipna=False)
        annual = ds["rainfall"].resample(time="1YE").sum(skipna=False)

        fig, axes = plt.subplots(3, 1, figsize=(12, 12))

        # Daily
        daily_mean.plot(ax=axes[0], color="steelblue", linewidth=1)
        axes[0].set_ylabel("Rainfall (mm/day)")
        axes[0].set_title("Daily Spatial Mean Rainfall")
        axes[0].grid(True, alpha=0.3)

        # Monthly
        monthly.plot(ax=axes[1], color="darkgreen", linewidth=1.5)
        axes[1].set_ylabel("Rainfall (mm/month)")
        axes[1].set_title("Monthly Total Rainfall")
        axes[1].grid(True, alpha=0.3)

        # Annual
        years = [np.datetime_as_string(t, unit="Y") for t in annual.time.values]
        values = annual.values
        axes[2].bar(years, values, color="darkgreen", alpha=0.7)
        axes[2].set_ylabel("Rainfall (mm/year)")
        axes[2].set_xlabel("Year")
        axes[2].set_title("Annual Total Rainfall")
        axes[2].grid(True, alpha=0.3, axis="y")
        plt.setp(axes[2].xaxis.get_majorticklabels(), rotation=45)

        plt.tight_layout()

        out_path = self.output_dir / filename
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        self.logger.info("Saved rainfall summary figure: %s", out_path)

        if show:
            plt.show()
        plt.close(fig)

        return out_path
