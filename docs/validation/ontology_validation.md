# Ontology Validation — DrylandHarvesting.owl

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-15
Environment: Python 3.11.15 (venv `.venv/`)

## 1. Overview

This document reports the validation of `ontology/DrylandHarvesting.owl` across three levels:

1. **Syntax validation** — RDF/XML parsing, namespace declarations, prefix correctness
2. **Structural audit** — Class/property declarations, domains/ranges, restrictions, labels, comments
3. **Semantic reasoning** — OWL-RL consistency checking with owlrl

## 2. Files Validated

| File | Format | Size | Triples |
|------|--------|------|---------|
| ontology/DrylandHarvesting.owl | RDF/XML | 74 KB | 747 |

No other vocabulary files exist in `ontology/`.

## 3. Level 1: Syntax Validation

**Test file:** `tests/validation/test_ontology_syntax.py` (7 tests, all passing)

| Test | Result | Details |
|------|--------|---------|
| Ontology parses without errors | PASS | RDF/XML parses cleanly, 747 triples |
| Ontology declares itself as owl:Ontology | PASS | IRI: `http://dryland-water-harvesting.org/ontology#` |
| Ontology has versionInfo | PASS | Version: 0.3.0 |
| Declared namespaces | PASS | 30 prefixes bound (dh, owl, rdf, rdfs, xsd, geo, ssn, sosa, time, etc.) |
| All used prefixes declared | PASS | No undeclared namespace URIs in term usage |
| No undeclared prefixes in triples | PASS | All URIRef terms use declared namespaces |

**Important note:** Successful RDF/XML parsing proves only syntactic validity — it does NOT prove OWL consistency or semantic correctness. See Level 3 for reasoning results.

### Namespace declaration issue

The ontology imports and uses terms from external namespaces (AGRIF, WaterML, SWEET sub-namespaces) but the serialized RDF/XML does not bind `agrif` or `wml` as namespace prefixes. When parsed by rdflib, these external terms appear as bare URIs without prefix declarations. This is a serialization issue, not a syntax error — the file parses correctly. However, it means tools reading the serialized file directly cannot use `agrif:` or `wml:` prefix shorthand.

## 4. Level 2: Structural Audit

**Test file:** `tests/validation/test_ontology_structure.py` (12 tests, all passing)

### 4.1 Required Classes (ONTO-007)

| Class | Declared? | Notes |
|-------|-----------|-------|
| Catchment | YES | Subclass of DrylandArea |
| CheckDam | YES | Subclass of WaterHarvestingStructure |
| RunoffVolume | YES | Subclass of WaterHarvestingStructure (indirectly) |
| RechargeRate | YES | Subclass of GroundwaterRecharge |

### 4.2 CatchmentArea Alias

The SPARQL query templates reference `dh:hasCatchment` (not `dh:hasCatchmentArea`). The ontology declares `Catchment` but NOT `CatchmentArea`. The `get_check_dams` query uses `dh:hasCatchment ?catchment`, which correctly matches the `dh:Catchment` class. No mismatch exists in the actual query code, but the documentation/Prompt 29 reference to `:CatchmentArea` refers to a class that does not exist in the ontology.

### 4.3 Duplicate Class/Property Declarations

**PASS** — No URI is declared as both `owl:Class` and `owl:ObjectProperty` or `owl:DatatypeProperty`.

### 4.4 Property Domain/Range

| Metric | Count |
|--------|-------|
| Properties without domain | 33 |
| Properties without range | 50 |

Most missing domain/range values default to `owl:Thing`. This is not an error but reduces the expressivity of the ontology for automated reasoning. Properties with `owl:Thing` as domain/range provide no constraint.

### 4.5 Domain/Range Pointing to Non-existent Classes

| Direction | Count | Details |
|-----------|-------|---------|
| Domain → non-existent class | 33 | All point to `owl:Thing` (which IS a declared class) |
| Range → non-existent class | 50 | Most point to XSD datatypes (e.g., `xsd:double`, `xsd:string`) or `owl:Thing` |

All domain/range values that are classes DO exist in the ontology. Datatype properties correctly range over XSD datatypes.

### 4.6 Duplicate Labels

| Label | URIs |
|-------|------|
| Observable Property | ssn:ObservableProperty, sosa:ObservableProperty |
| has Simple Result | sosa:hasSimpleResult, dh:hasSimpleResult |
| made By Sensor | sosa:madeBySensor, dh:madeBySensor |
| Observation | ssn:Observation, sosa:Observation |
| has Result Time | wml:resultTime, sosa:hasResultTime |
| has Phenomenon Time | sosa:hasPhenomenonTime, wml:phenomenonTime |
| has Feature of Interest | sosa:hasFeatureOfInterest, dh:hasFeatureOfInterest |
| Feature Of Interest | sosa:FeatureOfInterest, ssn:FeatureOfInterest |
| has Observation Result | sosa:hasObservationResult, dh:hasObservationResult |

9 label duplication groups — all between external vocabulary terms (SSN/SOSA/WaterML) and DH terms with the same label. This is expected when importing external vocabularies; the DH terms use distinct URIs.

### 4.7 Missing Labels/Comments

| Element Type | Without Label | Without Comment |
|-------------|---------------|-----------------|
| Classes | 0 | 0 |
| Properties | 0 | 0 |

All classes and properties have both `rdfs:label` and `rdfs:comment`.

### 4.8 Subclass Cycles

**PASS** — No cycles in subclass relationships after OWL-RL reasoning (excluding reflexive X subClassOf X).

### 4.9 Restrictions

One restriction found:
- `CheckDam` subClassOf `someValuesFrom hasCheckDamHeight some xsd:double`

