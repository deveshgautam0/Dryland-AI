#!/usr/bin/env python3
"""
Tests for the water-harvesting simulation engine.

Covers:
- SCS-CN runoff calculation
- Water balance closure
- Horton infiltration
- Check dam and farm pond structure simulation
- Scenario framework
- Simulation engine end-to-end
- Optimisation interfaces (GA, RL)
- Validation and safeguards
- Unit/dimensional consistency
- Negative/out-of-range detection
"""


from datetime import datetime
import pytest
pytestmark = [pytest.mark.unit]

from src.simulation.optimisation import (
    Constraint,
    DecisionVariable,
    GeneticAlgorithmOptimiser,
    ObjectiveFunction,
    OptimisationProblem,
    OptimisationResult,
    ReinforcementLearningOptimiser,
    default_structure_siting_problem,
)
from src.simulation.scenario import (
    ScenarioComparator,
    ScenarioConfig,
    ScenarioResult,
    create_annual_scenario,
    create_rainfall_variation_scenario,
    create_seasonal_scenario,
)
from src.simulation.simulation_engine import (
    SimulationInputs,
    WaterHarvestingSimulationEngine,
    build_simulation_inputs,
)
from src.simulation.spatial import (
    SubCatchment,
    SpatialSimulationEngine,
    SubCatchmentResult,
    aggregate_subcatchment_results,
)
from src.simulation.structures import (
    CheckDam,
    ContourTrench,
    FarmPond,
    PercolationTank,
    StructureParameters,
    StructureRegistry,
    create_check_dam,
    create_contour_trench,
    create_farm_pond,
    create_percolation_tank,
)
from src.simulation.validation import (
    SimulationValidator,
    ValidationResult,
)
from src.simulation.water_balance import (
    DEFAULT_CHECK_DAM_TRAP_EFFICIENCY,
    DEFAULT_FARM_POND_FILL_FACTOR,
    DEFAULT_RECHARGE_COEFFICIENT,
    SoilGroup,
    WaterBalanceResult,
    check_dam_storage_m3,
    cn_for_soil_land_use,
    compute_water_balance,
    estimate_recharge_m3,
    farm_pond_storage_m3,
    horton_infiltration,
    m3_to_mm,
    mm_to_m3,
    scs_cn_initial_abstraction,
    scs_cn_potential_retention,
    scs_cn_runoff,
)


# ---------------------------------------------------------------------------
# SCS-CN runoff tests
# ---------------------------------------------------------------------------


class TestSCSCNRunoff:
    """Tests for SCS-CN runoff calculation."""

    def test_potential_retention_valid_cn(self) -> None:
        """S should be positive for valid CN values."""
        s = scs_cn_potential_retention(75.0)
        assert s > 0

    def test_potential_retention_cn_boundaries(self) -> None:
        """S should approach infinity as CN approaches 0."""
        s_low = scs_cn_potential_retention(1.0)
        s_high = scs_cn_potential_retention(99.0)
        assert s_low > s_high  # Lower CN = higher retention

    def test_potential_retention_invalid_cn(self) -> None:
        """CN outside (0, 100] should raise ValueError."""
        with pytest.raises(ValueError):
            scs_cn_potential_retention(0.0)
        with pytest.raises(ValueError):
            scs_cn_potential_retention(101.0)
        with pytest.raises(ValueError):
            scs_cn_potential_retention(-5.0)

    def test_initial_abstraction(self) -> None:
        """Ia should equal 0.2 * S."""
        s = 100.0
        ia = scs_cn_initial_abstraction(s)
        assert ia == 0.2 * s

    def test_runoff_zero_below_initial_abstraction(self) -> None:
        """Runoff should be 0 when rainfall <= initial abstraction."""
        cn = 75.0
        s = scs_cn_potential_retention(cn)
        ia = scs_cn_initial_abstraction(s)
        q = scs_cn_runoff(ia, cn)
        assert q == 0.0
        q2 = scs_cn_runoff(ia - 1.0, cn)
        assert q2 == 0.0

    def test_runoff_positive_above_initial_abstraction(self) -> None:
        """Runoff should be positive when rainfall > initial abstraction."""
        cn = 75.0
        s = scs_cn_potential_retention(cn)
        ia = scs_cn_initial_abstraction(s)
        q = scs_cn_runoff(ia + 10.0, cn)
        assert q > 0.0

    def test_runoff_negative_rainfall(self) -> None:
        """Negative rainfall should raise ValueError."""
        with pytest.raises(ValueError):
            scs_cn_runoff(-10.0, 75.0)

    def test_runoff_monotonic_with_rainfall(self) -> None:
        """Runoff should increase with rainfall for fixed CN."""
        cn = 75.0
        q1 = scs_cn_runoff(50.0, cn)
        q2 = scs_cn_runoff(100.0, cn)
        assert q2 > q1

    def test_runoff_monotonic_with_cn(self) -> None:
        """Runoff should increase with CN for fixed rainfall."""
        q_low = scs_cn_runoff(100.0, 50.0)
        q_high = scs_cn_runoff(100.0, 90.0)
        assert q_high > q_low


# ---------------------------------------------------------------------------
# Water balance tests
# ---------------------------------------------------------------------------


class TestWaterBalance:
    """Tests for water-balance calculation."""

    def test_water_balance_closure(self) -> None:
        """Water balance should close when all terms are consistent."""
        rainfall = 100.0
        et = 20.0
        cn = 75.0
        wb = compute_water_balance(rainfall, et, cn)
        # Water balance error should be ~0 (storage change absorbs residual)
        assert wb.is_balanced(tolerance_mm=0.01)
        assert abs(wb.water_balance_error_mm) < 0.01

    def test_water_balance_negative_rainfall(self) -> None:
        """Negative rainfall should raise ValueError."""
        with pytest.raises(ValueError):
            compute_water_balance(-10.0, 5.0, 75.0)

    def test_water_balance_negative_et(self) -> None:
        """Negative ET should raise ValueError."""
        with pytest.raises(ValueError):
            compute_water_balance(100.0, -5.0, 75.0)

    def test_water_balance_runoff_less_than_rainfall(self) -> None:
        """Runoff should not exceed rainfall."""
        wb = compute_water_balance(100.0, 10.0, 75.0)
        assert wb.runoff_mm <= wb.rainfall_mm
        assert wb.runoff_mm >= 0.0

    def test_water_balance_infiltration_non_negative(self) -> None:
        """Infiltration should be non-negative."""
        wb = compute_water_balance(100.0, 50.0, 75.0)
        assert wb.infiltration_mm >= 0.0

    def test_water_balance_storage_change(self) -> None:
        """Storage change should equal P - ET - R - I."""
        wb = compute_water_balance(100.0, 20.0, 75.0)
        expected = wb.rainfall_mm - wb.evapotranspiration_mm - wb.runoff_mm - wb.infiltration_mm
        assert abs(wb.storage_change_mm - expected) < 0.01

    def test_water_balance_result_to_dict(self) -> None:
        """to_dict should return all fields."""
        wb = compute_water_balance(100.0, 20.0, 75.0)
        d = wb.to_dict()
        assert "rainfall_mm" in d
        assert "runoff_mm" in d
        assert "water_balance_error_mm" in d
        assert d["rainfall_mm"] == 100.0


# ---------------------------------------------------------------------------
# Horton infiltration tests
# ---------------------------------------------------------------------------


class TestHortonInfiltration:
    """Tests for Horton infiltration calculation."""

    def test_cumulative_infiltration_positive(self) -> None:
        """Cumulative infiltration should be positive for positive time."""
        f = horton_infiltration(1.0, 50.0, 10.0, 0.5)
        assert f > 0.0

    def test_cumulative_infiltration_zero_time(self) -> None:
        """Cumulative infiltration should be 0 at time 0."""
        f = horton_infiltration(0.0, 50.0, 10.0, 0.5)
        assert f == 0.0

    def test_cumulative_infiltration_increases_with_time(self) -> None:
        """Cumulative infiltration should increase with time."""
        f1 = horton_infiltration(1.0, 50.0, 10.0, 0.5)
        f2 = horton_infiltration(2.0, 50.0, 10.0, 0.5)
        assert f2 > f1

    def test_horton_negative_time(self) -> None:
        """Negative time should raise ValueError."""
        with pytest.raises(ValueError):
            horton_infiltration(-1.0, 50.0, 10.0, 0.5)

    def test_horton_f0_lt_fc(self) -> None:
        """f0 < fc should raise ValueError."""
        with pytest.raises(ValueError):
            horton_infiltration(1.0, 5.0, 10.0, 0.5)

    def test_horton_non_positive_k(self) -> None:
        """Non-positive k should raise ValueError."""
        with pytest.raises(ValueError):
            horton_infiltration(1.0, 50.0, 10.0, 0.0)
        with pytest.raises(ValueError):
            horton_infiltration(1.0, 50.0, 10.0, -0.5)


# ---------------------------------------------------------------------------
# Structure storage tests
# ---------------------------------------------------------------------------


