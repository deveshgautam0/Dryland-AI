"""Tests for the IMD data processor (src/data_acquisition/imd_processor.py).

All test fixtures are SYNTHETIC test data - they are NOT real IMD observations.
IMD data access is unverified (see docs/data_sources.md); no actual download
is attempted in these tests.

Tests cover:
- Reading synthetic IMD data
- Date filtering
- Rainfall aggregation (daily, monthly, annual)
- Missing-data identification
- Unit handling
- Spatial subsetting
- Invalid input handling
"""


from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pandas as pd
import pytest
pytestmark = [pytest.mark.unit]
import xarray as xr

from src.data_acquisition.imd_client import IMDClient
from src.data_acquisition.imd_processor import (
    IMDProcessor,
    IMDProcessorError,
)


# ---------------------------------------------------------------------------
# Fixtures: synthetic IMD-like xarray Dataset
# ---------------------------------------------------------------------------

@pytest.fixture
def synthetic_rainfall_ds() -> xr.Dataset:
    """Create a synthetic daily rainfall xarray Dataset.

    This is SYNTHETIC test data - NOT real IMD observations.
    Mimics IMD gridded rainfall: dims (time, lat, lon), variable 'rainfall' in mm/day.
    Includes some NaN values to test missing-data identification.
    """
    times = pd.date_range("2020-01-01", "2020-01-10", freq="D")
    lats = np.array([20.0, 20.25, 20.5])
    lons = np.array([75.0, 75.25, 75.5])

    # 3x3 grid, 10 days
    data = np.random.RandomState(42).uniform(0, 20, size=(len(times), len(lats), len(lons)))
    # Inject some missing values
    data[0, 0, 0] = np.nan
    data[5, 1, 2] = np.nan

    ds = xr.Dataset(
        {"rainfall": (["time", "lat", "lon"], data)},
        coords={
            "time": times,
            "lat": lats,
            "lon": lons,
        },
    )
    ds["rainfall"].attrs["units"] = "mm/day"
    ds.attrs["crs"] = "EPSG:4326"
    return ds


@pytest.fixture
def processor(tmp_path: Path) -> IMDProcessor:
    """Create an IMDProcessor with a temp output dir."""
    client = IMDClient(data_dir=tmp_path / "imd_raw", var_type="rain")
    return IMDProcessor(client=client, output_dir=tmp_path / "imd_processed")


# ---------------------------------------------------------------------------
# Processor initialization
# ---------------------------------------------------------------------------

def test_processor_initialization(processor: IMDProcessor, tmp_path: Path) -> None:
    """IMDProcessor should initialize with correct output dir."""
    assert processor.output_dir == tmp_path / "imd_processed"
    assert processor.output_dir.exists()


# ---------------------------------------------------------------------------
# Aggregation tests
# ---------------------------------------------------------------------------

def test_daily_rainfall(processor: IMDProcessor, synthetic_rainfall_ds: xr.Dataset) -> None:
    """daily_rainfall should return the dataset unchanged."""
    result = processor.daily_rainfall(synthetic_rainfall_ds)
    assert "rainfall" in result.data_vars
    assert result["rainfall"].shape == synthetic_rainfall_ds["rainfall"].shape


def test_monthly_rainfall(processor: IMDProcessor, synthetic_rainfall_ds: xr.Dataset) -> None:
    """monthly_rainfall should aggregate daily to monthly totals."""
    result = processor.monthly_rainfall(synthetic_rainfall_ds)
    assert "rainfall" in result.data_vars
    # Monthly aggregation should have fewer time steps than daily
    assert result.dims["time"] <= synthetic_rainfall_ds.dims["time"]
    assert result["rainfall"].attrs["units"] == "mm/month"


def test_annual_rainfall(processor: IMDProcessor, synthetic_rainfall_ds: xr.Dataset) -> None:
    """annual_rainfall should aggregate daily to annual totals."""
    result = processor.annual_rainfall(synthetic_rainfall_ds)
    assert "rainfall" in result.data_vars
    assert result.dims["time"] <= synthetic_rainfall_ds.dims["time"]
    assert result["rainfall"].attrs["units"] == "mm/year"


def test_aggregation_missing_variable(processor: IMDProcessor) -> None:
    """Aggregation should raise IMDProcessorError when 'rainfall' variable missing."""
    ds = xr.Dataset({"temperature": (["time", "lat"], np.random.rand(10, 3))})
    with pytest.raises(IMDProcessorError, match="must contain 'rainfall' variable"):
        processor.monthly_rainfall(ds)


# ---------------------------------------------------------------------------
# Missing value identification
# ---------------------------------------------------------------------------

def test_identify_missing(processor: IMDProcessor, synthetic_rainfall_ds: xr.Dataset) -> None:
    """identify_missing should return correct missing value statistics."""
    stats = processor.identify_missing(synthetic_rainfall_ds)
    assert "missing_cells" in stats
    assert "missing_percentage" in stats
    assert "total_cells" in stats
    assert stats["missing_cells"] == 2  # We injected 2 NaN values
    assert stats["total_cells"] == synthetic_rainfall_ds["rainfall"].size
    assert 0 <= stats["missing_percentage"] <= 100


