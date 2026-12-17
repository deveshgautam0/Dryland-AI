"""Tests for the NBSS&LUP soil data processor (src/data_acquisition/soil_processor.py).

All test fixtures are SYNTHETIC test data - they are NOT real NBSS&LUP observations.
Tests cover:
- Soil data loading
- Soil property interpretation
- Runoff/recharge class mapping
- Spatial clipping
- CRS validation
- Missing attribute identification
- Output saving (GeoPackage, CSV, NetCDF)
- Metadata creation
- Invalid input handling
"""


from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
pytestmark = [pytest.mark.unit]
import xarray as xr
from shapely.geometry import Polygon

from src.data_acquisition.soil_client import SoilClient
from src.data_acquisition.soil_processor import (
    SoilProcessor,
    SoilProcessorError,
)


# ---------------------------------------------------------------------------
# Fixtures: synthetic soil GeoDataFrame
# ---------------------------------------------------------------------------

@pytest.fixture
def synthetic_soil_gdf() -> gpd.GeoDataFrame:
    """Create a synthetic soil GeoDataFrame mimicking NBSS&LUP 1:250K structure.

    This is SYNTHETIC test data - NOT real NBSS&LUP observations.
    """
    polygons = [
        Polygon([(73.0, 26.0), (73.1, 26.0), (73.1, 26.1), (73.0, 26.1), (73.0, 26.0)]),
        Polygon([(73.1, 26.0), (73.2, 26.0), (73.2, 26.1), (73.1, 26.1), (73.1, 26.0)]),
        Polygon([(73.0, 26.1), (73.1, 26.1), (73.1, 26.2), (73.0, 26.2), (73.0, 26.1)]),
    ]

    data = {
        "STATE": ["RAJASTHAN", "RAJASTHAN", "RAJASTHAN"],
        "srm_id": ["RAJ1", "RAJ2", "RAJ3"],
        "Depth_D_T": ["Deep", "Moderately Deep", "Shallow"],
        "Depth_SD_T": ["Very deep", "Deep", "Moderately deep"],
        "Stex_D_T": ["Loamy", "Clayey", "Sandy"],
        "Stex_SD_T": ["Clayey", "Loamy", "Loamy"],
        "pH_D_T": ["Neutral", "Alkaline", "Neutral"],
        "pH_SD_T": ["Alkaline", "Alkaline", "Alkaline"],
        "Drain_D_T": ["Well", "Moderate", "Excessively drained"],
        "Drain_SD_T": ["Moderate", "Well", "Well"],
        "Eros_D_T": ["Slight", "Moderate", "Slight"],
        "Eros_SD_T": ["Slight", "Severe", "Moderate"],
        "Taxa_D_T": ["Typic Kanhaplustulfs", "Typic Haplusterts", "Typic Ustipsamments"],
        "Taxa_SD_T": ["Typic Haplusterts", "Typic Kanhaplustulfs", "Typic Ustipsamments"],
        "Area_ha": [8234.0, 5670.0, 3210.0],
    }

    gdf = gpd.GeoDataFrame(data, geometry=polygons, crs="EPSG:4326")
    return gdf


@pytest.fixture
def processor(tmp_path: Path) -> SoilProcessor:
    """Create a SoilProcessor with a temp output dir."""
    client = SoilClient(data_dir=tmp_path / "nbss_raw")
    return SoilProcessor(client=client, output_dir=tmp_path / "nbss_processed")


# ---------------------------------------------------------------------------
# Processor initialization
# ---------------------------------------------------------------------------

def test_processor_initialization(processor: SoilProcessor, tmp_path: Path) -> None:
    """SoilProcessor should initialize with correct output dir."""
    assert processor.output_dir == tmp_path / "nbss_processed"
    assert processor.output_dir.exists()
    assert processor.target_crs == "EPSG:4326"


# ---------------------------------------------------------------------------
# Load from client tests
# ---------------------------------------------------------------------------

def test_load_from_client(processor: SoilProcessor, synthetic_soil_gdf: gpd.GeoDataFrame, tmp_path: Path) -> None:
    """load_from_client should load soil data from a file."""
    gpkg_path = tmp_path / "soil.gpkg"
    synthetic_soil_gdf.to_file(gpkg_path, driver="GPKG")

    gdf = processor.load_from_client(gpkg_path)
    assert len(gdf) == 3
    assert "Stex_D_T" in gdf.columns


