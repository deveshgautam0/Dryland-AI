# System Architecture

**Source document:** MSc Thesis proposal 6.pdf (3 pages)

This architecture faithfully implements the methodology described in the original proposal. It is organized into nine layers corresponding to the proposal's methodology sections.

## 1. Architecture Overview

The proposal defines a linear pipeline (Page 3, Summary Flow Diagram):

[Open Data] → [Preprocessing] → [Ontology Modeling] → [ML Simulation] → [SPARQL Reasoning] → [Output Maps & Reports] → [Stakeholder Decision Support]

This document maps each stage to a technical layer.

## 2. Layer Descriptions

### 2.1 Data Acquisition Layer

**Responsibility:** Download and stage raw data from the six original sources.

| Source | Data | Format | Technology |
|--------|------|--------|------------|
| IMD | Rainfall | CSV | Python (requests/urllib) |
| NASA POWER | Evapotranspiration | CSV, GeoTIFF | Python (NASA POWER API) |
| NBSS&LUP (ICAR) | Soil type & infiltration | Shapefile | Python (geopandas, fiona) |
| Bhuvan NRSC | Land use & vegetation | GeoTIFF | Python (rasterio) |
| SRTM DEM | Elevation & slope | GeoTIFF | Python (rasterio) |
| CGWB | Groundwater levels | CSV | Python (pandas) |
| India Water Portal | Administrative & hydrological units | Shapefile, GeoJSON | Python (geopandas) |

**Language:** Python only. No Java or other languages required at this layer.

**Communication:** Files written to `data/raw/`. No inter-process communication; each source is independent.

### 2.2 Geospatial Preprocessing Layer

**Responsibility:** Reproject, normalize, interpolate, derive slope/aspect/watersheds, align spatially and temporally.

**Technologies:** Python (rasterio, geopandas, xarray, scipy, numpy)

Operations:
- Reproject all data to common CRS (WGS84/UTM per proposal Section 2.2)
- Normalize data
- Interpolate missing data
- Generate slope from SRTM DEM
- Generate aspect from SRTM DEM
- Generate watershed boundaries using GIS
- Spatial alignment (common extent, resolution, CRS)
- Temporal alignment (common time axis)

**Output:** Processed datasets in `data/processed/`.

**Communication:** Python in-process pipeline; reads from `data/raw/`, writes to `data/processed/`.

### 2.3 Data Storage and Management Layer

**Responsibility:** Persist raw, processed, and generated datasets separately (per development rule 8-9).

**Structure:**
- `data/raw/` — unchanged raw downloads
- `data/processed/` — preprocessed rasters and CSVs
- `data/generated/` — simulation outputs, model predictions, maps

**Technology:** Local filesystem (Python pathlib). No database required unless validated data volume warrants it.

**Communication:** File-based I/O between layers.

### 2.4 Ontology and Knowledge Representation Layer

**Responsibility:** Build the local ontology, import vocabularies, store RDF triples, enable SPARQL reasoning.

**Technologies:**
- Protégé — ontology authoring (DrylandHarvesting.owl)
- Apache Jena OR RDF4J — RDF triple store and SPARQL endpoint (Java-based)
- SWEET — water cycles & climate terminology
- GeoSPARQL — spatial reasoning / geospatial semantics
- SSN/SOSA — sensor data (groundwater sensors, rainfall stations)
- AGRIF — agricultural ontology (soil, crops, land suitability)
- WaterML — hydrological modelling time-series water data

**Classes (per proposal Page 2):** Catchment, CheckDam, RunoffVolume, RechargeRate

**Languages:** Java (Jena/RDF4J), Python (rdflib for lightweight RDF generation where needed)

**Communication:** Python generation layer writes RDF/Turtle → Java triple store loads → SPARQL endpoint exposed (HTTP) for querying by dashboard layer.

**Note:** Jena and RDF4J are Java technologies. They communicate with the Python stack via HTTP SPARQL endpoint or file-based RDF interchange (Turtle/NTriples).

### 2.5 AI/ML Modelling Layer

**Responsibility:** Train and run the eight original AI techniques across four modelling categories.

**Technologies:** Python (scikit-learn, TensorFlow, XGBoost, PyTorch Geometric per proposal Page 2 tools)

| Category | Techniques | Inputs | Outputs |
|----------|-----------|--------|---------|
| Water-yield prediction | LSTM, GRU | Rainfall, ET, time series | Water yield prediction |
| Runoff & recharge modelling | Random Forest, XGBoost | Soil, slope, rainfall | Runoff, recharge |
| Optimal structure siting | Genetic Algorithms, Reinforcement Learning | Suitability layers, constraints | Siting recommendations |
| Suitability classification | CNN over rasters, Decision Trees | Raster stack / tabular features | Suitability class |

**Language:** Python only.

**Communication:** Reads processed data from `data/processed/`; writes models and predictions to `data/generated/` and to the ontology layer as RDF where applicable.

### 2.6 Hydrological Simulation Layer

**Responsibility:** Simulate check dams and farm ponds; predict water retention and groundwater recharge impact over seasonal and annual timescales.

**Technologies:** Python (custom hydrological simulation code)

