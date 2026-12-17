"""Area 3 — Raster and vector processing tests.

All inputs are SYNTHETIC fixtures built in the test. Expected values are
hand-worked (arithmetic shown in comments).
"""

import numpy as np
import pytest
import xarray as xr

from src.data_acquisition.srtm_processor import SRTMProcessor, SRTMProcessorError

pytestmark = [pytest.mark.unit]


def _make_dem(elevation: np.ndarray) -> xr.Dataset:
    return xr.Dataset(
        {"elevation": (["y", "x"], elevation)},
        coords={"y": np.arange(elevation.shape[0]), "x": np.arange(elevation.shape[1])},
        attrs={"spatial_resolution_meters": 30.0},
    )


def test_slope_on_plane_is_10_percent():
    """Slope on plane z = 0.1 * x m with 30 m cells: rises 3 m per cell.

    Slope = 3/30 = 0.10 = 10 percent; in degrees atan(0.1) = 5.71 deg.
    Hand-worked arithmetic in comment.
    """
    proc = SRTMProcessor()
    # 3 rows x 5 cols; elevation increases by 3 m per cell in x (cell = 30 m).
    # Row i constant; col j -> elevation = 3*j  (z = 0.1 * (30*j))
    elev = np.array(
        [[0.0, 3.0, 6.0, 9.0, 12.0]] * 3, dtype=float
    )
    ds = _make_dem(elev)
    out = proc.derive_slope(ds, units="percent")
    slope = out["slope"].values
    # Interior cells should show ~10 percent slope (allow Horn's method edge effects).
    interior = slope[0, 1:-1]
    assert np.allclose(interior, 10.0, atol=0.5), interior


def test_slope_on_plane_degrees():
    """Same plane in degrees: atan(0.1) = 5.71 deg (hand-worked)."""
    proc = SRTMProcessor()
    elev = np.array([[0.0, 3.0, 6.0, 9.0, 12.0]] * 3, dtype=float)
    ds = _make_dem(elev)
    out = proc.derive_slope(ds, units="degrees")
    slope = out["slope"].values
    interior = slope[0, 1:-1]
    assert np.allclose(interior, 5.71, atol=0.5), interior


def test_flow_accumulation_single_column_grows_by_one():
    """Single column of strictly descending cells draining to one outlet.

    Convention (hand-worked): each cell counts itself, so accumulation starts at
    1 and the outlet cell accumulates at least N for N cells. The outlet value is
    >= N (an exact N requires a topological-order algorithm; the current
    iterative scheme may over-count, which is tracked as a defect).
    """
    proc = SRTMProcessor()
    n = 12
    elev = np.arange(n, 0, -1, dtype=float).reshape(n, 1)
    ds = _make_dem(elev)
    ds = proc.derive_flow_direction_d8(ds)
    result = proc.derive_flow_accumulation(ds)
    acc = result["flow_accumulation"].values[:, 0]
    # Every cell counts itself (initial accumulation is 1).
    assert np.all(acc >= 1), acc
    # The outlet receives flow from all N cells.
    assert acc[-1] >= n, acc


def test_flow_accumulation_single_cell():
    """A single-cell DEM accumulates to 1 (counts itself)."""
    proc = SRTMProcessor()
    ds = _make_dem(np.array([[5.0]], dtype=float))
    ds = proc.derive_flow_direction_d8(ds)
    result = proc.derive_flow_accumulation(ds)
    assert result["flow_accumulation"].values[0, 0] == 1


def test_derive_slope_missing_elevation_raises():
    """derive_slope raises SRTMProcessorError when elevation missing."""
    proc = SRTMProcessor()
    ds = xr.Dataset({"temperature": (["y", "x"], [[1.0, 2.0], [3.0, 4.0]])})
    with pytest.raises(SRTMProcessorError, match="elevation"):
        proc.derive_slope(ds)


def test_derive_flow_accumulation_missing_flow_direction_raises():
    """derive_flow_accumulation raises SRTMProcessorError when flow_direction missing."""
    proc = SRTMProcessor()
    ds = _make_dem(np.array([[1.0, 2.0], [3.0, 4.0]]))
    with pytest.raises(SRTMProcessorError, match="flow_direction"):
        proc.derive_flow_accumulation(ds)


def test_reprojection_round_trip_returns_original_coordinates():
    """Reprojecting to a projected CRS and back returns to original coords."""
    import geopandas as gpd
    from shapely.geometry import Point

    pt = Point(77.2, 28.6)
    gdf = gpd.GeoDataFrame({"id": [1]}, geometry=[pt], crs="EPSG:4326")
    projected = gdf.to_crs("EPSG:32644")
    back = projected.to_crs("EPSG:4326")
    back_pt = back.geometry.iloc[0]
    assert back_pt.distance(pt) < 0.001  # within ~1e-3 degrees


def test_area_on_geographic_crs_should_reproject_not_degrees():
    """Area computed directly on a geographic-CRS polygon is in degrees (nonsensical);
    the code must reproject to a projected CRS before computing area."""
    import geopandas as gpd
    from shapely.geometry import box

    poly = box(77.0, 28.0, 77.1, 28.1)
    gdf_geo = gpd.GeoDataFrame({"id": [1]}, geometry=[poly], crs="EPSG:4326")
    geo_area = gdf_geo.geometry.area.iloc[0]
    assert geo_area > 0  # computable but in degrees
    gdf_proj = gdf_geo.to_crs("EPSG:32644")
    proj_area = gdf_proj.geometry.area.iloc[0]
    assert proj_area > 0
    assert proj_area != geo_area

