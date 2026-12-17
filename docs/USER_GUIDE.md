# User Guide — Dryland Water Harvesting Simulation

**Project:** AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India  
**Audience:** Non-technical users, students, researchers, stakeholders  
**Date:** December 2026

---

## 1. What This Project Does

The Dryland AI project is a research software system that simulates sustainable water harvesting in dryland areas of India. It models how structures like check dams, farm ponds, contour trenches, and percolation tanks capture rainfall, reduce runoff, and recharge groundwater.

The system integrates:
- **Rainfall data** from the India Meteorological Department (IMD)
- **Evapotranspiration and temperature data** from NASA POWER
- **Groundwater level data** from the Central Ground Water Board (CGWB)
- **Land use/land cover data** from Bhuvan NRSC
- **Soil data** from NBSS&LUP (not yet downloaded)
- **Elevation data** from SRTM (not yet downloaded)
- **Administrative boundaries** from India Water Portal

It uses these data to run hydrological simulations, train AI models (on synthetic data only), optimise structure placement, and generate reports and maps.

---

## 2. What Works (and What Doesn't)

### Working Features

| Feature | Status | How to Access |
|---------|--------|---------------|
| Dashboard (12 pages) | Working | `python -m streamlit run src/dashboard/app.py` |
| Data acquisition clients | Working | `src/data_acquisition/` modules |
| Hydrological simulation | Working | `src/simulation/simulation_engine.py` |
| Water-harvesting structures | Working | Check dams, farm ponds, contour trenches, percolation tanks |
| Ontology and knowledge graph | Working | `src/ontology/` |
| SPARQL queries | Working | `src/ontology/sparql_queries.py` |
| AI models (build, train on synthetic, predict) | Working | `src/models/model_implementations.py` |
| Optimisation (GA, RL) | Working | `src/simulation/optimisation_engine.py` |
| Report generation | Working | `src/reporting/report_generator.py` |
| Geospatial visualization (static maps) | Working | `src/visualization/` |

### Not Working / Not Implemented

| Feature | Status | What's Needed |
|---------|--------|---------------|
| SRTM elevation data | Not downloaded | USGS EarthExplorer registration and download |
| NBSS&LUP soil data | Not downloaded | Bhoomi Geoportal registration and download |
| Preprocessing pipeline (Stage 2) | Blocked | Needs SRTM and NBSS&LUP data |
| QGIS / GeoServer integration | Not started | GIS server setup |
| 3D visualization | Not started | Front-end development |
| Field validation against CGWB | Not performed | Real data comparison not yet done |
| AI models trained on real data | None trained | All models trained on synthetic fixtures only |

---

## 3. Installing and Running

### Step 1: Clone the Repository

```bash
git clone <repository-url>
cd Dryland-Water-Harvesting
```

### Step 2: Create a Virtual Environment

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Dependencies

Core dependencies:

```bash
pip install -r requirements.txt
```

Optional heavyweight dependencies (TensorFlow, XGBoost, Streamlit for dashboard):

```bash
pip install -r requirements-optional.txt
```

### Step 4: Set Up Environment Variables

```bash
cp .env.example .env
```

Edit `.env` with any API keys or credentials you have. For local synthetic-data testing, no credentials are required.

### Step 5: Run the Dashboard

```bash
python -m streamlit run src/dashboard/app.py
```

Open your browser to `http://localhost:8501`.

The dashboard has 12 pages:
1. **Overview** — Project status and data availability
2. **Study Area** — Select study area and scenario parameters
3. **Geographic Map** — Static maps of rainfall, elevation, structures
4. **Environmental Data** — Rainfall, ET, soil, land use tables
5. **Structures** — Check dam, farm pond configuration
6. **Scenarios** — Seasonal, annual, rainfall-variation scenarios
7. **Simulation** — Run hydrological simulation
8. **AI Predictions** — Model predictions (synthetic data only)
9. **Optimisation** — Structure placement optimisation
10. **Comparison** — Compare scenarios
11. **Export** — Download results (CSV, GeoJSON, GeoTIFF, RDF)
12. **Reports** — Generate PDF/HTML reports

---

## 4. Running Tests

```bash
python -m pytest tests/ -q
```

Expected results: approximately 1380 tests pass, 1 test skipped (Docker not installed), 1 expected failure (end-to-end workflow requires real data).

### Test Categories

| Test Directory | Purpose |
|---------------|---------|
| `tests/test_*.py` | Unit tests for individual modules |
| `tests/e2e/` | End-to-end workflow tests |
| `tests/reliability/` | Fault injection and error handling tests |
| `tests/regression/` | Regression baseline tests |
| `tests/unit/` | Unit tests for core modules |
| `tests/validation/` | Validation and benchmark tests |

### Running Specific Test Groups

```bash
# Run all connector tests
python -m pytest tests/test_imd_client.py tests/test_nasa_power_client.py tests/test_cgwb_client.py tests/test_bhuvan_client.py tests/test_iwp_client.py tests/test_soil_client.py tests/test_srtm_client.py -q

# Run all simulation tests
python -m pytest tests/test_simulation.py tests/test_optimisation_engine.py -q

# Run all dashboard tests
python -m pytest tests/test_dashboard.py -q

# Run all AI model tests
python -m pytest tests/test_ai_models.py tests/e2e/test_05_ai.py -q
```

---

## 5. Dashboard Pages

