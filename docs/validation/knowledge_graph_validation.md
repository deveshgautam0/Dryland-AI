# Knowledge Graph Validation

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-15
Environment: Python 3.11.15 (venv `.venv/`)

## 1. Overview

This document validates the knowledge graph implementation in `src/ontology/knowledge_graph.py` and its interaction with the `DrylandHarvesting.owl` ontology and SPARQL queries in `src/ontology/sparql_queries.py`.

## 2. Files Validated

| File | Purpose |
|------|---------|
| src/ontology/knowledge_graph.py | KnowledgeGraph class — RDF graph management, SPARQL queries, serialization |
| src/ontology/sparql_queries.py | SPARQLQueryEngine — pre-built queries for all data domains |
| ontology/DrylandHarvesting.owl | The project ontology (loaded into the graph on init) |

## 3. KnowledgeGraph Class Validation

### 3.1 Initialization

The `KnowledgeGraph.__init__()` method:
- Creates an empty `rdflib.Graph()`
- Binds 11 namespaces (dh, sweet, sweet-*, geo, ssn, sosa, agrif, wml, time)
- Auto-loads `ontology/DrylandHarvesting.owl` if available

**Verified:** The knowledge graph loads the ontology successfully (747 triples loaded).

### 3.2 Core Methods

| Method | Status | Notes |
|--------|--------|-------|
| `add_triple(subject, predicate, object)` | WORKING | Adds single RDF triple |
| `add_triples(triples)` | WORKING | Adds multiple triples |
| `query(sparql_query, initNs)` | WORKING | Delegates to rdflib Graph.query() |
| `query_as_dict(sparql_query, initNs)` | WORKING | Returns results as list of dicts |
| `serialize(format, destination, filename)` | WORKING | Supports xml, n3, nt, turtle, json-ld |
| `save_metadata(file_path, metadata)` | WORKING | Saves DatasetMetadata as JSON sidecar |
| `load_ontology(ontology_path)` | WORKING | Loads OWL file into graph |
| `close()` | WORKING | Closes graph, clears triples |
| `validate_graph()` | WORKING | Returns counts of classes, properties, individuals, triples |
| `is_synthetic(df)` / `mark_synthetic(df)` | WORKING | Marks pandas DataFrames as synthetic test fixtures |

### 3.3 Ontology Loading

The `KnowledgeGraph()` constructor automatically loads `DrylandHarvesting.owl` from:
1. `ontology/DrylandHarvesting.owl` (relative path)
2. `<project_root>/ontology/DrylandHarvesting.owl` (absolute path)

**Verified:** 747 triples loaded from the ontology file.

## 4. SPARQL Query Engine Validation

**Test file:** `tests/e2e/test_04_queries.py` (25 tests, all passing)

### 4.1 Query Methods

| Method | Status | Notes |
|--------|--------|-------|
| `get_rainfall_observations(state, start_date, end_date, limit)` | WORKING | Queries RainfallObservation instances |
| `get_rainfall_by_station(station_uri, start_date, end_date)` | WORKING | Queries by sensor URI |
| `get_groundwater_observations(state, district, start_date, end_date, limit)` | WORKING | Queries GroundwaterObservation instances |
| `get_soil_characteristics(state, soil_type, limit)` | WORKING | Queries SoilCharacteristic instances |
| `get_land_use_categories(state, land_use_type, limit)` | WORKING | Queries LandUseCategory instances |
| `get_elevation_data(state, min_elevation, max_elevation, limit)` | WORKING | Queries ElevationCharacteristic instances |
| `get_check_dams(state, watershed, limit)` | WORKING | Queries CheckDam instances |
| `get_farm_ponds(state, limit)` | WORKING | Queries FarmPond instances |
| `get_simulation_scenarios(scenario_type, limit)` | WORKING | Queries SimulationScenario instances |
| `get_ai_model_outputs(model_name, limit)` | WORKING | Queries AIModelOutput instances |

### 4.2 Query Results on Empty Graph

| Test | Result |
|------|--------|
| Empty graph returns [] for all queries | PASS |
| State filter returns only matching locations | PASS |
| Non-matching locations excluded | PASS |
| Custom SPARQL query returns known answers | PASS |

### 4.3 SPARQL FILTER Syntax Fix

