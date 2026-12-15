# Equation Audit — Hydrological Calculations

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-15
Environment: Python 3.11.15 (venv `.venv/`)

This document audits every hydrological calculation implemented in the project.
Each row records: module/function, quantity, equation as coded, inputs/outputs with units,
source cited in code, whether tested, and audit findings.

## Conventions

- All depths in mm unless otherwise noted.
- All volumes in m³ unless otherwise noted.
- All rates in mm/day or mm/hr unless otherwise noted.
- 1 mm over 1 m² = 0.001 m³ = 1 litre; 1 mm over 1 ha (10,000 m²) = 10 m³.
- `ASSUMED` = engineering assumption, not measured, not calibrated.
- `VERIFIED` = dimensionally consistent and matches cited reference form.
- `UNVERIFIED` = source cited but numeric value not checked against the cited publication.

---

## Table 1: Hydrological calculation inventory

| # | Module and function | Quantity | Equation or method as coded | Inputs and units | Output and units | Source cited in code | Tested? | Audit status |
|---|---|---|---|---|---|---|---|---|
| 1 | `src/simulation/water_balance.py:285` `scs_cn_potential_retention` | SCS potential retention S | S[inches] = 1000/CN − 10; S[mm] = S[inches] × 25.4 | CN (0-100) | S [mm] | USDA NRCS TR-55 (1986), Ch. 2 | Yes | VERIFIED |
| 2 | `src/simulation/water_balance.py:315` `scs_cn_initial_abstraction` | SCS initial abstraction Ia | Ia = 0.2 × S | S [mm] | Ia [mm] | USDA NRCS TR-55 (1986) | Yes | VERIFIED |
| 3 | `src/simulation/water_balance.py:335` `scs_cn_runoff` | SCS-CN runoff depth Q | Q = (P − Ia)² / (P − Ia + S) if P > Ia, else 0 | P [mm], CN | Q [mm] | USDA NRCS TR-55 (1986), Ch. 2 | Yes | VERIFIED |
| 4 | `src/simulation/water_balance.py:371` `horton_infiltration` | Horton cumulative infiltration F(t) | F(t) = fc×t + (f₀ − fc)×(1 − e⁻ᵏᵗ)/k | t [hr], f₀ [mm/hr], fc [mm/hr], k [1/hr] | F [mm] | Horton (1933), AGU Trans. 14 | Yes | VERIFIED (form matches) |
| 5 | `src/simulation/water_balance.py:419` `compute_water_balance` | Water-balance closure ΔS | ΔS = P − ET − R − I; error = P − ET − R − I − ΔS | P, ET [mm], CN | ΔS [mm], error [mm] | Chow, Maidment & Mays (1988) Ch. 3 | Yes | VERIFIED (closure = 0 by construction when I estimated as residual) |
| 6 | `src/simulation/water_balance.py:511` `check_dam_storage_m3` | Check dam storage capacity | V = A_catchment × h_dam × trap_efficiency | A [m²], h [m], eff [0-1] | V [m³] | ICAR-CRIDA (2010) | Yes | ASSUMED parameters |
| 7 | `src/simulation/water_balance.py:551` `farm_pond_storage_m3` | Farm pond storage capacity | V = A × d × fill_factor | A [m²], d [m], ff [0-1] | V [m³] | ICAR-CRIDA (2012) | Yes | ASSUMED parameters |
| 8 | `src/simulation/water_balance.py:588` `contour_trench_storage_m3` | Contour trench storage | V = ((top_w + bot_w)/2) × depth × length | lengths [m] | V [m³] | ICAR-CRIDA (2015) | Yes | VERIFIED (trapezoidal prism) |
| 9 | `src/simulation/water_balance.py:638` `percolation_tank_storage_m3` | Percolation tank storage | V = A × d × fill_factor | A [m²], d [m], ff [0-1] | V [m³] | ICAR-CRIDA (2010) | Yes | ASSUMED parameters |
| 10 | `src/simulation/water_balance.py:682` `estimate_recharge_m3` | Groundwater recharge volume | R = (I_mm / 1000) × A × coeff | I [mm], A [m²], coeff [0-1] | R [m³] | Todd & Mays (2005) Ch. 3 | Yes | ASSUMED coefficient (0.3) |
| 11 | `src/simulation/water_balance.py:723` `cn_for_soil_land_use` | SCS Curve Number lookup | Table lookup by soil group + land use | soil group, land use | CN [0-100] | USDA NRCS TR-55 (1986) Table 2-2 | Yes | ASSUMED values |
| 12 | `src/simulation/water_balance.py:802` `mm_to_m3` | Depth→volume conversion | V = (depth_mm / 1000) × area | depth [mm], area [m²] | V [m³] | Unit definition | Yes | VERIFIED (1 mm over 1 m² = 0.001 m³) |
| 13 | `src/simulation/water_balance.py:811` `m3_to_mm` | Volume→depth conversion | depth = (volume / area) × 1000 | volume [m³], area [m²] | depth [mm] | Unit definition | Yes | VERIFIED |
| 14 | `src/simulation/water_balance.py:820` `mm_day_to_m3_day` | Flux rate conversion | V/day = (depth_mm_day / 1000) × area | rate [mm/day], area [m²] | V [m³/day] | Unit definition | No | VERIFIED (identical to mm_to_m3) |
| 15 | `src/simulation/soil_water.py:289` `simulate_soil_water_step` | Soil-moisture bucket ΔSM | ΔSM = I − E − T − D; SM_new = SM + ΔSM | I, E, T, D [mm] | ΔSM [mm], new SM [mm] | Mass conservation principle | Yes | VERIFIED (balance error tracked) |
| 16 | `src/simulation/soil_water.py:419` percolation in bucket | Percolation D | D = max(0, SM_after_ET − FC) × coeff | SM [mm], FC [mm], coeff [0-1] | D [mm] | Todd & Mays (2005) | Yes | ASSUMED coefficient (0.3) |
| 17 | `src/simulation/soil_water.py:388` evaporation reduction | Evaporation reduction factor | If SM > FC: 1.0; if WP < SM ≤ FC: (SM−WP)/(FC−WP); else 0.0 | SM [mm], FC [mm], WP [mm] | factor [0-1] | FAO-56 (stage-1/stage-2) | Yes | ASSUMED (linear between FC and WP) |
| 18 | `src/simulation/soil_water.py:382` ET partitioning | ET partition | E = ETc × 0.3 × reduction; T = ETc × 0.7 × stress | ETc [mm] | E, T [mm] | FAO-56 (assumed split) | Yes | ASSUMED (30/70 split) |
| 19 | `src/simulation/soil_water.py:519` `percolation_to_recharge_m3` | Percolation→recharge volume | R = (D_mm / 1000) × A × coeff | D [mm], A [m²], coeff [0-1] | R [m³] | Todd & Mays (2005) | Yes | ASSUMED coefficient |
| 20 | `src/simulation/soil_water.py:257` `texture_to_mm` | Volumetric→depth | depth_mm = fraction × depth_m × 1000 | fraction [m³/m³], depth [m] | depth [mm] | Unit conversion | Yes | VERIFIED |
| 21 | `src/simulation/soil_water.py:469` `initialize_soil_water_state` | Initial SM | SM = WP + fraction × (FC − WP) | WP, FC [mm], fraction [0-1] | SM [mm] | Assumed (0.5 default) | Yes | ASSUMED |
| 22 | `src/simulation/structures.py:177` `CheckDam.simulate_time_step` | Check dam time step | captured = R × trap_eff; storage = min(captured, avail); overflow = max(0, captured − avail); infiltration = min(rate×dt×catchment, storage); recharge = infiltration × coeff | R [m³], dt [hr] | StructureResult [m³] | Empirical (ICAR-CRIDA 2010) | Yes | ASSUMED parameters |
| 23 | `src/simulation/structures.py:298` `FarmPond.simulate_time_step` | Farm pond time step | effective_cap = capacity × fill_factor; all runoff captured; storage = min(runoff, avail) | R [m³], dt [hr] | StructureResult [m³] | Empirical (ICAR-CRIDA 2012) | Yes | ASSUMED parameters |
| 24 | `src/simulation/structures.py:427` `ContourTrench.simulate_time_step` | Contour trench time step | All runoff captured; infiltration through wetted bottom+side area | R [m³], dt [hr], wetted area [m²] | StructureResult [m³] | Empirical (ICAR-CRIDA 2015) | Yes | ASSUMED parameters |
| 25 | `src/simulation/structures.py:571` `PercolationTank.simulate_time_step` | Percolation tank time step | effective_cap = capacity × fill_factor; all runoff captured | R [m³], dt [hr] | StructureResult [m³] | Empirical (ICAR-CRIDA 2010) | Yes | ASSUMED parameters |
| 26 | `src/simulation/simulation_engine.py:336` `_evaporation_loss_m3` | Structure evaporation loss | depth = rate × (dt/24) [mm]; V = mm_to_m3(depth, area) | rate [mm/day], dt [hr], area [m²] | V [m³] | Unit conversion | Yes | VERIFIED |
| 27 | `src/simulation/simulation_engine.py:350` `_seepage_loss_m3` | Structure seepage loss | depth = rate × (dt/24) [mm]; V = mm_to_m3(depth, area) | rate [mm/day], dt [hr], area [m²] | V [m³] | Unit conversion | Yes | VERIFIED |
| 28 | `src/simulation/simulation_engine.py:363` `_runoff_m3` | Runoff volume | Q_depth = scs_cn_runoff(P, CN); V = mm_to_m3(Q, area) | P [mm], CN, area [m²] | V [m³] | TR-55 + unit conversion | Yes | VERIFIED |
| 29 | `src/simulation/simulation_engine.py:737` Water availability | Water available | W_avail = P_total − ET_total | P, ET [mm] | W_avail [mm] | SIM-005/SIM-006 definition | Yes | ASSUMED definition (P−ET is not surface runoff) |
| 30 | `src/simulation/spatial.py:236` `aggregate_subcatchment_results` | Spatial aggregation | Extensive quantities summed; soil moisture area-weighted | per-subcatchment results | watershed totals [mm, m³] | Mass conservation | Yes | VERIFIED (sums preserved) |

