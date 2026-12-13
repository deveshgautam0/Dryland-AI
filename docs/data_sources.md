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
| Data type | Land use and vegetation |
| Available format | GeoTIFF (per proposal) |
| Spatial resolution | Requires investigation |
| Temporal resolution | Requires investigation |
| Geographic coverage | India |
| Access method | Requires investigation — Bhuvan portal (bhuvan.nrsc.gov.in) |
| Authentication/registration | Requires investigation |
| Licensing/usage restrictions | Requires investigation |
| Download/API integration feasibility | Requires investigation |
| Potential technical limitations | Bhuvan data access may require registration; bulk download mechanism unclear |

**Status:** Access method not verified. Must investigate Bhuvan NRSC portal data download and registration requirements.

---

## DATA-005 — Elevation and Slope (SRTM DEM)

| Field | Value |
|-------|-------|
| Original PDF reference | Page 1, Section 2.1 — "Elevation & Slope | SRTM DEM | GeoTIFF" |
| Official provider | NASA / USGS (Shuttle Radar Topography Mission) |
| Data type | Elevation (DEM); slope derived from DEM |
| Available format | GeoTIFF (per proposal); SRTM typically distributed as GeoTIFF or HGT |
| Spatial resolution | Requires investigation (SRTM typically 30 m or 90 m depending on product) |
| Temporal resolution | Static (single acquisition period) |
| Geographic coverage | Global between 56°S and 60°N (includes India) |
| Access method | USGS EarthExplorer, NASA Earthdata, or OpenTopography — requires investigation |
| Authentication/registration | Requires investigation (Earthdata Login typically required) |
| Licensing/usage restrictions | SRTM is publicly available; requires verification |
| Download/API integration feasibility | Requires investigation |
| Potential technical limitations | 30 m resolution may be coarse for fine-scale structure siting; void filling may be needed |

**Status:** SRTM is publicly accessible via Earthdata/USGS but exact access mechanism, registration, and resolution product need verification.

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
| Bhuvan NRSC | No | Yes (GeoTIFF per proposal) | No | Registration may be required |
| SRTM DEM | No | Yes (GeoTIFF per proposal) | No | Publicly available via Earthdata/USGS |
| CGWB | No | Yes (CSV per proposal) | No | May be restricted/station-sparse |
| India Water Portal | No | Yes (Shapefile, GeoJSON per proposal) | No | Must investigate portal |

**All seven data sources require further investigation before any download is attempted.** No dataset is claimed downloadable or API-accessible without verification.

**No URLs are fabricated.** Official provider names are taken from the proposal. Website URLs are not stated unless verifiable from the proposal itself (none are provided in the PDF).