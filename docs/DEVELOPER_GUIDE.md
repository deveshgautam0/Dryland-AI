# Developer Guide — Dryland Water Harvesting Simulation

**Project:** AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India  
**Audience:** Developers, contributors, system maintainers  
**Date:** December 2026

---

## 1. Project Overview

The Dryland AI project simulates sustainable water harvesting practices in dryland areas of India using AI, open datasets, and ontologies. This document provides technical documentation for developers who want to understand, extend, or contribute to the codebase.

**Important:** All AI models have been implemented as code structures but have **not** been trained on real observational data. All model training and inference has been verified only on synthetic test fixtures. No accuracy claims are made for real-world performance.

---

## 2. Repository Structure

```
Dryland-Water-Harvesting/
├── MSc Thesis proposal 6.pdf      # Authoritative specification
├── .python-version                # Python 3.11
├── environment.yml                # Conda environment specification
├── requirements.txt               # Core Python dependencies
├── requirements-optional.txt      # Optional heavyweight dependencies
├── .env.example                   # Environment variables template
├── .gitignore                     # Git ignore rules
├── pytest.ini                     # Pytest configuration
├── scripts/                       # Utility scripts
│   ├── start.sh                   # Dashboard startup script
│   ├── check_setup.py             # Configuration verification
│   ├── update_baselines.py        # Regression baseline update tool
│   ├── audit_tests.py             # Test quality audit
│   ├── mutation_check.py          # Mutation testing
│   └── run_all_tests.sh           # Complete test suite runner
├── configs/
│   ├── settings.yaml              # Project settings, CRS, logging
│   ├── data_sources.yaml          # Data source parameters
│   └── model_config.yaml          # AI model configurations
├── data/
│   ├── raw/                       # Raw downloads (NEVER modify)
│   ├── processed/                 # Preprocessed rasters and CSVs
│   └── generated/                 # Simulation outputs, model predictions
├── docs/
│   ├── requirements_matrix.md     # 51-requirement traceability matrix
│   ├── system_architecture.md     # Nine-layer system architecture
│   ├── implementation_plan.md     # Five-stage implementation plan
│   ├── data_sources.md            # Data source investigation
│   ├── technical_decisions.md     # Unresolved technical decisions
│   ├── DATA_DICTIONARY.md         # Data source dictionary
│   ├── METHODOLOGY.md             # AI, simulation, optimisation methodology
│   ├── USER_GUIDE.md              # User-facing documentation
│   ├── DEVELOPER_GUIDE.md         # This document
│   └── STATUS_FOR_USER.md         # Plain-language status summary
├── src/
│   ├── data_acquisition/          # Data download/staging from 7 sources
│   ├── preprocessing/             # CRS, normalization, alignment
│   ├── gis/                       # Stub (GIS functions not implemented)
│   ├── ontology/                  # Ontology, knowledge graph, SPARQL
│   ├── models/                    # AI model implementations (8 types)
│   ├── simulation/                # Water balance, structures, simulation engine
│   ├── reasoning/                 # Stub (no rule-based reasoning implemented)
│   ├── reporting/                 # Report generation, exporters
│   ├── visualization/             # Static map visualization (matplotlib)
│   ├── utils/                     # Logging, config, provenance, metadata
│   ├── dashboard/                 # Streamlit dashboard (12 pages)
│   └── training/                  # Training infrastructure (not yet used for real data)
├── ontology/                      # DrylandHarvesting.owl
├── app/                           # Streamlit dashboard entry point
├── tests/                         # pytest test suite (~1380 tests)
│   ├── unit/                      # Unit tests for core modules
│   ├── integration/               # End-to-end integration tests
│   ├── e2e/                       # End-to-end workflow tests
│   ├── reliability/               # Fault injection and error handling tests
│   ├── regression/                # Regression baseline tests
│   └── validation/                # Validation and benchmark tests
├── logs/                          # Rotating log files
├── reports/                       # Validation and test reports
└── .github/
    └── copilot-instructions.md    # Permanent development rules
```

---

## 3. Environment Setup

### Prerequisites

- Python 3.11 (see `.python-version`)
- pip or conda
- Java 11+ (only if using Apache Jena or RDF4J for the ontology triple store — see TD-007)

