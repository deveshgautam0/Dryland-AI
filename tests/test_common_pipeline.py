"""Tests for the common preprocessing pipeline (src/preprocessing/common_pipeline.py).

Tests cover:
- CRS validation and transformation
- Spatial alignment
- Temporal alignment
- Missing-data reporting
- Duplicate detection
- Unit consistency checks
- Quality report generation
- Metadata creation
- Synthetic data marking
"""


from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
pytestmark = [pytest.mark.unit]
import xarray as xr
from shapely.geometry import Polygon

from src.preprocessing.common_pipeline import (
    CommonPipeline,
    CommonPipelineError,
    DataCategory,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def pipeline(tmp_path: Path) -> CommonPipeline:
    """Create a CommonPipeline with a temp output dir."""
    return CommonPipeline(output_dir=tmp_path / "common_processed")


@pytest.fixture
def synthetic_vector_gdf() -> gpd.GeoDataFrame:
    """Create a synthetic vector GeoDataFrame."""
    polygons = [
        Polygon([(73.0, 26.0), (73.1, 26.0), (73.1, 26.1), (73.0, 26.1), (73.0, 26.0)]),
    ]
    data = {"name": ["test_area"], "value": [100.0]}
    return gpd.GeoDataFrame(data, geometry=polygons, crs="EPSG:4326")


@pytest.fixture
def synthetic_time_series_df() -> pd.DataFrame:
    """Create a synthetic time-series DataFrame."""
    dates = pd.date_range("2020-01-01", periods=10, freq="D")
    data = {
        "date": dates,
        "value": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0],
        "unit": ["mm"] * 10,
    }
    df = pd.DataFrame(data)
    df["value"].attrs["units"] = "mm"
    df.attrs["source"] = "test"
    return df


@pytest.fixture
def synthetic_raster_ds() -> xr.Dataset:
    """Create a synthetic raster xarray Dataset."""
    y = np.array([26.1, 26.0, 25.9])
    x = np.array([73.0, 73.1, 73.2])
    data = np.random.rand(3, 3).astype("float32")
    ds = xr.Dataset(
        {"elevation": (["y", "x"], data)},
        coords={"y": y, "x": x},
    )
    ds.attrs["crs"] = "EPSG:4326"
    return ds


# ---------------------------------------------------------------------------
# Pipeline initialization tests
# ---------------------------------------------------------------------------

def test_pipeline_initialization(pipeline: CommonPipeline, tmp_path: Path) -> None:
    """CommonPipeline should initialize with correct output dir."""
    assert pipeline.output_dir == tmp_path / "common_processed"
    assert pipeline.output_dir.exists()
    assert pipeline.target_crs == "EPSG:4326"


# ---------------------------------------------------------------------------
# CRS validation tests
# ---------------------------------------------------------------------------

def test_validate_crs_matching(pipeline: CommonPipeline, synthetic_vector_gdf: gpd.GeoDataFrame) -> None:
    """validate_crs should return matches=True for matching CRS."""
    result = pipeline.validate_crs(synthetic_vector_gdf)
    assert result["matches"] is True
    assert result["reprojection_needed"] is False


def test_validate_crs_mismatch(pipeline: CommonPipeline) -> None:
    """validate_crs should detect CRS mismatch."""
    gdf = gpd.GeoDataFrame(
        {"a": [1]},
        geometry=[Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])],
        crs="EPSG:32644",
    )
    result = pipeline.validate_crs(gdf)
    assert result["matches"] is False
    assert result["reprojection_needed"] is True


def test_reproject_gdf(pipeline: CommonPipeline) -> None:
    """reproject_gdf should reproject to target CRS."""
    gdf = gpd.GeoDataFrame(
        {"a": [1]},
        geometry=[Polygon([(0, 0), (1, 0), (1, 1), (0, 1)])],
        crs="EPSG:32644",
    )
    result = pipeline.reproject_gdf(gdf)
    assert result.crs is not None
    assert result.crs.to_epsg() == 4326


def test_validate_xarray_crs(pipeline: CommonPipeline, synthetic_raster_ds: xr.Dataset) -> None:
    """validate_xarray_crs should check CRS metadata."""
    result = pipeline.validate_xarray_crs(synthetic_raster_ds)
    assert result["source_crs"] == "EPSG:4326"
    assert result["matches"] is True


# ---------------------------------------------------------------------------
# Spatial alignment tests
# ---------------------------------------------------------------------------

def test_align_rasters(pipeline: CommonPipeline, synthetic_raster_ds: xr.Dataset) -> None:
    """align_rasters should align multiple datasets to a reference grid."""
    datasets = [synthetic_raster_ds, synthetic_raster_ds.copy()]
    aligned = pipeline.align_rasters(datasets, synthetic_raster_ds, method="nearest")
    assert len(aligned) == 2
    for ds in aligned:
        assert "elevation" in ds.data_vars


def test_align_vectors_to_bbox(pipeline: CommonPipeline, synthetic_vector_gdf: gpd.GeoDataFrame) -> None:
    """align_vectors_to_bbox should clip to bounding box."""
    clipped = pipeline.align_vectors_to_bbox(
        synthetic_vector_gdf,
        minx=73.05, miny=26.05, maxx=73.15, maxy=26.15,
    )
    assert len(clipped) <= len(synthetic_vector_gdf)


