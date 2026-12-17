# Parameter Sources — Hydrological and Optimisation Parameters

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation
Date: 2026-12-17
Branch: `dashboard-real-data`

## Purpose

This document lists every parameter used in the hydrological simulation and
optimisation modules, along with its source, status, and the exact reference
(where available). Parameters are classified as:

- **VERIFIED_FROM_SOURCE** — value read from a cited source with exact reference
- **ASSUMED** — reasonable choice, no source (must be replaced before production)
- **PLACEHOLDER** — unresolved, TD-008 items, no value assigned
- **UNVERIFIED_CITATION** — source named but could not be read/verified

No parameter value is fabricated. All assumed values are clearly marked.

## Parameter Source Table

| Parameter | Value | Unit | Source | Status | Exact Reference | Notes |
|-----------|-------|------|--------|--------|-----------------|-------|
| SCS Initial Abstraction Ratio | 0.2 | dimensionless | USDA NRCS TR-55 (1986), Ch. 2 | VERIFIED_FROM_SOURCE | Ia = 0.2 × S, standard SCS-CN parameter | Well-established |
| SCS Curve Number — Soil Group A, agricultural, fair | 62 | dimensionless | USDA NRCS TR-55 (1986), Table 2-2 | ASSUMED | Table 2-2, "Runoff curve numbers for agricultural land" | Typical value; not locally verified |
| SCS Curve Number — Soil Group B, agricultural, fair | 71 | dimensionless | USDA NRCS TR-55 (1986), Table 2-2 | ASSUMED | Table 2-2 | Typical value; not locally verified |
| SCS Curve Number — Soil Group C, agricultural, fair | 78 | dimensionless | USDA NRCS TR-55 (1986), Table 2-2 | ASSUMED | Table 2-2 | Typical value; not locally verified |
| SCS Curve Number — Soil Group D, agricultural, fair | 81 | dimensionless | USDA NRCS TR-55 (1986), Table 2-2 | ASSUMED | Table 2-2 | Typical value; not locally verified |
| Check Dam Storage Capacity | 1000.0 | m³ | ASSUMED — placeholder | ASSUMED | No source; placeholder default | Must be replaced with site-specific design |
| Check Dam Trap Efficiency | 0.6 | dimensionless | ASSUMED — typical value | ASSUMED | No source; typical value | Must be replaced with local measurements |
| Check Dam Evaporation Loss | 5.0 | mm/day | ASSUMED — typical dryland value | ASSUMED | No source; typical value | Must be replaced with local meteorological data |
| Check Dam Seepage Loss | 2.0 | mm/day | ASSUMED — typical value | ASSUMED | No source; typical value | Must be replaced with soil permeability data |
| Farm Pond Storage Capacity | 5000.0 | m³ | ASSUMED — placeholder | ASSUMED | No source; placeholder default | Must be replaced with site-specific design |
| Contour Trench Storage Capacity | 100.0 | m³ | ASSUMED — placeholder | ASSUMED | No source; placeholder default | Must be replaced with site-specific design |
| Percolation Tank Storage Capacity | 10000.0 | m³ | ASSUMED — placeholder | ASSUMED | No source; placeholder default | Must be replaced with site-specific design |
| Simulation Time Step | 24.0 | hours | ASSUMED — daily step | ASSUMED | No source; typical daily step | May need refinement |
| Optimisation Population Size | 30 | count | ASSUMED — typical GA value | ASSUMED | No source; typical GA population | Should be tuned for problem |
| Optimisation Generations | 50 | count | ASSUMED — typical GA value | ASSUMED | No source; typical GA generations | Should be tuned for convergence |
| Optimisation Crossover Rate | 0.7 | probability | ASSUMED — typical GA value | ASSUMED | No source; typical crossover rate | Should be tuned for problem |
| Optimisation Mutation Rate | 0.1 | probability | ASSUMED — typical GA value | ASSUMED | No source; typical mutation rate | Should be tuned for problem |
| Optimisation Elitism Count | 2 | count | ASSUMED — typical GA value | ASSUMED | No source; typical elitism count | Should be tuned for problem |
| Optimisation Random Seed | 42 | seed | ASSUMED — reproducibility | ASSUMED | No source; any value works | Change only if different random behavior needed |
| Optimisation Budget | 500,000 | INR | ASSUMED — placeholder | ASSUMED | No source; placeholder budget | CRITICAL: must be replaced with actual budget |
| Scenario Time Step | 24.0 | hours | ASSUMED — daily step | ASSUMED | No source; typical daily step | |
| Scenario Rainfall Variation Factor | 1.0 | dimensionless | ASSUMED — no variation | ASSUMED | No source; baseline (no variation) | Change for sensitivity analysis |
| AI-001 LSTM — all hyperparameters | null | — | UNRESOLVED — TD-008 | PLACEHOLDER | No value assigned | Must be determined through experimentation |
| AI-002 GRU — all hyperparameters | null | — | UNRESOLVED — TD-008 | PLACEHOLDER | No value assigned | Must be determined through experimentation |
| AI-003 Random Forest — all hyperparameters | null | — | UNRESOLVED — TD-008 | PLACEHOLDER | No value assigned | Must be determined through experimentation |
| AI-004 XGBoost — all hyperparameters | null | — | UNRESOLVED — TD-008 | PLACEHOLDER | No value assigned | Must be determined through experimentation |
| AI-005 Random Forest — all hyperparameters | null | — | UNRESOLVED — TD-008 | PLACEHOLDER | No value assigned | Must be determined through experimentation |
| AI-006 XGBoost — all hyperparameters | null | — | UNRESOLVED — TD-008 | PLACEHOLDER | No value assigned | Must be determined through experimentation |
| AI-007 Genetic Algorithm — all hyperparameters | null | — | UNRESOLVED — TD-008 | PLACEHOLDER | No value assigned | Must be determined through experimentation |
| AI-008 Reinforcement Learning — all hyperparameters | null | — | UNRESOLVED — TD-008 | PLACEHOLDER | No value assigned | Must be determined through experimentation |
| AI-009 CNN — all hyperparameters | null | — | UNRESOLVED — TD-008 | PLACEHOLDER | No value assigned | Must be determined through experimentation |
| AI-010 Decision Tree — all hyperparameters | null | — | UNRESOLVED — TD-008 | PLACEHOLDER | No value assigned | Must be determined through experimentation |

## Sources Consulted

1. **USDA NRCS TR-55 (1986)**, "Urban Hydrology for Small Watersheds," Chapter 2 — SCS-CN method, initial abstraction ratio, curve number tables. This is the primary source for hydrological parameters.

2. **cn=78 for Soil Group C, agricultural, fair** — assumed from TR-55 Table 2-2 typical values, not verified against local measurements.

## Sources NOT Found / Could Not Verify

- No local soil group to curve number mapping for Himachal Pradesh or any dryland region in India was found.
- No local trap efficiency measurements for check dams in India were found.
- No local evaporation/seepage rates for water harvesting structures were found.
- No local optimisation budget data was found.

## Parameters Requiring User/Supervisor Input

The following parameters MUST be provided before any real-world deployment:

1. **Optimisation Budget (INR)** — actual available budget for water harvesting structures
2. **Curve Number (CN)** — locally calibrated values for local soil types and land use
3. **Structure parameters** (trap efficiency, evaporation, seepage) — locally measured values
4. **All AI model hyperparameters** — must be determined through experimentation with local data
