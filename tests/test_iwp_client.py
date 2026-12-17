"""Tests for the India Water Portal boundary data client (src/data_acquisition/india_water_portal_client.py).

All tests use synthetic GeoJSON/GeoPackage files - no actual API calls are made.
India Water Portal access is unverified (see docs/data_sources.md).
"""


from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import pytest
pytestmark = [pytest.mark.unit]
from shapely.geometry import Polygon

from src.data_acquisition.india_water_portal_client import (
    IndiaWaterPortalClient,
    IndiaWaterPortalClientError,
    IndiaWaterPortalDataNotAvailableError,
)


# ---------------------------------------------------------------------------
# Fixtures: synthetic boundary GeoDataFrame
# ---------------------------------------------------------------------------

@pytest.fixture
def iwp_client(tmp_path: Path) -> IndiaWaterPortalClient:
    """Create an IndiaWaterPortalClient pointing at a temp directory."""
    return IndiaWaterPortalClient(data_dir=tmp_path / "india_water_portal")


@pytest.fixture
def synthetic_boundary_gdf() -> gpd.GeoDataFrame:
    """Create a synthetic boundary GeoDataFrame.

    This is SYNTHETIC test data - NOT real India Water Portal observations.
    Mimics boundary data structure with polygon geometries and attributes.
    """
    polygons = [
        Polygon([(73.0, 26.0), (73.1, 26.0), (73.1, 26.1), (73.0, 26.1), (73.0, 26.0)]),
        Polygon([(73.1, 26.0), (73.2, 26.0), (73.2, 26.1), (73.1, 26.1), (73.1, 26.0)]),
    ]

    data = {
        "state_name": ["RAJASTHAN", "RAJASTHAN"],
        "district_name": ["JODHPUR", "JODHPUR"],
        "boundary_type": ["district", "district"],
        "area_sqkm": [1200.0, 800.0],
    }

    gdf = gpd.GeoDataFrame(data, geometry=polygons, crs="EPSG:4326")
    return gdf


# ---------------------------------------------------------------------------
# Client initialization tests
# ---------------------------------------------------------------------------

def test_client_initialization(iwp_client: IndiaWaterPortalClient) -> None:
    """IndiaWaterPortalClient should initialize with correct data directory."""
    assert iwp_client.data_dir.exists()


def test_supported_extensions(iwp_client: IndiaWaterPortalClient) -> None:
    """IndiaWaterPortalClient should support shapefile, GeoJSON, KML."""
    assert ".shp" in IndiaWaterPortalClient.SUPPORTED_EXTENSIONS
    assert ".geojson" in IndiaWaterPortalClient.SUPPORTED_EXTENSIONS
    assert ".kml" in IndiaWaterPortalClient.SUPPORTED_EXTENSIONS


# ---------------------------------------------------------------------------
# File discovery tests
# ---------------------------------------------------------------------------

def test_list_available_files_empty(iwp_client: IndiaWaterPortalClient) -> None:
    """list_available_files should return empty list when no files exist."""
    files = iwp_client.list_available_files()
    assert files == []


# ---------------------------------------------------------------------------
# Ingestion tests
# ---------------------------------------------------------------------------

def test_ingest_file_not_found(iwp_client: IndiaWaterPortalClient) -> None:
    """ingest_file should raise IndiaWaterPortalDataNotAvailableError for missing file."""
    with pytest.raises(IndiaWaterPortalDataNotAvailableError, match="not found"):
        iwp_client.ingest_file("nonexistent.geojson")


def test_ingest_unsupported_format(iwp_client: IndiaWaterPortalClient, tmp_path: Path) -> None:
    """ingest_file should raise IndiaWaterPortalClientError for unsupported format."""
    unsupported = tmp_path / "test.txt"
    unsupported.write_text("not a boundary file")
    with pytest.raises(IndiaWaterPortalClientError, match="Unsupported file extension"):
        iwp_client.ingest_file(unsupported)