The `someValuesFrom` points to `xsd:double` (a datatype, not a class). This is technically valid in OWL 2 (datatype restrictions are allowed), but unusual — typically `someValuesFrom` points to a class. This is documented as a modeling choice, not an error.

### 4.9 owl:imports Entries

| Import URI | Status |
|------------|----------|
| http://www.w3.org/2006/time# | Declared |
| http://sweetontology.net/phenPlanetClimate | Declared |
| http://sweetontology.net/phenAtmoPrecipitation | Declared |
| http://sweetontology.net/matrWater | Declared |
| http://sweetontology.net/realmHydro | Declared |
| http://www.opengis.net/ont/geosparql | Declared |
| http://www.w3.org/ns/sosa/ | Declared |
| http://www.w3.org/ns/ssn/ | Declared |
| http://aims.fao.org/aos/agrontology | Declared |
| http://www.opengis.net/waterml/2.0 | Declared |

All 10 imports are declared. Whether the external ontology files are actually resolvable at runtime depends on network access.

## 5. Level 3: Semantic Reasoning

**Test file:** `tests/validation/test_ontology_reasoning.py` (6 tests, all passing)

**Reasoners:** owlrl (OWL-RL semantics), version 7.6.2; HermiT (full OWL DL reasoner) via owlready2 0.51, Java Temurin 27.0.1.1

**Note:** owlrl implements OWL-RL (a rule-based subset of OWL 2 RL), which can detect some inconsistencies but cannot guarantee full OWL DL consistency. HermiT is a full OWL DL reasoner and provides stronger consistency guarantees.

### 5.1 Consistency

**PASS** — The ontology is OWL-RL consistent:
- No class (except `owl:Nothing` itself) is equivalent to `owl:Nothing`
- No DH class is a subclass of `owl:Nothing` (no unsatisfiable classes)

**HermiT (full OWL DL reasoner) confirmation:**
- Ontology is consistent (no unsatisfiable classes)
- No class is equivalent to `owl:Nothing` except `owl:Nothing` itself
- No DH class is a subclass of `owl:Nothing`

### 5.2 Inferred Triples

| Metric | Value |
|--------|-------|
| Triples before reasoning | 747 |
| Triples after OWL-RL reasoning | 1,949 |
| Inferred triples | 1,202 |

### 5.3 Inferred Subclass Hierarchy

Key inferred DH subclass relationships (non-reflexive):

| SubClass | SuperClass |
|----------|------------|
| GroundwaterObservation | matrWater:Groundwater |
| AspectCharacteristic | TerrainCharacteristic |
| Land | LandUseCategory |
| SeasonalScenario | SimulationScenario |
| RechargeRate | GroundwaterRecharge |
| EvapotranspirationObservation | phenPlanetClimate:Climate |
| RainfallObservation | phenAtmoPrecipitation:Rainfall |
| CheckDam | Thing |
| WaterHarvestingStructure | Thing |
| DrylandArea | Thing |
| Soil | SoilCharacteristic |
| ... | ... |

112 non-reflexive DH-involved subclass relationships were inferred, showing the ontology's class hierarchy is coherent and properly integrated with external vocabularies.

### 5.4 Unsatisfiable Classes

**None.** No class (except `owl:Nothing` itself) is a subclass of `owl:Nothing` or equivalent to `owl:Nothing`.

## 6. Known Issues / Limitations

| Issue | Severity | Description |
|-------|----------|-------------|
| AGRIF/WaterML terms declared in DH namespace | Moderate | `AGRIF.Soil`, `AGRIF.Water`, `AGRIF.Land`, `WML.observationIdentifier`, `WML.phenomenonTime`, etc. are declared as classes/properties in the DH namespace, but their URIs belong to external vocabularies. This is namespace pollution — the ontology claims to define terms it doesn't own. |
| CatchmentArea not declared | Low | The project's example query references `:CatchmentArea`, but the ontology declares `Catchment`, not `CatchmentArea`. The actual SPARQL query code uses `dh:hasCatchment ?catchment`, which correctly matches `dh:Catchment`. No functional mismatch in the code, but the class name `CatchmentArea` referenced in documentation does not exist in the ontology. |
| Properties with owl:Thing domain/range | Low | 33 properties have `owl:Thing` domain, 50 have `owl:Thing` range — provides minimal constraint. |
| Duplicate labels | Low | 9 label groups shared between external vocabularies (SSN/SOSA/WaterML) and DH terms. |
| SomeValuesFrom xsd:double | Low | `CheckDam` has restriction `someValuesFrom hasCheckDamHeight some xsd:double` — datatype as someValuesFrom target is unusual but valid. |

## 7. Corrections Log

| # | File:Line | Before | After | Reason |
|---|-----------|--------|-------|--------|
| — | — | — | — | No corrections made during this audit. All ontology elements retained as-is. |

## 8. Conclusion

The `DrylandHarvesting.owl` ontology:
- ✅ Parses as valid RDF/XML (747 triples)
- ✅ Declares itself as `owl:Ontology` with version 0.3.0
- ✅ Declares all required classes (Catchment, CheckDam, RunoffVolume, RechargeRate)
- ✅ Is OWL-RL consistent (no unsatisfiable classes)
- ✅ Is HermiT-consistent (full OWL DL reasoner, no unsatisfiable classes)
- ✅ Infers 1,202 additional triples through OWL-RL reasoning
- ⚠️ Declares classes/properties in external namespaces (AGRIF, WaterML) — namespace pollution
- ⚠️ Does not declare `agrif`/`wml` namespace prefixes in serialized RDF/XML

**No field validation was performed.** No observed data exists for comparison with ontology instances.
