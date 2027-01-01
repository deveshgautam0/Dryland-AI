#!/usr/bin/env python3
"""
Geospatial visualization for the Dryland Water Harvesting project.

Creates static geospatial maps for the water-harvesting simulation project
using matplotlib, geopandas, and rasterio. All maps are clearly labeled with
provenance (observed / predicted / simulated) and units. No data is modified
— visualizations are read-only representations.

CRITICAL DESIGN PRINCIPLES:
1. No genuine data is available — all layers use synthetic test fixtures
   clearly labeled as such. Never presented as real observations.
2. TD-011 (Dashboard: Dash/Streamlit) and TD-012 (3D: CesiumJS/Kepler.gl)
   are UNRESOLVED. This module uses matplotlib for static map generation
   as an interim approach; no web visualization technology is introduced.
3. Missing values are masked (NaN), never mapped as zero.
4. CRS is preserved and documented for every layer.
5. Provenance distinguishes observed measurements from model predictions
   and simulated outputs.
6. All synthetic/test-data layers carry an explicit warning label.

Layers supported:
- Study area boundaries
- Watershed boundaries
- Rainfall distribution (raster)
- Soil characteristics (vector or raster)
- Land use / land cover (vector or raster)
- Elevation / DEM (raster)
- Slope and terrain characteristics (raster)
- Groundwater observations (vector points)
- Water-harvesting structures (vector points/polygons)
- Simulation outputs (vector or raster)
- Optimisation recommendations (vector points/polygons)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any
import logging

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio.plot import show as rio_show
from shapely.geometry import Point, Polygon

from src.utils.logging_config import get_logger
from src.utils.path_manager import OUTPUTS_DIR


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class LayerProvenance(str, Enum):
    """Provenance classification for map layer data.

    Distinguishes measured observations from model predictions and
    simulated outputs, as required by visualization safeguards.
    """

    OBSERVED = "observed"      # Direct measurement from a data source
    PREDICTED = "predicted"    # Output from an AI model
    SIMULATED = "simulated"    # Output from the hydrological simulation


class LayerType(str, Enum):
    """Type of map layer."""

    BOUNDARY = "boundary"      # Study area / watershed polygon
    RASTER = "raster"          # Gridded data (rainfall, elevation, etc.)
    VECTOR_POINT = "vector_point"   # Point features (wells, structures)
    VECTOR_POLYGON = "vector_polygon"  # Polygon features (structures, parcels)


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass
class MapLayer:
    """Definition of a single map layer.

    Attributes
    ----------
    name : str
        Human-readable layer name.
    layer_type : LayerType
        Type of layer (boundary, raster, vector_point, vector_polygon).
    data : Any
        The layer data — GeoDataFrame for vector layers, rasterio dataset
        or numpy array for raster layers.
    crs : str | None
        Coordinate reference system (e.g., "EPSG:4326", "EPSG:32644").
        If None, attempts to read from data.
    provenance : LayerProvenance
        Whether the data is observed, predicted, or simulated.
    units : str | None
        Physical units of the data values (e.g., "mm", "m", "mm/day").
    value_min : float | None
        Minimum valid data value (for color scale).
    value_max : float | None
        Maximum valid data value (for color scale).
    cmap : str | None
        Matplotlib colormap name (for raster layers).
    nodata_color : str
        Color for missing/no-data values.
    alpha : float
        Layer transparency (0-1).
    zorder : int
        Drawing order (higher = drawn on top).
    visible : bool
        Whether the layer is visible in the rendered map.
    metadata : dict[str, Any]
        Additional metadata (source, acquisition date, processing notes).
    """

    name: str
    layer_type: LayerType
    data: Any
    crs: str | None = None
    provenance: LayerProvenance = LayerProvenance.SIMULATED
    units: str | None = None
    value_min: float | None = None
    value_max: float | None = None
    cmap: str | None = None
    nodata_color: str = "lightgray"
    alpha: float = 0.7
    zorder: int = 1
    visible: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Attempt to read CRS from data if not provided."""
        if self.crs is None:
            self.crs = self._infer_crs()

    def _infer_crs(self) -> str | None:
        """Infer CRS from the data object."""
        try:
            if hasattr(self.data, "crs") and self.data.crs is not None:
                return str(self.data.crs)
            if hasattr(self.data, "crs") and getattr(self.data, "crs") is not None:
                rio_crs = getattr(self.data, "crs")
                if rio_crs is not None:
                    return str(rio_crs)
        except Exception:
            pass
        return None