---

## Table 2: Constants and default values

| Constant | Value | Unit | Module:line | Origin | Source cited | Range check |
|---|---|---|---|---|---|---|
| GRAVITY_M_S2 | 9.80665 | m/s² | water_balance.py:72 | Documented (not used) | — | N/A |
| WATER_DENSITY_KG_M3 | 1000.0 | kg/m³ | water_balance.py:75 | Documented (not used) | — | N/A |
| SECONDS_PER_DAY | 86400 | s/day | water_balance.py:78 | Unit definition | — | OK |
| DAYS_PER_YEAR | 365 | days/yr | water_balance.py:79 | Unit definition | — | OK |
| SCS_INITIAL_ABSTRACTION_RATIO | 0.2 | dimensionless | water_balance.py:82 | Standard | TR-55 | OK (0-1) |
| DEFAULT_RECHARGE_COEFFICIENT | 0.3 | dimensionless | water_balance.py:87 | ASSUMED | Todd & Mays (2005) Ch.3 | OK (0-1) |
| DEFAULT_CHECK_DAM_TRAP_EFFICIENCY | 0.6 | dimensionless | water_balance.py:92 | ASSUMED | ICAR-CRIDA (2010) | OK (0-1) |
| DEFAULT_FARM_POND_FILL_FACTOR | 0.75 | dimensionless | water_balance.py:97 | ASSUMED | ICAR-CRIDA (2012) | OK (0-1) |
| DEFAULT_CONTOUR_TRENCH_INFILTRATION_RATE_MM_HR | 5.0 | mm/hr | water_balance.py:102 | ASSUMED | ICAR-CRIDA (2015) | Physically possible |
| DEFAULT_PERCOLATION_TANK_FILL_FACTOR | 0.70 | dimensionless | water_balance.py:108 | ASSUMED | ICAR-CRIDA (2010) | OK (0-1) |
| DEFAULT_TRENCH_SIDE_SLOPE | 0.5 | H:V | water_balance.py:113 | ASSUMED | ICAR-CRIDA (2015) | OK |
| DEFAULT_PERCOLATION_COEFFICIENT | 0.3 | dimensionless | soil_water.py:135 | ASSUMED | Todd & Mays (2005) | OK (0-1) |
| DEFAULT_CROP_COEFFICIENT | 0.6 | dimensionless | soil_water.py:141 | ASSUMED | FAO-56 Table 12 | OK (0-2) |
| DEFAULT_SOIL_DEPTH_M | 1.0 | m | soil_water.py:145 | ASSUMED | Rooting depth | OK |
| Evaporation fraction (ET partition) | 0.3 | dimensionless | soil_water.py:382 | ASSUMED | FAO-56 | OK (0-1) |
| Transpiration fraction (ET partition) | 0.7 | dimensionless | soil_water.py:383 | ASSUMED | FAO-56 | OK (0-1) |
| Initial moisture fraction | 0.5 | dimensionless | simulation_engine.py:124 | ASSUMED | — | OK (0-1) |