### Using pip

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-optional.txt  # Optional: TensorFlow, XGBoost, Streamlit
```

### Environment Variables

```bash
cp .env.example .env
# Edit .env with your API keys and credentials (never commit .env)
```

### Verifying Installation

```bash
python scripts/check_setup.py
```

This script verifies that all data sources are accessible and the environment is correctly configured.

---

## 4. Directory Structure Details

### `src/data_acquisition/`
Client classes for each of the 7 data sources:
- `imd_client.py` — IMD rainfall data (IMDClient)
- `nasa_power_client.py` — NASA POWER ET/temperature (NASAPowerClient)
- `soil_client.py` — NBSS&LUP soil data (SoilClient)
- `bhuvan_client.py` — Bhuvan NRSC land use (BhuvanClient)
- `srtm_client.py` — SRTM elevation (SRTMClient)
- `cgwb_client.py` — CGWB groundwater (CGWBClient)
- `india_water_portal_client.py` — India Water Portal boundaries (IndiaWaterPortalClient)

Each client has a corresponding `*_processor.py` for processing raw data.

### `src/preprocessing/`
- `common_pipeline.py` — CRS reprojection, normalization, alignment
- `meteorological_alignment.py` — Temporal alignment of meteorological data

### `src/ontology/`
- `knowledge_graph.py` — RDF graph management (KnowledgeGraph class)
- `sparql_queries.py` — SPARQL query engine (SPARQLQueryEngine class)

### `src/models/`
- `model_implementations.py` — All 8 AI model classes
- `ai_architecture.py` — Model architecture specification
- `data_prep.py` — Data preparation for AI training

### `src/simulation/`
- `water_balance.py` — SCS-CN runoff, check dam storage, recharge
- `structures.py` — Check dam, farm pond, contour trench, percolation tank
- `simulation_engine.py` — Core simulation engine
- `scenario.py` — Scenario definition and comparison
- `structures.py` — Structure parameter definitions
- `spatial.py` — Spatial simulation across sub-catchments
- `soil_water.py` — Soil water bucket model
- `validation.py` — Water-balance validation

### `src/reporting/`
- `report_generator.py` — Report generation
- `exporters.py` — CSV, GeoJSON, GeoTIFF, RDF exporters
- `chart_generator.py` — Chart generation

### `src/visualization/`
- `geospatial_visualizer.py` — Static map visualization
- `map_export.py` — Map export functionality
- `rainfall_visualizer.py` — Rainfall visualization

### `src/dashboard/`
- `app.py` — Streamlit dashboard entry point
- `pages/` — 12 dashboard page modules
- `real_data_demo.py` — Real-data demo mode support

### `src/utils/`
- `config_loader.py` — Configuration loading
- `data_status.py` — Data status reporting
- `logging_config.py` — Logging configuration
- `metadata.py` — Metadata models
- `path_manager.py` — Path management
- `provenance.py` — Provenance tracking

---

## 5. Key Design Decisions

### 5.1 No Synthetic Data in Production Code

All AI models, simulation components, and preprocessing modules are designed to work with real data only. Synthetic data is used exclusively in test fixtures for code-quality verification. No synthetic data is presented as scientific ground truth.

### 5.2 Parameter Origin Tracking

All hydrological and AI model parameters are classified by origin:
- **Measured:** Direct field/lab measurement
- **Derived:** Computed from measured data
- **Calibrated:** Fitted to observed data
- **Assumed:** Engineering assumption, not measured

See `configs/parameters.yaml` for the complete parameter registry with source attributions.

### 5.3 Water-Balance Closure

All hydrological simulations enforce water-balance closure:
```
P = runoff + ET + ΔS + infiltration
```
where P = rainfall, ET = evapotranspiration, ΔS = change in storage, I = infiltration.

Validation checks ensure mass conservation within a stated tolerance.

### 5.4 No Fabricated Expected Values

All test expected values are either:
1. **Hand-worked analytical examples** with arithmetic documented in comments
2. **Synthetic test fixtures** explicitly labelled as synthetic
3. **Snapshot baselines** explicitly labelled as change-detection only, not scientific truth

No fabricated values are presented as scientific ground truth.

---

## 6. Testing

### Test Categories

| Category | Marker | Description |
|----------|--------|-------------|
| Unit | `unit` | Isolated tests for individual modules |
| Integration | `integration` | Tests joining several modules |
| End-to-end | `e2e` | Full workflow tests |
| Regression | `regression` | Change-detection or analytical baseline tests |
| Data validation | `data_validation` | Tests of data quality rules |
| Error handling | `error_handling` | Tests of failure behaviour |

### Running Tests

```bash
# Run all tests
python -m pytest tests/ -q

# Run only unit tests
python -m pytest tests/ -m unit -q