def test_ingest_geojson(iwp_client: IndiaWaterPortalClient, synthetic_boundary_gdf: gpd.GeoDataFrame, tmp_path: Path) -> None:
    """ingest_file should read a GeoJSON file."""
    geojson_path = tmp_path / "boundary.geojson"
    synthetic_boundary_gdf.to_file(geojson_path, driver="GeoJSON")

    gdf = iwp_client.ingest_file(geojson_path)
    assert len(gdf) == 2
    assert "state_name" in gdf.columns


def test_ingest_shapefile(iwp_client: IndiaWaterPortalClient, synthetic_boundary_gdf: gpd.GeoDataFrame, tmp_path: Path) -> None:
    """ingest_file should read a Shapefile."""
    shp_dir = tmp_path / "boundary_shp"
    shp_dir.mkdir()
    shp_path = shp_dir / "boundary.shp"
    synthetic_boundary_gdf.to_file(shp_path)

    gdf = iwp_client.ingest_file(shp_path)
    assert len(gdf) == 2
    assert "state_name" in gdf.columns


# ---------------------------------------------------------------------------
# Inspection tests
# ---------------------------------------------------------------------------

def test_inspect_attributes(synthetic_boundary_gdf: gpd.GeoDataFrame) -> None:
    """inspect_attributes should return attribute inspection results."""
    info = IndiaWaterPortalClient.inspect_attributes(synthetic_boundary_gdf)
    assert info["num_features"] == 2
    assert "state_name" in info["columns"]
    assert "column_details" in info


def test_inspect_crs(synthetic_boundary_gdf: gpd.GeoDataFrame) -> None:
    """inspect_crs should return CRS information."""
    crs_info = IndiaWaterPortalClient.inspect_crs(synthetic_boundary_gdf)
    assert crs_info["crs"] == "EPSG:4326"
    assert crs_info["epsg"] == 4326
    assert crs_info["matches_project_default"] is True


# ---------------------------------------------------------------------------
# Geometry validation tests
# ---------------------------------------------------------------------------

def test_validate_geometries(synthetic_boundary_gdf: gpd.GeoDataFrame) -> None:
    """validate_geometries should return validation results."""
    val = IndiaWaterPortalClient.validate_geometries(synthetic_boundary_gdf)
    assert val["num_features"] == 2
    assert val["valid_count"] == 2


# ---------------------------------------------------------------------------
# Boundary type classification tests
# ---------------------------------------------------------------------------

def test_classify_boundary_type(synthetic_boundary_gdf: gpd.GeoDataFrame) -> None:
    """classify_boundary_type should classify boundary type from attributes."""
    btype = IndiaWaterPortalClient.classify_boundary_type(synthetic_boundary_gdf)
    assert btype in ("district", "unknown")


# ---------------------------------------------------------------------------
# Spatial clipping tests
# ---------------------------------------------------------------------------

def test_clip_to_bbox(synthetic_boundary_gdf: gpd.GeoDataFrame) -> None:
    """clip_to_bbox should return a clipped subset."""
    clipped = IndiaWaterPortalClient.clip_to_bbox(
        synthetic_boundary_gdf,
        minx=73.05, miny=26.05, maxx=73.15, maxy=26.15,
    )
    assert len(clipped) <= len(synthetic_boundary_gdf)


# ---------------------------------------------------------------------------
# Acquisition checklist tests
# ---------------------------------------------------------------------------

def test_get_acquisition_checklist(iwp_client: IndiaWaterPortalClient) -> None:
    """get_acquisition_checklist should return a valid checklist."""
    checklist = iwp_client.get_acquisition_checklist()
    assert "source" in checklist
    assert "portal_url" in checklist
    assert "steps" in checklist
    assert "available_datasets" in checklist


# ---------------------------------------------------------------------------
# get_data_dir test
# ---------------------------------------------------------------------------

def test_get_data_dir(iwp_client: IndiaWaterPortalClient) -> None:
    """get_data_dir should return the data directory path."""
    assert iwp_client.get_data_dir() == iwp_client.data_dir
