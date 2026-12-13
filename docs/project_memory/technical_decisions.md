# Technical Decisions

## Programming Languages
- **Python 3.11** — primary language for all data acquisition, processing, modeling, simulation, and visualization
- **Java 11+** — only if Apache Jena or RDF4J selected for ontology triple store (TD-007, unresolved)
- **JavaScript** — only if CesiumJS or Kepler.gl selected for 3D visualization (TD-012, unresolved)

## Frameworks and Libraries (Core — installed)
| Library | Version | Purpose |
|---------|---------|---------|
| numpy | 2.4.6 | Numerical computing |
| pandas | 3.1.2 | Data manipulation |
| xarray | 2026.9.0 | Labeled multi-dimensional arrays |
| netCDF4 | 1.7.5.1 | NetCDF file I/O |
| rasterio | 1.4.4 | GeoTIFF raster I/O |
| scipy | 1.17.1 | Scientific computing |
| matplotlib | 3.11.2 | Plotting |
| scikit-learn | (in requirements.txt) | ML models (RF, DT) |
| xgboost | (in requirements-optional.txt) | Gradient boosting |
| tensorflow | (in requirements-optional.txt) | LSTM, GRU, CNN |
| rdflib | (in requirements.txt) | RDF handling |
| requests | (in requirements.txt) | HTTP API client |
| pydantic | 2.14.4 | Config validation |
| python-dotenv | (in requirements.txt) | Environment variables |
| pytest | 9.2.0 | Testing |
| jupyter | (in requirements-optional.txt) | Notebooks |
| streamlit | (in requirements-optional.txt) | Dashboard (TD-011) |
| imdlib | 0.4.0 | IMD gridded rainfall data |
| geopandas | 1.2.1 | Vector geospatial data (NBSS&LUP, India Water Portal ingestion) |
| shapely | 2.2.0 | Geometric operations |
| pyogrio | 0.13.0 | Vector file I/O backend for geopandas |
| fiona | 1.10.1 | Vector file I/O backend for geopandas |
| pyarrow | 26.0.1 | Parquet file support |

## Library Versions (Optional — not installed)
| Library | Version | Purpose |
|---------|---------|---------|
| tensorflow | >=2.15,<2.17 | Deep learning (LSTM, GRU, CNN) |
| torch | >=2.1,<2.4 | Alternative deep learning |
| torch-geometric | — | PyTorch Geometric (per proposal Page 2) |
| xgboost | >=2.0,<3.0 | Gradient boosting |
| streamlit | >=1.28,<2.0 | Dashboard |
| jupyter | >=1.0,<2.0 | Notebooks |
| plotly | >=5.0,<6.0 | Interactive plotting |

## Data Formats
| Data Type | Format | Location |
|-----------|--------|----------|
| IMD rainfall (raw) | .grd binary | data/raw/imd/ |
| IMD rainfall (processed) | NetCDF, CSV, GeoTIFF | data/processed/imd/ |
| NASA POWER (raw) | JSON | data/raw/nasa_power/ |
| NASA POWER (processed) | CSV, NetCDF | data/processed/nasa_power/ |
| NBSS&LUP soil (raw) | Shapefile, GeoPackage, GeoParquet | data/raw/nbss_lup/ |
| NBSS&LUP soil (processed) | GeoPackage, CSV, NetCDF | data/processed/nbss_lup/ |
| Bhuvan LULC (raw) | GeoTIFF via WMS | data/raw/bhuvan/ |
| Bhuvan LULC (processed) | NetCDF, GeoTIFF | data/processed/bhuvan/ |
| SRTM DEM (raw) | GeoTIFF via EarthExplorer | data/raw/srtm/ |
| SRTM DEM (processed) | NetCDF, GeoTIFF | data/processed/srtm/ |
| CGWB groundwater (raw) | CSV via NWIC/CGWB | data/raw/cgwb/ |
| CGWB groundwater (processed) | NetCDF, CSV | data/processed/cgwb/ |
| India Water Portal boundaries (raw) | Shapefile, GeoJSON, KML | data/raw/india_water_portal/ |
| India Water Portal boundaries (processed) | GeoPackage, CSV | data/processed/india_water_portal/ |
| Configuration | YAML | configs/ |
| Environment variables | .env | (not committed) |

## CRS Decisions
- Default CRS: EPSG:4326 (WGS84)
- Target CRS: TBD (TD-004 — spatial resolutions unresolved)
- All spatial outputs must record CRS metadata (development rule 7)
- IMD data: EPSG:4326 (0.25° grid)
- NASA POWER data: EPSG:4326 (0.5° × 0.625° grid)
- NBSS&LUP soil data: EPSG:4326 (1:250K GeoParquet dataset)
- Bhuvan LULC data: EPSG:4326 (WMS GetMap CRS)
- SRTM DEM data: EPSG:4326 (WGS84 horizontal datum)
- CGWB groundwater data: EPSG:4326 (station coordinates in degrees)
- India Water Portal boundary data: EPSG:4326 (GeoJSON/KML/SHP downloads)

## CGWB-Specific Decisions

1. **No automated download** — CGWB data must be manually downloaded from NWIC portal or CGWB website. No scraping of restricted websites.
2. **Genuine measurements** — CGWB provides groundwater level observations from monitoring wells. Values are genuine measurements — never fabricate or substitute with synthetic data.
3. **Station-sparse coverage** — CGWB observation wells may be sparse in dryland areas. Coverage must be verified per watershed.
4. **Units** — Depth to water level in meters below ground level.

## India Water Portal-Specific Decisions

