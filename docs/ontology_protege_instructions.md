# Protégé Compatibility Instructions — DrylandHarvesting Ontology

This document provides instructions for opening, editing, and using the
`DrylandHarvesting.owl` ontology in Protégé.

## Ontology File

**File:** `ontology/DrylandHarvesting.owl`
**Format:** OWL 2 DL (RDF/XML serialization)
**Generator:** Python rdflib 7.6.0
**Version:** 0.1.0

## Opening in Protégé

### Prerequisites

- Protégé 5.5.0 or later (recommended: Protégé 5.5.0)
- Java 11 or later (required by Protégé)

### Steps

1. **Launch Protégé**

   ```bash
   protege
   ```

   Or double-click the Protégé application icon.

2. **Open the ontology**

   - Select **File → Open** from the menu
   - Navigate to `ontology/DrylandHarvesting.owl`
   - Click **Open**

3. **Wait for loading**

   Protégé will parse the RDF/XML file and load the ontology. This may take
   a few seconds depending on the number of axioms (currently 487 triples).

4. **Verify the ontology loaded**

   - The **Active Ontology** tab should show `DrylandHarvesting`
   - The **Classes** tab should show 34 classes in the hierarchy
   - The **Object Properties** tab should show 34 properties
   - The **Data Properties** tab should show 26 properties

## Ontology Structure Overview

### Classes (34)

| Class | Description |
|-------|-------------|
| Catchment | Watershed/catchment area |
| CheckDam | Water-harvesting check dam structure |
| FarmPond | Water-harvesting farm pond structure |
| RunoffVolume | Runoff volume from rainfall |
| RechargeRate | Groundwater recharge rate |
| DrylandArea | Geographic dryland region |
| Village | Administrative village unit |
| SoilCharacteristic | Soil properties (texture, depth, drainage) |
| RainfallObservation | IMD rainfall measurement |
| ClimateVariable | Climate variable from NASA POWER |
| LandUseCategory | Bhuvan NRSC land use class |
| TerrainCharacteristic | SRTM DEM terrain property |
| GroundwaterObservation | CGWB groundwater measurement |
| WaterHarvestingStructure | Water harvesting structure |
| WaterStorage | Water storage capacity |
| InfiltrationProcess | Water infiltration process |
| GroundwaterRecharge | Groundwater recharge process |
| WaterAvailability | Water available in catchment |
| SimulationScenario | Simulation scenario (seasonal/annual) |
| AIModelOutput | AI/ML model output |

### Key Object Properties (34)

| Property | Domain | Range | Description |
|----------|--------|-------|-------------|
| hasCatchment | Thing | Catchment | Links entity to catchment |
| hasVillage | Catchment | Village | Catchment contains village |
| hasSoilCharacteristic | Thing | SoilCharacteristic | Location has soil type |
| hasRainfallObservation | Thing | RainfallObservation | Location has rainfall data |
| hasWaterHarvestingStructure | Thing | WaterHarvestingStructure | Location has structure |
| hasCheckDam | Thing | CheckDam | Location has check dam |
| hasFarmPond | Thing | FarmPond | Location has farm pond |
| hasWaterStorage | WaterHarvestingStructure | WaterStorage | Structure has storage |
| hasWaterRetention | WaterHarvestingStructure | WaterRetention | Structure has retention |
| hasInfiltrationProcess | WaterHarvestingStructure | InfiltrationProcess | Structure has infiltration |
| hasGroundwaterRecharge | Thing | GroundwaterRecharge | Location has recharge |
| hasRunoffVolume | Thing | RunoffVolume | Location has runoff |
| hasWaterAvailability | Thing | WaterAvailability | Location has availability |
| hasSimulationScenario | Thing | SimulationScenario | Result belongs to scenario |
| hasAIModelOutput | Thing | AIModelOutput | Result from AI model |
| isLocatedIn | Thing | DrylandArea | Entity located in area |
| contains | Catchment | Thing | Catchment contains entity |
| hasSpatialFeature | Thing | geo:Feature | Entity has spatial geometry |

### Key Datatype Properties (26)

| Property | Domain | Range | Unit |
|----------|--------|-------|------|
| hasElevation | ElevationCharacteristic | xsd:double | m |
| hasSlope | SlopeCharacteristic | xsd:double | degrees |
| hasSlopePercent | SlopeCharacteristic | xsd:double | percent |
| hasAspect | AspectCharacteristic | xsd:double | degrees |
| hasRainfallAmount | RainfallObservation | xsd:double | mm |
| hasEvapotranspiration | EvapotranspirationObservation | xsd:double | mm/day |
| hasTemperature | TemperatureObservation | xsd:double | degC |
| hasGroundwaterLevel | GroundwaterObservation | xsd:double | m_bgl |
| hasStorageCapacity | WaterStorage | xsd:double | m3 |
| hasRetentionVolume | WaterRetention | xsd:double | m3 |
| hasRechargeVolume | GroundwaterRecharge | xsd:double | m3 |
| hasInfiltrationRate | InfiltrationProcess | xsd:double | mm/hour |
| hasRunoffAmount | RunoffVolume | xsd:double | m3 |
| hasWaterAvailabilityVolume | WaterAvailability | xsd:double | m3 |
| hasObservationDate | sosa:Observation | xsd:dateTime | ISO-8601 |
| hasCRS | Thing | xsd:string | - |
| hasModelName | AIModelOutput | xsd:string | - |
| hasModelAccuracy | AIModelOutput | xsd:double | - |
| hasModelRMSE | AIModelOutput | xsd:double | - |

## Class Hierarchy

