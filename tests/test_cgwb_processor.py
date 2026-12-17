"""Tests for the CGWB groundwater data processor (src/data_acquisition/cgwb_processor.py).

All test fixtures are SYNTHETIC test data - they are NOT real CGWB observations.
Tests cover:
- Data loading from CSV
- Water level validation
- Missing value identification
- Daily/monthly/annual aggregation
- Station statistics
- Spatial filtering
- Output saving (CSV, NetCDF)
- Metadata creation
- Invalid input handling
"""


from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
pytestmark = [pytest.mark.unit]
import xarray as xr

from src.data_acquisition.cgwb_processor import (
    CGWBProcessor,
    CGWBProcessorError,
)


# ---------------------------------------------------------------------------
# Fixtures: synthetic CGWB DataFrame
# ---------------------------------------------------------------------------

@pytest.fixture
def synthetic_cgwb_df() -> pd.DataFrame:
    """Create a synthetic CGWB groundwater DataFrame.

    This is SYNTHETIC test data - NOT real CGWB observations.
    Mimics CGWB quarterly groundwater level data structure.
    """
    dates = pd.date_range("2020-01-01", "2020-11-01", freq="QS-DEC")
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
        "water_level": [15.0 + i * 0.5 for i in range(n)],
    }

    df = pd.DataFrame(data)
    df.attrs["source"] = "CGWB"
    df.attrs["units"] = "meters"
    return df


@pytest.fixture
def processor(tmp_path: Path) -> CGWBProcessor:
    """Create a CGWBProcessor with a temp output dir."""
    return CGWBProcessor(output_dir=tmp_path / "cgwb_processed")


# ---------------------------------------------------------------------------
# Processor initialization
# ---------------------------------------------------------------------------

def test_processor_initialization(processor: CGWBProcessor, tmp_path: Path) -> None:
    """CGWBProcessor should initialize with correct output dir."""
    assert processor.output_dir == tmp_path / "cgwb_processed"
    assert processor.output_dir.exists()


# ---------------------------------------------------------------------------
# Load from client tests
# ---------------------------------------------------------------------------

def test_load_from_client(processor: CGWBProcessor, synthetic_cgwb_df: pd.DataFrame, tmp_path: Path) -> None:
    """load_from_client should load groundwater data from a CSV file."""
    csv_path = tmp_path / "cgwb_data.csv"
    synthetic_cgwb_df.to_csv(csv_path, index=False)

    df = processor.load_from_client(csv_path)
    assert len(df) == len(synthetic_cgwb_df)
    assert "water_level" in df.columns


def test_load_from_client_error(processor: CGWBProcessor) -> None:
    """load_from_client should raise CGWBProcessorError for missing file."""
    with pytest.raises(CGWBProcessorError, match="Could not load"):
        processor.load_from_client("nonexistent.csv")


# ---------------------------------------------------------------------------
# Validation tests
# ---------------------------------------------------------------------------

def test_validate_levels(processor: CGWBProcessor, synthetic_cgwb_df: pd.DataFrame) -> None:
    """validate_levels should return validation results."""
    result = processor.validate_levels(synthetic_cgwb_df)
    assert "valid" in result
    assert result["valid"] is True
    assert result["negative_values"] == 0


def test_validate_levels_missing_column(processor: CGWBProcessor) -> None:
    """validate_levels should handle missing water_level column."""
    df = pd.DataFrame({"date": pd.date_range("2020-01-01", periods=3)})
    result = processor.validate_levels(df)
    assert result["valid"] is False


# ---------------------------------------------------------------------------
# Missing value identification
# ---------------------------------------------------------------------------

def test_identify_missing(processor: CGWBProcessor, synthetic_cgwb_df: pd.DataFrame) -> None:
    """identify_missing should return per-column missing statistics."""
    stats = processor.identify_missing(synthetic_cgwb_df)
    assert "water_level" in stats
    assert "date" in stats


# ---------------------------------------------------------------------------
# Aggregation tests
# ---------------------------------------------------------------------------

def test_daily_levels(processor: CGWBProcessor, synthetic_cgwb_df: pd.DataFrame) -> None:
    """daily_levels should return the DataFrame unchanged."""
    result = processor.daily_levels(synthetic_cgwb_df)
    assert len(result) == len(synthetic_cgwb_df)
    assert "water_level" in result.columns


def test_monthly_levels(processor: CGWBProcessor, synthetic_cgwb_df: pd.DataFrame) -> None:
    """monthly_levels should aggregate daily to monthly."""
    result = processor.monthly_levels(synthetic_cgwb_df)
    assert "water_level_mean_m" in result.columns
    assert "water_level_min_m" in result.columns
    assert "water_level_max_m" in result.columns
    assert "n_observations" in result.columns


def test_annual_levels(processor: CGWBProcessor, synthetic_cgwb_df: pd.DataFrame) -> None:
    """annual_levels should aggregate to annual."""
    result = processor.annual_levels(synthetic_cgwb_df)
    assert "water_level_mean_m" in result.columns
    assert len(result) == 1  # All data in 2020