1. **No automated download** — Boundary data must be manually downloaded from NWIC/OGD portal. No scraping of restricted websites.
2. **Boundaries only** — India Water Portal provides administrative and hydrological boundaries only — not groundwater levels or rainfall.
3. **Boundary vintage** — Completeness and vintage must be verified per study area. Watershed boundaries from India-WRIS are at 1:50,000 scale.
4. **License** — NDSAP (National Data Sharing and Accessibility Policy).

## Common Preprocessing Pipeline Decisions

1. **Data categories** — raw, cleaned, derived, synthetic. Synthetic data is clearly marked and never presented as research observations.
2. **CRS** — All spatial data reprojected to EPSG:4326 for consistency.
3. **Spatial alignment** — Rasters aligned via nearest-neighbor (categorical) or bilinear (continuous) resampling. Vectors clipped to common bounding box.
4. **Temporal alignment** — Time series aligned to common time axis using inner or outer join.
5. **Missing data** — Identified but not interpolated. Quality reports document missing data percentage.
6. **Duplicates** — Detected and can be removed with explicit configuration.
7. **Units** — Explicitly documented and validated against expected values.

## Soil-Specific Decisions

1. **No automated download** — NBSS&LUP data must be manually downloaded from Bhoomi Geoportal or obtained via formal request to ICAR/NBSS&LUP. No scraping of restricted websites.
2. **Classification vs. measurement** — NBSS&LUP provides soil classification attributes (texture, depth, drainage classes) but NOT direct infiltration rates. Infiltration must be estimated using pedotransfer functions with authoritative references.
3. **Source values preserved** — Soil classifications are never modified or interpolated.
4. **Runoff/recharge class mapping** — Simplified classification based on texture/depth/drainage; documented as classification only, not measured rates.

## Bhuvan NRSC-Specific Decisions

1. **WMS API access** — Bhuvan LULC accessed via WMS GetMap at https://bhuvan-vec2.nrsc.gov.in/bhuvan/wms. Registration required per NGP 2022. Direct automated download not implemented.
2. **Classification preservation** — LULC class codes (1-16, 99) preserved as integers from Bhuvan legend. NOT modified or interpolated.
3. **No infiltration from LULC** — Bhuvan LULC provides land cover classification only, not infiltration rates or terrain properties.

## SRTM DEM-Specific Decisions

1. **USGS EarthExplorer/M2M API** — SRTM DEM accessed via EarthExplorer with ERS registration. M2M API documented at https://m2m.cr.usgs.gov/. Direct automated download not implemented without credentials.
2. **Measured vs. derived** — Elevation is directly measured (meters above EGM96). Slope, aspect, flow direction, flow accumulation are DERIVED using finite difference and D8 algorithms.
3. **Slope derivation** — Finite difference (Horn's method), output in degrees or percent.
4. **Aspect derivation** — Finite difference, degrees from north (0=N, 90=E, 180=S, 270=W), flat areas = -1.
5. **Flow direction** — D8 algorithm (steepest downslope neighbor), standard ESRI codes (1,2,4,8,16,32,64,128).
6. **Flow accumulation** — D8 upstream cell counting (iterative approach).
7. **Vertical datum** — EGM96; Horizontal datum — WGS84 (EPSG:4326).
- SWEET — water cycles & climate terminology
- GeoSPARQL — spatial reasoning
- SSN/SOSA — sensor data
- AGRIF — agricultural ontology (exact vocabulary TBD — TD-005)
- WaterML — hydrological time-series (version TBD — TD-006)
- Local ontology: DrylandHarvesting.owl (Protégé)

## Database Decisions
- No database planned for current stage
- File-based storage: data/raw/, data/processed/, data/outputs/
- Apache Jena OR RDF4J for RDF triple store (TD-007, unresolved — Stage 2)

## Model Architecture Decisions (Planned — not implemented)
All 8 AI techniques listed in model_config.yaml are marked "unresolved":
- LSTM: architecture TBD (TD-008)
- GRU: architecture TBD (TD-008)
- Random Forest (runoff/recharge): hyperparameters TBD (TD-008)
- XGBoost (runoff/recharge): hyperparameters TBD (TD-008)
- Genetic Algorithms: parameters TBD (TD-008)
- Reinforcement Learning: algorithm TBD (TD-008)
- CNN (suitability): architecture TBD (TD-008)
- Decision Trees: hyperparameters TBD (TD-008)

## Reasons Behind Key Decisions

1. **Python 3.11** — Required by Prompt 2 specification; compatible with imdlib 0.4.0 and core geospatial stack
2. **imdlib 0.4.0** — Only available Python library for IMD gridded .grd data; installed and tested
3. **NASA POWER REST API** — Public, no authentication required; documented at power.larc.nasa.gov
4. **No database yet** — File-based storage sufficient for Stage 1; database decision deferred to Stage 2 if needed
5. **JSON format for NASA POWER** — Easiest to parse; CSV also available from API
6. **EVPTRNS conversion** — W/m² energy flux converted to mm/day using latent heat of vaporization (2.45e6 J/kg) — documented as derived estimate, not direct measurement
7. **Source values preserved** — IMD and NASA POWER rainfall never merged/averaged (meteorological_alignment.py)
8. **geopandas 1.2.1** — Vector geospatial data ingestion for NBSS&LUP shapefile/GeoPackage/GeoParquet files
9. **No NBSS&LUP automated API** — Direct download not implemented; manual download from Bhoomi Geoportal or formal request to ICAR/NBSS&LUP required
10. **Infiltration not directly available** — NBSS&LUP soil map provides classification attributes only; infiltration estimation requires pedotransfer functions with authoritative references
11. **Bhuvan WMS API** — LULC data accessed via WMS GetMap; registration required per NGP 2022; classification codes preserved from source legend
12. **SRTM USGS M2M API** — DEM data accessed via EarthExplorer with ERS registration; elevation measured in meters (EGM96); terrain variables derived, not measured
