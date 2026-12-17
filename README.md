# Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India

**Project:** AI-Based Sustainable Water Harvesting Simulation  
**Branch:** `dashboard-real-data`  
**Status:** Active development — infrastructure complete, synthetic-data testing complete, real-data training not yet performed

---

## Overview

The Dryland AI project simulates sustainable water harvesting practices in dryland areas of India using AI, open datasets, and ontologies. The system simulates and evaluates the impact of water harvesting structures (check dams, farm ponds, contour trenches, percolation tanks) to optimize water availability and sustainability in dryland regions.

**This is a research implementation.** All AI models have been implemented as code structures but have **not** been trained on real observational data. All model training and inference has been verified only on synthetic test fixtures. No accuracy claims are made for real-world performance.

---

## What Is Implemented

| Component | Status | Notes |
|-----------|--------|-------|
| Data acquisition clients | Implemented | IMD rainfall, NASA POWER, Bhuvan NRSC land use, CGWB groundwater, India Water Portal boundaries |
| Data preprocessing | Implemented | Common pipeline for CRS, normalization, alignment |
| Ontology (DrylandHarvesting.owl) | Implemented | 51 classes, 60 object properties, 26 datatype properties |
| Knowledge graph (RDF/SPARQL) | Implemented | rdflib-based graph with SPARQL queries |
| AI models (8 types) | Implemented as code | LSTM, GRU, Random Forest (runoff/recharge), XGBoost (runoff/recharge), Genetic Algorithm, Reinforcement Learning, CNN, Decision Tree — all trained only on synthetic fixtures |
| Hydrological simulation | Implemented | SCS-CN runoff, check dams, farm ponds, water balance closure |
| Optimisation | Implemented | Genetic Algorithm, Reinforcement Learning for structure siting |
| Dashboard (Streamlit) | Implemented | 12 pages, loads without errors |
| Report generation | Implemented | CSV, GeoJSON, GeoTIFF, RDF export |
| Deployment (Docker) | Dockerfile present | Not tested in CI |

## What Is NOT Implemented

| Component | Status | Reason |
|-----------|--------|--------|
| SRTM elevation data | Not downloaded | Requires USGS EarthExplorer registration |
| NBSS&LUP soil data | Not downloaded | Requires Bhoomi Geoportal registration |
| Preprocessing pipeline (Stage 2) | Blocked | Cannot run without SRTM and NBSS&LUP data |
| Spatial data split for AI models | Not implemented | Requires watershed boundary data |
| GIS module (`src/gis/`) | Stub | Only `__init__.py` exists |
| Reasoning module (`src/reasoning/`) | Stub | Only `__init__.py` exists |
| QGIS / GeoServer integration | Not started | Requires GIS server setup |
| 3D visualization (CesiumJS/Kepler.gl) | Not started | Requires front-end development |
| Field validation against CGWB observations | Not performed | CGWB data exists but has not been used for validation |

---

## Quick Start

### Prerequisites

- Python 3.11 (see `.python-version`)
- pip or conda

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd Dryland-Water-Harvesting

# Create virtual environment
python3.11 -m venv .venv
source .venv/bin/activate

# Install core dependencies
pip install -r requirements.txt

# Optional: install heavyweight dependencies (TensorFlow, XGBoost, Streamlit)
pip install -r requirements-optional.txt
```

### Environment Variables

```bash
cp .env.example .env
# Edit .env with any API credentials (optional for local synthetic-data testing)
```

### Run the Dashboard

```bash
python -m streamlit run src/dashboard/app.py
```

The dashboard will be available at `http://localhost:8501`.

### Run the Test Suite

```bash
python -m pytest tests/ -q
```

Expected result: approximately 1380 tests passed, 1 skipped (Docker not installed), 1 expected failure (end-to-end chain requires genuine data).

---

## Data Sources

Seven data sources are defined in the project requirements. As of this release:

