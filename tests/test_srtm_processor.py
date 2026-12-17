"""Tests for the SRTM DEM processor (src/data_acquisition/srtm_processor.py).

All test fixtures are SYNTHETIC test data - they are NOT real SRTM observations.
Tests cover:
- DEM loading from client result
- DEM loading from file
- Slope derivation (degrees and percent)
- Aspect derivation
- Flow direction (D8)
- Flow accumulation
- All terrain variable derivation
- Output saving (NetCDF, GeoTIFF)
- Metadata creation
- Invalid input handling
"""


from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
pytestmark = [pytest.mark.unit]
import xarray as xr

from src.data_acquisition.srtm_processor import (
    SRTMProcessor,
    SRTMProcessorError,
)


# ---------------------------------------------------------------------------
# Fixtures: synthetic DEM xarray Dataset
# ---------------------------------------------------------------------------

@pytest.fixture
def synthetic_dem_ds() -> xr.Dataset:
    """Create a synthetic DEM xarray Dataset.

    This is SYNTHETIC test data - NOT real SRTM observations.
    Mimics SRTM DEM structure: dims (y, x), variable 'elevation' in meters.
    Includes a simple planar slope for testing terrain derivation.
    """
    y = np.array([26.1, 26.0, 25.9, 25.8])  # latitude (decreasing)
    x = np.array([73.0, 73.1, 73.2, 73.3])  # longitude

    # Planar surface: elevation increases from west to east (300 to 400m)
    # No NaN values for clean terrain derivation testing
    data = np.tile(np.linspace(300, 400, 4), (4, 1)).astype("float32")

    ds = xr.Dataset(
        {"elevation": (["y", "x"], data)},
        coords={"y": y, "x": x},
    )
    ds["elevation"].attrs["units"] = "meters"
    ds.attrs["crs"] = "EPSG:4326"
    ds.attrs["spatial_resolution_meters"] = 90.0
    return ds


@pytest.fixture
def processor(tmp_path: Path) -> SRTMProcessor:
    """Create an SRTMProcessor with a temp output dir."""
    return SRTMProcessor(output_dir=tmp_path / "srtm_processed")


# ---------------------------------------------------------------------------
# Processor initialization
# ---------------------------------------------------------------------------

def test_processor_initialization(processor: SRTMProcessor, tmp_path: Path) -> None:
    """SRTMProcessor should initialize with correct output dir."""
    assert processor.output_dir == tmp_path / "srtm_processed"
    assert processor.output_dir.exists()
    assert processor.z_factor == 1.0


# ---------------------------------------------------------------------------
# Load from client result tests
# ---------------------------------------------------------------------------

def test_load_from_client_result_missing_key(processor: SRTMProcessor) -> None:
    """load_from_client_result should raise on missing 'dataset' key."""
    with pytest.raises(SRTMProcessorError, match="missing 'dataset' key"):
        processor.load_from_client_result({"other": "value"})


# ---------------------------------------------------------------------------
# Load from file tests
# ---------------------------------------------------------------------------

def test_load_from_file_raises_on_missing(processor: SRTMProcessor) -> None:
    """load_from_file should raise SRTMDataNotAvailableError for missing file."""
    from src.data_acquisition.srtm_client import SRTMDataNotAvailableError

    with pytest.raises(SRTMDataNotAvailableError):
        processor.load_from_file("nonexistent.tif")


# ---------------------------------------------------------------------------
# Slope derivation tests
# ---------------------------------------------------------------------------

def test_derive_slope_degrees(processor: SRTMProcessor, synthetic_dem_ds: xr.Dataset) -> None:
    """derive_slope should compute slope in degrees."""
    result = processor.derive_slope(synthetic_dem_ds, units="degrees")
    assert "slope" in result.data_vars
    assert result["slope"].attrs["units"] == "degrees"
    # Slope values should be non-negative
    assert np.all(result["slope"].values >= 0)
    # Planar surface should have consistent slope
    assert np.nanstd(result["slope"].values) < 5.0  # Low variance for planar


