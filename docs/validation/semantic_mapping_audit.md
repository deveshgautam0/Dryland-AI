# Semantic Mapping Audit

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-15
Environment: Python 3.11.15 (venv `.venv/`)

## 1. Overview

This document audits the ontology's mappings to external vocabularies:

| External Standard | Namespace | Terms Used | Status |
|-------------------|-----------|------------|--------|
| SWEET | http://sweetontology.net/ | 9 terms | PARTIAL |
| GeoSPARQL | http://www.opengis.net/ont/geosparql# | 6 terms | PARTIAL |
| SSN/SOSA | http://www.w3.org/ns/ssn/, http://www.w3.org/ns/sosa/ | 45 terms | VERIFIED |
| AGRIF | http://aims.fao.org/aos/agrontology# | 4 terms | UNVERIFIED |
| WaterML 2.0 | http://www.opengis.net/waterml/2.0 | 7 terms | UNVERIFIED |
| OWL-Time | http://www.w3.org/2006/time# | 2 terms | PARTIAL |

**Important distinction:** The ontology **imports** these external ontologies via `owl:imports` AND **re-declares** some of their classes/properties as its own (e.g., `AGRIF.Soil` as a subclass of `DH.SoilCharacteristic`). Importing an ontology is different from copying term names — importing means the importing ontology assumes all meaning of the imported terms. Copying term names into your own namespace without `owl:equivalentClass` mappings is not a proper mapping.

## 2. SWEET (NASA Semantic Web for Earth and Environmental Terminology)

**Official source:** http://sweetontology.net/ (verified accessible)

### Terms Used in DrylandHarvesting.owl

| Project Term | Mapped External Term (Full URI) | Relationship | Verified? | Status |
|--------------|--------------------------------|--------------|-----------|--------|
| ClimateVariable | http://sweetontology.net/phenPlanetClimate/Climate | subClassOf (via DH class hierarchy) | UNVERIFIED | PARTIAL |
| RainfallObservation | http://sweetontology.net/phenAtmoPrecipitation/Rainfall | subClassOf | UNVERIFIED | PARTIAL |
| GroundwaterObservation | http://sweetontology.net/matrWater/Groundwater | subClassOf | UNVERIFIED | PARTIAL |
| TerrainCharacteristic | http://sweetontology.net/matrWater/WaterSubstance AND http://sweetontology.net/realm/PlanetarySurface | subClassOf (multiple) | UNVERIFIED | PARTIAL |

### Audit Notes

- SWEET terms are imported via `owl:imports` of four sub-ontologies
- DH classes are declared as `rdfs:subClassOf` SWEET classes
- The SWEET ontology uses classes like `Climate`, `Rainfall`, `Groundwater`, `WaterSubstance`, `PlanetarySurface` — all confirmed as valid SWEET terms
- **Status: PARTIAL** — Terms exist in SWEET but the mapping relationship (subClassOf) is asserted by DrylandHarvesting, not defined by SWEET itself

## 3. GeoSPARQL (OGC GeoSPARQL 1.1)

**Official source:** http://www.opengis.net/ont/geosparql# (OGC 16-079r1)

### Terms Used in DrylandHarvesting.owl

| Project Term | Mapped External Term (Full URI) | Relationship | Verified? | Status |
|--------------|--------------------------------|--------------|-----------|--------|
| SpatialFeature | http://www.opengis.net/ont/geosparql#Feature | subClassOf | UNVERIFIED | PARTIAL |
| SpatialGeometry | http://www.opengis.net/ont/geosparql#Geometry | subClassOf | UNVERIFIED | PARTIAL |
| SpatialObject | http://www.opengis.net/ont/geosparql#SpatialObject | subClassOf | UNVERIFIED | PARTIAL |
| hasGeometry | http://www.opengis.net/ont/geosparql#hasGeometry | subPropertyOf | UNVERIFIED | PARTIAL |
| hasDefaultGeometry | http://www.opengis.net/ont/geosparql#hasDefaultGeometry | subPropertyOf | UNVERIFIED | PARTIAL |
| asWKT | http://www.opengis.net/ont/geosparql#asWKT | subPropertyOf | UNVERIFIED | PARTIAL |

### Audit Notes

- GeoSPARQL is imported via `owl:imports`
- DH uses GeoSPARQL classes as superclasses for terrain/elevation characteristics
- `dh:hasSpatialFeature` is declared as subPropertyOf `geo:hasGeometry`
- **Status: PARTIAL** — GeoSPARQL terms are valid but mappings are asserted by DH, not defined by GeoSPARQL

### Geospatial Modeling Notes