| Source | Data Type | Status | Local File |
|--------|-----------|--------|------------|
| IMD | Rainfall (mm/day) | Verified, downloaded | `data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc` |
| NASA POWER | Evapotranspiration, temperature | Verified, downloaded | `data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json` |
| Bhuvan NRSC | Land use/land cover | Verified, downloaded | `data/raw/bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif` |
| CGWB | Groundwater levels | Verified, downloaded | `data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv` |
| India Water Portal | Administrative boundaries | Verified, downloaded | `data/raw/india_water_portal/hp_village_boundary_geojson.zip` |
| SRTM DEM | Elevation, slope, aspect | Not downloaded | Requires USGS EarthExplorer registration |
| NBSS&LUP | Soil type, depth, drainage | Not downloaded | Requires Bhoomi Geoportal registration |

See `docs/DATA_DICTIONARY.md` for complete data source documentation.

---

## AI Models Implemented

All eight AI techniques from the requirements matrix are implemented as code structures. **None have been trained on real observational data.** All have been verified to build, train on synthetic fixtures, produce finite predictions, and save/load identically with a fixed seed.

| ID | Model | Task | Framework | Status |
|----|-------|------|-----------|--------|
| AI-001 | LSTM | Water-yield prediction | TensorFlow | Synthetic only |
| AI-002 | GRU | Water-yield prediction | TensorFlow | Synthetic only |
| AI-003 | Random Forest | Runoff modelling | scikit-learn | Synthetic only |
| AI-004 | XGBoost | Runoff modelling | XGBoost | Synthetic only |
| AI-005 | Random Forest | Recharge modelling | scikit-learn | Synthetic only |
| AI-006 | XGBoost | Recharge modelling | XGBoost | Synthetic only |
| AI-007 | Genetic Algorithm | Structure siting | Custom (numpy) | Synthetic only |
| AI-008 | Reinforcement Learning | Structure siting | Custom (numpy) | Synthetic only |
| AI-009 | CNN | Suitability classification | TensorFlow | Synthetic only |
| AI-010 | Decision Tree | Suitability classification | scikit-learn | Synthetic only |

No accuracy metrics are reported because no model has been evaluated on real observational data.

---

## Hydrological Simulation

The simulation engine implements:

- **SCS-CN runoff method** (USDA NRCS TR-55, 1986) — converts rainfall to runoff using Curve Number
- **Check dam storage** — storage capacity, trap efficiency, evaporation and seepage losses
- **Farm pond storage** — storage capacity with trap efficiency
- **Contour trench** — infiltration-based storage
- **Percolation tank** — storage with seepage losses
- **Water-balance closure** — P = runoff + ET + ΔS + infiltration, validated within tolerance
- **Soil-water bucket model** — soil moisture, percolation, recharge

All hydrological parameters are documented with their source (hand-worked analytical, documented table, or assumed). No fabricated parameter values are used.

---

## Ontology

The project ontology (`ontology/DrylandHarvesting.owl`) defines:
- **Classes:** Catchment, CheckDam, FarmPond, ContourTrench, PercolationTank, RunoffVolume, RechargeRate, CatchmentArea, SoilGroup, LandUseCategory, and more (51 classes total)
- **Object properties:** hasFeatureOfInterest, observes, isObservedBy, madeBySensor, hasResult, isResultOf, hasResultTime, isMadeBySensor, hasUnit, etc.
- **Datatype properties:** hasValue, hasUnit, hasTimestamp, etc.

The ontology imports SWEET, GeoSPARQL, SSN/SOSA, AGRIF, and WaterML vocabularies.

**Note:** The terms `sosa:hasResultTime`, `sosa:isMadeBySensor`, and `sosa:hasUnit` are used in the codebase but are not defined in the SOSA vocabulary. This is a documented known issue awaiting a unit-modelling decision.

---

## Repository Structure

