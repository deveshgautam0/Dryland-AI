"""Area 9 — Water-harvesting structures tests.

Hand-worked expectations on a CheckDam with trap_efficiency=1.0 so all
captured runoff is available for storage.
"""

import pytest

from src.simulation.structures import CheckDam, StructureParameters

pytestmark = [pytest.mark.unit]


def _dam(capacity_m3: float = 100.0, trap_eff: float = 1.0) -> CheckDam:
    params = StructureParameters(
        structure_id="dam",
        structure_type="check_dam",
        catchment_area_m2=10000.0,
        storage_capacity_m3=capacity_m3,
        trap_efficiency=trap_eff,
    )
    return CheckDam(params)


def test_structure_capacity_limit():
    """Storage never exceeds capacity even when runoff far exceeds it."""
    dam = _dam(100.0)
    result = dam.simulate_time_step(runoff_m3=500.0, duration_hr=24.0)
    assert dam.current_storage_m3 == pytest.approx(100.0)
    assert result.storage_remaining_m3 == pytest.approx(100.0)
    assert result.capacity_utilisation == pytest.approx(1.0)


def test_structure_overflow_equals_excess_only():
    """Overflow equals captured runoff minus available capacity (excess only)."""
    dam = _dam(100.0)
    # First fill to capacity
    dam.simulate_time_step(runoff_m3=200.0, duration_hr=24.0)
    assert dam.current_storage_m3 == 100.0
    # Additional runoff: captured=200, available=0 -> overflow=200
    result = dam.simulate_time_step(runoff_m3=200.0, duration_hr=24.0)
    assert result.overflow_m3 == pytest.approx(200.0)
    assert dam.current_storage_m3 == pytest.approx(100.0)


def test_evaporation_and_seepage_never_exceed_stored_water():
    """Losses larger than stored water are clamped to stored water."""
    dam = _dam(100.0)
    dam.simulate_time_step(runoff_m3=100.0, duration_hr=24.0)
    assert dam.current_storage_m3 == pytest.approx(100.0)
    # Request 500 m3 evaporation + 500 m3 seepage, only 100 m3 stored
    dam.simulate_time_step(
        runoff_m3=0.0, duration_hr=24.0,
        evaporation_loss_m3=500.0, seepage_loss_m3=500.0,
    )
    # Losses are clamped to stored water, so storage reaches zero (never negative).
    assert dam.current_storage_m3 == pytest.approx(0.0)


def test_empty_full_empty_cycle_conserves_water():
    """Fill to full then drain completely; net storage returns to zero."""
    dam = _dam(100.0)
    r1 = dam.simulate_time_step(runoff_m3=100.0, duration_hr=24.0)
    assert dam.current_storage_m3 == pytest.approx(100.0)
    r2 = dam.simulate_time_step(
        runoff_m3=0.0, duration_hr=24.0,
        evaporation_loss_m3=100.0, seepage_loss_m3=0.0,
    )
    assert dam.current_storage_m3 == pytest.approx(0.0)
    # Water out = water stored (100 m3) via losses
    assert r2.evaporation_loss_m3 == pytest.approx(100.0)


def test_invalid_dimensions_rejected():
    """Zero or negative capacity / height are rejected."""
    with pytest.raises(ValueError, match="non-negative"):
        CheckDam(StructureParameters(
            structure_id="bad", structure_type="check_dam",
            catchment_area_m2=10000.0, storage_capacity_m3=-10.0,
        ))
    with pytest.raises(ValueError, match="positive"):
        from src.simulation.structures import create_check_dam
        create_check_dam(
            structure_id="bad", catchment_area_m2=10000.0,
            dam_height_m=0.0, trap_efficiency=0.6,
        )
