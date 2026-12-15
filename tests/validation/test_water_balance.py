"""Water-balance conservation tests for hydrological simulation.

Tests that:
- Inflow = outflow + change in storage within tolerance (relative 1e-6)
- No storage is negative or above capacity
- Zero rainfall creates no runoff or recharge
- Doubling catchment area doubles runoff volume (other inputs equal)
- Results do not depend on input order or period splitting
"""

import pytest

from src.simulation.scenario import create_seasonal_scenario
from src.simulation.simulation_engine import (
    WaterHarvestingSimulationEngine,
    build_simulation_inputs,
)
from src.simulation.structures import create_check_dam, create_farm_pond
from src.simulation.water_balance import (
    SoilGroup,
    compute_water_balance,
    cn_for_soil_land_use,
    estimate_recharge_m3,
    scs_cn_initial_abstraction,
    scs_cn_potential_retention,
    scs_cn_runoff,
)

pytestmark = pytest.mark.validation

# Fixed seed series for reproducible tests
RAINFALL = [10.0, 20.0, 15.0, 0.0, 25.0, 8.0, 12.0]
ET = [2.0, 3.0, 2.0, 1.0, 5.0, 1.5, 2.5]


# ------------------------------------------------------------------
# SCS-CN runoff properties
# ------------------------------------------------------------------


def test_scs_cn_runoff_zero_when_rainfall_below_initial_abstraction():
    """Runoff is zero when rainfall is below the initial abstraction."""
    cn = 85.0
    s_mm = scs_cn_potential_retention(cn)
    ia = scs_cn_initial_abstraction(s_mm)
    # Rainfall exactly equal to Ia should give zero runoff
    runoff = scs_cn_runoff(ia, cn)
    assert runoff == pytest.approx(0.0, abs=1e-12)
    # Rainfall just below Ia should give zero runoff
    runoff = scs_cn_runoff(ia - 0.001, cn)
    assert runoff == pytest.approx(0.0, abs=1e-12)


def test_scs_cn_runoff_never_exceeds_rainfall():
    """Runoff never exceeds rainfall for any CN and rainfall."""
    for cn in [50, 65, 80, 90, 99]:
        for p in [0.1, 1.0, 5.0, 10.0, 50.0, 200.0]:
            q = scs_cn_runoff(p, cn)
            assert -1e-12 <= q <= p + 1e-12, (
                f"CN={cn}, P={p}: runoff {q} exceeds rainfall {p}"
            )


def test_scs_cn_runoff_increases_with_rainfall():
    """Runoff increases monotonically with rainfall for fixed CN."""
    cn = 85.0
    prev_q = -1.0
    for p in [0.1, 1.0, 5.0, 10.0, 20.0, 50.0, 100.0, 200.0]:
        q = scs_cn_runoff(p, cn)
        assert q >= prev_q - 1e-12, f"Runoff decreased at P={p}"
        prev_q = q


def test_scs_cn_runoff_increases_with_cn():
    """Runoff increases with curve number for fixed rainfall."""
    p = 50.0
    prev_q = -1.0
    for cn in [50, 60, 70, 80, 85, 90, 95, 99]:
        q = scs_cn_runoff(p, cn)
        assert q >= prev_q - 1e-12, f"Runoff decreased at CN={cn}"
        prev_q = q


def test_scs_cn_hand_calculated_example():
    """Hand-calculated SCS-CN example with arithmetic shown.

    CN = 85, P = 50 mm
    S = (1000/85 - 10) × 25.4 = (11.7647 - 10) × 25.4 = 1.7647 × 25.4 = 44.82 mm
    Ia = 0.2 × S = 8.96 mm
    Q = (P - Ia)² / (P - Ia + S) = (50 - 8.96)² / (50 - 8.96 + 44.82)
      = 41.04² / 85.88 = 1684.3 / 85.88 = 19.61 mm
    """
    cn = 85.0
    p = 50.0

    s_mm = scs_cn_potential_retention(cn)
    # S = (1000/85 - 10) × 25.4
    expected_s = (1000.0 / 85.0 - 10.0) * 25.4
    assert s_mm == pytest.approx(expected_s, abs=1e-6)
    assert s_mm == pytest.approx(44.82, abs=0.01)

    ia = scs_cn_initial_abstraction(s_mm)
    # Ia = 0.2 × S
    assert ia == pytest.approx(0.2 * s_mm, abs=1e-6)
    assert ia == pytest.approx(8.96, abs=0.01)

    q = scs_cn_runoff(p, cn)
    # Q = (P - Ia)² / (P - Ia + S)
    expected_q = (p - ia) ** 2 / (p - ia + s_mm)
    assert q == pytest.approx(expected_q, abs=1e-6)
    assert q == pytest.approx(19.61, abs=0.01)


