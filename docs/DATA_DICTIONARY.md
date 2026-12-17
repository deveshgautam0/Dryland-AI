# Data Dictionary — Data Source Reference

**Project:** AI-Based Sustainable Water Harvesting Simulation  
**Date:** December 2026  
**Audience:** Developers, data analysts, researchers

---

## 1. Overview

This document describes all data sources used in the Dryland AI project. Each source is described with its origin, format, coverage, units, limitations, and processing steps.

**Important:** Only data sources with downloaded files and verified provenance sidecars are considered "real data." Sources without downloaded files are NOT available for use and will cause tests or pipeline steps to fail or skip.

---

## 2. Source Summary Table

| # | Source | Data Type | Status | Local File | Coverage | Temporal | Format | Size |
|---|--------|-----------|--------|------------|----------|----------|--------|------|
| 1 | IMD | Rainfall | Verified, downloaded | `data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc` | Himachal Pradesh | 2021–2022 | NetCDF | 97 KB |
| 2 | NASA POWER | Evapotranspiration, temperature | Verified, downloaded | `data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json` | Shimla point (77.181, 31.09) | 2021–2022 | JSON | 136 KB |
| 3 | Bhuvan NRSC | Land use/land cover | Verified, downloaded | `data/raw/bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif` | Himachal Pradesh | 2021 | GeoTIFF | 1.9 MB |
| 4 | CGWB | Groundwater levels | Verified, downloaded | `data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv` | Himachal Pradesh stations | 2022–2025 | CSV | 26 MB |
| 5 | India Water Portal | Administrative boundaries | Verified, downloaded | `data/raw/india_water_portal/hp_village_boundary_geojson.zip` | Himachal Pradesh villages | 2011 census | GeoJSON (zip) | 131 MB |
| 6 | SRTM DEM | Elevation, slope, aspect | NOT downloaded | `data/raw/srtm/` (empty) | Global | Various | GeoTIFF | N/A |
| 7 | NBSS&LUP | Soil type, depth, drainage | Not downloaded | `data/raw/nbss_lup/` (empty) | India | Various | Shapefile | N/A |

---

## 3. Source-by-Source Details

### 3.1 IMD (India Meteorological Department) — Rainfall

| Property | Value |
|----------|-------|
| **Source** | India Meteorological Department |
| **Data Type** | Daily rainfall (mm/day) |
| **Format** | NetCDF (.nc) |
| **Local File** | `data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc` |
| **Provenance File** | `data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc.provenance.json` |
| **Geographic Coverage** | Himachal Pradesh (lat 30.75–31.5, lon 76.75–77.5) |
| **Temporal Coverage** | 2021-01-01 to 2022-12-31 (730 daily steps) |
| **Spatial Resolution** | ~0.25° × 0.25° (~25 km) |
| **Units** | millimetres per day (mm/day) |
| **Checksum** | `2218b6933d6ee350bc384d0eecb8187194073e4875010c48345d386faa9bbe70` |
| **Verified** | Yes — checksum matches provenance |
| **Used In** | Rainfall input for hydrological simulation |
| **Client** | `src/data_acquisition/imd_client.py` (IMDClient class) |
| **Processor** | `src/data_acquisition/imd_processor.py` |
| **Tests** | `tests/test_imd_client.py` (16 tests), `tests/test_imd_processor.py` |
| **Limitations** | Only covers 2021–2022; groundwater data extends to 2025; overlap is ~10.5 months |

### 3.2 NASA POWER — Evapotranspiration and Temperature

| Property | Value |
|----------|-------|
| **Source** | NASA POWER (Prediction Of Worldwide Energy Resources) |
| **Data Type** | Daily evapotranspiration, temperature, humidity, wind speed, solar radiation, pressure |
| **Format** | JSON |
| **Local File** | `data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json` |
| **Provenance File** | `data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json.provenance.json` |
| **Geographic Coverage** | Single point: Shimla (lat 31.09, lon 77.181) |
| **Temporal Coverage** | 2021-01-01 to 2022-12-31 (730 daily records × 7 parameters) |
| **Spatial Resolution** | Point API (~0.5° × 0.625° native, interpolated to point) |
| **Units** | Various (mm/day for evapotranspiration, °C for temperature, % for humidity, m/s for wind, W/m² for radiation, kPa for pressure, kg/kg for humidity) |
| **Checksum** | `7a87d86b19e4991573d22df36245aa7cf4d250f39a8aa188358172a5e7f55679` |
| **Verified** | Yes — checksum matches provenance |
| **Used In** | Evapotranspiration input for water-balance simulation |
| **Client** | `src/data_acquisition/nasa_power_client.py` (NASAPowerClient class) |
| **Processor** | `src/data_acquisition/nasa_power_processor.py` |
| **Tests** | `tests/test_nasa_power_client.py` (18 tests), `tests/test_nasa_power_processor.py` |
| **Limitations** | Point data only — represents a single location, not spatial coverage; only 2021–2022 data available |

