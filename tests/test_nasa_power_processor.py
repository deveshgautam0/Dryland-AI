"""Tests for the NASA POWER data processor (src/data_acquisition/nasa_power_processor.py).

All test fixtures are SYNTHETIC test data - they are NOT real NASA POWER observations.
Tests cover:
- JSON response parsing
- Date conversion
- Missing-value identification
- Unit validation
- Daily/monthly/annual aggregation
- ET conversion (W/m² to mm/day)
- Invalid input handling
- Output saving (CSV, NetCDF)
- Metadata creation
"""


from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pandas as pd
import pytest
pytestmark = [pytest.mark.unit]
import xarray as xr

from src.data_acquisition.nasa_power_processor import (
    NASAPowerProcessor,
    NASAPowerProcessorError,
    convert_evptrns_to_mm_day,
    LATENT_HEAT_VAPORIZATION,
    WATER_DENSITY,
    SECONDS_PER_DAY,
)


# ---------------------------------------------------------------------------
# Fixtures: synthetic NASA POWER DataFrame
# ---------------------------------------------------------------------------

@pytest.fixture
def synthetic_nasa_df() -> pd.DataFrame:
    """Create a synthetic NASA POWER DataFrame.

    This is SYNTHETIC test data - NOT real NASA POWER observations.
    Mimics parsed API response: datetime index, parameter columns in mm/day,
    °C, %, m/s, W/m², etc. Includes NaN values for missing-data tests.
    """
    dates = pd.date_range("2020-01-01", "2020-01-10", freq="D")
    n = len(dates)
    rng = np.random.RandomState(42)

    data = {
        "PRECTOTCORR": rng.gamma(0.3, 3.0, n),
        "EVLAND": rng.uniform(0, 5, n),
        "EVPTRNS": rng.uniform(50, 300, n),
        "T2M": rng.normal(25, 5, n),
        "T2M_MAX": None,
        "T2M_MIN": None,
        "RH2M": rng.uniform(30, 80, n),
        "WS2M": rng.uniform(1, 8, n),
        "ALLSKY_SFC_SW_DWN": rng.uniform(100, 350, n),
        "PS": rng.normal(95, 5, n),
        "QV2M": rng.uniform(0.01, 0.02, n),
    }
    data["T2M_MAX"] = data["T2M"] + rng.uniform(2, 6, n)
    data["T2M_MIN"] = data["T2M"] - rng.uniform(2, 6, n)

    # Inject missing values (~10%)
    for param in data:
        mask = rng.random(n) < 0.10
        data[param][mask] = np.nan

    df = pd.DataFrame(data, index=dates)
    df.index.name = "date"
    df.attrs["latitude"] = 26.0
    df.attrs["longitude"] = 73.0
    df.attrs["source"] = "NASA POWER"
    df.attrs["api_endpoint"] = "https://power.larc.nasa.gov/api/temporal/daily/point"
    df.attrs["retrieval_date"] = "2026-12-13T00:00:00+00:00"
    df.attrs["parameters"] = list(data.keys())
    return df


@pytest.fixture
def processor(tmp_path: Path) -> NASAPowerProcessor:
    """Create an NASAPowerProcessor with a temp output dir."""
    from src.data_acquisition.nasa_power_client import NASAPowerClient

    client = NASAPowerClient(data_dir=tmp_path / "nasa_raw")
    return NASAPowerProcessor(client=client, output_dir=tmp_path / "nasa_processed")


# ---------------------------------------------------------------------------
# Processor initialization
# ---------------------------------------------------------------------------

def test_processor_initialization(processor: NASAPowerProcessor, tmp_path: Path) -> None:
    """NASPowerProcessor should initialize with correct output dir."""
    assert processor.output_dir == tmp_path / "nasa_processed"
    assert processor.output_dir.exists()


# ------------------------------------------------------------------
# Parse response tests
# ------------------------------------------------------------------

def test_parse_response(processor: NASAPowerProcessor) -> None:
    """parse_response should convert NASA POWER JSON to DataFrame."""
    raw = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [73.0, 26.0]},
                "properties": {
                    "parameter": {
                        "PRECTOTCORR": {"20200101": 0.0, "20200102": 5.2},
                        "T2M": {"20200101": 15.5, "20200102": 16.1},
                        "EVPTRNS": {"20200101": 100.0, "20200102": 120.0},
                    }
                },
            }
        ],
    }

    df = processor.parse_response(raw)
    assert isinstance(df, pd.DataFrame)
    assert "PRECTOTCORR" in df.columns
    assert "T2M" in df.columns
    assert "EVPTRNS" in df.columns
    assert len(df) == 2
    assert df.attrs["latitude"] == 26.0
    assert df.attrs["longitude"] == 73.0


