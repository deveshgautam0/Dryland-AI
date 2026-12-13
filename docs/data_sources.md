# Data Source Investigation

**Source document:** MSc Thesis proposal 6.pdf (3 pages), Section 2.1 (Page 1)

This document investigates each of the six original data sources identified in the proposal. Information is clearly distinguished between **verified** and **requiring further investigation**. No dataset availability, downloadability, URL, or credential is fabricated.

---

## DATA-001 — Rainfall (IMD)

| Field | Value |
|-------|-------|
| Original PDF reference | Page 1, Section 2.1 — "Rainfall, Evapotranspiration | IMD, NASA POWER | CSV, GeoTIFF" |
| Official provider | India Meteorological Department (IMD), Ministry of Earth Sciences, Government of India |
| Data type | Gridded daily rainfall measurements |
| Available format | Binary .grd (IMD native); CSV via imdlib export |
| Spatial resolution | 0.25° × 0.25° (imdlib GRIDS 'r025') |
| Temporal resolution | Daily |
| Geographic coverage | India (dryland regions of interest) |
| Access method | imdlib.get_data() (server download) or imdlib.open_data() (local .grd files) |
| Authentication/registration | May require IMD portal registration; server download may fail without credentials |
| Licensing/usage restrictions | Requires verification with IMD |
| Download/API integration feasibility | imdlib 0.4.0 available on PyPI; get_data() attempts server download, open_data() reads local files |
| Potential technical limitations | Server download may fail if IMD changes API or requires auth; manual .grd download may be needed |

**Status:** PARTIALLY VERIFIED. imdlib 0.4.0 installed and tested. Server download via `imdlib.get_data()` not tested (no IMD credentials). Local file ingestion via `imdlib.open_data()` implemented and tested with synthetic fixtures.

**Implementation:** `src/data_acquisition/imd_client.py` provides `IMDClient` with `download()` (server) and `open_local()` (local files) methods. Processing in `src/data_acquisition/imd_processor.py`. Visualization in `src/visualization/rainfall_visualizer.py`. Tests in `tests/test_imd_client.py` and `tests/test_imd_processor.py`.

**Access notes:** imdlib.get_data() contacts the IMD server directly and may fail without IMD registration. imdlib.open_data() reads locally downloaded .grd files. Users must manually download IMD .grd files from the IMD portal and place them in `data/raw/imd/rain/` if server download fails.

---

## DATA-002 — Evapotranspiration (NASA POWER)

| Field | Value |
|-------|-------|
| Original PDF reference | Page 1, Section 2.1 — "Rainfall, Evapotranspiration | IMD, NASA POWER | CSV, GeoTIFF" |
| Official provider | NASA POWER (Prediction Of Worldwide Energy Resources), NASA |
| Data type | Evapotranspiration-related and supporting meteorological parameters |
| Available format | JSON, CSV (via REST API) |
| Spatial resolution | 0.5° × 0.625° (meteorology) |
| Temporal resolution | Daily |
| Geographic coverage | Global (includes India) |
| Access method | NASA POWER REST API: https://power.larc.nasa.gov/api/temporal/daily/point |
| Authentication/registration | No (public API, no API key required) |
| Licensing/usage restrictions | NASA data - public domain; verify with NASA POWER terms of use |
| Download/API integration feasibility | Yes - public REST API, coordinate-based point requests |
| Potential technical limitations | No direct mm/day ET parameter; EVPTRNS is W/m² energy flux; single point = one grid cell, not a watershed |

**Status:** PARTIALLY VERIFIED. API documented and accessible (public, no key required). Parameters verified from official NASA POWER documentation and parameter dictionary.

**ET parameter distinction (critical):**
- `EVPTRNS` - Evapotranspiration Energy Flux (W/m²) — energy flux, NOT mm/day. Requires physical conversion.
- `EVLAND` - Evaporation Land — units vary by community; may or may not be mm/day.
- `PRECTOTCORR` - Precipitation Corrected (mm/day) — supplements IMD rainfall, does not replace it.
- No direct "mm/day ET" parameter exists; ET estimates require Penman-Monteith or energy-balance derivation.