---

## Audit findings and corrections

### Finding 1: Water-balance closure is 0 by construction when infiltration is estimated as residual

**Evidence:** `compute_water_balance()` at `water_balance.py:471-474` estimates infiltration as `max(0, P − R − ET)` when `infiltration_mm is None`. Then `storage_change_mm = P − ET − R − I` and `error = P − ET − R − I − ΔS`. Substituting ΔS gives error = 0 exactly (within floating point).

**Impact:** The water-balance "closure" check is trivially satisfied when infiltration is not independently measured. It does not validate physical consistency.

**Status:** Documented in code notes (lines 471-453). No code change; test will use independently-specified infiltration to exercise the non-trivial path.

### Finding 2: "Water available" = P − ET is not surface runoff

**Evidence:** `simulation_engine.py:737` defines `water_available_mm = total_rainfall − total_et`. The original proposal describes runoff as "rainfall minus evapotranspiration". This is physically invalid — P − ET includes infiltration, storage change, and is not the surface runoff that harvesting structures capture. Actual surface runoff is computed separately via SCS-CN.

**Impact:** The "water available" metric overestimates harvestable surface water. It is labelled as a definition (SIM-005/SIM-006), not as runoff.

**Status:** No code change; documented as a scientific limitation. The audit clearly separates P−ET (water availability) from SCS-CN runoff.