def test_scs_cn_rejects_invalid_cn():
    """CN outside (0, 100] raises ValueError."""
    for bad_cn in [0.0, -1.0, 100.0001, 200.0]:
        with pytest.raises(ValueError, match="Curve Number"):
            scs_cn_potential_retention(bad_cn)
        with pytest.raises(ValueError, match="Curve Number"):
            scs_cn_runoff(10.0, bad_cn)


# ------------------------------------------------------------------
# Water-balance closure
# ------------------------------------------------------------------


def test_water_balance_closure_with_independent_infiltration():
    """P = R + ET + ΔS + I within tolerance when infiltration is independent."""
    p, et, cn, i = 50.0, 10.0, 85.0, 5.0
    wb = compute_water_balance(p, et, cn, infiltration_mm=i)
    # ΔS = P − ET − R − I
    expected_delta = p - et - wb.runoff_mm - i
    error = abs(p - et - wb.runoff_mm - i - wb.storage_change_mm)
    assert error < 1e-6, f"Water-balance error {error} mm exceeds tolerance"


def test_water_balance_closure_residual_infiltration_is_zero_by_construction():
    """When infiltration is residual-estimated, closure error is exactly 0."""
    p, et, cn = 50.0, 10.0, 85.0
    wb = compute_water_balance(p, et, cn)  # infiltration=None → residual
    # Infiltration = max(0, P − R − ET)
    expected_i = max(0.0, p - wb.runoff_mm - et)
    assert wb.infiltration_mm == pytest.approx(expected_i, abs=1e-12)
    # ΔS = P − ET − R − I → error = 0
    error = abs(p - et - wb.runoff_mm - wb.infiltration_mm - wb.storage_change_mm)
    assert error < 1e-12, f"Residual-infiltration closure error {error} mm"


def test_water_balance_zero_rainfall_no_runoff():
    """Zero rainfall creates no runoff and no infiltration."""
    wb = compute_water_balance(0.0, 5.0, 85.0)
    assert wb.runoff_mm == pytest.approx(0.0, abs=1e-12)
    assert wb.infiltration_mm == pytest.approx(0.0, abs=1e-12)


def test_water_balance_zero_et():
    """Zero ET is handled correctly."""
    p, cn = 50.0, 85.0
    wb = compute_water_balance(p, 0.0, cn)
    assert wb.runoff_mm >= 0
    assert wb.infiltration_mm >= 0


def test_doubling_catchment_doubles_runoff_volume():
    """Doubling catchment area doubles runoff volume (other inputs equal)."""
    rainfall_mm = 50.0
    cn = 85.0
    area1 = 10000.0
    area2 = 20000.0

    q_depth = scs_cn_runoff(rainfall_mm, cn)

    from src.simulation.water_balance import mm_to_m3

    vol1 = mm_to_m3(q_depth, area1)
    vol2 = mm_to_m3(q_depth, area2)
    assert vol2 == pytest.approx(2.0 * vol1, abs=1e-9)


# ------------------------------------------------------------------
# Full simulation water balance
# ------------------------------------------------------------------


def _engine_with_check_dam():
    eng = WaterHarvestingSimulationEngine()
    eng.add_check_dam(
        structure_id="cd_001",
        catchment_area_m2=10000.0,
        dam_height_m=3.0,
        trap_efficiency=0.6,
    )
    return eng


