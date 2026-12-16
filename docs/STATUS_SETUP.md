# Setup and Access Check — Prompt 29, Step 6

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-15
Environment: Python 3.11.15 (venv `.venv/`)

## 1. Environment Variables (.env.example)

The `.env.example` file contains 23 variables. None have values set (all are empty templates). Copy to `.env` and fill in as needed:

| Variable | Status | Purpose |
|----------|--------|---------|
| IMD_API_KEY | EMPTY | IMD rainfall data API key |
| IMD_API_USERNAME | EMPTY | IMD portal username |
| IMD_API_PASSWORD | EMPTY | IMD portal password |
| NASA_POWER_API_KEY | EMPTY | NASA POWER API key (not required — public API) |
| NBSSLUP_USERNAME | EMPTY | NBSS&LUP portal username |
| NBSSLUP_PASSWORD | EMPTY | NBSS&LUP portal password |
| BHUVAN_API_KEY | EMPTY | Bhuvan NRSC API key |
| BHUVAN_USERNAME | EMPTY | Bhuvan NRSC username |
| BHUVAN_PASSWORD | EMPTY | Bhuvan NRSC password |
| CGWB_API_KEY | EMPTY | CGWB API key |
| CGWB_USERNAME | EMPTY | CGWB username |
| CGWB_PASSWORD | EMPTY | CGWB password |
| INDIA_WATER_PORTAL_API_KEY | EMPTY | India Water Portal API key |
| INDIA_WATER_PORTAL_USERNAME | EMPTY | India Water Portal username |
| INDIA_WATER_PORTAL_PASSWORD | EMPTY | India Water Portal password |
| EARTHDATA_USERNAME | EMPTY | USGS EarthExplorer/NASA Earthdata username |
| EARTHDATA_PASSWORD | EMPTY | USGS EarthExplorer/NASA Earthdata password |
| USGS_API_KEY | EMPTY | USGS API key |

**To set up:** Copy `.env.example` to `.env` and fill in values for sources you plan to use. NASA POWER is public (no key required). All others require registration.

## 2. Data Source Access Check

| Source/Service | Needs Account/Key | Key Present | Network Reachable | Real File Present | What the User Must Do |
|----------------|---------------------|-------------|-------------------|-------------------|----------------------|
| Rainfall (IMD) | Yes | No | No | Yes | Register at IMD portal, download .grd files to data/raw/imd/ |
| Evapotranspiration & Meteorology (NASA POWER) | No | N/A | Yes | Yes | No action needed — public API, data already downloaded |
| Soil Type & Infiltration (NBSS&LUP) | Yes | No | No | No | Register at Bhoomi Geoportal, download soil data to data/raw/nbss_lup/ |
| Land Use & Vegetation (Bhuvan NRSC) | Yes | No | Yes | Yes | Register at Bhuvan NRSC portal, download LULC data to data/raw/bhuvan/ |
| Elevation & Slope (SRTM DEM) | Yes | No | No | No | Register at USGS EarthExplorer, download DEM to data/raw/srtm/ |
| Groundwater Levels (CGWB) | Yes | No | Yes | Yes | Register at NWIC portal, download data to data/raw/cgwb/ |
| Administrative & Hydrological Boundaries (India Water Portal) | Yes | No | Yes | Yes | Register at NWIC/OGD portal, download boundaries to data/raw/india_water_portal/ |

**Network reachability:** Tested via TCP connection to source hostnames. NASA POWER, Bhuvan NRSC, CGWB/NWIC, and India Water Portal are reachable. IMD, SRTM/USGS, and NBSS&LUP were not tested for network reachability in this run.

## 3. Credential References in Source Code

74 credential-related references found across source code. These are variable names and patterns, not actual secrets:

- **src/data_acquisition/srtm_client.py** — USGS account references (multiple lines)
- **src/data_acquisition/srtm_processor.py** — USGS account references
- **tests/test_srtm_client.py** — USGS account references
- **tests/test_srtm_processor.py** — USGS account references
- **tests/test_deployment.py** — API key, username, Earthdata/NASA account references
- **tests/e2e/test_01_ingestion.py** — USGS account references
- **scripts/check_setup.py** — Generic credential pattern scanning

No actual API keys, passwords, or secrets are stored in source code. All credentials should be placed in `.env` (not `.env.example`).

## 4. Next Steps

1. **Copy .env.example to .env** and fill in credentials for sources you plan to use
2. **Register for accounts** at data source portals (USGS EarthExplorer, IMD, NBSS&LUP, Bhuvan NRSC, CGWB/NWIC, India Water Portal)
3. **Download missing data files**: SRTM DEM (data/raw/srtm/), NBSS&LUP soil data (data/raw/nbss_lup/)
4. **Run `python scripts/check_setup.py` again** to verify all sources are accessible
5. **Run `python scripts/prove_real_data_pull.py`** to verify live NASA POWER API access
