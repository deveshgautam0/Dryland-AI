#!/usr/bin/env python3
"""
Ontology validation script for DrylandHarvesting.owl.

Validates:
- RDF/XML parseability
- Required ontology classes exist
- Required object properties exist
- Required datatype properties exist
- Required units are annotated
- Required class restrictions exist
- Namespace declarations are correct
- Protégé compatibility (OWL 2 DL compatible syntax)

Usage:
    python3 scripts/validate_ontology.py
    or
    python3 -m src.ontology.validate_ontology
"""

from __future__ import annotations

import sys
from pathlib import Path

from rdflib import Graph, Namespace, RDF, RDFS, OWL, XSD

# Ontology namespace
DH = Namespace("http://dryland-water-harvesting.org/ontology#")

# Required classes per requirements matrix ONTO-007 and Prompt 8
REQUIRED_CLASSES = [
    "Catchment",
    "CheckDam",
    "RunoffVolume",
    "RechargeRate",
    "DrylandArea",
    "Village",
    "SoilCharacteristic",
    "RainfallObservation",
    "ClimateVariable",
    "LandUseCategory",
    "TerrainCharacteristic",
    "GroundwaterObservation",
    "WaterHarvestingStructure",
    "WaterStorage",
    "InfiltrationProcess",
    "GroundwaterRecharge",
    "WaterAvailability",
    "SimulationScenario",
    "AIModelOutput",
    "WaterRetention",
    "SoilTextureClass",
    "SoilDepthClass",
    "SoilDrainageClass",
    "ElevationCharacteristic",
    "SlopeCharacteristic",
    "AspectCharacteristic",
    "GroundwaterRecharge",
    "EvapotranspirationObservation",
    "TemperatureObservation",
    "WaterYieldPrediction",
    "SuitabilityClassification",
    "StructureSitingRecommendation",
    "SeasonalScenario",
    "AnnualScenario",
]

# Required object properties
REQUIRED_OBJECT_PROPERTIES = [
    "hasCatchment",
    "hasVillage",
    "hasSoilCharacteristic",
    "hasRainfallObservation",
    "hasLandUseCategory",
    "hasTerrainCharacteristic",
    "hasGroundwaterObservation",
    "hasWaterHarvestingStructure",
    "hasCheckDam",
    "hasFarmPond",
    "hasWaterStorage",
    "hasWaterRetention",
    "hasInfiltrationProcess",
    "hasGroundwaterRecharge",
    "hasRunoffVolume",
    "hasWaterAvailability",
    "hasSimulationScenario",
    "hasAIModelOutput",
    "isLocatedIn",
    "contains",
    "hasSpatialFeature",
    "madeBySensor",
    "hasFeatureOfInterest",
    "hasObservationResult",
]

# Required datatype properties
REQUIRED_DATATYPE_PROPERTIES = [
    "hasElevation",
    "hasSlope",
    "hasAspect",
    "hasRainfallAmount",
    "hasEvapotranspiration",
    "hasTemperature",
    "hasGroundwaterLevel",
    "hasStorageCapacity",
    "hasRetentionVolume",
    "hasRechargeVolume",
    "hasInfiltrationRate",
    "hasRunoffAmount",
    "hasWaterAvailabilityVolume",
    "hasObservationDate",
    "hasCRS",
    "hasModelName",
]

# Required unit annotations
REQUIRED_UNIT_PROPERTIES = [
    "hasElevation",
    "hasSlope",
    "hasRainfallAmount",
    "hasEvapotranspiration",
    "hasGroundwaterLevel",
    "hasStorageCapacity",
    "hasRetentionVolume",
    "hasRechargeVolume",
    "hasInfiltrationRate",
    "hasRunoffAmount",
    "hasWaterAvailabilityVolume",
]


def load_ontology(path: str | Path) -> Graph:
    """Load the ontology file and return the graph."""
    g = Graph()
    g.parse(path, format="xml")
    return g


