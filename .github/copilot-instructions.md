# Project Development Rules

**Project:** AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India  
**Authoritative specification:** MSc Thesis proposal 6.pdf (original research proposal)  
**Working directory:** /Users/deveshgautam/Desktop/Dryland AI

## Permanent Development Rules

1. **The original research proposal is the authoritative specification.** MSc Thesis proposal 6.pdf governs all requirements. No requirement may be silently removed, replaced, or simplified.

2. **Never silently remove or replace an original requirement.** If a requirement appears infeasible, document the issue in `docs/technical_decisions.md` and flag it for review. Do not substitute an alternative.

3. **Never fabricate datasets, measurements, model results, or scientific references.** All data must come from the six original sources (IMD, NASA POWER, NBSS&LUP ICAR, Bhuvan NRSC, SRTM DEM, CGWB, India Water Portal).

4. **Never substitute synthetic observations for genuine measurements.** Validation must use real CGWB observations, not generated data.

5. **Document all assumptions and scientific constants.** Every assumption must be recorded with rationale in `docs/technical_decisions.md`.

6. **Include units for all physical variables.** Rainfall (mm), evapotranspiration (mm/day), elevation (m), slope (degrees or percent), recharge (mm/year), volume (m³), etc. No unitless physical quantities.

7. **Record the CRS for all spatial outputs.** Every raster and vector output must document its coordinate reference system (WGS84/UTM per proposal). No spatial output without CRS metadata.

8. **Keep raw data unchanged.** Files in `data/raw/` must never be modified. All processing writes to `data/processed/` or `data/generated/`.

9. **Separate raw, processed, and generated datasets.** Directory structure: `data/raw/`, `data/processed/`, `data/generated/`. Never mix these categories.

10. **Implement automated tests for calculations and data processing.** Every reprojection, normalization, interpolation, slope/aspect/watershed derivation, and model calculation must have a corresponding automated test.

11. **Document every model's inputs, outputs, and evaluation metrics.** For each of the eight AI techniques (LSTM, GRU, Random Forest, XGBoost, Genetic Algorithms, Reinforcement Learning, CNN, Decision Trees), record input variables, output variables, training configuration, and evaluation metrics.

12. **Keep code modular and maintainable.** Separate data acquisition, preprocessing, ontology, modelling, simulation, visualization, and validation into distinct modules.

13. **Do not proceed to the next development stage without verifying the current stage.** Each of the five stages in `docs/implementation_plan.md` has completion criteria; verify before advancing.

14. **Document all deviations from the original proposal.** Any departure from MSc Thesis proposal 6.pdf must be explicitly recorded in `docs/technical_decisions.md` with rationale.

15. **Explain important implementation decisions because this is an academic research project.** Technical choices (e.g., Jena vs RDF4J, Dash vs Streamlit, CesiumJS vs Kepler.gl, resampling method, hydrological equations) must be documented with rationale.

## Source-of-Truth Files

- `MSc Thesis proposal 6.pdf` — authoritative specification (do not modify)
- `docs/requirements_matrix.md` — 44 requirements traceability matrix
- `docs/system_architecture.md` — nine-layer system architecture
- `docs/implementation_plan.md` — five-stage implementation plan
- `docs/data_sources.md` — data source investigation
- `docs/technical_decisions.md` — unresolved technical questions and decisions

## Preserved Requirements (from original PDF)

**Data sources (7):** IMD rainfall, NASA POWER evapotranspiration, NBSS&LUP ICAR soil type/infiltration, Bhuvan NRSC land use/vegetation, SRTM DEM elevation/slope, CGWB groundwater levels, India Water Portal administrative/hydrological units.

**Ontology technologies (5+):** SWEET, GeoSPARQL, SSN/SOSA, AGRIF, WaterML; Protégé; Apache Jena or RDF4J; RDF triples; SPARQL.

**AI techniques (8):** LSTM, GRU, Random Forest, XGBoost, Genetic Algorithms, Reinforcement Learning, CNN over raster layers, Decision Trees.

**Simulation:** check dams, farm ponds, water retention, groundwater recharge impact, seasonal/annual outcomes, CGWB comparison, cross-validation.

**Visualization/decision support:** QGIS/GeoServer, Dash/Streamlit, CesiumJS/Kepler.gl, recharge volume maps, year-wise availability, per-village reports, RDF export.

## Restrictions (Prompt 1 phase)

- Do not build AI models yet.
- Do not download large datasets.
- Do not create fabricated sample datasets.
- Do not build the dashboard yet.
- Do not implement the ontology yet.
- Do not install large dependency collections unnecessarily.
- Do not modify the original PDF.
- Do not delete existing files.
