"""Visualization modules for the Dryland Water Harvesting project.

Provides geospatial visualization capabilities using matplotlib, geopandas,
and rasterio. All maps are clearly labeled with provenance (observed /
predicted / simulated) and units. Missing values are masked (never mapped
as zero).

CRITICAL: TD-011 (Dashboard: Dash/Streamlit) and TD-012 (3D: CesiumJS /
Kepler.gl) are UNRESOLVED. This module uses matplotlib for static map
generation as an interim approach; no web visualization technology is
introduced.

All data used in visualizations is synthetic test fixtures — clearly
labeled and never presented as real observations.
"""

from .geospatial_visualizer import (
    GeospatialVisualizer,
    MapConfiguration,
    MapLayer,
    LayerProvenance,
    LayerType,
)
from .map_export import MapExporter

__all__ = [
    "GeospatialVisualizer",
    "MapConfiguration",
    "MapLayer",
    "LayerProvenance",
    "LayerType",
    "MapExporter",
]
