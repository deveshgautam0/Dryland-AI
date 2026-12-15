# Parameter Sources — Hydrological Parameters

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-15

This document lists every hydrological parameter used in the simulation, with:
- Name, value, unit
- Where it is used (module:line)
- Source (publication, standard, dataset)
- Status: VERIFIED / UNVERIFIED / ASSUMPTION / PLACEHOLDER
- Valid range

## Conventions

- **VERIFIED**: Value checked against the cited publication/source.
- **UNVERIFIED**: Source cited but numeric value not independently checked against the publication.
- **ASSUMPTION**: Engineering assumption, not measured, not calibrated; must be replaced with site-specific data.
- **PLACEHOLDER**: No value assigned; must be supplied before production use.

## Parameters from src/simulation/water_balance.py

| Name | Value | Unit | Module:line | Source | Status | Valid range |
|---|---|---|---|---|---|---|
| GRAVITY_M_S2 | 9.80665 | m/s² | water_balance.py:72 | Standard constant | VERIFIED | >0 |
| WATER_DENSITY_KG_M3 | 1000.0 | kg/m³ | water_balance.py:75 | Standard constant | VERIFIED | >0 |
| SECONDS_PER_DAY | 86400 | s/day | water_balance.py:78 | Unit definition | VERIFIED | exact |
| DAYS_PER_YEAR | 365 | days/yr | water_balance.py:79 | Unit definition | VERIFIED | exact |
| SCS_INITIAL_ABSTRACTION_RATIO | 0.2 | dimensionless | water_balance.py:82 | TR-55 (USDA NRCS, 1986) | UNVERIFIED | (0, 1) |
| DEFAULT_RECHARGE_COEFFICIENT | 0.3 | dimensionless | water_balance.py:87 | Todd & Mays (2005) Ch.3 | UNVERIFIED | (0, 1] |
| DEFAULT_CHECK_DAM_TRAP_EFFICIENCY | 0.6 | dimensionless | water_balance.py:92 | ICAR-CRIDA (2010) | ASSUMPTION | [0, 1] |
| DEFAULT_FARM_POND_FILL_FACTOR | 0.75 | dimensionless | water_balance.py:97 | ICAR-CRIDA (2012) | ASSUMPTION | [0, 1] |
| DEFAULT_CONTOUR_TRENCH_INFILTRATION_RATE_MM_HR | 5.0 | mm/hr | water_balance.py:102 | ICAR-CRIDA (2015) | ASSUMPTION | >0 |
| DEFAULT_PERCOLATION_TANK_FILL_FACTOR | 0.70 | dimensionless | water_balance.py:108 | ICAR-CRIDA (2010) | ASSUMPTION | [0, 1] |
| DEFAULT_TRENCH_SIDE_SLOPE | 0.5 | H:V | water_balance.py:113 | ICAR-CRIDA (2015) | ASSUMPTION | >0 |

## Curve Number lookup table (water_balance.py:755-794)

CN values are ASSUMED typical values from TR-55 Table 2-2, not measured:

| Soil Group | Land Use | CN | Status |
|---|---|---|---|
| A | agricultural | 67 | ASSUMED |
| B | agricultural | 78 | ASSUMED |
| C | agricultural | 85 | ASSUMED |
| D | agricultural | 89 | ASSUMED |
| A | forest | 30 | ASSUMED |
| B | forest | 55 | ASSUMED |
| C | forest | 70 | ASSUMED |
| D | forest | 77 | ASSUMED |
| A | wasteland | 63 | ASSUMED |
| B | wasteland | 75 | ASSUMED |
| C | wasteland | 81 | ASSUMED |
| D | wasteland | 88 | ASSUMED |

Valid CN range: (0, 100] per TR-55.

## Parameters from src/simulation/soil_water.py

| Name | Value | Unit | Module:line | Source | Status | Valid range |
|---|---|---|---|---|---|---|
| DEFAULT_PERCOLATION_COEFFICIENT | 0.3 | dimensionless | soil_water.py:135 | Todd & Mays (2005) | UNVERIFIED | (0, 1] |
| DEFAULT_CROP_COEFFICIENT | 0.6 | dimensionless | soil_water.py:141 | FAO-56 Table 12 | UNVERIFIED | [0, 2] |
| DEFAULT_SOIL_DEPTH_M | 1.0 | m | soil_water.py:145 | Assumed rooting depth | ASSUMPTION | >0 |
| Evaporation fraction | 0.3 | dimensionless | soil_water.py:382 | Assumed (FAO-56) | ASSUMPTION | [0, 1] |
| Transpiration fraction | 0.7 | dimensionless | soil_water.py:383 | Assumed (FAO-56) | ASSUMPTION | [0, 1] |

