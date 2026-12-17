"""Tests for the CGWB groundwater data client (src/data_acquisition/cgwb_client.py).

All test fixtures are SYNTHETIC test data - they are NOT real CGWB observations.
CGWB data access is unverified (see docs/data_sources.md); no actual download
is attempted in these tests.
"""


from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
pytestmark = [pytest.mark.unit]

from src.data_acquisition.cgwb_client import (
    CGWBClient,
    CGWBClientError,
    CGWBDataNotAvailableError,
)


# ---------------------------------------------------------------------------
# Fixtures: synthetic CGWB DataFrame
# ---------------------------------------------------------------------------

@pytest.fixture
def cgwb_client(tmp_path: Path) -> CGWBClient:
    """Create a CGWBClient pointing at a temp directory."""
    return CGWBClient(data_dir=tmp_path / "cgwb")


@pytest.fixture
def synthetic_cgwb_df() -> pd.DataFrame:
    """Create a synthetic CGWB groundwater DataFrame.

    This is SYNTHETIC test data - NOT real CGWB observations.
    Mimics CGWB quarterly groundwater level data structure.
    """
    dates = pd.date_range("2020-01-01", "2020-11-01", freq="QS-DEC")  # quarterly
    n = len(dates)

    data = {
        "date": dates,
        "station_name": [f"Well_{i:03d}" for i in range(n)],
        "station_code": [f"ST{i:04d}" for i in range(n)],
        "state": ["RAJASTHAN"] * n,
        "district": ["JODHPUR"] * n,
        "latitude": [26.0 + i * 0.1 for i in range(n)],
        "longitude": [73.0 + i * 0.1 for i in range(n)],
        "basin": ["LUNI"] * n,
        "sub_basin": ["LUNI_B1"] * n,
        "water_level": [15.0 + i * 0.5 for i in range(n)],  # meters depth
    }

    df = pd.DataFrame(data)
    df.attrs["source"] = "CGWB"
    df.attrs["units"] = "meters"
    return df


# ---------------------------------------------------------------------------
# Client initialization tests
# ---------------------------------------------------------------------------

def test_client_initialization(cgwb_client: CGWBClient) -> None:
    """CGWBClient should initialize with correct data directory."""
    assert cgwb_client.data_dir.exists()


def test_expected_columns(cgwb_client: CGWBClient) -> None:
    """CGWBClient should define expected column names."""
    assert "date" in CGWBClient.EXPECTED_COLUMNS
    assert "water_level" in CGWBClient.EXPECTED_COLUMNS
    assert "station_name" in CGWBClient.EXPECTED_COLUMNS


# ---------------------------------------------------------------------------
# File discovery tests
# ---------------------------------------------------------------------------

def test_list_available_files_empty(cgwb_client: CGWBClient) -> None:
    """list_available_files should return empty list when no files exist."""
    files = cgwb_client.list_available_files()
    assert files == []


# ---------------------------------------------------------------------------
# Ingestion tests
# ---------------------------------------------------------------------------

def test_ingest_file_not_found(cgwb_client: CGWBClient) -> None:
    """ingest_file should raise CGWBDataNotAvailableError for missing file."""
    with pytest.raises(CGWBDataNotAvailableError, match="not found"):
        cgwb_client.ingest_file("nonexistent.csv")


def test_ingest_unsupported_format(cgwb_client: CGWBClient, tmp_path: Path) -> None:
    """ingest_file should raise CGWBClientError for unsupported format."""
    unsupported = tmp_path / "test.shp"
    unsupported.write_bytes(b"dummy")
    with pytest.raises(CGWBClientError, match="Unsupported file extension"):
        cgwb_client.ingest_file(unsupported)


def test_ingest_csv(synthetic_cgwb_df: pd.DataFrame, cgwb_client: CGWBClient, tmp_path: Path) -> None:
    """ingest_file should read a CSV file."""
    csv_path = tmp_path / "cgwb_data.csv"
    synthetic_cgwb_df.to_csv(csv_path, index=False)

    df = cgwb_client.ingest_file(csv_path)
    assert len(df) == len(synthetic_cgwb_df)
    assert "water_level" in df.columns
    assert "date" in df.columns


def test_ingest_csv_date_parsing(synthetic_cgwb_df: pd.DataFrame, cgwb_client: CGWBClient, tmp_path: Path) -> None:
    """ingest_file should parse dates when requested."""
    csv_path = tmp_path / "cgwb_data.csv"
    synthetic_cgwb_df.to_csv(csv_path, index=False)

    df = cgwb_client.ingest_file(csv_path, parse_dates=True)
    assert pd.api.types.is_datetime64_any_dtype(df["date"])


def test_ingest_empty_csv(cgwb_client: CGWBClient, tmp_path: Path) -> None:
    """ingest_file should raise CGWBDataNotAvailableError for empty CSV."""
    csv_path = tmp_path / "empty.csv"
    pd.DataFrame().to_csv(csv_path, index=False)
    with pytest.raises(CGWBDataNotAvailableError, match="is empty"):
        cgwb_client.ingest_file(csv_path)


# ---------------------------------------------------------------------------
# Column standardization tests
# ---------------------------------------------------------------------------

