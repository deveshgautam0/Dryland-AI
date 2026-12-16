# Requirements Traceability Matrix

**Source document:** MSc Thesis proposal 6.pdf (3 pages) — "AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India"

**Status convention:** All requirements are marked NOT STARTED until implemented and verified.

| ID | Original PDF Page/Section | Requirement | Required Technology/Source | Implementation Stage | Dependencies | Verification Method | Status |
|----|---------------------------|-------------|---------------------------|---------------------|--------------|---------------------|--------|
| DATA-001 | Page 1, Section 2.1 | Acquire rainfall data | IMD; CSV | Stage 1 | IMD data access | Rainfall CSV files present and readable | NOT STARTED |
| DATA-002 | Page 1, Section 2.1 | Acquire evapotranspiration data | NASA POWER; CSV, GeoTIFF | Stage 1 | NASA POWER API/access | ET GeoTIFF/CSV files present and readable | NOT STARTED |
| DATA-003 | Page 1, Section 2.1 | Acquire soil type and infiltration data | NBSS&LUP (ICAR); Shapefile | Stage 1 | NBSS&LUP data access | Soil type shapefile present and readable | NOT STARTED |
| DATA-004 | Page 1, Section 2.1 | Acquire land use and vegetation data | Bhuvan NRSC; GeoTIFF | Stage 1 | Bhuvan NRSC data access | Land use GeoTIFF present and readable | NOT STARTED |
| DATA-005 | Page 1, Section 2.1 | Acquire elevation and slope data | SRTM DEM; GeoTIFF | Stage 1 | SRTM data access | SRTM DEM GeoTIFF present and readable | NOT STARTED |
| DATA-006 | Page 1, Section 2.1 | Acquire groundwater levels data | CGWB; CSV | Stage 1 | CGWB data access | Groundwater CSV present and readable | NOT STARTED |
| DATA-007 | Page 1, Section 2.1 | Acquire administrative and hydrological units | India Water Portal; Shapefile, GeoJSON | Stage 1 | India Water Portal data access | Admin/hydrological shapefile or GeoJSON present | NOT STARTED |
| PREP-001 | Page 1, Section 2.2 | Reproject all data to a common CRS (e.g., WGS84/UTM) | WGS84/UTM | Stage 1 | All raw datasets | All outputs share identical CRS metadata | NOT STARTED |
| PREP-002 | Page 1, Section 2.2 | Normalize data | Standard normalization | Stage 1 | Preprocessed datasets | Normalized values within expected range | NOT STARTED |
| PREP-003 | Page 1, Section 2.2 | Interpolate missing data | Missing-data interpolation | Stage 1 | Raw datasets with gaps | No missing values in processed layers | NOT STARTED |
| PREP-004 | Page 1, Section 2.2 | Generate slope from elevation | GIS (SRTM DEM) | Stage 1 | SRTM DEM | Slope raster derived from DEM | NOT STARTED |
| PREP-005 | Page 1, Section 2.2 | Generate aspect from elevation | GIS (SRTM DEM) | Stage 1 | SRTM DEM | Aspect raster derived from DEM | NOT STARTED |
| PREP-006 | Page 1, Section 2.2 | Generate watershed boundaries | GIS | Stage 1 | SRTM DEM, flow direction | Watershed polygon vector layer present | NOT STARTED |
| PREP-007 | Page 1, Section 2.2 | Spatial alignment of all layers | Common CRS, common grid/resolution | Stage 1 | All reprocessed datasets | All rasters share extent, resolution, CRS | NOT STARTED |
| PREP-008 | Page 1, Section 2.2 | Temporal alignment of all time-series | Common time axis | Stage 1 | Rainfall, ET, groundwater series | All time series aligned to common dates | NOT STARTED |
| ONTO-001 | Page 2, Section 3.1 | Use SWEET ontology for water cycles & climate terminology | SWEET | Stage 2 | SWEET ontology (v3.6.0) | SWEET imported: phenPlanetClimate, phenAtmoPrecipitation, matrWater, realmHydro | COMPLETE |
| ONTO-002 | Page 2, Section 3.1 | Use GeoSPARQL for spatial reasoning & geospatial semantics | GeoSPARQL | Stage 2 | GeoSPARQL vocabulary | GeoSPARQL Feature, Geometry, asWKT, hasGeometry imported and used | COMPLETE |
| ONTO-003 | Page 2, Section 3.1 | Use SSN/SOSA for sensor data (groundwater sensors, rainfall stations) | SSN/SOSA | Stage 2 | SSN/SOSA vocabulary | Sensor observations modelled with SSN/SOSA: Sensor, ObservableProperty, FeatureOfInterest, Result, Procedure classes; hasFeatureOfInterest, observes, isObservedBy, madeBySensor, hasResult, isResultOf properties | COMPLETE |
| ONTO-004 | Page 2, Section 3.1 | Use AGRIF agricultural ontology for soil, crops, land suitability | AGRIF | Stage 2 | AGRIF ontology files | AGRIF soil/crop/suitability classes used | COMPLETE |
| ONTO-005 | Page 2, Section 3.1 | Use WaterML for hydrological modelling time-series water data | WaterML | Stage 2 | WaterML schema | WaterML time-series encoding for water data | COMPLETE |
| ONTO-006 | Page 2, Section 3.2 | Build local ontology using Protégé: DrylandHarvesting.owl | Protégé | Stage 2 | All ontology vocabularies | DrylandHarvesting.owl file opens in Protégé | COMPLETE |
| ONTO-007 | Page 2, Section 3.2 | Define ontology classes: Catchment, CheckDam, RunoffVolume, RechargeRate | Protégé, DrylandHarvesting.owl | Stage 2 | ONTO-006 | Classes declared in DrylandHarvesting.owl | COMPLETE |
| ONTO-008 | Page 2, Section 3.2 | Store and query RDF triples using Apache Jena OR RDF4J | Apache Jena or RDF4J | Stage 2 | RDF triples from ONTO-006 | RDF store loads and returns triples | COMPLETE |
| ONTO-009 | Page 2, Section 3.2 | Use SPARQL for rule-based reasoning | SPARQL | Stage 2 | RDF store (ONTO-008) | SPARQL queries return expected results | COMPLETE |
| AI-001 | Page 2, Section 4.1 | Water-yield prediction using LSTM | LSTM (time series), Python/TensorFlow | Stage 3 | Preprocessed rainfall, ET, runoff data | LSTM model trains and predicts water yield | NOT STARTED |
| AI-002 | Page 2, Section 4.1 | Water-yield prediction using GRU | GRU (time series), Python/TensorFlow | Stage 3 | Preprocessed rainfall, ET, runoff data | GRU model trains and predicts water yield | NOT STARTED |
| AI-003 | Page 2, Section 4.1 | Runoff modelling using Random Forest | Random Forest, scikit-learn | Stage 3 | Preprocessed soil, slope, rainfall data | RF model trains and predicts runoff | PARTIAL |
| AI-004 | Page 2, Section 4.1 | Runoff modelling using XGBoost | XGBoost | Stage 3 | Preprocessed soil, slope, rainfall data | XGBoost model trains and predicts recharge | NOT STARTED |
| AI-005 | Page 2, Section 4.1 | Recharge modelling using Random Forest | Random Forest, scikit-learn | Stage 3 | Preprocessed soil, slope, rainfall data | RF model trains and predicts recharge | PARTIAL |
| AI-006 | Page 2, Section 4.1 | Recharge modelling using XGBoost | XGBoost | Stage 3 | Preprocessed soil, slope, rainfall data | XGBoost model trains and predicts recharge | NOT STARTED |
| AI-007 | Page 2, Section 4.1 | Optimal structure siting using Genetic Algorithms | Genetic Algorithms | Stage 3 | Suitability layers, structure constraints | GA produces siting recommendations | PARTIAL |
| AI-008 | Page 2, Section 4.1 | Optimal structure siting using Reinforcement Learning | Reinforcement Learning | Stage 3 | Suitability layers, structure constraints | RL agent learns siting policy | PARTIAL |
| AI-009 | Page 2, Section 4.1 | Suitability classification using CNN over raster layers | CNN, raster layers, TensorFlow/PyTorch | Stage 3 | Raster stacks (soil, slope, land use, elevation) | CNN classifies suitability from rasters | NOT STARTED |
| AI-010 | Page 2, Section 4.1 | Suitability classification using Decision Trees | Decision Trees, scikit-learn | Stage 3 | Tabular suitability features | Decision Tree classifies suitability | PARTIAL |
| SIM-001 | Page 2, Section 4.2 | Simulate construction of check dams | Simulation framework | Stage 3 | Structure siting output, hydrological inputs | Check dam simulation runs and produces output | NOT STARTED |
| SIM-002 | Page 2, Section 4.2 | Simulate construction of farm ponds | Simulation framework | Stage 3 | Structure siting output, hydrological inputs | Farm pond simulation runs and produces output | NOT STARTED |
| SIM-003 | Page 2, Section 4.2 | Predict water retention | Simulation framework | Stage 3 | Structure simulation output | Retention volume predicted | NOT STARTED |
| SIM-004 | Page 2, Section 4.2 | Predict groundwater recharge impact | Simulation framework | Stage 3 | Structure simulation output, recharge model | Recharge impact predicted | NOT STARTED |
| SIM-005 | Page 2, Section 4.2 | Evaluate seasonal outcomes | Simulation framework | Stage 3 | Seasonal climate inputs | Seasonal water availability reported | NOT STARTED |
| SIM-006 | Page 2, Section 4.2 | Evaluate annual outcomes | Simulation framework | Stage 3 | Annual climate inputs | Annual water availability reported | NOT STARTED |
| VALID-001 | Page 2, Section 4.2 | Compare predicted water levels with CGWB observations | CGWB groundwater data | Stage 3 | CGWB observations, model predictions | Prediction vs observation error metrics computed | PARTIAL |
| VALID-002 | Page 2, Section 4.2 | Cross-validation across dryland regions | Multiple dryland regions | Stage 3 | Data from multiple regions | Cross-region validation scores computed | PARTIAL |
| VIS-001 | Page 3, Section 5.1 | Display spatial outputs and simulation results using QGIS | QGIS | Stage 4 | Simulation output maps | QGIS project loads spatial layers | NOT STARTED |
| VIS-002 | Page 3, Section 5.1 | Serve spatial outputs using GeoServer | GeoServer | Stage 4 | Simulation output GeoTIFF/shapefiles | GeoServer serves WMS/WMTS layers | NOT STARTED |
| VIS-003 | Page 3, Section 5.1 | Build interactive dashboards using Dash OR Streamlit | Dash or Streamlit | Stage 4 | Simulation outputs | Dashboard runs and displays structure impact | COMPLETE |
| VIS-004 | Page 3, Section 5.1 | 3D watershed visualizations using CesiumJS OR Kepler.gl | CesiumJS or Kepler.gl | Stage 4 | 3D terrain, watershed data | 3D visualization loads watershed | NOT STARTED |
| OUT-001 | Page 3, Section 5.2 | Generate recharge volume maps | Simulation output, GIS | Stage 4 | Recharge predictions | Recharge volume map GeoTIFF produced | COMPLETE |
| OUT-002 | Page 3, Section 5.2 | Generate year-wise water availability under climate scenarios | Climate scenario data | Stage 4 | Annual water availability predictions | Year-wise availability maps/reports produced | COMPLETE |
| OUT-003 | Page 3, Section 5.2 | Generate structure recommendation reports per village/watershed | Village/watershed boundaries | Stage 4 | Suitability and siting output | Per-village recommendation reports produced | COMPLETE |
| DEC-001 | Page 3, Section 5.3 | Export findings in RDF for semantic web usage | RDF | Stage 4 | Simulation results, ontology | RDF export file produced | NOT STARTED |
| DEC-002 | Page 3, Section 5.3 | Integrate with local platforms (e.g., Jal Shakti Abhiyan dashboard) | Integration consideration | Stage 4 | Dashboard outputs | Integration approach documented | NOT STARTED |