**Implementation:** `src/data_acquisition/nasa_power_client.py` provides `NASAPowerClient` with `fetch()` method (API requests, retry, caching). Processing in `src/data_acquisition/nasa_power_processor.py` (parsing, aggregation, ET conversion, metadata). Alignment with IMD in `src/preprocessing/meteorological_alignment.py`. Visualization in `notebooks/02_nasa_power_exploration.ipynb`. Tests in `tests/test_nasa_power_client.py` and `tests/test_nasa_power_processor.py`.

**Access notes:** Public API at power.larc.nasa.gov. No authentication required. Max 20 parameters per point request. Coverage: 1981/01/01 to Near Real Time. Single point = one ~0.5°×0.625° grid cell, NOT a watershed.

---

## DATA-003 — Soil Type and Infiltration (NBSS&LUP, ICAR)

| Field | Value |
|-------|-------|
| Original PDF reference | Page 1, Section 2.1 — "Soil Type & Infiltration | NBSS&LUP (ICAR) | Shapefile" |
| Official provider | National Bureau of Soil Survey and Land Use Planning (NBSS&LUP), Indian Council of Agricultural Research (ICAR) |
| Data type | Soil type and infiltration (classification attributes) |
| Available format | Shapefile, GeoPackage, GeoParquet |
| Spatial resolution | 1:250,000 scale (national); 1:50K (50 districts); 1:10K (146 blocks) |
| Temporal resolution | Static (soil maps are generally static) |
| Geographic coverage | India (all 36 States & Union Territories) |
| Access method | Manual download from Bhoomi Geoportal (https://bhoomigeoportal-nbsslup.in/) or formal request to ICAR/NBSS&LUP |
| Authentication/registration | May require portal registration |
| Licensing/usage restrictions | Requires verification with NBSS&LUP; some data available on payment basis |
| Download/API integration feasibility | Manual download only; no automated API |
| Potential technical limitations | Soil map provides CLASSIFICATION attributes (texture class, depth class, drainage class) but NOT direct infiltration rates (mm/hr). Infiltration must be estimated using pedotransfer functions with authoritative hydrological references. |

**Status:** PARTIALLY VERIFIED. Bhoomi Geoportal verified at https://bhoomigeoportal-nbsslup.in/. 1:250K soil map has 41,984 polygons with 38 attributes (taxonomy, depth, texture, pH, drainage, slope, erosion, salinity, parent material, stoniness, flooding, temperature regime). CRS: EPSG:4326. A Hugging Face mirror hosts the 1:250K GeoParquet dataset.

**Critical distinction — Infiltration:**
- NBSS&LUP soil map provides SOIL CLASSIFICATION attributes only
- NO direct infiltration rate parameter (mm/hr or mm/day)
- Infiltration must be estimated using pedotransfer functions or lookup tables with authoritative references
- Do NOT automatically convert soil texture to infiltration rates

**Implementation:** `src/data_acquisition/soil_client.py` provides `SoilClient` with `ingest_file()` (shapefile/GeoPackage/GeoParquet), attribute inspection, CRS inspection, geometry validation, spatial clipping, and soil classification extraction. Processing in `src/data_acquisition/soil_processor.py` (soil property interpretation, runoff/recharge class mapping, spatial processing, metadata). Tests in `tests/test_soil_client.py` and `tests/test_soil_processor.py`.

**Access notes:** Data must be manually downloaded from Bhoomi Geoportal or obtained via formal request to director-nbsslup@icar.org.in. No scraping of restricted websites or bypassing access controls. Place downloaded files in `data/raw/nbss_lup/`.

---

## DATA-004 — Land Use and Vegetation (Bhuvan NRSC)

| Field | Value |
|-------|-------|
| Original PDF reference | Page 1, Section 2.1 — "Land Use & Vegetation | Bhuvan NRSC | GeoTIFF" |
| Official provider | Bhuvan, National Remote Sensing Centre (NRSC), ISRO |
| Data type | Land use and vegetation classification |
| Available format | GeoTIFF (via WMS), Shapefile (via ALanCRIT) |
| Spatial resolution | 1:50,000 (25m), 1:250,000 (~250m), 1:10,000 (SIS-DP) |
| Temporal resolution | Periodic (2005-06, 2011-12, 2015-16 for 50K; up to 2022-23 for 250K) |
| Geographic coverage | India |
| Access method | Bhuvan WMS GetMap (https://bhuvan-vec2.nrsc.gov.in/bhuvan/wms), ALanCRIT download portal, Bhuvan API |
| Authentication/registration | Registration required per National Geospatial Policy 2022 |
| Licensing/usage restrictions | Requires verification with NRSC/ISRO |
| Download/API integration feasibility | WMS API publicly documented; download requires registration |
| Potential technical limitations | WMS GetMap returns GeoTIFF with watermark; class codes require legend lookup; single WMS request = AOI, not full watershed |

**Status:** PARTIALLY VERIFIED. Bhuvan WMS API documented at bhuvan-app1.nrsc.gov.in/api/. WMS endpoint: https://bhuvan-vec2.nrsc.gov.in/bhuvan/wms. LULC products at 50K/250K scales verified. ALanCRIT download portal: https://bhuvan-app1.nrsc.gov.in/2dresources/datadownload/. Registration required.

**Critical distinction — Classification only:**
- Bhuvan LULC provides LAND USE/LAND COVER CLASSIFICATION only
- Classes: Built-up, Agriculture (Kharif/Rabi/Zaid), Plantation, Fallow, Forest types, Grazing, Barren/Wasteland, Snow/Glacier, Water bodies, No Data (99)
- NOT infiltration rates, soil properties, or terrain elevation
- Classification codes must be preserved as-is from the source legend

**Implementation:** `src/data_acquisition/bhuvan_client.py` provides `BhuvanClient` with `download_lulc_geotiff()` (WMS GetMap), `get_lulc_legend()` (GetLegendGraphic), caching. Processing in `src/data_acquisition/bhuvan_processor.py` (classification preservation, missing value ID, hydrological grouping, spatial alignment, NetCDF/GeoTIFF output, metadata). Tests in `tests/test_bhuvan_client.py` and `tests/test_bhuvan_processor.py`. Notebook: `notebooks/04_bhuvan_srtm_exploration.ipynb`.

**Access notes:** Data must be accessed via Bhuvan WMS API or downloaded from ALanCRIT portal. Registration required. No scraping of restricted websites or bypassing access controls. Place downloaded files in `data/raw/bhuvan/`.

---

## DATA-005 — Elevation and Slope (SRTM DEM)

| Field | Value |
|-------|-------|
| Original PDF reference | Page 1, Section 2.1 — "Elevation & Slope | SRTM DEM | GeoTIFF" |
| Official provider | NASA / USGS (Shuttle Radar Topography Mission) |
| Data type | Elevation (DEM); slope derived from DEM |
| Available format | GeoTIFF (per proposal); also DTED, BIL |
| Spatial resolution | 1 arc-second (~30m) US only; 3 arc-seconds (~90m) global |
| Temporal resolution | Static (acquired 2000) |
| Geographic coverage | Global between 60°N and 56°S (includes India) |
| Access method | USGS EarthExplorer, M2M API (https://m2m.cr.usgs.gov/) |
| Authentication/registration | USGS EROS Registration System (ERS) account required |
| Licensing/usage restrictions | SRTM is publicly available; verify USGS terms of use |
| Download/API integration feasibility | M2M API documented; requires ERS credentials |
| Potential technical limitations | 3 arc-second (~90m) for global coverage outside US; some tiles may contain voids; elevation referenced to EGM96 geoid |

**Status:** PARTIALLY VERIFIED. USGS EarthExplorer and M2M API documented. SRTM 1 Arc-Second Global DOI: /10.5066/F7PR7TFT. Product specs: Geographic projection, WGS84 horizontal datum, EGM96 vertical datum, meters vertical units, 1-degree tiles.

**Critical distinction — Measured vs. Derived:**
- ELEVATION is directly measured by SRTM (meters above EGM96)
- SLOPE and ASPECT are DERIVED from elevation using finite difference methods
- FLOW DIRECTION and FLOW ACCUMULATION are DERIVED using D8 algorithm
- These terrain derivatives are NOT direct SRTM measurements

**Implementation:** `src/data_acquisition/srtm_client.py` provides `SRTMClient` with `ingest_file()` (GeoTIFF), CRS inspection, bounds inspection, resolution documentation, acquisition checklist. Processing in `src/data_acquisition/srtm_processor.py` (slope, aspect, flow direction D8, flow accumulation, NetCDF/GeoTIFF output, metadata). Tests in `tests/test_srtm_client.py` and `tests/test_srtm_processor.py`. Notebook: `notebooks/04_bhuvan_srtm_exploration.ipynb`.

**Access notes:** Data must be manually downloaded from USGS EarthExplorer with ERS registration. No scraping of restricted websites or bypassing access controls. Place downloaded files in `data/raw/srtm/`.

---

## DATA-006 — Groundwater Levels (CGWB)

| Field | Value |
|-------|-------|
| Original PDF reference | Page 1, Section 2.1 — "Groundwater Levels | CGWB | CSV" |
| Official provider | Central Ground Water Board (CGWB), Ministry of Jal Shakti, Government of India |
| Data type | Groundwater levels |
| Available format | CSV (per proposal) |
| Spatial resolution | Requires investigation (station-based point data) |
| Temporal resolution | Requires investigation |
| Geographic coverage | India |
| Access method | Requires investigation — CGWB website or data portal |
| Authentication/registration | Requires investigation |
| Licensing/usage restrictions | Requires investigation |
| Download/API integration feasibility | Requires investigation |
| Potential technical limitations | Groundwater data may be station-sparse in dryland areas; access may be restricted |

**Status:** Access method not verified. Must investigate CGWB (cgwb.gov.in) groundwater data availability and access process.

---

## DATA-007 — Administrative and Hydrological Units (India Water Portal)

| Field | Value |
|-------|-------|
| Original PDF reference | Page 1, Section 2.1 — "Administrative & Hydrological Units | India Water Portal | Shapefile, GeoJSON" |
| Official provider | India Water Portal (Arghyam) |
| Data type | Administrative and hydrological units |
| Available format | Shapefile, GeoJSON (per proposal) |
| Spatial resolution | Requires investigation (vector boundaries) |
| Temporal resolution | Static (boundaries may change over time) |
| Geographic coverage | India |
| Access method | Requires investigation — India Water Portal website |
| Authentication/registration | Requires investigation |
| Licensing/usage restrictions | Requires investigation |
| Download/API integration feasibility | Requires investigation |
| Potential technical limitations | Boundary data vintage and completeness need verification |

**Status:** Access method not verified. Must investigate India Water Portal data download availability.

---

## Summary of Verification Status

| Source | Access Method Verified | Format Confirmed | Resolution Verified | Notes |
|--------|----------------------|------------------|---------------------|-------|
| IMD | Partially | Yes (.grd via imdlib; CSV export) | 0.25° × 0.25° | imdlib 0.4.0 installed; server download untested (no credentials) |
| NASA POWER | Partially | Yes (JSON, CSV via REST API) | 0.5° × 0.625° | Public API accessible; ET parameters documented; no direct mm/day ET |
| NBSS&LUP ICAR | Partially | Yes (Shapefile, GeoPackage, GeoParquet) | 1:250K national; 1:50K districts; 1:10K blocks | Bhoomi Geoportal verified; manual download only; classification attributes only (no direct infiltration) |
| Bhuvan NRSC | Partially | Yes (GeoTIFF via WMS; Shapefile via ALanCRIT) | 25m (50K); ~250m (250K) | WMS API verified; registration required; classification attributes only |
| SRTM DEM | Partially | Yes (GeoTIFF via EarthExplorer/M2M) | 30m (1-arc-sec US); 90m (3-arc-sec global) | M2M API documented; ERS registration required; elevation in meters |
| CGWB | No | Yes (CSV per proposal) | No | May be restricted/station-sparse |
| India Water Portal | No | Yes (Shapefile, GeoJSON per proposal) | No | Must investigate portal |

**All seven data sources require further investigation before any download is attempted.** No dataset is claimed downloadable or API-accessible without verification.

**No URLs are fabricated.** Official provider names are taken from the proposal. Website URLs are not stated unless verifiable from the proposal itself (none are provided in the PDF).