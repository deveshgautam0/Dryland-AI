"""Unit conversion and dimensional consistency tests for hydrological calculations.

Tests that:
- 1 mm over 1 m² = 0.001 m³ = 1 litre
- 1 mm over 1 ha (10,000 m²) = 10 m³
- mm_to_m3 and m3_to_mm are exact inverses
- mm_day_to_m3_day matches mm_to_m3 for daily rate
- All depth/volume conversions preserve units correctly
"""

import pytest

from src.simulation.water_balance import (
    mm_day_to_m3_day,
    mm_to_m3,
    m3_to_mm,
)

pytestmark = pytest.mark.validation


def test_mm_to_m3_one_mm_over_one_m2():
    """1 mm over 1 m² = 0.001 m³ = 1 litre."""
    result = mm_to_m3(1.0, 1.0)
    assert result == pytest.approx(0.001, abs=1e-12)


def test_mm_to_m3_one_mm_over_one_hectare():
    """1 mm over 1 ha (10,000 m²) = 10 m³."""
    result = mm_to_m3(1.0, 10000.0)
    assert result == pytest.approx(10.0, abs=1e-9)


def test_mm_to_m3_ten_mm_over_one_hundred_m2():
    """10 mm over 100 m² = 1 m³."""
    result = mm_to_m3(10.0, 100.0)
    assert result == pytest.approx(1.0, abs=1e-12)


def test_mm_to_m3_zero_depth_gives_zero_volume():
    """Zero depth gives zero volume regardless of area."""
    assert mm_to_m3(0.0, 10000.0) == 0.0
    assert mm_to_m3(0.0, 1.0) == 0.0


def test_mm_to_m3_zero_area_gives_zero_volume():
    """Zero area gives zero volume regardless of depth."""
    assert mm_to_m3(100.0, 0.0) == 0.0


def test_mm_to_m3_negative_depth_raises():
    """Negative depth should raise ValueError."""
    with pytest.raises(ValueError, match="Depth"):
        mm_to_m3(-1.0, 100.0)


def test_mm_to_m3_negative_area_raises():
    """Negative area should raise ValueError."""
    with pytest.raises(ValueError, match="Area"):
        mm_to_m3(10.0, -100.0)


def test_m3_to_mm_one_m3_over_one_m2():
    """1 m³ over 1 m² = 1000 mm depth."""
    result = m3_to_mm(1.0, 1.0)
    assert result == pytest.approx(1000.0, abs=1e-9)


def test_m3_to_mm_ten_m3_over_one_hundred_m2():
    """10 m³ over 100 m² = 100 mm depth."""
    result = m3_to_mm(10.0, 100.0)
    assert result == pytest.approx(100.0, abs=1e-9)


def test_m3_to_mm_round_trip_with_mm_to_m3():
    """m3_to_mm(mm_to_m3(d, a), a) == d for positive d, a."""
    for depth_mm in [0.1, 1.0, 10.0, 100.0, 500.0]:
        for area_m2 in [1.0, 10.0, 100.0, 1000.0, 10000.0]:
            vol = mm_to_m3(depth_mm, area_m2)
            back = m3_to_mm(vol, area_m2)
            assert back == pytest.approx(depth_mm, rel=1e-9)


def test_mm_day_to_m3_day_matches_mm_to_m3():
    """mm_day_to_m3_day(rate, area) == mm_to_m3(rate, area) for daily rate."""
    for rate in [1.0, 5.0, 10.0, 100.0]:
        for area in [1.0, 100.0, 10000.0]:
            assert mm_day_to_m3_day(rate, area) == pytest.approx(
                mm_to_m3(rate, area), abs=1e-12
            )


def test_unit_conversion_dimensions_consistent():
    """Verify dimensional chain: mm → m³ → mm is identity."""
    depth_mm = 25.4  # 1 inch
    area_m2 = 1000.0
    vol_m3 = mm_to_m3(depth_mm, area_m2)
    # 25.4 mm over 1000 m² = 25.4 m³
    assert vol_m3 == pytest.approx(25.4, abs=1e-9)
    depth_back = m3_to_mm(vol_m3, area_m2)
    assert depth_back == pytest.approx(depth_mm, abs=1e-9)