```
owl:Thing
├── DrylandArea
│   ├── Catchment
│   └── Village
├── SoilCharacteristic
│   ├── SoilTextureClass
│   ├── SoilDepthClass
│   └── SoilDrainageClass
├── ClimateVariable
│   ├── RainfallObservation (sosa:Observation)
│   ├── EvapotranspirationObservation
│   └── TemperatureObservation
├── LandUseCategory
├── TerrainCharacteristic
│   ├── ElevationCharacteristic
│   ├── SlopeCharacteristic
│   └── AspectCharacteristic
├── GroundwaterObservation (sosa:Observation)
├── WaterHarvestingStructure
│   ├── CheckDam
│   └── FarmPond
├── WaterStorage
├── WaterRetention
├── InfiltrationProcess
├── GroundwaterRecharge
├── WaterAvailability
├── SimulationScenario
│   ├── SeasonalScenario
│   └── AnnualScenario
├── AIModelOutput
│   ├── WaterYieldPrediction
│   ├── SuitabilityClassification
│   └── StructureSitingRecommendation
└── RechargeRate (subClassOf GroundwaterRecharge)
```

## External Ontology References

The ontology references (via namespace usage and owl:imports where applicable):

| Ontology | Namespace | Purpose |
|----------|-----------|---------|
| SWEET | http://sweet.jpl.nasa.gov/ | Water cycles & climate terminology |
| GeoSPARQL | http://www.opengis.net/ont/geosparql# | Spatial reasoning & geometries |
| SSN | http://www.w3.org/ns/ssn/ | Sensor observation ontology |
| SOSA | http://www.w3.org/ns/sosa/ | Sensor, Observation, Sample, Actuator |
| AGRIF | http://www.agrif.org/ontology# | Agricultural ontology (soil, crops) |
| WaterML | http://www.opengis.net/ont/waterml# | Hydrological time-series data |
| TIME | http://www.w3.org/2006/time# | Temporal ontology |

**Note:** The AGRIF ontology reference is conceptual — the exact AGRIF
resource is yet to be identified (see TD-005 in technical decisions). The
ontology uses the AGRIF namespace for soil-related classes but does not
import an external AGRIF OWL file.

## Using the Ontology in Protégé

### Viewing Class Hierarchy

1. Click the **Classes** tab
2. Expand `owl:Thing` to see the class hierarchy
3. Click on any class to see its details (superclasses, subclasses,
   equivalent classes, restrictions)

### Viewing Object Properties

1. Click the **Object Properties** tab
2. Browse properties and their domains/ranges
3. Click on a property to see its sub-properties and inverses

### Viewing Datatype Properties

1. Click the **Data Properties** tab
2. Browse properties and their domains/ranges
3. Check the unit annotations (dh:hasUnit)

### Adding Individuals

1. Click the **Individuals** tab
2. Click **Add** to create a new individual
3. Select the class for the individual
4. Fill in property values

### Running SPARQL Queries

1. Click the **SPARQL Query** tab (or use the Query window)
2. Enter a SPARQL query (example below)
3. Click **Execute**

### Example SPARQL Query

```sparql
PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
PREFIX geo: <http://www.opengis.net/ont/geosparql#>

SELECT ?catchment ?slope ?rainfall
WHERE {
  ?catchment a dh:Catchment ;
             dh:hasSlopeCharacteristic ?slopeChar ;
             dh:hasRainfallObservation ?rainfallObs .
  ?slopeChar dh:hasSlope ?slope .
  ?rainfallObs dh:hasRainfallAmount ?rainfall .
  FILTER(?slope < 15 && ?rainfall > 500)
}
```

## Common Issues

### Ontology fails to load

- Ensure the file is valid RDF/XML (validate with the validation script)
- Check that all namespace URIs are correctly formed
- Ensure no circular `owl:imports` declarations

### Classes not appearing

- Check that classes are declared as `owl:Class`
- Check that `rdfs:label` is present for display in Protégé
- Verify the file was saved without encoding issues

### Properties not showing domains/ranges

- Ensure `rdfs:domain` and `rdfs:range` are asserted
- Check that domain/range values are valid class URIs

## Validation

Run the validation script to verify ontology integrity:

```bash
python3 scripts/validate_ontology.py
```

Or run the automated tests:

```bash
pytest tests/test_ontology.py
```

## Modifying the Ontology

### Adding a new class

1. In Protégé, click the **Classes** tab
2. Click **Add** to create a new class
3. Enter the class name
4. Select the parent class (e.g., `owl:Thing` or an existing subclass)
5. Add `rdfs:label` and `rdfs:comment` annotations
6. Save the ontology

### Adding a new property

1. Click the **Object Properties** or **Data Properties** tab
2. Click **Add** to create a new property
3. Enter the property name
4. Set domain and range
5. Add functional/inverse characteristics as needed
6. Save the ontology

## Regenerating the Ontology

The ontology is generated from `scripts/build_ontology.py`. To regenerate:

```bash
python3 scripts/build_ontology.py
```

This will overwrite `ontology/DrylandHarvesting.owl` with the current
definition.

## Compatibility Notes

- **OWL 2 DL:** The ontology uses only OWL 2 DL constructs (classes,
  object properties, datatype properties, restrictions, subclass
  axioms). No OWL 2 Full features are used.
- **RDF/XML serialization:** The ontology is serialized as RDF/XML,
  which is fully supported by Protégé.
- **No SWRL rules:** No SWRL rules are defined. SPARQL queries are
  used for reasoning instead.
- **No reasoner required:** The ontology can be used without an OWL
  reasoner, though a reasoner (e.g., Pellet, HermiT) can be used for
  classification consistency checking.