# Run with random order (default)
python -m pytest tests/ -q

# Run with fixed order
python -m pytest tests/ -q -p no:randomly

# Run with coverage
python -m pytest tests/ -q --cov=src --cov-report=term-missing
```

### Test Quality

- All tests contain real assertions (no empty `assert True`)
- All skip markers include reasons
- All xfail markers use `strict=True`
- Network access is blocked by default (only `@pytest.mark.network` tests may access the internet)
- Real-data tests are skipped when `data/raw/` provenance files are absent

### Mutation Testing

```bash
python scripts/mutation_check.py scripts/mutations.json
```

All mutations should be CAUGHT (at least one test detects each deliberate break).

### Test Quality Audit

```bash
python scripts/audit_tests.py
```

All non-info findings must be resolved (0 findings expected).

---

## 7. Adding New Code

### 6.1 Adding a New Data Connector

1. Create `src/data_acquisition/<source>_client.py` with a client class
2. Create `src/data_acquisition/<source>_processor.py` with a processor class
3. Add the source to `configs/data_sources.yaml`
4. Add provenance tracking using `src/utils/provenance.py`
5. Add tests in `tests/test_<source>_client.py` and `tests/test_<source>_processor.py`
6. Update `docs/DATA_DICTIONARY.md`
7. Update `docs/requirements_matrix.md`

### 6.2 Adding a New AI Model

1. Add the model to `configs/model_config.yaml`
2. Implement the model class in `src/models/model_implementations.py`
3. Register the model in `src/models/ai_architecture.py`
4. Add tests in `tests/test_ai_models.py`
5. Update `docs/METHODOLOGY.md`
6. Update `docs/requirements_matrix.md`

### 6.3 Adding a New Simulation Component

1. Implement the component in `src/simulation/`
2. Add validation rules in `src/simulation/validation.py`
3. Add tests in `tests/test_simulation.py`
4. Update `docs/METHODOLOGY.md`
5. Update `docs/requirements_matrix.md`

---

## 7. Code Style

- Follow PEP 8 style guidelines
- Use type hints for all function parameters and return values
- Write docstrings for all public functions and classes
- Use `pytest` for all tests
- Use `tmp_path` for temporary files in tests
- Never modify `data/raw/` — always use `tmp_path` copies for test data
- Never print, log, or commit passwords, keys, or tokens

---

## 8. Adding New Dependencies

1. Add to `requirements.txt` (runtime) or `requirements-optional.txt` (optional)
2. Run `python -m pip freeze | grep -i <package>` to get the exact version
3. Update `environment.yml` if using conda
4. Update `docs/STATUS_FOR_USER.md` if the dependency affects users

---

## 9. Release Process

1. Update version in `.python-version` if changing Python version
2. Update `docs/STATUS_FOR_USER.md` with new capabilities
3. Update `docs/requirements_matrix.md` with new test coverage
4. Run full test suite: `python -m pytest tests/ -q`
5. Run audit: `python scripts/audit_tests.py`
6. Run mutation check: `python scripts/mutation_check.py scripts/mutations.json`
7. Commit with descriptive message
8. Tag release if appropriate

---

## 9. Troubleshooting

### Common Issues

| Issue | Cause | Fix |
|-------|-------|-----|
| `command not found: python` | Virtual environment not active | Run `source .venv/bin/activate` |
| `ModuleNotFoundError: No module named 'src'` | Run from wrong folder | `cd` to project root; run as `python -m pytest` |
| `ModuleNotFoundError` for third-party package | Not installed in `.venv` | `python -m pip install <package>` |
| `'xyz' not found in markers configuration option` | Unregistered marker | Register marker in `pytest.ini` |
| `unrecognized arguments: --cov` | `pytest-cov` not installed | `python -m pip install pytest-cov` |
| `RuntimeError: Network access blocked in test` | Network guard fired | Mark test `@pytest.mark.network` or fix code to not call network |
| Streamlit `AppTest` timeout | Default timeout 3 s too short | `AppTest.from_file(path, default_timeout=60)` |

### Getting Help

- Read `docs/technical_decisions.md` for unresolved decisions
- Read `docs/STATUS_FOR_USER.md` for plain-language status
- Read `docs/validation/test_results.md` for test results
- Read `docs/validation/regression_test_report.md` for regression baselines

---

## 10. License

Research project. All data must come from the original sources listed in `docs/DATA_DICTIONARY.md`. No synthetic data substitution for scientific use.