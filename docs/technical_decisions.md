# Technical Decisions Documentation

**Source document:** MSc Thesis proposal 6.pdf (3 pages)

This document records unresolved technical questions that must be resolved before implementation proceeds. No irreversible technical decisions are made without sufficient information.

---

## TD-001 — Which watershed should be selected?

**Why it matters:** All downstream preprocessing, simulation, and validation depend on a specific watershed boundary and its associated data. The proposal does not name a specific watershed or dryland region in India.

**Evidence needed:**
- A specific watershed or set of dryland districts in India with data coverage across all six sources.
- Confirmation that rainfall (IMD), ET (NASA POWER), soil (NBSS&LUP), land use (Bhuvan NRSC), elevation (SRTM), groundwater (CGWB), and administrative units (India Water Portal) all cover the chosen area.
- Watershed boundary polygon from India Water Portal or derived from SRTM.

**Decision criteria:** Select a watershed where the maximum number of original sources have concurrent, overlapping data.

**Status:** PENDING USER DECISION

**Options:**

**Option A — Use India Water Portal village boundaries as proxy**
- India Water Portal file `hp_village_boundary_geojson.zip` contains village boundary data (administrative, NOT watershed boundaries)
- Already downloaded and verified
- Pro: No additional download required; immediate availability
- Con: Village boundaries do not follow hydrological divides
- Use only for initial code testing and demonstration; NOT suitable for scientific results

**Option B — Delineate watershed from SRTM DEM**
- Download SRTM DEM from NASA Earthdata
- Delineate watershed using GIS tools (QGIS or Python: rasterio, scipy, scikit-image)
- Pro: Hydrologically correct boundaries; suitable for scientific results
- Con: Requires SRTM download; requires GIS software; requires pour point selection

**Option C — Use published watershed boundaries**
- Search India Water Portal, India-WRIS, or other government sources
- Pro: Hydrologically correct if available; no delineation work required
- Con: May not be available for the study area; may require additional download

**Recommended approach:** Use Option A for code testing only; use Option B for any scientific analysis once SRTM DEM is downloaded.

**User action required:** Select study area and watershed delineation approach. See docs/training/watershed_plan.md for SRTM download instructions.

---

## TD-002 — Which years of rainfall data are available?

**Why it matters:** LSTM/GRU water-yield prediction requires multi-year time series. The proposal does not specify a temporal range.

**Evidence needed:**
- IMD rainfall data availability period (start and end years).
- NASA POWER ET data availability period.
- CGWB groundwater observation period.
- The overlapping temporal window common to all sources.

**Decision criteria:** Select the longest overlapping period with data from all sources; document any gaps.

**Status:** UNRESOLVED

---

## TD-003 — Which groundwater observations can be obtained?

**Why it matters:** CGWB observations are the validation ground truth for predicted water levels (VALID-001). If CGWB data is inaccessible or sparse, validation cannot proceed as specified.

**Evidence needed:**
- CGWB groundwater level data access method and availability.
- Number and location of observation wells in the chosen watershed/dryland region.
- Temporal frequency of observations.
- Format (CSV per proposal) and any access restrictions.

**Decision criteria:** Confirm sufficient CGWB observation points exist within the selected watershed for meaningful validation.

**Status:** UNRESOLVED

---

## TD-004 — What spatial resolutions can be consistently supported?

**Why it matters:** All rasters must share a common extent, resolution, and CRS (PREP-001, PREP-007). Mixing resolutions (e.g., SRTM 30 m vs NASA POWER ~0.5°) requires resampling decisions that affect hydrological accuracy.

**Evidence needed:**
- Native resolution of each raster source (SRTM DEM, Bhuvan NRSC land use, NASA POWER ET).
- Resampling method to be used (e.g., nearest-neighbor for categorical, bilinear for continuous).
- Target common resolution chosen for the analysis grid.

**Decision criteria:** Choose a resolution that preserves hydrological meaning while being computable across the watershed extent.

**Status:** UNRESOLVED

---

## TD-005 — Which AGRIF vocabulary or ontology is intended?

**Why it matters:** The proposal lists "AGRIF — Agricultural ontology — Soil, crops, land suitability" but AGRIF is not a single, well-known standard ontology like SWEET or GeoSPARQL. The specific AGRIF resource must be identified.

**Evidence needed:**
- The exact AGRIF ontology file, namespace, and version intended by the proposal author.
- Whether AGRIF refers to a specific published ontology or a domain vocabulary to be constructed.
- Its classes and properties for soil, crops, and land suitability.

**Decision criteria:** Identify a concrete AGRIF resource that can be imported into DrylandHarvesting.owl in Protégé.

**Status:** UNRESOLVED

---

## TD-006 — Which WaterML version or implementation is appropriate?

**Why it matters:** WaterML is listed for "Hydrological modelling — Time-series water data." WaterML has multiple versions (WaterML 1.0, WaterML 2.0) and encodings (XML). The proposal does not specify.

**Evidence needed:**
- WaterML version (1.0 or 2.0) appropriate for rainfall, ET, and groundwater time series.
- Whether WaterML is used purely as a data-exchange format or also as an ontology vocabulary.
- Tooling available for reading/writing WaterML in Python/Java.

