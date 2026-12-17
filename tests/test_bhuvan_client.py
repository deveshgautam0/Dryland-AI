"""Tests for the Bhuvan NRSC land use/land cover client (src/data_acquisition/bhuvan_client.py).

All tests use MOCKED API responses - no actual Bhuvan WMS API calls are made.
Bhuvan data access is partially verified (see docs/data_sources.md).
"""


from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
pytestmark = [pytest.mark.unit]
import requests

from src.data_acquisition.bhuvan_client import (
    BhuvanClient,
    BhuvanClientError,
    BhuvanDataNotAvailableError,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def bhuvan_client(tmp_path: Path) -> BhuvanClient:
    """Create a BhuvanClient pointing at a temp directory."""
    return BhuvanClient(data_dir=tmp_path / "bhuvan")


@pytest.fixture
def mock_geotiff_bytes() -> bytes:
    """Return a minimal valid GeoTIFF header (not a complete file, just enough
    to pass the TIFF header check)."""
    # TIFF little-endian header: II*\x00
    return b"II*\x00" + b"\x00" * 100


# ---------------------------------------------------------------------------
# Client initialization tests
# ---------------------------------------------------------------------------

def test_client_initialization(bhuvan_client: BhuvanClient) -> None:
    """BhuvanClient should initialize with correct defaults."""
    assert bhuvan_client.base_url == BhuvanClient.DEFAULT_BASE_URL
    assert bhuvan_client.timeout == 30
    assert bhuvan_client.max_retries == 3
    assert bhuvan_client.data_dir.exists()


def test_client_custom_params(tmp_path: Path) -> None:
    """BhuvanClient should accept custom parameters."""
    client = BhuvanClient(
        data_dir=tmp_path / "custom",
        timeout=60,
        max_retries=5,
    )
    assert client.timeout == 60
    assert client.max_retries == 5


def test_lulc_periods(bhuvan_client: BhuvanClient) -> None:
    """Default LULC periods should be defined."""
    assert "2011-12" in bhuvan_client.LULC_50K_PERIODS
    assert "2015-16" in bhuvan_client.LULC_50K_PERIODS
    assert "2022-23" in bhuvan_client.LULC_250K_PERIODS


# ---------------------------------------------------------------------------
# Dimension estimation tests
# ---------------------------------------------------------------------------

def test_estimate_dimensions(bhuvan_client: BhuvanClient) -> None:
    """_estimate_dimensions should return positive width/height."""
    width, height = BhuvanClient._estimate_dimensions(
        73.0, 26.0, 73.1, 26.1, resolution_m=25.0
    )
    assert width > 0
    assert height > 0


def test_estimate_dimensions_capped(bhuvan_client: BhuvanClient) -> None:
    """_estimate_dimensions should return positive dimensions for large areas."""
    width, height = BhuvanClient._estimate_dimensions(
        70.0, 6.0, 98.0, 38.0, resolution_m=1.0
    )
    assert width > 0
    assert height > 0
    # Capping is applied at the download_lulc_geotiff level, not here


# ---------------------------------------------------------------------------
# Date/period validation tests
# ---------------------------------------------------------------------------

def test_download_invalid_period(bhuvan_client: BhuvanClient) -> None:
    """download_lulc_geotiff should raise for invalid period."""
    with pytest.raises(BhuvanDataNotAvailableError, match="not available"):
        bhuvan_client.download_lulc_geotiff(
            state_code="KL",
            period="1999-00",
            scale="50K",
            bbox=(76.0, 8.0, 77.0, 9.0),
        )


# ---------------------------------------------------------------------------
# Mocked API response tests
# ---------------------------------------------------------------------------

def test_download_lulc_geotiff_success(
    bhuvan_client: BhuvanClient, mock_geotiff_bytes: bytes
) -> None:
    """download_lulc_geotiff should return bytes on successful mocked response."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.content = mock_geotiff_bytes
    mock_response.headers = {"Content-Type": "image/geotiff"}
    mock_response.raise_for_status.return_value = None

    with patch.object(bhuvan_client.session, "get", return_value=mock_response):
        result = bhuvan_client.download_lulc_geotiff(
            state_code="KL",
            period="2011-12",
            scale="50K",
            bbox=(76.5, 9.5, 76.6, 9.6),
        )

    assert result == mock_geotiff_bytes


def test_download_lulc_404_raises_data_not_available(
    bhuvan_client: BhuvanClient,
) -> None:
    """download_lulc_geotiff should raise BhuvanDataNotAvailableError on 404."""
    mock_response = MagicMock()
    mock_response.status_code = 404
    mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError("404")

    with patch.object(bhuvan_client.session, "get", return_value=mock_response):
        with pytest.raises(BhuvanDataNotAvailableError):
            bhuvan_client.download_lulc_geotiff(
                state_code="KL",
                period="2011-12",
                scale="50K",
                bbox=(76.5, 9.5, 76.6, 9.6),
            )


def test_download_lulc_connection_error(bhuvan_client: BhuvanClient) -> None:
    """download_lulc_geotiff should raise BhuvanClientError on connection error."""
    with patch.object(
        bhuvan_client.session,
        "get",
        side_effect=requests.exceptions.ConnectionError("Network unreachable"),
    ):
        with pytest.raises(BhuvanClientError, match="connection error"):
            bhuvan_client.download_lulc_geotiff(
                state_code="KL",
                period="2011-12",
                scale="50K",
                bbox=(76.5, 9.5, 76.6, 9.6),
            )


def test_download_lulc_invalid_content_type(
    bhuvan_client: BhuvanClient,
) -> None:
    """download_lulc_geotiff should raise BhuvanClientError on non-GeoTIFF content."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.content = b"not a geotiff"
    mock_response.headers = {"Content-Type": "text/html"}
    mock_response.raise_for_status.return_value = None

    with patch.object(bhuvan_client.session, "get", return_value=mock_response):
        with pytest.raises(BhuvanClientError, match="unexpected content type"):
            bhuvan_client.download_lulc_geotiff(
                state_code="KL",
                period="2011-12",
                scale="50K",
                bbox=(76.5, 9.5, 76.6, 9.6),
            )


def test_get_lulc_legend_success(bhuvan_client: BhuvanClient) -> None:
    """get_lulc_legend should return parsed JSON on success."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {"Legend": [{"rules": []}]}

    with patch.object(bhuvan_client.session, "get", return_value=mock_response):
        result = bhuvan_client.get_lulc_legend(
            state_code="KL",
            period="2011-12",
            scale="50K",
        )

    assert result == {"Legend": [{"rules": []}]}


# ---------------------------------------------------------------------------
# Caching tests
# ---------------------------------------------------------------------------

def test_list_cached_responses_empty(bhuvan_client: BhuvanClient) -> None:
    """list_cached_responses should return empty list when no cache exists."""
    assert bhuvan_client.list_cached_responses() == []


def test_clear_cache(bhuvan_client: BhuvanClient) -> None:
    """clear_cache should return 0 when no cache files exist."""
    count = bhuvan_client.clear_cache()
    assert count == 0


# ---------------------------------------------------------------------------
# Utility tests
# ---------------------------------------------------------------------------

def test_get_data_dir(bhuvan_client: BhuvanClient) -> None:
    """get_data_dir should return the data directory path."""
    assert bhuvan_client.get_data_dir() == bhuvan_client.data_dir


def test_get_acquisition_checklist(bhuvan_client: BhuvanClient) -> None:
    """get_acquisition_checklist should return a valid checklist."""
    checklist = bhuvan_client.get_acquisition_checklist()
    assert "source" in checklist
    assert "portal_url" in checklist
    assert "wms_url" in checklist
    assert "contact_email" in checklist
    assert "steps" in checklist
    assert "available_products" in checklist
    assert "notes" in checklist
