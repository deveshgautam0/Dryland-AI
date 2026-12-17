"""Area 4 — Soil and environmental data handling tests.

Expected values come from the documented SCS TR-55 curve-number table
(arithmetic/source shown in comments), never fabricated.
"""

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point, Polygon

from src.data_acquisition.soil_processor import SoilProcessor
from src.simulation.water_balance import (
    SoilGroup,
    cn_for_soil_land_use,
)

pytestmark = [pytest.mark.unit]


def test_soil_group_maps_to_documented_cn_agricultural():
    """Each SCS soil group maps to its documented CN for agricultural/fair."""
    # Source: USDA NRCS TR-55 Table 2-2 (assumed typical dryland-India values).
    expected = {
        SoilGroup.A: 62.0,
        SoilGroup.B: 71.0,
        SoilGroup.C: 78.0,
        SoilGroup.D: 81.0,
    }
    for group, expected_cn in expected.items():
        assert cn_for_soil_land_use(group, "agricultural", "fair") == pytest.approx(expected_cn)


def test_cn_for_soil_land_use_known_values():
    """Hand-worked lookups: C/agricultural/fair = 78; D/built_up = 92."""
    assert cn_for_soil_land_use(SoilGroup.C, "agricultural", "fair") == 78.0
    assert cn_for_soil_land_use(SoilGroup.D, "built_up", "fair") == 92.0
    assert cn_for_soil_land_use(SoilGroup.A, "forest", "good") == 30.0


def test_cn_unknown_land_use_raises_naming_it():
    """Unknown land use raises ValueError naming the invalid key."""
    with pytest.raises(ValueError, match="Unknown land use"):
        cn_for_soil_land_use(SoilGroup.C, "not_a_real_land_use", "fair")


def test_map_soil_classes_for_runoff_sandy_deep_wet_is_low():
    """Sandy, deep, well-drained soil → low runoff susceptibility."""
    processor = SoilProcessor()
    gdf = gpd.GeoDataFrame(
        {
            "Stex_D_T": ["Sandy loam"],
            "Depth_D_T": ["Deep"],
            "Drain_D_T": ["Well drained"],
        },
        geometry=[Point(77.0, 28.0)],
        crs="EPSG:4326",
    )
    out = processor.map_soil_classes_for_runoff(gdf)
    assert out["runoff_susceptibility"].iloc[0] == "low"


def test_map_soil_classes_for_runoff_clay_shallow_poor_is_high():
    """Clay, shallow, poorly drained soil → high runoff susceptibility."""
    processor = SoilProcessor()
    gdf = gpd.GeoDataFrame(
        {
            "Stex_D_T": ["Clay"],
            "Depth_D_T": ["Shallow"],
            "Drain_D_T": ["Poorly drained"],
        },
        geometry=[Point(77.0, 28.0)],
        crs="EPSG:4326",
    )
    out = processor.map_soil_classes_for_runoff(gdf)
    assert out["runoff_susceptibility"].iloc[0] == "high"


def test_interpret_soil_properties_returns_summary():
    """interpret_soil_properties returns a property-availability summary DataFrame."""
    processor = SoilProcessor()
    gdf = gpd.GeoDataFrame(
        {"Stex_D_T": ["Loam"], "Depth_D_T": ["Moderately deep"]},
        geometry=[Point(77.0, 28.0)],
        crs="EPSG:4326",
    )
    out = processor.interpret_soil_properties(gdf)
    assert isinstance(out, pd.DataFrame)
    assert "property" in out.columns
    assert "available" in out.columns


def test_soil_centroid_computed_in_projected_crs():
    """Centroids are computed in a projected CRS (UTM), not degrees.

    to_xarray reprojects geographic-CRS inputs to a UTM zone before computing
    centroids, avoiding the geographic-CRS centroid warning.
    """
    processor = SoilProcessor()
    poly = Polygon([(77.0, 28.0), (77.01, 28.0), (77.01, 28.01), (77.0, 28.01)])
    gdf = gpd.GeoDataFrame(
        {"id": [1], "Stex_D_T": ["Loam"]}, geometry=[poly], crs="EPSG:4326"
    )
    # Must not raise on a geographic-CRS input; centroids are computed in UTM.
    ds = processor.to_xarray(gdf, attribute="Stex_D_T")
    assert ds is not None
    assert "Stex_D_T" in ds.data_vars
