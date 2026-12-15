# Known Issues

## Missing Datasets
- No genuine IMD rainfall data downloaded (access unverified — may require IMD portal registration)
- No genuine NASA POWER data downloaded (API accessible but no retrieval attempted)
- No genuine NBSS&LUP soil data downloaded (Bhoomi Geoportal verified but manual download or formal request required)
- No genuine Bhuvan LULC data downloaded (WMS API verified but registration required)
- No genuine SRTM DEM data downloaded (M2M API verified but ERS registration required)
- No genuine CGWB groundwater data downloaded (NWIC portal verified but registration/manual download required)
- No genuine India Water Portal boundary data downloaded (NWIC/OGD portal verified but registration/manual download required)

## API Access Problems
- **IMD:** imdlib.get_data() attempts server download but may fail without IMD registration/credentials. Local .grd files must be manually downloaded and placed in data/raw/imd/rain/
- **NASA POWER:** Public API, no key required, but actual retrieval not yet tested with live requests
- **NBSS&LUP:** Bhoomi Geoportal verified at https://bhoomigeoportal-nbsslup.in/. Manual download required or formal request to director-nbsslup@icar.org.in. No automated API. Some data available on payment basis.
- **Bhuvan NRSC:** WMS API verified at https://bhuvan-vec2.nrsc.gov.in/bhuvan/wms. Registration required per National Geospatial Policy 2022. ALanCRIT download portal: https://bhuvan-app1.nrsc.gov.in/2dresources/datadownload/. Contact: bhuvan@nrsc.gov.in.
- **SRTM DEM:** USGS EarthExplorer and M2M API verified at https://m2m.cr.usgs.gov/. ERS registration required. DOI: /10.5066/F7PR7TFT. Contact: custserv@usgs.gov.
- **CGWB:** NWIC portal verified at https://nwdp.nwic.gov.in/. CSV format available for "Ground Water Level (Manual - Quarterly)". ERS registration may be required. Contact: gisndc-cgwb@nic.in.
- **India Water Portal:** NWIC/OGD portal verified with boundary datasets (State, District, Basin, Hydrological Boundaries, etc.) in GeoJSON, KML, SHP formats. Registration may be required.

## Bhuvan-Specific Issues
- **Classification only** — Bhuvan LULC provides land use/land cover classes (built-up, forest, agriculture, water, wasteland) but NOT infiltration rates or terrain elevation.
- **Watermark** — WMS GetMap responses may contain Bhuvan watermark; class code 99 = No Data.
- **Scale options** — 1:50K (25m), 1:250K (~250m), 1:10K (SIS-DP, 637 districts).

## SRTM-Specific Issues
- **Measured vs. derived** — Elevation is directly measured (meters above EGM96). Slope, aspect, flow direction, flow accumulation are DERIVED from elevation using finite difference and D8 algorithms — NOT direct SRTM measurements.
- **Resolution** — 1 arc-second (~30m) for US only; 3 arc-seconds (~90m) for global coverage outside US.
- **Voids** — Some tiles may contain void (no-data) values.

## CGWB-Specific Issues
- **Genuine measurements** — CGWB groundwater levels are measured from observation wells — NOT synthetic data. Must be preserved as-is.
- **Station-sparse** — CGWB observation wells may be sparse in dryland areas. Coverage must be verified per study area.
- **Units** — Depth to water level in meters below ground level (EGM96 vertical datum not necessarily applicable; referenced to ground level).

## Soil-Specific Issues
- **Infiltration not directly available** — NBSS&LUP soil map provides classification attributes (texture, depth, drainage classes) but NOT direct infiltration rates (mm/hr). Infiltration must be estimated using pedotransfer functions with authoritative hydrological references.
- **Scale considerations** — 1:250K (national, 41,984 polygons), 1:50K (50 districts), or 1:10K (146 blocks) — finer scales may be needed for watershed-level analysis.