### Page 1: Overview
Shows project status, data availability summary, and quick links to other pages. Displays which data sources have been downloaded and verified.

### Page 2: Study Area
Select a study area for simulation. Currently supports synthetic test areas; real study area selection requires downloaded SRTM and NBSS&LUP data.

### Page 3: Geographic Map
Static maps showing rainfall, elevation, land use, and structure locations. Maps are generated from available data; missing data layers show "NOT AVAILABLE" messages.

### Page 4: Environmental Data
Tables showing rainfall, evapotranspiration, temperature, soil, and land use data. Data is shown from available sources; missing sources display "NOT AVAILABLE" messages.

### Page 5: Structures
Configure check dams, farm ponds, contour trenches, and percolation tanks. Set capacity, location, and other parameters. All values are synthetic defaults — not calibrated to real sites.

### Page 6: Scenarios
Create and compare seasonal, annual, and rainfall-variation scenarios. Scenarios use synthetic rainfall variation factors; real rainfall variation requires downloaded IMD data.

### Page 7: Simulation
Run hydrological simulations for check dams and farm ponds. Results show runoff, recharge, storage, and water balance. All outputs are simulated — not validated against observations.

### Page 8: AI Predictions
Run AI model predictions. Models include LSTM, GRU, Random Forest, XGBoost, CNN, and Decision Tree. All models run on synthetic data only — no accuracy claims are made for real-world performance.

### Page 9: Optimisation
Run Genetic Algorithm or Reinforcement Learning optimisation for structure placement. Results show optimal structure locations and counts based on synthetic input data.

### Page 10: Comparison
Compare multiple scenarios side by side. Compares runoff, recharge, storage, and cost metrics across scenarios.

### Page 11: Export
Download simulation results, optimisation results, and maps in CSV, GeoJSON, GeoTIFF, RDF, or PDF formats.

### Page 12: Reports
Generate PDF or HTML reports summarising simulation results. Reports include run ID, data source information, and simulation outputs.

---

## 6. Data Sources Explained

### IMD Rainfall
- **Source:** India Meteorological Department
- **Data:** Daily rainfall in mm
- **Coverage:** Himachal Pradesh, 2021–2022 (downloaded)
- **Use:** Rainfall input for hydrological simulation

### NASA POWER
- **Source:** NASA Prediction Of Worldwide Energy Resources
- **Data:** Evapotranspiration, temperature, humidity, wind speed, solar radiation
- **Coverage:** Shimla point, 2021–2022 (downloaded)
- **Use:** Evapotranspiration input for water-balance simulation

### CGWB Groundwater
- **Source:** Central Ground Water Board
- **Data:** Groundwater levels in metres below ground level
- **Coverage:** Himachal Pradesh stations, 2022–2025 (downloaded)
- **Use:** Validation target for recharge predictions (not yet validated)

### Bhuvan NRSC Land Use
- **Source:** ISRO Bhuvan NRSC
- **Data:** Land use/land cover classes
- **Coverage:** Himachal Pradesh, 2021 (downloaded)
- **Use:** Land use input for runoff calculation and structure siting

### India Water Portal
- **Source:** India Water Portal
- **Data:** Village boundary polygons
- **Coverage:** Himachal Pradesh, 2011 census (downloaded)
- **Use:** Administrative boundaries for study area definition

### SRTM DEM (Not Downloaded)
- **Source:** NASA SRTM (Shuttle Radar Topography Mission)
- **Data:** Elevation, slope, aspect at 30 m resolution
- **Coverage:** Global
- **Status:** Not downloaded — requires USGS EarthExplorer registration
- **Blocked:** Preprocessing pipeline cannot run without this data

### NBSS&LUP Soil Data (Not Downloaded)
- **Source:** NBSS&LUP (ICAR), India
- **Data:** Soil type, depth, drainage, texture
- **Coverage:** India
- **Status:** Not downloaded — requires Bhoomi Geoportal registration
- **Blocked:** Preprocessing pipeline cannot run without this data

---

## 7. AI Models — Important Notice

All AI models in this project have been implemented as code but **have not been trained on real observational data**. They have been verified to:
- Build without errors
- Train on synthetic test fixtures
- Produce finite predictions
- Save and load with identical predictions when using a fixed seed

**No accuracy claims are made** for any model. Model performance on real-world data is unknown and must be established through field validation with real observational data.

---

## 8. Known Limitations

1. **No real-data training:** No AI model has been trained on real observational data.
2. **Missing SRTM and NBSS&LUP data:** The preprocessing pipeline cannot run without these datasets.
3. **No field validation:** Model predictions have not been compared against real observations.
4. **Limited geographic scope:** All available real data is for Himachal Pradesh, which is not a dryland region.
5. **No Docker testing:** Docker configuration exists but has not been tested in CI.
6. **No QGIS/GeoServer integration:** Only static maps and Streamlit dashboard are available.
7. **No 3D visualization:** Only 2D static maps are generated.

---

## 7. Getting Help

- Read `docs/DEVELOPER_GUIDE.md` for code-level documentation
- Read `docs/DATA_DICTIONARY.md` for data source details
- Read `docs/METHODOLOGY.md` for AI and simulation methodology
- Read `docs/technical_decisions.md` for unresolved technical decisions
- Read `docs/STATUS_FOR_USER.md` for plain-language status summary

---

## 8. License

Research project. All data must be obtained from the original sources listed in this guide. No synthetic data substitution is permitted for scientific use.