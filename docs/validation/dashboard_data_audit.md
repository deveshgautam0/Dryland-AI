# Dashboard Data Audit — Phase D0

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation
Date: 2026-12-17
Branch: `dashboard-real-data` | Tag: `dashboard-start`

## Purpose

Determine whether the dashboard's warning text ("No genuine data has been downloaded for any of the 7 data sources") is **stale** (true when written, now false) or **accurate** (the dashboard still only uses synthetic data).

## Finding: the text is STALE

As of this audit, 5 of the 7 data sources have genuine verified data on disk in `data/raw/`, each with a provenance record (source, URL/method, retrieval date, SHA-256 checksum) and `verified_real: true`. The dashboard never loads any of it — every page builds its layers/tables from `np.random` or hard-coded synthetic dicts stored in `st.session_state`. So the warning text was **accurate when written but is now stale**: genuine data exists and is verified, but the dashboard does not use it.

## 1. Data sources on disk (Rule 3: real = provenance record + checksum + verified_real)

All checksums were re-verified with `shasum -a 256` and match the provenance sidecars exactly.

| # | Source | File | Size | verified_real | Checksum matches provenance? | Date range | Status |
|---|--------|------|------|---------------|------------------------------|------------|--------|
| 1 | IMD rainfall | `data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc` | 97 KB | true | yes | 2021-01-01 to 2022-12-31 | REAL, VERIFIED |
| 2 | NASA POWER | `data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json` | 136 KB | true | yes | 2021-01-01 to 2022-12-31 | REAL, VERIFIED |
| 3 | Bhuvan NRSC LULC | `data/raw/bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif` | 1.9 MB | true | yes | 2016-01-01 to 2019-12-31 | REAL, VERIFIED |
| 4 | CGWB groundwater | `data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv` | 26 MB | true | yes | 2022-01-27 to 2025-11-09 | REAL, VERIFIED |
| 5 | India Water Portal | `data/raw/india_water_portal/hp_village_boundary_geojson.zip` (+ `vb_soi_hp.GeoJSON`) | 131 MB zip / 87 MB geojson | true | yes | 2011 | REAL, VERIFIED |
| 6 | SRTM DEM | `data/raw/srtm/` (empty, only `.gitkeep`) | — | n/a | n/a | — | NOT DOWNLOADED |
| 7 | NBSS&LUP soil | `data/raw/nbss_lup/` (empty, only `.gitkeep`) | — | n/a | n/a | — | NOT DOWNLOADED |

Checksum verification output (all matched):

```
data/raw/bhuvan/...tif: bfb714dd1ebe25d93c6aa74a181cd711ab0fe4eeba1eed40a5313880eb5e85d3
data/raw/cgwb/...csv: c3bdb56a6e26a2cd32184db0ec60b802d2bf471a825aeab8a1b2228d5701c252
data/raw/imd/...nc: 2218b6933d6ee350bc384d0eecb8187194073e4875010c48345d386faa9bbe70
data/raw/india_water_portal/hp_village_boundary_geojson.zip: cadd31323e477e1e0dae317bb6d20101d86dbace87d0138966cde0bf6e07da2a
data/raw/nasa_power/...json: 7a87d86b19e4991573d22df36245aa7cf4d250f39a8aa188358172a5e7f55679
```

## 2. Dashboard page-by-page audit

There are 13 pages (`src/dashboard/app.py` + 12 page modules). Every page builds its data from hard-coded synthetic fixtures / `np.random` / user-entered synthetic values stored in `st.session_state`. None reads `data/raw/`.