def test_load_from_client_error(processor: SoilProcessor) -> None:
    """load_from_client should raise SoilProcessorError for missing file."""
    with pytest.raises(SoilProcessorError, match="Could not load"):
        processor.load_from_client("nonexistent.shp")


# ---------------------------------------------------------------------------
# Soil property interpretation tests
# ---------------------------------------------------------------------------

def test_interpret_soil_properties(processor: SoilProcessor, synthetic_soil_gdf: gpd.GeoDataFrame) -> None:
    """interpret_soil_properties should return a property availability table."""
    result = processor.interpret_soil_properties(synthetic_soil_gdf)
    assert isinstance(result, pd.DataFrame)
    assert "property" in result.columns
    assert "available" in result.columns
    assert "source_columns" in result.columns
    assert "estimation_required" in result.columns

    # Check that texture is available
    texture_row = result[result["property"] == "soil_texture_class"]
    assert len(texture_row) == 1
    assert bool(texture_row["available"].iloc[0]) is True

    # Check that infiltration is NOT available (requires estimation)
    infiltration_row = result[result["property"] == "infiltration_rate_mm_day"]
    assert len(infiltration_row) == 1
    assert bool(infiltration_row["available"].iloc[0]) is False
    assert bool(infiltration_row["estimation_required"].iloc[0]) is True


# ---------------------------------------------------------------------------
# Runoff/recharge class mapping tests
# ---------------------------------------------------------------------------

def test_map_soil_classes_for_runoff(processor: SoilProcessor, synthetic_soil_gdf: gpd.GeoDataFrame) -> None:
    """map_soil_classes_for_runoff should add runoff_susceptibility column."""
    result = processor.map_soil_classes_for_runoff(synthetic_soil_gdf)
    assert "runoff_susceptibility" in result.columns
    assert "runoff_susceptibility_source" in result.columns
    # Values should be high, moderate, or low
    valid_values = {"high", "moderate", "low"}
    assert set(result["runoff_susceptibility"].unique()).issubset(valid_values)
    # Classification source should be documented
    assert "classification only" in result["runoff_susceptibility_source"].iloc[0]


def test_map_soil_classes_for_recharge(processor: SoilProcessor, synthetic_soil_gdf: gpd.GeoDataFrame) -> None:
    """map_soil_classes_for_recharge should add recharge_suitability column."""
    result = processor.map_soil_classes_for_recharge(synthetic_soil_gdf)
    assert "recharge_suitability" in result.columns
    assert "recharge_suitability_source" in result.columns
    valid_values = {"high", "moderate", "low"}
    assert set(result["recharge_suitability"].unique()).issubset(valid_values)
    assert "classification only" in result["recharge_suitability_source"].iloc[0]


# ---------------------------------------------------------------------------
# Spatial clipping tests
# ---------------------------------------------------------------------------

def test_clip_to_study_area(processor: SoilProcessor, synthetic_soil_gdf: gpd.GeoDataFrame) -> None:
    """clip_to_study_area should return a clipped subset."""
    clipped = processor.clip_to_study_area(
        synthetic_soil_gdf,
        minx=73.05, miny=26.05, maxx=73.15, maxy=26.15,
    )
    assert len(clipped) <= len(synthetic_soil_gdf)


# ---------------------------------------------------------------------------
# CRS validation tests
# ---------------------------------------------------------------------------

def test_validate_crs_consistency(processor: SoilProcessor, synthetic_soil_gdf: gpd.GeoDataFrame) -> None:
    """validate_crs_consistency should check CRS match."""
    result = processor.validate_crs_consistency(synthetic_soil_gdf)
    assert result["source_crs"] == "EPSG:4326"
    assert result["target_crs"] == "EPSG:4326"
    assert result["matches"] is True


def test_validate_crs_consistency_mismatch(processor: SoilProcessor) -> None:
    """validate_crs_consistency should detect CRS mismatch."""
    gdf = gpd.GeoDataFrame(
        {"a": [1]},
        geometry=[Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])],
        crs="EPSG:32644",
    )
    result = processor.validate_crs_consistency(gdf)
    assert result["matches"] is False
    assert result["reprojection_needed"] is True


# ---------------------------------------------------------------------------
# Missing attribute identification tests
# ---------------------------------------------------------------------------

def test_identify_missing_attributes(processor: SoilProcessor, synthetic_soil_gdf: gpd.GeoDataFrame) -> None:
    """identify_missing_attributes should return missing attribute stats."""
    stats = processor.identify_missing_attributes(synthetic_soil_gdf)
    assert "present_count" in stats
    assert "missing_count" in stats
    assert "missing_attributes" in stats
    assert "missing_percentage" in stats
    assert stats["present_count"] > 0


