"""Station coordinate cleaning tests (SYNTHETIC fixtures).

All fixtures are hand-made and labelled SYNTHETIC: they exercise the
coordinate-correction logic, not any real station. The real station
corrections live in ``data/processed/cgwb_station_locations.csv``.

Covered behaviours (F1 steps 3-4):
* a swapped lat/lon pair is detected and corrected (fixed_swap);
* a point for which no candidate transform satisfies all three tests is
  marked ``excluded`` (excluded_coordinates_unresolved);
* a point inside HP and within 25 km of a same-district station but NOT
  inside its named district polygon is flagged excluded.
"""

import pytest
from shapely.geometry import Polygon

from src.training.station_coords import (
    CoordinateResult,
    candidate_transforms,
    validate_station_coordinates,
)
from src.training.station_coords import _to_point  # noqa: F401 (transformer import)


# ---------------------------------------------------------------------------
# Synthetic fixtures (degrees). HP boundary covers lon 75-80, lat 30-34.
# ---------------------------------------------------------------------------

_HP_LONLAT = [
    (75.0, 30.0), (80.0, 30.0), (80.0, 34.0), (75.0, 34.0),
]
_HP_POLYGON = Polygon([_to_point(lat, lon) for (lon, lat) in _HP_LONLAT])


def _polygon(lonlat_ring):
    return Polygon([_to_point(lat, lon) for (lon, lat) in lonlat_ring])


# "Una" district: a small box inside HP around (lon 76.45, lat 31.45).
_UNA_LONLAT = [
    (76.40, 31.40), (76.50, 31.40), (76.50, 31.50), (76.40, 31.50),
]
_UNA_POLYGON = _polygon(_UNA_LONLAT)
_UNA_POINTS = [_to_point(lat, lon) for (lon, lat) in _UNA_LONLAT]


# ---------------------------------------------------------------------------
# candidate_transforms
# ---------------------------------------------------------------------------


def test_candidate_transforms_includes_original_and_swapped():
    transforms = list(candidate_transforms(31.5, 76.5))
    assert (31.5, 76.5) in [(tlat, tlon) for (_, tlat, tlon) in transforms]
    assert (76.5, 31.5) in [(tlat, tlon) for (_, tlat, tlon) in transforms]


def test_candidate_transforms_dms_conversion():
    transforms = dict(
        (name, (tlat, tlon)) for (name, tlat, tlon) in candidate_transforms(31.45, 76.30)
    )
    # 31.45 read as 31 deg 45 min = 31.75 deg
    assert transforms["lat_dms"][0] == pytest.approx(31.75, abs=1e-9)
    # 76.30 read as 76 deg 30 min = 76.50 deg
    assert transforms["lon_dms"][1] == pytest.approx(76.50, abs=1e-9)


# ---------------------------------------------------------------------------
# validate_station_coordinates
# ---------------------------------------------------------------------------


def test_swapped_pair_is_detected_and_corrected():
    """Jahu-like raw coordinates (lat=76.72, lon=31.58): raw pair is outside
    HP (latitude out of range), swapping puts the point inside HP, inside the
    Una district and near a same-district station -> fixed_swap."""
    una_polygon = _polygon([
        (76.40, 31.40), (77.00, 31.40), (77.00, 31.90), (76.40, 31.90),
    ])
    una_points = [_to_point(lat, lon) for (lon, lat) in [(76.70, 31.58), (76.75, 31.55)]]
    result = validate_station_coordinates(
        station="Jahu",
        district="Hamirpur",
        lat=76.72,
        lon=31.58,
        hp_polygon=_HP_POLYGON,
        district_polygon=una_polygon,
        same_district_points=una_points,
        max_km=25.0,
    )
    assert isinstance(result, CoordinateResult)
    assert result.coord_status == "fixed_swap", result.evidence
    assert result.transform_used == "swapped"
    assert result.final_lat == pytest.approx(31.58, abs=1e-9)
    assert result.final_lon == pytest.approx(76.72, abs=1e-9)
    assert "swapped" in result.evidence


def test_ambiguous_point_is_excluded():
    """Jahu-like raw coordinates (lat=76.72, lon=31.58) against a district
    polygon that does NOT contain the swapped point: original is outside HP
    (latitude out of range), swapped is inside HP but outside the district,
    no candidate satisfies all three -> excluded."""
    other_polygon = _polygon([
        (76.00, 31.00), (76.40, 31.00), (76.40, 32.00), (76.00, 32.00),
    ])
    other_points = [_to_point(lat, lon) for (lon, lat) in [(76.70, 31.58)]]
    result = validate_station_coordinates(
        station="Jahu",
        district="Other",
        lat=76.72,
        lon=31.58,
        hp_polygon=_HP_POLYGON,
        district_polygon=other_polygon,
        same_district_points=other_points,
        max_km=25.0,
    )
    assert result.coord_status == "excluded", result.evidence
    assert result.transform_used is None
    assert "excluded_coordinates_unresolved" in result.evidence


def test_point_inside_wrong_district_is_flagged():
    """Jassur-like raw coordinates (lat=32.29, lon=76.09): inside HP and near
    same-district stations but NOT inside the named district polygon
    (lon 76.09 > district max lon 76.05) -> excluded."""
    kangra_polygon = _polygon([
        (76.00, 32.00), (76.05, 32.00), (76.05, 32.30), (76.00, 32.30),
    ])
    kangra_points = [_to_point(lat, lon) for (lon, lat) in [(76.08, 32.28), (76.10, 32.30)]]
    result = validate_station_coordinates(
        station="Jassur",
        district="Kangra",
        lat=32.29,
        lon=76.09,
        hp_polygon=_HP_POLYGON,
        district_polygon=kangra_polygon,
        same_district_points=kangra_points,
        max_km=25.0,
    )
    assert result.coord_status == "excluded", result.evidence
    assert result.final_lat == pytest.approx(32.29, abs=1e-9)
    assert result.final_lon == pytest.approx(76.09, abs=1e-9)


def test_ok_point_is_accepted_as_is():
    """A point already inside HP, inside its district, and near a same-district
    station is accepted with coord_status 'ok'."""
    result = validate_station_coordinates(
        station="Pubowal",
        district="Una",
        lat=31.48,
        lon=76.47,
        hp_polygon=_HP_POLYGON,
        district_polygon=_UNA_POLYGON,
        same_district_points=_UNA_POINTS,
        max_km=25.0,
    )
    assert result.coord_status == "ok", result.evidence
    assert result.transform_used == "original"
    assert result.final_lat == pytest.approx(31.48, abs=1e-9)
    assert result.final_lon == pytest.approx(76.47, abs=1e-9)
