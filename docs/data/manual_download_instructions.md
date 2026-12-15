# Manual Download Instructions — Prompt 28

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Study Area: Shimla, Himachal Pradesh
Date: 2026-12-15

## 1. SRTM DEM (NASA/USGS)

**Status:** NOT OBTAINED — requires authentication

### Option A: USGS EarthExplorer / M2M API

1. Go to https://earthexplorer.usgs.gov/
2. Register for a free USGS EROS Registration System (ERS) account
3. Log in to EarthExplorer
4. Search for the Shimla study area:
   - Coordinates: West 76.75, South 30.75, East 77.50, North 31.50
   - Or search by place name: "Shimla, Himachal Pradesh, India"
5. Select dataset: SRTM → SRTM 1 Arc-Second Global (or SRTM 1 Arc-Second for the US / 3 Arc-Second for global)
6. Add to bulk download or download individual tiles:
   - Tile covering Shimla: N31E077 (31–32°N, 77–78°E)
7. Download the GeoTIFF file
8. Save to: `data/raw/srtm/srtm_n31e077_1arcsec.tif`
9. Create provenance sidecar: `data/raw/srtm/srtm_n31e077_1arcsec.tif.provenance.json`

### Option B: OpenTopography

1. Go to https://www.opentopography.org/
2. Register for a free API key
3. Use the SRTM GL1 API:
   ```
   https://portal.opentopography.org/API/globaldem?
   demtype=SRTMGL1&
   south=30.75&north=31.50&west=76.75&east=77.50&
   outputFormat=GTiff&
   api_key=YOUR_API_KEY
   ```
4. Save to: `data/raw/srtm/srtm_shimla_2021_2022.tif`
5. Create provenance sidecar

### Expected file characteristics

- Format: GeoTIFF
- Resolution: 30 m (1 arc-second) or 90 m (3 arc-seconds)
- Units: Meters above EGM96 vertical datum
- CRS: EPSG:4326 (geographic)
- Elevation range for Shimla area: approximately 1,500–2,500 m

## 2. NBSS&LUP Soil Data (ICAR)

**Status:** NOT OBTAINED — requires portal registration; some data on payment basis

### Access method

1. Go to https://bhoomigeoportal-nbsslup.in/ (Bhoomi Geoportal)
2. Register for a free account
3. Log in to the portal
4. Navigate to Soil Data → Soil Map
5. Select the Shimla district, Himachal Pradesh
6. Choose scale: 1:250,000 (national) or 1:50,000 (district-level, if available for HP)
7. Download the soil map (Shapefile, GeoPackage, or GeoParquet)
8. Save to: `data/raw/nbss_lup/soil_himachal_pradesh_2021.gpkg` (or .shp / .parquet)
9. Create provenance sidecar

### Alternative: Formal request

If the portal does not allow download, submit a formal request to:
- Email: director-nbsslup@icar.org.in
- Request: 1:250K or 1:50K soil map for Shimla district, Himachal Pradesh
- Format: Shapefile or GeoPackage

### Critical note on soil data

The NBSS&LUP soil map provides **classification attributes only** (soil texture class, depth class, drainage class, etc.) — NOT direct infiltration rates (mm/hr). Infiltration must be estimated using pedotransfer functions (e.g., Rawls et al., 1982) with authoritative references. This is a limitation, not a data gap — the project already accounts for this.

### Expected file characteristics

- Format: Shapefile (.shp), GeoPackage (.gpkg), or GeoParquet (.parquet)
- CRS: EPSG:4326
- Attributes: soil taxonomy, texture, depth, drainage, pH, slope, erosion, salinity, parent material, stoniness, flooding, temperature regime
- Scale: 1:250,000 (41,984 polygons national) or 1:50,000 (district-level)

## 3. Files to create after download

For each downloaded file, create a provenance sidecar:
- `data/raw/srtm/<filename>.provenance.json`
- `data/raw/nbss_lup/<filename>.provenance.json`

Each sidecar must include: source_name, url_or_access_method, retrieval_date, retrieved_by, sha256_checksum, licence_or_terms, crs, spatial_extent, temporal_extent, variables_and_units, verified_real (set to false until Step 4 verification).

## 4. Verification after download

After downloading SRTM and/or NBSS&LUP data, proceed to Step 4 (data verification) to:
- Verify checksums match provenance sidecars
- Check CRS, extent, and resolution
- Verify values are in plausible physical ranges
- Set verified_real=true for files that pass all checks
