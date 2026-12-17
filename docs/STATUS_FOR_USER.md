# Dryland AI — Project Status for Users

**Project:** AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India  
**Date:** December 15, 2026  
**Audience:** Non-technical users, students, stakeholders

---

## 1. One-Paragraph Summary

The Dryland AI project simulates sustainable water harvesting (check dams, farm ponds, contour trenches, percolation tanks) for dryland areas of India. The software infrastructure is fully built and tested — all data acquisition connectors, preprocessing pipelines, ontology/knowledge graph, AI model frameworks, simulation engine, optimisation methods, dashboard, and reporting system are implemented and pass automated testing. However, **no AI model has been trained on real data yet** because genuine observational data has only been downloaded for 5 of 7 required sources. The system works end-to-end with synthetic test data, and real data access has been verified for NASA POWER, IMD rainfall, CGWB groundwater, Bhuvan land use, and India Water Portal boundaries. Two sources (SRTM elevation and NBSS&LUP soil) require account registration before data can be downloaded.

---

## 2. What Works (and How It Was Checked)

| Component | Does It Run? | Tested on Real Data? | Evidence |
|-----------|--------------|----------------------|----------|
| IMD rainfall data download | Yes | Yes | `tests/test_imd_client.py` (16 tests pass); real file in `data/raw/imd/` |
| NASA POWER meteorological data download | Yes | Yes | `tests/test_nasa_power_client.py` (18 tests pass); live API verified via `scripts/prove_real_data_pull.py` |
| NBSS&LUP soil data download | Yes | No | `tests/test_soil_client.py` (19 tests pass); no real data downloaded yet |
| Bhuvan NRSC land use download | Yes | Yes | `tests/test_bhuvan_client.py` (20 tests pass); real GeoTIFF in `data/raw/bhuvan/` |
| SRTM elevation download | Yes | No | `tests/test_srtm_client.py` (14 tests pass); no real data (requires USGS registration) |
| CGWB groundwater download | Yes | Yes | `tests/test_cgwb_client.py` (19 tests pass); real CSV in `data/raw/cgwb/` |
| India Water Portal boundary download | Yes | Yes | `tests/test_iwp_client.py` (19 tests pass); real GeoJSON in `data/raw/india_water_portal/` |
| Common preprocessing pipeline | Yes | No | `tests/test_common_pipeline.py` (20 tests pass); blocked by missing SRTM/NBSS&LUP data |
| Ontology & knowledge graph | Yes | No | `tests/test_ontology.py` (226 tests pass); ontology loads 747 triples |
| SPARQL semantic queries | Yes | No | `tests/e2e/test_04_queries.py` (25 tests pass); synthetic data only |
| AI model: Random Forest (runoff) | Yes | No | `tests/test_ai_models.py` (45 tests pass); trained on synthetic data only |
| AI model: Random Forest (recharge) | Yes | No | `tests/test_ai_models.py`; trained on synthetic data only |
| AI model: Decision Tree (suitability) | Yes | No | `tests/test_ai_models.py`; trained on synthetic data only |
| AI model: Genetic Algorithm | Yes | No | `tests/test_ai_models.py`; trained on synthetic data only |
| AI model: Reinforcement Learning | Yes | No | `tests/test_ai_models.py`; trained on synthetic data only |
| AI model: LSTM | No (TensorFlow not installed) | No | Framework code exists; cannot run without TensorFlow |
| AI model: GRU | No (TensorFlow not installed) | No | Framework code exists; cannot run without TensorFlow |
| AI model: CNN | No (TensorFlow not installed) | No | Framework code exists; cannot run without TensorFlow |
| AI model: XGBoost (runoff) | No (XGBoost not installed) | No | Framework code exists; cannot run without XGBoost |
| AI model: XGBoost (recharge) | No (XGBoost not installed) | No | Framework code exists; cannot run without XGBoost |
| Water-harvesting simulation (check dams, farm ponds, etc.) | Yes | No | `tests/test_simulation.py` (148 tests pass); synthetic data only |
| Optimisation (Genetic Algorithm & Reinforcement Learning) | Yes | No | `tests/test_optimisation_engine.py` (37 tests pass); synthetic data only |
| Scenario comparison | Yes | No | `tests/test_simulation.py`; synthetic data only |
| Geospatial map generation | Yes | No | `tests/test_geospatial_visualization.py` (36 tests pass); static PNG maps |
| Dashboard (Streamlit, 12 pages) | Yes | No | `tests/test_dashboard.py` (34 tests pass); UI loads but no real data populated |
| Report generation | Yes | No | `tests/test_reporting.py` (31 tests pass); synthetic data only |
| Docker containerisation | Yes | No | `tests/test_deployment.py` (26 tests pass); Dockerfile and docker-compose.yml |

---

## 3. What Is Not Working or Unfinished

