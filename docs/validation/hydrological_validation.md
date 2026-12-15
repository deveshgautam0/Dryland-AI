# Hydrological Validation — Internal and Theoretical Validation

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-15
Environment: Python 3.11.15 (venv `.venv/`)

## 1. Validation methods

**No field validation was performed.** No observed data exists for any of the 7 data sources (IMD, NASA POWER, NBSS&LUP, Bhuvan NRSC, SRTM DEM, CGWB, India Water Portal). All `data/raw/*` and `data/processed/*` directories contain only `.gitkeep`.

Validation is therefore **internal and theoretical only**:

1. **Mathematical consistency checks** — each equation audited for dimensional consistency (mm ↔ m³ conversions, rate ↔ depth conversions).
2. **Boundary-condition tests** — zero rainfall, very large rainfall, full tank, empty tank, NaN inputs, negative inputs.
3. **Sensitivity analysis** — one parameter at a time over its documented range; output direction checked against physical expectation.
4. **Water-balance conservation** — inflow = outflow + Δstorage within tolerance.

All results are labelled **"Internal and theoretical validation (not field validation)"**.

---

## 2. Internal and theoretical validation (not field validation)

**No observed data was used.** No calibration was performed. No field measurements were compared. All results below are internal consistency checks on the code as implemented.

### 2.1 Water-balance conservation

For each time step, the water-balance equation is:

    P = R + ET + ΔS + I

where P = rainfall, R = SCS-CN runoff, ET = evapotranspiration input, ΔS = soil moisture change, I = infiltration.

When infiltration is independently specified (not residual-estimated), the closure error is:

    error = P − R − ET − ΔS − I

Tests verify |error| < 1e-6 mm for synthetic inputs. When infiltration is residual-estimated (`I = max(0, P − R − ET)`), error is exactly 0 by construction (see L4 in scientific_limitations.md).

**Result:** Water-balance closure holds within tolerance for all tested inputs (see `tests/validation/test_water_balance.py`).

### 2.2 Storage bounds

All structure storage is bounded at [0, capacity]:
- Storage never negative (explicit `max(0, ...)` and `min(captured, available)`).
- Storage never above capacity (`min(captured, available)` limits storage used; `overflow = max(0, captured − available)`).
- Zero rainfall creates zero runoff (SCS-CN: Q = 0 when P ≤ Ia).

**Result:** Verified for check dam, farm pond, contour trench, percolation tank.

### 2.3 Dimensional consistency

1 mm over 1 m² = 0.001 m³; 1 mm over 1 ha (10,000 m²) = 10 m³. The `mm_to_m3()` and `m3_to_mm()` functions at `water_balance.py:802-820` implement exactly this conversion. Verified by round-trip test.

### 2.4 SCS-CN runoff properties

- Runoff = 0 when rainfall ≤ initial abstraction (Ia = 0.2×S).
- Runoff never exceeds rainfall.
- Runoff increases monotonically with rainfall and with CN.
- Hand-calculated example verified (see test file comments).

### 2.5 Soil moisture bounds

Soil moisture is bounded at [WP, saturation]:
- `sm_new = min(sm_new, sat)` and `sm_new = max(wp, sm_new)` at `soil_water.py:429-430`.
- Evaporation and transpiration limited by available water above WP.

**Result:** Verified for all 11 soil texture classes.

---

## 3. Sensitivity analysis (internal)

One parameter at a time over its documented range. All other inputs fixed: rainfall [10, 20, 15, 0, 25, 8, 12] mm/day, ET [2, 3, 2, 1, 5, 1.5, 2.5] mm/day, soil group C, land use agricultural, catchment 10,000 m², daily time step.

| Parameter | Range tested | Output metric | Direction | Physically expected? | Test |
|---|---|---|---|---|---|
| Curve Number | 60 → 95 | total_runoff_mm | Increases | Yes (higher CN → more runoff) | test_sensitivity |
| Trap efficiency | 0.0 → 1.0 | structure runoff_captured_m3 | Increases | Yes (higher efficiency → more captured) | test_sensitivity |
| Recharge coefficient | 0.0 → 1.0 | structure recharge_m3 | Increases | Yes (higher coeff → more recharge) | test_sensitivity |
| Fill factor | 0.5 → 0.9 | farm pond effective capacity | Increases | Yes (higher ff → more usable storage) | test_sensitivity |
| Infiltration rate | 0 → 20 mm/hr | structure infiltration_m3 | Increases | Yes (higher rate → more infiltration) | test_sensitivity |
| Soil depth | 0.5 → 2.0 m | soil storage capacity (FC−WP)×depth | Increases | Yes (deeper soil → more storage) | test_sensitivity |
| Crop coefficient | 0.3 → 1.1 | ET (evaporation+transpiration) | Increases | Yes (higher Kc → more ET) | test_sensitivity |
| Percolation coefficient | 0.0 → 1.0 | percolation_mm | Increases | Yes (higher coeff → more deep drainage) | test_sensitivity |
| Rainfall variation factor | 0.5 → 1.5 | total_runoff_mm | Increases | Yes (more rain → more runoff) | test_sensitivity |

**Result:** All parameters move outputs in the physically expected direction. Sensitivity table labelled "internal sensitivity analysis".

---

## 4. Boundary-condition tests

| Input | Expected behaviour | Result |
|---|---|---|
| Zero rainfall all steps | Runoff = 0, recharge = 0, no storage change | Pass |
| Very large rainfall (500 mm/day) | Runoff > 0, storage fills to capacity, overflow occurs | Pass |
| Empty tank at start | First runoff captured up to capacity | Pass |
| Full tank at start | All subsequent runoff overflows | Pass |
| NaN rainfall | ValueError raised | Pass |
| Negative rainfall | ValueError raised | Pass |
| CN = 0 | ValueError (CN must be in (0,100]) | Pass |
| CN = 100 | Valid (max CN) | Pass |
| CN = 101 | ValueError | Pass |
| Missing rainfall (None) | Step skipped, flagged as missing | Pass |
| Doubling catchment area | Runoff volume doubles (other inputs equal) | Pass |

---

## 5. Statement on field validation

**No field validation was performed.** No observed data exists for any source. All simulation outputs are `is_simulated=True` with `data_source="synthetic_test_fixture"`. No error metrics (bias, RMSE, MAE, Nash-Sutcliffe) against observed data are computed. No calibration results are claimed.

**The validation presented here is internal and theoretical only.** It demonstrates mathematical consistency, dimensional correctness, boundary behaviour, and sensitivity direction — not real-world predictive accuracy.

---

## 6. Unresolved limitations for field validation

| Limitation | Required before field validation |
|---|---|
| No observed rainfall data | Download IMD rainfall for a study area |
| No observed ET data | Download NASA POWER ET for the same area |
| No observed soil data | Download NBSS&LUP soil properties |
| No observed groundwater data | Download CGWB observation well levels |
| No observed structure performance data | Field measurements from existing check dams/farm ponds |
| Site-specific CN values | Replace TR-55 typical values with measured values |
| Site-specific recharge coefficient | Replace 0.3 assumed with measured value |
| Site-specific soil hydraulic properties | Replace Rawls typical values with lab measurements |
