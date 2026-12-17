# Regression Test Report — Prompt 31 Phase 10

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation
Date: 2026-12-17

## Baseline conventions

Two labelled kinds, kept separate:

- **ANALYTICAL:** expected value from a hand-worked or published example. Arithmetic and source are stored next to the baseline. If a published value cannot be verified, it is marked UNVERIFIED and is NOT used as ground truth.
- **SNAPSHOT (change detection only, not scientific truth):** current output of the code stored to detect future change (water balance on real Shimla data, model output formats, spatial processing outputs, ontology mappings, simulation results, exported data structures). Compared with explicit tolerances; structure compared exactly.

Baselines are updated ONLY by `python scripts/update_baselines.py --reason "<text>"`, which records the reason and before/after values in `tests/regression/CHANGELOG.md`. Tests never update baselines automatically.

## Regression baselines

| Name | Type | Source | Tolerance | Date | Verified ground truth? |
|---|---|---|---|---|---|
| water_balance_scs_cn | ANALYTICAL | USDA NRCS TR-55 (1986), Ch. 2 — SCS-CN runoff Q, CN=75, P=50 mm | abs=0.01 | 2026-12-17 | Yes (hand-worked: S=84.667, Ia=16.933, Q=9.29) |
| water_balance_cn78 (test_regression.py) | ANALYTICAL | USDA NRCS TR-55 (1986) — CN=78 (SoilGroup C, agricultural, fair), 7-step synthetic rainfall series | abs=0.01 (runoff), abs=0.01 (storage) | 2026-12-17 | Yes (hand-worked: rainfall 95.0 mm, runoff ~1.81 mm, storage ~10.84 m3) |

### water_balance_scs_cn (baselines/water_balance_scs_cn.json)

Hand-worked SCS-CN arithmetic:
- S = (1000/75 - 10) inches × 25.4 = 84.667 mm
- Ia = 0.2 × S = 16.933 mm
- Q = (50 - 16.933)² / (50 - 16.933 + 84.667) = 1093.38 / 117.733 ≈ 9.29 mm

Stored in `tests/regression/baselines/water_balance_scs_cn.json` with full metadata block (git commit, date, input checksums, seed, tolerance, library versions).

### water_balance_cn78 (tests/regression/test_regression.py)

Hand-worked from the synthetic 7-step rainfall series [10, 20, 15, 5, 25, 8, 12] mm (sum 95.0 mm), CN=78:
- Per-step runoff: 0, 0.4161, 0.00624, 0, 1.3836, 0, 0 mm → total 1.81 mm
- Runoff volume = 1.8059 mm × 10000 m² / 1000 = 18.059 m³
- Check-dam storage = 18.059 × 0.6 trap efficiency = 10.84 m³

Assertions use `pytest.approx(..., abs=0.01)`.

## Regression test status

- `tests/regression/test_regression.py::test_regression_baseline_water_balance` — PASS (analytical, hand-worked baselines).
- `tests/regression/test_regression.py::test_regression_repeatability` — PASS (same seed → identical output).
- Snapshot tests requiring real Shimla data are marked `real_data` and skip when `data/raw/` provenance files are absent (none present for SRTM/NBSS&LUP).

## Ground-truth rule

No fabricated expected values are presented as scientific ground truth. Where a published/analytical value could not be verified, it is marked UNVERIFIED and excluded from baselines. No such UNVERIFIED values are currently in use.
