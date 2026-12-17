"""Tests for the SRTM DEM client (src/data_acquisition/srtm_client.py).

All tests use synthetic GeoTIFF files - no actual USGS API calls are made.
SRTM data access is partially verified (see docs/data_sources.md).
"""


from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
pytestmark = [pytest.mark.unit]
import rasterio
from rasterio.transform import from_bounds

from src.data_acquisition.srtm_client import (
    SRTMClient,
    SRTMClientError,
    SRTMDataNotAvailableError,
)


# ---------------------------------------------------------------------------
# Fixtures: synthetic SRTM GeoTIFF
# ---------------------------------------------------------------------------

@pytest.fixture
def srtm_client(tmp_path: Path) -> SRTMClient:
    """Create a SRTMClient pointing at a temp directory."""
    return SRTMClient(data_dir=tmp_path / "srtm")


@pytest.fixture
def synthetic_srtm_tif(tmp_path: Path) -> Path:
    """Create a synthetic SRTM GeoTIFF file.

    This is SYNTHETIC test data - NOT real SRTM observations.
    Creates a small DEM with ~90m resolution (matching SRTM 3 arc-second).
    """
    tif_path = tmp_path / "srtm_dem.tif"

    # Create a DEM with ~90m resolution over 0.1 degree bbox
    # 0.1 deg lat ≈ 11,132m, 0.1 deg lon at 26N ≈ 10,006m
    # For ~90m resolution: height ≈ 124, width ≈ 111
    height, width = 124, 111
    transform = from_bounds(73.0, 26.0, 73.1, 26.1, width, height)

    # Elevation values: 300m to 400m (typical for dryland India)
    elevation = np.linspace(300, 400, height * width).reshape(height, width).astype(np.float32)

    with rasterio.open(
        tif_path,
        "w",
        driver="GTiff",
        height=height,
        width=width,
        count=1,
        dtype=elevation.dtype,
        crs="EPSG:4326",
        transform=transform,
        nodata=-9999,
    ) as dst:
        dst.write(elevation, 1)

    return tif_path


# ---------------------------------------------------------------------------
# Client initialization tests
# ---------------------------------------------------------------------------

def test_client_initialization(srtm_client: SRTMClient) -> None:
    """SRTMClient should initialize with correct data directory."""
    assert srtm_client.data_dir.exists()


def test_product_specs(srtm_client: SRTMClient) -> None:
    """SRTMClient should have product specifications defined."""
    assert "SRTM1" in srtm_client.PRODUCT_SPECS
    assert "SRTM3" in srtm_client.PRODUCT_SPECS
    assert srtm_client.VERTICAL_DATUM == "EGM96"
    assert srtm_client.HORIZONTAL_DATUM == "WGS84"
    assert srtm_client.VERTICAL_UNITS == "meters"


# ---------------------------------------------------------------------------
# File discovery tests
# ---------------------------------------------------------------------------

def test_list_available_files_empty(srtm_client: SRTMClient) -> None:
    """list_available_files should return empty list when no files exist."""
    files = srtm_client.list_available_files()
    assert files == []


def test_find_srtm_files_empty(srtm_client: SRTMClient) -> None:
    """find_srtm_files should return empty dict when no files exist."""
    grouped = srtm_client.find_srtm_files()
    assert grouped == {}


# ---------------------------------------------------------------------------
# Ingestion tests
# ---------------------------------------------------------------------------

def test_ingest_file_not_found(srtm_client: SRTMClient) -> None:
    """ingest_file should raise SRTMDataNotAvailableError for missing file."""
    with pytest.raises(SRTMDataNotAvailableError, match="not found"):
        srtm_client.ingest_file("nonexistent.tif")


def test_ingest_unsupported_format(srtm_client: SRTMClient, tmp_path: Path) -> None:
    """ingest_file should raise SRTMClientError for unsupported format."""
    unsupported = tmp_path / "test.txt"
    unsupported.write_text("not a tif")
    with pytest.raises(SRTMClientError, match="Unsupported file extension"):
        srtm_client.ingest_file(unsupported)


