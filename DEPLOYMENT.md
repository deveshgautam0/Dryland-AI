# Deployment Guide — Dryland Water Harvesting Simulation

This document provides operational documentation for deploying and running the
AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India.

## Overview

The project is a Python-based hydrological simulation and AI modelling system
with a Streamlit dashboard. It can be deployed:

1. **Locally** — Direct Python execution on a development or production machine
2. **Docker** — Containerized deployment using the provided Dockerfile
3. **Docker Compose** — Multi-service orchestration (currently single service)

No Java triple store (Jena/RDF4J) is required — TD-007 resolved to use rdflib
(Python-native RDF storage and SPARQL 1.1 queries).

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Streamlit Dashboard                        │
│  (Overview, Study Area, Map, Environmental Data,             │
│   Structures, Scenarios, Simulation, AI Predictions,          │
│   Optimisation, Comparison, Export, Reports)                 │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              Simulation Engine (src/simulation/)              │
│  Water-balance, structure simulation, soil-water bucket      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              AI Models (src/models/)                          │
│  Random Forest, XGBoost, Genetic Algorithms,                 │
│  Reinforcement Learning, Decision Trees                      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              Data Acquisition (src/data_acquisition/)         │
│  IMD, NASA POWER, NBSS&LUP, Bhuvan NRSC, SRTM, CGWB,        │
│  India Water Portal                                           │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              Ontology & Knowledge Graph (src/ontology/)       │
│  DrylandHarvesting.owl — OWL 2 DL, GeoSPARQL, SSN/SOSA       │
└─────────────────────────────────────────────────────────────┘
```

## Prerequisites

| Requirement | Minimum Version | Notes |
|-------------|-----------------|-------|
| Python | 3.11+ | Required |
| pip | Latest | For pip installation |
| Docker | 20.10+ | Only for containerized deployment |
| Docker Compose | 2.0+ | Only for docker-compose deployment |
| RAM | 2 GB minimum | 4 GB recommended |
| Disk | 2 GB | Plus space for data downloads |

## Configuration

### Environment Variables

Create a `.env` file in the project root by copying `.env.example`:

```bash
cp .env.example .env
```

Then edit `.env` with your values:

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `STREAMLIT_SERVER_PORT` | No | `8501` | Streamlit server port |
| `STREAMLIT_SERVER_ADDRESS` | No | `0.0.0.0` | Streamlit bind address |
| `PROJECT_ENV` | No | `development` | Application environment |
| `LOG_LEVEL` | No | `DEBUG` | Logging level |
| `IMD_API_KEY` | No | — | IMD data access key |
| `NASA_POWER_API_KEY` | No | — | NASA POWER API key |
| `NBSSLUP_USERNAME` / `NBSSLUP_PASSWORD` | No | — | NBSS&LUP credentials |
| `BHUVAN_API_KEY` / `BHUVAN_USERNAME` / `BHUVAN_PASSWORD` | No | — | Bhuvan NRSC credentials |
| `CGWB_API_KEY` / `CGWB_USERNAME` / `CGWB_PASSWORD` | No | — | CGWB credentials |
| `INDIA_WATER_PORTAL_API_KEY` / `INDIA_WATER_PORTAL_USERNAME` / `INDIA_WATER_PORTAL_PASSWORD` | No | — | India Water Portal credentials |
| `EARTHDATA_USERNAME` / `EARTHDATA_PASSWORD` | No | — | USGS EarthData credentials |
| `USGS_API_KEY` | No | — | USGS API key |

**Important:** Never commit `.env` to version control. It is listed in `.gitignore`.

## Deployment Methods

### Method 1: Local Python Execution (Recommended for Development)

```bash
# 1. Clone the repository
git clone <repository-url>
cd Dryland-Water-Harvesting

# 2. Create and activate virtual environment
python3.11 -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-optional.txt  # Optional: TensorFlow, XGBoost, etc.

# 4. Configure environment
cp .env.example .env
# Edit .env with your API keys and credentials

# 5. Run the dashboard
./scripts/start.sh dashboard

# Or run directly with streamlit:
streamlit run src/dashboard/app.py --server.port 8501 --server.address 0.0.0.0
```

The dashboard will be available at `http://localhost:8501`.

### Method 2: Docker Container

Build and run the container:

```bash
# Build the image
docker build -t dryland-water-harvesting .

# Run with environment variables
docker run -p 8501:8501 --env-file .env dryland-water-harvesting
```

The dashboard will be available at `http://localhost:8501`.

### Method 3: Docker Compose