### 3.3 Bhuvan NRSC — Land Use/Land Cover

| Property | Value |
|----------|-------|
| **Source** | ISRO Bhuvan NRSC (National Remote Sensing Centre) |
| **Data Type** | Land use/land cover classification |
| **Format** | GeoTIFF (.tif) |
| **Local File** | `data/raw/bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif` |
| **Provenance File** | `data/raw/bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif.provenance.json` |
| **Geographic Coverage** | Himachal Pradesh |
| **Temporal Coverage** | 2021 |
| **Spatial Resolution** | Not specified in provenance |
| **Units** | Classification code (land use class ID) |
| **Checksum** | `bfb714dd1ebe25d93c6aa74a181cd711ab0fe4eeba1eed40a5313880eb5e85d3` |
| **Verified** | Yes — checksum matches provenance |
| **Used In** | Land use input for runoff calculation and structure siting |
| **Client** | `src/data_acquisition/bhuvan_client.py` (BhuvanClient class) |
| **Processor** | `src/data_acquisition/bhuvan_processor.py` |
| **Tests** | `tests/test_bhuvan_client.py` (20 tests), `tests/test_bhuvan_processor.py` |
| **Limitations** | Single year (2021) only; no temporal series |

### 3.4 CGWB (Central Ground Water Board) — Groundwater Levels

| Property | Value |
|----------|-------|
| **Source** | Central Ground Water Board (CGWB), India |
| **Data Type** | Groundwater levels (metres below ground level) |
| **Format** | CSV |
| **Local File** | `data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv` |
| **Provenance File** | `data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv.provenance.json` |
| **Geographic Coverage** | Himachal Pradesh — 101 stations across 11 districts (BILASPUR, CHAMBA, HAMIRPUR, KANGRA, KINNAUR, KULLU, LAHUL and SPITI, MANDI, SIRMAUR, SOLAN, UNA) |
| **Temporal Coverage** | 2022-01-27 to 2025-11-09 (190,488 hourly records) |
| **Spatial Resolution** | Point measurements at monitoring stations |
| **Units** | metres (depth below ground level — see note below) |
| **Checksum** | `c3bdb56a6e26a2cd32184db0ec60b802d2bf471a825aeab8a1b2228d5701c252` |
| **Verified** | Yes — checksum matches provenance |
| **Used In** | Groundwater level validation target (not yet validated against model predictions) |
| **Client** | `src/data_acquisition/cgwb_client.py` (CGWBClient class) |
| **Processor** | `src/data_acquisition/cgwb_processor.py` |
| **Tests** | `tests/test_cgwb_client.py` (21 tests), `tests/test_cgwb_processor.py` |
| **Limitations** | **Level sign convention UNVERIFIED** — provenance states "depth below ground level" but 86.6% of values are negative, which contradicts a positive-down depth convention. RL_MS field is 100% NaN, so elevation cannot be derived. See `docs/validation/field_validation_notes.md` for details. 51 stations have swapped latitude/longitude; 8 stations have unresolved coordinates. Data is not continuous (max gap 245 days). |

### 3.5 India Water Portal — Administrative Boundaries