Workflow (per proposal Page 2 Section 4.2):
1. Input layer: raster + tabular data for soil, slope, rainfall
2. Preprocessing: feature scaling, interpolation, temporal alignment
3. ML/AI modelling: predict runoff (Rainfall − Evapotranspiration); classify suitable sites
4. Scenario simulation: simulate check dams, farm ponds; predict retention & recharge impact
5. Validation: compare with CGWB observations; cross-validate across dryland regions

**Output:** Simulation results in `data/generated/`.

**Language:** Python only.

### 2.7 SPARQL Reasoning Layer

**Responsibility:** Rule-based reasoning over the hydrological ontology using SPARQL.

**Technologies:** Apache Jena OR RDF4J (SPARQL endpoint), SPARQL queries

Example query (from proposal Page 2):

```sparql
SELECT ?location WHERE {
  ?location rdf:type :CatchmentArea ;
            :hasSlope ?s ;
            :hasSoilType :SandyLoam ;
            :rainfallIntensity ?r .
  FILTER(?s < 15 && ?r > 500)
}
```

**Language:** Java (Jena/RDF4J), SPARQL

**Communication:** HTTP SPARQL endpoint queried by dashboard layer; Python layer can query via HTTP client (requests).

### 2.8 Visualization and Dashboard Layer

**Responsibility:** Display spatial outputs, 3D watershed visualizations, interactive dashboards, generate reports.

**Technologies:**
- QGIS — spatial outputs and simulation results (desktop GIS)
- GeoServer — serve spatial outputs as WMS/WMTS (Java-based)
- Dash OR Streamlit — interactive dashboards (Python)
- CesiumJS OR Kepler.gl — 3D watershed visualizations (JavaScript web)

**Outputs (per proposal Page 3 Section 5.2):**
- Recharge volume maps
- Year-wise water availability under climate scenarios
- Structure recommendation reports per village/watershed

**Languages:** Python (Dash/Streamlit), Java (GeoServer), JavaScript (CesiumJS/Kepler.gl), desktop (QGIS)

**Communication:** GeoServer serves layers via HTTP WMS/WMTS; dashboard queries GeoServer and the SPARQL endpoint; QGIS reads local files or GeoServer layers.

### 2.9 Validation and Reporting Layer

**Responsibility:** Compare predictions with CGWB observations; cross-validate across dryland regions; generate RDF exports and reports.

**Technologies:** Python (scikit-learn metrics, pandas), RDF export (rdflib or Jena/RDF4J)

Validations:
- Predicted water levels vs CGWB observations
- Cross-validation across dryland regions

**Outputs:** Validation metrics, RDF exports, structure recommendation reports.

**Language:** Python primarily; RDF export may use Java triple store.

## 3. Data Flow Between Components

```
Data Acquisition (Python)
       ↓ (raw files)
Geospatial Preprocessing (Python)
       ↓ (processed files)
Data Storage (filesystem: raw/processed/generated)
       ↓
Ontology Layer (Protégé + Jena/RDF4J/Java) ←→ AI/ML Modelling (Python)
       ↓ (RDF triples)
SPARQL Reasoning (Jena/RDF4J SPARQL endpoint)
       ↓
Hydrological Simulation (Python)
       ↓ (results)
Visualization & Dashboard (QGIS/GeoServer/Dash/CesiumJS)
       ↓
Validation & Reporting (Python + RDF export)
```

## 4. Language and Technology Summary

| Layer | Primary Language | Secondary/Other | Notes |
|-------|-----------------|-----------------|-------|
| Data Acquisition | Python | — | |
| Geospatial Preprocessing | Python | — | |
| Data Storage | Python (filesystem) | — | |
| Ontology & Knowledge Representation | Python (RDF gen) | Java (Jena/RDF4J store) | Jena/RDF4J required for triple store |
| AI/ML Modelling | Python | — | scikit-learn, TensorFlow, XGBoost |
| Hydrological Simulation | Python | — | |
| SPARQL Reasoning | Java (Jena/RDF4J) | SPARQL | SPARQL endpoint over HTTP |
| Visualization & Dashboard | Python (Dash/Streamlit) | Java (GeoServer), JS (CesiumJS/Kepler.gl), desktop (QGIS) | |
| Validation & Reporting | Python | Java (RDF export optional) | |

## 5. Cross-Layer Communication Mechanisms

1. **File-based I/O:** Raw → Processed → Generated datasets via local filesystem (`data/raw/`, `data/processed/`, `data/generated/`).
2. **HTTP SPARQL endpoint:** Jena/RDF4J triple store exposes SPARQL over HTTP; queried by Python dashboard and SPARQL reasoning layer.
3. **HTTP WMS/WMTS:** GeoServer serves raster/vector layers; consumed by dashboard and QGIS.
4. **RDF interchange (Turtle/NTriples):** Python generation layer serializes RDF; Java triple store loads it.

## 6. Technologies Not Introduced

No technologies beyond those in the original proposal are introduced. All components map directly to proposal Sections 2–5 and the tools listed on Page 2 (Python scikit-learn/TensorFlow/Xarray, Google Earth Engine, QGIS, PyTorch Geometric) and Page 3 (QGIS/GeoServer, Dash/Streamlit, CesiumJS/Kepler.gl).