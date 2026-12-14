#!/usr/bin/env python3
"""
Ontology integration module for DrylandHarvesting.

Provides functions to:
- Load and validate the DrylandHarvesting ontology
- Check SWEET ontology imports and mappings
- Verify class-property relationships
- Generate ontology reports

Usage:
    python3 scripts/ontology_integration.py
    or
    python3 -m src.ontology.integration
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from rdflib import Graph, Namespace, RDF, RDFS, OWL, URIRef

# Ontology namespace
DH = Namespace("http://dryland-water-harvesting.org/ontology#")

# SWEET namespaces
SWEET = Namespace("http://sweetontology.net/")
SWEET_PHEN_PC = Namespace("http://sweetontology.net/phenPlanetClimate/")
SWEET_PHEN_ATMO_PC = Namespace("http://sweetontology.net/phenAtmoPrecipitation/")
SWEET_MATR_WATER = Namespace("http://sweetontology.net/matrWater/")
SWEET_REALM_HYDRO = Namespace("http://sweetontology.net/realmHydro/")
SWEET_REALM = Namespace("http://sweetontology.net/realm/")

# Other namespaces
SOSA = Namespace("http://www.w3.org/ns/sosa/")
SSN = Namespace("http://www.w3.org/ns/ssn/")
GEO = Namespace("http://www.opengis.net/ont/geosparql#")
AGRIF = Namespace("http://www.agrif.org/ontology#")
WML = Namespace("http://www.opengis.net/ont/waterml#")

# Expected SWEET imports (from Prompt 9 integration)
EXPECTED_SWEET_IMPORTS = [
    "http://sweetontology.net/phenPlanetClimate",
    "http://sweetontology.net/phenAtmoPrecipitation",
    "http://sweetontology.net/matrWater",
    "http://sweetontology.net/realmHydro",
]

# Expected SWEET class mappings (project class -> SWEET superclass)
EXPECTED_SWEET_CLASS_MAPPINGS: dict[Any, list[Any]] = {
    DH.ClimateVariable: [SWEET_PHEN_PC.Climate],
    DH.RainfallObservation: [SWEET_PHEN_ATMO_PC.Rainfall],
    DH.GroundwaterObservation: [SWEET_MATR_WATER.Groundwater],
    DH.TerrainCharacteristic: [
        SWEET_MATR_WATER.WaterSubstance,
        SWEET_REALM.PlanetarySurface,
    ],
}

# Expected SOSA mappings
EXPECTED_SOSA_MAPPINGS: dict[Any, list[Any]] = {
    DH.RainfallObservation: [SOSA.Observation],
    DH.GroundwaterObservation: [SOSA.Observation],
    DH.ClimateVariable: [SOSA.Observation],
}


def load_ontology(path: str | Path = "ontology/DrylandHarvesting.owl") -> Graph:
    """Load the ontology file and return the graph.

    Args:
        path: Path to the ontology file.

    Returns:
        Loaded RDF graph.

    Raises:
        FileNotFoundError: If the ontology file does not exist.
    """
    ontology_path = Path(path)
    if not ontology_path.exists():
        script_dir = Path(__file__).resolve().parent.parent
        ontology_path = script_dir / "ontology" / "DrylandHarvesting.owl"
        if not ontology_path.exists():
            raise FileNotFoundError(
                f"Ontology file not found at {ontology_path}"
            )

    g = Graph()
    g.parse(ontology_path, format="xml")
    return g


def validate_ontology_loads(graph: Graph) -> list[str]:
    """Validate that the ontology loads correctly.

    Args:
        graph: Loaded RDF graph.

    Returns:
        List of error messages (empty if all valid).
    """
    errors: list[str] = []

    # Check ontology declaration
    ontology_subjects = list(graph.subjects(RDF.type, OWL.Ontology))
    if not ontology_subjects:
        errors.append("ERROR: No owl:Ontology declaration found")

    # Check version info
    if ontology_subjects:
        onto_uri = ontology_subjects[0]
        if not list(graph.objects(onto_uri, OWL.versionInfo)):
            errors.append("WARNING: No owl:versionInfo found")
        if not list(graph.objects(onto_uri, RDFS.label)):
            errors.append("WARNING: No rdfs:label found on ontology")

    return errors


def validate_sweet_imports(graph: Graph) -> list[str]:
    """Validate that expected SWEET ontology imports are present.

    Args:
        graph: Loaded RDF graph.

    Returns:
        List of error messages (empty if all valid).
    """
    errors: list[str] = []
    imports = set(graph.objects(None, OWL.imports))

    for expected_import in EXPECTED_SWEET_IMPORTS:
        if URIRef(expected_import) not in imports:
            errors.append(
                f"ERROR: Missing SWEET import: {expected_import}"
            )

    return errors


def validate_sweet_class_mappings(graph: Graph) -> list[str]:
    """Validate that project classes are subclasses of expected SWEET classes.

    Args:
        graph: Loaded RDF graph.

    Returns:
        List of error messages (empty if all valid).
    """
    errors: list[str] = []

    for project_class, expected_sweet_classes in EXPECTED_SWEET_CLASS_MAPPINGS.items():
        actual_superclasses = set(
            graph.objects(project_class, RDFS.subClassOf)
        )
        for expected in expected_sweet_classes:
            if expected not in actual_superclasses:
                errors.append(
                    f"ERROR: {project_class.split('#')[-1]} is not a subclass of "
                    f"{expected.split('#')[-1]}"
                )

    return errors


def validate_sosa_mappings(graph: Graph) -> list[str]:
    """Validate that observation classes are subclasses of SOSA.Observation.

    Args:
        graph: Loaded RDF graph.

    Returns:
        List of error messages (empty if all valid).
    """
    errors: list[str] = []

    for project_class, expected_sosa_classes in EXPECTED_SOSA_MAPPINGS.items():
        actual_superclasses = set(
            graph.objects(project_class, RDFS.subClassOf)
        )
        for expected in expected_sosa_classes:
            if expected not in actual_superclasses:
                errors.append(
                    f"ERROR: {project_class.split('#')[-1]} is not a subclass of "
                    f"{expected.split('#')[-1]}"
                )

    return errors


def validate_namespace_bindings(graph: Graph) -> list[str]:
    """Validate that expected namespace prefixes are bound.

    Args:
        graph: Loaded RDF graph.

    Returns:
        List of error messages (empty if all valid).
    """
    errors: list[str] = []
    ns_manager = graph.namespace_manager
    bound_namespaces = dict(ns_manager.namespaces())

    expected_prefixes = [
        "dh", "owl", "rdf", "rdfs", "xsd",
        "geo", "ssn", "sosa", "agrif", "wml",
        "sweet", "sweet-phen", "sweet-phen-pc",
        "sweet-phen-atmo-pc", "sweet-matr-water",
        "sweet-realm-hydro", "sweet-realm",
    ]
    for prefix in expected_prefixes:
        if prefix not in bound_namespaces:
            errors.append(
                f"WARNING: Namespace prefix '{prefix}' not bound"
            )

    return errors


def validate_restrictions(graph: Graph) -> list[str]:
    """Validate that class restrictions exist in the ontology.

    Args:
        graph: Loaded RDF graph.

    Returns:
        List of error messages (empty if all valid).
    """
    errors: list[str] = []
    restrictions = list(graph.subjects(RDF.type, OWL.Restriction))
    if not restrictions:
        errors.append("WARNING: No OWL restrictions found in ontology")
    return errors


def generate_report(graph: Graph) -> str:
    """Generate a human-readable ontology report.

    Args:
        graph: Loaded RDF graph.

    Returns:
        Formatted report string.
    """
    classes = list(graph.subjects(RDF.type, OWL.Class))
    obj_props = list(graph.subjects(RDF.type, OWL.ObjectProperty))
    dt_props = list(graph.subjects(RDF.type, OWL.DatatypeProperty))
    restrictions = list(graph.subjects(RDF.type, OWL.Restriction))
    imports = list(graph.objects(None, OWL.imports))

    lines = [
        "=" * 60,
        "DRYLANDHARVESTING ONTOLOGY REPORT",
        "=" * 60,
        f"Total triples: {len(graph)}",
        f"Classes: {len(classes)}",
        f"Object properties: {len(obj_props)}",
        f"Datatype properties: {len(dt_props)}",
        f"OWL Restrictions: {len(restrictions)}",
        f"Ontology imports: {len(imports)}",
        "",
        "SWEET Integration:",
        "  - phenPlanetClimate: Climate -> DH.ClimateVariable",
        "  - phenAtmoPrecipitation: Rainfall -> DH.RainfallObservation",
        "  - matrWater: Groundwater -> DH.GroundwaterObservation",
        "  - matrWater: WaterSubstance -> DH.TerrainCharacteristic",
        "  - realm: PlanetarySurface -> DH.TerrainCharacteristic",
        "",
        "Classes:",
    ]

    for cls in sorted(classes):
        label = graph.value(cls, RDFS.label)
        label_str = f" ({label})" if label else ""
        comments = list(graph.objects(cls, RDFS.comment))
        comment_str = f" - {comments[0]}" if comments else ""
        lines.append(f"  - {cls.split('#')[-1]}{label_str}{comment_str}")

    lines.append("")
    lines.append("Object Properties:")
    for prop in sorted(obj_props):
        label = graph.value(prop, RDFS.label)
        label_str = f" ({label})" if label else ""
        lines.append(f"  - {prop.split('#')[-1]}{label_str}")

    lines.append("")
    lines.append("Datatype Properties:")
    for prop in sorted(dt_props):
        label = graph.value(prop, RDFS.label)
        label_str = f" ({label})" if label else ""
        lines.append(f"  - {prop.split('#')[-1]}{label_str}")

    lines.append("")
    lines.append("=" * 60)
    return "\n".join(lines)


def main() -> None:
    """Main entry point for ontology validation."""
    try:
        graph = load_ontology()
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}")
        raise SystemExit(1)

    print(f"Loaded ontology: {len(graph)} triples")

    errors: list[str] = []
    errors.extend(validate_ontology_loads(graph))
    errors.extend(validate_sweet_imports(graph))
    errors.extend(validate_sweet_class_mappings(graph))
    errors.extend(validate_sosa_mappings(graph))
    errors.extend(validate_namespace_bindings(graph))
    errors.extend(validate_restrictions(graph))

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
            raise SystemExit(1)
        else:
            print("\nVALIDATION PASSED (with warnings)")
    else:
        print("\nVALIDATION PASSED - No errors or warnings")

    print(generate_report(graph))


if __name__ == "__main__":
    main()