```
Dryland-Water-Harvesting/
├── MSc Thesis proposal 6.pdf   # Authoritative specification
├── .python-version             # Python 3.11
├── environment.yml             # Conda environment specification
├── requirements.txt            # Core Python dependencies
├── requirements-optional.txt   # Optional heavyweight dependencies
├── .env.example                # Environment variables template
├── .gitignore                  # Git ignore rules
├── configs/
│   ├── settings.yaml           # Project settings, CRS, logging
│   ├── data_sources.yaml       # Data source parameters
│   └── model_config.yaml       # AI model configurations
├── docs/
│   ├── requirements_matrix.md  # 51-requirement traceability matrix
│   ├── system_architecture.md  # Nine-layer system architecture
│   ├── implementation_plan.md  # Five-stage implementation plan
│   ├── data_sources.md         # Data source investigation
│   ├── technical_decisions.md  # Unresolved technical decisions
│   ├── USER_GUIDE.md           # User documentation (this document's companion)
│   ├── DEVELOPER_GUIDE.md      # Developer contribution guide
│   ├── DATA_DICTIONARY.md      # Data source dictionary
│   ├── METHODOLOGY.md          # AI, simulation, optimisation methodology
│   └── STATUS_FOR_USER.md      # Plain-language status summary
├── data/
│   ├── raw/                    # Raw downloaded data (NEVER modified)
│   ├── processed/              # Preprocessed rasters and CSVs
│   └── generated/              # Simulation outputs, model predictions
├── notebooks/                  # Jupyter notebooks
├── src/
│   ├── data_acquisition/       # Data download/staging from 7 sources
│   ├── preprocessing/          # CRS, normalization, alignment
│   ├── gis/                    # Stub (GIS functions not implemented)
│   ├── ontology/               # Ontology, knowledge graph, SPARQL
│   ├── models/                 # AI model implementations (8 types)
│   ├── simulation/             # Water balance, structures, simulation engine
│   ├── reasoning/              # Stub (no rule-based reasoning implemented)
│   ├── visualization/          # Static map visualization (matplotlib)
│   ├── utils/                  # Logging, config, provenance, metadata
│   ├── dashboard/              # Streamlit dashboard (12 pages)
│   └── training/               # Training infrastructure (not yet used for real data)
├── ontology/                   # DrylandHarvesting.owl
├── app/                        # Streamlit dashboard entry point
├── tests/                      # pytest test suite (~1380 tests)
├── logs/                       # Rotating log files
├── reports/                    # Validation and test reports
└── .github/
    └── copilot-instructions.md # Development rules
```

## Running Tests

```bash
cd "/Users/deveshgautam/Desktop/Dryland AI"
source .venv/bin/activate
python -m pytest tests/ -q
```

Expected: approximately 1380 tests passed, 1 skipped (Docker not installed), 1 expected failure (end-to-end chain requires real data).

## Known Limitations

- **No AI model has been trained on real observational data.** All models have been verified to build, train on synthetic fixtures, produce finite predictions, and save/load with a fixed seed — but none have been evaluated against real observations.
- **SRTM DEM and NBSS&LUP soil data are not downloaded.** These are required for the preprocessing pipeline (Stage 2) and for spatial analysis.
- **QGIS, GeoServer, CesiumJS/Kepler.gl** are not integrated — only Streamlit dashboard and static matplotlib maps are available.
- **The `src/gis/` and `src/reasoning/` modules are stubs** — only `__init__.py` exists.
- **No field validation** against CGWB observations has been performed, even though CGWB data exists locally.

---

## Contributing

See `.github/copilot-instructions.md` for development rules, including:
1. The original research proposal is the authoritative specification
2. Never fabricate datasets, measurements, or model results
3. Never substitute synthetic observations for genuine measurements
4. Record the CRS for all spatial outputs
5. Keep raw data unchanged; separate raw/processed/generated datasets
6. Implement automated tests for calculations and data processing
7. Document every model's inputs, outputs, and evaluation metrics