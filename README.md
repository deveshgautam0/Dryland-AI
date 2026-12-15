# AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India

MSc research project implementing the complete methodology from **MSc Thesis proposal 6.pdf**.

## Research Objective

To simulate sustainable water harvesting practices in dryland areas of India using AI, open datasets, and ontologies. The project simulates and evaluates the impact of water harvesting structures (check dams, contour trenches, percolation tanks) to optimize water availability and sustainability in dryland regions.

**Key simulation outputs:**
- Water retention efficiency
- Groundwater recharge impact
- Suitability maps for harvesting structures
- Long-term sustainability predictions

## Authoritative Specification

The original research proposal (`MSc Thesis proposal 6.pdf`) is the authoritative specification. No requirement may be silently removed, replaced, or simplified. See `docs/requirements_matrix.md` for the complete requirements traceability matrix (51 requirements).

## Project Architecture

The system follows a nine-layer architecture (see `docs/system_architecture.md`):

1. Data Acquisition Layer
2. Geospatial Preprocessing Layer
3. Data Storage and Management Layer
4. Ontology and Knowledge Representation Layer
5. AI/ML Modelling Layer
6. Hydrological Simulation Layer
7. SPARQL Reasoning Layer
8. Visualization and Dashboard Layer
9. Validation and Reporting Layer

**Data flow:** Open Data → Preprocessing → Ontology Modeling → ML Simulation → SPARQL Reasoning → Output Maps & Reports → Stakeholder Decision Support

## Directory Structure

```
Dryland-Water-Harvesting/
├── MSc Thesis proposal 6.pdf      # Authoritative specification (do not modify)
├── .python-version                # Python 3.11
├── environment.yml                # Conda environment specification
├── requirements.txt               # Core Python dependencies
├── requirements-optional.txt      # Optional heavyweight dependencies
├── .env.example                   # Environment variables template (copy to .env)
├── .gitignore                     # Git ignore rules
├── configs/
│   ├── settings.yaml              # Project settings, CRS, logging
│   ├── data_sources.yaml          # Six original data source parameters
│   └── model_config.yaml          # Eight AI technique configurations
├── docs/
│   ├── requirements_matrix.md     # 51-requirement traceability matrix
│   ├── system_architecture.md     # Nine-layer system architecture
│   ├── implementation_plan.md     # Five-stage implementation plan
│   ├── data_sources.md            # Data source investigation
│   └── technical_decisions.md     # 12 unresolved technical questions
├── data/
│   ├── raw/                       # Unchanged raw downloads (never modified)
│   ├── processed/                 # Preprocessed rasters and CSVs
│   └── outputs/                   # Simulation outputs and model predictions
├── notebooks/                     # Jupyter notebooks
├── src/
│   ├── data_acquisition/          # Data download/staging from 6 sources
│   ├── preprocessing/             # Reproject, normalize, interpolate, align
│   ├── gis/                       # Slope, aspect, watershed boundary generation
│   ├── ontology/                  # DrylandHarvesting.owl, RDF, SPARQL
│   ├── models/                    # LSTM, GRU, RF, XGBoost, GA, RL, CNN, DT
│   ├── simulation/                # Check dam, farm pond simulation
│   ├── reasoning/                 # SPARQL rule-based reasoning
│   ├── visualization/             # QGIS/GeoServer, Dash/Streamlit, CesiumJS/Kepler.gl
│   └── utils/                     # logging_config, path_manager, config_loader, metadata
├── ontology/                      # DrylandHarvesting.owl and vocabulary files
├── app/                           # Streamlit/Dash dashboard
├── tests/                         # pytest test suite
├── logs/                          # Rotating log files
├── reports/                       # Validation and recommendation reports
└── .github/
    └── copilot-instructions.md    # Permanent development rules
```

## Software Prerequisites

- Python 3.11 (see `.python-version`)
- pip or conda
- Java 11+ (only if using Apache Jena or RDF4J for the ontology triple store — see TD-007)

## Environment Setup

### Using conda (recommended)

```bash
conda env create -f environment.yml
conda activate dryland-water-harvesting
```

### Using pip

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Optional heavyweight dependencies (install only as needed):

```bash
pip install -r requirements-optional.txt
```

### Environment variables

```bash
cp .env.example .env
# Edit .env with your API keys and credentials (never commit .env)
```

## Development Stages

The implementation is divided into five stages (see `docs/implementation_plan.md`):

| Stage | Objective |
|-------|-----------|
| STAGE 1 | Data acquisition and preprocessing |
| STAGE 2 | Ontology and knowledge representation |
| STAGE 3 | AI modelling and water-harvesting simulation |
| STAGE 4 | Visualization, deployment and decision support |
| STAGE 5 | Validation, testing and final delivery |

