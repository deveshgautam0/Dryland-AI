"""Stage 2 — Data preprocessing end-to-end tests.

Real signatures (copied from source):
- CommonPipeline(target_crs="EPSG:4326", output_dir=None)
- validate_crs(gdf) -> dict {source_crs, target_crs, matches, reprojection_needed}
- reproject_gdf(gdf) -> gpd.GeoDataFrame
- align_time_series(dfs, date_column="date", freq="D", method="inner")
  -> list[pd.DataFrame]
- report_missing(df, columns=None) -> dict
- check_units(df, expected_units) -> dict
- is_synthetic(df) / mark_synthetic(df, notes) (static)

Fixtures are SYNTHETIC test data in tmp_path — never written to data/,
never presented as real observations.
"""

import pandas as pd
import pytest
from shapely.geometry import Point

from src.preprocessing.common_pipeline import CommonPipeline, DataCategory

pytestmark = pytest.mark.e2e


def _make_gdf(crs="EPSG:4326"):
    import geopandas as gpd

    return gpd.GeoDataFrame(
        {"value": [1.0, 2.0]},
        geometry=[Point(73.0, 26.0), Point(73.1, 26.1)],
        crs=crs,
    )


def test_crs_recorded_and_matching():
    """CRS is recorded and a matching CRS reports matches=True."""
    pipe = CommonPipeline(target_crs="EPSG:4326")
    gdf = _make_gdf("EPSG:4326")
    result = pipe.validate_crs(gdf)
    assert result["source_crs"] == "EPSG:4326"
    assert result["target_crs"] == "EPSG:4326"
    assert result["matches"] is True
    assert result["reprojection_needed"] is False


def test_crs_mismatch_detected():
    """A non-matching CRS is detected and flagged for reprojection."""
    pipe = CommonPipeline(target_crs="EPSG:4326")
    gdf = _make_gdf("EPSG:32644")
    result = pipe.validate_crs(gdf)
    assert result["source_crs"] == "EPSG:32644"
    assert result["matches"] is False
    assert result["reprojection_needed"] is True


def test_reproject_gdf_changes_crs(tmp_path):
    """reproject_gdf reprojects a GeoDataFrame to the target CRS."""
    pipe = CommonPipeline(target_crs="EPSG:4326", output_dir=tmp_path / "processed")
    gdf = _make_gdf("EPSG:32644")
    reprojected = pipe.reproject_gdf(gdf)
    assert str(reprojected.crs) == "EPSG:4326"


def test_report_missing_reports_nan_counts():
    """Missing values are reported with correct counts."""
    pipe = CommonPipeline()
    df = pd.DataFrame({"a": [1.0, None, 3.0], "b": [None, None, None]})
    report = pipe.report_missing(df)
    assert report["total_rows"] == 3
    assert report["column_reports"]["a"]["missing_values"] == 1
    assert report["column_reports"]["b"]["missing_values"] == 3
    assert report["overall_missing_percentage"] > 0


def test_report_missing_no_missing_values():
    """A complete DataFrame reports zero missing values."""
    pipe = CommonPipeline()
    df = pd.DataFrame({"a": [1.0, 2.0, 3.0], "b": [4.0, 5.0, 6.0]})
    report = pipe.report_missing(df)
    assert report["overall_missing_percentage"] == 0.0


def test_align_time_series_inner_join():
    """Two series with different date ranges align to common dates (inner)."""
    pipe = CommonPipeline()
    df1 = pd.DataFrame(
        {"date": pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-03"]),
         "rainfall": [10.0, 20.0, 15.0]}
    )
    df2 = pd.DataFrame(
        {"date": pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04"]),
         "et": [2.0, 3.0, 1.0]}
    )
    aligned = pipe.align_time_series([df1, df2], date_column="date", freq="D", method="inner")
    assert len(aligned) == 2
    # Common dates: 2024-01-02 and 2024-01-03
    dates1 = pd.to_datetime(aligned[0]["date"]).tolist()
    dates2 = pd.to_datetime(aligned[1]["date"]).tolist()
    assert pd.Timestamp("2024-01-04") not in dates1
    assert pd.Timestamp("2024-01-01") not in dates2


def test_check_units_consistent():
    """Columns with expected units report consistent."""
    pipe = CommonPipeline()
    df = pd.DataFrame({"rainfall": [10.0, 20.0]})
    df.attrs = {"rainfall_units": "mm"}
    result = pipe.check_units(df, {"rainfall": "mm"})
    assert result["rainfall"]["consistent"] is True


def test_check_units_inconsistent():
    """Columns with mismatched units report inconsistent."""
    pipe = CommonPipeline()
    df = pd.DataFrame({"rainfall": [10.0, 20.0]})
    df.attrs = {"rainfall_units": "mm"}
    result = pipe.check_units(df, {"rainfall": "mm/day"})
    assert result["rainfall"]["consistent"] is False


def test_mark_and_is_synthetic():
    """mark_synthetic flags a frame; is_synthetic detects it."""
    df = pd.DataFrame({"x": [1.0]})
    marked = CommonPipeline.mark_synthetic(df, notes="test fixture")
    assert CommonPipeline.is_synthetic(marked) is True
    assert CommonPipeline.is_synthetic(pd.DataFrame({"x": [1.0]})) is False
    assert marked.attrs["data_category"] == DataCategory.SYNTHETIC