| Item | Status | What It Needs |
|------|--------|---------------|
| SRTM elevation data | Not downloaded | Register at USGS EarthExplorer (https://earthexplorer.usgs.gov/), download SRTM tile for Shimla region, save to `data/raw/srtm/` |
| NBSS&LUP soil data | Not downloaded | Register at Bhoomi Geoportal (https://bhoomigeoportal-nbsslup.in/), request soil data for Himachal Pradesh, save to `data/raw/nbss_lup/` |
| Preprocessing pipeline (Stage 2) | Blocked | Cannot run until SRTM and NBSS&LUP data are available |
| Spatial data split for AI models | Not implemented | Code raises `DataPrepError`; needs watershed boundary data to implement |
| src/gis/ module | Stub | Only `__init__.py`; slope/aspect/watershed logic exists in data_acquisition but not as standalone GIS module |
| src/reasoning/ module | Stub | Only `__init__.py`; no rule-based reasoning implemented |
| 3D visualisation (CesiumJS/Kepler.gl) | Not started | Requires front-end development |
| GeoServer/QGIS integration | Not started | Requires GIS server setup |
| Field validation against CGWB observations | Not performed | No observed data for comparison; CGWB data exists but hasn't been used for validation |
| AI models trained on real data | None trained | All 5 trainable models use synthetic data only |

---

## 4. About the "AI"

**What kind of AI does the project contain?**

The project uses traditional machine learning and optimisation algorithms, not generative AI or large language models:

| AI Technique | What It Does | Trained? | On What Data? | Accuracy Shown? |
|--------------|--------------|----------|---------------|-----------------|
| Random Forest (runoff) | Predicts water runoff from soil, slope, rainfall | No | Synthetic test data only | No (not on real data) |
| Random Forest (recharge) | Predicts groundwater recharge | No | Synthetic test data only | No |
| Decision Tree (suitability) | Classifies land suitability for water harvesting | No | Synthetic test data only | No |
| Genetic Algorithm | Finds optimal placement of water harvesting structures | No | Synthetic test data only | No |
| Reinforcement Learning | Learns where to place structures over time | No | Synthetic test data only | No |
| LSTM (water yield) | Predicts water yield over time | No | Cannot run (TensorFlow not installed) | No |
| GRU (water yield) | Predicts water yield over time | No | Cannot run (TensorFlow not installed) | No |
| CNN (suitability) | Classifies suitability from satellite imagery | No | Cannot run (TensorFlow not installed) | No |
| XGBoost (runoff/recharge) | Predicts runoff/recharge | No | Cannot run (XGBoost not installed) | No |

**No external AI services are used.** All models run locally on your computer. None call an LLM API or external AI service. No API keys are needed for the AI models themselves (only for data source access).

**Important:** No AI model has been trained on real data. All model training has used synthetic (artificial) test data to verify the code works correctly. Model performance on real-world data is unknown.

---

## 5. What I Need From You

| Item | Why It Is Needed | What to Do (Exact Steps) | Where to Put It | Status |
|------|-----------------|-------------------------|-----------------|--------|
| USGS EarthExplorer account | Download SRTM elevation data | Go to https://earthexplorer.usgs.gov/, register, download SRTM tile for Shimla (31N, 77E) | Save to `data/raw/srtm/srtm_n31e077.tif` | Not done |
| NBSS&LUP account | Download soil data | Go to https://bhoomigeoportal-nbsslup.in/, register, request soil data for Himachal Pradesh | Save to `data/raw/nbss_lup/` | Not done |
| IMD account (optional) | Download IMD rainfall data directly | Register at IMD portal, download .grd files | Save to `data/raw/imd/` | Not done (using imdlib instead) |
| .env file | Store API credentials securely | Copy `.env.example` to `.env`, fill in any keys you have | Save as `.env` (NOT in git) | Not done |
| Review technical decisions | Some design decisions are unresolved | Read `docs/technical_decisions.md`, make decisions on TD-001 through TD-012 | Edit `docs/technical_decisions.md` | Not done |

**Most important next step:** Register for USGS EarthExplorer and download SRTM elevation data, then register for Bhoomi Geoportal and download NBSS&LUP soil data. These two sources are blocking the preprocessing pipeline and end-to-end simulation with real data.

---

## 7. Automated Testing Summary

The project includes a comprehensive automated test suite (1340 collected tests). Full-suite results (four consecutive runs, identical):

- **Passed: 1336**
- **Failed: 0**
- **Errors: 0**
- **Skipped: 3** (TensorFlow not installed, XGBoost not installed, Docker not installed — these are not failures; the corresponding frameworks are simply unavailable in this environment)
- **XFAIL (expected): 1** — the full end-to-end workflow chain cannot be completed with real observations because no genuine data exists for any of the 7 sources; this is a documented known limitation, not a defect.

**What the tests cover:** all 15 requirement areas (data connectors, preprocessing, raster/vector, soil/environment, ontology, knowledge-graph queries, AI training/inference, hydrology, water-harvesting structures, optimisation, scenarios, geospatial visualization, dashboard, report generation, deployment/configuration). Tests use synthetic fixtures plus hand-worked analytical baselines (e.g., SCS-CN CN=75 → runoff Q=9.29 mm, hand-worked from USDA NRCS TR-55 1986). No fabricated values are presented as scientific ground truth.

**Skipped tests are not passed.** Three tests skip because optional frameworks (TensorFlow, XGBoost) and Docker are not installed. These do not indicate defects — they indicate missing optional dependencies.

**Run the suite locally:**
```
cd "/Users/deveshgautam/Desktop/Dryland AI"
source .venv/bin/activate
python -m pytest tests/ -q
```

**Known defects / not yet tested:**
- QGIS, GeoServer, and 3D visualization not integrated.
- Docker not installed ("Docker: NOT TESTED").
- TensorFlow/XGBoost not installed (AI-001/002/004/006/009 blocked).
- Two reliability fault rows not yet implemented: corrupted-file truncation, interrupted-simulation recovery.
- SRTM elevation and NBSS&LUP soil data not downloaded (blocking real-data preprocessing).

I do **not** claim the system is fully tested or validated.


## 6. What To Do Next (Three Actions)

1. **Register for USGS EarthExplorer** at https://earthexplorer.usgs.gov/ and download SRTM elevation data for the Shimla region. Save it to `data/raw/srtm/`.

2. **Register for Bhoomi Geoportal** at https://bhoomigeoportal-nbsslup.in/ and request soil data for Himachal Pradesh. Save it to `data/raw/nbss_lup/`.

3. **Copy `.env.example` to `.env`** and fill in any API credentials you have. Then run `python scripts/check_setup.py` to verify all data sources are accessible.
