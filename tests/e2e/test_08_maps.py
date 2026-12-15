"""Stage 8 — Map generation end-to-end tests.

Real signatures (copied from source):
- GeospatialVisualizer.__init__(output_dir=None, default_crs="EPSG:4326")
- add_layer(name, layer_type, data, crs=None, provenance=LayerProvenance.SIMULATED,
  units=None, value_min=None, value_max=None, cmap=None, ...) -> None
- render_map(config=None, filename=None, layer_names=None, show_legend=True,
  show_provenance_banner=True) -> Path
- render_scenario_comparison(scenario_maps, filename=None, title=None) -> Path

Map output is a static PNG; all layers marked SIMULATED provenance.
Test data is SYNTHETIC — proves map rendering code runs; NOT a real map.
"""

import pytest
from shapely.geometry import Polygon

from src.visualization.geospatial_visualizer import (
    GeospatialVisualizer,
    LayerProvenance,
    LayerType,
)

pytestmark = pytest.mark.e2e


def _polygon_gdf():
    import geopandas as gpd
    from shapely.geometry import Polygon

    poly = Polygon([(73.0, 26.0), (73.01, 26.0), (73.01, 26.01), (73.0, 26.01)])
    return gpd.GeoDataFrame(
        {"name": ["study_area"], "value": [42.0]},
        geometry=[poly],
        crs="EPSG:4326",
    )


def test_render_map_creates_non_empty_file(tmp_path):
    """render_map creates a non-empty PNG map file."""
    viz = GeospatialVisualizer(output_dir=tmp_path / "maps")
    viz.add_layer(
        name="study_area",
        layer_type=LayerType.VECTOR_POLYGON,
        data=_polygon_gdf(),
        crs="EPSG:4326",
        provenance=LayerProvenance.SIMULATED,
        units="unitless",
        value_min=0.0,
        value_max=100.0,
        cmap="viridis",
    )
    out = viz.render_map(filename="study_area_map.png")
    assert out.exists()
    assert out.suffix == ".png"
    assert out.stat().st_size > 0, "Map file must be non-empty"


def test_render_map_no_visible_layers_raises(tmp_path):
    """Rendering with no visible layers raises a clear ValueError."""
    viz = GeospatialVisualizer(output_dir=tmp_path / "maps")
    with pytest.raises(ValueError, match="No visible layers to render"):
        viz.render_map(filename="empty.png")


def test_render_scenario_comparison_creates_file(tmp_path):
    """render_scenario_comparison creates a non-empty comparison map."""
    viz = GeospatialVisualizer(output_dir=tmp_path / "maps")
    viz.add_layer(
        name="baseline",
        layer_type=LayerType.VECTOR_POLYGON,
        data=_polygon_gdf(),
        crs="EPSG:4326",
        provenance=LayerProvenance.SIMULATED,
    )
    out = viz.render_map(filename="baseline.png")
    # Build a scenario map (second map) then compare.
    viz2 = GeospatialVisualizer(output_dir=tmp_path / "maps")
    viz2.add_layer(
        name="intervention",
        layer_type=LayerType.VECTOR_POLYGON,
        data=_polygon_gdf(),
        crs="EPSG:4326",
        provenance=LayerProvenance.SIMULATED,
    )
    out2 = viz2.render_map(filename="intervention.png")
    comp = viz.render_scenario_comparison(
        {"baseline": out, "intervention": out2},
        filename="comparison.png",
        title="Scenario Comparison",
    )
    assert comp.exists()
    assert comp.stat().st_size > 0


def test_layers_record_crs_and_provenance(tmp_path):
    """Added layers record CRS and SIMULATED provenance."""
    viz = GeospatialVisualizer(output_dir=tmp_path / "maps")
    viz.add_layer(
        name="study_area",
        layer_type=LayerType.VECTOR_POLYGON,
        data=_polygon_gdf(),
        crs="EPSG:4326",
        provenance=LayerProvenance.SIMULATED,
    )
    layer = viz.get_layer("study_area")
    assert layer is not None
    assert layer.crs == "EPSG:4326"
    assert layer.provenance == LayerProvenance.SIMULATED
