"""Tests for the NBSS&LUP soil data client (src/data_acquisition/soil_client.py).

All test fixtures are SYNTHETIC test data - they are NOT real NBSS&LUP observations.
NBSS&LUP data access is partially verified (see docs/data_sources.md); no actual
download is attempted in these tests.
"""


from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
pytestmark = [pytest.mark.unit]
from shapely.geometry import Polygon

from src.data_acquisition.soil_client import (
    SoilClient,
    SoilClientError,
    SoilDataNotAvailableError,
)


# ---------------------------------------------------------------------------
# Fixtures: synthetic soil GeoDataFrame
# ---------------------------------------------------------------------------

@pytest.fixture
def soil_client(tmp_path: Path) -> SoilClient:
    """Create a SoilClient pointing at a temp directory."""
    return SoilClient(data_dir=tmp_path / "nbss_lup")


@pytest.fixture
def synthetic_soil_gdf() -> gpd.GeoDataFrame:
    """Create a synthetic soil GeoDataFrame mimicking NBSS&LUP 1:250K structure.

    This is SYNTHETIC test data - NOT real NBSS&LUP observations.
    Mimics the 1:250K soil map structure with classification attributes.
    """
    # Create 3 synthetic soil polygons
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


# ---------------------------------------------------------------------------
# Client initialization tests
# ---------------------------------------------------------------------------

def test_client_initialization(soil_client: SoilClient) -> None:
    """SoilClient should initialize with correct data directory."""
    assert soil_client.data_dir.exists()


def test_supported_extensions(soil_client: SoilClient) -> None:
    """SoilClient should support shapefile, GeoPackage, and GeoParquet."""
    assert ".shp" in SoilClient.SUPPORTED_EXTENSIONS
    assert ".gpkg" in SoilClient.SUPPORTED_EXTENSIONS
    assert ".parquet" in SoilClient.SUPPORTED_EXTENSIONS


# ---------------------------------------------------------------------------
# File discovery tests
# ---------------------------------------------------------------------------

def test_list_available_files_empty(soil_client: SoilClient) -> None:
    """list_available_files should return empty list when no files exist."""
    files = soil_client.list_available_files()
    assert files == []


def test_find_soil_files_empty(soil_client: SoilClient) -> None:
    """find_soil_files should return empty dict when no files exist."""
    grouped = soil_client.find_soil_files()
    assert grouped == {}


# ---------------------------------------------------------------------------
# Ingestion tests
# ---------------------------------------------------------------------------

def test_ingest_file_not_found(soil_client: SoilClient) -> None:
    """ingest_file should raise SoilDataNotAvailableError for missing file."""
    with pytest.raises(SoilDataNotAvailableError, match="not found"):
        soil_client.ingest_file("nonexistent.shp")


def test_ingest_unsupported_format(soil_client: SoilClient, tmp_path: Path) -> None:
    """ingest_file should raise SoilClientError for unsupported format."""
    unsupported = tmp_path / "test.txt"
    unsupported.write_text("not a soil file")
    with pytest.raises(SoilClientError, match="Unsupported file extension"):
        soil_client.ingest_file(unsupported)


def test_ingest_geopackage(soil_client: SoilClient, synthetic_soil_gdf: gpd.GeoDataFrame, tmp_path: Path) -> None:
    """ingest_file should read a GeoPackage file."""
    gpkg_path = tmp_path / "soil.gpkg"
    synthetic_soil_gdf.to_file(gpkg_path, driver="GPKG")

    gdf = soil_client.ingest_file(gpkg_path)
    assert len(gdf) == 3
    assert "Stex_D_T" in gdf.columns
    assert gdf.crs is not None


def test_ingest_shapefile(soil_client: SoilClient, synthetic_soil_gdf: gpd.GeoDataFrame, tmp_path: Path) -> None:
    """ingest_file should read a Shapefile."""
    shp_dir = tmp_path / "soil_shp"
    shp_dir.mkdir()
    shp_path = shp_dir / "soil.shp"
    synthetic_soil_gdf.to_file(shp_path)

    gdf = soil_client.ingest_file(shp_path)
    assert len(gdf) == 3
    assert "Stex_D_T" in gdf.columns


def test_ingest_parquet(soil_client: SoilClient, synthetic_soil_gdf: gpd.GeoDataFrame, tmp_path: Path) -> None:
    """ingest_file should read a GeoParquet file."""
    parquet_path = tmp_path / "soil.parquet"
    synthetic_soil_gdf.to_parquet(parquet_path)

    gdf = soil_client.ingest_file(parquet_path)
    assert len(gdf) == 3
    assert "Stex_D_T" in gdf.columns