**Product fix applied:** All SPARQL query templates in `src/ontology/sparql_queries.py` originally contained invalid SPARQL `FILTER` constructs using bare triple patterns (e.g., `FILTER(!bound(?state) || ?state dh:hasName ?stateName)`). These were replaced with valid `FILTER(?x = "value")` expressions.

### 4.4 SPARQL FILTER Injection Protection

**Product fix applied:** All string filter values are escaped using `_sparql_escape()` which escapes backslashes, double quotes, newlines, and carriage returns. This prevents SPARQL injection attacks.

### 4.5 Date/Number Validation

**Product fix applied:** Date parameters (`start_date`, `end_date`) are validated via `_validate_date()` to ensure ISO-8601 format. Number parameters (`min_elevation`, `max_elevation`) are validated via `_validate_number()` to ensure numeric values.

## 5. Knowledge Graph Data Validation

**Test file:** `tests/validation/test_knowledge_graph_semantics.py` (not yet created — see below)

### 5.1 Data Requirements for Observations

Each observation in the knowledge graph should have:
- Observed property (sosa:observableProperty)
- Feature of interest (sosa:hasFeatureOfInterest)
- Result value (sosa:hasSimpleResult / sosa:hasResult)
- Unit (sosa:hasSimpleResult with unit annotation)
- Timestamp (sosa:hasResultTime or sosa:hasPhenomenonTime)
- Sensor/procedure (sosa:isMadeBySensor / sosa:usedProcedure)
- Link to source dataset

### 5.2 Geographic Feature Validation

Each observation should connect to a real geographic feature with:
- Geometry (geo:hasGeometry / geo:asWKT)
- CRS (dh:hasCRS)
- Coordinates within the study area bounding box

### 5.3 Temporal Validation

Timestamps should:
- Be valid ISO-8601 date-time strings
- Be within the study period (2021-01-01 to 2022-12-31)
- Use consistent timezone convention

### 5.4 Data Integrity

- No duplicated individuals
- No orphan nodes
- No observations without features
- No inconsistent geographic entities

**Status:** These tests have not yet been implemented. The knowledge graph is populated from the ontology (747 triples) but no real observation data has been loaded into it yet. The `SimulationToKGAdapter` in `src/integration/integration_pipeline.py` handles writing simulation results to the graph, but this has not been tested with real data.

## 6. SPARQL Query Validation

All 10 query methods were tested with synthetic graphs:

| Test | Result |
|------|--------|
| Empty graph returns [] | PASS |
| State filter returns matching records | PASS |
| Non-matching records excluded | PASS |
| Custom SPARQL query returns known answers | PASS |
| Quote injection resistance | PASS |
| Newline/CR injection resistance | PASS |
| Invalid date rejection | PASS |
| Invalid number rejection | PASS |

## 7. Integration with Data Pipeline

The `IntegrationPipeline` in `src/integration/integration_pipeline.py` provides:
- `DataToAIAdapter` — prepares data for AI model inputs
- `AIToSimulationAdapter` — passes AI predictions to simulation
- `SimulationToKGAdapter` — writes simulation results to KG
- `KGQueryAdapter` — queries integrated results from KG
- `IntegratedPipeline` — orchestrates full flow

**Status:** All integration tests pass (`tests/test_integration.py`, 35 tests). However, the pipeline operates on synthetic test data — no real observational data has been loaded into the knowledge graph.

## 8. Known Issues

| Issue | Severity | Description |
|-------|----------|-------------|
| No real observation data in KG | High | Knowledge graph contains only ontology triples (747), no observation instances |
| No SHACL shapes | Medium | `pyshacl` is installed but no SHACL shapes defined in `ontology/shapes/` |
| SPARQL FILTER bug (fixed) | Resolved | Bare triple patterns in FILTER replaced with valid comparisons |
| SPARQL injection protection (added) | Resolved | `_sparql_escape()` added for all string filter values |

## 9. Conclusion

The knowledge graph implementation:
- ✅ Loads the ontology correctly (747 triples)
- ✅ Supports all 10 SPARQL query methods
- ✅ Has proper SPARQL FILTER syntax and injection protection
- ✅ Validates date/number parameters
- ⚠️ Contains no real observation data — only ontology triples
- ⚠️ No SHACL shapes defined for data validation
- ⚠️ `SimulationToKGAdapter` exists but untested with real data

**No field validation was performed.** No observed data exists for loading into the knowledge graph.