Soil hydraulic properties (Rawls et al., 1982) — all ASSUMED typical values:

| Texture | Field capacity | Wilting point | Saturation | Unit | Status |
|---|---|---|---|---|---|
| Sand | 0.10 | 0.05 | 0.40 | m³/m³ | ASSUMED |
| Loamy sand | 0.14 | 0.08 | 0.39 | m³/m³ | ASSUMED |
| Sandy loam | 0.21 | 0.11 | 0.38 | m³/m³ | ASSUMED |
| Loam | 0.27 | 0.15 | 0.41 | m³/m³ | ASSUMED |
| Silt loam | 0.32 | 0.17 | 0.43 | m³/m³ | ASSUMED |
| Clay loam | 0.34 | 0.21 | 0.42 | m³/m³ | ASSUMED |
| Silty clay loam | 0.36 | 0.23 | 0.44 | m³/m³ | ASSUMED |
| Sandy clay loam | 0.32 | 0.19 | 0.39 | m³/m³ | ASSUMED |
| Clay | 0.38 | 0.28 | 0.45 | m³/m³ | ASSUMED |
| Silty clay | 0.39 | 0.29 | 0.44 | m³/m³ | ASSUMED |
| Sandy clay | 0.36 | 0.25 | 0.40 | m³/m³ | ASSUMED |

Constraint: field_capacity > wilting_point > 0; saturation > field_capacity.

## Parameters from src/simulation/structures.py

| Name | Value | Unit | Module:line | Source | Status | Valid range |
|---|---|---|---|---|---|---|
| trap_efficiency | 0.6 (default) | dimensionless | structures.py:680 | ICAR-CRIDA (2010) | ASSUMPTION | [0, 1] |
| fill_factor (farm pond) | 0.75 (default) | dimensionless | structures.py:781 | ICAR-CRIDA (2012) | ASSUMPTION | [0, 1] |
| fill_factor (percolation tank) | 0.70 (default) | dimensionless | structures.py:1000 | ICAR-CRIDA (2010) | ASSUMPTION | [0, 1] |
| recharge_coefficient | 0.3 (default) | dimensionless | structures.py:682 | Todd & Mays (2005) | ASSUMPTION | [0, 1] |
| infiltration_rate_mm_hr | 5.0 (trench default) | mm/hr | structures.py:681 | ICAR-CRIDA (2015) | ASSUMPTION | >0 |
| catchment_area_contributing_width | 10.0 | m per m trench | structures.py:949 | Assumed | ASSUMPTION | >0 |

## Parameters from src/simulation/simulation_engine.py

| Name | Value | Unit | Module:line | Source | Status | Valid range |
|---|---|---|---|---|---|---|
| time_step_hr | 24.0 | hr | simulation_engine.py:119 | Default daily | ASSUMPTION | >0 |
| crop_coefficient | 0.6 | dimensionless | simulation_engine.py:121 | FAO-56 | ASSUMPTION | [0, 2] |
| percolation_coefficient | 0.3 | dimensionless | simulation_engine.py:122 | Todd & Mays | ASSUMPTION | (0, 1] |
| soil_depth_m | 1.0 | m | simulation_engine.py:123 | Assumed | ASSUMPTION | >0 |
| initial_soil_moisture_fraction | 0.5 | dimensionless | simulation_engine.py:124 | Assumed | ASSUMPTION | [0, 1] |
| rainfall_variation_factor | 1.0 | dimensionless | scenario.py:55 | Baseline = 1.0 | ASSUMPTION | ≥0 |

## Unresolved parameters (TD-008)

The following AI-model hyperparameters are documented as UNRESOLVED in `docs/technical_decisions.md`:

- All AI model hyperparameters (LSTM layers, GRU units, RF n_estimators, XGBoost learning_rate, GA population size, GA generations, RL learning_rate, RL discount_factor, RL exploration_rate)
- ML model training data requirements

These are listed as ASSUMPTION/PLACEHOLDER and must be resolved before AI model training.

## Sources NOT independently verified

The following sources are cited in code but their specific numeric values were not checked against the publication during this audit:

- Todd & Mays (2005), Groundwater Hydrology, Chapter 3 — recharge coefficient range 0.1-0.5 → **UNVERIFIED**
- ICAR-CRIDA (2010, 2012, 2015) — trap efficiency, fill factor, infiltration rates → **UNVERIFIED**
- Rawls et al. (1982) — soil hydraulic properties → **UNVERIFIED**
- FAO-56 (Allen et al., 1998) — crop coefficient, ET partitioning → **UNVERIFIED**
- USDA NRCS TR-55 (1986) — CN values, initial abstraction ratio → **UNVERIFIED**