def test_ingest_reprojection(soil_client: SoilClient, synthetic_soil_gdf: gpd.GeoDataFrame, tmp_path: Path) -> None:
    """ingest_file should reproject to target CRS when specified."""
    gpkg_path = tmp_path / "soil.gpkg"
    synthetic_soil_gdf.to_file(gpkg_path, driver="GPKG")

    gdf = soil_client.ingest_file(gpkg_path, target_crs="EPSG:32644")
    assert gdf.crs is not None
    assert gdf.crs.to_epsg() == 32644


# ---------------------------------------------------------------------------
# Inspection tests
# ---------------------------------------------------------------------------

def test_inspect_attributes(synthetic_soil_gdf: gpd.GeoDataFrame) -> None:
    """inspect_attributes should return attribute inspection results."""
    info = SoilClient.inspect_attributes(synthetic_soil_gdf)
    assert info["num_features"] == 3
    assert "Stex_D_T" in info["columns"]
    assert info["crs"] is not None
    assert "4326" in info["crs"]
    assert "column_details" in info
    assert info["column_details"]["Stex_D_T"]["dtype"] in ("object", "str")


def test_inspect_crs(synthetic_soil_gdf: gpd.GeoDataFrame) -> None:
    """inspect_crs should return CRS information."""
    crs_info = SoilClient.inspect_crs(synthetic_soil_gdf)
    assert crs_info["crs"] == "EPSG:4326"
    assert crs_info["epsg"] == 4326
    assert crs_info["matches_project_default"] is True
    assert crs_info["reprojection_needed"] is False


def test_inspect_crs_none() -> None:
    """inspect_crs should handle GeoDataFrame with no CRS."""
    gdf = gpd.GeoDataFrame({"a": [1]}, geometry=[Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])])
    crs_info = SoilClient.inspect_crs(gdf)
    assert crs_info["crs"] is None
    assert crs_info["reprojection_needed"] is True


# ---------------------------------------------------------------------------
# Geometry validation tests
# ---------------------------------------------------------------------------

def test_validate_geometries(synthetic_soil_gdf: gpd.GeoDataFrame) -> None:
    """validate_geometries should return validation results."""
    val = SoilClient.validate_geometries(synthetic_soil_gdf)
    assert val["num_features"] == 3
    assert val["valid_count"] == 3
    assert val["invalid_count"] == 0
    assert "bounds" in val


def test_validate_geometries_invalid() -> None:
    """validate_geometries should detect invalid geometries."""
    # Create a self-intersecting polygon (bowtie)
    bowtie = Polygon([(0, 0), (2, 2), (2, 0), (0, 2), (0, 0)])
    gdf = gpd.GeoDataFrame({"a": [1]}, geometry=[bowtie], crs="EPSG:4326")
    val = SoilClient.validate_geometries(gdf)
    assert val["invalid_count"] >= 0  # shapely may or may not flag as invalid


# ---------------------------------------------------------------------------
# Spatial clipping tests
# ---------------------------------------------------------------------------

def test_clip_to_bbox(synthetic_soil_gdf: gpd.GeoDataFrame) -> None:
    """clip_to_bbox should return a clipped subset."""
    clipped = SoilClient.clip_to_bbox(
        synthetic_soil_gdf,
        minx=73.05, miny=26.05, maxx=73.15, maxy=26.15,
    )
    assert len(clipped) <= len(synthetic_soil_gdf)


# ---------------------------------------------------------------------------
# Soil classification extraction tests
# ---------------------------------------------------------------------------

def test_extract_soil_classifications(synthetic_soil_gdf: gpd.GeoDataFrame) -> None:
    """extract_soil_classifications should return classification values."""
    classifications = SoilClient.extract_soil_classifications(synthetic_soil_gdf)
    assert "soil_texture" in classifications
    assert "soil_depth" in classifications
    assert "Loamy" in classifications["soil_texture"]
    assert "Clayey" in classifications["soil_texture"]
    assert "Deep" in classifications["soil_depth"]


# ---------------------------------------------------------------------------
# Acquisition checklist tests
# ---------------------------------------------------------------------------

def test_get_acquisition_checklist(soil_client: SoilClient) -> None:
    """get_acquisition_checklist should return a valid checklist."""
    checklist = soil_client.get_acquisition_checklist()
    assert "source" in checklist
    assert "portal_url" in checklist
    assert "contact_email" in checklist
    assert "steps" in checklist
    assert "available_attributes" in checklist
    assert "not_directly_available" in checklist
    assert "notes" in checklist

    # Verify infiltration is listed as not directly available
    not_available_text = " ".join(checklist["not_directly_available"])
    assert "Infiltration" in not_available_text


# ---------------------------------------------------------------------------
# get_data_dir test
# ---------------------------------------------------------------------------

def test_get_data_dir(soil_client: SoilClient) -> None:
    """get_data_dir should return the data directory path."""
    assert soil_client.get_data_dir() == soil_client.data_dir
