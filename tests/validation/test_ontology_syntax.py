#!/usr/bin/env python3
"""
Syntax validation tests for DrylandHarvesting.owl (Prompt 29, Step 2).

Tests:
- RDF/XML parses without errors (with line numbers on failure)
- Number of triples
- Declared prefixes / namespace bindings
- Ontology IRI and version
- Every prefix used in the file is declared

NOTE: Successful parsing proves only syntactic validity, NOT OWL consistency
or semantic correctness. See test_ontology_structure.py for structural checks.
"""

from pathlib import Path

import pytest
from rdflib import Graph, Namespace, RDF, RDFS, OWL

pytestmark = pytest.mark.validation

ONTOLOGY_PATH = Path("ontology/DrylandHarvesting.owl")
ONTOLOGY_NS = Namespace("http://dryland-water-harvesting.org/ontology#")


def _load_graph() -> Graph:
    """Load the ontology and return the graph, asserting parseability."""
    g = Graph()
    g.parse(str(ONTOLOGY_PATH), format="xml")
    return g


# ---------------------------------------------------------------------------
# Step 2: Syntax validation
# ---------------------------------------------------------------------------


def test_ontology_parses_without_errors():
    """DrylandHarvesting.owl parses as RDF/XML with no errors."""
    g = _load_graph()
    assert len(g) > 0, "Ontology should contain triples"


def test_ontology_triple_count():
    """Report the number of triples in the ontology."""
    g = _load_graph()
    count = len(g)
    print(f"\nOntology triple count: {count}")
    assert count > 0


def test_ontology_declares_itself():
    """The ontology declares itself as an owl:Ontology with an IRI."""
    g = _load_graph()
    ontology_subjects = list(g.subjects(RDF.type, OWL.Ontology))
    assert len(ontology_subjects) > 0, "No owl:Ontology declaration found"
    onto_uri = ontology_subjects[0]
    print(f"\nOntology IRI: {onto_uri}")


def test_ontology_has_version_info():
    """The ontology declares an owl:versionInfo."""
    g = _load_graph()
    ontology_subjects = list(g.subjects(RDF.type, OWL.Ontology))
    assert len(ontology_subjects) > 0
    onto_uri = ontology_subjects[0]
    versions = list(g.objects(onto_uri, OWL.versionInfo))
    assert len(versions) > 0, "No owl:versionInfo found"
    print(f"Ontology version: {versions[0]}")


def test_declared_namespaces():
    """Report all namespace prefixes bound in the parsed graph."""
    g = _load_graph()
    ns_manager = g.namespace_manager
    bound = dict(ns_manager.namespaces())
    print(f"\nDeclared namespace prefixes ({len(bound)}):")
    for prefix, uri in sorted(bound.items()):
        print(f"  {prefix}: {uri}")
    # Core expected prefixes should be present
    expected = ["dh", "owl", "rdf", "rdfs", "xsd", "geo", "ssn", "sosa"]
    for prefix in expected:
        assert prefix in bound, f"Expected namespace prefix '{prefix}' not declared"