def test_ingest_srtm_geotiff(srtm_client: SRTMClient, synthetic_srtm_tif: Path) -> None:
    """ingest_file should read a SRTM GeoTIFF file and return metadata."""
    result = srtm_client.ingest_file(synthetic_srtm_tif)

    assert result["file_path"] == str(synthetic_srtm_tif)
    assert result["crs"] == "EPSG:4326"
    assert result["epsg"] == 4326
    assert result["horizontal_datum"] == "WGS84"
    assert result["vertical_datum"] == "EGM96"
    assert result["vertical_units"] == "meters"
    assert result["product_type"] == "SRTM3 (~90m)"  # ~90m resolution
    assert result["elevation_min_m"] is not None
    assert result["elevation_max_m"] is not None
    assert result["elevation_mean_m"] is not None
    assert result["nodata"] == -9999

    # Clean up
    srtm_client.close_dataset(result)


def test_ingest_srtm_elevation_range(srtm_client: SRTMClient, synthetic_srtm_tif: Path) -> None:
    """ingest_file should return correct elevation range."""
    result = srtm_client.ingest_file(synthetic_srtm_tif)
    assert result["elevation_min_m"] >= 299  # ~300m
    assert result["elevation_max_m"] <= 401  # ~400m
    srtm_client.close_dataset(result)


# ---------------------------------------------------------------------------
# Inspection tests
# ---------------------------------------------------------------------------

def test_inspect_crs(srtm_client: SRTMClient, synthetic_srtm_tif: Path) -> None:
    """inspect_crs should return CRS information."""
    result = srtm_client.ingest_file(synthetic_srtm_tif)
    crs_info = SRTMClient.inspect_crs(result)
    assert crs_info["crs"] == "EPSG:4326"
    assert crs_info["epsg"] == 4326
    assert crs_info["matches_project_default"] is True
    assert crs_info["reprojection_needed"] is False
    srtm_client.close_dataset(result)


def test_validate_elevation_data(srtm_client: SRTMClient, synthetic_srtm_tif: Path) -> None:
    """validate_elevation_data should return validation results."""
    result = srtm_client.ingest_file(synthetic_srtm_tif)
    val = SRTMClient.validate_elevation_data(result)
    assert val["product_type"] == "SRTM3 (~90m)"
    assert val["vertical_units"] == "meters"
    assert val["vertical_datum"] == "EGM96"
    assert val["nodata_value"] == -9999
    srtm_client.close_dataset(result)


# ---------------------------------------------------------------------------
# close_dataset test
# ---------------------------------------------------------------------------

def test_close_dataset(srtm_client: SRTMClient, synthetic_srtm_tif: Path) -> None:
    """close_dataset should close the rasterio dataset handle."""
    result = srtm_client.ingest_file(synthetic_srtm_tif)
    assert not result["dataset"].closed
    srtm_client.close_dataset(result)
    assert result["dataset"].closed


# ---------------------------------------------------------------------------
# Acquisition checklist tests
# ---------------------------------------------------------------------------

def test_get_acquisition_checklist(srtm_client: SRTMClient) -> None:
    """get_acquisition_checklist should return a valid checklist."""
    checklist = srtm_client.get_acquisition_checklist()
    assert "source" in checklist
    assert "portal_url" in checklist
    assert "m2m_api_url" in checklist
    assert "doi" in checklist
    assert "steps" in checklist
    assert "available_products" in checklist
    assert "notes" in checklist

    # Verify ERS registration is mentioned
    steps_text = " ".join(checklist["steps"])
    assert "ERS" in steps_text or "EarthExplorer" in steps_text


# ---------------------------------------------------------------------------
# get_data_dir test
# ---------------------------------------------------------------------------

def test_get_data_dir(srtm_client: SRTMClient) -> None:
    """get_data_dir should return the data directory path."""
    assert srtm_client.get_data_dir() == srtm_client.data_dir