def test_aggregation_missing_columns(processor: CGWBProcessor) -> None:
    """Aggregation should raise when required columns missing."""
    df = pd.DataFrame({"date": pd.date_range("2020-01-01", periods=3)})
    with pytest.raises(CGWBProcessorError, match="water_level"):
        processor.monthly_levels(df)


# ---------------------------------------------------------------------------
# Station statistics tests
# ---------------------------------------------------------------------------

def test_station_statistics(processor: CGWBProcessor, synthetic_cgwb_df: pd.DataFrame) -> None:
    """station_statistics should compute per-station stats."""
    result = processor.station_statistics(synthetic_cgwb_df)
    assert "station_name" in result.columns
    assert "mean_water_level_m" in result.columns
    assert len(result) == len(synthetic_cgwb_df["station_name"].unique())


def test_station_statistics_missing_column(processor: CGWBProcessor, synthetic_cgwb_df: pd.DataFrame) -> None:
    """station_statistics should raise when station_name missing."""
    df = synthetic_cgwb_df.drop(columns=["station_name"])
    with pytest.raises(CGWBProcessorError, match="station_name"):
        processor.station_statistics(df)


# ---------------------------------------------------------------------------
# Spatial filtering tests
# ---------------------------------------------------------------------------

def test_stations_within_bbox(processor: CGWBProcessor, synthetic_cgwb_df: pd.DataFrame) -> None:
    """stations_within_bbox should return a filtered subset."""
    filtered = processor.stations_within_bbox(
        synthetic_cgwb_df,
        lat_min=26.0, lat_max=26.1,
        lon_min=73.0, lon_max=73.1,
    )
    assert len(filtered) <= len(synthetic_cgwb_df)


# ---------------------------------------------------------------------------
# Unique stations test
# ---------------------------------------------------------------------------

def test_unique_stations(processor: CGWBProcessor, synthetic_cgwb_df: pd.DataFrame) -> None:
    """unique_stations should extract unique station metadata."""
    result = processor.unique_stations(synthetic_cgwb_df)
    assert "station_name" in result.columns
    assert "latitude" in result.columns
    assert "longitude" in result.columns


# ---------------------------------------------------------------------------
# Output saving tests
# ---------------------------------------------------------------------------

def test_save_csv(processor: CGWBProcessor, synthetic_cgwb_df: pd.DataFrame) -> None:
    """save_csv should write a CSV file."""
    out_path = processor.save_csv(synthetic_cgwb_df, "test_cgwb.csv")
    assert out_path.exists()
    assert out_path.suffix == ".csv"

    df_read = pd.read_csv(out_path)
    assert "water_level" in df_read.columns


def test_to_xarray(processor: CGWBProcessor, synthetic_cgwb_df: pd.DataFrame) -> None:
    """to_xarray should convert DataFrame to xarray Dataset."""
    ds = processor.to_xarray(synthetic_cgwb_df)
    assert isinstance(ds, xr.Dataset)
    assert "water_level" in ds.data_vars


def test_save_netcdf(processor: CGWBProcessor, synthetic_cgwb_df: pd.DataFrame) -> None:
    """save_netcdf should write a NetCDF file."""
    ds = processor.to_xarray(synthetic_cgwb_df)
    out_path = processor.save_netcdf(ds, "test_cgwb.nc")
    assert out_path.exists()
    assert out_path.suffix == ".nc"

    ds_read = xr.open_dataset(out_path)
    assert "water_level" in ds_read.data_vars
    ds_read.close()


# ---------------------------------------------------------------------------
# Metadata tests
# ---------------------------------------------------------------------------

def test_create_metadata(processor: CGWBProcessor, tmp_path: Path) -> None:
    """create_metadata should return a valid DatasetMetadata."""
    test_file = tmp_path / "test.csv"
    test_file.write_bytes(b"dummy")

    meta = processor.create_metadata(
        file_path=test_file,
        source="CGWB",
        dataset_name="Test groundwater data",
        time_coverage_start="2020-01-01",
        time_coverage_end="2020-12-31",
        state="RAJASTHAN",
        n_stations=10,
    )
    assert meta.source == "CGWB"
    assert meta.crs == "EPSG:4326"
    assert meta.units == "meters"


def test_save_metadata(processor: CGWBProcessor, tmp_path: Path) -> None:
    """save_metadata should write a .meta.json file."""
    test_file = tmp_path / "test.csv"
    test_file.write_bytes(b"dummy")

    meta = processor.create_metadata(
        file_path=test_file,
        source="CGWB",
        dataset_name="Test groundwater data",
    )
    meta_path = processor.save_metadata(test_file, meta)
    assert meta_path.exists()
    assert meta_path.name == "test.csv.meta.json"

    from src.utils.metadata import DatasetMetadata
    loaded = DatasetMetadata.from_json(meta_path.read_text())
    assert loaded.source == "CGWB"
