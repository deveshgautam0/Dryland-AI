# Data Acquisition Log — Prompt 28

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Study Area: Shimla, Himachal Pradesh
Analysis Period: 2021-01-01 to 2022-12-31
Date: 2026-12-15

## Acquisition Results Summary

| # | Source | Variable | Access Method Used | Result | File Path | Reason if Not Obtained |
|---|--------|----------|-------------------|--------|-----------|------------------------|
| 1 | NASA POWER | Rainfall, ET, Temperature | Public REST API (https://power.larc.nasa.gov/api/temporal/daily/point) | OBTAINED | data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json | — |
| 2 | IMD (India Meteorological Department) | Gridded daily rainfall | imdlib.get_data() via imdlib 0.4.0 | OBTAINED | data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc | — |
| 3 | SRTM DEM (NASA/USGS) | Elevation | USGS M2M API; OpenTopography API | NOT OBTAINED | — | USGS M2M requires ERS registration; OpenTopography requires API key |
| 4 | CGWB (Central Ground Water Board) | Groundwater levels | NWIC CKAN API → direct CSV download | OBTAINED | data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv | — |
| 5 | Bhuvan NRSC (ISRO) | Land Use/Land Cover | WMS GetMap (https://bhuvan-vec2.nrsc.gov.in/bhuvan/wms) | OBTAINED | data/raw/bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif | — |
| 6 | NBSS&LUP (ICAR) | Soil type/infiltration | Bhoomi Geoportal manual download | NOT OBTAINED | — | Requires portal registration; some data on payment basis; no automated API |
| 7 | India Water Portal / NWIC | Village boundaries | NWIC CKAN API → direct ZIP download | OBTAINED | data/raw/india_water_portal/hp_village_boundary_geojson.zip | — |

## Detailed Source Records

### 1. NASA POWER — OBTAINED

- **Access method:** Public REST API, no authentication required
- **URL:** https://power.larc.nasa.gov/api/temporal/daily/point?latitude=31.0896&longitude=77.1806&start=20210101&end=20221231&parameters=PRECTOTCORR,EVPTRNS,T2M,T2M_MAX,T2M_MIN,RH2M,WS2M&community=AG&format=JSON
- **File:** data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json
- **SHA-256:** 7a87d86b19e4991573d22df36245aa7cf4d250f39a8aa188358172a5e7f55679
- **Parameters:** PRECTOTCORR (mm/day), EVPTRNS (MJ/m²/day), T2M/T2M_MAX/T2M_MIN (°C), RH2M (%), WS2M (m/s)
- **Temporal coverage:** 2021-01-01 to 2022-12-31 (730 daily time steps)
- **Spatial coverage:** Single point at 31.0896°N, 77.1806°E, elevation 897.65 m
- **Source model:** MERRA-2 / POWER (NASA)
- **Provenance sidecar:** data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json.provenance.json

### 2. IMD Rainfall — OBTAINED

- **Access method:** imdlib.get_data(var_type='rain', start_yr=2021, end_yr=2022, file_dir='/tmp/imd_test') via imdlib 0.4.0
- **Source server:** https://imdpune.gov.in/
- **Files downloaded:** Rainfall_ind2021_rfp25.grd, Rainfall_ind2022_rfp25.grd (25 MB each)
- **Processing:** Extracted Shimla region (lat 30.75–31.50, lon 76.75–77.50) using xarray, combined into single NetCDF
- **File:** data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc
- **SHA-256:** 2218b6933d6ee350bc384d0eecb8187194073e4875010c48345d386faa9bbe70
- **Parameters:** rain (mm/day)
- **Temporal coverage:** 2021-01-01 to 2022-12-31 (730 daily time steps)
- **Spatial coverage:** 4×4 grid cells around Shimla (lat 30.75–31.50, lon 76.75–77.50 at 0.25° resolution)
- **Valid values:** 11,680, range 0.00–139.33 mm/day, mean 3.28 mm/day, 0 NaN values
- **Provenance sidecar:** data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc.provenance.json

### 3. SRTM DEM — NOT OBTAINED

- **Attempted access methods:**
  1. USGS EarthExplorer M2M API (https://m2m.cr.usgs.gov/) — Requires USGS EROS Registration System (ERS) account; no credentials available
  2. OpenTopography Global DEM API (https://portal.opentopography.org/API/globaldem) — Returns HTTP 401: "API Key required for access"
  3. Direct USGS tile download (https://e4ftl01.cr.usgs.gov/SRTM1/) — HTTP 404 Not Found
  4. CGIAR-CSI SRTM (https://srtm.csi.cgiar.org/) — WordPress site, no direct tile download directory
- **Result:** NOT OBTAINED
- **Manual instructions:** See docs/data/manual_download_instructions.md

### 3. CGWB Groundwater — OBTAINED

- **Access method:** NWIC CKAN API package_show → direct CSV download
- **Dataset:** Ground Water Level (Telemetry - Hourly), Himachal Pradesh Department
- **URL:** https://nwdp.nwic.gov.in/dataset/34569d56-6e8c-4ff5-a329-75c5f45bceb9/resource/b1764106-1003-4d0b-abab-364db83b09e8/download/gwl_tel_6_hourly_himachal_pradesh_hp_2021_2025.csv
- **File:** data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv
- **SHA-256:** c3bdb56a6e26a2cd32184db0ec60b802d2bf471a825aeab8a1b2228d5701c252
- **Format:** CSV, 2.6 MB
- **Parameters:** Station, Agency, State, District, Tehsil, Block, Village, River, Basin, Latitude, Longitude, RL_MSL, Data Acquisition Time, water level (m)
- **Temporal coverage:** 2021-01-01 to 2025-12-31 (6-hourly telemetry)
- **Spatial coverage:** Himachal Pradesh observation wells
- **Provenance sidecar:** data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv.provenance.json

### 5. Bhuvan NRSC LULC — OBTAINED

- **Access method:** WMS GetMap request to https://bhuvan-vec2.nrsc.gov.in/bhuvan/wms
- **Layer:** sisdpv2:HP_Shimla_lulc_v2 (Shimla district LULC v2)
- **File:** data/raw/bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif
- **SHA-256:** bfb714dd1ebe25d93c6aa74a181cd711ab0fe4eeba1eed40a5313880eb5e85d3
- **Format:** GeoTIFF, 1.9 MB
- **Spatial coverage:** lat 30.75–31.50, lon 76.75–77.50 (EPSG:4326)
- **Temporal coverage:** SISDP Phase 2, approximately 2016–2019
- **Provenance sidecar:** data/raw/bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif.provenance.json

### 6. NBSS&LUP Soil — NOT OBTAINED

- **Access method:** Bhoomi Geoportal (https://bhoomigeoportal-nbsslup.in/) — manual download only, no automated API
- **Reason:** Requires portal registration; some data available on payment basis; no programmatic download method available
- **Manual instructions:** See docs/data/manual_download_instructions.md

### 7. India Water Portal / NWIC Village Boundaries — OBTAINED

- **Access method:** NWIC CKAN API package_show → direct ZIP download
- **Dataset:** Village Boundary
- **URL:** https://nwdp.nwic.gov.in/dataset/9bad17f2-9d88-428d-98ad-831ef01ae2e4/resource/5e83ba19-b3bc-4dbc-be5f-33b0d229b1b3/download/vb_soi_hp_geojson.zip
- **File:** data/raw/india_water_portal/hp_village_boundary_geojson.zip (13 MB, contains vb_soi_hp.GeoJSON 87 MB)
- **SHA-256:** cadd31323e477e1e0dae317bb6d20101d86dbace87d0138966cde0bf6e07da2a
- **Format:** ZIP containing GeoJSON
- **Parameters:** village boundary polygon, village name, district, tehsil
- **Spatial coverage:** Himachal Pradesh village boundaries
- **Provenance sidecar:** data/raw/india_water_portal/hp_village_boundary_geojson.zip.provenance.json

## Files Not Obtained — Manual Download Instructions

See docs/data/manual_download_instructions.md for SRTM DEM and NBSS&LUP soil data.

## Files in data/raw/

| File | Size | Source | Provenance Sidecar | verified_real |
|------|------|--------|-------------------|---------------|
| data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json | ~10 MB | NASA POWER | ✅ | false |
| data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc | 97 KB | IMD | ✅ | false |
| data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv | 2.6 MB | CGWB | ✅ | false |
| data/raw/bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif | 1.9 MB | Bhuvan NRSC | ✅ | false |
| data/raw/india_water_portal/hp_village_boundary_geojson.zip | 13 MB | India Water Portal | ✅ | false |

All `verified_real` flags are currently false pending Step 4 verification checks.
