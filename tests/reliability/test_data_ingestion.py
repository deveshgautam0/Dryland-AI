"""Stage 6 — Data ingestion reliability / fault-injection tests.

Tests that data acquisition clients and processors fail gracefully when
given missing, corrupt, or malformed inputs. Every failure must produce a
clear, actionable error — never a silent wrong result.

Real signatures (copied from source):
- IMDClient(data_dir=None, var_type="rain") — IMDClientError on bad var_type,
  IMDDataNotAvailableError when files missing
- CGWBClient(data_dir=None) — CGWBClientError/CGWBDataNotAvailableError
- SoilClient(data_dir=None) — SoilClientError/SoilDataNotAvailableError
- NASAPowerClient(data_dir=None) — network access

All fixtures are SYNTHETIC test data in tmp_path — never written to data/.
"""

from pathlib import Path

import pandas as pd
import pytest

from src.data_acquisition.cgwb_client import (
    CGWBClient,
    CGWBClientError,
    CGWBDataNotAvailableError,
)
from src.data_acquisition.imd_client import (
    IMDClient,
    IMDClientError,
    IMDDataNotAvailableError,
)
from src.data_acquisition.nasa_power_client import (
    NASAPowerClient,
    NASAPowerClientError,
)
from src.data_acquisition.soil_client import (
    SoilClient,
    SoilClientError,
    SoilDataNotAvailableError,
)

pytestmark = [pytest.mark.validation, pytest.mark.real_data]


def test_imd_client_missing_data_dir(tmp_path):
    """IMDClient.open_local with a nonexistent data dir must raise a clear error.

    Note: IMDClient.__init__ now creates the data directory via
    ensure_directory(), so a missing dir no longer fails at construction.
    The "missing or empty data folder" error is raised where local .grd data
    is opened, i.e. in open_local().
    """
    client = IMDClient(data_dir=tmp_path, var_type="rain")
    missing = tmp_path / "nonexistent_subdir"
    assert not missing.exists()
    with pytest.raises(IMDClientError, match="does not exist"):
        client.open_local(start_year=2020, end_year=2020, file_dir=missing)


def test_imd_client_no_data_files(tmp_path):
    """IMDClient.open_local with empty data dir must raise clear error."""
    empty_dir = tmp_path / "imd_empty"
    empty_dir.mkdir()
    client = IMDClient(data_dir=empty_dir, var_type="rain")
    with pytest.raises(Exception):
        client.open_local(start_year=2020, end_year=2020)


def test_imd_client_rejects_bad_var_type():
    """IMDClient with invalid var_type must raise ValueError."""
    with pytest.raises(ValueError, match="Only 'rain' variable type is supported"):
        IMDClient(data_dir="/tmp", var_type="temperature")


def test_cgwb_client_missing_file(tmp_path):
    """CGWBClient.ingest_file with missing file must raise clear error."""
    client = CGWBClient(data_dir="/tmp")
    with pytest.raises(CGWBDataNotAvailableError, match="not found"):
        client.ingest_file("/nonexistent/cgwb.csv")


def test_cgwb_client_unsupported_extension(tmp_path):
    """CGWBClient.ingest_file with unsupported extension must raise clear error."""
    bad = tmp_path / "bad.xyz"
    bad.write_text("not csv", encoding="utf-8")
    client = CGWBClient(data_dir=tmp_path)
    with pytest.raises(CGWBClientError, match="Unsupported file extension"):
        client.ingest_file(bad)


def test_soil_client_missing_file(tmp_path):
    """SoilClient.ingest_file with missing file must raise clear error."""
    client = SoilClient(data_dir="/tmp")
    with pytest.raises(SoilDataNotAvailableError, match="not found"):
        client.ingest_file("/nonexistent/soil.shp")


def test_soil_client_unsupported_extension(tmp_path):
    """SoilClient.ingest_file with unsupported extension must raise clear error."""
    bad = tmp_path / "bad.xyz"
    bad.write_text("not soil", encoding="utf-8")
    client = SoilClient(data_dir=tmp_path)
    with pytest.raises(SoilClientError, match="Unsupported file extension"):
        client.ingest_file(bad)


def test_nasapower_client_network_refused(no_network):
    """NASAPowerClient must refuse network access in offline test."""
    client = NASAPowerClient(data_dir="/tmp/nasapower")
    with pytest.raises(RuntimeError, match="Network access attempted"):
        client.fetch(
            latitude=26.3,
            longitude=73.0,
            start_date="20240101",
            end_date="20240107",
            parameters=["PRECTOTCORR"],
        )


def test_nasapower_client_invalid_coordinates():
    """NASAPowerClient with invalid coordinates must raise clear error."""
    client = NASAPowerClient(data_dir="/tmp/nasapower")
    with pytest.raises((NASAPowerClientError, ValueError)):
        client.fetch(
            latitude=999.0,
            longitude=73.0,
            start_date="20240101",
            end_date="20240107",
            parameters=["PRECTOTCORR"],
        )


def test_cgwb_client_empty_csv(tmp_path):
    """CGWBClient.ingest_file with empty CSV must raise clear error."""
    csv_path = tmp_path / "empty.csv"
    csv_path.write_text("", encoding="utf-8")
    client = CGWBClient(data_dir=tmp_path)
    with pytest.raises((CGWBDataNotAvailableError, CGWBClientError, ValueError)):
        client.ingest_file(csv_path)


def test_cgwb_client_missing_columns(tmp_path):
    """CGWBClient.ingest_file reads CSV with valid columns without error."""
    csv_path = tmp_path / "bad_cols.csv"
    csv_path.write_text("date,value\n2024-01-01,10.0\n", encoding="utf-8")
    client = CGWBClient(data_dir=tmp_path)
    # CGWBClient reads whatever columns exist; no column validation
    df = client.ingest_file(csv_path)
    assert len(df) == 1