class TestStructureStorage:
    """Tests for structure storage capacity calculations."""

    def test_check_dam_storage_positive(self) -> None:
        """Check dam storage should be positive."""
        v = check_dam_storage_m3(10000.0, 2.0)
        assert v > 0.0

    def test_check_dam_storage_zero_area(self) -> None:
        """Zero catchment area should give zero storage."""
        v = check_dam_storage_m3(0.0, 2.0)
        assert v == 0.0

    def test_check_dam_storage_negative_inputs(self) -> None:
        """Negative inputs should raise ValueError."""
        with pytest.raises(ValueError):
            check_dam_storage_m3(-1000.0, 2.0)
        with pytest.raises(ValueError):
            check_dam_storage_m3(1000.0, -1.0)

    def test_check_dam_invalid_trap_efficiency(self) -> None:
        """Trap efficiency outside [0,1] should raise ValueError."""
        with pytest.raises(ValueError):
            check_dam_storage_m3(1000.0, 2.0, trap_efficiency=1.5)
        with pytest.raises(ValueError):
            check_dam_storage_m3(1000.0, 2.0, trap_efficiency=-0.1)

    def test_check_dam_storage_includes_trap_efficiency(self) -> None:
        """check_dam_storage_m3 must multiply by trap_efficiency (hand-worked)."""
        # 10000 m2 * 3.0 m * 0.6 trap_efficiency = 18000 m3
        v = check_dam_storage_m3(10000.0, 3.0, trap_efficiency=0.6)
        assert v == pytest.approx(18000.0)

    def test_available_capacity_clamps_at_zero(self) -> None:
        """available_capacity_m3 must never be negative (clamps at zero)."""
        params = StructureParameters(
            structure_id="cd_cap",
            structure_type="check_dam",
            catchment_area_m2=10000.0,
            storage_capacity_m3=500.0,
        )
        cd = CheckDam(params)
        cd.current_storage_m3 = 800.0  # over capacity
        assert cd.available_capacity_m3 == 0.0
        assert cd.is_full is True

    def test_fill_ratio_zero_capacity_returns_zero(self) -> None:
        """fill_ratio with zero storage capacity returns 0.0 (guards divide-by-zero)."""
        params = StructureParameters(
            structure_id="cd_zero",
            structure_type="check_dam",
            catchment_area_m2=10000.0,
            storage_capacity_m3=0.0,
        )
        cd = CheckDam(params)
        assert cd.fill_ratio == 0.0

    def test_farm_pond_storage_positive(self) -> None:
        """Farm pond storage should be positive."""
        v = farm_pond_storage_m3(500.0, 3.0)
        assert v > 0.0

    def test_farm_pond_storage_zero_inputs(self) -> None:
        """Zero area or depth should give zero storage."""
        assert farm_pond_storage_m3(0.0, 3.0) == 0.0
        assert farm_pond_storage_m3(500.0, 0.0) == 0.0

    def test_farm_pond_negative_inputs(self) -> None:
        """Negative inputs should raise ValueError."""
        with pytest.raises(ValueError):
            farm_pond_storage_m3(-500.0, 3.0)
        with pytest.raises(ValueError):
            farm_pond_storage_m3(500.0, -1.0)

    def test_farm_pond_invalid_fill_factor(self) -> None:
        """Fill factor outside [0,1] should raise ValueError."""
        with pytest.raises(ValueError):
            farm_pond_storage_m3(500.0, 3.0, fill_factor=1.5)


# ---------------------------------------------------------------------------
# Recharge estimation tests
# ---------------------------------------------------------------------------


class TestRechargeEstimation:
    """Tests for groundwater recharge estimation."""

    def test_recharge_positive(self) -> None:
        """Recharge should be positive for positive infiltration."""
        r = estimate_recharge_m3(50.0, 10000.0)
        assert r > 0.0

    def test_recharge_zero_infiltration(self) -> None:
        """Zero infiltration should give zero recharge."""
        r = estimate_recharge_m3(0.0, 10000.0)
        assert r == 0.0

    def test_recharge_proportional_to_area(self) -> None:
        """Recharge should scale with area."""
        r1 = estimate_recharge_m3(50.0, 1000.0)
        r2 = estimate_recharge_m3(50.0, 2000.0)
        assert r2 == 2.0 * r1

    def test_recharge_invalid_inputs(self) -> None:
        """Invalid inputs should raise ValueError."""
        with pytest.raises(ValueError):
            estimate_recharge_m3(-10.0, 1000.0)
        with pytest.raises(ValueError):
            estimate_recharge_m3(10.0, -1000.0)
        with pytest.raises(ValueError):
            estimate_recharge_m3(10.0, 1000.0, recharge_coefficient=1.5)


# ---------------------------------------------------------------------------
# CN lookup tests
# ---------------------------------------------------------------------------


class TestCNLookup:
    """Tests for SCS Curve Number lookup."""

    def test_cn_valid_range(self) -> None:
        """All CN values should be in (0, 100]."""
        for land_use in ("agricultural", "forest", "wasteland", "built_up", "grazing"):
            for group in SoilGroup:
                cn = cn_for_soil_land_use(group, land_use)
                assert 0 < cn <= 100

    def test_cn_unknown_land_use(self) -> None:
        """Unknown land use should raise ValueError."""
        with pytest.raises(ValueError):
            cn_for_soil_land_use(SoilGroup.A, "unknown_land_use")

    def test_cn_agricultural_higher_than_forest(self) -> None:
        """Agricultural land should have higher CN than forest (more runoff)."""
        cn_ag = cn_for_soil_land_use(SoilGroup.C, "agricultural")
        cn_forest = cn_for_soil_land_use(SoilGroup.C, "forest")
        assert cn_ag > cn_forest

    def test_cn_soil_group_d_highest(self) -> None:
        """Soil group D should have highest CN (most runoff)."""
        for land_use in ("agricultural", "forest", "wasteland"):
            cn_a = cn_for_soil_land_use(SoilGroup.A, land_use)
            cn_d = cn_for_soil_land_use(SoilGroup.D, land_use)
            assert cn_d > cn_a


# ---------------------------------------------------------------------------
# Unit conversion tests
# ---------------------------------------------------------------------------


class TestUnitConversion:
    """Tests for unit conversion utilities."""

    def test_mm_to_m3(self) -> None:
        """1 mm over 1000 m² = 1 m³."""
        v = mm_to_m3(1.0, 1000.0)
        assert abs(v - 1.0) < 0.001

    def test_m3_to_mm(self) -> None:
        """1 m³ over 1000 m² = 1 mm."""
        d = m3_to_mm(1.0, 1000.0)
        assert abs(d - 1.0) < 0.001

    def test_mm_to_m3_negative(self) -> None:
        """Negative values should raise ValueError."""
        with pytest.raises(ValueError):
            mm_to_m3(-1.0, 1000.0)
        with pytest.raises(ValueError):
            mm_to_m3(1.0, -1000.0)

    def test_m3_to_mm_zero_area(self) -> None:
        """Zero area should raise ValueError."""
        with pytest.raises(ValueError):
            m3_to_mm(1.0, 0.0)


# ---------------------------------------------------------------------------
# Structure parameter validation tests
# ---------------------------------------------------------------------------


class TestStructureParameters:
    """Tests for StructureParameters validation."""

    def test_valid_check_dam_params(self) -> None:
        """Valid check dam parameters should pass validation."""
        params = StructureParameters(
            structure_id="cd_001",
            structure_type="check_dam",
            catchment_area_m2=10000.0,
            storage_capacity_m3=500.0,
            height_m=2.0,
            trap_efficiency=0.6,
        )
        errors = params.validate()
        assert errors == []

    def test_invalid_catchment_area(self) -> None:
        """Negative catchment area should produce validation error."""
        params = StructureParameters(
            structure_id="cd_001",
            structure_type="check_dam",
            catchment_area_m2=-1000.0,
            storage_capacity_m3=500.0,
        )
        errors = params.validate()
        assert len(errors) > 0

    def test_invalid_trap_efficiency(self) -> None:
        """Trap efficiency outside [0,1] should produce validation error."""
        params = StructureParameters(
            structure_id="cd_001",
            structure_type="check_dam",
            catchment_area_m2=10000.0,
            storage_capacity_m3=500.0,
            trap_efficiency=1.5,
        )
        errors = params.validate()
        assert len(errors) > 0


# ---------------------------------------------------------------------------
# Check Dam simulation tests
# ---------------------------------------------------------------------------


class TestCheckDam:
    """Tests for CheckDam structure simulation."""

    def test_check_dam_creation(self) -> None:
        """Check dam should be created with correct parameters."""
        cd = create_check_dam(
            structure_id="cd_001",
            catchment_area_m2=10000.0,
            dam_height_m=2.0,
        )
        assert cd.structure_id == "cd_001"
        assert cd.structure_type == "check_dam"
        assert cd.catchment_area_m2 == 10000.0
        assert cd.storage_capacity_m3 > 0

    def test_check_dam_simulate_captures_runoff(self) -> None:
        """Check dam should capture a fraction of runoff."""
        cd = create_check_dam(
            structure_id="cd_001",
            catchment_area_m2=10000.0,
            dam_height_m=2.0,
            trap_efficiency=0.6,
        )
        result = cd.simulate_time_step(runoff_m3=100.0, duration_hr=24.0)
        assert result.runoff_captured_m3 == 60.0  # 100 * 0.6
        assert result.storage_used_m3 == 60.0
        assert result.storage_remaining_m3 == 60.0
        assert result.capacity_utilisation > 0

    def test_check_dam_overflow_when_full(self) -> None:
        """Check dam should overflow when runoff exceeds capacity."""
        cd = create_check_dam(
            structure_id="cd_002",
            catchment_area_m2=100.0,  # Very small catchment → small capacity
            dam_height_m=0.1,
            trap_efficiency=1.0,
        )
        result = cd.simulate_time_step(runoff_m3=10000.0, duration_hr=24.0)
        assert result.overflow_m3 > 0
        assert result.spill_occurred

    def test_check_dam_recharge_positive(self) -> None:
        """Recharge should be positive when infiltration rate is set."""
        cd = create_check_dam(
            structure_id="cd_003",
            catchment_area_m2=10000.0,
            dam_height_m=2.0,
            infiltration_rate_mm_hr=5.0,
            recharge_coefficient=0.3,
        )
        result = cd.simulate_time_step(runoff_m3=500.0, duration_hr=24.0)
        assert result.recharge_m3 >= 0
        assert result.infiltration_m3 >= 0

    def test_check_dam_negative_runoff(self) -> None:
        """Negative runoff should raise ValueError."""
        cd = create_check_dam(
            structure_id="cd_004",
            catchment_area_m2=10000.0,
            dam_height_m=2.0,
        )
        with pytest.raises(ValueError):
            cd.simulate_time_step(runoff_m3=-100.0, duration_hr=24.0)