| Property | Value |
|----------|-------|
| **Source** | India Water Portal / NWIC |
| **Data Type** | Village boundary polygons (administrative, NOT watershed boundaries) |
| **Format** | GeoJSON (zip) |
| **Local File** | `data/raw/india_water_portal/hp_village_boundary_geojson.zip` (unzipped: `vb_soi_hp.GeoJSON`) |
| **Provenance File** | `data/raw/india_water_portal/hp_village_boundary_geojson.zip.provenance.json` |
| **Geographic Coverage** | Himachal Pradesh villages |
| **Temporal Coverage** | 2011 census |
| **Spatial Resolution** | Village-level polygons |
| **Units** | Vector polygon geometries |
| **Checksum** | `cadd31323e477e1e0dae317bb6d20101d86dbace87d0138966cde0bf6e07da2a` |
| **Verified** | Yes — checksum matches provenance |
| **Used In** | Administrative boundaries for study area definition |
| **Client** | `src/data_acquisition/india_water_portal_client.py` (IndiaWaterPortalClient class) |
| **Processor** | `src/data_acquisition/india_water_portal_processor.py` |
| **Tests** | `tests/test_iwp_client.py` (19 tests) |
| **Limitations** | Village boundaries are administrative, NOT hydrological watersheds; 2011 census data may be outdated |

### 3.6 SRTM DEM — Elevation (NOT DOWNLOADED)

| Property | Value |
|----------|-------|
| **Source** | NASA SRTM (Shuttle Radar Topography Mission) |
| **Data Type** | Elevation, slope, aspect |
| **Format** | GeoTIFF (.tif) |
| **Local File** | `data/raw/srtm/` (directory empty, only `.gitkeep`) |
| **Provenance File** | None |
| **Geographic Coverage** | Global (between 60°N and 56°S) |
| **Temporal Coverage** | 2000 (SRTM mission) |
| **Spatial Resolution** | ~30 m (1 arc-second) or ~90 m (3 arc-second) |
| **Units** | metres (elevation), degrees (slope, aspect) |
| **Checksum** | N/A (not downloaded) |
| **Verified** | No — file not downloaded |
| **Used In** | Elevation input for slope/aspect/watershed delineation |
| **Client** | `src/data_acquisition/srtm_client.py` (SRTMClient class — code exists but no data) |
| **Processor** | `src/data_acquisition/srtm_processor.py` |
| **Tests** | `tests/test_srtm_client.py` (14 tests), `tests/test_srtm_processor.py` |
| **Limitations** | NOT DOWNLOADED — requires USGS EarthExplorer registration and download |
| **Blocks** | Preprocessing pipeline (Stage 2), watershed delineation, spatial analysis |

### 3.7 NBSS&LUP (ICAR) — Soil Data (NOT DOWNLOADED)

| Property | Value |
|----------|-------|
| **Source** | NBSS&LUP (ICAR), India |
| **Data Type** | Soil type, depth, drainage, texture |
| **Format** | Shapefile |
| **Local File** | `data/raw/nbss_lup/` (directory empty, only `.gitkeep`) |
| **Provenance File** | None |
| **Geographic Coverage** | India |
| **Temporal Coverage** | Various |
| **Spatial Resolution** | Not specified |
| **Units** | Classification codes (soil type, depth class, drainage class) |
| **Checksum** | N/A (not downloaded) |
| **Verified** | No — file not downloaded |
| **Used In** | Soil input for runoff calculation and structure siting |
| **Client** | `src/data_acquisition/soil_client.py` (SoilClient class) |
| **Processor** | `src/data_acquisition/soil_processor.py` |
| **Tests** | `tests/test_soil_client.py` (19 tests), `tests/test_soil_processor.py` |
| **Limitations** | NOT DOWNLOADED — requires Bhoomi Geoportal registration |
| **Blocks** | Preprocessing pipeline (Stage 2), soil input for runoff calculation |

---

## 4. Data Processing Pipeline

### 6.1 Data Flow

```
data/raw/ (raw downloads, never modified)
    ↓
src/preprocessing/common_pipeline.py (CRS, normalization, alignment)
    ↓
data/processed/ (preprocessed rasters and CSVs)
    ↓
src/simulation/ (hydrological simulation)
    ↓
data/generated/ (simulation outputs, model predictions)
```

### 6.2 Data Flow Between Components

1. **Data Acquisition (Python)** → Raw files in `data/raw/`
2. **Geospatial Preprocessing (Python)** → Processed files in `data/processed/`
3. **Data Storage (filesystem)** — `data/raw/`, `data/processed/`, `data/generated/`
4. **Ontology Layer (Python + rdflib)** — RDF triples
5. **AI/ML Modelling (Python)** — Model predictions in `data/generated/`
6. **Hydrological Simulation (Python)** — Simulation results in `data/generated/`
7. **SPARQL Reasoning (Python + rdflib)** — SPARQL queries over RDF graph
8. **Visualization & Dashboard (Python + Streamlit)** — Dashboard at `http://localhost:8501`
9. **Validation & Reporting (Python)** — Reports in `reports/`

