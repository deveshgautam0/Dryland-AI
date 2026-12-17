"""Tests for the IMD data acquisition client (src/data_acquisition/imd_client.py).

All test fixtures are SYNTHETIC test data - they are NOT real IMD observations.
IMD data access is unverified (see docs/data_sources.md); no actual download
is attempted in these tests.
"""


from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
pytestmark = [pytest.mark.unit]

from src.data_acquisition.imd_client import (
    IMDClient,
    IMDClientError,
    IMDDataNotAvailableError,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def imd_client(tmp_path: Path) -> IMDClient:
    """Create an IMDClient pointing at a temp directory."""
    return IMDClient(data_dir=tmp_path / "imd", var_type="rain")


@pytest.fixture
def synthetic_grd_dir(tmp_path: Path) -> Path:
    """Create a synthetic directory structure mimicking IMD .grd storage.

    imdlib.open_data expects: <file_dir>/<var_type>/<year>.grd or similar.
    We create empty .grd files to test directory traversal without needing
    real IMD binary data.
    """
    rain_dir = tmp_path / "imd" / "rain"
    rain_dir.mkdir(parents=True)
    for yr in [2020, 2021, 2022]:
        (rain_dir / f"{yr}.grd").write_bytes(b"\x00" * 100)
    return tmp_path / "imd"


# ---------------------------------------------------------------------------
# Client initialization tests
# ---------------------------------------------------------------------------

def test_client_initialization_default_dir(tmp_path: Path) -> None:
    """IMDClient should initialize with the given data dir."""
    client = IMDClient(data_dir=tmp_path / "imd", var_type="rain")
    assert client.var_type == "rain"
    assert client.data_dir == tmp_path / "imd"


def test_client_initialization_custom_dir(tmp_path: Path) -> None:
    """IMDClient should accept a custom data directory."""
    client = IMDClient(data_dir=tmp_path / "custom_imd", var_type="rain")
    assert client.data_dir == tmp_path / "custom_imd"
    assert client.data_dir.exists()


def test_client_invalid_var_type() -> None:
    """IMDClient should reject non-rain variable types."""
    with pytest.raises(ValueError, match="Only 'rain' variable type is supported"):
        IMDClient(var_type="tmin")


# ---------------------------------------------------------------------------
# Date range validation tests
# ---------------------------------------------------------------------------

def test_validate_date_range_valid(imd_client: IMDClient) -> None:
    """validate_date_range should accept valid ranges."""
    assert imd_client.validate_date_range(2020, 2022) is None


def test_validate_date_range_start_after_end(imd_client: IMDClient) -> None:
    """validate_date_range should reject start > end."""
    with pytest.raises(ValueError, match="start_year.*must be <= end_year"):
        imd_client.validate_date_range(2022, 2020)


def test_validate_date_range_before_1901(imd_client: IMDClient) -> None:
    """validate_date_range should reject years before 1901."""
    with pytest.raises(ValueError, match="must be >= 1901"):
        imd_client.validate_date_range(1900, 2020)


def test_validate_date_range_future(imd_client: IMDClient) -> None:
    """validate_date_range should reject years in the future."""
    with pytest.raises(ValueError, match="must be <= current year"):
        imd_client.validate_date_range(2030, 2035)


# ---------------------------------------------------------------------------
# File listing tests
# ---------------------------------------------------------------------------

def test_list_available_files_empty(imd_client: IMDClient) -> None:
    """list_available_files should return empty list when no files exist."""
    files = imd_client.list_available_files()
    assert files == []


def test_list_available_files_with_grd(synthetic_grd_dir: Path) -> None:
    """list_available_files should find .grd files."""
    client = IMDClient(data_dir=synthetic_grd_dir, var_type="rain")
    files = client.list_available_files()
    assert len(files) == 3
    assert all(f.suffix == ".grd" for f in files)


# ---------------------------------------------------------------------------
# Download error handling tests
# ---------------------------------------------------------------------------

def test_download_raises_on_download_error(imd_client: IMDClient) -> None:
    """download should raise IMDClientError when imdlib raises DownloadError."""
    from imdlib import DownloadError

    with patch("src.data_acquisition.imd_client.imdlib.get_data") as mock_get:
        mock_get.side_effect = DownloadError("IMD server unreachable")

        with pytest.raises(IMDClientError, match="IMD server download failed"):
            imd_client.download(2020, 2022)


def test_download_raises_on_data_not_available(imd_client: IMDClient) -> None:
    """download should raise IMDDataNotAvailableError when data is unavailable."""
    from imdlib import DataNotAvailableError

    with patch("src.data_acquisition.imd_client.imdlib.get_data") as mock_get:
        mock_get.side_effect = DataNotAvailableError("No data for 2020-2022")

        with pytest.raises(IMDDataNotAvailableError):
            imd_client.download(2020, 2022)


def test_download_returns_imd_object(imd_client: IMDClient) -> None:
    """download should return the imdlib.IMD object on success."""
    mock_imd = MagicMock()

    with patch("src.data_acquisition.imd_client.imdlib.get_data") as mock_get:
        mock_get.return_value = mock_imd

        result = imd_client.download(2020, 2022)
        assert result is mock_imd
        mock_get.assert_called_once()


# ---------------------------------------------------------------------------
# Local open error handling tests
# ---------------------------------------------------------------------------

def test_open_local_directory_missing(imd_client: IMDClient) -> None:
    """open_local should raise IMDClientError when directory or files are missing."""
    with pytest.raises(IMDClientError, match="not found"):
        imd_client.open_local(2020, 2022)


def test_open_local_data_not_available(tmp_path: Path) -> None:
    """open_local should raise IMDDataNotAvailableError from imdlib."""
    from imdlib import DataNotAvailableError

    # Create the directory so it exists but imdlib raises DataNotAvailableError
    client = IMDClient(data_dir=tmp_path / "imd", var_type="rain")

    with patch("src.data_acquisition.imd_client.imdlib.open_data") as mock_open:
        mock_open.side_effect = DataNotAvailableError("No local data")

        with pytest.raises(IMDDataNotAvailableError):
            client.open_local(2020, 2022)


def test_open_local_returns_imd_object(tmp_path: Path) -> None:
    """open_local should return the imdlib.IMD object on success."""
    client = IMDClient(data_dir=tmp_path / "imd", var_type="rain")
    mock_imd = MagicMock()

    with patch("src.data_acquisition.imd_client.imdlib.open_data") as mock_open:
        mock_open.return_value = mock_imd

        result = client.open_local(2020, 2022)
        assert result is mock_imd


# ---------------------------------------------------------------------------
# get_data_dir test
# ---------------------------------------------------------------------------

def test_get_data_dir(imd_client: IMDClient) -> None:
    """get_data_dir should return the data directory path."""
    assert imd_client.get_data_dir() == imd_client.data_dir