def test_identify_missing_attributes_custom(processor: SoilProcessor, synthetic_soil_gdf: gpd.GeoDataFrame) -> None:
    """identify_missing_attributes should work with custom required attributes."""
    stats = processor.identify_missing_attributes(
        synthetic_soil_gdf,
        required_attributes=["Stex_D_T", "nonexistent_col"],
    )
    assert stats["present_count"] == 1
    assert stats["missing_count"] == 1
    assert "nonexistent_col" in stats["missing_attributes"]


# ---------------------------------------------------------------------------
# Output saving tests
# ---------------------------------------------------------------------------

def test_save_geopackage(processor: SoilProcessor, synthetic_soil_gdf: gpd.GeoDataFrame) -> None:
    """save_geopackage should write a GeoPackage file."""
    out_path = processor.save_geopackage(synthetic_soil_gdf, "test_soil.gpkg")
    assert out_path.exists()
    assert out_path.suffix == ".gpkg"

    # Verify it can be read back
    gdf_read = gpd.read_file(out_path)
    assert len(gdf_read) == 3


def test_save_csv(processor: SoilProcessor, synthetic_soil_gdf: gpd.GeoDataFrame) -> None:
    """save_csv should write a CSV file (geometry excluded)."""
    out_path = processor.save_csv(synthetic_soil_gdf, "test_soil.csv")
    assert out_path.exists()
    assert out_path.suffix == ".csv"

    df = pd.read_csv(out_path)
    assert "geometry" not in df.columns
    assert "Stex_D_T" in df.columns


def test_to_xarray(processor: SoilProcessor, synthetic_soil_gdf: gpd.GeoDataFrame) -> None:
    """to_xarray should convert an attribute column to xarray Dataset."""
    ds = processor.to_xarray(synthetic_soil_gdf, "Stex_D_T")
    assert isinstance(ds, xr.Dataset)
    assert "Stex_D_T" in ds.data_vars
    assert "feature" in ds.dims


def test_save_netcdf(processor: SoilProcessor, synthetic_soil_gdf: gpd.GeoDataFrame) -> None:
    """save_netcdf should write a NetCDF file."""
    ds = processor.to_xarray(synthetic_soil_gdf, "Stex_D_T")
    out_path = processor.save_netcdf(ds, "test_soil.nc")
    assert out_path.exists()
    assert out_path.suffix == ".nc"

    ds_read = xr.open_dataset(out_path)
    assert "Stex_D_T" in ds_read.data_vars
    ds_read.close()


def test_to_xarray_missing_attribute(processor: SoilProcessor, synthetic_soil_gdf: gpd.GeoDataFrame) -> None:
    """to_xarray should raise for missing attribute."""
    with pytest.raises(SoilProcessorError, match="not found"):
        processor.to_xarray(synthetic_soil_gdf, "nonexistent_attr")


# ---------------------------------------------------------------------------
# Metadata tests
# ---------------------------------------------------------------------------

def test_create_metadata(processor: SoilProcessor, tmp_path: Path) -> None:
    """create_metadata should return a valid DatasetMetadata."""
    test_file = tmp_path / "test.gpkg"
    test_file.write_bytes(b"dummy")

    meta = processor.create_metadata(
        file_path=test_file,
        source="NBSS&LUP (ICAR)",
        dataset_name="Test soil data",
        time_coverage_start="2020-01-01",
        time_coverage_end="2020-12-31",
    )
    assert meta.source == "NBSS&LUP (ICAR)"
    assert meta.crs == "EPSG:4326"
    assert meta.temporal_resolution == "static"


def test_save_metadata(processor: SoilProcessor, tmp_path: Path) -> None:
    """save_metadata should write a .meta.json file."""
    test_file = tmp_path / "test.gpkg"
    test_file.write_bytes(b"dummy")

    meta = processor.create_metadata(
        file_path=test_file,
        source="NBSS&LUP (ICAR)",
        dataset_name="Test soil data",
        time_coverage_start="2020-01-01",
        time_coverage_end="2020-12-31",
    )
    meta_path = processor.save_metadata(test_file, meta)
    assert meta_path.exists()
    assert meta_path.name == "test.gpkg.meta.json"

    # Verify it can be read back
    from src.utils.metadata import DatasetMetadata
    loaded = DatasetMetadata.from_json(meta_path.read_text())
    assert loaded.source == "NBSS&LUP (ICAR)"
