# Watershed Delineation Plan — Phase D4 (TD-001)

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation
Date: 2026-12-17
Branch: `dashboard-real-data`

## Purpose

This document outlines the plan for watershed delineation, which is required for TD-001 (watershed selection). Watershed delineation is needed to define the study area boundary for hydrological simulation.

## Current State

### Data Available

| Source | File | Type | Coverage | Status |
|--------|------|------|----------|--------|
| India Water Portal | `data/raw/india_water_portal/hp_village_boundary_geojson.zip` | Administrative village boundaries | Himachal Pradesh (2011 census) | DOWNLOADED, VERIFIED |
| IMD | `data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc` | Rainfall (gridded) | Himachal Pradesh (2021-2022) | DOWNLOADED, VERIFIED |
| NASA POWER | `data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json` | ET, temperature (point) | Shimla point (2021-2022) | DOWNLOADED, VERIFIED |
| CGWB | `data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv` | Groundwater levels (stations) | Himachal Pradesh (2022-2025) | DOWNLOADED, VERIFIED |
| Bhuvan NRSC | `data/raw/bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif` | Land use/land cover (raster) | Himachal Pradesh (2021) | DOWNLOADED, VERIFIED |
| SRTM DEM | `data/raw/srtm/` (empty) | Elevation DEM (raster) | NOT DOWNLOADED | MISSING |
| NBSS&LUP | `data/raw/nbss_lup/` (empty) | Soil data (vector) | NOT DOWNLOADED | MISSING |

### Key Finding: No Watershed Boundary Data Available

The India Water Portal file contains **village/administrative boundaries**, NOT watershed boundaries. There is no watershed boundary data available in `data/raw/`. The `src/gis/` module is a stub and does not contain watershed delineation code.

## Watershed Delineation Options

Three approaches are available for defining the watershed boundary:

### Option A: Use Administrative Boundaries as Proxy

**Description:** Use the India Water Portal village boundary data as a proxy for the watershed boundary. Select one or more villages that approximately correspond to a watershed area.

**Pros:**
- Data is already downloaded and verified
- No additional data downloads required
- Immediate availability for testing

**Cons:**
- Village boundaries do not follow hydrological divides
- May include areas outside the watershed or exclude areas within it
- Hydrological calculations (runoff, recharge) will be inaccurate

**Verdict:** Use only for initial code testing and demonstration. NOT suitable for scientific results.

### Option B: Delineate Watershed from SRTM DEM

**Description:** Download SRTM DEM data and use GIS tools to delineate watershed boundaries from the elevation data.

**Pros:**
- Hydrologically correct watershed boundaries
- Scientifically valid for water balance calculations
- Enables proper sub-catchment delineation

**Cons:**
- SRTM DEM not yet downloaded (large file, ~100MB+ per tile)
- Requires GIS software or Python libraries (rasterio, scipy, scikit-image) for delineation
- Requires user to select appropriate pour point/outlet
- Additional processing time

**Verdict:** Required for any scientifically valid simulation results.

### Option C: Use Published Watershed Boundaries

**Description:** Search for published watershed boundary shapefiles from India Water Portal, India-WRIS, or other government sources.

**Pros:**
- Hydrologically correct boundaries (if available)
- No delineation work required
- Official/government-sanctioned boundaries

**Cons:**
- May not be available for the specific study area
- May require additional data download and registration
- May not align with available rainfall/groundwater data

**Verdict:** Worth investigating if available, but not guaranteed.

## Recommended Approach

**Phase 1 (Immediate - Testing Only):**
- Use Option A (village boundaries as proxy) for code testing and dashboard demonstration
- Clearly label all outputs as "PIPELINE DEMO, NOT DRYLAND" and "NOT FOR SCIENTIFIC USE"
- Do not use for any scientific conclusions or field recommendations

**Phase 2 (Before Real Data Analysis):**
- Download SRTM DEM for the chosen study area (see Phase D4 user actions below)
- Delineate watershed boundary from DEM using GIS tools
- Verify watershed boundary aligns with available rainfall and groundwater data
- Update `configs/study_area.yaml` with the watershed boundary file path

## Watershed Delineation Method (when SRTM DEM is available)

### Step 1: Download SRTM DEM
- Register for NASA Earthdata account (https://urs.earthdata.nasa.gov/)
- Download SRTM 1 arc-second (~30m) DEM tiles for the study area
- Or use SRTM 3 arc-second (~90m) for faster processing
- Save to `data/raw/srtm/`

### Step 2: Preprocess DEM
- Fill sinks (remove depressions that block flow)
- Compute flow direction (D8 algorithm)
- Compute flow accumulation

### Step 3: Delineate Watershed
- Select pour point (outlet) at desired location
- Run watershed delineation algorithm
- Export watershed boundary as GeoJSON/Shapefile

### Step 4: Validate Watershed
- Verify watershed boundary contains expected rainfall stations
- Verify watershed boundary contains expected groundwater stations
- Verify watershed boundary is hydrologically consistent

## Required Software Libraries

For watershed delineation in Python:
- `rasterio` - Read/write GeoTIFF rasters
- `numpy` - Array operations
- `scipy.ndimage` - Flow direction and accumulation
- `scikit-image` - Watershed segmentation (optional)
- `shapely` - Vector geometry operations
- `geopandas` - Vector data handling

## Files to Create

| File | Purpose |
|------|---------|
| `data/raw/srtm/` | SRTM DEM tiles (to be downloaded) |
| `data/processed/watershed_boundary.geojson` | Delineated watershed boundary |
| `docs/training/watershed_plan.md` | This document |

## User Actions Required

Before watershed delineation can proceed, the user must:

1. **Register for NASA Earthdata** (https://urs.earthdata.nasa.gov/) - Required for SRTM download
2. **Download SRTM DEM tiles** for the study area:
   - Visit https://earthexplorer.usgs.gov/ or https://lpdaac.usgs.gov/
   - Search for SRTM 1 arc-second or 3 arc-second tiles covering the study area
   - Download and save to `data/raw/srtm/`
   - Record the download date and source URL

3. **Select the study area** - Specify the watershed or dryland region in India
4. **Select the pour point** - Define the outlet point for watershed delineation

## Related Documentation

- `docs/training/task_definitions.md` - Task definitions including data requirements
- `docs/technical_decisions.md` - TD-001 watershed selection decision
- `docs/validation/dashboard_data_audit.md` - Data source audit
