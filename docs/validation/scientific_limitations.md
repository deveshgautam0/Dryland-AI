# Scientific Limitations — Hydrological Simulation

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-15
Environment: Python 3.11.15 (venv `.venv/`)

This document ranks each unsupported assumption by impact on simulation results.

## Critical impact (results may be materially wrong without site-specific data)

### L1: No observed data for calibration or validation

**Description:** No genuine data has been downloaded for any of the 7 sources (IMD, NASA POWER, NBSS&LUP, Bhuvan NRSC, SRTM DEM, CGWB, India Water Portal). All `data/raw/*` and `data/processed/*` directories contain only `.gitkeep`. All test fixtures are synthetic.

**Why it matters:** Curve numbers, soil hydraulic properties, recharge coefficients, trap efficiencies, and all hydrological parameters are ASSUMED typical values. Simulation outputs cannot be compared to real catchment behaviour.

**Effect:** All runoff, recharge, and storage volumes are theoretical. Field validation is impossible without observed data.

**Evidence:** `data/raw/*` and `data/processed/*` contain only `.gitkeep`. `docs/project_memory/known_issues.md` records this blocker.

### L2: All hydrological parameters are ASSUMED typical values

**Description:** Every hydrological parameter (CN values, recharge coefficient 0.3, trap efficiency 0.6, fill factors 0.70-0.75, percolation coefficient 0.3, crop coefficient 0.6, soil hydraulic properties) is documented as ASSUMPTION, not measured.

**Why it matters:** Runoff volume scales directly with CN. Recharge volume scales directly with the recharge coefficient. A 20% error in CN can cause a much larger error in runoff (SCS-CN is nonlinear near the initial abstraction threshold).

**Effect:** Absolute volumes (runoff m³, recharge m³, storage m³) are uncertain by potentially large factors. Relative comparisons between scenarios are more robust than absolute values.

**Evidence:** `docs/validation/parameter_sources.md` lists all parameters as ASSUMPTION or UNVERIFIED.

### L3: "Water available" = P − ET is not surface runoff

**Description:** `simulation_engine.py:737` defines `water_available_mm = total_rainfall − total_et`. This is not the surface runoff that harvesting structures capture; it includes infiltration, soil moisture change, and percolation.

**Why it matters:** P − ET overestimates harvestable surface water because it does not subtract infiltration or soil moisture storage.

**Effect:** The "water available" metric (SIM-005/SIM-006) overstates harvestable water. Actual captured runoff is computed separately via SCS-CN and is much smaller.

**Evidence:** `docs/validation/equation_audit.md` Finding 2.

### L4: Infiltration estimated as residual makes water-balance closure trivially zero

**Description:** `compute_water_balance()` at `water_balance.py:471-474` estimates infiltration as `max(0, P − R − ET)` when not provided. The closure error `P − ET − R − I − ΔS` is then exactly 0 by construction.

**Why it matters:** The water-balance "closure" check does not validate physical consistency when infiltration is estimated as a residual.

**Effect:** `all_water_balanced=True` is guaranteed when infiltration is residual-estimated, giving a false sense of validation.

**Evidence:** `docs/validation/equation_audit.md` Finding 1.

### L5: Horton infiltration implemented but unused in the main engine

**Description:** `horton_infiltration()` at `water_balance.py:371` returns cumulative depth but is not called from `run_simulation()`. The soil-water bucket uses saturation-bounded infiltration instead.

**Why it matters:** A documented infiltration method exists but is not exercised in production simulations.

**Effect:** The soil-water bucket's infiltration limit (saturation) differs from Horton's rate-limited infiltration; results depend on which path is used.

**Evidence:** `docs/validation/equation_audit.md` Finding 3.

### L6: Structure recharge not summed into total_recharge_m3

**Description:** `simulation_engine.py:706-709` documents that structure `recharge_m3` is tracked in `structure_results` but not added to `SimulationOutput.total_groundwater_recharge_m3` (which only includes soil percolation recharge).

**Why it matters:** Reported total recharge undercounts structure-mediated recharge.

**Effect:** Groundwater recharge estimates are incomplete; structure recharge is only visible in per-structure results.

**Evidence:** `docs/validation/equation_audit.md` Finding 4.

---

## Moderate impact (results are directionally correct but absolute values uncertain)

### M1: ET partitioning (30% evaporation / 70% transpiration) is assumed

**Description:** `soil_water.py:382-383` hardcodes evaporation_fraction=0.3, transpiration_fraction=0.7.

**Why it matters:** The split between evaporation (direct loss) and transpiration (productive use) affects available water estimates.

**Effect:** Moderate uncertainty in soil moisture and percolation partitioning.

### M2: Evaporation reduction is linear between FC and WP

**Description:** `soil_water.py:388-394` uses linear reduction factor `(SM − WP)/(FC − WP)`.

**Why it matters:** Actual stage-2 evaporation decline is typically nonlinear.

