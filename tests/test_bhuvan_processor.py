"""Tests for the Bhuvan NRSC land use/land cover processor (src/data_acquisition/bhuvan_processor.py).

All test fixtures are SYNTHETIC test data - they are NOT real Bhuvan observations.
Tests cover:
- LULC data loading
- Classification preservation
- Missing value identification
- Class code to name mapping
- Hydrological grouping
- Spatial alignment
- Output saving (NetCDF, GeoTIFF)
- Metadata creation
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

from src.data_acquisition.bhuvan_processor import (
    BhuvanProcessor,
    BhuvanProcessorError,
)


# ---------------------------------------------------------------------------
# Fixtures: synthetic LULC xarray Dataset
# ---------------------------------------------------------------------------

@pytest.fixture
def synthetic_lulc_ds() -> xr.Dataset:
    """Create a synthetic LULC xarray Dataset.

    This is SYNTHETIC test data - NOT real Bhuvan observations.
    Mimics Bhuvan LULC structure: dims (y, x), variable 'lulc_class'
    with integer class codes.
    """
    y = np.array([26.1, 26.0, 25.9])  # latitude (decreasing)
    x = np.array([73.0, 73.1, 73.2])  # longitude

    # 3x3 grid with various class codes including 99 (No Data)
    data = np.array(
        [
            [1, 2, 7],
            [12, 99, 14],
            [2, 3, 15],
        ],
        dtype="int32",
    )

    ds = xr.Dataset(
        {"lulc_class": (["y", "x"], data)},
        coords={"y": y, "x": x},
    )
    ds["lulc_class"].attrs["units"] = "class_code"
    ds.attrs["crs"] = "EPSG:4326"
    ds.attrs["spatial_resolution"] = "25m"
    return ds


@pytest.fixture
def processor(tmp_path: Path) -> BhuvanProcessor:
    """Create a BhuvanProcessor with a temp output dir."""
    return BhuvanProcessor(output_dir=tmp_path / "bhuvan_processed")


# ---------------------------------------------------------------------------
# Processor initialization
# ---------------------------------------------------------------------------

def test_processor_initialization(processor: BhuvanProcessor, tmp_path: Path) -> None:
    """BhuvanProcessor should initialize with correct output dir."""
    assert processor.output_dir == tmp_path / "bhuvan_processed"
    assert processor.output_dir.exists()


# ---------------------------------------------------------------------------
# Load from client tests
# ---------------------------------------------------------------------------

def test_load_from_client_error(processor: BhuvanProcessor) -> None:
    """load_from_client should raise BhuvanProcessorError on failure."""
    with pytest.raises(BhuvanProcessorError, match="Could not load"):
        processor.load_from_client(
            state_code="KL",
            period="2011-12",
            scale="50K",
            bbox=(76.5, 9.5, 76.6, 9.6),
        )


# ---------------------------------------------------------------------------
# Classification preservation tests
# ---------------------------------------------------------------------------

def test_preserve_classification_codes(
    processor: BhuvanProcessor, synthetic_lulc_ds: xr.Dataset
) -> None:
    """preserve_classification_codes should preserve int class codes."""
    result = processor.preserve_classification_codes(synthetic_lulc_ds)
    assert "lulc_class" in result.data_vars
    assert result["lulc_class"].dtype == np.int32
    assert result["lulc_class"].attrs.get("class_codes_preserved") is True


def test_preserve_classification_missing_variable(
    processor: BhuvanProcessor,
) -> None:
    """preserve_classification_codes should raise when 'lulc_class' missing."""
    ds = xr.Dataset({"temp": (["y", "x"], np.random.rand(3, 3))})
    with pytest.raises(BhuvanProcessorError, match="must contain 'lulc_class'"):
        processor.preserve_classification_codes(ds)


# ---------------------------------------------------------------------------
# Missing value identification
# ---------------------------------------------------------------------------

def test_identify_missing(processor: BhuvanProcessor, synthetic_lulc_ds: xr.Dataset) -> None:
    """identify_missing should return correct missing value statistics."""
    stats = processor.identify_missing(synthetic_lulc_ds)
    assert "total_cells" in stats
    assert "missing_cells_no_data_class_99" in stats
    assert stats["missing_cells_no_data_class_99"] == 1  # One cell with value 99
    assert stats["no_data_class_code"] == 99
    assert stats["no_data_class_name"] == "No Data"


def test_identify_missing_no_missing(processor: BhuvanProcessor) -> None:
    """identify_missing should report 0 missing when no class 99 values."""
    y = np.array([26.1, 26.0])
    x = np.array([73.0, 73.1])
    data = np.array([[1, 2], [7, 12]], dtype="int32")
    ds = xr.Dataset({"lulc_class": (["y", "x"], data)}, coords={"y": y, "x": x})
    stats = processor.identify_missing(ds)
    assert stats["missing_cells_no_data_class_99"] == 0


# ---------------------------------------------------------------------------
# Class code to name mapping
# ---------------------------------------------------------------------------

def test_class_code_to_name(processor: BhuvanProcessor) -> None:
    """class_code_to_name should return correct class names."""
    assert processor.class_code_to_name(1) == "Built-up"
    assert processor.class_code_to_name(14) == "Water Bodies - River/Stream"
    assert processor.class_code_to_name(99) == "No Data"
    assert processor.class_code_to_name(999) == "Unknown (999)"


def test_add_class_names(processor: BhuvanProcessor, synthetic_lulc_ds: xr.Dataset) -> None:
    """add_class_names should add class mapping to attributes."""
    result = processor.add_class_names(synthetic_lulc_ds)
    assert "class_code_mapping" in result["lulc_class"].attrs
    assert "lulc_class_codes" in result.attrs


# ---------------------------------------------------------------------------
# Hydrological grouping tests
# ---------------------------------------------------------------------------

def test_group_by_hydrological_relevance(
    processor: BhuvanProcessor, synthetic_lulc_ds: xr.Dataset
) -> None:
    """group_by_hydrological_relevance should add hydro_group variable."""
    result = processor.group_by_hydrological_relevance(synthetic_lulc_ds)
    assert "hydro_group" in result.data_vars
    # Water bodies should be grouped
    assert result["hydro_group"].values[1, 2] == "water_bodies"  # class 15
    # Forest should be grouped
    assert result["hydro_group"].values[0, 2] == "forest"  # class 7


def test_group_by_hydrological_missing_variable(
    processor: BhuvanProcessor,
) -> None:
    """group_by_hydrological_relevance should raise when 'lulc_class' missing."""
    ds = xr.Dataset({"temp": (["y", "x"], np.random.rand(3, 3))})
    with pytest.raises(BhuvanProcessorError, match="must contain 'lulc_class'"):
        processor.group_by_hydrological_relevance(ds)


# ---------------------------------------------------------------------------
# Spatial alignment tests
# ---------------------------------------------------------------------------

def test_align_to_reference(
    processor: BhuvanProcessor, synthetic_lulc_ds: xr.Dataset
) -> None:
    """align_to_reference should align to reference grid."""
    # Create a reference dataset with different resolution
    y_ref = np.array([26.05, 25.95])
    x_ref = np.array([73.05, 73.15])
    ref_ds = xr.Dataset(
        {"temp": (["y", "x"], np.random.rand(2, 2))},
        coords={"y": y_ref, "x": x_ref},
    )

    result = processor.align_to_reference(synthetic_lulc_ds, ref_ds)
    assert "lulc_class" in result.data_vars
    # Should have the reference grid dimensions
    assert result.sizes["y"] == 2
    assert result.sizes["x"] == 2


# ---------------------------------------------------------------------------
# Output saving tests
# ---------------------------------------------------------------------------

def test_save_netcdf(processor: BhuvanProcessor, synthetic_lulc_ds: xr.Dataset) -> None:
    """save_netcdf should write a NetCDF file."""
    out_path = processor.save_netcdf(synthetic_lulc_ds, "test_lulc.nc")
    assert out_path.exists()
    assert out_path.suffix == ".nc"

    ds_read = xr.open_dataset(out_path)
    assert "lulc_class" in ds_read.data_vars
    ds_read.close()


def test_save_geotiff(processor: BhuvanProcessor, synthetic_lulc_ds: xr.Dataset) -> None:
    """save_geotiff should write a GeoTIFF file."""
    out_path = processor.save_geotiff(synthetic_lulc_ds, "test_lulc.tif")
    assert out_path.exists()
    assert out_path.suffix == ".tif"

    import rasterio
    with rasterio.open(out_path) as src:
        assert src.crs is not None
        assert src.count == 1


def test_save_geotiff_missing_variable(
    processor: BhuvanProcessor,
) -> None:
    """save_geotiff should raise when 'lulc_class' variable missing."""
    ds = xr.Dataset({"temp": (["y", "x"], np.random.rand(3, 3))})
    with pytest.raises(BhuvanProcessorError, match="must contain 'lulc_class'"):
        processor.save_geotiff(ds, "test.tif")


# ---------------------------------------------------------------------------
# Metadata tests
# ---------------------------------------------------------------------------

def test_create_metadata(processor: BhuvanProcessor, tmp_path: Path) -> None:
    """create_metadata should return a valid DatasetMetadata."""
    test_file = tmp_path / "test.nc"
    test_file.write_bytes(b"dummy")

    meta = processor.create_metadata(
        file_path=test_file,
        source="Bhuvan NRSC (ISRO)",
        dataset_name="Test LULC data",
        state_code="KL",
        period="2011-12",
        scale="50K",
    )
    assert meta.source == "Bhuvan NRSC (ISRO)"
    assert meta.crs == "EPSG:4326"
    assert meta.spatial_resolution == "25m (1:50,000)"


def test_save_metadata(processor: BhuvanProcessor, tmp_path: Path) -> None:
    """save_metadata should write a .meta.json file."""
    test_file = tmp_path / "test.nc"
    test_file.write_bytes(b"dummy")

    meta = processor.create_metadata(
        file_path=test_file,
        source="Bhuvan NRSC (ISRO)",
        dataset_name="Test LULC data",
        state_code="KL",
        period="2011-12",
        scale="50K",
    )
    meta_path = processor.save_metadata(test_file, meta)
    assert meta_path.exists()
    assert meta_path.name == "test.nc.meta.json"

    from src.utils.metadata import DatasetMetadata
    loaded = DatasetMetadata.from_json(meta_path.read_text())
    assert loaded.source == "Bhuvan NRSC (ISRO)"