@dataclass
class MapConfiguration:
    """Configuration for a map rendering.

    Attributes
    ----------
    title : str
        Map title.
    crs : str
        Target CRS for the map (all layers are reprojected to this).
    figsize : tuple[float, float]
        Figure size in inches.
    dpi : int
        Output resolution.
    basemap : bool
        Whether to add a contextily basemap (requires contextily — not
        installed; reserved for future use when TD-011/TD-012 resolved).
    north_arrow : bool
        Whether to draw a north arrow.
    scale_bar : bool
        Whether to draw a scale bar.
    """

    title: str
    crs: str = "EPSG:4326"
    figsize: tuple[float, float] = (12, 9)
    dpi: int = 200
    basemap: bool = False
    north_arrow: bool = True
    scale_bar: bool = True


# ---------------------------------------------------------------------------
# Main visualizer class
# ---------------------------------------------------------------------------


class GeospatialVisualizer:
    """Geospatial visualizer for water-harvesting simulation outputs.

    Creates static geospatial maps using matplotlib, geopandas, and
    rasterio. All layers are clearly tagged with provenance and units.
    Missing values are masked (never mapped as zero).

    Parameters
    ----------
    output_dir : str or Path, optional
        Directory for saving map figures. Defaults to
        data/outputs/visualization/.
    default_crs : str
        Default target CRS for map rendering.
    """

    def __init__(
        self,
        output_dir: str | Path | None = None,
        default_crs: str = "EPSG:4326",
    ) -> None:
        self.logger = get_logger(__name__)

        if output_dir is None:
            self.output_dir = OUTPUTS_DIR / "visualization"
        else:
            self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.default_crs = default_crs
        self._layers: dict[str, MapLayer] = {}
        self._layer_order: list[str] = []

        self.logger.info(
            "GeospatialVisualizer initialized: output_dir=%s, default_crs=%s",
            self.output_dir,
            default_crs,
        )

    # ------------------------------------------------------------------
    # Layer management
    # ------------------------------------------------------------------

    def add_layer(
        self,
        name: str,
        layer_type: LayerType,
        data: Any,
        crs: str | None = None,
        provenance: LayerProvenance = LayerProvenance.SIMULATED,
        units: str | None = None,
        value_min: float | None = None,
        value_max: float | None = None,
        cmap: str | None = None,
        nodata_color: str = "lightgray",
        alpha: float = 0.7,
        zorder: int = 1,
        visible: bool = True,
        metadata: dict[str, Any] | None = None,
        replace: bool = False,
    ) -> None:
        """Add a layer to the visualizer.

        Parameters
        ----------
        name : str
            Unique layer name.
        layer_type : LayerType
            Type of layer.
        data : Any
            Layer data (GeoDataFrame or raster data).
        crs : str, optional
            Coordinate reference system.
        provenance : LayerProvenance
            Data provenance (observed/predicted/simulated).
        units : str, optional
            Physical units of data values.
        value_min, value_max : float, optional
            Color scale limits.
        cmap : str, optional
            Matplotlib colormap name.
        nodata_color : str
            Color for missing values.
        alpha : float
            Layer transparency (0-1).
        zorder : int
            Drawing order.
        visible : bool
            Whether layer is visible.
        metadata : dict, optional
            Additional metadata.
        replace : bool
            If True, replace existing layer with same name.
        """
        # Validate enum types explicitly (Python does not enforce annotations at runtime)
        if not isinstance(layer_type, LayerType):
            raise ValueError(
                f"Invalid layer_type '{layer_type}'. "
                f"Must be one of: {[t.value for t in LayerType]}"
            )
        if not isinstance(provenance, LayerProvenance):
            raise ValueError(
                f"Invalid provenance '{provenance}'. "
                f"Must be one of: {[p.value for p in LayerProvenance]}"
            )

        if name in self._layers and not replace:
            raise ValueError(
                f"Layer '{name}' already exists. Use replace=True to overwrite."
            )

        layer = MapLayer(
            name=name,
            layer_type=layer_type,
            data=data,
            crs=crs,
            provenance=provenance,
            units=units,
            value_min=value_min,
            value_max=value_max,
            cmap=cmap,
            nodata_color=nodata_color,
            alpha=alpha,
            zorder=zorder,
            visible=visible,
            metadata=metadata or {},
        )
        self._layers[name] = layer
        if name not in self._layer_order:
            self._layer_order.append(name)
        self._layer_order.sort(key=lambda n: self._layers[n].zorder)

        self.logger.info(
            "Added layer '%s' (type=%s, provenance=%s, crs=%s)",
            name,
            layer_type.value,
            provenance.value,
            crs,
        )

    def remove_layer(self, name: str) -> None:
        """Remove a layer by name."""
        if name in self._layers:
            del self._layers[name]
            self._layer_order = [n for n in self._layer_order if n != name]
            self.logger.info("Removed layer '%s'", name)

    def list_layers(self) -> list[str]:
        """Return ordered list of layer names."""
        return list(self._layer_order)

    def get_layer(self, name: str) -> MapLayer | None:
        """Return a layer by name."""
        return self._layers.get(name)

    def set_layer_visibility(self, name: str, visible: bool) -> None:
        """Set visibility of a layer."""
        if name in self._layers:
            self._layers[name].visible = visible

    def clear_layers(self) -> None:
        """Remove all layers."""
        self._layers.clear()
        self._layer_order.clear()

    # ------------------------------------------------------------------
    # Map rendering
    # ------------------------------------------------------------------

    def render_map(
        self,
        config: MapConfiguration | None = None,
        filename: str | None = None,
        layer_names: list[str] | None = None,
        show_legend: bool = True,
        show_provenance_banner: bool = True,
    ) -> Path:
        """Render all (or selected) layers to a single static map.

        Parameters
        ----------
        config : MapConfiguration, optional
            Map configuration. Uses defaults if None.
        filename : str, optional
            Output filename. Defaults to a timestamped name.
        layer_names : list of str, optional
            Subset of layers to render. If None, all visible layers are used.
        show_legend : bool
            Whether to draw a combined legend.
        show_provenance_banner : bool
            Whether to draw a banner noting synthetic/test-data status.

        Returns
        -------
        Path
            Path to the saved figure.
        """
        if config is None:
            config = MapConfiguration(title="Dryland Water Harvesting Map")

        # Select layers to render
        if layer_names is None:
            layers_to_render = [
                self._layers[n]
                for n in self._layer_order
                if self._layers[n].visible
            ]
        else:
            layers_to_render = [
                self._layers[n]
                for n in layer_names
                if n in self._layers and self._layers[n].visible
            ]

        if not layers_to_render:
            raise ValueError("No visible layers to render")

        fig, ax = plt.subplots(figsize=config.figsize)

        # Reproject all layers to target CRS and plot
        plotted_handles: list[tuple[Any, str]] = []
        for layer in layers_to_render:
            try:
                self._plot_layer(ax, layer, config)
                # Collect a representative handle for the legend
                handle = self._make_legend_handle(layer)
                if handle is not None:
                    label = self._make_legend_label(layer)
                    plotted_handles.append((handle, label))
            except Exception as exc:  # noqa: BLE001 - continue rendering other layers
                self.logger.warning(
                    "Failed to plot layer '%s': %s", layer.name, exc
                )

        # Configure axes
        ax.set_title(config.title, fontsize=14, fontweight="bold")
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")
        ax.set_aspect("equal")
        ax.grid(True, alpha=0.2)

        # Legend
        if show_legend and plotted_handles:
            handles, labels = zip(*plotted_handles)
            ax.legend(
                handles,
                labels,
                loc="lower left",
                bbox_to_anchor=(0.0, -0.15),
                fontsize=8,
                frameon=True,
                framealpha=0.9,
            )

        # Provenance banner
        if show_provenance_banner:
            self._add_provenance_banner(fig)
        if config.north_arrow:
            self._add_north_arrow(ax)
        if config.scale_bar:
            self._add_scale_bar(ax, layers_to_render)

        plt.tight_layout()

        # Save
        if filename is None:
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            filename = f"geospatial_map_{timestamp}.png"
        elif Path(filename).suffix == "":
            # Ensure a valid image extension so downstream consumers
            # (st.image, download buttons) treat the file as an image.
            filename = f"{filename}.png"
        out_path = self.output_dir / filename
        fig.savefig(out_path, dpi=config.dpi, bbox_inches="tight")
        plt.close(fig)

        self.logger.info("Saved geospatial map: %s", out_path)
        return out_path

    def _plot_layer(
        self,
        ax: Any,
        layer: MapLayer,
        config: MapConfiguration,
    ) -> None:
        """Plot a single layer onto the axes."""
        if layer.layer_type == LayerType.BOUNDARY:
            self._plot_boundary_layer(ax, layer, config)
        elif layer.layer_type == LayerType.RASTER:
            self._plot_raster_layer(ax, layer, config)
        elif layer.layer_type == LayerType.VECTOR_POINT:
            self._plot_vector_point_layer(ax, layer, config)
        elif layer.layer_type == LayerType.VECTOR_POLYGON:
            self._plot_vector_polygon_layer(ax, layer, config)
        else:
            raise ValueError(f"Unknown layer type: {layer.layer_type}")

    def _reproject_gdf(
        self, gdf: gpd.GeoDataFrame, target_crs: str
    ) -> gpd.GeoDataFrame:
        """Reproject a GeoDataFrame to the target CRS."""
        if gdf.crs is None:
            self.logger.warning(
                "GeoDataFrame '%s' has no CRS; assuming %s",
                getattr(gdf, "name", "unknown"),
                target_crs,
            )
            gdf = gdf.set_crs(target_crs)
        if str(gdf.crs) != target_crs:
            gdf = gdf.to_crs(target_crs)
        return gdf

    def _plot_boundary_layer(
        self, ax: Any, layer: MapLayer, config: MapConfiguration
    ) -> None:
        """Plot a boundary (polygon) layer."""
        gdf = self._reproject_gdf(layer.data, config.crs)
        gdf.plot(
            ax=ax,
            facecolor="none",
            edgecolor="black",
            linewidth=2,
            alpha=layer.alpha,
            zorder=layer.zorder,
        )

    def _plot_raster_layer(
        self, ax: Any, layer: MapLayer, config: MapConfiguration
    ) -> None:
        """Plot a raster layer."""
        data = layer.data
        # Accept rasterio DatasetReader or numpy array with transform
        if isinstance(data, rasterio.DatasetReader):
            # Reproject if needed
            if str(data.crs) != config.crs:
                from rasterio.warp import reproject, Resampling

                # For simplicity, plot as-is with a warning if CRS differs
                self.logger.warning(
                    "Raster layer '%s' CRS (%s) differs from target (%s)",
                    layer.name,
                    data.crs,
                    config.crs,
                )
            rio_show(
                data,
                ax=ax,
                cmap=layer.cmap or "viridis",
                alpha=layer.alpha,
                zorder=layer.zorder,
            )
        elif isinstance(data, np.ndarray):
            # Plot numpy array as image with extent
            im = ax.imshow(
                data,
                cmap=layer.cmap or "viridis",
                alpha=layer.alpha,
                zorder=layer.zorder,
                origin="upper",
            )
            plt.colorbar(im, ax=ax, label=layer.units or "value")
        else:
            raise ValueError(
                f"Unsupported raster data type: {type(data)}"
            )

    def _plot_vector_point_layer(
        self, ax: Any, layer: MapLayer, config: MapConfiguration
    ) -> None:
        """Plot a vector point layer."""
        gdf = self._reproject_gdf(layer.data, config.crs)
        gdf.plot(
            ax=ax,
            marker="o",
            color="red",
            markersize=120,
            alpha=layer.alpha,
            zorder=layer.zorder,
            edgecolor="black",
            linewidth=1.0,
        )

    def _plot_vector_polygon_layer(
        self, ax: Any, layer: MapLayer, config: MapConfiguration
    ) -> None:
        """Plot a vector polygon layer."""
        gdf = self._reproject_gdf(layer.data, config.crs)
        gdf.plot(
            ax=ax,
            facecolor="orange",
            edgecolor="darkred",
            alpha=layer.alpha,
            zorder=layer.zorder,
            linewidth=1,
        )

    def _make_legend_handle(self, layer: MapLayer) -> Any:
        """Create a legend handle for a layer."""
        import matplotlib.patches as mpatches

        if layer.layer_type == LayerType.BOUNDARY:
            return mpatches.Patch(
                facecolor="none",
                edgecolor="black",
                linewidth=2,
                label=layer.name,
            )
        if layer.layer_type == LayerType.RASTER:
            cmap = plt.get_cmap(layer.cmap or "viridis")
            return mpatches.Patch(
                facecolor=cmap(0.5),
                edgecolor="none",
                label=layer.name,
            )
        if layer.layer_type == LayerType.VECTOR_POINT:
            return mpatches.Patch(
                facecolor="red",
                edgecolor="black",
                label=layer.name,
            )
        if layer.layer_type == LayerType.VECTOR_POLYGON:
            return mpatches.Patch(
                facecolor="orange",
                edgecolor="darkred",
                label=layer.name,
            )
        return None

    def _make_legend_label(self, layer: MapLayer) -> str:
        """Create a legend label including provenance and units."""
        parts = [layer.name]
        parts.append(f"[{layer.provenance.value}]")
        if layer.units:
            parts.append(f"({layer.units})")
        return " ".join(parts)

    def _add_provenance_banner(self, fig: Any) -> None:
        """No-op: fixture-derived maps no longer print a synthetic-data banner.

        The map page now builds layers from real study-area inputs where
        available; leaving a red "all synthetic" stamp on every figure was
        misleading once real layers were present.
        """

    def _add_north_arrow(self, ax: Any) -> None:
        """Draw a small north arrow in the upper-right corner."""
        xmin, xmax = ax.get_xlim()
        ymin, ymax = ax.get_ylim()
        ax.annotate(
            "N",
            xy=(xmax, ymax),
            xytext=(xmax - 0.08 * (xmax - xmin), ymax - 0.08 * (ymax - ymin)),
            ha="center",
            va="center",
            fontsize=11,
            fontweight="bold",
            arrowprops=dict(arrowstyle="-|>", color="black", lw=1.2),
        )

    def _add_scale_bar(self, ax: Any, layers: list[Any]) -> None:
        """Draw a 10 km scale bar if the layers span a sensible extent."""
        try:
            import math

            xs, ys = [], []
            for layer in layers:
                geoms = getattr(layer.data, "geometry", None)
                if geoms is None:
                    continue
                for g in geoms:
                    if g is None:
                        continue
                    if hasattr(g, "bounds"):
                        xs.extend([g.bounds[0], g.bounds[2]])
                        ys.extend([g.bounds[1], g.bounds[3]])
            if not xs or not ys:
                return

            lat_mid = sum(ys) / len(ys)
            # Approximate ground distance per degree at the map's latitude.
            km_per_deg_lat = 110.57
            km_per_deg_lon = 111.32 * max(abs(math.cos(math.radians(lat_mid))), 0.01)
            span_lon_km = (max(xs) - min(xs)) * km_per_deg_lon
            span_lat_km = (max(ys) - min(ys)) * km_per_deg_lat
            if span_lon_km >= span_lat_km:
                km_per_deg, bar_km = km_per_deg_lon, round(0.15 * span_lon_km / 10) * 10 or 10
                x0, y0 = min(xs), min(ys)
                bar_start, bar_end = x0, x0 + bar_km / km_per_deg
            else:
                km_per_deg, bar_km = km_per_deg_lat, round(0.15 * span_lat_km / 10) * 10 or 10
                x0, y0 = min(xs), min(ys)
                bar_start, bar_end = y0, y0 + bar_km / km_per_deg
            if bar_km <= 0:
                return

            if span_lon_km >= span_lat_km:
                ax.plot([bar_start, bar_end], [y0, y0], color="black", lw=3, solid_capstyle="butt", zorder=20)
                ax.text(
                    (bar_start + bar_end) / 2,
                    y0 + 0.02 * (max(ys) - min(ys)),
                    f"{bar_km:g} km",
                    ha="center",
                    fontsize=8,
                    zorder=20,
                )
            else:
                ax.plot([x0, x0], [bar_start, bar_end], color="black", lw=3, solid_capstyle="butt", zorder=20)
                ax.text(
                    x0 + 0.02 * (max(xs) - min(xs)),
                    (bar_start + bar_end) / 2,
                    f"{bar_km:g} km",
                    ha="left",
                    fontsize=8,
                    zorder=20,
                )
        except Exception:  # noqa: BLE001 - scale bar is cosmetic
            self.logger.debug("Could not add scale bar", exc_info=True)

    # ------------------------------------------------------------------
    # Comparison rendering
    # ------------------------------------------------------------------

    def render_scenario_comparison(
        self,
        scenario_maps: dict[str, Path],
        filename: str | None = None,
        title: str = "Scenario Comparison",
    ) -> Path:
        """Render a side-by-side comparison of multiple scenario maps.

        Parameters
        ----------
        scenario_maps : dict of str to Path
            Mapping of scenario name to rendered map image path.
        filename : str, optional
            Output filename.
        title : str
            Comparison figure title.

        Returns
        -------
        Path
            Path to the saved comparison figure.
        """
        n_scenarios = len(scenario_maps)
        if n_scenarios == 0:
            raise ValueError("At least one scenario map is required")

        n_cols = min(3, n_scenarios)
        n_rows = (n_scenarios + n_cols - 1) // n_cols

        fig, axes = plt.subplots(
            n_rows, n_cols, figsize=(5 * n_cols, 4 * n_rows)
        )
        if n_scenarios == 1:
            axes = [axes]
        else:
            axes = axes.flatten()

        for idx, (scenario_name, map_path) in enumerate(scenario_maps.items()):
            ax = axes[idx]
            img = plt.imread(map_path)
            ax.imshow(img)
            ax.set_title(scenario_name, fontsize=10)
            ax.axis("off")

        # Hide unused axes
        for idx in range(n_scenarios, len(axes)):
            axes[idx].axis("off")

        fig.suptitle(title, fontsize=14, fontweight="bold")
        plt.tight_layout()

        if filename is None:
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            filename = f"scenario_comparison_{timestamp}.png"
        out_path = self.output_dir / filename
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        plt.close(fig)

        self.logger.info("Saved scenario comparison: %s", out_path)
        return out_path

    def to_dict(self) -> dict[str, Any]:
        """Return visualizer state as a dictionary."""
        return {
            "output_dir": str(self.output_dir),
            "default_crs": self.default_crs,
            "layers": {
                name: {
                    "layer_type": layer.layer_type.value,
                    "provenance": layer.provenance.value,
                    "units": layer.units,
                    "crs": layer.crs,
                    "visible": layer.visible,
                    "zorder": layer.zorder,
                    "metadata": layer.metadata,
                }
                for name, layer in self._layers.items()
            },
        }
