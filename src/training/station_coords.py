"""Station coordinate cleaning and validation.

Corrects latitude/longitude field swaps and other single-digit or
decimal-minute transcription errors in CGWB station coordinates, using
only geometric evidence:

  1. inside the Himachal Pradesh boundary,
  2. inside the polygon of the district named in the file,
  3. within ``max_km`` of at least one other station of the same district.

A correction is accepted only when exactly one candidate transform
satisfies all three tests; otherwise the station is marked
``excluded`` and kept out of location-dependent work. No coordinate is
ever guessed.

All geometry is handled in a projected CRS (EPSG:7755, India) so that
distances are in metres.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from pyproj import Transformer
from shapely.geometry import Point, Polygon

_TRANSFORMER_4326_TO_7755 = Transformer.from_crs(
    "EPSG:4326", "EPSG:7755", always_xy=True
)


def _to_point(lat: float, lon: float) -> Optional[Point]:
    """Return a Point in EPSG:7755, or None if the transform fails."""
    try:
        x, y = _TRANSFORMER_4326_TO_7755.transform(lon, lat)
    except Exception:
        return None
    return Point(x, y)


def candidate_transforms(lat: float, lon: float):
    """Yield (name, lat, lon) candidate corrections for a coordinate pair.

    Candidates: original, lat/lon swapped, divide by 10 or 100, negate one
    or both, and degrees-and-decimal-minutes read as decimal degrees
    (e.g. 31.45 interpreted as 31 deg 45 min = 31.75 deg).
    """

    def dms_conv(v: float) -> float:
        s = f"{float(v):.5f}"
        if "." in s:
            deg_s, frac = s.split(".")
            deg = int(deg_s)
            minutes = int(frac[:2]) if len(frac) >= 2 else int(frac)
            return deg + minutes / 60.0
        return float(v)

    yield ("original", lat, lon)
    yield ("swapped", lon, lat)
    yield ("lat_div10", lat / 10.0, lon)
    yield ("lon_div10", lat, lon / 10.0)
    yield ("lat_div100", lat / 100.0, lon)
    yield ("lon_div100", lat, lon / 100.0)
    yield ("lat_neg", -lat, lon)
    yield ("lon_neg", lat, -lon)
    yield ("both_neg", -lat, -lon)
    yield ("lat_dms", dms_conv(lat), lon)
    yield ("lon_dms", lat, dms_conv(lon))


@dataclass
class CoordinateResult:
    station: str
    district: str
    original_lat: float
    original_lon: float
    final_lat: Optional[float]
    final_lon: Optional[float]
    coord_status: str  # ok | fixed_swap | fixed_other | excluded
    evidence: str
    transform_used: Optional[str] = None


def validate_station_coordinates(
    station: str,
    district: str,
    lat: float,
    lon: float,
    hp_polygon: Polygon,
    district_polygon: Polygon,
    same_district_points: list[Point],
    max_km: float = 25.0,
) -> CoordinateResult:
    """Validate and correct one station's coordinates.

    Parameters
    ----------
    station, district:
        Station name and the district named in the source file.
    lat, lon:
        Raw latitude / longitude as recorded.
    hp_polygon:
        Himachal Pradesh boundary in EPSG:7755.
    district_polygon:
        Polygon of the district named in the file, in EPSG:7755.
    same_district_points:
        Points (EPSG:7755) of other stations in the same district, used for
        the 25 km proximity test.
    max_km:
        Maximum distance (km) to a same-district station.

    Returns
    -------
    CoordinateResult
        ``coord_status`` is one of ``ok``, ``fixed_swap``, ``fixed_other``,
        ``excluded``.
    """
    max_m = max_km * 1000.0
    candidates = list(candidate_transforms(lat, lon))
    accepted = []

    for name, tlat, tlon in candidates:
        pt = _to_point(tlat, tlon)
        if pt is None:
            continue
        in_hp = hp_polygon.covers(pt)
        in_district = district_polygon.covers(pt)
        near = any(pt.distance(other) <= max_m for other in same_district_points)
        if in_hp and in_district and near:
            accepted.append((name, tlat, tlon))

    if len(accepted) == 1:
        name, tlat, tlon = accepted[0]
        if name == "original":
            status = "ok"
            evidence = "original coordinates inside HP boundary and inside named district polygon"
        elif name == "swapped":
            status = "fixed_swap"
            evidence = (
                "latitude/longitude fields swapped; swapped coords inside HP "
                "boundary and inside named district polygon"
            )
        else:
            status = "fixed_other"
            evidence = f"coordinate corrected via {name}; corrected coords inside "
            "HP boundary, inside named district polygon, within "
            f"{max_km} km of a same-district station"
        return CoordinateResult(
            station=station,
            district=district,
            original_lat=lat,
            original_lon=lon,
            final_lat=tlat,
            final_lon=tlon,
            coord_status=status,
            evidence=evidence,
            transform_used=name,
        )

    # Zero or more than one candidate satisfies all three -> exclude.
    return CoordinateResult(
        station=station,
        district=district,
        original_lat=lat,
        original_lon=lon,
        final_lat=lat,
        final_lon=lon,
        coord_status="excluded",
        evidence=(
            "excluded_coordinates_unresolved: no candidate transform (swap, "
            "divide by 10/100, negate, degrees-minutes-as-decimal) satisfies "
            "all of: inside HP boundary, inside named district polygon, "
            f"within {max_km} km of a same-district station"
        ),
        transform_used=None,
    )