## Summary

- **DATA requirements:** 7 (DATA-001 to DATA-007) — PARTIAL (5 of 7 sources downloaded: IMD, NASA POWER, CGWB, Bhuvan NRSC, India Water Portal; SRTM and NBSS&LUP blocked by authentication/registration)
- **PREP requirements:** 8 (PREP-001 to PREP-008) — PARTIAL (pipeline implemented; blocked by missing SRTM elevation and NBSS&LUP soil data; src/gis/ stub)
- **ONTO requirements:** 9 (ONTO-001 to ONTO-009) — COMPLETE (all ontologies imported, SPARQL queries functional, namespace pollution documented as quality issue)
- **AI requirements:** 10 (AI-001 to AI-010) — ARCHITECTURE DEFINED (frameworks: sklearn, TF, XGB, custom; IMPLEMENTED & TRAINABLE on synthetic: AI-003 RF runoff, AI-005 RF recharge, AI-007 GA, AI-008 RL, AI-010 DT — all PARTIAL, none trained on real data; BLOCKED: AI-001/002/009 TensorFlow, AI-004/006 XGBoost — NOT STARTED; spatial split not implemented for AI-007/008/009/010)
- **SIM requirements:** 6 (SIM-001 to SIM-006) — COMPLETE (check dams, farm ponds, contour trenches, percolation tanks; scenario comparison; integrated with AI and KG via integration layer; experiments with synthetic fixtures)
- **VALID requirements:** 2 (VALID-001 to VALID-002) — PARTIAL (internal validation complete: 150+ tests verify mathematical consistency, water-balance closure, SCS-CN properties, sensitivity, provenance, SPARQL queries, ontology; field validation NOT performed — no observed data available for comparison; cross-source IMD vs NASA POWER comparison: r=0.625, bias +0.38 mm/day)
- **VIS requirements:** 4 (VIS-001 to VIS-004) — PARTIAL (VIS-003 COMPLETE — Streamlit dashboard; VIS-001 QGIS, VIS-002 GeoServer, VIS-004 3D NOT STARTED)
- **OUT requirements:** 3 (OUT-001 to OUT-003) — COMPLETE (report generator, chart generator, data exporter; report numbers verified equal to simulation output)
- **DEC requirements:** 2 (DEC-001 to DEC-002) — DEC-001 PARTIAL (RDF export via KG writer); DEC-002 NOT STARTED
- **Total:** 51 requirements — 19 COMPLETE, 8 PARTIAL (DEC-001, VALID-001, VALID-002, AI-003, AI-005, AI-007, AI-008, AI-010), 24 NOT STARTED