**Effect:** Moderate uncertainty in evaporation estimates during drying periods.

### M3: Soil depth assumed 1.0 m

**Description:** `DEFAULT_SOIL_DEPTH_M = 1.0` m at `soil_water.py:145`.

**Why it matters:** Soil storage capacity (mm) scales linearly with depth. Actual rooting depth varies by crop and soil.

**Effect:** Total soil-water storage volume uncertain proportional to depth error.

### M4: Initial soil moisture fraction assumed 0.5

**Description:** `initial_moisture_fraction=0.5` at `simulation_engine.py:124`.

**Why it matters:** Initial conditions affect early-time-step runoff and infiltration (antecedent moisture is not modelled — CN is fixed).

**Effect:** Early simulation results sensitive to assumed initial moisture.

### M5: CN fixed per simulation (no antecedent moisture adjustment)

**Description:** `cn_for_soil_land_use()` returns a single CN value; no AMC (antecedent moisture condition) adjustment per TR-55.

**Why it matters:** CN should vary with recent rainfall history; fixed CN overestimates runoff after dry periods and underestimates after wet periods.

**Effect:** Temporal runoff distribution is approximate.

### M6: No actual ET method (ET is an input series)

**Description:** ET comes from NASA POWER input; no Hargreaves/Penman-Monteith computation is implemented.

**Why it matters:** ET quality depends entirely on input data quality; no method validation possible.

**Effect:** ET uncertainty propagates directly to water availability and soil moisture.

---

## Low impact (documented, contained, or cosmetic)

### L7: Structure storage uses empirical capacity estimates, not stage-storage curves

**Description:** `check_dam_storage_m3()`, `farm_pond_storage_m3()`, etc. return single capacity values.

**Why it matters:** Real structures have stage-storage relationships (volume varies nonlinearly with depth).

**Effect:** Storage-duration behaviour approximate; acceptable for seasonal/annual aggregation.

### L8: Trap efficiency is static, not event-dependent

**Description:** `trap_efficiency` is a constant fraction applied to all runoff.

**Why it matters:** Trap efficiency varies with flow rate, sediment load, and structure fullness.

**Effect:** Captured runoff volume approximate.

### L9: Seepage and evaporation losses applied as fixed volumes per time step

**Description:** `_evaporation_loss_m3()` and `_seepage_loss_m3()` use fixed rates times area.

**Why it matters:** Evaporation varies with temperature, humidity, wind; seepage varies with hydraulic head.

**Effect:** Loss estimates approximate; acceptable for annual totals.

### L10: No sediment transport or sediment-induced capacity loss

**Description:** No sedimentation module.

**Why it matters:** Check dams and ponds lose capacity over time due to sediment accumulation.

**Effect:** Long-term (multi-year) storage capacity overestimated.

---

## Ranking by impact

| Rank | ID | Limitation | Impact class | Effect on results |
|---|---|---|---|---|
| 1 | L1 | No observed data | Critical | No field validation possible |
| 2 | L2 | All parameters assumed | Critical | Absolute volumes highly uncertain |
| 3 | L3 | P−ET not runoff | Critical | Water availability overstated |
| 4 | L4 | Residual infiltration closure | Critical | False water-balance validation |
| 5 | L5 | Horton unused | Moderate | Infiltration method inconsistent |
| 6 | L6 | Structure recharge not summed | Moderate | Total recharge undercounted |
| 7 | M1 | ET partition assumed | Moderate | E/T split uncertain |
| 8 | M2 | Linear evaporation reduction | Moderate | E estimates approximate |
| 9 | M3 | Soil depth 1.0 m assumed | Moderate | Storage volume uncertain |
| 10 | M4 | Initial moisture 0.5 assumed | Moderate | Early results sensitive |
| 11 | M5 | Fixed CN (no AMC) | Moderate | Temporal runoff approximate |
| 12 | M6 | ET is input only | Moderate | ET quality = input quality |
| 13 | L7 | No stage-storage curves | Low | Storage-duration approximate |
| 14 | L8 | Static trap efficiency | Low | Captured volume approximate |
| 15 | L9 | Fixed loss rates | Low | Loss estimates approximate |
| 16 | L10 | No sedimentation | Low | Long-term capacity overstated |

## Statement on field validation

**No field validation was performed.** No observed data exists for any of the 7 data sources. All simulation outputs are labelled `is_simulated=True` with `data_source="synthetic_test_fixture"`. No calibration results are claimed. No error metrics against observed data are computed.

## Internal validation performed

- Water-balance closure checked within tolerance (trivially satisfied when infiltration is residual — see L4).
- Storage bounded at [0, capacity] for all structures.
- Zero rainfall produces zero runoff (SCS-CN Ia threshold).
- Runoff never exceeds rainfall.
- CN in valid range (0, 100].
- Soil moisture bounded at [WP, saturation].
- All outputs dimensionally consistent (mm ↔ m³ conversions verified).