**Decision criteria:** Select a WaterML version with available tooling and document its role distinctly from ontology technologies (per requirement to distinguish WaterML's data-exchange role from ontology technologies).

**Status:** UNRESOLVED

---

## TD-007 — Which Java/RDF technology should be selected: Apache Jena or RDF4J?

**Why it matters:** The proposal permits "Apache Jena or RDF4J" for storing and querying RDF triples. A choice affects the SPARQL endpoint, Java dependencies, and integration with the Python stack.

**Evidence needed:**
- Comparison of Jena vs RDF4J for: ease of SPARQL endpoint deployment, Python interoperability, licensing, community support, and reasoner capabilities.
- Whether one is preferred for the ontology reasoning workload described (rule-based SPARQL reasoning).

**Decision criteria:** Select one triple store; document rationale. Both must not be included unless justified.

**Status:** RESOLVED — rdflib used for RDF storage and SPARQL 1.1 queries (Python-native, no Java dependency); Jena/RDF4J not needed.

---

## TD-008 — What model architectures and training configurations are required?

**Why it matters:** The proposal names techniques but not architectures, hyperparameters, or training configurations. Each of the eight techniques needs concrete specification.

**Evidence needed per technique:**
- LSTM: layers, units, sequence length, loss function, optimizer, epochs.
- GRU: layers, units, sequence length, loss function, optimizer, epochs.
- Random Forest (runoff): n_estimators, max_depth, features.
- XGBoost (runoff): learning_rate, n_estimators, max_depth.
- Random Forest (recharge): same hyperparameters.
- XGBoost (recharge): same hyperparameters.
- Genetic Algorithms: population size, generations, crossover/mutation rates, fitness function.
- Reinforcement Learning: state space, action space, reward function, algorithm (e.g., Q-learning, DQN).
- CNN (raster suitability): architecture, input raster stack, output classes.
- Decision Trees: max_depth, criterion, splitter.

**Decision criteria:** Document architecture and training configuration for each technique before implementation.

**Status:** PARTIALLY RESOLVED — Model architecture specifications exist in `src/models/ai_architecture.py` (AI-001 to AI-010 with ModelSpecification dataclass and query functions), but all hyperparameters remain unresolved (None).

---

## TD-009 — What hydrological equations and structure parameters need authoritative references?

**Why it matters:** The simulation must predict runoff (Rainfall − Evapotranspiration), water retention, and groundwater recharge impact. The proposal does not specify equations or structure parameters (check dam dimensions, farm pond capacity, seepage rates, etc.).

**Evidence needed:**
- Runoff equation (e.g., SCS-CN, rational method) with reference.
- Water retention equation for check dams and farm ponds with reference.
- Groundwater recharge equation with reference.
- Structure parameters: check dam height/width/spillway, farm pond volume, seepage/evaporation losses.
- All equations must cite authoritative hydrological references; no fabricated constants.

**Decision criteria:** Select peer-reviewed hydrological equations and document all parameters with units and sources.

**Status:** UNRESOLVED

---

## TD-010 — What validation data will be available?

**Why it matters:** VALID-001 requires comparing predicted water levels with CGWB observations; VALID-002 requires cross-validation across dryland regions. The validation design depends on data availability.

**Evidence needed:**
- CGWB observation wells in the selected watershed (count, location, temporal coverage).
- Additional dryland regions with sufficient data for cross-validation.
- Whether independent validation datasets exist separate from training data.

**Decision criteria:** Confirm validation data sufficiency before finalizing simulation and model designs.

**Status:** UNRESOLVED

---

## TD-011 — Dashboard technology: Dash or Streamlit?

**Why it matters:** The proposal permits "Dash or Streamlit" for interactive dashboards. A choice affects the Python frontend stack and deployment.

**Evidence needed:**
- Comparison of Dash vs Streamlit for: ease of development, interactivity requirements, deployment complexity, and integration with GeoServer WMS/WMTS layers.

**Decision criteria:** Select one; document rationale.

**Status:** RESOLVED — Streamlit selected. Pure Python, simpler learning curve, no JavaScript required, integrates well with existing matplotlib/geopandas/rasterio stack, and pydeck (installed as streamlit dependency) supports basic geospatial rendering.

---

## TD-012 — 3D visualization: CesiumJS or Kepler.gl?

**Why it matters:** The proposal permits "CesiumJS / Kepler.gl" for 3D watershed visualizations. A choice affects the JavaScript frontend and terrain data requirements.

**Evidence needed:**
- Comparison of CesiumJS vs Kepler.gl for: 3D terrain rendering, watershed visualization, ease of integration with Python dashboard, and data format requirements.

**Decision criteria:** Select one; document rationale.

**Status:** UNRESOLVED

---

## Summary of Unresolved Technical Questions

| ID | Question | Why It Matters | Status |
|----|----------|----------------|--------|
| TD-001 | Which watershed to select? | Defines scope of all spatial analysis | UNRESOLVED |
| TD-002 | Which years of rainfall data? | Determines temporal scope for LSTM/GRU | UNRESOLVED |
| TD-003 | Which groundwater observations? | Validation ground truth | UNRESOLVED |
| TD-004 | What spatial resolutions? | Determines resampling and alignment | UNRESOLVED |
| TD-005 | Which AGRIF ontology? | Required for ontology import | UNRESOLVED |
| TD-006 | Which WaterML version? | Required for time-series encoding | UNRESOLVED |
| TD-007 | Jena or RDF4J? | Triple store selection | RESOLVED — rdflib |
| TD-008 | Model architectures/configs? | Required for all eight AI techniques | PARTIALLY RESOLVED — architecture specified, hyperparameters unresolved |
| TD-009 | Hydrological equations/parameters? | Required for simulation fidelity | UNRESOLVED |
| TD-010 | What validation data? | Required for VALID-001, VALID-002 | UNRESOLVED |
| TD-011 | Dash or Streamlit? | Dashboard technology | RESOLVED — Streamlit |
| TD-012 | CesiumJS or Kepler.gl? | 3D visualization technology | UNRESOLVED |

**Total unresolved technical questions: 9** (TD-007 resolved, TD-008 partially resolved, TD-011 resolved)

No irreversible decisions have been made. All require evidence gathering before STAGE 2 or STAGE 3 implementation begins.