## Unresolved Scientific Questions (TD-001 to TD-012)
- TD-001: Which watershed to select? (defines scope of all spatial analysis)
- TD-002: Which years of rainfall data? (temporal scope for LSTM/GRU)
- TD-003: Which groundwater observations? (validation ground truth from CGWB)
- TD-004: What spatial resolutions? (determines resampling and alignment)
- TD-005: Which AGRIF ontology? (required for ontology import)
- TD-006: Which WaterML version? (required for time-series encoding)
- TD-007: Jena or RDF4J? (triple store selection) — RESOLVED: rdflib
- TD-008: Model architectures and hyperparameters? (all 8 AI techniques) — All 10 model frameworks implemented (AI-001 to AI-010). 5 trainable with available dependencies: AI-003 (RF runoff, sklearn), AI-005 (RF recharge, sklearn), AI-007 (GA, from scratch), AI-008 (RL, from scratch), AI-010 (DT, sklearn). GA and RL optimisation frameworks connected to simulation engine (src/simulation/optimisation_engine.py). 5 blocked: AI-001/AI-002/AI-009 require TensorFlow (not installed), AI-004/AI-006 require XGBoost (not installed). Hyperparameters unresolved; no genuine training data available.
- TD-009: Hydrological equations and parameters? — SCS-CN runoff (USDA TR-55, 1986), Horton infiltration (Horton, 1933), water-balance continuity (Chow et al., 1988), soil-water bucket with percolation, evaporation/transpiration partitioning (FAO-56, 1998) implemented with documented assumed parameters. Site-specific calibration needed before production use. RESOLVED (implementation complete, calibration pending)
- TD-010: What validation data available? (VALID-001, VALID-002)
- TD-011: Dash or Streamlit? (dashboard technology) — RESOLVED: Streamlit
- TD-012: CesiumJS or Kepler.gl? (3D visualization)

## Technical Blockers
- Watershed selection (TD-001) is a prerequisite for meaningful spatial analysis and data subsetting
- No genuine data downloaded for any of the 7 sources; all processing tested with synthetic fixtures only
- Hydrological equations (TD-009) implemented with documented assumed parameters — calibration pending site-specific data
- 5 of 10 AI models blocked by missing TensorFlow (AI-001/002/009) and XGBoost (AI-004/006); none trained on real data
- No backend→dashboard value propagation — dashboard reads st.session_state (populated manually); page load ≠ working feature

## Scientific Limitations (Prompt 26)

### Critical impact
- **No observed data for calibration or validation** — No genuine data downloaded for any source. All simulation outputs are `is_simulated=True` with `data_source="synthetic_test_fixture"`. Field validation impossible without observed data.
- **All hydrological parameters are ASSUMED typical values** — CN values, recharge coefficient 0.3, trap efficiency 0.6, fill factors 0.70-0.75, percolation coefficient 0.3, crop coefficient 0.6, soil hydraulic properties all documented as ASSUMPTION. Absolute volumes uncertain by potentially large factors.
- **"Water available" = P − ET is not surface runoff** — P−ET includes infiltration, soil moisture change, and percolation. Overestimates harvestable surface water. Actual captured runoff computed separately via SCS-CN.
- **Water-balance closure is 0 by construction when infiltration is residual** — `compute_water_balance()` estimates infiltration as `max(0, P − R − ET)`, making closure error exactly 0. Does not validate physical consistency.
- **Horton infiltration implemented but unused** — `horton_infiltration()` is standalone, not called from simulation engine. Soil-water bucket uses saturation-bounded infiltration instead.
- **Structure recharge not summed into total_recharge_m3** — Structure `recharge_m3` tracked in `structure_results` but not added to `SimulationOutput.total_groundwater_recharge_m3`. Total reported recharge undercounts structure-mediated recharge.

### Moderate impact
- ET partitioning (30% evaporation / 70% transpiration) is assumed
- Evaporation reduction is linear between FC and WP
- Soil depth assumed 1.0 m
- Initial soil moisture fraction assumed 0.5
- CN fixed per simulation (no antecedent moisture adjustment)
- No actual ET method (ET is an input series, not computed)

### Low impact
- No stage-storage curves for structures (empirical capacity estimates only)
- Trap efficiency is static, not event-dependent
- Seepage and evaporation losses applied as fixed volumes per time step
- No sediment transport or sediment-induced capacity loss

## Ontology Issues (Prompt 29)

### Critical impact
- **Namespace pollution in DrylandHarvesting.owl** — AGRIF.Soil, AGRIF.Water, AGRIF.Land are declared as `rdf:type owl:Class` in the DH namespace, and WML.observationIdentifier, WML.phenomenonTime, WML.resultTime, WML.value, WML.uom, WML.nilReason are declared as `rdf:type owl:DatatypeProperty`. These external vocabulary terms are being claimed as DH-owned classes/properties instead of being mapped via `owl:equivalentClass`. This creates incorrect namespace ownership and prevents proper reasoning across ontologies.
- **No `agrif`/`wml` namespace prefixes in serialized RDF/XML** — The knowledge_graph.py binds these prefixes, but they are not serialized in the OWL file, so tools reading the file directly cannot use prefix shorthand.