```bash
# Start all services
docker compose up -d

# View logs
docker compose logs -f dryland-dashboard

# Stop all services
docker compose down
```

## Directory Structure After Deployment

```
Dryland-Water-Harvesting/
├── data/
│   ├── raw/              # Raw downloads (never committed)
│   ├── processed/        # Preprocessed rasters and CSVs
│   └── outputs/          # Simulation outputs and model predictions
├── logs/
│   └── dryland.log       # Rotating application logs
├── reports/
│   └── *.json            # Generated simulation reports
├── configs/
│   ├── settings.yaml
│   ├── data_sources.yaml
│   └── model_config.yaml
├── ontology/
│   └── DrylandHarvesting.owl
├── scripts/
│   └── start.sh          # Startup script
├── src/
│   ├── dashboard/        # Streamlit dashboard
│   ├── simulation/       # Hydrological simulation engine
│   ├── models/           # AI model implementations
│   ├── data_acquisition/ # Data source connectors
│   ├── preprocessing/    # Data preprocessing pipeline
│   ├── ontology/         # Ontology and knowledge graph
│   ├── integration/      # Integration pipeline
│   ├── experiments/      # Experiment runner and recorder
│   ├── reporting/        # Report generator and exporters
│   └── utils/            # Logging, path management, config loader, metadata
├── tests/
│   └── *.py              # Test suite
├── .env                  # Environment variables (create from .env.example)
├── .env.example          # Environment variables template
├── requirements.txt      # Core Python dependencies
├── requirements-optional.txt  # Optional heavyweight dependencies
├── environment.yml       # Conda environment specification
├── Dockerfile            # Container build definition
├── docker-compose.yml    # Container orchestration
└── scripts/start.sh      # Startup script
```

## Health Checks

The Docker container includes a health check that polls the Streamlit health endpoint:

```bash
# Check container health
docker inspect --format='{{.State.Health.Status}}' dryland-dashboard

# Manual health check
curl -f http://localhost:8501/_stcore/health
```

## Troubleshooting

| Issue | Possible Cause | Solution |
|-------|---------------|----------|
| Streamlit fails to start | Missing dependencies | Run `pip install -r requirements.txt` |
| Streamlit port already in use | Another process on port 8501 | Change `STREAMLIT_SERVER_PORT` in `.env` |
| Import errors | Python path not set | Ensure `PYTHONPATH=/app` or run from project root |
| Docker build fails | Missing system dependencies | Ensure Docker has buildkit enabled |
| GeoTIFF/rasterio import fails | Missing libgdal | Install `libgdal-dev` (handled in Dockerfile) |
| Credentials error | Missing or invalid API keys | Check `.env` file and data source credentials |

## Data Source Access

No genuine data is downloaded or included in the repository. All six data sources require separate access:

| Source | Access Method | Authentication |
|--------|--------------|----------------|
| IMD (Rainfall) | imdlib.get_data() / imdlib.open_data() | May require IMD portal registration |
| NASA POWER | REST API | No authentication required |
| NBSS&LUP (ICAR) | Bhoomi Geoportal download | May require portal registration |
| Bhuvan NRSC | WMS GetMap / API | Registration required per National Geospatial Policy 2022 |
| SRTM DEM | USGS EarthExplorer / M2M API | USGS EROS Registration System (ERS) account |
| CGWB | NWIC portal / CGWB website CSV download | May require registration |
| India Water Portal | NWIC portal / OGD Portal | May require registration |

See `docs/data_sources.md` for detailed source investigation.

## Maintenance

### Log Rotation

Log rotation is configured via Python's `RotatingFileHandler`:
- Max file size: 10 MB
- Backup count: 5 files
- Log location: `logs/dryland.log`

### Updating Dependencies

```bash
pip install --upgrade -r requirements.txt
pip install --upgrade -r requirements-optional.txt
```

### Rebuilding Docker Image

```bash
docker build -t dryland-water-harvesting .
docker compose up -d --build dryland-dashboard
```

## Security Considerations

- Never commit `.env` to version control (listed in `.gitignore`)
- API keys and credentials should be provided via environment variables
- The dashboard binds to `0.0.0.0` by default in Docker; restrict to `127.0.0.1` for local-only access if needed
- No secrets are stored in source code or configuration files

## Support

For issues with deployment:
1. Check the troubleshooting section above
2. Review logs: `logs/dryland.log`
3. Check Docker logs: `docker compose logs dryland-dashboard`
4. Verify all dependencies are installed: `pip check`
5. Verify environment configuration: `./scripts/start.sh validate`
