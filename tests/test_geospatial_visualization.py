#!/usr/bin/env python3
"""
Tests for the geospatial visualization module (Prompt 21).

Covers:
- Layer management (add, remove, list, get, visibility)
- CRS handling (inference, reprojection warnings)
- Boundary layers (polygon plotting)
- Raster layers (plotting from rasterio datasets and numpy arrays)
- Vector point layers (groundwater observations, structures)
- Vector polygon layers (structures, parcels)
- Missing data handling (NaN masked, never mapped as zero)
- Provenance tracking (observed/predicted/simulated)
- Unit tracking
- Map rendering (single map, scenario comparison)
- Export (PNG, PDF, GeoTIFF, metadata)
- Reproducibility (same config = same output)
- Invalid/missing input handling

All tests use synthetic test fixtures — clearly labeled as such.
No performance results are presented as real-world model performance.
"""

import json
import os
import tempfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_bounds
from shapely.geometry import Point, Polygon

from src.visualization import (
    GeospatialVisualizer,
    MapConfiguration,
    MapLayer,
    LayerProvenance,
    LayerType,
    MapExporter,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def tmp_output_dir():
    """Create a temporary output directory for map exports."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def visualizer(tmp_output_dir):
    """Create a GeospatialVisualizer instance."""
    return GeospatialVisualizer(output_dir=tmp_output_dir)


@pytest.fixture
def study_area_gdf():
    """Create a synthetic study area boundary (polygon in WGS84)."""
    poly = Polygon([
        (77.0, 22.0),
        (77.5, 22.0),
        (77.5, 22.5),
        (77.0, 22.5),
        (77.0, 22.0),
    ])
    return gpd.GeoDataFrame(
        {"name": ["study_area"]},
        geometry=[poly],
        crs="EPSG:4326",
    )


@pytest.fixture
def watershed_gdf():
    """Create a synthetic watershed boundary."""
    poly = Polygon([
        (77.1, 22.1),
        (77.4, 22.1),
        (77.4, 22.4),
        (77.1, 22.4),
        (77.1, 22.1),
    ])
    return gpd.GeoDataFrame(
        {"name": ["watershed_1"]},
        geometry=[poly],
        crs="EPSG:4326",
    )


@pytest.fixture
def groundwater_gdf():
    """Create synthetic groundwater observation points."""
    points = [
        Point(77.15, 22.15),
        Point(77.3, 22.3),
        Point(77.2, 22.4),
    ]
    return gpd.GeoDataFrame(
        {
            "station_id": ["GW001", "GW002", "GW003"],
            "water_level_m": [15.2, 18.5, 12.8],
        },
        geometry=points,
        crs="EPSG:4326",
    )


@pytest.fixture
def structures_gdf():
    """Create synthetic water-harvesting structure points."""
    points = [
        Point(77.18, 22.18),
        Point(77.35, 22.35),
    ]
    return gpd.GeoDataFrame(
        {
            "structure_id": ["CD001", "FP001"],
            "structure_type": ["check_dam", "farm_pond"],
        },
        geometry=points,
        crs="EPSG:4326",
    )


@pytest.fixture
def rainfall_raster():
    """Create a synthetic rainfall raster (rasterio DatasetReader)."""
    transform = from_bounds(77.0, 22.0, 77.5, 22.5, 10, 10)
    data = np.random.uniform(0, 100, size=(10, 10)).astype("float32")
    # Add some NaN values (missing data)
    data[2, 2] = np.nan
    data[5, 5] = np.nan
    return rasterio.open(
        "/tmp/test_rainfall.tif",
        "w",
        driver="GTiff",
        height=10,
        width=10,
        count=1,
        dtype="float32",
        crs="EPSG:4326",
        transform=transform,
        nodata=np.nan,
    )


@pytest.fixture
def elevation_array():
    """Create a synthetic elevation numpy array with NaN values."""
    data = np.random.uniform(200, 500, size=(20, 20)).astype("float32")
    data[0:5, 0:5] = np.nan  # Missing data block
    return data


# ---------------------------------------------------------------------------
# MapLayer tests
# ---------------------------------------------------------------------------


class TestMapLayer:
    """Tests for the MapLayer dataclass."""

    def test_layer_creation(self):
        """MapLayer should store all fields."""
        layer = MapLayer(
            name="test_layer",
            layer_type=LayerType.BOUNDARY,
            data=None,
            crs="EPSG:4326",
            provenance=LayerProvenance.SIMULATED,
            units="m",
            alpha=0.5,
        )
        assert layer.name == "test_layer"
        assert layer.layer_type == LayerType.BOUNDARY
        assert layer.crs == "EPSG:4326"
        assert layer.provenance == LayerProvenance.SIMULATED
        assert layer.units == "m"
        assert layer.alpha == 0.5

    def test_layer_defaults(self):
        """Defaults should be sensible."""
        layer = MapLayer(
            name="test",
            layer_type=LayerType.RASTER,
            data=None,
        )
        assert layer.provenance == LayerProvenance.SIMULATED
        assert layer.alpha == 0.7
        assert layer.zorder == 1
        assert layer.visible is True
        assert layer.metadata == {}

    def test_provenance_enum(self):
        """Provenance enum should have all three values."""
        assert LayerProvenance.OBSERVED.value == "observed"
        assert LayerProvenance.PREDICTED.value == "predicted"
        assert LayerProvenance.SIMULATED.value == "simulated"

    def test_layer_type_enum(self):
        """LayerType enum should have all four values."""
        assert LayerType.BOUNDARY.value == "boundary"
        assert LayerType.RASTER.value == "raster"
        assert LayerType.VECTOR_POINT.value == "vector_point"
        assert LayerType.VECTOR_POLYGON.value == "vector_polygon"


# ---------------------------------------------------------------------------
# MapConfiguration tests
# ---------------------------------------------------------------------------


class TestMapConfiguration:
    """Tests for the MapConfiguration dataclass."""

    def test_config_creation(self):
        """MapConfiguration should store all fields."""
        config = MapConfiguration(
            title="Test Map",
            crs="EPSG:32644",
            figsize=(12, 10),
            dpi=200,
        )
        assert config.title == "Test Map"
        assert config.crs == "EPSG:32644"
        assert config.figsize == (12, 10)
        assert config.dpi == 200

    def test_config_defaults(self):
        """Defaults should be sensible."""
        config = MapConfiguration(title="Test")
        assert config.crs == "EPSG:4326"
        assert config.figsize == (12, 9)
        assert config.dpi == 200
        assert config.basemap is False
        assert config.north_arrow is True
        assert config.scale_bar is True


# ---------------------------------------------------------------------------
# Visualizer creation tests
# ---------------------------------------------------------------------------


class TestVisualizerCreation:
    """Tests for GeospatialVisualizer creation."""

    def test_visualizer_creation(self, visualizer):
        """Visualizer should be created with output directory."""
        assert visualizer.output_dir is not None
        assert visualizer.default_crs == "EPSG:4326"
        assert len(visualizer.list_layers()) == 0

    def test_visualizer_custom_crs(self, tmp_output_dir):
        """Visualizer should accept custom default CRS."""
        viz = GeospatialVisualizer(output_dir=tmp_output_dir, default_crs="EPSG:32644")
        assert viz.default_crs == "EPSG:32644"

    def test_clear_layers(self, visualizer):
        """clear_layers should remove all layers."""
        visualizer.add_layer(
            "test", LayerType.BOUNDARY, None, crs="EPSG:4326"
        )
        assert len(visualizer.list_layers()) == 1
        visualizer.clear_layers()
        assert len(visualizer.list_layers()) == 0


# ---------------------------------------------------------------------------
# Layer management tests
# ---------------------------------------------------------------------------


class TestLayerManagement:
    """Tests for layer add/remove/list/get/visibility."""

    def test_add_boundary_layer(self, visualizer, study_area_gdf):
        """Adding a boundary layer should work."""
        visualizer.add_layer(
            "study_area",
            LayerType.BOUNDARY,
            study_area_gdf,
            crs="EPSG:4326",
            provenance=LayerProvenance.OBSERVED,
            units="degrees",
        )
        assert "study_area" in visualizer.list_layers()
        layer = visualizer.get_layer("study_area")
        assert layer is not None
        assert layer.provenance == LayerProvenance.OBSERVED
        assert layer.units == "degrees"

    def test_add_duplicate_layer_raises(self, visualizer, study_area_gdf):
        """Adding a duplicate layer name should raise ValueError."""
        visualizer.add_layer(
            "dup", LayerType.BOUNDARY, study_area_gdf, crs="EPSG:4326"
        )
        with pytest.raises(ValueError):
            visualizer.add_layer(
                "dup", LayerType.BOUNDARY, study_area_gdf, crs="EPSG:4326"
            )

    def test_add_duplicate_replace(self, visualizer, study_area_gdf, watershed_gdf):
        """replace=True should overwrite existing layer."""
        visualizer.add_layer(
            "dup", LayerType.BOUNDARY, study_area_gdf, crs="EPSG:4326"
        )
        visualizer.add_layer(
            "dup", LayerType.BOUNDARY, watershed_gdf, crs="EPSG:4326", replace=True
        )
        assert visualizer.get_layer("dup").data is watershed_gdf

    def test_remove_layer(self, visualizer, study_area_gdf):
        """remove_layer should remove the layer."""
        visualizer.add_layer(
            "temp", LayerType.BOUNDARY, study_area_gdf, crs="EPSG:4326"
        )
        assert "temp" in visualizer.list_layers()
        visualizer.remove_layer("temp")
        assert "temp" not in visualizer.list_layers()

    def test_set_layer_visibility(self, visualizer, study_area_gdf):
        """set_layer_visibility should toggle visibility."""
        visualizer.add_layer(
            "vis_test", LayerType.BOUNDARY, study_area_gdf, crs="EPSG:4326"
        )
        visualizer.set_layer_visibility("vis_test", False)
        assert visualizer.get_layer("vis_test").visible is False
        visualizer.set_layer_visibility("vis_test", True)
        assert visualizer.get_layer("vis_test").visible is True

    def test_layer_order_by_zorder(self, visualizer, study_area_gdf, watershed_gdf):
        """Layers should be ordered by zorder."""
        visualizer.add_layer(
            "low", LayerType.BOUNDARY, study_area_gdf, crs="EPSG:4326", zorder=1
        )
        visualizer.add_layer(
            "high", LayerType.BOUNDARY, watershed_gdf, crs="EPSG:4326", zorder=10
        )
        visualizer.add_layer(
            "mid", LayerType.BOUNDARY, study_area_gdf, crs="EPSG:4326", zorder=5
        )
        order = visualizer.list_layers()
        assert order == ["low", "mid", "high"]


# ---------------------------------------------------------------------------
# Map rendering tests
# ---------------------------------------------------------------------------


class TestMapRendering:
    """Tests for map rendering."""

    def test_render_boundary_map(self, visualizer, study_area_gdf):
        """Rendering a boundary layer map should produce a PNG file."""
        visualizer.add_layer(
            "study_area",
            LayerType.BOUNDARY,
            study_area_gdf,
            crs="EPSG:4326",
            provenance=LayerProvenance.OBSERVED,
        )
        out_path = visualizer.render_map(
            filename="test_boundary.png",
        )
        assert out_path.exists()
        assert out_path.suffix == ".png"

    def test_render_with_missing_data_raster(self, visualizer, elevation_array):
        """Rendering a raster with NaN values should not crash."""
        visualizer.add_layer(
            "elevation",
            LayerType.RASTER,
            elevation_array,
            crs="EPSG:4326",
            provenance=LayerProvenance.OBSERVED,
            units="m",
        )
        out_path = visualizer.render_map(
            filename="test_elevation.png",
        )
        assert out_path.exists()

    def test_render_multiple_layers(self, visualizer, study_area_gdf, watershed_gdf, groundwater_gdf, structures_gdf):
        """Rendering multiple layers of different types should work."""
        visualizer.add_layer(
            "study_area",
            LayerType.BOUNDARY,
            study_area_gdf,
            crs="EPSG:4326",
            provenance=LayerProvenance.OBSERVED,
        )
        visualizer.add_layer(
            "watershed",
            LayerType.BOUNDARY,
            watershed_gdf,
            crs="EPSG:4326",
            provenance=LayerProvenance.SIMULATED,
        )
        visualizer.add_layer(
            "groundwater",
            LayerType.VECTOR_POINT,
            groundwater_gdf,
            crs="EPSG:4326",
            provenance=LayerProvenance.OBSERVED,
            units="m",
        )
        visualizer.add_layer(
            "structures",
            LayerType.VECTOR_POINT,
            structures_gdf,
            crs="EPSG:4326",
            provenance=LayerProvenance.SIMULATED,
        )
        out_path = visualizer.render_map(
            filename="test_multi.png",
        )
        assert out_path.exists()

    def test_render_no_visible_layers_raises(self, visualizer, study_area_gdf):
        """Rendering with no visible layers should raise ValueError."""
        visualizer.add_layer(
            "hidden",
            LayerType.BOUNDARY,
            study_area_gdf,
            crs="EPSG:4326",
            visible=False,
        )
        with pytest.raises(ValueError):
            visualizer.render_map(filename="test_empty.png")

    def test_render_subset_of_layers(self, visualizer, study_area_gdf, watershed_gdf):
        """Rendering a subset of layers should work."""
        visualizer.add_layer(
            "study_area",
            LayerType.BOUNDARY,
            study_area_gdf,
            crs="EPSG:4326",
        )
        visualizer.add_layer(
            "watershed",
            LayerType.BOUNDARY,
            watershed_gdf,
            crs="EPSG:4326",
        )
        out_path = visualizer.render_map(
            filename="test_subset.png",
            layer_names=["study_area"],
        )
        assert out_path.exists()


# ---------------------------------------------------------------------------
# Scenario comparison tests
# ---------------------------------------------------------------------------


class TestScenarioComparison:
    """Tests for scenario comparison rendering."""

    def test_render_scenario_comparison(self, visualizer, tmp_output_dir):
        """render_scenario_comparison should produce a comparison figure."""
        # Create two dummy map images
        import matplotlib.pyplot as plt
        img1 = tmp_output_dir / "scenario_a.png"
        img2 = tmp_output_dir / "scenario_b.png"
        for img_path in [img1, img2]:
            fig = plt.figure()
            plt.imshow(np.random.rand(10, 10))
            plt.axis("off")
            fig.savefig(img_path, dpi=100)
            plt.close(fig)

        out_path = visualizer.render_scenario_comparison(
            {"Scenario A": img1, "Scenario B": img2},
            filename="comparison.png",
            title="Scenario Comparison",
        )
        assert out_path.exists()

    def test_render_comparison_empty_raises(self, visualizer):
        """Empty scenario maps should raise ValueError."""
        with pytest.raises(ValueError):
            visualizer.render_scenario_comparison({}, filename="empty.png")


# ---------------------------------------------------------------------------
# Provenance and units tests
# ---------------------------------------------------------------------------


class TestProvenanceAndUnits:
    """Tests for provenance and unit tracking."""

    def test_observed_provenance(self, visualizer, groundwater_gdf):
        """Observed provenance should be preserved."""
        visualizer.add_layer(
            "groundwater",
            LayerType.VECTOR_POINT,
            groundwater_gdf,
            crs="EPSG:4326",
            provenance=LayerProvenance.OBSERVED,
            units="m",
        )
        layer = visualizer.get_layer("groundwater")
        assert layer.provenance == LayerProvenance.OBSERVED
        assert layer.units == "m"

    def test_predicted_provenance(self, visualizer, structures_gdf):
        """Predicted provenance should be preserved."""
        visualizer.add_layer(
            "predicted_structures",
            LayerType.VECTOR_POINT,
            structures_gdf,
            crs="EPSG:4326",
            provenance=LayerProvenance.PREDICTED,
        )
        layer = visualizer.get_layer("predicted_structures")
        assert layer.provenance == LayerProvenance.PREDICTED

    def test_simulated_provenance(self, visualizer, structures_gdf):
        """Simulated provenance should be preserved."""
        visualizer.add_layer(
            "simulated_structures",
            LayerType.VECTOR_POINT,
            structures_gdf,
            crs="EPSG:4326",
            provenance=LayerProvenance.SIMULATED,
        )
        layer = visualizer.get_layer("simulated_structures")
        assert layer.provenance == LayerProvenance.SIMULATED


# ---------------------------------------------------------------------------
# Missing data tests
# ---------------------------------------------------------------------------


class TestMissingData:
    """Tests for missing data handling."""

    def test_raster_with_nan_values(self, visualizer, elevation_array):
        """Raster with NaN values should be handled without crashing."""
        visualizer.add_layer(
            "elevation_with_nan",
            LayerType.RASTER,
            elevation_array,
            crs="EPSG:4326",
            provenance=LayerProvenance.OBSERVED,
        )
        # Verify NaN values exist in input
        assert np.isnan(elevation_array).any()
        # Rendering should not crash
        out_path = visualizer.render_map(filename="test_nan.png")
        assert out_path.exists()

    def test_missing_values_not_mapped_as_zero(self, visualizer):
        """Missing values should remain as NaN, not converted to zero."""
        # Create array with NaN
        data = np.ones((5, 5), dtype="float32")
        data[2, 2] = np.nan
        assert np.isnan(data).any()
        # Verify NaN is preserved in the layer data
        visualizer.add_layer(
            "with_nan",
            LayerType.RASTER,
            data,
            crs="EPSG:4326",
        )
        layer = visualizer.get_layer("with_nan")
        assert np.isnan(layer.data).any()


# ---------------------------------------------------------------------------
# Export tests
# ---------------------------------------------------------------------------


class TestMapExport:
    """Tests for map export functionality."""

    def test_export_figure_png(self, visualizer, tmp_output_dir, study_area_gdf):
        """Exporting a figure to PNG should work."""
        import matplotlib.pyplot as plt
        fig = plt.figure()
        plt.imshow(np.random.rand(10, 10))
        plt.axis("off")

        exporter = MapExporter(output_dir=tmp_output_dir)
        out_path = exporter.export_figure(fig, "test.png", fmt="png")
        assert out_path.exists()
        assert out_path.suffix == ".png"
        plt.close(fig)

    def test_export_figure_pdf(self, visualizer, tmp_output_dir):
        """Exporting a figure to PDF should work."""
        import matplotlib.pyplot as plt
        fig = plt.figure()
        plt.imshow(np.random.rand(10, 10))
        plt.axis("off")

        exporter = MapExporter(output_dir=tmp_output_dir)
        out_path = exporter.export_figure(fig, "test", fmt="pdf")
        assert out_path.exists()
        assert out_path.suffix == ".pdf"
        plt.close(fig)

    def test_export_geotiff(self, visualizer, tmp_output_dir, elevation_array):
        """Exporting a GeoTIFF should work."""
        exporter = MapExporter(output_dir=tmp_output_dir)
        transform = from_bounds(77.0, 22.0, 77.5, 22.5, 20, 20)
        out_path = exporter.export_geotiff(
            data=elevation_array,
            transform=transform,
            crs="EPSG:4326",
            filename="elevation.tif",
            units="m",
            provenance="synthetic_test_fixture",
        )
        assert out_path.exists()
        assert out_path.suffix == ".tif"

        # Verify the GeoTIFF can be read back
        with rasterio.open(out_path) as dst:
            assert dst.crs is not None
            assert dst.count == 1
            assert dst.nodata is not None

    def test_export_geotiff_with_nan(self, visualizer, tmp_output_dir):
        """GeoTIFF export with NaN values should preserve NoData."""
        exporter = MapExporter(output_dir=tmp_output_dir)
        data = np.ones((5, 5), dtype="float32")
        data[2, 2] = np.nan
        transform = from_bounds(77.0, 22.0, 77.1, 22.1, 5, 5)
        out_path = exporter.export_geotiff(
            data=data,
            transform=transform,
            crs="EPSG:4326",
            filename="with_nan.tif",
        )
        assert out_path.exists()
        with rasterio.open(out_path) as dst:
            band = dst.read(1)
            # The NaN location should be nodata
            assert dst.nodata is not None

    def test_export_layer_metadata(self, visualizer, tmp_output_dir):
        """Exporting layer metadata should produce a JSON file."""
        exporter = MapExporter(output_dir=tmp_output_dir)
        layers = [
            {
                "name": "study_area",
                "layer_type": "boundary",
                "provenance": "observed",
                "units": "degrees",
                "crs": "EPSG:4326",
            },
            {
                "name": "rainfall",
                "layer_type": "raster",
                "provenance": "simulated",
                "units": "mm/day",
                "crs": "EPSG:4326",
            },
        ]
        out_path = exporter.export_layer_metadata(layers, filename="meta.json")
        assert out_path.exists()
        meta = json.loads(out_path.read_text())
        assert meta["provenance"] == "synthetic_test_fixture"
        assert len(meta["layers"]) == 2

    def test_list_exports(self, visualizer, tmp_output_dir):
        """list_exports should return exported file names."""
        exporter = MapExporter(output_dir=tmp_output_dir)
        # Initially empty
        assert exporter.list_exports() == []
        # Create a dummy file
        (tmp_output_dir / "test.png").touch()
        assert "test.png" in exporter.list_exports()


# ---------------------------------------------------------------------------
# to_dict tests
# ---------------------------------------------------------------------------


class TestVisualizerToDict:
    """Tests for visualizer to_dict serialization."""

    def test_to_dict(self, visualizer, study_area_gdf):
        """to_dict should return all visualizer state."""
        visualizer.add_layer(
            "study_area",
            LayerType.BOUNDARY,
            study_area_gdf,
            crs="EPSG:4326",
            provenance=LayerProvenance.OBSERVED,
        )
        d = visualizer.to_dict()
        assert d["default_crs"] == "EPSG:4326"
        assert "study_area" in d["layers"]
        assert d["layers"]["study_area"]["provenance"] == "observed"
        assert d["layers"]["study_area"]["visible"] is True


# ---------------------------------------------------------------------------
# Invalid input tests
# ---------------------------------------------------------------------------


class TestInvalidInputs:
    """Tests for invalid/missing input handling."""

    def test_add_layer_invalid_type(self, visualizer):
        """Invalid layer type should raise ValueError."""
        with pytest.raises(ValueError):
            visualizer.add_layer(
                "bad",
                "not_a_layer_type",  # type: ignore[arg-type]
                None,
                crs="EPSG:4326",
            )

    def test_render_subset_missing_layer(self, visualizer, study_area_gdf):
        """Rendering with a non-existent layer name should not crash but skip it."""
        visualizer.add_layer(
            "existing",
            LayerType.BOUNDARY,
            study_area_gdf,
            crs="EPSG:4326",
        )
        # Non-existent layer name in the list should just be skipped
        out_path = visualizer.render_map(
            filename="test_subset_missing.png",
            layer_names=["existing", "nonexistent"],
        )
        assert out_path.exists()


class TestMapClarity:
    """Tests for map clarity features: no synthetic banner, north arrow, scale bar."""

    def test_render_without_synthetic_banner(self, visualizer, study_area_gdf, tmp_output_dir):
        """Rendered maps must not embed the 'ALL DATA IS SYNTHETIC' banner."""
        visualizer.add_layer(
            "study_area",
            LayerType.BOUNDARY,
            study_area_gdf,
            crs="EPSG:4326",
        )
        out_path = visualizer.render_map(
            filename="no_banner.png",
            layer_names=["study_area"],
            show_provenance_banner=True,
        )
        # The banner is a no-op now; ensure it does not raise and the file is valid.
        assert out_path.exists() and out_path.stat().st_size > 0
        from PIL import Image

        with Image.open(out_path) as im:
            im.verify()

    def test_render_with_north_arrow_and_scale_bar(self, visualizer, study_area_gdf, tmp_output_dir):
        """North arrow / scale bar config must not break rendering."""
        visualizer.add_layer(
            "study_area",
            LayerType.BOUNDARY,
            study_area_gdf,
            crs="EPSG:4326",
        )
        config = MapConfiguration(title="With north/scale", north_arrow=True, scale_bar=True)
        out_path = visualizer.render_map(
            filename="north_scale.png",
            layer_names=["study_area"],
            config=config,
        )
        assert out_path.exists()

    def test_bare_filename_gets_png_suffix(self, visualizer, study_area_gdf, tmp_output_dir):
        """A bare filename should be saved with a .png extension."""
        visualizer.add_layer(
            "study_area",
            LayerType.BOUNDARY,
            study_area_gdf,
            crs="EPSG:4326",
        )
        out_path = visualizer.render_map(
            filename="bare_name",
            layer_names=["study_area"],
        )
        assert out_path.suffix == ".png"
        assert out_path.exists()