| # | Page | What it shows | Data source in code | Loaded by function | Label shown |
|---|------|---------------|---------------------|-------------------|-------------|
| 1 | Overview | Project status metrics, capabilities list, data provenance notice, session-state data items | All synthetic: hard-coded metric strings; session-state keys (`rainfall_series`, `et_series`, `soil_group`, `land_use`, `catchment_area_m2`, `groundwater_data`) set on Study Area page | `render()` (overview.py:18) | `st.info`: "All data used in this dashboard is **synthetic test fixture data**. No genuine data has been downloaded for any of the 7 data sources..." (overview.py:66-71) |
| 2 | Study Area | Pre-defined synthetic watersheds (Rajasthan/Gujarat/Maharashtra), custom area form | Hard-coded `study_areas` dict (study_area.py:35-60); stored in session_state | `render()` (study_area.py:18) | `st.warning`: "TD-001 (Watershed Selection) is UNRESOLVED... Only synthetic test fixtures are available..." (study_area.py:26-30) |
| 3 | Geographic Map | Study area/watershed boundary, rainfall/elevation rasters, groundwater points, structures | `_make_study_area_gdf`, `_make_watershed_gdf`, `_make_rainfall_raster`, `_make_elevation_raster`, `_make_groundwater_points`, `_make_structure_gdfs` — all `np.random`-based or hard-coded coordinates; `LayerProvenance.SIMULATED` on rasters, `OBSERVED` on groundwater/study area **but the underlying data is fabricated** | `render()` (geographic_map.py:205) | provenance metadata set per layer, but no dashboard banner states synthetic-only |
| 4 | Environmental Data | Monthly rainfall, ET, soil, land use, terrain, groundwater tables | `np.random.seed(42)`; hard-coded GW points GW001..GW005; soil/land use/terrain hard-coded | `render()` (environmental_data.py:47) | `st.info`: "All environmental data is **synthetic test fixture data**. No genuine data has been downloaded for any data source." (environmental_data.py:155-160) |
| 5 | Structures | Check dam/farm pond/contour trench/percolation tank configuration forms | Hard-coded structure dicts in session_state; help text cites "ICAR-CRIDA, Todd & Mays" (unverified citations) | `render()` (structures.py:20) | `st.info`: "All structure parameters use **documented assumed values** with literature sources (ICAR-CRIDA, Todd & Mays). These are not measured/calibrated values." (structures.py:28-33) |
| 6 | Scenarios | Seasonal/annual/rainfall-variation scenario creation form | session_state scenarios (user-entered synthetic values) | `render()` (scenarios.py:19) | No provenance banner; inherits Overview status indirectly |
| 7 | Simulation Execution | Hydrological simulation run results | session_state scenario + structures → `WaterHarvestingSimulationEngine` / `build_simulation_inputs` | `render()` (simulation.py:33) | Caption "All outputs are simulated" (simulation.py:5) |
| 8 | AI Predictions | Model availability table + input feature form | `get_available_models()` (all 10 implementation_ready now); synthetic feature inputs | `render()` (ai_predictions.py:25) | Caption: "Provide input features for prediction. All values are synthetic test fixtures." (ai_predictions.py:81) |
| 9 | Optimisation | GA/RL structure siting recommendations | `default_structure_siting_problem`, `SimulationBasedFitnessEvaluator` driven by simulation engine | `render()` (optimisation.py:40) | simulated inputs (study area synthetic) |
| 10 | Scenario Comparison | Single scenario results summary | `st.session_state["simulation_output"]` (simulation engine output) | `render()` (comparison.py:20) | simulated output |
| 11 | Export Results | Download simulation outputs, optimisation results, maps as PNG/PDF/GeoTIFF/CSV/JSON | session_state results | `render()` (export.py:23) | `st.info`: "All exported data is **synthetic test fixture data**." (export.py:209) |
| 12 | Reports & Export | Report generation, charts, multi-format export | `session_state["simulation_output"]` + `report_generator` | `render()` (reporting.py:46) | `st.info`: "All data is synthetic test fixture data." / "No genuine data downloaded for any data source." (reporting.py:183-184) |

## 3. Conclusion

The warning text **"No genuine data has been downloaded for any of the 7 data sources" is STALE and INACCURATE** as of this audit:

- 5 sources (IMD, NASA POWER, Bhuvan NRSC, CGWB, India Water Portal) have genuine verified data on disk with provenance records and matching SHA-256 checksums.
- Only SRTM DEM and NBSS&LUP Soil are not downloaded.
- The dashboard loads **none** of the genuine data; every page synthesizes its own data with `np.random` or hard-coded dicts.

The dashboard must either (a) regenerate its banner text from an actual data-status object (Phase D1), or (b) continue to say "synthetic" but only because it *chooses* not to load the real files — not because they don't exist.

## 4. Evidence files

None created in this phase (audit is documentation only). The following provenance files were re-verified and match:
- `data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc.provenance.json`
- `data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json.provenance.json`
- `data/raw/bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif.provenance.json`
- `data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv.provenance.json`
- `data/raw/india_water_portal/hp_village_boundary_geojson.zip.provenance.json`