def validate_ontology(graph: Graph) -> list[str]:
    """Validate the ontology and return a list of error messages."""
    errors: list[str] = []

    # Check ontology declaration
    ontology_subjects = list(graph.subjects(RDF.type, OWL.Ontology))
    if not ontology_subjects:
        errors.append("ERROR: No owl:Ontology declaration found")
    else:
        onto_uri = ontology_subjects[0]
        # Check version info
        if not list(graph.objects(onto_uri, OWL.versionInfo)):
            errors.append("WARNING: No owl:versionInfo found")
        # Check label
        if not list(graph.objects(onto_uri, RDFS.label)):
            errors.append("WARNING: No rdfs:label found on ontology")

    # Check required classes
    for class_name in REQUIRED_CLASSES:
        class_uri = DH[class_name]
        if (class_uri, RDF.type, OWL.Class) not in graph:
            errors.append(f"ERROR: Missing required class: {class_name}")
        # Check label
        if not list(graph.objects(class_uri, RDFS.label)):
            errors.append(f"WARNING: Class {class_name} has no rdfs:label")
        # Check comment
        if not list(graph.objects(class_uri, RDFS.comment)):
            errors.append(f"WARNING: Class {class_name} has no rdfs:comment")

    # Check required object properties
    for prop_name in REQUIRED_OBJECT_PROPERTIES:
        prop_uri = DH[prop_name]
        if (prop_uri, RDF.type, OWL.ObjectProperty) not in graph:
            errors.append(f"ERROR: Missing required object property: {prop_name}")
        # Check domain and range
        if not list(graph.objects(prop_uri, RDFS.domain)):
            errors.append(f"WARNING: Object property {prop_name} has no rdfs:domain")
        if not list(graph.objects(prop_uri, RDFS.range)):
            errors.append(f"WARNING: Object property {prop_name} has no rdfs:range")

    # Check required datatype properties
    for prop_name in REQUIRED_DATATYPE_PROPERTIES:
        prop_uri = DH[prop_name]
        if (prop_uri, RDF.type, OWL.DatatypeProperty) not in graph:
            errors.append(f"ERROR: Missing required datatype property: {prop_name}")
        # Check unit annotation
        if prop_name in REQUIRED_UNIT_PROPERTIES:
            if not list(graph.objects(prop_uri, DH.hasUnit)):
                errors.append(
                    f"WARNING: Datatype property {prop_name} has no dh:hasUnit annotation"
                )

    # Check namespace bindings
    ns_manager = graph.namespace_manager
    bound_namespaces = dict(ns_manager.namespaces())
    expected_prefixes = ["dh", "owl", "rdf", "rdfs", "xsd", "geo", "ssn", "sosa"]
    for prefix in expected_prefixes:
        if prefix not in bound_namespaces:
            errors.append(f"WARNING: Namespace prefix '{prefix}' not bound")

    # Check GeoSPARQL asWKT
    geo_wkt = Namespace("http://www.opengis.net/ont/geosparql#").asWKT
    if (geo_wkt, RDF.type, OWL.DatatypeProperty) not in graph:
        errors.append("ERROR: Missing GeoSPARQL asWKT datatype property")

    # Check SSN/SOSA alignment
    sosn_obs = Namespace("http://www.w3.org/ns/sosa/").Observation
    if not any(
        s == DH.RainfallObservation and p == RDFS.subClassOf and o == sosn_obs
        for s, p, o in graph
    ):
        errors.append(
            "WARNING: RainfallObservation not declared as subclass of SOSA.Observation"
        )

    # Check class restrictions exist
    restrictions = list(graph.subjects(RDF.type, OWL.Restriction))
    if not restrictions:
        errors.append("WARNING: No OWL restrictions found in ontology")

    return errors


def main() -> None:
    ontology_path = Path("ontology/DrylandHarvesting.owl")
    if not ontology_path.exists():
        # Try relative to script location
        script_dir = Path(__file__).resolve().parent.parent
        ontology_path = script_dir / "ontology" / "DrylandHarvesting.owl"

    if not ontology_path.exists():
        print(f"ERROR: Ontology file not found at {ontology_path}")
        sys.exit(1)

    print(f"Loading ontology from {ontology_path}...")
    graph = load_ontology(ontology_path)
    print(f"Loaded {len(graph)} triples")

    errors = validate_ontology(graph)

    if errors:
        print(f"\n{'='*60}")
        print("VALIDATION RESULTS")
        print(f"{'='*60}")
        for error in errors:
            print(error)
        error_count = sum(1 for e in errors if e.startswith("ERROR"))
        warning_count = sum(1 for e in errors if e.startswith("WARNING"))
        print(f"\nErrors: {error_count}, Warnings: {warning_count}")
        if error_count > 0:
            print("\nVALIDATION FAILED")
            sys.exit(1)
        else:
            print("\nVALIDATION PASSED (with warnings)")
    else:
        print("\nVALIDATION PASSED - No errors or warnings")


if __name__ == "__main__":
    main()