def test_parse_response_missing_values_converted(processor: NASAPowerProcessor) -> None:
    """parse_response should convert -999 to NaN."""
    raw = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [73.0, 26.0]},
                "properties": {
                    "parameter": {
                        "PRECTOTCORR": {"20200101": -999, "20200102": 5.2},
                        "T2M": {"20200101": 15.5, "20200102": 16.1},
                    }
                },
            }
        ],
    }

    df = processor.parse_response(raw)
    assert pd.isna(df.loc["2020-01-01", "PRECTOTCORR"])
    assert df.loc["2020-01-02", "PRECTOTCORR"] == 5.2


def test_parse_response_empty(processor: NASAPowerProcessor) -> None:
    """parse_response should raise on empty response."""
    with pytest.raises(NASAPowerProcessorError, match="empty"):
        processor.parse_response({"features": []})


def test_parse_response_no_parameters(processor: NASAPowerProcessor) -> None:
    """parse_response should raise on response with no parameter data."""
    raw = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [73.0, 26.0]},
                "properties": {"parameter": {}},
            }
        ],
    }
    with pytest.raises(NASAPowerProcessorError, match="no parameter data"):
        processor.parse_response(raw)


# ------------------------------------------------------------------
# Unit validation tests
# ------------------------------------------------------------------

def test_validate_units(synthetic_nasa_df: pd.DataFrame) -> None:
    """validate_units should return unit info for each parameter."""
    units = NASAPowerProcessor.validate_units(synthetic_nasa_df)
    assert "PRECTOTCORR" in units
    assert "EVPTRNS" in units
    assert units["EVPTRNS"]["unit"] == "W/m²"
    assert units["PRECTOTCORR"]["unit"] == "mm/day"


# ------------------------------------------------------------------
# ET conversion tests
# ------------------------------------------------------------------

def test_convert_evptrns_to_mm_day() -> None:
    """convert_evptrns_to_mm_day should convert W/m² to mm/day."""
    # 1 W/m² = 86400 / (2.45e6 * 1000) mm/day ≈ 0.0353 mm/day
    result = convert_evptrns_to_mm_day(100.0)
    expected = 100.0 * SECONDS_PER_DAY / (LATENT_HEAT_VAPORIZATION * WATER_DENSITY)
    assert abs(result - expected) < 1e-10
    assert result > 0  # positive flux -> positive ET


def test_convert_evptrns_zero() -> None:
    """convert_evptrns_to_mm_day should return 0 for zero flux."""
    assert convert_evptrns_to_mm_day(0.0) == 0.0


def test_convert_evptrns_array() -> None:
    """convert_evptrns_to_mm_day should work with numpy arrays."""
    arr = np.array([100.0, 200.0, 300.0])
    result = convert_evptrns_to_mm_day(arr)
    assert len(result) == 3
    assert np.all(result > 0)


# ------------------------------------------------------------------
# Aggregation tests
# ------------------------------------------------------------------

def test_daily_data(synthetic_nasa_df: pd.DataFrame, processor: NASAPowerProcessor) -> None:
    """daily_data should return a copy of the input DataFrame."""
    result = processor.daily_data(synthetic_nasa_df)
    assert len(result) == len(synthetic_nasa_df)
    assert "PRECTOTCORR" in result.columns


def test_monthly_aggregation(synthetic_nasa_df: pd.DataFrame, processor: NASAPowerProcessor) -> None:
    """monthly_aggregation should aggregate daily to monthly."""
    result = processor.monthly_aggregation(synthetic_nasa_df)
    assert "PRECTOTCORR_mm_month" in result.columns
    assert "T2M_mean_C" in result.columns
    assert "EVPTRNS_mean_W_m2" in result.columns
    # Monthly should have fewer or equal rows than daily
    assert len(result) <= len(synthetic_nasa_df)


def test_annual_aggregation(synthetic_nasa_df: pd.DataFrame, processor: NASAPowerProcessor) -> None:
    """annual_aggregation should aggregate daily to annual."""
    result = processor.annual_aggregation(synthetic_nasa_df)
    assert "PRECTOTCORR_mm_year" in result.columns
    assert len(result) <= len(synthetic_nasa_df)


