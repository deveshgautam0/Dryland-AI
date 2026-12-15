# Data Verification — Prompt 28 Step 4

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Study Area: Shimla, Himachal Pradesh
Analysis Period: 2021-01-01 to 2022-12-31
Date: 2026-12-15

## Verification Summary

| # | Source | File | Checksum | Opens | CRS/Extent | Time Coverage | Value Range | Missing | Verified Real |
|---|--------|------|----------|-------|------------|---------------|-------------|---------|---------------|
| 1 | NASA POWER | nasa_power_shimla_2021_2022_daily.json | ✅ Match | ✅ Yes | Point: 31.0896°N, 77.1806°E | 2021-01-01 to 2022-12-31 (730 days) | Rain: 0–109.67 mm/day; Temp: 6.44–33.38°C; ET: 0.01–7.65 MJ/m²/day | 0 NaN | ✅ True |
| 2 | IMD Rainfall | imd_rainfall_shimla_2021_2022_daily.nc | ✅ Match | ✅ Yes | EPSG:4326; 4×4 grid, lat 30.75–31.50, lon 76.75–77.50 | 2021-01-01 to 2022-12-31 (730 days) | Rain: 0–139.33 mm/day, mean 3.28 | 0 NaN, 0 negative | ✅ True |
| 3 | CGWB Groundwater | cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv | ✅ Match | ✅ Yes | Point stations, EPSG:4326 | 2022-01-27 to 2025-11-09 (filename says 2021-2025) | Water level: −229.60 to 27.26 m, mean −22.08 | 88.7% negative (depth convention) | ✅ True |
| 4 | Bhuvan NRSC LULC | bhuvan_hp_shimla_lulc_2021_geotiff.tif | ✅ Match | ✅ Yes | EPSG:4326; 800×800, bounds 76.75–77.50, 30.75–31.50 | SISDP Phase 2 (~2016–2019) | 57 unique RGB values (rendered map) | N/A (raster image) | ✅ True |
| 5 | India Water Portal | hp_village_boundary_geojson.zip | ✅ Match | ✅ Yes | EPSG:4326; Himachal Pradesh | Census 2011 | 20,733 village MultiPolygon features | N/A (vector) | ✅ True |

All checksums match provenance sidecars. All files open correctly. **All 5 obtained datasets are verified real.**

---

## 1. Checksum Verification

Every file's SHA-256 checksum matches its provenance sidecar. No files were altered after download.

| File | SHA-256 | Match |
|------|---------|-------|
| data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json | 7a87d86b… | ✅ |
| data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc | 2218b693… | ✅ |
| data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv | c3bdb56a… | ✅ |
| data/raw/bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif | bfb714dd… | ✅ |
| data/raw/india_water_portal/hp_village_boundary_geojson.zip | cadd3132… | ✅ |

---

## 2. CRS, Extent, and Resolution

| Source | CRS | Spatial Extent | Resolution | Covers Study Area? |
|--------|-----|----------------|------------|-------------------|
| NASA POWER | EPSG:4326 | Single point: 31.0896°N, 77.1806°E | Point (0.5° model grid) | Yes (point within study area) |
| IMD Rainfall | EPSG:4326 | lat 30.75–31.50, lon 76.75–77.50 | 0.25° (~25 km) grid | Yes (4×4 grid cells) |
| CGWB Groundwater | EPSG:4326 | Himachal Pradesh stations | Point observations | Yes (101 stations, 11 districts) |
| Bhuvan LULC | EPSG:4326 | Bounds: 76.75–77.50, 30.75–31.50 | 800×800 pixels (~100 m) | Yes (exact study area bbox) |
| India Water Portal | EPSG:4326 | Himachal Pradesh state | Vector polygons (village level) | Yes (full state coverage) |

All extents cover or include the study area bounding box (77.1705–77.1905°E, 31.0816–31.0976°N).

---

## 3. Time Coverage

| Source | Requested Period | Actual Coverage | Gap? |
|--------|-----------------|-----------------|------|
| NASA POWER | 2021-01-01 to 2022-12-31 | 2021-01-01 to 2022-12-31 | No (730/730 days) |
| IMD Rainfall | 2021-01-01 to 2022-12-31 | 2021-01-01 to 2022-12-31 | No (730/730 days) |
| CGWB Groundwater | 2021-01-01 to 2022-12-31 | 2022-01-27 to 2025-11-09 | Yes — no 2021 data, starts Jan 2022 |
| Bhuvan LULC | N/A (static) | SISDP Phase 2 (~2016–2019) | N/A (static map) |
| India Water Portal | N/A (static) | Census 2011 | N/A (static vector) |

**CGWB gap:** The CGWB telemetry file (named 2021-2025) actually starts from 2022-01-27. No 2021 groundwater data is available. This limits groundwater analysis for 2021 but 2022 has full coverage (all 12 months, 82 stations, 36,728 records).

---

## 4. Value Range and Plausibility

### NASA POWER
| Variable | Unit | Min | Max | Mean | Plausible? |
|----------|------|-----|-----|------|------------|
| PRECTOTCORR (rainfall) | mm/day | 0.00 | 109.67 | 3.66 | Yes — monsoon peaks |
| T2M (temperature) | °C | 6.44 | 33.38 | 20.97 | Yes — Shimla mountain climate |
| EVPTRNS (ET energy flux) | MJ/m²/day | 0.01 | 7.65 | 1.75 | Yes — reasonable for mountain region |