### Finding 3: Horton infiltration is cumulative depth, but used as if it were a rate-capacity limit

**Evidence:** `horton_infiltration()` returns cumulative depth F(t). In `simulate_soil_water_step()`, infiltration is bounded only by saturation space, not by Horton capacity. Horton is implemented but not called from the simulation engine (it is a standalone function).

**Impact:** Horton infiltration is implemented but unused in the main simulation path. The soil-water bucket uses saturation-bounded infiltration instead.

**Status:** Documented. Horton function is available but not integrated into `run_simulation()`.

### Finding 4: Structure recharge is not added to total_recharge_m3

**Evidence:** `simulation_engine.py:706-709` comment: "Structure recharge is separate from soil percolation recharge. Note: total_recharge_m3 already includes soil percolation; structure recharge is tracked in structure results." Structure `recharge_m3` is in `structure_results` but not summed into `SimulationOutput.total_groundwater_recharge_m3`.

**Impact:** Total reported recharge undercounts structure-mediated recharge. This is a known, documented separation.

**Status:** Documented. No code change (intentional separation), but noted as a limitation.

### Finding 5: CN lookup values are ASSUMED typical values, not site-specific

**Evidence:** `cn_for_soil_land_use()` at `water_balance.py:755-794` uses TR-55 typical values, documented as "ASSUMED, not measured".

**Impact:** Runoff estimates depend directly on CN; using typical values introduces uncertainty.

**Status:** Documented. No code change; must be replaced with site-specific data before production use.

---

## Correction log

| # | File:line | Before | After | Reason | Test proving it |
|---|---|---|---|---|---|
| 1 | `src/data_acquisition/srtm_processor.py:503` | `dtype="int32"` | `dtype="int64"` | Flow accumulation array overflowed int32 (max ~2.1e9) when many cells flow into a convergence cell, producing `RuntimeWarning: overflow encountered in scalar add` at line 537. int64 max (~9.2e18) is sufficient for any realistic DEM. | `tests/validation/test_data_acquisition.py::test_flow_accumulation_no_integer_overflow` and `::test_flow_accumulation_dtype_int64` |
| 2 | `src/data_acquisition/soil_processor.py:613` | `centroids = gdf.geometry.centroid` (computed in geographic CRS) | Reproject to projected CRS (UTM zone based on data longitude) before computing centroids, then transform back to geographic for storage | Centroids computed in degree-based geographic CRS produce incorrect positions for area/distance calculations, producing `UserWarning: Geometry is in a geographic CRS. Results from 'centroid' are likely incorrect.` | `tests/validation/test_data_acquisition.py::test_to_xarray_geographic_crs_no_centroid_warning` |

---

## Missing / unimplemented calculations

The following calculations mentioned in the module docstrings or design principles are NOT implemented:

- No actual evapotranspiration method (Hargreaves/Penman-Monteith) — ET is an input series, not computed.
- No Green-Ampt infiltration — Horton is implemented but unused in the engine.
- No stage-storage curves for structures — storage uses empirical capacity estimates only.
- No sediment transport / trap efficiency dynamics — trap efficiency is a static fraction.