# ------------------------------------------------------------------
# Missing value identification
# ------------------------------------------------------------------

def test_identify_missing(synthetic_nasa_df: pd.DataFrame, processor: NASAPowerProcessor) -> None:
    """identify_missing should return per-parameter missing statistics."""
    stats = processor.identify_missing(synthetic_nasa_df)
    assert "PRECTOTCORR" in stats
    assert "T2M" in stats
    assert "missing_values" in stats["PRECTOTCORR"]
    assert "missing_percentage" in stats["PRECTOTCORR"]
    assert stats["PRECTOTCORR"]["missing_values"] > 0  # we injected NaN


def test_identify_missing_no_missing(processor: NASAPowerProcessor) -> None:
    """identify_missing should report 0 missing when no NaN values."""
    dates = pd.date_range("2020-01-01", "2020-01-05", freq="D")
    df = pd.DataFrame({"PRECTOTCORR": [1.0, 2.0, 3.0, 4.0, 5.0]}, index=dates)
    stats = processor.identify_missing(df)
    assert stats["PRECTOTCORR"]["missing_values"] == 0
    assert stats["PRECTOTCORR"]["missing_percentage"] == 0.0


# ------------------------------------------------------------------
# Output saving tests
# ------------------------------------------------------------------

def test_save_csv(processor: NASAPowerProcessor, synthetic_nasa_df: pd.DataFrame) -> None:
    """save_csv should write a CSV file."""
    out_path = processor.save_csv(synthetic_nasa_df, "test_daily.csv")
    assert out_path.exists()
    assert out_path.suffix == ".csv"

    # Verify it can be read back
    df_read = pd.read_csv(out_path, index_col=0, parse_dates=True)
    assert "PRECTOTCORR" in df_read.columns


def test_to_xarray(processor: NASAPowerProcessor, synthetic_nasa_df: pd.DataFrame) -> None:
    """to_xarray should convert DataFrame to xarray Dataset."""
    ds = processor.to_xarray(synthetic_nasa_df)
    assert isinstance(ds, xr.Dataset)
    assert "PRECTOTCORR" in ds.data_vars
    # pandas to_xarray preserves the index name ("date" in this case)
    assert "date" in ds.dims or "time" in ds.dims


def test_save_netcdf(processor: NASAPowerProcessor, synthetic_nasa_df: pd.DataFrame) -> None:
    """save_netcdf should write a NetCDF file."""
    ds = processor.to_xarray(synthetic_nasa_df)
    out_path = processor.save_netcdf(ds, "test_daily.nc")
    assert out_path.exists()
    assert out_path.suffix == ".nc"

    # Verify it can be read back
    ds_read = xr.open_dataset(out_path)
    assert "PRECTOTCORR" in ds_read.data_vars
    ds_read.close()


# ------------------------------------------------------------------
# Metadata tests
# ------------------------------------------------------------------

def test_create_metadata(processor: NASAPowerProcessor, tmp_path: Path) -> None:
    """create_metadata should return a valid DatasetMetadata."""
    test_file = tmp_path / "test.nc"
    test_file.write_bytes(b"dummy")

    meta = processor.create_metadata(
        file_path=test_file,
        source="NASA POWER",
        dataset_name="Test NASA POWER data",
        time_coverage_start="2020-01-01",
        time_coverage_end="2020-01-10",
        latitude=26.0,
        longitude=73.0,
    )
    assert meta.source == "NASA POWER"
    assert meta.crs == "EPSG:4326"
    assert meta.spatial_resolution == "0.5 x 0.625 degree"


def test_save_metadata(processor: NASAPowerProcessor, tmp_path: Path) -> None:
    """save_metadata should write a .meta.json file."""
    test_file = tmp_path / "test.nc"
    test_file.write_bytes(b"dummy")

    meta = processor.create_metadata(
        file_path=test_file,
        source="NASA POWER",
        dataset_name="Test NASA POWER data",
        time_coverage_start="2020-01-01",
        time_coverage_end="2020-01-10",
    )
    meta_path = processor.save_metadata(test_file, meta)
    assert meta_path.exists()
    assert meta_path.name == "test.nc.meta.json"

    # Verify it can be read back
    from src.utils.metadata import DatasetMetadata
    loaded = DatasetMetadata.from_json(meta_path.read_text())
    assert loaded.source == "NASA POWER"
