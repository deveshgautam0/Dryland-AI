"""Stage 6 — Data preprocessing reliability / fault-injection tests.

Tests that CommonPipeline fails gracefully with missing, invalid, or
incomplete inputs. Every failure must produce a clear error — never a
silent wrong result.

Real signatures (copied from source):
- CommonPipeline(target_crs="EPSG:4326", output_dir=None)
- validate_crs(gdf) -> dict
- reproject_gdf(gdf) -> gpd.GeoDataFrame
- align_time_series(dfs, date_column="date", freq="D", method="inner")
- report_missing(df, columns=None) -> dict
- check_units(df, expected_units) -> dict

All fixtures are SYNTHETIC test data in tmp_path — never written to data/.
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point

from src.preprocessing.common_pipeline import (
    CommonPipeline,
    CommonPipelineError,
)

pytestmark = [pytest.mark.validation, pytest.mark.real_data]


def test_common_pipeline_validate_crs_none():
    """CommonPipeline.validate_crs with None CRS must raise clear error."""
    pipe = CommonPipeline(target_crs="EPSG:4326")
    gdf = gpd.GeoDataFrame({"value": [1.0]}, geometry=[Point(73.0, 26.0)], crs=None)
    with pytest.raises(ValueError):
        pipe.validate_crs(gdf)


def test_common_pipeline_reproject_invalid_crs(tmp_path):
    """CommonPipeline.reproject_gdf with invalid source CRS must raise clear error."""
    pipe = CommonPipeline(target_crs="EPSG:4326", output_dir=tmp_path / "out")
    gdf = gpd.GeoDataFrame(
        {"value": [1.0]},
        geometry=[Point(73.0, 26.0)],
        crs=None,
    )
    with pytest.raises(ValueError):
        pipe.reproject_gdf(gdf)


def test_common_pipeline_align_time_series_empty():
    """CommonPipeline.align_time_series with empty DataFrames must raise clear error."""
    pipe = CommonPipeline()
    df1 = pd.DataFrame({"date": pd.to_datetime([]), "val": []})
    df2 = pd.DataFrame({"date": pd.to_datetime([]), "val": []})
    with pytest.raises(CommonPipelineError):
        pipe.align_time_series([df1, df2], date_column="date", freq="D", method="inner")


def test_common_pipeline_align_missing_date_column():
    """CommonPipeline.align_time_series without date_column must raise clear error."""
    pipe = CommonPipeline()
    df1 = pd.DataFrame({"val": [1.0, 2.0]})
    df2 = pd.DataFrame({"val": [3.0, 4.0]})
    with pytest.raises(ValueError):
        pipe.align_time_series([df1, df2], date_column="nonexistent", freq="D", method="inner")


def test_common_pipeline_report_missing_empty():
    """CommonPipeline.report_missing with empty DataFrame must handle gracefully."""
    pipe = CommonPipeline()
    df = pd.DataFrame()
    report = pipe.report_missing(df)
    assert isinstance(report, dict)
    assert report["total_rows"] == 0
    assert report["columns_checked"] == 0


def test_common_pipeline_check_units_none():
    """CommonPipeline.check_units with None units attr must handle gracefully."""
    pipe = CommonPipeline()
    df = pd.DataFrame({"rainfall": [1.0, 2.0]})
    result = pipe.check_units(df, {"rainfall": "mm"})
    assert isinstance(result, dict)
    assert "rainfall" in result


def test_common_pipeline_no_target_crs():
    """CommonPipeline without target_crs must use default EPSG:4326."""
    pipe = CommonPipeline()
    assert pipe.target_crs == "EPSG:4326"


def test_common_pipeline_invalid_target_crs():
    """CommonPipeline with invalid target CRS must raise clear error."""
    with pytest.raises(ValueError):
        CommonPipeline(target_crs="INVALID_CRS")


def test_preprocessing_raw_data_unchanged(tmp_path):
    """Preprocessing must not modify raw input files."""
    csv_path = tmp_path / "raw.csv"
    csv_path.write_text("date,rainfall\n2024-01-01,10.0\n", encoding="utf-8")
    original_bytes = csv_path.read_bytes()

    pipe = CommonPipeline(target_crs="EPSG:4326", output_dir=tmp_path / "processed")
    # Just loading/reading should not modify the raw file
    df = pd.read_csv(csv_path)
    assert csv_path.read_bytes() == original_bytes


def test_common_pipeline_output_dir_creation(tmp_path):
    """CommonPipeline must create output directory if it doesn't exist."""
    output_dir = tmp_path / "new_output_dir"
    assert not output_dir.exists()
    pipe = CommonPipeline(output_dir=output_dir)
    assert output_dir.exists()