### Moderate impact
- **CatchmentArea not declared** — The SPARQL query templates reference `dh:hasCatchment` (mapping to DH.Catchment), not `dh:hasCatchmentArea`. The class `CatchmentArea` does not exist in the ontology. No functional impact since queries use `dh:hasCatchment`, but documentation referencing `CatchmentArea` is incorrect.
- **33 properties with owl:Thing domain, 50 with owl:Thing range** — Provides minimal constraint for automated reasoning.
- **9 duplicate label groups** — SSN/SOSA/WaterML terms share labels with DH terms (e.g., both `sosa:ObservableProperty` and `dh:ObservableProperty` have label "Observable Property"). Expected when importing external vocabularies; DH uses distinct URIs.
- **One restriction with datatype someValuesFrom** — `CheckDam` has restriction `someValuesFrom hasCheckDamHeight some xsd:double`. Datatype as someValuesFrom target is unusual but valid in OWL 2.

### Low impact
- None specific to ontology

## Ontology Validation Results (Prompt 29)

### Syntax Validation (7 tests, all passing)
- RDF/XML parses without errors (747 triples)
- Ontology declares itself as owl:Ontology with version 0.3.0
- 30 namespace prefixes bound
- All used prefixes declared in triples

### Structural Audit (12 tests, all passing)
- All 4 required classes exist: Catchment, CheckDam, RunoffVolume, RechargeRate
- CatchmentArea NOT declared (Catchment exists instead — no functional impact)
- No duplicate class/property declarations
- All properties have domain and range (mostly owl:Thing)
- All domain/range values point to existing classes (or XSD datatypes)
- No subclass cycles
- All restrictions reference declared classes and properties
- All 10 owl:imports entries declared
- All classes and properties have labels

### Semantic Reasoning (5 tests, all passing)
- OWL-RL consistent (owlrl 7.6.2)
- No unsatisfiable classes (no DH class is subclass of owl:Nothing)
- 1,202 triples inferred (747 → 1,949)
- All DH classes reach owl:Thing via subClassOf chain

### External Ontology Mapping Status
| Standard | Terms Used | Verified Terms | Status |
|----------|-----------|--------------|--------|
| SWEET | 9 | 0 | PARTIAL |
| GeoSPARQL | 6 | 0 | PARTIAL |
| SSN/SOSA | 45 | 45 | VERIFIED |
| AGRIF | 4 | 0 | UNVERIFIED |
| WaterML 2.0 | 7 | 0 | UNVERIFIED |
| OWL-Time | 2 | 0 | PARTIAL |

## Incompatible Libraries
- None identified

## Failed Installations
- None identified

## Warnings (non-blocking)
- Pydantic V1-style @validator validators deprecated in metadata.py (will be removed in Pydantic V3) — migrate to @field_validator
- xarray Dataset.dims return type changing in future versions — use Dataset.sizes instead (7 occurrences in imd_processor.py and test_imd_processor.py)
- rasterio transform PendingDeprecationWarning — use @ matmul instead of * mul operator (external library)
- geopandas DeprecationWarning about shapely.geos (external library)

## Fixed in Prompt 26 (no longer issues)
- SRTM flow accumulation integer overflow (int32 → int64 at srtm_processor.py:503)
- Soil processor centroid in geographic CRS (reprojection before centroid at soil_processor.py:613)
- nasa_power_processor save_netcdf KeyError (string attributes → JSON before to_netcdf)
- SPARQL FILTER syntax bug (bare triple patterns in FILTER at sparql_queries.py)
- Python 3.9 vs 3.11 mismatch (created Python 3.11 venv)
- imdlib 0.4.0 unavailable (installed in Python 3.11 venv)
- test_end_to_end_integration.py collection error (file never existed)

## AI Model Evaluation Issues (Prompt 27)

### Critical impact
- **No AI model trained on real data** — All 10 models (AI-001 to AI-010) are untrained. No genuine training data exists for any source. Existing test suite trains on synthetic numpy arrays for code-correctness only.
- **5 of 10 models blocked by missing frameworks** — AI-001/AI-002/AI-009 require TensorFlow (not installed); AI-004/AI-006 require XGBoost (not installed). These cannot be trained or evaluated until frameworks are installed.
- **Spatial split not implemented** — `_spatial_split()` in `data_prep.py` raises `DataPrepError` because spatial grouping information (watershed ID) is not available. Affects AI-007, AI-008, AI-009, AI-010 which are designated to use spatial splits.

### Moderate impact
- **All hyperparameters unresolved (TD-008)** — LSTM/GRU/CNN architecture parameters, RF/XGBoost hyperparameters, GA/RL parameters, Decision Tree parameters all unresolved. Cannot be determined without genuine training data and experimentation.
- **No baseline methods implemented** — No persistence, climatology, or linear regression baselines for comparison.
- **Target variables are derived, not measured** — Runoff, recharge, water yield, and suitability class targets are `source="derived"` in data specs. No derivation pipeline has been applied to real data.

### Low impact
- **Metadata split_method mismatch** — `SklearnClassificationModel.train()` records `data_spec.train_test_split_method` (e.g., "spatial") in metadata even when a temporal split was actually used (because spatial split is not implemented).
