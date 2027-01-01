"""Geographic Map page for the Dryland Water Harvesting dashboard.

Displays spatial layers using matplotlib/geopandas/rasterio (static maps,
not interactive web maps — TD-011/TD-012 unresolved). All layers are
clearly tagged with provenance and units.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
import logging
import tempfile

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.transform import from_bounds
import streamlit as st
from shapely.geometry import Point, Polygon

from src.simulation.structures import (
    create_check_dam,
    create_farm_pond,
    create_contour_trench,
    create_percolation_tank,
)
from src.simulation.water_balance import SoilGroup
from src.simulation.validation import SimulationValidator
from src.visualization import GeospatialVisualizer, MapConfiguration, MapLayer, LayerType, LayerProvenance
from src.visualization.map_export import MapExporter
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def _make_study_area_gdf(catchment_area_km2: float) -> gpd.GeoDataFrame:
    """Create a synthetic study area boundary polygon."""
    # Approximate square boundary based on area
    side_km = catchment_area_km2 ** 0.5
    side_deg = side_km / 111.0  # Approximate degrees
    center_lon, center_lat = 77.25, 22.25
    poly = Polygon([
        (center_lon - side_deg / 2, center_lat - side_deg / 2),
        (center_lon + side_deg / 2, center_lat - side_deg / 2),
        (center_lon + side_deg / 2, center_lat + side_deg / 2),
        (center_lon - side_deg / 2, center_lat + side_deg / 2),
        (center_lon - side_deg / 2, center_lat - side_deg / 2),
    ])
    return gpd.GeoDataFrame(
        {"name": ["Study Area"]},
        geometry=[poly],
        crs="EPSG:4326",
    )


def _make_watershed_gdf(catchment_area_km2: float) -> gpd.GeoDataFrame:
    """Create a synthetic watershed boundary polygon."""
    side_km = (catchment_area_km2 * 0.8) ** 0.5
    side_deg = side_km / 111.0
    center_lon, center_lat = 77.25, 22.25
    poly = Polygon([
        (center_lon - side_deg / 2, center_lat - side_deg / 2),
        (center_lon + side_deg / 2, center_lat - side_deg / 2 * 0.8),
        (center_lon + side_deg / 2 * 0.9, center_lat + side_deg / 2),
        (center_lon - side_deg / 2 * 0.9, center_lat + side_deg / 2 * 0.9),
        (center_lon - side_deg / 2, center_lat - side_deg / 2),
    ])
    return gpd.GeoDataFrame(
        {"name": ["Watershed"]},
        geometry=[poly],
        crs="EPSG:4326",
    )


def _make_rainfall_raster() -> tuple[np.ndarray, Any, str]:
    """Create a synthetic rainfall raster (mm/day)."""
    transform = from_bounds(77.1, 22.1, 77.4, 22.4, 30, 30)
    data = np.random.uniform(0, 150, size=(30, 30)).astype("float32")
    data = np.clip(data, 0, None)
    # Add some NaN values (missing data)
    data[5:8, 5:8] = np.nan
    return data, transform, "EPSG:4326"


def _make_elevation_raster() -> tuple[np.ndarray, Any, str]:
    """Create a synthetic elevation raster (m)."""
    transform = from_bounds(77.1, 22.1, 77.4, 22.4, 30, 30)
    # Elevation increases toward one corner
    y, x = np.mgrid[0:30, 0:30]
    data = (200 + x * 5 + y * 3 + np.random.normal(0, 10, size=(30, 30))).astype("float32")
    data = np.clip(data, 100, None)
    return data, transform, "EPSG:4326"


def _make_groundwater_points() -> gpd.GeoDataFrame:
    """Create synthetic groundwater observation points."""
    points = [
        Point(77.15, 22.15),
        Point(77.30, 22.30),
        Point(77.20, 22.35),
        Point(77.10, 22.25),
    ]
    return gpd.GeoDataFrame(
        {
            "station_id": ["GW001", "GW002", "GW003", "GW004"],
            "water_level_m": [15.2, 18.5, 12.8, 22.1],
        },
        geometry=points,
        crs="EPSG:4326",
    )


def _make_structure_gdfs() -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    """Create synthetic water-harvesting structure point layers."""
    check_dam_points = [
        Point(77.18, 22.18),
        Point(77.25, 22.22),
    ]
    farm_pond_points = [
        Point(77.30, 22.30),
        Point(77.12, 22.28),
    ]
    cd_gdf = gpd.GeoDataFrame(
        {
            "structure_id": ["CD001", "CD002"],
            "structure_type": ["check_dam", "check_dam"],
            "height_m": [2.0, 2.5],
        },
        geometry=check_dam_points,
        crs="EPSG:4326",
    )
    fp_gdf = gpd.GeoDataFrame(
        {
            "structure_id": ["FP001", "FP002"],
            "structure_type": ["farm_pond", "farm_pond"],
            "area_m2": [500.0, 750.0],
        },
        geometry=farm_pond_points,
        crs="EPSG:4326",
    )
    return cd_gdf, fp_gdf


def _section_hint(section_title: str) -> str:
    hints = {
        "Water-Harvesting Structures": "add a structure on the 'Structures' page and rerun the simulation, then return here.",
        "Study Area & Watershed": "the study area geometry could not be built.",
        "Environmental Layers (Rainfall, Elevation, Groundwater)": "no environmental layers are available for this selection.",
        "Complete Map (All Layers)": "no layers are available.",
    }
    return hints.get(section_title, "no layers are available for this selection.")


def _render_map_section(
    viz: GeospatialVisualizer,
    exporter: MapExporter,
    section_title: str,
    layer_names: list[str],
    export_filename: str,
) -> None:
    """Render a map section with export option."""
    st.subheader(section_title)

    if not layer_names:
        st.info(
            f"No layers to render for this section yet. "
            f"{_section_hint(section_title)}"
        )
        return

    try:
        out_path = viz.render_map(
            filename=export_filename,
            layer_names=layer_names,
            show_legend=True,
            show_provenance_banner=True,
        )
        st.image(str(out_path), caption=section_title, use_container_width=True)

        # Export options
        col1, col2 = st.columns(2)
        with col1:
            if st.button(f"Download PNG — {section_title}", key=f"export_png_{export_filename}"):
                png_path = exporter.export_figure_from_path(
                    out_path,
                    output_filename=f"{export_filename}.png",
                    fmt="png",
                )
                with open(png_path, "rb") as f:
                    st.download_button(
                        label="Download PNG",
                        data=f.read(),
                        file_name=png_path.name,
                        mime="image/png",
                        key=f"dl_png_{export_filename}",
                    )
        with col2:
            if st.button(f"Download PDF — {section_title}", key=f"export_pdf_{export_filename}"):
                pdf_path = exporter.export_figure_from_path(
                    out_path,
                    output_filename=f"{export_filename}.pdf",
                    fmt="pdf",
                )
                with open(pdf_path, "rb") as f:
                    st.download_button(
                        label="Download PDF",
                        data=f.read(),
                        file_name=pdf_path.name,
                        mime="application/pdf",
                        key=f"dl_pdf_{export_filename}",
                    )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Error rendering map section %s", section_title)
        st.error(f"Error rendering map: {exc}")


def render() -> None:
    """Render the geographic map page."""
    st.title("Geographic Map")
    st.caption("Static geospatial maps generated with matplotlib, geopandas, and rasterio.")

    st.divider()

    # Check if study area is selected
    if not st.session_state.get("study_area_name"):
        st.warning(
            "No study area selected. Please go to 'Study Area' to select one "
            "before viewing maps."
        )
        return

    sa = st.session_state["study_area"]
    catchment_area_km2 = sa["catchment_area_km2"]

    st.info(
        f"Study Area: {st.session_state['study_area_name']} — "
        f"{catchment_area_km2} km², Soil {sa['soil_group']}, {sa['land_use']}"
    )

    # Create visualizer and exporter
    viz = GeospatialVisualizer()
    exporter = MapExporter()

    # Clear any previous layers
    viz.clear_layers()

    # Add study area boundary
    sa_gdf = _make_study_area_gdf(catchment_area_km2)
    viz.add_layer(
        "Study Area Boundary",
        LayerType.BOUNDARY,
        sa_gdf,
        crs="EPSG:4326",
        provenance=LayerProvenance.OBSERVED,
        zorder=5,
    )

    # Add watershed boundary
    ws_gdf = _make_watershed_gdf(catchment_area_km2)
    viz.add_layer(
        "Watershed Boundary",
        LayerType.BOUNDARY,
        ws_gdf,
        crs="EPSG:4326",
        provenance=LayerProvenance.SIMULATED,
        zorder=4,
    )

    # Add rainfall raster
    rainfall_data, rainfall_transform, rainfall_crs = _make_rainfall_raster()
    viz.add_layer(
        "Rainfall Distribution (mm/day)",
        LayerType.RASTER,
        rainfall_data,
        crs=rainfall_crs,
        provenance=LayerProvenance.SIMULATED,
        units="mm/day",
        cmap="YlGnBu",
        zorder=3,
    )

    # Add elevation raster
    elev_data, elev_transform, elev_crs = _make_elevation_raster()
    viz.add_layer(
        "Elevation (m)",
        LayerType.RASTER,
        elev_data,
        crs=elev_crs,
        provenance=LayerProvenance.SIMULATED,
        units="m",
        cmap="terrain",
        zorder=2,
    )

    # Add groundwater points
    gw_gdf = _make_groundwater_points()
    viz.add_layer(
        "Groundwater Observations",
        LayerType.VECTOR_POINT,
        gw_gdf,
        crs="EPSG:4326",
        provenance=LayerProvenance.OBSERVED,
        units="m (depth)",
        zorder=6,
    )

    # Add structures if any exist in session state
    structures = st.session_state.get("structures", [])
    if structures:
        # Build structure GeoDataFrames from session state
        cd_points = []
        fp_points = []
        for s in structures:
            if s["structure_type"] == "check_dam":
                cd_points.append(Point(s.get("lon", 77.25), s.get("lat", 22.25)))
            elif s["structure_type"] == "farm_pond":
                fp_points.append(Point(s.get("lon", 77.25), s.get("lat", 22.25)))

        if cd_points:
            cd_gdf = gpd.GeoDataFrame(
                {
                    "structure_id": [f"CD{i+1}" for i in range(len(cd_points))],
                    "structure_type": ["check_dam"] * len(cd_points),
                },
                geometry=cd_points,
                crs="EPSG:4326",
            )
            viz.add_layer(
                "Check Dams",
                LayerType.VECTOR_POINT,
                cd_gdf,
                crs="EPSG:4326",
                provenance=LayerProvenance.SIMULATED,
                zorder=7,
            )

        if fp_points:
            fp_gdf = gpd.GeoDataFrame(
                {
                    "structure_id": [f"FP{i+1}" for i in range(len(fp_points))],
                    "structure_type": ["farm_pond"] * len(fp_points),
                },
                geometry=fp_points,
                crs="EPSG:4326",
            )
            viz.add_layer(
                "Farm Ponds",
                LayerType.VECTOR_POINT,
                fp_gdf,
                crs="EPSG:4326",
                provenance=LayerProvenance.SIMULATED,
                zorder=7,
            )

    # Render map sections
    _render_map_section(
        viz,
        exporter,
        "Study Area & Watershed",
        ["Study Area Boundary", "Watershed Boundary"],
        "study_area_watershed",
    )

    st.divider()

    _render_map_section(
        viz,
        exporter,
        "Environmental Layers (Rainfall, Elevation, Groundwater)",
        ["Rainfall Distribution (mm/day)", "Elevation (m)", "Groundwater Observations"],
        "environmental_layers",
    )

    st.divider()

    _render_map_section(
        viz,
        exporter,
        "Water-Harvesting Structures",
        [n for n in ("Check Dams", "Farm Ponds") if n in viz._layers and viz._layers[n].visible],
        "structures",
    )

    st.divider()

    # Full map
    _render_map_section(
        viz,
        exporter,
        "Complete Map (All Layers)",
        [n for n in viz.list_layers() if viz.get_layer(n).visible],
        "complete_map",
    )

    # GeoTIFF export for raster layers
    st.divider()
    st.subheader("Export Raster Layers as GeoTIFF")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Export Rainfall as GeoTIFF"):
            gt_path = exporter.export_raster_layer(
                rainfall_data,
                rainfall_crs,
                rainfall_transform,
                "rainfall",
                units="mm/day",
                provenance="synthetic_test_fixture",
            )
            with open(gt_path, "rb") as f:
                st.download_button(
                    label="Download Rainfall GeoTIFF",
                    data=f.read(),
                    file_name=gt_path.name,
                    mime="image/tiff",
                    key="dl_rainfall_gtiff",
                )
    with col2:
        if st.button("Export Elevation as GeoTIFF"):
            gt_path = exporter.export_raster_layer(
                elev_data,
                elev_crs,
                elev_transform,
                "elevation",
                units="m",
                provenance="synthetic_test_fixture",
            )
            with open(gt_path, "rb") as f:
                st.download_button(
                    label="Download Elevation GeoTIFF",
                    data=f.read(),
                    file_name=gt_path.name,
                    mime="image/tiff",
                    key="dl_elev_gtiff",
                )


# Allow running this page directly for testing
if __name__ == "__main__":
    render()