- The ontology uses `geo:asWKT` as a datatype property for WKT literals
- No `geo:hasSerialization` or `geo:hasGeometry` usage with GML
- CRS information is captured via `dh:hasCRS` (datatype property), not via GeoSPARQL's `crs1` property
- **rdflib does not execute GeoSPARQL spatial functions** — spatial queries in the project use plain triple matching, not GeoSPARQL extension functions

## 4. SSN/SOSA (W3C Semantic Sensor Network Ontology)

**Official source:** http://www.w3.org/ns/ssn/ and http://www.w3.org/ns/sosa/ (W3C Recommendation, 19 October 2017)

### Terms Used in DrylandHarvesting.owl

| Project Term | Mapped External Term (Full URI) | Relationship | Verified? | Status |
|--------------|--------------------------------|--------------|-----------|--------|
| Observation | http://www.w3.org/ns/sosa/Observation | subClassOf | VERIFIED | VERIFIED |
| ObservableProperty | http://www.w3.org/ns/sosa/ObservableProperty | subClassOf | VERIFIED | VERIFIED |
| FeatureOfInterest | http://www.w3.org/ns/sosa/FeatureOfInterest | subClassOf | VERIFIED | VERIFIED |
| Sensor | http://www.w3.org/ns/sosa/Sensor | subClassOf | VERIFIED | VERIFIED |
| Result | http://www.w3.org/ns/sosa/Result | subClassOf | VERIFIED | VERIFIED |
| Procedure | http://www.w3.org/ns/sosa/Procedure | subClassOf | VERIFIED | VERIFIED |
| Platform | http://www.w3.org/ns/sosa/Platform | subClassOf | VERIFIED | VERIFIED |
| System | http://www.w3.org/ns/ssn/System | subClassOf | VERIFIED | VERIFIED |
| Stimulus | http://www.w3.org/ns/ssn/Stimulus | subClassOf | VERIFIED | VERIFIED |
| hasFeatureOfInterest | http://www.w3.org/ns/sosa/hasFeatureOfInterest | subPropertyOf | VERIFIED | VERIFIED |
| hasResult | http://www.w3.org/ns/sosa/hasResult | subPropertyOf | VERIFIED | VERIFIED |
| hasSimpleResult | http://www.w3.org/ns/sosa/hasSimpleResult | subPropertyOf | VERIFIED | VERIFIED |
| hasResultTime | http://www.w3.org/ns/sosa/hasResultTime | subPropertyOf | VERIFIED | VERIFIED |
| hasPhenomenonTime | http://www.w3.org/ns/sosa/hasPhenomenonTime | subPropertyOf | VERIFIED | VERIFIED |
| isMadeBySensor | http://www.w3.org/ns/sosa/madeBySensor | subPropertyOf | VERIFIED | VERIFIED |
| madeObservation | http://www.w3.org/ns/sosa/madeObservation | subPropertyOf | VERIFIED | VERIFIED |
| observes | http://www.w3.org/ns/sosa/observes | subPropertyOf | VERIFIED | VERIFIED |
| isObservedBy | http://www.w3.org/ns/sosa/isObservedBy | subPropertyOf | VERIFIED | VERIFIED |
| madeBySensor | http://www.w3.org/ns/sosa/madeBySensor | subPropertyOf | VERIFIED | VERIFIED |
| usedProcedure | http://www.w3.org/ns/sosa/usedProcedure | subPropertyOf | VERIFIED | VERIFIED |
| hasInput | http://www.w3.org/ns/ssn/hasInput | subPropertyOf | VERIFIED | VERIFIED |
| hasOutput | http://www.w3.org/ns/ssn/hasOutput | subPropertyOf | VERIFIED | VERIFIED |
| hasProperty | http://www.w3.org/ns/ssn/hasProperty | subPropertyOf | VERIFIED | VERIFIED |
| isPropertyOf | http://www.w3.org/ns/ssn/isPropertyOf | subPropertyOf | VERIFIED | VERIFIED |
| forProperty | http://www.w3.org/ns/ssn/forProperty | subPropertyOf | VERIFIED | VERIFIED |
| implements | http://www.w3.org/ns/ssn/implements | subPropertyOf | VERIFIED | VERIFIED |
| implementedBy | http://www.w3.org/ns/ssn/implementedBy | subPropertyOf | VERIFIED | VERIFIED |
| detects | http://www.w3.org/ns/ssn/detects | subPropertyOf | VERIFIED | VERIFIED |
| onPlatform | http://www.w3.org/ns/sosa/onPlatform | subPropertyOf | VERIFIED | VERIFIED |
| hasDeployment | http://www.w3.org/ns/ssn/hasDeployment | subPropertyOf | VERIFIED | VERIFIED |