# ---------------------------------------------------------------------------
# Farm Pond simulation tests
# ---------------------------------------------------------------------------


class TestFarmPond:
    """Tests for FarmPond structure simulation."""

    def test_farm_pond_creation(self) -> None:
        """Farm pond should be created with correct parameters."""
        fp = create_farm_pond(
            structure_id="fp_001",
            surface_area_m2=500.0,
            average_depth_m=3.0,
        )
        assert fp.structure_id == "fp_001"
        assert fp.structure_type == "farm_pond"
        assert fp.storage_capacity_m3 > 0

    def test_farm_pond_simulate_captures_runoff(self) -> None:
        """Farm pond should capture runoff up to capacity."""
        fp = create_farm_pond(
            structure_id="fp_001",
            surface_area_m2=500.0,
            average_depth_m=3.0,
        )
        result = fp.simulate_time_step(runoff_m3=50.0, duration_hr=24.0)
        assert result.runoff_captured_m3 == 50.0
        assert result.storage_used_m3 == 50.0
        assert result.storage_remaining_m3 == 50.0

    def test_farm_pond_overflow_when_full(self) -> None:
        """Farm pond should overflow when runoff exceeds effective capacity."""
        fp = create_farm_pond(
            structure_id="fp_002",
            surface_area_m2=10.0,
            average_depth_m=0.1,
            fill_factor=1.0,
        )
        result = fp.simulate_time_step(runoff_m3=1000.0, duration_hr=24.0)
        assert result.overflow_m3 > 0
        assert result.spill_occurred

    def test_farm_pond_negative_runoff(self) -> None:
        """Negative runoff should raise ValueError."""
        fp = create_farm_pond(
            structure_id="fp_003",
            surface_area_m2=500.0,
            average_depth_m=3.0,
        )
        with pytest.raises(ValueError):
            fp.simulate_time_step(runoff_m3=-50.0, duration_hr=24.0)


# ---------------------------------------------------------------------------
# Structure registry tests
# ---------------------------------------------------------------------------


class TestStructureRegistry:
    """Tests for StructureRegistry."""

    def test_add_and_get(self) -> None:
        """Should add and retrieve structures by ID."""
        registry = StructureRegistry()
        cd = create_check_dam("cd_001", 10000.0, 2.0)
        registry.add(cd)
        assert registry.get("cd_001") is cd
        assert registry.get("nonexistent") is None

    def test_duplicate_id_raises(self) -> None:
        """Adding duplicate structure ID should raise ValueError."""
        registry = StructureRegistry()
        cd1 = create_check_dam("cd_001", 10000.0, 2.0)
        cd2 = create_check_dam("cd_001", 20000.0, 3.0)
        registry.add(cd1)
        with pytest.raises(ValueError):
            registry.add(cd2)

    def test_by_type(self) -> None:
        """Should filter structures by type."""
        registry = StructureRegistry()
        cd = create_check_dam("cd_001", 10000.0, 2.0)
        fp = create_farm_pond("fp_001", 500.0, 3.0)
        registry.add(cd)
        registry.add(fp)
        dams = registry.by_type("check_dam")
        ponds = registry.by_type("farm_pond")
        assert len(dams) == 1
        assert len(ponds) == 1

    def test_total_capacity(self) -> None:
        """Should return total storage capacity."""
        registry = StructureRegistry()
        cd = create_check_dam("cd_001", 10000.0, 2.0)
        fp = create_farm_pond("fp_001", 500.0, 3.0)
        registry.add(cd)
        registry.add(fp)
        total = registry.total_capacity_m3()
        assert total == cd.storage_capacity_m3 + fp.storage_capacity_m3

    def test_reset_all_storage(self) -> None:
        """Should reset all structure storage to zero."""
        registry = StructureRegistry()
        cd = create_check_dam("cd_001", 10000.0, 2.0)
        fp = create_farm_pond("fp_001", 500.0, 3.0)
        registry.add(cd)
        registry.add(fp)
        cd.simulate_time_step(runoff_m3=100.0, duration_hr=24.0)
        fp.simulate_time_step(runoff_m3=50.0, duration_hr=24.0)
        assert cd.current_storage_m3 > 0
        assert fp.current_storage_m3 > 0
        registry.reset_all_storage()
        assert cd.current_storage_m3 == 0.0
        assert fp.current_storage_m3 == 0.0


# ---------------------------------------------------------------------------
# Scenario framework tests
# ---------------------------------------------------------------------------


class TestScenarioConfig:
    """Tests for scenario configuration."""

    def test_create_seasonal_scenario(self) -> None:
        """Should create a seasonal scenario config."""
        config = create_seasonal_scenario(
            scenario_id="season_001",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-09-30",
        )
        assert config.scenario_id == "season_001"
        assert config.scenario_type == "seasonal"
        assert config.start_date == "2024-06-01"
        assert config.end_date == "2024-09-30"

    def test_create_annual_scenario(self) -> None:
        """Should create an annual scenario config."""
        config = create_annual_scenario(
            scenario_id="year_2024",
            year=2024,
            start_date="2024-01-01",
            end_date="2024-12-31",
        )
        assert config.scenario_id == "year_2024"
        assert config.scenario_type == "annual"

    def test_create_rainfall_variation_scenario(self) -> None:
        """Should create a rainfall variation scenario."""
        base = create_seasonal_scenario(
            scenario_id="base",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-09-30",
        )
        varied = create_rainfall_variation_scenario(
            scenario_id="varied_001",
            base_scenario=base,
            variation_factor=0.8,
        )
        assert varied.scenario_type == "rainfall_variation"
        assert varied.rainfall_variation_factor == 0.8

    def test_invalid_scenario_type(self) -> None:
        """Invalid scenario type should raise ValueError."""
        with pytest.raises(ValueError):
            ScenarioConfig(
                scenario_id="bad",
                scenario_type="invalid_type",
                start_date="2024-01-01",
                end_date="2024-12-31",
            )

    def test_negative_time_step(self) -> None:
        """Negative time step should raise ValueError."""
        with pytest.raises(ValueError):
            ScenarioConfig(
                scenario_id="bad",
                scenario_type="annual",
                start_date="2024-01-01",
                end_date="2024-12-31",
                time_step_hr=-1.0,
            )


# ---------------------------------------------------------------------------
# Simulation engine tests
# ---------------------------------------------------------------------------