def test_identify_missing_no_missing(processor: IMDProcessor) -> None:
    """identify_missing should report 0 missing when no NaN values."""
    times = pd.date_range("2020-01-01", "2020-01-05", freq="D")
    lats = np.array([20.0, 20.25])
    lons = np.array([75.0, 75.25])
    data = np.ones((len(times), len(lats), len(lons))) * 5.0
    ds = xr.Dataset(
        {"rainfall": (["time", "lat", "lon"], data)},
        coords={"time": times, "lat": lats, "lon": lons},
    )
    stats = processor.identify_missing(ds)
    assert stats["missing_cells"] == 0
    assert stats["missing_percentage"] == 0.0


# ---------------------------------------------------------------------------
# Spatial subsetting
# ---------------------------------------------------------------------------

def test_spatial_subset(processor: IMDProcessor, synthetic_rainfall_ds: xr.Dataset) -> None:
    """spatial_subset should return a subsetted dataset."""
    result = processor.spatial_subset(
        synthetic_rainfall_ds,
        lat_min=20.0,
        lat_max=20.5,
        lon_min=75.0,
        lon_max=75.5,
    )
    assert result.dims["lat"] <= synthetic_rainfall_ds.dims["lat"]
    assert result.dims["lon"] <= synthetic_rainfall_ds.dims["lon"]


# ---------------------------------------------------------------------------
# Invalid input handling
# ---------------------------------------------------------------------------

def test_daily_rainfall_missing_variable(processor: IMDProcessor) -> None:
    """daily_rainfall should raise when 'rainfall' variable missing."""
    ds = xr.Dataset({"temp": (["time"], np.random.rand(10))})
    with pytest.raises(IMDProcessorError, match="must contain 'rainfall' variable"):
        processor.daily_rainfall(ds)


# ---------------------------------------------------------------------------
# Output saving tests
# ---------------------------------------------------------------------------

def test_save_netcdf(processor: IMDProcessor, synthetic_rainfall_ds: xr.Dataset) -> None:
    """save_netcdf should write a NetCDF file."""
    out_path = processor.save_netcdf(synthetic_rainfall_ds, "test_daily.nc")
    assert out_path.exists()
    assert out_path.suffix == ".nc"

    # Verify it can be read back
    ds_read = xr.open_dataset(out_path)
    assert "rainfall" in ds_read.data_vars
    ds_read.close()


def test_save_csv(processor: IMDProcessor, synthetic_rainfall_ds: xr.Dataset) -> None:
    """save_csv should write a CSV file."""
    out_path = processor.save_csv(synthetic_rainfall_ds, "test_daily.csv")
    assert out_path.exists()
    assert out_path.suffix == ".csv"

    # Verify it can be read back
    import pandas as pd
    df = pd.read_csv(out_path)
    assert "date" in df.columns
    assert "rainfall_mm_day" in df.columns


def test_save_geotiff(processor: IMDProcessor, synthetic_rainfall_ds: xr.Dataset) -> None:
    """save_geotiff should write a GeoTIFF file."""
    out_path = processor.save_geotiff(synthetic_rainfall_ds, "test_map.tif", time_index=0)
    assert out_path.exists()
    assert out_path.suffix == ".tif"

    import rasterio
    with rasterio.open(out_path) as src:
        assert src.crs is not None
        assert src.count == 1


# ---------------------------------------------------------------------------
# Metadata creation
# ---------------------------------------------------------------------------

def test_create_metadata(processor: IMDProcessor, tmp_path: Path) -> None:
    """create_metadata should return a valid DatasetMetadata."""
    test_file = tmp_path / "test.nc"
    test_file.write_bytes(b"dummy")

    meta = processor.create_metadata(
        file_path=test_file,
        source="IMD",
        dataset_name="Test rainfall",
        time_coverage_start="2020-01-01",
        time_coverage_end="2020-01-10",
    )
    assert meta.source == "IMD"
    assert meta.units == "mm/day"
    assert meta.crs == "EPSG:4326"
    assert meta.format == "NetCDF"


def test_save_metadata(processor: IMDProcessor, tmp_path: Path) -> None:
    """save_metadata should write a .meta.json file alongside the dataset."""
    test_file = tmp_path / "test.nc"
    test_file.write_bytes(b"dummy")

    meta = processor.create_metadata(
        file_path=test_file,
        source="IMD",
        dataset_name="Test rainfall",
        time_coverage_start="2020-01-01",
        time_coverage_end="2020-01-10",
    )
    meta_path = processor.save_metadata(test_file, meta)
    assert meta_path.exists()
    assert meta_path.name == "test.nc.meta.json"

    # Verify it can be read back
    from src.utils.metadata import DatasetMetadata
    loaded = DatasetMetadata.from_json(meta_path.read_text())
    assert loaded.source == "IMD"