No stage should begin until the previous stage's completion criteria are met.

## Unresolved Technical Questions

See `docs/technical_decisions.md` for 12 unresolved technical questions, including:
- Watershed selection (TD-001)
- Rainfall data years (TD-002)
- CGWB groundwater observations (TD-003)
- Spatial resolutions (TD-004)
- AGRIF ontology selection (TD-005)
- WaterML version (TD-006)
- Jena vs RDF4J (TD-007)
- Model architectures and hyperparameters (TD-008)
- Hydrological equations (TD-009)
- Validation data availability (TD-010)
- Dashboard technology (TD-011)
- 3D visualization technology (TD-012)

## Development Rules

See `.github/copilot-instructions.md` for 15 permanent development rules, including:
1. The original research proposal is the authoritative specification
2. Never fabricate datasets, measurements, or model results
3. Never substitute synthetic observations for genuine measurements
4. Record the CRS for all spatial outputs
5. Keep raw data unchanged; separate raw/processed/generated datasets
6. Implement automated tests for calculations and data processing
7. Document every model's inputs, outputs, and evaluation metrics

## Running Tests

```bash
pytest tests/
```

## Data Sources

Six original sources from the proposal (all access methods unverified — see `docs/data_sources.md`):

1. **IMD** — Rainfall (CSV)
2. **NASA POWER** — Evapotranspiration (CSV, GeoTIFF)
3. **NBSS&LUP (ICAR)** — Soil type & infiltration (Shapefile)
4. **Bhuvan NRSC** — Land use & vegetation (GeoTIFF)
5. **SRTM DEM** — Elevation & slope (GeoTIFF)
6. **CGWB** — Groundwater levels (CSV)
7. **India Water Portal** — Administrative & hydrological units (Shapefile, GeoJSON)

## License

Research project. All data must come from the original sources listed above. No synthetic data substitution.

## Deployment

The project can be run locally with Python or containerized with Docker.

### Quick Start (Local)

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd Dryland-Water-Harvesting
   ```

2. **Create a virtual environment**:
   ```bash
   python3.11 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   # Optional: install optional heavyweight dependencies (TensorFlow, XGBoost, Streamlit if not in core)
   pip install -r requirements-optional.txt
   ```

4. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys and credentials (never commit .env)
   ```

5. **Run the dashboard**:
   ```bash
   ./scripts/start.sh dashboard
   ```
   The dashboard will be available at `http://localhost:8501`.

### Docker Deployment

Build and run the containerized application:

```bash
# Build the image
docker build -t dryland-water-harvesting .

# Run with environment variables
docker run -p 8501:8501 --env-file .env dryland-water-harvesting

# Or use Docker Compose
docker compose up -d
```

The dashboard will be available at `http://localhost:8501`.

### Data Sources

Six original sources from the proposal (all access methods unverified — see `docs/data_sources.md`):

1. **IMD** — Rainfall (CSV)
2. **NASA POWER** — Evapotranspiration (CSV, GeoTIFF)
3. **NBSS&LUP (ICAR)** — Soil type & infiltration (Shapefile)
4. **Bhuvan NRSC** — Land use & vegetation (GeoTIFF)
5. **SRTM DEM** — Elevation & slope (GeoTIFF)
6. **CGWB** — Groundwater levels (CSV)
7. **India Water Portal** — Administrative & hydrological units (Shapefile, GeoJSON)

No genuine data is downloaded or included in the repository. Data source access must be configured separately via `.env` with appropriate credentials.

### Development Stages

The implementation is divided into five stages (see `docs/implementation_plan.md`):

| Stage | Objective |
|-------|-----------|
| STAGE 1 | Data acquisition and preprocessing |
| STAGE 2 | Ontology and knowledge representation |
| STAGE 3 | AI modelling and water-harvesting simulation |
| STAGE 4 | Visualization, deployment and decision support |
| STAGE 5 | Validation, testing and final delivery |

No stage should begin until the previous stage's completion criteria are met.

## Development Rules

See `.github/copilot-instructions.md` for 15 permanent development rules, including:
1. The original research proposal is the authoritative specification
2. Never fabricate datasets, measurements, or model results
3. Never substitute synthetic observations for genuine measurements
4. Record the CRS for all spatial outputs
5. Keep raw data unchanged; separate raw/processed/generated datasets
6. Implement automated tests for calculations and data processing
7. Document every model's inputs, outputs, and evaluation metrics

## Running Tests

```bash
pytest tests/
```

## Deployment Status

All 1049 tests pass (1 xfailed: end-to-end chain requires genuine data). The dashboard (Stage 4, VIS-003) is fully implemented with Streamlit. No production deployment has been performed; the application is ready for local or containerized execution.