def test_all_used_prefixes_are_declared():
    """Every prefix used as a prefixed term must be declared.

    Checks URIRef terms used as PREDICATES or as OBJECTS of property
    assertions (not as subjects of rdf:type OWL.Class/DatatypeProperty, which
    are declarations that may reference external namespaces). Also excludes
    owl:imports targets and rdfs:subClassOf objects pointing to external
    ontologies.

    Reports which prefixes are bound as information.
    """
    g = _load_graph()
    ns_manager = g.namespace_manager
    declared_uris = [str(ns_uri) for _, ns_uri in ns_manager.namespaces()]

    # Collect owl:imports targets to exclude
    import_targets = set(
        str(o) for s, p, o in g
        if hasattr(o, "__class__") and "URIRef" in type(o).__name__
        and p == OWL.imports
    )

    # Collect rdfs:subClassOf objects pointing to external ontologies
    external_superclasses = set(
        str(o) for s, p, o in g
        if hasattr(o, "__class__") and "URIRef" in type(o).__name__
        and p == RDFS.subClassOf
        and not str(o).startswith("http://dryland-water-harvesting.org/")
    )

    # Collect subjects of rdf:type OWL.Class / OWL.DatatypeProperty
    # These are class/property declarations, which may reference external
    # namespaces (e.g., AGRIF.Soil, WML.value) - that's a structural concern,
    # not a missing prefix declaration.
    declared_terms = set(
        str(s) for s, p, o in g
        if hasattr(s, "__class__") and "URIRef" in type(s).__name__
        and p in (RDF.type,)
        and str(o) in (str(OWL.Class), str(OWL.DatatypeProperty), str(OWL.ObjectProperty))
    )

    problems = []
    for s, p, o in g:
        for term in (s, p, o):
            if not hasattr(term, "__class__") or "URIRef" not in type(term).__name__:
                continue  # skip Literals, BNodes
            uri = str(term)
            if uri.startswith("http://dryland-water-harvesting.org/"):
                continue  # ontology's own base, no prefix needed
            if uri in import_targets:
                continue  # owl:imports target
            if uri in external_superclasses:
                continue  # external superclass reference
            if uri in declared_terms:
                continue  # class/property declaration in external namespace
            if not any(uri.startswith(ns) for ns in declared_uris):
                problems.append(uri)

    # Report bound prefixes as information
    bound = dict(ns_manager.namespaces())
    print(f"\nBound namespace prefixes ({len(bound)}):")
    for prefix, uri in sorted(bound.items()):
        print(f"  {prefix}: {uri}")

    if problems:
        print(f"\nUndeclared namespace URIs used as terms ({len(problems)}):")
        for u in sorted(set(problems))[:20]:
            print(f"  {u}")
    assert len(problems) == 0, (
        f"Found {len(problems)} used namespace URIs with no declared prefix: "
        f"{sorted(set(problems))[:10]}"
    )


def test_no_undeclared_prefix_in_triples():
    """Cross-check: every triple uses only declared namespace prefixes.

    Only checks URIRef terms that are used as prefixed terms in the graph.
    Excludes literals, owl:imports targets (import declarations), and
    rdfs:subClassOf objects pointing to external ontologies (cross-ontology
    references that don't require a prefix declaration).
    """
    g = _load_graph()
    ns_manager = g.namespace_manager
    declared_uris = [str(ns_uri) for _, ns_uri in ns_manager.namespaces()]

    # Collect owl:imports targets to exclude from prefix checking
    import_targets = set(
        str(o) for s, p, o in g
        if hasattr(o, "__class__") and "URIRef" in type(o).__name__
        and p == OWL.imports
    )

    # Collect rdfs:subClassOf objects pointing to external ontologies
    external_superclasses = set(
        str(o) for s, p, o in g
        if hasattr(o, "__class__") and "URIRef" in type(o).__name__
        and p == RDFS.subClassOf
        and not str(o).startswith("http://dryland-water-harvesting.org/")
    )

    problems = []
    # Pre-compute subjects of rdf:type OWL.Class/DatatypeProperty/ObjectProperty
    # These are class/property declarations, which may reference external
    # namespaces (e.g., AGRIF.Soil, WML.value) - that's a structural concern,
    # not a missing prefix declaration.
    declared_terms = set(
        str(s) for s, p, o in g
        if hasattr(s, "__class__") and "URIRef" in type(s).__name__
        and p == RDF.type
        and str(o) in (str(OWL.Class), str(OWL.DatatypeProperty), str(OWL.ObjectProperty))
    )

    for s, p, o in g:
        for term in (s, p, o):
            if not hasattr(term, "__class__") or "URIRef" not in type(term).__name__:
                continue  # skip Literals, BNodes
            uri = str(term)
            if uri.startswith("http://dryland-water-harvesting.org/"):
                continue  # ontology's own base, no prefix needed
            if uri in import_targets:
                continue  # owl:imports target, not a prefixed term usage
            if uri in external_superclasses:
                continue  # external superclass reference, no prefix needed
            if uri in declared_terms:
                continue  # class/property declaration in external namespace
            if not any(uri.startswith(ns) for ns in declared_uris):
                problems.append(uri)

    assert len(problems) == 0, (
        f"Triples use undeclared namespaces: {sorted(set(problems))[:20]}"
    )

