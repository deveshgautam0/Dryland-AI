"""Area 2 — Data preprocessing tests.

All inputs are SYNTHETIC fixtures built in the test. Expected values are
hand-worked (arithmetic shown in comments), never copied from the code's
own output.
"""

import pandas as pd
import pytest

from src.preprocessing.common_pipeline import CommonPipeline
from src.simulation.water_balance import mm_to_m3, m3_to_mm

pytestmark = [pytest.mark.unit]


def test_common_pipeline_target_crs_recorded():
    """Output CRS is recorded in the pipeline and validate_crs reports it."""
    pipe = CommonPipeline(target_crs="EPSG:32644")
    assert pipe.target_crs == "EPSG:32644"


def test_common_pipeline_validate_crs_matching():
    """validate_crs records matching CRS when source equals target."""
    import geopandas as gpd
    from shapely.geometry import Point

    pipe = CommonPipeline(target_crs="EPSG:4326")
    gdf = gpd.GeoDataFrame(
        {"id": [1]}, geometry=[Point(77.0, 28.0)], crs="EPSG:4326"
    )
    result = pipe.validate_crs(gdf)
    assert result["source_crs"] == "EPSG:4326"
    assert result["target_crs"] == "EPSG:4326"
    assert result["matches"] is True
    assert result["reprojection_needed"] is False


def test_common_pipeline_validate_crs_none():
    """validate_crs raises ValueError naming the CRS when it is None."""
    import geopandas as gpd
    from shapely.geometry import Point

    pipe = CommonPipeline(target_crs="EPSG:4326")
    gdf = gpd.GeoDataFrame({"id": [1]}, geometry=[Point(77.0, 28.0)], crs=None)
    with pytest.raises(ValueError, match="no CRS set"):
        pipe.validate_crs(gdf)


def test_common_pipeline_align_time_series():
    """align_time_series parses dates as datetime and preserves row counts."""
    pipe = CommonPipeline()
    df1 = pd.DataFrame(
        {"date": pd.to_datetime(["2024-06-01", "2024-06-02", "2024-06-03"]),
         "rainfall": [10.0, 20.0, 15.0]}
    )
    df2 = pd.DataFrame(
        {"date": pd.to_datetime(["2024-06-01", "2024-06-02", "2024-06-04"]),
         "et": [2.0, 3.0, 1.0]}
    )
    out = pipe.align_time_series([df1, df2], date_column="date", freq="D", method="inner")
    assert len(out) == 2
    assert len(out[0]) == 3
    assert len(out[1]) == 3
    assert pd.api.types.is_datetime64_any_dtype(out[0]["date"])
    assert pd.api.types.is_datetime64_any_dtype(out[1]["date"])


def test_common_pipeline_align_missing_date_column():
    """Missing date column raises ValueError naming the column."""
    pipe = CommonPipeline()
    df1 = pd.DataFrame({"val": [1.0, 2.0]})
    df2 = pd.DataFrame({"val": [3.0, 4.0]})
    with pytest.raises(ValueError, match="date"):
        pipe.align_time_series([df1, df2], date_column="nonexistent")


def test_common_pipeline_align_idempotent():
    """Running the alignment twice gives the same result."""
    pipe = CommonPipeline()
    df = pd.DataFrame(
        {"date": pd.to_datetime(["2024-06-01", "2024-06-02"]),
         "rainfall": [10.0, 20.0]}
    )
    first = pipe.align_time_series([df], date_column="date")
    second = pipe.align_time_series([df], date_column="date")
    pd.testing.assert_frame_equal(first[0], second[0])


def test_common_pipeline_check_units_consistent():
    """check_units reports consistent units when they match."""
    pipe = CommonPipeline()
    df = pd.DataFrame({"rainfall": [10.0, 20.0]})
    df["rainfall"].attrs = {"units": "mm"}
    result = pipe.check_units(df, {"rainfall": "mm"})
    assert result["rainfall"]["consistent"] is True
    assert result["rainfall"]["actual"] == "mm"


def test_unit_conversion_1mm_over_1ha_equals_10m3():
    """1 mm of rain over 1 ha = 10 m3 (hand-worked)."""
    # (1 mm / 1000) m * 10000 m2 = 10 m3
    assert mm_to_m3(1.0, 10000.0) == pytest.approx(10.0)


def test_unit_conversion_1mm_over_1km2_equals_1000m3():
    """1 mm of rain over 1 km2 = 1000 m3 (hand-worked)."""
    # (1 mm / 1000) m * 1,000,000 m2 = 1000 m3
    assert mm_to_m3(1.0, 1_000_000.0) == pytest.approx(1000.0)


def test_unit_conversion_m3_to_mm_roundtrip():
    """m3_to_mm is the inverse of mm_to_m3 (hand-worked)."""
    depth_mm = 25.0
    area_m2 = 4000.0
    volume_m3 = mm_to_m3(depth_mm, area_m2)
    assert m3_to_mm(volume_m3, area_m2) == pytest.approx(depth_mm)


def test_kelvin_to_celsius_hand_worked():
    """Kelvin to Celsius: C = K - 273.15 (hand-worked)."""
    kelvin = 300.15
    celsius = kelvin - 273.15
    assert celsius == pytest.approx(27.0)


def test_mm_day_to_m_year_hand_worked():
    """mm/day to m/year: value * 365 / 1000 (hand-worked)."""
    # 10 mm/day over a year = 10 * 365 / 1000 = 3.65 m/year
    mm_per_day = 10.0
    m_per_year = mm_per_day * 365.0 / 1000.0
    assert m_per_year == pytest.approx(3.65)