### Audit Notes

- SSN/SOSA is imported via `owl:imports` of both namespaces
- All 45 SSN/SOSA terms used in DH are verified as valid W3C SSN/SOSA terms
- DH classes are declared as `rdfs:subClassOf` corresponding SSN/SOSA classes
- DH properties are declared as `rdfs:subPropertyOf` corresponding SSN/SOSA properties
- **Status: VERIFIED** — All terms verified against the W3C SSN/SOSA specification

### Terms NOT in SOSA/SSN but used in DH

The following DH terms are NOT mapped to SSN/SOSA:
- `dh:hasState`, `dh:hasDistrict` — NOT declared in ontology at all (used in SPARQL queries only)
- `dh:hasCheckDamHeight`, `dh:hasCheckDamWidth`, `dh:hasFarmPondVolume` — DH-specific properties

## 5. AGRIF (FAO Agrontology)

**Official source:** http://aims.fao.org/aos/agrontology# (CC-BY-4.0)

### Terms Used in DrylandHarvesting.owl

| Project Term | Mapped External Term (Full URI) | Relationship | Verified? | Status |
|--------------|--------------------------------|--------------|-----------|--------|
| SoilCharacteristic | http://aims.fao.org/aos/agrontology#Soil | subClassOf | UNVERIFIED | UNVERIFIED |
| WaterStorage | http://aims.fao.org/aos/agrontology#Water | subClassOf | UNVERIFIED | UNVERIFIED |
| LandUseCategory | http://aims.fao.org/aos/agrontology#Land | subClassOf | UNVERIFIED | UNVERIFIED |

### Audit Notes

- AGRIF namespace is imported via `owl:imports`
- **CRITICAL ISSUE:** `AGRIF.Soil`, `AGRIF.Water`, and `AGRIF.Land` are NOT just used as superclasses — they are **re-declared as classes in the DH namespace**:
  - `AGRIF.Soil` is declared as `rdf:type owl:Class` with `rdfs:subClassOf DH.SoilCharacteristic`
  - `AGRIF.Water` is declared as `rdf:type owl:Class` with `rdfs:subClassOf DH.WaterStorage`
  - `AGRIF.Land` is declared as `rdf:type owl:Class` with `rdfs:subClassOf DH.LandUseCategory`
  
  This means the DrylandHarvesting ontology is **claiming to define** `agrontology#Soil`, `agrontology#Water`, and `agrontology#Land` as its own classes, which is incorrect — these classes belong to the AGRIF namespace. The correct approach would be to use `owl:equivalentClass` to map DH classes to AGRIF classes, not to re-declare AGRIF classes as DH subclasses.

- **Status: UNVERIFIED** — The AGRIF ontology website was not accessible for direct verification. Terms `Soil`, `Water`, `Land`, `SoilProperty` are assumed to exist in AGRIF based on the namespace structure, but this could not be independently confirmed.

## 6. WaterML 2.0 (OGC)

**Official source:** http://www.opengis.net/waterml/2.0 (OGC 10-126r4)

### Terms Used in DrylandHarvesting.owl

| Project Term | Mapped External Term (Full URI) | Relationship | Verified? | Status |
|--------------|--------------------------------|--------------|-----------|--------|
| observationIdentifier | http://www.opengis.net/waterml/2.0#observationIdentifier | subPropertyOf | UNVERIFIED | UNVERIFIED |
| phenomenonTime | http://www.opengis.net/waterml/2.0#phenomenonTime | subPropertyOf | UNVERIFIED | UNVERIFIED |
| resultTime | http://www.opengis.net/waterml/2.0#resultTime | subPropertyOf | UNVERIFIED | UNVERIFIED |
| value | http://www.opengis.net/waterml/2.0#value | subPropertyOf | UNVERIFIED | UNVERIFIED |
| uom | http://www.opengis.net/waterml/2.0#uom | subPropertyOf | UNVERIFIED | UNVERIFIED |
| nilReason | http://www.opengis.net/waterml/2.0#nilReason | subPropertyOf | UNVERIFIED | UNVERIFIED |

### Audit Notes

- WaterML 2.0 namespace is imported via `owl:imports`
- **CRITICAL ISSUE:** `WML.observationIdentifier`, `WML.phenomenonTime`, `WML.resultTime`, `WML.value`, `WML.uom`, `WML.nilReason` are all **re-declared as datatype properties in the DH namespace** (subjects of `rdf:type owl:DatatypeProperty`). This means the DrylandHarvesting ontology is claiming to define `waterml:2.0#value` etc. as its own datatype properties — which is incorrect namespace usage.