def test_derive_slope_percent(processor: SRTMProcessor, synthetic_dem_ds: xr.Dataset) -> None:
    """derive_slope should compute slope in percent."""
    result = processor.derive_slope(synthetic_dem_ds, units="percent")
    assert "slope" in result.data_vars
    assert result["slope"].attrs["units"] == "percent"


def test_derive_slope_invalid_units(processor: SRTMProcessor, synthetic_dem_ds: xr.Dataset) -> None:
    """derive_slope should raise for invalid units."""
    with pytest.raises(SRTMProcessorError, match="Invalid slope units"):
        processor.derive_slope(synthetic_dem_ds, units="invalid")


def test_derive_slope_missing_variable(processor: SRTMProcessor) -> None:
    """derive_slope should raise when 'elevation' variable missing."""
    ds = xr.Dataset({"temp": (["y", "x"], np.random.rand(4, 4))})
    with pytest.raises(SRTMProcessorError, match="must contain 'elevation'"):
        processor.derive_slope(ds)


# ---------------------------------------------------------------------------
# Aspect derivation tests
# ---------------------------------------------------------------------------

def test_derive_aspect(processor: SRTMProcessor, synthetic_dem_ds: xr.Dataset) -> None:
    """derive_aspect should compute aspect in degrees from north."""
    result = processor.derive_aspect(synthetic_dem_ds)
    assert "aspect" in result.data_vars
    assert result["aspect"].attrs["units"] == "degrees"
    # Aspect should be 0-360 or -1 for flat
    valid_aspects = result["aspect"].values[result["aspect"].values >= 0]
    if len(valid_aspects) > 0:
        assert np.all(valid_aspects >= 0)
        assert np.all(valid_aspects <= 360)


def test_derive_aspect_missing_variable(processor: SRTMProcessor) -> None:
    """derive_aspect should raise when 'elevation' variable missing."""
    ds = xr.Dataset({"temp": (["y", "x"], np.random.rand(4, 4))})
    with pytest.raises(SRTMProcessorError, match="must contain 'elevation'"):
        processor.derive_aspect(ds)


# ---------------------------------------------------------------------------
# Flow direction (D8) tests
# ---------------------------------------------------------------------------

def test_derive_flow_direction_d8(processor: SRTMProcessor, synthetic_dem_ds: xr.Dataset) -> None:
    """derive_flow_direction_d8 should compute D8 flow direction codes."""
    result = processor.derive_flow_direction_d8(synthetic_dem_ds)
    assert "flow_direction" in result.data_vars
    # D8 codes: 1,2,4,8,16,32,64,128 for flow, 0 for sink/flat, -1 for no_data
    valid_codes = result["flow_direction"].values[result["flow_direction"].values >= 0]
    if len(valid_codes) > 0:
        valid_d8 = {1, 2, 4, 8, 16, 32, 64, 128}
        assert set(valid_codes.tolist()).issubset(valid_d8 | {0})


def test_derive_flow_direction_missing_variable(processor: SRTMProcessor) -> None:
    """derive_flow_direction_d8 should raise when 'elevation' missing."""
    ds = xr.Dataset({"temp": (["y", "x"], np.random.rand(4, 4))})
    with pytest.raises(SRTMProcessorError, match="must contain 'elevation'"):
        processor.derive_flow_direction_d8(ds)


# ---------------------------------------------------------------------------
# Flow accumulation tests
# ---------------------------------------------------------------------------

def test_derive_flow_accumulation(processor: SRTMProcessor, synthetic_dem_ds: xr.Dataset) -> None:
    """derive_flow_accumulation should compute flow accumulation."""
    # First derive flow direction
    ds_with_fd = processor.derive_flow_direction_d8(synthetic_dem_ds)
    result = processor.derive_flow_accumulation(ds_with_fd)
    assert "flow_accumulation" in result.data_vars
    assert result["flow_accumulation"].attrs["units"] == "cell_count"
    # Accumulation values should be >= 1 (each cell counts itself)
    valid_acc = result["flow_accumulation"].values[result["flow_accumulation"].values >= 0]
    if len(valid_acc) > 0:
        assert np.all(valid_acc >= 1)