### 6.3 Coordinate Reference Systems

All spatial data uses EPSG:4326 (WGS84) as the source CRS. Reprojection to UTM zones is performed during preprocessing for area and distance calculations.

**Important:** Area computed directly on geographic-CRS data (degrees²) is nonsensical. All area computations reproject to a projected CRS (UTM zone 44N for Himachal Pradesh) before computing area in m².

---

## 7. Data Quality and Validation

### 7.1 Data Quality Issues Identified

| Issue | Source | Severity | Resolution |
|-------|--------|----------|------------|
| 51 stations have swapped lat/lon | CGWB | High | Coordinate correction applied in `data/processed/cgwb_station_locations.csv`; 8 stations remain unexplained |
| 86.6% of level values are negative | CGWB | High | Sign convention ambiguous — documented as UNVERIFIED |
| RL_MS field is 100% NaN | CGWB | High | Cannot convert depth to elevation |
| Max gap 245 days | CGWB | Medium | Data is not continuous |
| Only 28 stations have ≥1 monsoon season ≥80% complete | CGWB | High | Insufficient for train/validation/test split with monsoon in test |
| Only 3 stations have ≥2 monsoon seasons ≥80% complete | CGWB | High | Insufficient for robust validation |
| 0 stations have ≥3 monsoon seasons ≥80% complete | CGWB | Critical | No station supports train/val/test split with monsoon in test period |

### 7.2 Data Quality Rules

1. **No fabricated data** — All data must come from verified sources with provenance records
2. **No synthetic data in production** — Synthetic data is used only in test fixtures
3. **Checksum validation** — All downloaded files must match their provenance checksums
4. **CRS documentation** — All spatial outputs must record their CRS
5. **Missing data documentation** — Missing values must be documented, not silently imputed

---

## 8. Data Access Code Examples

### 8.1 IMD Client

```python
from src.data_acquisition.imd_client import IMDClient

client = IMDClient(data_dir="data/raw/imd/", var_type="rain")
client.open_local(start_year=2021, end_year=2022)
data = client.fetch()
```

### 3. NASA POWER Client

```python
from src.data_acquisition.nasa_power_client import NASAPowerClient

client = NASAPowerClient(data_dir="data/raw/nasa_power/")
data = client.fetch(
    latitude=31.09,
    longitude=77.181,
    start_date="20210101",
    end_date="20221231",
    parameters=["PRECTOTCORR", "EVPTRNS", "T2M"]
)
```

### 3. CGWB Client

```python
from src.data_acquisition.cgwb_client import CGWBClient

client = CGWBClient(data_dir="data/raw/cgwb/")
client.ingest_file(file_path="data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv")
data = client.query(station_id="some_station_id")
```

---

## 9. Data Dictionary Summary

| Source | Primary Variable | Units | Temporal Resolution | Spatial Resolution | Status |
|--------|-----------------|-------|---------------------|--------------------|--------|
| IMD | Rainfall | mm/day | Daily | ~25 km grid | Verified, downloaded |
| NASA POWER | Evapotranspiration | mm/day | Daily | Point | Verified, downloaded |
| Bhuvan NRSC | Land use | Classification code | Annual (2021) | Raster | Verified, downloaded |
| CGWB | Groundwater level | m (below ground) | 6-hourly | Point stations | Verified, downloaded |
| India Water Portal | Village boundary | Vector polygon | Census 2011 | Vector polygon | Verified, downloaded |
| SRTM DEM | Elevation | m | Single epoch | ~30 m grid | Not downloaded |
| NBSS&LUP | Soil type | Classification code | Various | Vector polygon | Not downloaded |

---

## 10. References

- IMD: https://mausam.imd.gov.in/
- NASA POWER: https://power.larc.nasa.gov/
- Bhuvan NRSC: https://bhuvan.nrsc.gov.in/
- CGWB: https://cgwb.gov.in/
- India Water Portal: https://indiawaterportal.org/
- SRTM: https://earthexplorer.usgs.gov/
- NBSS&LUP: https://bhoomigeoportal-nbsslup.in/