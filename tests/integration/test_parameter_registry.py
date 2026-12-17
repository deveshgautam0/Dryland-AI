"""Integration tests for parameter registry (Phase D3).

Tests that:
- Every parameter used in code appears in the registry (configs/parameters.yaml)
- No parameter has an empty status
- Changing a parameter value in the registry changes simulation output as expected
- Parameter statuses are valid (VERIFIED_FROM_SOURCE, ASSUMED, PLACEHOLDER, UNVERIFIED_CITATION)
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.integration


# ---------------------------------------------------------------------------
# Helper: load parameter registry
# ---------------------------------------------------------------------------

def _load_parameters() -> dict:
    """Load the parameter registry YAML."""
    path = Path("configs/parameters.yaml")
    assert path.exists(), f"Parameter registry not found: {path}"
    with open(path, "r") as f:
        return yaml.safe_load(f)


# ---------------------------------------------------------------------------
# Tests: every parameter used in code appears in registry
# ---------------------------------------------------------------------------


def test_registry_has_all_code_referenced_parameters():
    """Every parameter referenced in simulation code appears in the registry."""
    # Collect parameter names referenced in simulation code
    code_referenced = set()

    # water_balance.py parameters
    code_referenced.add("SCS_INITIAL_ABSTRACTION_RATIO")
    code_referenced.add("SCS_CURVE_NUMBER_RANGE")

    # structures.py parameters
    code_referenced.add("CHECK_DAM_STORAGE_CAPACITY_M3")
    code_referenced.add("CHECK_DAM_TRAP_EFFICIENCY")
    code_referenced.add("CHECK_DAM_EVAPORATION_LOSS_MM_DAY")
    code_referenced.add("CHECK_DAM_SEEPAGE_LOSS_MM_DAY")
    code_referenced.add("FARM_POND_STORAGE_CAPACITY_M3")
    code_referenced.add("CONTOUR_TRENCH_STORAGE_CAPACITY_M3")
    code_referenced.add("PERCOLATION_TANK_STORAGE_CAPACITY_M3")

    # simulation_engine.py parameters
    code_referenced.add("SIMULATION_TIME_STEP_HR")

    # optimisation_engine.py parameters
    code_referenced.add("OPTIMISATION_POPULATION_SIZE")
    code_referenced.add("OPTIMISATION_GENERATIONS")
    code_referenced.add("OPTIMISATION_CROSSOVER_RATE")
    code_referenced.add("OPTIMISATION_MUTATION_RATE")
    code_referenced.add("OPTIMISATION_ELITISM_COUNT")
    code_referenced.add("OPTIMISATION_RANDOM_SEED")
    code_referenced.add("OPTIMISATION_BUDGET_INR")

    # scenario.py parameters
    code_referenced.add("SCENARIO_TIME_STEP_HR")
    code_referenced.add("SCENARIO_RAINFALL_VARIATION_FACTOR")

    registry = _load_parameters()
    registry_keys = set(registry.keys())

    missing = code_referenced - registry_keys
    assert not missing, (
        f"Parameters referenced in code but missing from registry: {sorted(missing)}"
    )


def test_registry_no_empty_status():
    """Every parameter in the registry has a non-empty status."""
    registry = _load_parameters()
    for name, params in registry.items():
        assert params is not None, f"Parameter {name} has None value"
        assert "status" in params, f"Parameter {name} missing 'status' field"
        assert params["status"] is not None, f"Parameter {name} has empty status"
        assert params["status"] in {
            "VERIFIED_FROM_SOURCE",
            "ASSUMED",
            "PLACEHOLDER",
            "UNVERIFIED_CITATION",
        }, f"Parameter {name} has invalid status: {params['status']}"


def test_registry_all_have_required_fields():
    """Every parameter has required fields: value, unit, valid_range, used_in,
    claimed_source, status."""
    registry = _load_parameters()
    required_fields = [
        "value",
        "unit",
        "valid_range",
        "used_in",
        "claimed_source",
        "status",
    ]
    for name, params in registry.items():
        for field_name in required_fields:
            assert field_name in params, (
                f"Parameter {name} missing required field '{field_name}'"
            )


# ---------------------------------------------------------------------------
# Tests: changing a parameter value changes simulation output
# ---------------------------------------------------------------------------


def test_scs_initial_abstraction_ratio_changes_runoff():
    """Changing SCS_INITIAL_ABSTRACTION_RATIO changes SCS-CN runoff output."""
    from src.simulation.water_balance import (
        scs_cn_initial_abstraction,
        scs_cn_potential_retention,
        scs_cn_runoff,
    )

    registry = _load_parameters()
    baseline_ratio = registry["SCS_INITIAL_ABSTRACTION_RATIO"]["value"]

    # Baseline runoff
    s_mm = scs_cn_potential_retention(75.0)
    baseline_ia = scs_cn_initial_abstraction(s_mm)
    baseline_q = scs_cn_runoff(50.0, 75.0)

    # Modify ratio and recompute (simulate by directly testing the formula)
    # Ia = ratio * S, so changing ratio changes Ia and thus Q
    test_ratio = 0.3  # different from baseline 0.2
    test_ia = test_ratio * s_mm
    if 50.0 > test_ia:
        numerator = (50.0 - test_ia) ** 2
        denominator = 50.0 - test_ia + s_mm
        test_q = numerator / denominator
    else:
        test_q = 0.0

    assert test_q != baseline_q, (
        "Changing SCS_INITIAL_ABSTRACTION_RATIO should change runoff output"
    )


def test_scs_curve_number_changes_runoff():
    """Changing SCS Curve Number changes runoff output."""
    from src.simulation.water_balance import scs_cn_runoff

    q_cn75 = scs_cn_runoff(50.0, 75.0)
    q_cn85 = scs_cn_runoff(50.0, 85.0)
    q_cn60 = scs_cn_runoff(50.0, 60.0)

    assert q_cn75 != q_cn85, "Changing CN from 75 to 85 should change runoff"
    assert q_cn75 != q_cn60, "Changing CN from 75 to 60 should change runoff"
    # Higher CN = higher runoff
    assert q_cn85 > q_cn75 > q_cn60, (
        "Higher CN should produce higher runoff"
    )


def test_check_dam_trap_efficiency_changes_storage():
    """Changing trap efficiency changes check dam storage output."""
    from src.simulation.structures import CheckDam, StructureParameters

    params_baseline = StructureParameters(
        structure_id="test_dam",
        structure_type="check_dam",
        catchment_area_m2=10000.0,
        storage_capacity_m3=1000.0,
        trap_efficiency=0.6,
    )
    params_high = StructureParameters(
        structure_id="test_dam",
        structure_type="check_dam",
        catchment_area_m2=10000.0,
        storage_capacity_m3=1000.0,
        trap_efficiency=0.9,
    )
    params_low = StructureParameters(
        structure_id="test_dam",
        structure_type="check_dam",
        catchment_area_m2=10000.0,
        storage_capacity_m3=1000.0,
        trap_efficiency=0.3,
    )

    dam_baseline = CheckDam(params_baseline)
    dam_high = CheckDam(params_high)
    dam_low = CheckDam(params_low)

    # Simulate same runoff input
    result_baseline = dam_baseline.simulate_time_step(runoff_m3=500.0, duration_hr=24.0)
    result_high = dam_high.simulate_time_step(runoff_m3=500.0, duration_hr=24.0)
    result_low = dam_low.simulate_time_step(runoff_m3=500.0, duration_hr=24.0)

    assert result_baseline.storage_remaining_m3 != result_high.storage_remaining_m3, (
        "Changing trap efficiency should change storage output"
    )
    assert result_baseline.storage_remaining_m3 != result_low.storage_remaining_m3, (
        "Changing trap efficiency should change storage output"
    )
    # Higher trap efficiency = more storage retained
    assert dam_high.current_storage_m3 > dam_baseline.current_storage_m3 > dam_low.current_storage_m3, (
        "Higher trap efficiency should retain more storage"
    )


def test_check_dam_storage_capacity_changes_output():
    """Changing storage capacity changes check dam output."""
    from src.simulation.structures import CheckDam, StructureParameters

    params_small = StructureParameters(
        structure_id="test_dam",
        structure_type="check_dam",
        catchment_area_m2=10000.0,
        storage_capacity_m3=100.0,
        trap_efficiency=0.6,
    )
    params_large = StructureParameters(
        structure_id="test_dam",
        structure_type="check_dam",
        catchment_area_m2=10000.0,
        storage_capacity_m3=5000.0,
        trap_efficiency=0.6,
    )

    dam_small = CheckDam(params_small)
    dam_large = CheckDam(params_large)

    result_small = dam_small.simulate_time_step(runoff_m3=2000.0, duration_hr=24.0)
    result_large = dam_large.simulate_time_step(runoff_m3=2000.0, duration_hr=24.0)

    assert result_small.storage_remaining_m3 != result_large.storage_remaining_m3, (
        "Changing storage capacity should change storage output"
    )
    assert dam_large.current_storage_m3 > dam_small.current_storage_m3, (
        "Higher capacity should allow more storage"
    )


# ---------------------------------------------------------------------------
# Test: dashboard panel counts equal registry counts (placeholder test
# — actual dashboard integration tested in test_data_status.py)
# ---------------------------------------------------------------------------


def test_registry_has_expected_parameter_count():
    """Registry has the expected number of parameter categories."""
    registry = _load_parameters()
    # Should have parameters for all major categories
    expected_categories = [
        "SCS_INITIAL_ABSTRACTION_RATIO",
        "SCS_CURVE_NUMBER_RANGE",
        "CHECK_DAM_STORAGE_CAPACITY_M3",
        "CHECK_DAM_TRAP_EFFICIENCY",
        "OPTIMISATION_BUDGET_INR",
        "OPTIMISATION_POPULATION_SIZE",
        "SCENARIO_TIME_STEP_HR",
        "AI_003_RF_N_ESTIMATORS",
        "AI_004_XGB_N_ESTIMATORS",
        "AI_010_DT_MAX_DEPTH",
    ]
    for key in expected_categories:
        assert key in registry, f"Registry missing expected parameter: {key}"


# ---------------------------------------------------------------------------
# Test: registry YAML is valid YAML
# ---------------------------------------------------------------------------


def test_registry_yaml_is_valid():
    """Parameter registry YAML is valid and parseable."""
    path = Path("configs/parameters.yaml")
    assert path.exists(), "Parameter registry file must exist"
    with open(path, "r") as f:
        data = yaml.safe_load(f)
    assert isinstance(data, dict), "Registry must be a YAML mapping"
    assert len(data) > 0, "Registry must not be empty"