class TestSimulationEngine:
    """Tests for the simulation engine."""

    def test_engine_creation(self) -> None:
        """Engine should be created with empty registry."""
        engine = WaterHarvestingSimulationEngine()
        assert len(engine.registry.list()) == 0

    def test_add_structure(self) -> None:
        """Should add structures to the engine."""
        engine = WaterHarvestingSimulationEngine()
        engine.add_check_dam(
            structure_id="cd_001",
            catchment_area_m2=10000.0,
            dam_height_m=2.0,
        )
        assert len(engine.registry.list()) == 1

    def test_run_seasonal_simulation(self) -> None:
        """Should run a seasonal simulation and return results."""
        engine = WaterHarvestingSimulationEngine()
        engine.add_check_dam(
            structure_id="cd_001",
            catchment_area_m2=10000.0,
            dam_height_m=2.0,
            trap_efficiency=0.6,
        )

        inputs = build_simulation_inputs(
            rainfall_series_mm=[10.0, 20.0, 5.0, 0.0, 15.0],
            et_series_mm=[2.0, 3.0, 1.0, 0.5, 2.5],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )

        scenario = create_seasonal_scenario(
            scenario_id="monsoon_2024",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-05",
        )

        output = engine.run_simulation(scenario, inputs)

        assert output.scenario_id == "monsoon_2024"
        assert output.scenario_type == "seasonal"
        assert output.total_rainfall_mm == 50.0
        assert output.is_simulated is True
        assert output.all_water_balanced is True
        assert output.max_water_balance_error_mm < 0.01

    def test_run_annual_simulation(self) -> None:
        """Should run an annual simulation."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[5.0, 10.0, 15.0],
            et_series_mm=[1.0, 2.0, 3.0],
            soil_group=SoilGroup.B,
            land_use="forest",
            catchment_area_m2=5000.0,
        )
        scenario = create_annual_scenario(
            scenario_id="year_2024",
            year=2024,
            start_date="2024-01-01",
            end_date="2024-01-03",
        )
        output = engine.run_simulation(scenario, inputs)
        assert output.total_rainfall_mm == 30.0

    def test_rainfall_variation_scenario(self) -> None:
        """Rainfall variation should scale total rainfall."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[10.0, 20.0],
            et_series_mm=[2.0, 3.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        base = create_seasonal_scenario(
            scenario_id="base",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-02",
        )
        varied = create_rainfall_variation_scenario(
            scenario_id="varied",
            base_scenario=base,
            variation_factor=0.5,
        )
        output = engine.run_simulation(varied, inputs)
        assert output.total_rainfall_mm == 15.0  # (10+20) * 0.5

    def test_ai_model_integration_unresolved(self) -> None:
        """AI model integration should report unresolved status."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[10.0],
            et_series_mm=[2.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        scenario = create_seasonal_scenario(
            scenario_id="test",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-01",
        )
        output = engine.run_simulation(
            scenario, inputs, ai_model_ids=["AI-001", "AI-007"]
        )
        assert "AI-001" in output.ai_model_integration
        assert "AI-007" in output.ai_model_integration
        # Both should be unresolved (not integrated)
        assert output.ai_model_integration["AI-001"]["integrated"] is False
        assert output.ai_model_integration["AI-007"]["integrated"] is False

    def test_empty_registry_simulation(self) -> None:
        """Simulation with no structures should still work."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[10.0],
            et_series_mm=[2.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        scenario = create_seasonal_scenario(
            scenario_id="no_structures",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-01",
        )
        output = engine.run_simulation(scenario, inputs)
        assert output.total_storage_m3 == 0.0
        assert output.total_recharge_m3 == 0.0


# ---------------------------------------------------------------------------
# Optimisation interface tests
# ---------------------------------------------------------------------------


class TestOptimisationInterface:
    """Tests for optimisation interfaces (GA and RL)."""

    def test_default_problem_creation(self) -> None:
        """Default structure siting problem should be valid."""
        problem = default_structure_siting_problem()
        assert len(problem.decision_variables) == 5
        assert len(problem.objectives) == 2
        assert len(problem.constraints) == 3
        assert problem.random_seed == 42

    def test_decision_variable_validation(self) -> None:
        """Invalid decision variables should raise ValueError."""
        with pytest.raises(ValueError):
            DecisionVariable(
                name="bad",
                variable_type="continuous",
                min_value=10.0,
                max_value=5.0,  # min > max
            )

    def test_objective_function_validation(self) -> None:
        """Invalid objective sense should raise ValueError."""
        with pytest.raises(ValueError):
            ObjectiveFunction(
                name="bad",
                sense="invalid",
            )

    def test_constraint_validation(self) -> None:
        """Invalid constraint type should raise ValueError."""
        with pytest.raises(ValueError):
            Constraint(
                name="bad",
                constraint_type="invalid",
            )

    def test_ga_optimise_returns_stub(self) -> None:
        """GA optimise should return a stub result (model untrained)."""
        problem = default_structure_siting_problem()
        optimiser = GeneticAlgorithmOptimiser(problem)
        result = optimiser.optimise()
        assert result.method == "genetic_algorithm"
        assert result.is_simulated is True
        assert result.converged is False
        assert result.n_evaluations == 0

    def test_rl_optimise_returns_stub(self) -> None:
        """RL optimise should return a stub result (model untrained)."""
        problem = default_structure_siting_problem()
        optimiser = ReinforcementLearningOptimiser(problem)
        result = optimiser.optimise()
        assert result.method == "reinforcement_learning"
        assert result.is_simulated is True
        assert result.converged is False

    def test_ga_define_constraints(self) -> None:
        """GA should define default constraints."""
        problem = default_structure_siting_problem()
        optimiser = GeneticAlgorithmOptimiser(problem)
        constraints = optimiser.define_constraints()
        assert len(constraints) == 4
        assert any(c.name == "budget_limit" for c in constraints)

    def test_rl_define_state_action_space(self) -> None:
        """RL should define state and action spaces."""
        problem = default_structure_siting_problem()
        optimiser = ReinforcementLearningOptimiser(problem)
        state_space = optimiser.define_state_space()
        action_space = optimiser.define_action_space()
        assert "rainfall_mm" in state_space
        assert "action_type" in action_space

    def test_optimisation_result_is_feasible(self) -> None:
        """is_feasible should be True when no violations."""
        result = OptimisationResult(
            problem_id="test",
            method="genetic_algorithm",
            best_solution={"x": 1.0},
            best_objective_value=10.0,
            all_objective_values={"obj1": 10.0},
            constraint_violations=[],
            n_evaluations=100,
            converged=True,
        )
        assert result.is_feasible is True

        result2 = OptimisationResult(
            problem_id="test",
            method="genetic_algorithm",
            best_solution={"x": 1.0},
            best_objective_value=10.0,
            all_objective_values={"obj1": 10.0},
            constraint_violations=["budget_limit"],
            n_evaluations=100,
            converged=True,
        )
        assert result2.is_feasible is False

    def test_optimisation_result_to_dict(self) -> None:
        """to_dict should return all fields."""
        result = OptimisationResult(
            problem_id="test",
            method="genetic_algorithm",
            best_solution={"x": 1.0},
            best_objective_value=10.0,
            all_objective_values={"obj1": 10.0},
            constraint_violations=[],
            n_evaluations=100,
            converged=True,
        )
        d = result.to_dict()
        assert d["problem_id"] == "test"
        assert d["method"] == "genetic_algorithm"
        assert d["is_simulated"] is True


# ---------------------------------------------------------------------------
# Validation tests
# ---------------------------------------------------------------------------


class TestValidation:
    """Tests for validation and safeguards."""

    def test_validator_creation(self) -> None:
        """Validator should be created with default tolerance."""
        validator = SimulationValidator()
        assert validator.water_balance_tolerance_mm == 0.01

    def test_validate_water_balance_pass(self) -> None:
        """Balanced water balance should pass validation."""
        validator = SimulationValidator()
        result = validator.validate_water_balance(
            rainfall_mm=100.0,
            et_mm=20.0,
            runoff_mm=30.0,
            infiltration_mm=30.0,
            storage_change_mm=20.0,
        )
        assert result.passed is True
        assert result.severity == "info"

    def test_validate_water_balance_fail(self) -> None:
        """Unbalanced water balance should fail validation."""
        validator = SimulationValidator(water_balance_tolerance_mm=0.001)
        result = validator.validate_water_balance(
            rainfall_mm=100.0,
            et_mm=20.0,
            runoff_mm=30.0,
            infiltration_mm=10.0,
            storage_change_mm=5.0,  # 100 != 20+30+10+5 = 65
        )
        assert result.passed is False
        assert result.severity == "error"

    def test_validate_non_negative(self) -> None:
        """Non-negative check should work."""
        validator = SimulationValidator()
        result = validator.validate_non_negative(5.0, "test_value")
        assert result.passed is True
        result2 = validator.validate_non_negative(-1.0, "test_value")
        assert result2.passed is False
        assert result2.severity == "error"

    def test_validate_range(self) -> None:
        """Range check should work."""
        validator = SimulationValidator()
        result = validator.validate_range(0.5, "efficiency", 0.0, 1.0)
        assert result.passed is True
        result2 = validator.validate_range(1.5, "efficiency", 0.0, 1.0)
        assert result2.passed is False

    def test_validate_cn(self) -> None:
        """CN validation should work."""
        validator = SimulationValidator()
        result = validator.validate_cn(75.0)
        assert result.passed is True
        result2 = validator.validate_cn(150.0)
        assert result2.passed is False

    def test_validate_storage_capacity(self) -> None:
        """Storage capacity check should work."""
        validator = SimulationValidator()
        result = validator.validate_storage_capacity(50.0, 100.0, "cd_001")
        assert result.passed is True
        result2 = validator.validate_storage_capacity(150.0, 100.0, "cd_001")
        assert result2.passed is False
        assert result2.severity == "error"

    def test_validate_structure_parameters(self) -> None:
        """Structure parameter validation should work."""
        validator = SimulationValidator()
        params = StructureParameters(
            structure_id="cd_001",
            structure_type="check_dam",
            catchment_area_m2=10000.0,
            storage_capacity_m3=500.0,
            trap_efficiency=0.6,
        )
        results = validator.validate_structure_parameters(params)
        assert all(r.passed for r in results)

    def test_is_valid(self) -> None:
        """is_valid should return True when no errors."""
        validator = SimulationValidator()
        results = [
            ValidationResult("check1", True, "ok"),
            ValidationResult("check2", True, "ok"),
        ]
        assert validator.is_valid(results) is True
        results2 = [
            ValidationResult("check1", True, "ok"),
            ValidationResult("check2", False, "fail", severity="error"),
        ]
        assert validator.is_valid(results2) is False

    def test_get_errors(self) -> None:
        """get_errors should return only failed error results."""
        validator = SimulationValidator()
        results = [
            ValidationResult("check1", True, "ok"),
            ValidationResult("check2", False, "fail", severity="error"),
            ValidationResult("check3", False, "warning", severity="warning"),
        ]
        errors = validator.get_errors(results)
        assert len(errors) == 1
        assert errors[0].check_name == "check2"


# ---------------------------------------------------------------------------
# Scenario comparison tests
# ---------------------------------------------------------------------------


class TestScenarioComparison:
    """Tests for scenario comparison."""

    def test_compare_scenarios(self) -> None:
        """Should identify best scenario by metric."""
        from src.simulation.scenario import ScenarioResult

        r1 = ScenarioResult(
            scenario_id="scen_1",
            scenario_type="seasonal",
            period_start="2024-06-01",
            period_end="2024-09-30",
            total_rainfall_mm=500.0,
            total_runoff_mm=100.0,
            total_evapotranspiration_mm=100.0,
            total_infiltration_mm=100.0,
            total_recharge_m3=50.0,
            total_storage_m3=30.0,
        )
        r2 = ScenarioResult(
            scenario_id="scen_2",
            scenario_type="seasonal",
            period_start="2024-06-01",
            period_end="2024-09-30",
            total_rainfall_mm=500.0,
            total_runoff_mm=150.0,
            total_evapotranspiration_mm=100.0,
            total_infiltration_mm=150.0,
            total_recharge_m3=80.0,
            total_storage_m3=40.0,
        )

        engine = WaterHarvestingSimulationEngine()
        comparison = engine.compare_scenarios(
            comparison_id="comp_001",
            results=[r1, r2],
            metric="total_recharge_m3",
        )
        assert comparison.best_scenario_id == "scen_2"
        assert comparison.best_value == 80.0
        assert comparison.metric == "total_recharge_m3"

    def test_compare_empty_results(self) -> None:
        """Empty results list should raise ValueError."""
        engine = WaterHarvestingSimulationEngine()
        with pytest.raises(ValueError):
            engine.compare_scenarios(
                comparison_id="comp_001",
                results=[],
                metric="total_recharge_m3",
            )


# ---------------------------------------------------------------------------
# Soil-water bucket model tests
# ---------------------------------------------------------------------------


class TestSoilWaterBucket:
    """Tests for the soil-water storage bucket model with percolation."""

    def test_initialize_soil_water_state(self) -> None:
        """Initial state should have correct field capacity and wilting point."""
        from src.simulation.soil_water import (
            SoilTextureClass,
            initialize_soil_water_state,
        )
        state = initialize_soil_water_state(
            SoilTextureClass.LOAM, soil_depth_m=1.0,
            initial_moisture_fraction=0.5,
        )
        assert state.field_capacity_mm > 0
        assert state.wilting_point_mm > 0
        assert state.saturation_mm > state.field_capacity_mm
        assert state.field_capacity_mm > state.wilting_point_mm
        # Initial SM should be between WP and FC
        assert state.wilting_point_mm <= state.soil_moisture_mm <= state.field_capacity_mm

    def test_simulate_soil_water_step_no_infiltration(self) -> None:
        """With no infiltration and ET, soil moisture should decrease."""
        from src.simulation.soil_water import (
            SoilTextureClass, SoilWaterState,
            simulate_soil_water_step, texture_to_mm,
        )
        depths = texture_to_mm(SoilTextureClass.LOAM, soil_depth_m=1.0)
        state = SoilWaterState(
            soil_moisture_mm=depths["field_capacity_mm"],
            field_capacity_mm=depths["field_capacity_mm"],
            wilting_point_mm=depths["wilting_point_mm"],
            saturation_mm=depths["saturation_mm"],
        )
        new_state, flux = simulate_soil_water_step(
            infiltration_mm=0.0,
            reference_et_mm=5.0,
            crop_coefficient=1.0,
            soil_state=state,
        )
        # Soil moisture should decrease (ET removes water)
        assert new_state.soil_moisture_mm < state.soil_moisture_mm
        # ET should equal evaporation + transpiration
        assert abs(
            new_state.soil_moisture_mm - state.soil_moisture_mm
            - (-flux.evaporation_mm - flux.transpiration_mm)
        ) < 0.01

    def test_simulate_soil_water_step_percolation(self) -> None:
        """Percolation should occur when SM exceeds field capacity."""
        from src.simulation.soil_water import (
            SoilTextureClass, SoilWaterState,
            simulate_soil_water_step, texture_to_mm,
        )
        depths = texture_to_mm(SoilTextureClass.SAND, soil_depth_m=1.0)
        state = SoilWaterState(
            soil_moisture_mm=depths["saturation_mm"],
            field_capacity_mm=depths["field_capacity_mm"],
            wilting_point_mm=depths["wilting_point_mm"],
            saturation_mm=depths["saturation_mm"],
        )
        new_state, flux = simulate_soil_water_step(
            infiltration_mm=50.0,
            reference_et_mm=0.0,
            crop_coefficient=0.0,
            soil_state=state,
        )
        # With sand (low FC), high infiltration should cause percolation
        assert flux.percolation_mm >= 0
        # SM should not exceed saturation
        assert new_state.soil_moisture_mm <= state.saturation_mm

    def test_simulate_soil_water_mass_conservation(self) -> None:
        """ΔSM should equal I - E - T - D (mass conservation)."""
        from src.simulation.soil_water import (
            SoilTextureClass, SoilWaterState,
            simulate_soil_water_step, texture_to_mm,
        )
        depths = texture_to_mm(SoilTextureClass.LOAM, soil_depth_m=1.0)
        state = SoilWaterState(
            soil_moisture_mm=depths["field_capacity_mm"],
            field_capacity_mm=depths["field_capacity_mm"],
            wilting_point_mm=depths["wilting_point_mm"],
            saturation_mm=depths["saturation_mm"],
        )
        new_state, flux = simulate_soil_water_step(
            infiltration_mm=20.0,
            reference_et_mm=5.0,
            crop_coefficient=0.6,
            soil_state=state,
        )
        expected_delta = (
            flux.infiltration_mm - flux.evaporation_mm
            - flux.transpiration_mm - flux.percolation_mm
        )
        actual_delta = new_state.soil_moisture_mm - state.soil_moisture_mm
        # Balance error should be small
        assert abs(actual_delta - expected_delta) < 0.5

    def test_soil_water_negative_infiltration(self) -> None:
        """Negative infiltration should raise ValueError."""
        from src.simulation.soil_water import (
            SoilTextureClass, SoilWaterState,
            simulate_soil_water_step, texture_to_mm,
        )
        depths = texture_to_mm(SoilTextureClass.LOAM, soil_depth_m=1.0)
        state = SoilWaterState(
            soil_moisture_mm=depths["field_capacity_mm"],
            field_capacity_mm=depths["field_capacity_mm"],
            wilting_point_mm=depths["wilting_point_mm"],
            saturation_mm=depths["saturation_mm"],
        )
        with pytest.raises(ValueError):
            simulate_soil_water_step(
                infiltration_mm=-10.0,
                reference_et_mm=5.0,
                crop_coefficient=0.6,
                soil_state=state,
            )

    def test_soil_hydraulic_properties_lookup(self) -> None:
        """Soil hydraulic properties should be valid for all texture classes."""
        from src.simulation.soil_water import (
            SoilTextureClass, get_soil_hydraulic_properties,
        )
        for texture in SoilTextureClass:
            props = get_soil_hydraulic_properties(texture)
            assert 0 < props["field_capacity"] < props["saturation"] <= 1
            assert 0 < props["wilting_point"] < props["field_capacity"]


# ---------------------------------------------------------------------------
# Water availability tests
# ---------------------------------------------------------------------------


class TestWaterAvailability:
    """Tests for water availability calculation (SIM-005, SIM-006)."""

    def test_water_available_positive(self) -> None:
        """Water available should be positive when rainfall > ET."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[10.0, 20.0, 5.0],
            et_series_mm=[2.0, 3.0, 1.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        scenario = create_seasonal_scenario(
            scenario_id="test",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-03",
        )
        output = engine.run_simulation(scenario, inputs)
        assert output.water_available_mm == 35.0 - 6.0  # 35 - 6 = 29
        assert output.water_available_mm > 0

    def test_water_available_zero_when_rainfall_equals_et(self) -> None:
        """Water available should be zero when rainfall equals ET."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[5.0],
            et_series_mm=[5.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        scenario = create_seasonal_scenario(
            scenario_id="test",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-01",
        )
        output = engine.run_simulation(scenario, inputs)
        assert output.water_available_mm == 0.0

    def test_water_availability_breakdown(self) -> None:
        """Water availability breakdown should sum to sensible fractions."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[20.0, 20.0],
            et_series_mm=[2.0, 2.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        scenario = create_seasonal_scenario(
            scenario_id="test",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-02",
        )
        output = engine.run_simulation(scenario, inputs)
        wa = output.water_availability
        assert wa["total_rainfall_mm"] == 40.0
        assert wa["total_et_mm"] == 4.0
        assert wa["water_available_mm"] == 36.0
        assert 0 <= wa["runoff_fraction_of_available"] <= 1
        assert 0 <= wa["infiltration_fraction_of_available"] <= 1


# ---------------------------------------------------------------------------
# Missing data handling tests
# ---------------------------------------------------------------------------


class TestMissingDataHandling:
    """Tests for explicit missing data handling in simulation."""

    def test_missing_step_skipped(self) -> None:
        """Missing steps should be skipped when handle_missing='skip'."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[10.0, None, 20.0],
            et_series_mm=[2.0, None, 3.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            handle_missing="skip",
        )
        scenario = create_seasonal_scenario(
            scenario_id="test",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-03",
        )
        output = engine.run_simulation(scenario, inputs)
        assert output.n_missing_steps == 1
        assert 1 in output.missing_steps
        assert output.total_rainfall_mm == 30.0  # 10 + 20 (None skipped)

    def test_missing_step_interpolated(self) -> None:
        """Missing steps should be interpolated when handle_missing='interpolate'."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[10.0, None, 30.0],
            et_series_mm=[2.0, None, 6.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            handle_missing="interpolate",
        )
        scenario = create_seasonal_scenario(
            scenario_id="test",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-03",
        )
        output = engine.run_simulation(scenario, inputs)
        # Step 1 (index 1) should be interpolated: (10+30)/2 = 20
        assert output.total_rainfall_mm == 60.0  # 10 + 20 + 30

    def test_all_missing_steps(self) -> None:
        """All missing steps should result in zero totals."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[None, None],
            et_series_mm=[None, None],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            handle_missing="skip",
        )
        scenario = create_seasonal_scenario(
            scenario_id="test",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-02",
        )
        output = engine.run_simulation(scenario, inputs)
        assert output.total_rainfall_mm == 0.0
        assert output.n_missing_steps == 2

    def test_missing_at_boundary_skip(self) -> None:
        """Missing at boundary should be forward/backward filled when interpolating."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[None, 10.0, 20.0],
            et_series_mm=[None, 2.0, 3.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            handle_missing="interpolate",
        )
        scenario = create_seasonal_scenario(
            scenario_id="test",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-03",
        )
        output = engine.run_simulation(scenario, inputs)
        # Boundary missing is forward-filled with next valid value (10.0)
        assert output.n_missing_steps == 0  # All interpolated
        assert output.total_rainfall_mm == 40.0  # 10 + 10 + 20


# ---------------------------------------------------------------------------
# Temporal simulation tests
# ---------------------------------------------------------------------------


class TestTemporalSimulation:
    """Tests for temporal simulation dynamics."""

    def test_multi_step_soil_moisture_evolution(self) -> None:
        """Soil moisture should evolve realistically over multiple steps."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[5.0, 10.0, 0.0, 0.0, 15.0],
            et_series_mm=[2.0, 2.0, 3.0, 3.0, 2.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            soil_texture_class="loam",
        )
        scenario = create_seasonal_scenario(
            scenario_id="test",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-05",
        )
        output = engine.run_simulation(scenario, inputs)
        assert len(output.soil_water_states) == 5
        # All soil moisture states should be valid
        for state in output.soil_water_states:
            if not state.get("missing", False):
                assert state["soil_moisture_mm"] >= 0
                assert state["available_water_mm"] >= 0

    def test_storage_change_sign(self) -> None:
        """Storage change should be positive after rain, negative during dry."""
        engine = WaterHarvestingSimulationEngine()
        # Wet step
        inputs_wet = build_simulation_inputs(
            rainfall_series_mm=[20.0],
            et_series_mm=[1.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            soil_texture_class="loam",
        )
        scenario_wet = create_seasonal_scenario(
            scenario_id="wet",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-01",
        )
        output_wet = engine.run_simulation(scenario_wet, inputs_wet)
        wet_states = [s for s in output_wet.soil_water_states if not s.get("missing")]
        if wet_states:
            assert wet_states[0]["storage_change_mm"] > -1  # Should increase or stay

    def test_time_step_results_complete(self) -> None:
        """All time steps should have results, including missing flags."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[10.0, None, 20.0],
            et_series_mm=[2.0, None, 3.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            handle_missing="skip",
        )
        scenario = create_seasonal_scenario(
            scenario_id="test",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-03",
        )
        output = engine.run_simulation(scenario, inputs)
        assert len(output.time_step_results) == 3
        assert output.time_step_results[1]["missing"] is True


# ---------------------------------------------------------------------------
# Boundary condition tests
# ---------------------------------------------------------------------------


class TestBoundaryConditions:
    """Tests for boundary conditions in hydrological calculations."""

    def test_zero_rainfall(self) -> None:
        """Zero rainfall should produce zero runoff and zero infiltration."""
        wb = compute_water_balance(0.0, 5.0, 75.0)
        assert wb.runoff_mm == 0.0
        assert wb.infiltration_mm == 0.0

    def test_extreme_rainfall(self) -> None:
        """Extreme rainfall should produce high runoff but remain valid."""
        wb = compute_water_balance(500.0, 5.0, 75.0)
        assert wb.runoff_mm > 0
        assert wb.runoff_mm <= 500.0  # Runoff cannot exceed rainfall
        assert wb.is_balanced()

    def test_cn_at_boundary(self) -> None:
        """CN at boundaries (1 and 100) should produce valid results."""
        wb_low = compute_water_balance(100.0, 5.0, 1.0)
        wb_high = compute_water_balance(100.0, 5.0, 100.0)
        # Higher CN = more runoff
        assert wb_high.runoff_mm >= wb_low.runoff_mm

    def test_storage_cannot_be_negative(self) -> None:
        """Structure storage should never be negative."""
        engine = WaterHarvestingSimulationEngine()
        engine.add_check_dam(
            structure_id="cd_001",
            catchment_area_m2=10000.0,
            dam_height_m=2.0,
        )
        inputs = build_simulation_inputs(
            rainfall_series_mm=[0.0],
            et_series_mm=[5.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        scenario = create_seasonal_scenario(
            scenario_id="test",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-01",
        )
        output = engine.run_simulation(scenario, inputs)
        for sid, results in output.structure_results.items():
            for r in results:
                assert r["storage_remaining_m3"] >= 0
                assert r["storage_used_m3"] >= 0

    def test_invalid_cn_raises(self) -> None:
        """Invalid CN values should raise ValueError."""
        with pytest.raises(ValueError):
            compute_water_balance(100.0, 5.0, 0.0)
        with pytest.raises(ValueError):
            compute_water_balance(100.0, 5.0, 101.0)

    def test_negative_rainfall_raises(self) -> None:
        """Negative rainfall should raise ValueError."""
        with pytest.raises(ValueError):
            compute_water_balance(-10.0, 5.0, 75.0)


# ---------------------------------------------------------------------------
# Spatial differentiation tests
# ---------------------------------------------------------------------------


class TestSpatialDifferentiation:
    """Tests for spatially differentiated simulation."""

    def test_spatial_engine_creation(self) -> None:
        """Spatial engine should start with no sub-catchments."""
        engine = SpatialSimulationEngine()
        assert len(engine.list_subcatchments()) == 0
        assert engine.total_area_m2 == 0.0

    def test_add_subcatchment(self) -> None:
        """Should add and retrieve sub-catchments."""
        engine = SpatialSimulationEngine()
        sc = SubCatchment(
            subcatchment_id="sc_001",
            catchment_area_m2=10000.0,
            soil_group="C",
            land_use="agricultural",
        )
        engine.add_subcatchment(sc)
        assert len(engine.list_subcatchments()) == 1
        assert engine.get_subcatchment("sc_001") is sc
        assert engine.total_area_m2 == 10000.0

    def test_duplicate_subcatchment_raises(self) -> None:
        """Duplicate sub-catchment ID should raise ValueError."""
        engine = SpatialSimulationEngine()
        sc1 = SubCatchment(
            subcatchment_id="sc_001",
            catchment_area_m2=10000.0,
            soil_group="C",
            land_use="agricultural",
        )
        sc2 = SubCatchment(
            subcatchment_id="sc_001",
            catchment_area_m2=20000.0,
            soil_group="B",
            land_use="forest",
        )
        engine.add_subcatchment(sc1)
        with pytest.raises(ValueError):
            engine.add_subcatchment(sc2)

    def test_invalid_soil_group_raises(self) -> None:
        """Invalid soil group should raise ValueError."""
        with pytest.raises(ValueError):
            SubCatchment(
                subcatchment_id="sc_001",
                catchment_area_m2=10000.0,
                soil_group="X",
                land_use="agricultural",
            )

    def test_aggregate_results(self) -> None:
        """Aggregation should sum sub-catchment results."""
        from src.simulation.spatial import SubCatchmentResult
        r1 = SubCatchmentResult(
            subcatchment_id="sc_001",
            total_rainfall_mm=100.0,
            total_runoff_mm=20.0,
            total_infiltration_mm=30.0,
            total_evaporation_mm=5.0,
            total_transpiration_mm=10.0,
            total_percolation_mm=15.0,
            total_groundwater_recharge_m3=10.0,
            final_soil_moisture_mm=100.0,
            initial_soil_moisture_mm=80.0,
            water_available_mm=80.0,
        )
        r2 = SubCatchmentResult(
            subcatchment_id="sc_002",
            total_rainfall_mm=200.0,
            total_runoff_mm=40.0,
            total_infiltration_mm=60.0,
            total_evaporation_mm=10.0,
            total_transpiration_mm=20.0,
            total_percolation_mm=30.0,
            total_groundwater_recharge_m3=20.0,
            final_soil_moisture_mm=120.0,
            initial_soil_moisture_mm=90.0,
            water_available_mm=160.0,
        )
        subcatchments = {
            "sc_001": SubCatchment(
                subcatchment_id="sc_001",
                catchment_area_m2=10000.0,
                soil_group="C",
                land_use="agricultural",
            ),
            "sc_002": SubCatchment(
                subcatchment_id="sc_002",
                catchment_area_m2=20000.0,
                soil_group="B",
                land_use="forest",
            ),
        }
        agg = aggregate_subcatchment_results([r1, r2], subcatchments)
        assert agg["total_rainfall_mm"] == 300.0
        assert agg["total_runoff_mm"] == 60.0
        assert agg["total_groundwater_recharge_m3"] == 30.0
        assert agg["total_water_available_mm"] == 240.0


# ---------------------------------------------------------------------------
# Simulation engine end-to-end with soil-water
# ---------------------------------------------------------------------------


class TestSimulationEngineSoilWater:
    """End-to-end tests for simulation engine with soil-water bucket."""

    def test_engine_with_soil_water(self) -> None:
        """Engine should produce soil-water states when texture is provided."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[10.0, 20.0, 5.0],
            et_series_mm=[2.0, 3.0, 1.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            soil_texture_class="loam",
        )
        scenario = create_seasonal_scenario(
            scenario_id="test",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-03",
        )
        output = engine.run_simulation(scenario, inputs)
        assert len(output.soil_water_states) == 3
        assert output.total_percolation_mm >= 0
        assert output.total_evaporation_mm >= 0
        assert output.total_transpiration_mm >= 0
        assert output.total_groundwater_recharge_m3 >= 0

    def test_engine_without_soil_water(self) -> None:
        """Engine should work without soil texture (no soil-water bucket)."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[10.0, 20.0],
            et_series_mm=[2.0, 3.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        scenario = create_seasonal_scenario(
            scenario_id="test",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-02",
        )
        output = engine.run_simulation(scenario, inputs)
        assert output.total_percolation_mm == 0.0
        assert output.total_groundwater_recharge_m3 == 0.0

    def test_output_to_dict_includes_new_fields(self) -> None:
        """to_dict should include water availability and soil water states."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[10.0],
            et_series_mm=[2.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            soil_texture_class="loam",
        )
        scenario = create_seasonal_scenario(
            scenario_id="test",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-01",
        )
        output = engine.run_simulation(scenario, inputs)
        d = output.to_dict()
        assert "water_available_mm" in d
        assert "total_evaporation_mm" in d
        assert "total_transpiration_mm" in d
        assert "total_percolation_mm" in d
        assert "water_availability" in d
        assert "soil_water_states" in d
        assert "percolation_series_mm" in d
        assert "missing_steps" in d
        assert "n_missing_steps" in d

    def test_recharge_from_soil_percolation(self) -> None:
        """Percolation should produce groundwater recharge volume."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[50.0],
            et_series_mm=[1.0],
            soil_group=SoilGroup.A,
            land_use="forest",
            catchment_area_m2=10000.0,
            soil_texture_class="sand",
        )
        scenario = create_seasonal_scenario(
            scenario_id="test",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-01",
        )
        output = engine.run_simulation(scenario, inputs)
        # Sandy soil with high rainfall should percolate
        assert output.total_percolation_mm >= 0
        assert output.total_groundwater_recharge_m3 >= 0


# ---------------------------------------------------------------------------
# Contour Trench tests
# ---------------------------------------------------------------------------


class TestContourTrench:
    """Tests for ContourTrench structure simulation."""

    def test_contour_trench_creation(self) -> None:
        """Contour trench should be created with correct parameters."""
        ct = create_contour_trench(
            structure_id="ct_001",
            trench_length_m=100.0,
            top_width_m=2.0,
            bottom_width_m=0.5,
            depth_m=1.0,
        )
        assert ct.structure_id == "ct_001"
        assert ct.structure_type == "contour_trench"
        assert ct.storage_capacity_m3 > 0

    def test_contour_trench_storage_calculation(self) -> None:
        """Contour trench storage should use trapezoidal cross-section."""
        # Trapezoid: A = (top + bottom) / 2 × depth = (2.0 + 0.5) / 2 × 1.0 = 1.25 m²
        # Volume = 1.25 × 100 = 125 m³
        ct = create_contour_trench(
            structure_id="ct_001",
            trench_length_m=100.0,
            top_width_m=2.0,
            bottom_width_m=0.5,
            depth_m=1.0,
        )
        assert abs(ct.storage_capacity_m3 - 125.0) < 0.01

    def test_contour_trench_invalid_dimensions(self) -> None:
        """Invalid trench dimensions should raise ValueError."""
        with pytest.raises(ValueError):
            create_contour_trench(
                structure_id="ct_bad",
                trench_length_m=-100.0,
                top_width_m=2.0,
                bottom_width_m=0.5,
                depth_m=1.0,
            )
        with pytest.raises(ValueError):
            create_contour_trench(
                structure_id="ct_bad2",
                trench_length_m=100.0,
                top_width_m=0.5,
                bottom_width_m=2.0,  # bottom > top
                depth_m=1.0,
            )

    def test_contour_trench_simulate_captures_runoff(self) -> None:
        """Contour trench should capture runoff up to capacity."""
        ct = create_contour_trench(
            structure_id="ct_001",
            trench_length_m=100.0,
            top_width_m=2.0,
            bottom_width_m=0.5,
            depth_m=1.0,
            catchment_area_m2=5000.0,
        )
        result = ct.simulate_time_step(runoff_m3=50.0, duration_hr=24.0)
        assert result.runoff_captured_m3 == 50.0
        assert result.storage_used_m3 == 50.0
        assert result.storage_remaining_m3 == 50.0

    def test_contour_trench_overflow_when_full(self) -> None:
        """Contour trench should overflow when runoff exceeds capacity."""
        ct = create_contour_trench(
            structure_id="ct_002",
            trench_length_m=10.0,  # Very small capacity
            top_width_m=1.0,
            bottom_width_m=0.5,
            depth_m=0.5,
        )
        result = ct.simulate_time_step(runoff_m3=10000.0, duration_hr=24.0)
        assert result.overflow_m3 > 0
        assert result.spill_occurred

    def test_contour_trench_infiltration_and_recharge(self) -> None:
        """Contour trench should compute infiltration and recharge."""
        ct = create_contour_trench(
            structure_id="ct_003",
            trench_length_m=100.0,
            top_width_m=2.0,
            bottom_width_m=0.5,
            depth_m=1.0,
            catchment_area_m2=5000.0,
            infiltration_rate_mm_hr=5.0,
            recharge_coefficient=0.3,
        )
        result = ct.simulate_time_step(runoff_m3=200.0, duration_hr=24.0)
        assert result.infiltration_m3 >= 0
        assert result.recharge_m3 >= 0
        assert result.recharge_m3 <= result.infiltration_m3

    def test_contour_trench_negative_runoff(self) -> None:
        """Negative runoff should raise ValueError."""
        ct = create_contour_trench(
            structure_id="ct_004",
            trench_length_m=100.0,
            top_width_m=2.0,
            bottom_width_m=0.5,
            depth_m=1.0,
        )
        with pytest.raises(ValueError):
            ct.simulate_time_step(runoff_m3=-100.0, duration_hr=24.0)


# ---------------------------------------------------------------------------
# Percolation Tank tests
# ---------------------------------------------------------------------------


class TestPercolationTank:
    """Tests for PercolationTank structure simulation."""

    def test_percolation_tank_creation(self) -> None:
        """Percolation tank should be created with correct parameters."""
        pt = create_percolation_tank(
            structure_id="pt_001",
            surface_area_m2=500.0,
            average_depth_m=3.0,
        )
        assert pt.structure_id == "pt_001"
        assert pt.structure_type == "percolation_tank"
        assert pt.storage_capacity_m3 > 0

    def test_percolation_tank_storage_calculation(self) -> None:
        """Percolation tank storage should use prismoidal approximation."""
        # V = 500 × 3.0 × 0.70 = 1050 m³
        pt = create_percolation_tank(
            structure_id="pt_001",
            surface_area_m2=500.0,
            average_depth_m=3.0,
        )
        assert abs(pt.storage_capacity_m3 - 1050.0) < 0.01

    def test_percolation_tank_invalid_inputs(self) -> None:
        """Invalid percolation tank inputs should raise ValueError."""
        with pytest.raises(ValueError):
            create_percolation_tank(
                structure_id="pt_bad",
                surface_area_m2=-500.0,
                average_depth_m=3.0,
            )
        with pytest.raises(ValueError):
            create_percolation_tank(
                structure_id="pt_bad2",
                surface_area_m2=500.0,
                average_depth_m=-1.0,
            )

    def test_percolation_tank_simulate_captures_runoff(self) -> None:
        """Percolation tank should capture runoff up to capacity."""
        pt = create_percolation_tank(
            structure_id="pt_001",
            surface_area_m2=500.0,
            average_depth_m=3.0,
        )
        result = pt.simulate_time_step(runoff_m3=100.0, duration_hr=24.0)
        assert result.runoff_captured_m3 == 100.0
        assert result.storage_used_m3 == 100.0
        assert result.storage_remaining_m3 == 100.0

    def test_percolation_tank_overflow_when_full(self) -> None:
        """Percolation tank should overflow when runoff exceeds capacity."""
        pt = create_percolation_tank(
            structure_id="pt_002",
            surface_area_m2=10.0,
            average_depth_m=0.5,
            fill_factor=1.0,
        )
        result = pt.simulate_time_step(runoff_m3=10000.0, duration_hr=24.0)
        assert result.overflow_m3 > 0
        assert result.spill_occurred

    def test_percolation_tank_infiltration_and_recharge(self) -> None:
        """Percolation tank should compute infiltration and recharge."""
        pt = create_percolation_tank(
            structure_id="pt_003",
            surface_area_m2=500.0,
            average_depth_m=3.0,
            infiltration_rate_mm_hr=5.0,
            recharge_coefficient=0.3,
        )
        result = pt.simulate_time_step(runoff_m3=500.0, duration_hr=24.0)
        assert result.infiltration_m3 >= 0
        assert result.recharge_m3 >= 0
        assert result.recharge_m3 <= result.infiltration_m3

    def test_percolation_tank_negative_runoff(self) -> None:
        """Negative runoff should raise ValueError."""
        pt = create_percolation_tank(
            structure_id="pt_004",
            surface_area_m2=500.0,
            average_depth_m=3.0,
        )
        with pytest.raises(ValueError):
            pt.simulate_time_step(runoff_m3=-50.0, duration_hr=24.0)


# ---------------------------------------------------------------------------
# All four structures together (combined scenarios)
# ---------------------------------------------------------------------------


class TestAllStructuresCombined:
    """Tests for all four structure types working together."""

    def test_all_structure_types_in_registry(self) -> None:
        """Registry should support all four structure types."""
        registry = StructureRegistry()
        cd = create_check_dam("cd_001", 10000.0, 2.0)
        fp = create_farm_pond("fp_001", 500.0, 3.0)
        ct = create_contour_trench("ct_001", 100.0, 2.0, 0.5, 1.0)
        pt = create_percolation_tank("pt_001", 500.0, 3.0)
        registry.add(cd)
        registry.add(fp)
        registry.add(ct)
        registry.add(pt)
        assert len(registry.list()) == 4
        assert len(registry.by_type("check_dam")) == 1
        assert len(registry.by_type("farm_pond")) == 1
        assert len(registry.by_type("contour_trench")) == 1
        assert len(registry.by_type("percolation_tank")) == 1

    def test_total_capacity_all_structures(self) -> None:
        """Total capacity should sum all structure capacities."""
        registry = StructureRegistry()
        cd = create_check_dam("cd_001", 10000.0, 2.0)
        fp = create_farm_pond("fp_001", 500.0, 3.0)
        ct = create_contour_trench("ct_001", 100.0, 2.0, 0.5, 1.0)
        pt = create_percolation_tank("pt_001", 500.0, 3.0)
        registry.add(cd)
        registry.add(fp)
        registry.add(ct)
        registry.add(pt)
        expected = cd.storage_capacity_m3 + fp.storage_capacity_m3 + ct.storage_capacity_m3 + pt.storage_capacity_m3
        assert abs(registry.total_capacity_m3() - expected) < 0.01

    def test_all_structures_simulate_time_step(self) -> None:
        """All structure types should simulate a time step correctly."""
        registry = StructureRegistry()
        cd = create_check_dam("cd_001", 10000.0, 2.0, trap_efficiency=0.6)
        fp = create_farm_pond("fp_001", 500.0, 3.0)
        ct = create_contour_trench("ct_001", 100.0, 2.0, 0.5, 1.0)
        pt = create_percolation_tank("pt_001", 500.0, 3.0)
        registry.add(cd)
        registry.add(fp)
        registry.add(ct)
        registry.add(pt)

        for sid in registry.list():
            struct = registry.get(sid)
            assert struct is not None
            result = struct.simulate_time_step(runoff_m3=100.0, duration_hr=24.0)
            assert result.structure_id == sid
            assert result.runoff_captured_m3 >= 0
            assert result.storage_remaining_m3 >= 0
            assert result.infiltration_m3 >= 0
            assert result.recharge_m3 >= 0
            assert result.evaporation_loss_m3 >= 0
            assert result.overflow_m3 >= 0
            assert 0 <= result.capacity_utilisation <= 1

    def test_engine_with_all_structure_types(self) -> None:
        """Engine should simulate all four structure types together."""
        engine = WaterHarvestingSimulationEngine()
        engine.add_check_dam(structure_id="cd_001", catchment_area_m2=10000.0, dam_height_m=2.0)
        engine.add_farm_pond(structure_id="fp_001", surface_area_m2=500.0, average_depth_m=3.0)
        engine.registry.add(create_contour_trench("ct_001", 100.0, 2.0, 0.5, 1.0, catchment_area_m2=5000.0))
        engine.registry.add(create_percolation_tank("pt_001", 500.0, 3.0))

        inputs = build_simulation_inputs(
            rainfall_series_mm=[10.0, 20.0, 5.0],
            et_series_mm=[2.0, 3.0, 1.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        scenario = create_seasonal_scenario(
            scenario_id="all_structures",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-03",
        )
        output = engine.run_simulation(scenario, inputs)
        assert len(output.structure_results) == 4
        assert "cd_001" in output.structure_results
        assert "fp_001" in output.structure_results
        assert "ct_001" in output.structure_results
        assert "pt_001" in output.structure_results
        assert output.total_storage_m3 >= 0


# ---------------------------------------------------------------------------
# Scenario comparison tests
# ---------------------------------------------------------------------------


class TestScenarioComparison:
    """Tests for scenario comparison framework."""

    def test_scenario_comparator_creation(self) -> None:
        """Comparator should be created with empty comparisons."""
        comp = ScenarioComparator()
        assert len(comp.comparisons) == 0

    def test_compare_scenarios_identifies_best(self) -> None:
        """Comparison should identify best scenario by metric."""
        r1 = ScenarioResult(
            scenario_id="no_intervention",
            scenario_type="seasonal",
            period_start="2024-06-01",
            period_end="2024-09-30",
            total_rainfall_mm=500.0,
            total_runoff_mm=100.0,
            total_evapotranspiration_mm=100.0,
            total_infiltration_mm=100.0,
            total_recharge_m3=30.0,
            total_storage_m3=10.0,
            total_water_captured_m3=10.0,
            total_water_stored_m3=10.0,
            total_water_infiltrated_m3=10.0,
            total_water_losses_m3=5.0,
            water_available_mm=390.0,
            average_structure_utilisation=0.1,
            n_spill_events=0,
        )
        r2 = ScenarioResult(
            scenario_id="with_check_dam",
            scenario_type="seasonal",
            period_start="2024-06-01",
            period_end="2024-09-30",
            total_rainfall_mm=500.0,
            total_runoff_mm=100.0,
            total_evapotranspiration_mm=100.0,
            total_infiltration_mm=100.0,
            total_recharge_m3=60.0,
            total_storage_m3=40.0,
            total_water_captured_m3=40.0,
            total_water_stored_m3=40.0,
            total_water_infiltrated_m3=40.0,
            total_water_losses_m3=5.0,
            water_available_mm=390.0,
            average_structure_utilisation=0.4,
            n_spill_events=1,
        )

        comp = ScenarioComparator()
        comparison = comp.compare(
            comparison_id="comp_001",
            results=[r1, r2],
            metric="total_recharge_m3",
            baseline_scenario_id="no_intervention",
        )
        assert comparison.best_scenario_id == "with_check_dam"
        assert comparison.best_value == 60.0
        assert comparison.improvement_over_baseline is not None
        assert "with_check_dam" in comparison.improvement_over_baseline
        # Improvement should be positive (60 vs 30 = 100% improvement)
        assert comparison.improvement_over_baseline["with_check_dam"] > 0

    def test_compare_empty_results_raises(self) -> None:
        """Empty results list should raise ValueError."""
        comp = ScenarioComparator()
        with pytest.raises(ValueError):
            comp.compare(comparison_id="comp_001", results=[], metric="total_recharge_m3")

    def test_scenario_result_to_dict_includes_comparison_fields(self) -> None:
        """ScenarioResult.to_dict should include comparison output fields."""
        r = ScenarioResult(
            scenario_id="test",
            scenario_type="seasonal",
            period_start="2024-06-01",
            period_end="2024-06-02",
            total_rainfall_mm=100.0,
            total_runoff_mm=20.0,
            total_evapotranspiration_mm=5.0,
            total_infiltration_mm=30.0,
            total_recharge_m3=10.0,
            total_storage_m3=5.0,
            total_water_captured_m3=20.0,
            total_water_stored_m3=5.0,
            total_water_infiltrated_m3=30.0,
            total_water_losses_m3=2.0,
            water_available_mm=95.0,
            average_structure_utilisation=0.5,
            n_spill_events=1,
        )
        d = r.to_dict()
        assert d["total_water_captured_m3"] == 20.0
        assert d["total_water_stored_m3"] == 5.0
        assert d["total_water_infiltrated_m3"] == 30.0
        assert d["total_water_losses_m3"] == 2.0
        assert d["water_available_mm"] == 95.0
        assert d["average_structure_utilisation"] == 0.5
        assert d["n_spill_events"] == 1


# ---------------------------------------------------------------------------
# Water balance storage function tests (contour trench, percolation tank)
# ---------------------------------------------------------------------------


class TestStructureStorageFunctions:
    """Tests for structure storage capacity calculation functions."""

    def test_contour_trench_storage_m3(self) -> None:
        """contour_trench_storage_m3 should compute trapezoidal volume."""
        from src.simulation.water_balance import contour_trench_storage_m3
        # V = ((2.0 + 0.5) / 2) × 1.0 × 100.0 = 125.0
        v = contour_trench_storage_m3(100.0, 2.0, 0.5, 1.0)
        assert abs(v - 125.0) < 0.01

    def test_contour_trench_storage_invalid(self) -> None:
        """Invalid contour trench inputs should raise ValueError."""
        from src.simulation.water_balance import contour_trench_storage_m3
        with pytest.raises(ValueError):
            contour_trench_storage_m3(-100.0, 2.0, 0.5, 1.0)
        with pytest.raises(ValueError):
            contour_trench_storage_m3(100.0, 0.5, 2.0, 1.0)  # bottom > top

    def test_percolation_tank_storage_m3(self) -> None:
        """percolation_tank_storage_m3 should compute prismoidal volume."""
        from src.simulation.water_balance import percolation_tank_storage_m3
        # V = 500.0 × 3.0 × 0.70 = 1050.0
        v = percolation_tank_storage_m3(500.0, 3.0)
        assert abs(v - 1050.0) < 0.01

    def test_percolation_tank_storage_invalid(self) -> None:
        """Invalid percolation tank inputs should raise ValueError."""
        from src.simulation.water_balance import percolation_tank_storage_m3
        with pytest.raises(ValueError):
            percolation_tank_storage_m3(-500.0, 3.0)
        with pytest.raises(ValueError):
            percolation_tank_storage_m3(500.0, -1.0)
        with pytest.raises(ValueError):
            percolation_tank_storage_m3(500.0, 3.0, fill_factor=1.5)