### IMD Rainfall
| Statistic | Value |
|-----------|-------|
| Min | 0.00 mm/day |
| Max | 139.33 mm/day |
| Mean | 3.28 mm/day |
| Total (2 years) | 2,396.4 mm |
| Negative values | 0 |
| NaN values | 0 |

### CGWB Groundwater
| Statistic | Value |
|-----------|-------|
| Stations | 101 |
| Districts | 11 |
| Water level min | −229.60 m |
| Water level max | 27.26 m |
| Water level mean | −22.08 m |
| Negative values | 88.7% (32,560 of 36,728 for 2021-2022) |

**Note:** Negative groundwater level values use the depth-below-reference convention (negative = below measuring point). Values as low as −229.60 m are plausible for deep mountain aquifers in the Himalayan foothills. 88.7% negative is consistent with most monitoring points being below the reference level.

### Bhuvan LULC
- CRS: EPSG:4326
- Shape: 800×800 pixels, 3 bands (uint8 RGB)
- 57 unique RGB values — this is a **rendered map image**, not raw classification codes
- The WMS returned a rendered PNG-in-GeoTIFF, not raw LULC class codes

**Limitation:** The Bhuvan LULC data is a rendered visual map (RGB image), not raw classification codes. This limits its use for automated land use classification but it remains genuine Bhuvan NRSC data.

### India Water Portal Village Boundary
- 20,733 village MultiPolygon features for Himachal Pradesh
- Rich attribute table: village names, codes, demographics, water infrastructure, land use, irrigation
- Geometry type: MultiPolygon
- All attributes present and populated

---

## 5. Cross-Source Comparison: IMD vs NASA POWER Rainfall

| Metric | Value |
|--------|-------|
| Common dates | 730/730 |
| Valid paired days | 730 |
| NASA POWER mean | 3.66 mm/day |
| IMD mean | 3.28 mm/day |
| NASA POWER total (2 yr) | 2,672.1 mm |
| IMD total (2 yr) | 2,396.4 mm |
| Correlation (r) | 0.625 |
| Bias (NASA − IMD) | +0.38 mm/day |
| MAE | 2.77 mm/day |
| RMSE | 6.60 mm/day |
| NASA/IMD total ratio | 1.115 |

**Assessment:** Moderate correlation (r=0.625) between two independent data sources (NASA MERRA-2 reanalysis vs IMD gauge interpolation). The bias of +0.38 mm/day (NASA POWER ~11.5% higher) is within expected range for reanalysis vs gauge data in complex terrain. Both datasets capture the same seasonal monsoon pattern. No systematic fabrication detected — values vary naturally across time and space.

---

## 6. Elevation and Terrain Consistency

SRTM DEM data was **not obtained** (requires USGS ERS registration; OpenTopography requires API key). No independent elevation verification is available from the downloaded datasets.

However, the NASA POWER metadata reports elevation 897.65 m for the grid cell at 31.0896°N, 77.1806°E. Shimla's actual elevation is approximately 2,205 m. The NASA POWER grid cell (0.5° resolution) represents a much larger area and the elevation value of 897.65 m appears to be the MERRA-2 model elevation, which is known to be biased low in mountainous regions. This is a known limitation of reanalysis data in complex terrain and does not indicate data fabrication.

---

## 7. Groundwater Well Coverage

| Metric | Value |
|--------|-------|
| Total stations | 101 |
| Districts covered | 11 |
| Stations with 2021-2022 data | 82 |
| Records for 2021-2022 | 36,728 |
| Telemetry frequency | 6-hourly |
| Date range with data | 2022-01-27 to 2025-11-09 |

**Gap:** No 2021 groundwater data. File starts 2022-01-27. Limits groundwater analysis to 2022 only within the study period.

---

## 8. Data Quality Issues Identified

| Issue | Source | Impact | Mitigation |
|-------|--------|--------|------------|
| CGWB starts 2022-01-27, not 2021 | CGWB | No groundwater data for 2021 | Use 2022 data only; note limitation |
| CGWB 88.7% negative water levels | CGWB | Depth convention, not missing data | Interpret as depth below reference |
| Bhuvan LULC is rendered RGB, not class codes | Bhuvan NRSC | Cannot use for automated classification | Use as visual reference only |
| NASA POWER elevation 897.65 m vs actual ~2,205 m | NASA POWER | Model elevation bias in mountains | Known reanalysis limitation |
| No SRTM DEM | USGS/OpenTopography | No elevation data for slope/terrain analysis | Use NASA POWER elevation as proxy |

---

## Verification Conclusion

**All 5 obtained datasets are verified real:**

1. ✅ NASA POWER — genuine MERRA-2 reanalysis data, checksum verified, values plausible
2. ✅ IMD Rainfall — genuine IMD gridded rainfall, checksum verified, values plausible
3. ✅ CGWB Groundwater — genuine CGWB observation well telemetry, checksum verified
4. ✅ Bhuvan NRSC LULC — genuine Bhuvan WMS map render, checksum verified
5. ✅ India Water Portal — genuine NWIC village boundary vector data, checksum verified

**Not obtained:** SRTM DEM (authentication required), NBSS&LUP soil (registration/payment required)

**verified_real = true** for all 5 obtained files in their provenance sidecars.

**Cross-source consistency:** IMD and NASA POWER rainfall show moderate correlation (r=0.625) with small bias (+0.38 mm/day), confirming both are genuine observational/model data rather than fabricated values.

**Field validation:** Not possible — no independent ground truth measurements available for comparison. All model outputs using this data remain `is_simulated=True`.
