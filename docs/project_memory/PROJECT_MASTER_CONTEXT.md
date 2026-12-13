# Project Master Context

**Project Title:** AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India

**Authoritative Specification:** MSc Thesis proposal 6.pdf (original research proposal PDF — must not be modified)

## Project Objectives

Simulate sustainable water harvesting practices in dryland areas of India using AI, open datasets, and ontologies. Evaluate impact of water harvesting structures (check dams, farm ponds) on water retention and groundwater recharge.

## Five-Stage Development Architecture

| Stage | Objective | Status |
|-------|-----------|--------|
| STAGE 1 | Data acquisition and preprocessing | In progress |
| STAGE 2 | Ontology and knowledge representation | Not started |
| STAGE 3 | AI modelling and water-harvesting simulation | Not started |
| STAGE 4 | Visualization, deployment and decision support | Not started |
| STAGE 5 | Validation, testing and final delivery | Not started |

Nine-layer system architecture (see docs/system_architecture.md):
1. Data Acquisition Layer
2. Geospatial Preprocessing Layer
3. Data Storage and Management Layer
4. Ontology and Knowledge Representation Layer
5. AI/ML Modelling Layer
6. Hydrological Simulation Layer
7. SPARQL Reasoning Layer
8. Visualization and Dashboard Layer
9. Validation and Reporting Layer

## Original Datasets (7 sources)

| ID | Source | Data Type | Format | Status |
|----|--------|-----------|--------|--------|
| DATA-001 | IMD (India Meteorological Dept) | Rainfall | .grd binary, CSV | Partially verified (imdlib 0.4.0) |
| DATA-002 | NASA POWER | ET + meteorology | JSON, CSV via API | Partially verified (public REST API) |
| DATA-003 | NBSS&LUP (ICAR) | Soil type & infiltration | Shapefile, GeoPackage, GeoParquet | Partially verified |
| DATA-004 | Bhuvan NRSC | Land use & vegetation | GeoTIFF, Shapefile | Partially verified (WMS API) |
| DATA-005 | SRTM DEM | Elevation & slope | GeoTIFF | Partially verified (M2M API) |
| DATA-006 | CGWB | Groundwater levels | CSV | Partially verified (NWIC portal) |
| DATA-007 | India Water Portal | Admin & hydrological units | Shapefile, GeoJSON, KML | Partially verified (NWIC portal) |

## Required Ontology Technologies (5+)

- SWEET — water cycles & climate terminology
- GeoSPARQL — spatial reasoning / geospatial semantics
- SSN/SOSA — sensor data (groundwater sensors, rainfall stations)
- AGRIF — agricultural ontology (soil, crops, land suitability)
- WaterML — hydrological modelling time-series water data
- Protégé — ontology authoring (DrylandHarvesting.owl)
- Apache Jena OR RDF4J — RDF triple store + SPARQL endpoint

## Required AI Algorithms (8)

| Category | Algorithms |
|----------|-----------|
| Water-yield prediction | LSTM, GRU |
| Runoff & recharge modelling | Random Forest, XGBoost |
| Optimal structure siting | Genetic Algorithms, Reinforcement Learning |
| Suitability classification | CNN (raster layers), Decision Trees |

## Hydrological Simulation Requirements

- Simulate check dams
- Simulate farm ponds
- Predict water retention
- Predict groundwater recharge impact
- Evaluate seasonal and annual outcomes
- Compare predictions with CGWB observations
- Cross-validation across dryland regions

## Visualization Requirements

- QGIS / GeoServer for spatial outputs
- Dash OR Streamlit for interactive dashboards
- CesiumJS OR Kepler.gl for 3D watershed visualizations
- Recharge volume maps
- Year-wise water availability under climate scenarios
- Structure recommendation reports per village/watershed
- RDF export

## Validation Requirements

- Compare predicted water levels with CGWB observations
- Cross-validation across dryland regions where data permits

## Scientific and Coding Restrictions

1. Original research proposal is the authoritative specification
2. Never silently remove or replace an original requirement
3. Never fabricate datasets, measurements, model results, or scientific references
4. Never substitute synthetic observations for genuine measurements
5. Document all assumptions and scientific constants
6. Include units for all physical variables
7. Record the CRS for all spatial outputs
8. Keep raw data unchanged; separate raw/processed/generated datasets
9. Implement automated tests for calculations and data processing
10. Document every model's inputs, outputs, and evaluation metrics
11. Do not proceed to next stage without verifying current stage
12. Document all deviations from the original proposal
13. Explain important implementation decisions (academic research project)

## Source-of-Truth Files

- MSc Thesis proposal 6.pdf — authoritative specification
- docs/requirements_matrix.md — 51 requirements traceability matrix
- docs/system_architecture.md — nine-layer system architecture
- docs/implementation_plan.md — five-stage implementation plan
- docs/data_sources.md — data source investigation
- docs/technical_decisions.md — unresolved technical questions
- docs/project_memory/ — project memory system (this directory)
- .github/copilot-instructions.md — permanent development rules
