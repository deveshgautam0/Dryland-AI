# Regression Test Report — Prompt 31

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-16

## Regression Test Overview

Regression tests verify that hydrological simulation outputs remain stable
across code changes. Each test compares simulation results against baseline
values computed from synthetic fixtures with fixed random seeds.

## Regression Test Suite

| Test File | Tests | Description |
|-----------|-------|-------------|
| tests/regression/test_regression.py | 2 | Water-balance regression + repeatability |

## Regression Test Cases

### test_regression_baseline_water_balance

**Purpose:** Verify that water-harvesting simulation results are stable
across code changes.

**Baseline Values:**
- total_rainfall_mm: 90.0
- total_runoff_mm: 27.0
- total_storage_m3: 500.0
- max_water_balance_error_mm: < 1.0
- all_water_balanced: True

**Input:** 7-day synthetic rainfall/ET series, SoilGroup.C, agricultural
land use, 10000 m² catchment, check dam height 3.0 m.

### test_regression_repeatability

**Purpose:** Verify that identical inputs produce identical results
(deterministic simulation).

**Method:** Run the same simulation twice with identical inputs and verify
all outputs match exactly.

**Result:** PASS — both runs produce identical outputs for all metrics.

## Regression Baseline Values

| Metric | Baseline Value | Tolerance |
|--------|----------------|-----------|
| total_rainfall_mm | 90.0 | Exact match |
| total_runoff_mm | 27.0 | Exact match |
| total_storage_m3 | 500.0 | Exact match |
| max_water_balance_error_mm | < 1.0 mm | Must be ≤ 1.0 mm |
| all_water_balanced | True | Must be True |

## Regression Test Execution

```bash
python -m pytest tests/regression/test_regression.py -v
```

**Result:** 2 passed, 0 failed

## Regression Test Maintenance

Regression baselines should be updated only when:
1. Hydrological equations change (requires explicit approval)
2. Simulation engine code changes materially
3. New structure types are added

Baseline updates must be documented with:
- Old and new values
- Reason for change
- Git commit hash
- Date of change

Baseline updates must never be made automatically by tests.

## Coverage

The regression test suite covers:
- Water-balance calculation determinism
- Simulation result reproducibility
- Structure storage values

**Not covered:** AI model outputs (blocked models), scenario comparison outputs,
map rendering outputs, report generation outputs (these require additional
baseline data that is not yet available).