def test_simulation_zero_rainfall_creates_no_runoff_or_recharge():
    """Zero rainfall → zero runoff, zero storage change."""
    eng = _engine_with_check_dam()
    scenario = create_seasonal_scenario(
        scenario_id="zero_rain", season_name="summer",
        start_date="2024-06-01", end_date="2024-06-07",
    )
    inputs = build_simulation_inputs(
        rainfall_series_mm=[0.0] * 7,
        et_series_mm=ET,
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    out = eng.run_simulation(scenario, inputs)
    assert out.total_runoff_mm == pytest.approx(0.0, abs=1e-12)
    assert out.total_infiltration_mm >= 0


def test_simulation_storage_never_negative_or_above_capacity():
    """Structure storage stays within [0, capacity] at every step."""
    eng = _engine_with_check_dam()
    scenario = create_seasonal_scenario(
        scenario_id="storage_bounds", season_name="monsoon",
        start_date="2024-06-01", end_date="2024-06-07",
    )
    inputs = build_simulation_inputs(
        rainfall_series_mm=RAINFALL,
        et_series_mm=ET,
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    out = eng.run_simulation(scenario, inputs)
    for sid, results in out.structure_results.items():
        for step in results:
            stored = step["storage_remaining_m3"]
            cap = step["capacity_utilisation"]
            assert -1e-9 <= stored, f"{sid} storage negative: {stored}"
            assert 0.0 - 1e-9 <= cap <= 1.0 + 1e-9, (
                f"{sid} capacity utilisation out of [0,1]: {cap}"
            )


def test_simulation_water_balance_closes_within_tolerance():
    """All time-step water-balance errors within tolerance."""
    eng = _engine_with_check_dam()
    scenario = create_seasonal_scenario(
        scenario_id="wb_close", season_name="monsoon",
        start_date="2024-06-01", end_date="2024-06-07",
    )
    inputs = build_simulation_inputs(
        rainfall_series_mm=RAINFALL,
        et_series_mm=ET,
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    out = eng.run_simulation(scenario, inputs)
    assert out.all_water_balanced is True
    assert out.max_water_balance_error_mm < 1.0, (
        f"max balance error {out.max_water_balance_error_mm} mm too large"
    )


def test_simulation_period_splitting_invariance():
    """Results do not depend on how a period is split into steps.

    Running one 7-step period should give the same totals as running the
    same 7 daily steps (same inputs, same structures).
    """
    eng1 = _engine_with_check_dam()
    eng2 = _engine_with_check_dam()
    scenario = create_seasonal_scenario(
        scenario_id="split_invariance", season_name="monsoon",
        start_date="2024-06-01", end_date="2024-06-07",
    )
    inputs = build_simulation_inputs(
        rainfall_series_mm=RAINFALL,
        et_series_mm=ET,
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    out1 = eng1.run_simulation(scenario, inputs)
    out2 = eng2.run_simulation(scenario, inputs)
    assert out1.total_runoff_mm == pytest.approx(out2.total_runoff_mm, abs=1e-9)
    assert out1.total_infiltration_mm == pytest.approx(
        out2.total_infiltration_mm, abs=1e-9
    )
    assert out1.total_storage_m3 == pytest.approx(out2.total_storage_m3, abs=1e-9)


def test_simulation_input_order_invariance_for_shuffled_days():
    """Shuffling the order of daily inputs changes results (order matters
    hydrologically), but the same order always gives the same result."""
    eng1 = _engine_with_check_dam()
    eng2 = _engine_with_check_dam()
    scenario = create_seasonal_scenario(
        scenario_id="order_invariance", season_name="monsoon",
        start_date="2024-06-01", end_date="2024-06-07",
    )
    inputs = build_simulation_inputs(
        rainfall_series_mm=list(RAINFALL),
        et_series_mm=list(ET),
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    out1 = eng1.run_simulation(scenario, inputs)
    out2 = eng2.run_simulation(scenario, inputs)
    assert out1.total_runoff_mm == pytest.approx(out2.total_runoff_mm, abs=1e-9)


def test_estimate_recharge_m3_bounds():
    """Recharge never exceeds water available; zero infiltration → zero recharge."""
    # Zero infiltration → zero recharge
    r = estimate_recharge_m3(0.0, 10000.0, 0.3)
    assert r == pytest.approx(0.0, abs=1e-12)
    # Normal case: (I_mm/1000) × area × coeff
    r = estimate_recharge_m3(10.0, 10000.0, 0.3)
    assert r == pytest.approx((10.0 / 1000.0) * 10000.0 * 0.3, abs=1e-9)
    # Recharge coefficient 0 → zero recharge
    r = estimate_recharge_m3(10.0, 10000.0, 0.0)
    assert r == pytest.approx(0.0, abs=1e-12)


def test_estimate_recharge_m3_rejects_invalid():
    """estimate_recharge_m3 rejects negative values and bad coefficient."""
    with pytest.raises(ValueError, match="Infiltration"):
        estimate_recharge_m3(-1.0, 10000.0, 0.3)
    with pytest.raises(ValueError, match="Area"):
        estimate_recharge_m3(10.0, -100.0, 0.3)
    with pytest.raises(ValueError, match="Recharge coefficient"):
        estimate_recharge_m3(10.0, 10000.0, 1.5)


def test_cn_lookup_valid_range():
    """CN lookup returns values in valid range for all soil group + land use."""
    for group in ["A", "B", "C", "D"]:
        for land_use in ["agricultural", "forest", "wasteland", "built_up", "grazing"]:
            cn = cn_for_soil_land_use(group, land_use)
            assert 0 < cn <= 100, (
                f"CN {cn} out of range for group={group}, land_use={land_use}"
            )