def test_derive_flow_accumulation_missing_flow_direction(
    processor: SRTMProcessor, synthetic_dem_ds: xr.Dataset
) -> None:
    """derive_flow_accumulation should raise when 'flow_direction' missing."""
    with pytest.raises(SRTMProcessorError, match="flow_direction"):
        processor.derive_flow_accumulation(synthetic_dem_ds)


# ---------------------------------------------------------------------------
# All terrain variables test
# ---------------------------------------------------------------------------

def test_derive_terrain_variables(processor: SRTMProcessor, synthetic_dem_ds: xr.Dataset) -> None:
    """derive_terrain_variables should derive all terrain variables."""
    result = processor.derive_terrain_variables(
        synthetic_dem_ds,
        slope_units="degrees",
        include_flow=True,
    )
    assert "slope" in result.data_vars
    assert "aspect" in result.data_vars
    assert "flow_direction" in result.data_vars
    assert "flow_accumulation" in result.data_vars


def test_derive_terrain_variables_no_flow(
    processor: SRTMProcessor, synthetic_dem_ds: xr.Dataset
) -> None:
    """derive_terrain_variables should skip flow when include_flow=False."""
    result = processor.derive_terrain_variables(
        synthetic_dem_ds,
        slope_units="degrees",
        include_flow=False,
    )
    assert "slope" in result.data_vars
    assert "aspect" in result.data_vars
    assert "flow_direction" not in result.data_vars
    assert "flow_accumulation" not in result.data_vars


# ---------------------------------------------------------------------------
# Output saving tests
# ---------------------------------------------------------------------------

def test_save_netcdf(processor: SRTMProcessor, synthetic_dem_ds: xr.Dataset) -> None:
    """save_netcdf should write a NetCDF file."""
    out_path = processor.save_netcdf(synthetic_dem_ds, "test_dem.nc")
    assert out_path.exists()
    assert out_path.suffix == ".nc"

    ds_read = xr.open_dataset(out_path)
    assert "elevation" in ds_read.data_vars
    ds_read.close()


def test_save_geotiff(processor: SRTMProcessor, synthetic_dem_ds: xr.Dataset) -> None:
    """save_geotiff should write a GeoTIFF file."""
    out_path = processor.save_geotiff(synthetic_dem_ds, "test_dem.tif", variable="elevation")
    assert out_path.exists()
    assert out_path.suffix == ".tif"

    import rasterio
    with rasterio.open(out_path) as src:
        assert src.crs is not None
        assert src.count == 1


def test_save_geotiff_missing_variable(processor: SRTMProcessor, synthetic_dem_ds: xr.Dataset) -> None:
    """save_geotiff should raise when variable missing."""
    with pytest.raises(SRTMProcessorError, match="must contain"):
        processor.save_geotiff(synthetic_dem_ds, "test.tif", variable="nonexistent")


# ---------------------------------------------------------------------------
# Metadata tests
# ---------------------------------------------------------------------------

def test_create_metadata(processor: SRTMProcessor, tmp_path: Path) -> None:
    """create_metadata should return a valid DatasetMetadata."""
    test_file = tmp_path / "test.nc"
    test_file.write_bytes(b"dummy")

    meta = processor.create_metadata(
        file_path=test_file,
        source="SRTM DEM (NASA/USGS)",
        dataset_name="Test SRTM data",
        product_type="SRTM3",
    )
    assert meta.source == "SRTM DEM (NASA/USGS)"
    assert meta.crs == "EPSG:4326"
    assert meta.units == "meters"


def test_save_metadata(processor: SRTMProcessor, tmp_path: Path) -> None:
    """save_metadata should write a .meta.json file."""
    test_file = tmp_path / "test.nc"
    test_file.write_bytes(b"dummy")

    meta = processor.create_metadata(
        file_path=test_file,
        source="SRTM DEM (NASA/USGS)",
        dataset_name="Test SRTM data",
    )
    meta_path = processor.save_metadata(test_file, meta)
    assert meta_path.exists()
    assert meta_path.name == "test.nc.meta.json"

    from src.utils.metadata import DatasetMetadata
    loaded = DatasetMetadata.from_json(meta_path.read_text())
    assert loaded.source == "SRTM DEM (NASA/USGS)"