# ---------------------------------------------------------------------------
# Temporal alignment tests
# ---------------------------------------------------------------------------

def test_align_time_series(pipeline: CommonPipeline, synthetic_time_series_df: pd.DataFrame) -> None:
    """align_time_series should align multiple DataFrames to common time axis."""
    dfs = [synthetic_time_series_df, synthetic_time_series_df.copy()]
    aligned = pipeline.align_time_series(dfs, date_column="date", freq="D", method="inner")
    assert len(aligned) == 2
    for df in aligned:
        assert "date" in df.columns


# ---------------------------------------------------------------------------
# Missing-data reporting tests
# ---------------------------------------------------------------------------

def test_report_missing(pipeline: CommonPipeline) -> None:
    """report_missing should return missing value report."""
    df = pd.DataFrame({"a": [1.0, 2.0, None], "b": [4.0, None, 6.0]})
    report = pipeline.report_missing(df)
    assert "total_rows" in report
    assert "column_reports" in report
    assert report["column_reports"]["a"]["missing_values"] == 1


# ---------------------------------------------------------------------------
# Duplicate detection tests
# ---------------------------------------------------------------------------

def test_detect_duplicates(pipeline: CommonPipeline) -> None:
    """detect_duplicates should find duplicate rows."""
    df = pd.DataFrame({"a": [1, 2, 1], "b": [3, 4, 3]})
    result = pipeline.detect_duplicates(df)
    assert result["duplicate_rows"] == 2
    assert result["has_duplicates"] is True


def test_remove_duplicates(pipeline: CommonPipeline) -> None:
    """remove_duplicates should remove duplicate rows."""
    df = pd.DataFrame({"a": [1, 2, 1], "b": [3, 4, 3]})
    result = pipeline.remove_duplicates(df)
    assert len(result) == 2


# ---------------------------------------------------------------------------
# Unit consistency tests
# ---------------------------------------------------------------------------

def test_check_units(pipeline: CommonPipeline, synthetic_time_series_df: pd.DataFrame) -> None:
    """check_units should verify unit consistency."""
    results = pipeline.check_units(
        synthetic_time_series_df,
        expected_units={"value": "mm"},
    )
    assert results["all_consistent"] is True


def test_check_units_mismatch(pipeline: CommonPipeline, synthetic_time_series_df: pd.DataFrame) -> None:
    """check_units should detect unit mismatch."""
    results = pipeline.check_units(
        synthetic_time_series_df,
        expected_units={"value": "inches"},
    )
    assert results["all_consistent"] is False


# ---------------------------------------------------------------------------
# Quality report tests
# ---------------------------------------------------------------------------

def test_generate_quality_report(pipeline: CommonPipeline, synthetic_time_series_df: pd.DataFrame) -> None:
    """generate_quality_report should return a comprehensive report."""
    report = pipeline.generate_quality_report(synthetic_time_series_df, name="test_dataset")
    assert "dataset_name" in report
    assert "quality_score" in report
    assert "missing_data" in report
    assert "duplicates" in report


# ---------------------------------------------------------------------------
# Metadata tests
# ---------------------------------------------------------------------------

def test_create_metadata(pipeline: CommonPipeline, tmp_path: Path) -> None:
    """create_metadata should return a valid DatasetMetadata."""
    test_file = tmp_path / "test.csv"
    test_file.write_bytes(b"dummy")

    meta = pipeline.create_metadata(
        file_path=test_file,
        source="test",
        dataset_name="Test dataset",
        data_category=DataCategory.CLEANED,
    )
    assert meta.source == "test"
    assert meta.crs == "EPSG:4326"


def test_create_metadata_invalid_category(pipeline: CommonPipeline, tmp_path: Path) -> None:
    """create_metadata should raise for invalid data category."""
    test_file = tmp_path / "test.csv"
    test_file.write_bytes(b"dummy")
    with pytest.raises(CommonPipelineError, match="Invalid data_category"):
        pipeline.create_metadata(
            file_path=test_file,
            source="test",
            dataset_name="Test",
            data_category="invalid_category",
        )


# ---------------------------------------------------------------------------
# Synthetic data marking tests
# ---------------------------------------------------------------------------

def test_is_synthetic(pipeline: CommonPipeline) -> None:
    """is_synthetic should detect synthetic DataFrames."""
    df = pd.DataFrame({"a": [1, 2, 3]})
    assert pipeline.is_synthetic(df) is False

    marked = CommonPipeline.mark_synthetic(df)
    assert pipeline.is_synthetic(marked) is True


def test_mark_synthetic(pipeline: CommonPipeline) -> None:
    """mark_synthetic should mark DataFrame as synthetic."""
    df = pd.DataFrame({"a": [1, 2, 3]})
    marked = CommonPipeline.mark_synthetic(df, notes="Test fixture")
    assert marked.attrs["data_category"] == DataCategory.SYNTHETIC
    assert "NOT research observations" in marked.attrs["synthetic_notes"]