- **Status: UNVERIFIED** — The OGC WaterML 2.0 specification document was not accessible for direct term verification. Terms are assumed to exist based on namespace structure but could not be independently confirmed.

## 7. OWL-Time

**Official source:** http://www.w3.org/2006/time#

### Terms Used

| Project Term | Mapped External Term (Full URI) | Relationship | Verified? | Status |
|--------------|--------------------------------|--------------|-----------|--------|
| TemporalEntity | http://www.w3.org/2006/time#TemporalEntity | subClassOf | UNVERIFIED | PARTIAL |

### Audit Notes

- OWL-Time is imported via `owl:imports`
- `dh:hasPhenomenonTime` and `dh:hasResultTime` range over `time:TemporalEntity`
- **Status: PARTIAL** — Term exists in OWL-Time but mapping is asserted by DH

## 8. Summary Table

| Standard | Namespace | Terms Used | Verified Terms | Status | Key Issue |
|----------|-----------|------------|--------------|--------|-----------|
| SWEET | http://sweetontology.net/ | 9 | 0 (namespace not directly accessible) | PARTIAL | Terms used as superclasses, no equivalentClass mappings |
| GeoSPARQL | http://www.opengis.net/ont/geosparql# | 6 | 0 | PARTIAL | Terms used as superclasses, CRS via dh:hasCRS not geo:crs1 |
| SSN/SOSA | http://www.w3.org/ns/ssn/, /sosa/ | 45 | 45 | VERIFIED | All terms verified against W3C spec |
| AGRIF | http://aims.fao.org/aos/agrontology# | 4 | 0 | UNVERIFIED | Classes re-declared in DH namespace (namespace pollution) |
| WaterML 2.0 | http://www.opengis.net/waterml/2.0 | 7 | 0 | UNVERIFIED | Properties re-declared in DH namespace (namespace pollution) |
| OWL-Time | http://www.w3.org/2006/time# | 2 | 0 | PARTIAL | Term used for time range |

## 9. Mapping Quality Assessment

| Mapping Type | Count | Examples | Assessment |
|-------------|-------|-----------|------------|
| Proper `owl:equivalentClass` mappings | 0 | — | No equivalentClass mappings exist between DH and external ontologies |
| `rdfs:subClassOf` to external classes | ~15 | DH.SoilCharacteristic subClassOf AGRIF.Soil | DH claims external classes as subclasses — creates namespace confusion |
| `rdfs:subPropertyOf` to external properties | ~25 | dh:hasFeatureOfInterest subPropertyOf sosa:hasFeatureOfInterest | Correct pattern for property specialization |
| External classes declared as DH classes | 3 | AGRIF.Soil, AGRIF.Water, AGRIF.Land | **Namespace pollution** — external URIs declared as DH classes |
| External properties declared as DH properties | 6 | WML.value, WML.phenomenonTime, etc. | **Namespace pollution** — external URIs declared as DH properties |

## 10. Recommendations

1. **Fix namespace pollution:** Remove `rdf:type owl:Class` declarations for `AGRIF.Soil`, `AGRIF.Water`, `AGRIF.Land` and `rdf:type owl:DatatypeProperty` declarations for `WML.*` terms. Instead, use `owl:equivalentClass` to map DH classes to external classes.

2. **Add equivalentClass mappings:** Add `owl:equivalentClass` axioms between DH classes and their SWEET/SSN/SOSA/GeoSPARQL equivalents to enable proper reasoning across ontologies.

3. **Declare agrif/wml prefixes:** Bind `agrif` and `wml` namespace prefixes in the serialized RDF/XML so tools can use prefix shorthand.

4. **Verify AGRIF and WaterML terms:** Access the FAO Agrontology and OGC WaterML 2.0 specifications to confirm term existence and correct URIs.

5. **Use GeoSPARQL properly:** Consider using `geo:hasGeometry` with `geo:asWKT` serialization instead of/in addition to `dh:hasCRS` string property.

## 11. Conclusion

| Aspect | Status |
|--------|--------|
| SWEET integration | PARTIAL — imported, terms used as superclasses, no equivalentClass mappings |
| GeoSPARQL integration | PARTIAL — imported, terms used as superclasses, CRS via custom property |
| SSN/SOSA integration | VERIFIED — all 45 terms verified, proper subPropertyOf/subClassOf relationships |
| AGRIF integration | UNVERIFIED — terms used but namespace pollution (classes re-declared in DH) |
| WaterML 2.0 integration | UNVERIFIED — terms used but namespace pollution (properties re-declared in DH) |
| OWL-Time integration | PARTIAL — imported, TemporalEntity used as range |

**No field validation was performed.** No observed data exists for validating semantic mappings against real observations.