def test_standardize_columns(synthetic_cgwb_df: pd.DataFrame) -> None:
    """_standardize_columns should map column names consistently."""
    df = synthetic_cgwb_df.copy()
    # Rename columns to non-standard names
    df = df.rename(columns={
        "date": "observation_date",
        "water_level": "depth_to_water_level",
        "station_name": "well_name",
    })

    result = CGWBClient._standardize_columns(df)
    assert "date" in result.columns
    assert "water_level" in result.columns


# ---------------------------------------------------------------------------
# Inspection tests
# ---------------------------------------------------------------------------

def test_inspect_columns(synthetic_cgwb_df: pd.DataFrame) -> None:
    """inspect_columns should return column inspection results."""
    info = CGWBClient.inspect_columns(synthetic_cgwb_df)
    assert info["num_records"] == len(synthetic_cgwb_df)
    assert "water_level" in info["columns"]
    assert "column_details" in info


def test_identify_missing_values(synthetic_cgwb_df: pd.DataFrame) -> None:
    """identify_missing_values should return per-column missing statistics."""
    stats = CGWBClient.identify_missing_values(synthetic_cgwb_df)
    assert "water_level" in stats
    assert stats["water_level"]["missing_values"] == 0


def test_identify_missing_values_with_nan(synthetic_cgwb_df: pd.DataFrame) -> None:
    """identify_missing_values should count NaN values correctly."""
    df = synthetic_cgwb_df.copy()
    df.loc[0, "water_level"] = float("nan")
    stats = CGWBClient.identify_missing_values(df)
    assert stats["water_level"]["missing_values"] == 1


# ---------------------------------------------------------------------------
# Filtering tests
# ---------------------------------------------------------------------------

def test_filter_by_state(synthetic_cgwb_df: pd.DataFrame) -> None:
    """filter_by_state should return rows matching the state."""
    filtered = CGWBClient.filter_by_state(synthetic_cgwb_df, "RAJASTHAN")
    assert len(filtered) == len(synthetic_cgwb_df)
    assert all(filtered["state"] == "RAJASTHAN")


def test_filter_by_date_range(synthetic_cgwb_df: pd.DataFrame) -> None:
    """filter_by_date_range should return rows within the date range."""
    # Parse dates first
    df = synthetic_cgwb_df.copy()
    df["date"] = pd.to_datetime(df["date"])

    filtered = CGWBClient.filter_by_date_range(
        df, start_date="2020-02-01", end_date="2020-08-01"
    )
    assert len(filtered) < len(synthetic_cgwb_df)
    assert all(filtered["date"] >= pd.Timestamp("2020-02-01"))
    assert all(filtered["date"] <= pd.Timestamp("2020-08-01"))


def test_filter_by_location(synthetic_cgwb_df: pd.DataFrame) -> None:
    """filter_by_location should return rows within the bounding box."""
    filtered = CGWBClient.filter_by_location(
        synthetic_cgwb_df,
        lat_min=26.0, lat_max=26.1,
        lon_min=73.0, lon_max=73.1,
    )
    assert len(filtered) <= len(synthetic_cgwb_df)
    assert all(filtered["latitude"] >= 26.0)
    assert all(filtered["latitude"] <= 26.1)


def test_filter_missing_columns(synthetic_cgwb_df: pd.DataFrame) -> None:
    """Filter methods should raise when required columns are missing."""
    df_no_state = synthetic_cgwb_df.drop(columns=["state"])
    with pytest.raises(CGWBClientError, match="state"):
        CGWBClient.filter_by_state(df_no_state, "RAJASTHAN")


# ---------------------------------------------------------------------------
# Water level validation tests
# ---------------------------------------------------------------------------

def test_validate_water_levels(synthetic_cgwb_df: pd.DataFrame) -> None:
    """validate_water_levels should return validation results."""
    result = CGWBClient.validate_water_levels(synthetic_cgwb_df)
    assert result["valid"] is True
    assert result["negative_values"] == 0
    assert result["total_values"] == len(synthetic_cgwb_df)


def test_validate_water_levels_negative(synthetic_cgwb_df: pd.DataFrame) -> None:
    """validate_water_levels should detect negative values."""
    df = synthetic_cgwb_df.copy()
    df.loc[0, "water_level"] = -5.0
    result = CGWBClient.validate_water_levels(df)
    assert result["valid"] is False
    assert result["negative_values"] == 1


def test_validate_water_levels_missing_column(synthetic_cgwb_df: pd.DataFrame) -> None:
    """validate_water_levels should handle missing column."""
    df = synthetic_cgwb_df.drop(columns=["water_level"])
    result = CGWBClient.validate_water_levels(df)
    assert result["valid"] is False


# ---------------------------------------------------------------------------
# Acquisition checklist tests
# ---------------------------------------------------------------------------

def test_get_acquisition_checklist(cgwb_client: CGWBClient) -> None:
    """get_acquisition_checklist should return a valid checklist."""
    checklist = cgwb_client.get_acquisition_checklist()
    assert "source" in checklist
    assert "portal_url" in checklist
    assert "steps" in checklist
    assert "available_datasets" in checklist
    assert "notes" in checklist

    # Verify genuine measurements warning
    notes_text = " ".join(checklist["notes"])
    assert "GENUINE MEASUREMENTS" in notes_text


# ---------------------------------------------------------------------------
# get_data_dir test
# ---------------------------------------------------------------------------

def test_get_data_dir(cgwb_client: CGWBClient) -> None:
    """get_data_dir should return the data directory path."""
    assert cgwb_client.get_data_dir() == cgwb_client.data_dir
