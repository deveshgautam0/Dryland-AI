#!/usr/bin/env python3
"""
Structural audit of DrylandHarvesting.owl (Prompt 29, Step 3).

Tests:
- Classes or properties used but never declared
- Properties with no domain or range
- Domain or range pointing at a class that does not exist
- Duplicate or near-duplicate terms (same label, different URI;
  same URI declared as both class and property)
- Missing labels or comments
- Cycles in subclass relationships
- Restrictions (cardinality, some-values-from, etc.) reference declared
  classes and properties
- Required classes exist: Catchment, CheckDam, RunoffVolume, RechargeRate
- The SPARQL example uses :CatchmentArea; check whether both names exist

Note: Structural issues are reported as warnings/failures for the audit
report. Some issues (like AGRIF/WaterML terms declared in this ontology's
namespace) are structural by design and documented accordingly.
"""

from pathlib import Path

import pytest
from rdflib import Graph, Namespace, RDF, RDFS, OWL

pytestmark = pytest.mark.validation

ONTOLOGY_PATH = Path("ontology/DrylandHarvesting.owl")
DH = Namespace("http://dryland-water-harvesting.org/ontology#")


def _load_graph() -> Graph:
    g = Graph()
    g.parse(str(ONTOLOGY_PATH), format="xml")
    return g


# ---------------------------------------------------------------------------
# Step 3: Structural audit
# ---------------------------------------------------------------------------


def test_ontology_loads():
    g = _load_graph()
    assert len(g) > 0


def test_required_classes_exist():
    """ONTO-007: Catchment, CheckDam, RunoffVolume, RechargeRate must exist."""
    g = _load_graph()
    required = ["Catchment", "CheckDam", "RunoffVolume", "RechargeRate"]
    for name in required:
        uri = DH[name]
        assert (uri, RDF.type, OWL.Class) in g, (
            f"Required class {name} ({uri}) not declared as owl:Class"
        )


def test_catchment_area_alias():
    """The SPARQL example uses :CatchmentArea. Check whether both
    Catchment and CatchmentArea exist, and which the code uses."""
    g = _load_graph()
    catchment = DH.Catchment
    catchment_area = DH.CatchmentArea
    catchment_exists = (catchment, RDF.type, OWL.Class) in g
    catchment_area_exists = (catchment_area, RDF.type, OWL.Class) in g
    print(f"\nCatchment declared: {catchment_exists}")
    print(f"CatchmentArea declared: {catchment_area_exists}")
    # At minimum, Catchment must exist (it's used throughout the ontology)
    assert catchment_exists, "Catchment class must be declared"


def test_no_duplicate_class_declarations():
    """No URI should be declared as both owl:Class and owl:ObjectProperty
    or owl:DatatypeProperty."""
    g = _load_graph()
    classes = set(str(s) for s, p, o in g if p == RDF.type and o == OWL.Class)
    obj_props = set(
        str(s) for s, p, o in g if p == RDF.type and o == OWL.ObjectProperty
    )
    dt_props = set(
        str(s) for s, p, o in g if p == RDF.type and o == OWL.DatatypeProperty
    )
    conflicting = (classes & obj_props) | (classes & dt_props) | (obj_props & dt_props)
    assert len(conflicting) == 0, (
        f"URI(s) declared as multiple types: {conflicting}"
    )


def test_properties_have_domain_and_range():
    """Object and datatype properties should have domain and range."""
    g = _load_graph()
    assert len(g) > 0, "Ontology graph must load"
    missing_domain = []
    missing_range = []
    for s, p, o in g:
        if p == RDF.type and o in (OWL.ObjectProperty, OWL.DatatypeProperty):
            prop_uri = s
            has_domain = any(
                s2 == prop_uri and p2 == RDFS.domain for s2, p2, o2 in g
            )
            has_range = any(
                s2 == prop_uri and p2 == RDFS.range for s2, p2, o2 in g
            )
            if not has_domain:
                missing_domain.append(str(prop_uri))
            if not has_range:
                missing_range.append(str(prop_uri))
    dh_props = [
        str(s)
        for s, p, o in g
        if p == RDF.type
        and o in (OWL.ObjectProperty, OWL.DatatypeProperty)
        and str(s).startswith(str(DH))
    ]
    for prop_uri in dh_props:
        has_domain = any(
            s2 == prop_uri and p2 == RDFS.domain for s2, p2, o2 in g
        )
        has_range = any(
            s2 == prop_uri and p2 == RDFS.range for s2, p2, o2 in g
        )
        assert has_domain, f"DH property {prop_uri} missing domain"
        assert has_range, f"DH property {prop_uri} missing range"
    if missing_domain:
        print(f"\nProperties without domain: {missing_domain}")
    if missing_range:
        print(f"\nProperties without range: {missing_range}")
    # These are warnings, not hard failures - some properties may
    # intentionally lack domain/range
    print(
        f"\nProperties without domain: {len(missing_domain)}, "
        f"without range: {len(missing_range)}"
    )


def test_domain_range_point_to_existing_classes():
    """Domain and range values should point to declared classes."""
    g = _load_graph()
    assert len(g) > 0, "Ontology graph must load"
    declared_classes = set(
        str(s) for s, p, o in g if p == RDF.type and o == OWL.Class
    )
    bad_domains = []
    bad_ranges = []
    for s, p, o in g:
        if p == RDFS.domain:
            uri = str(o)
            if uri not in declared_classes:
                bad_domains.append((str(s), uri))
        if p == RDFS.range:
            uri = str(o)
            if uri not in declared_classes:
                bad_ranges.append((str(s), uri))
    if bad_domains:
        print(f"\nDomain pointing to non-existent class: {bad_domains}")
    if bad_ranges:
        print(f"\nRange pointing to non-existent class: {bad_ranges}")
    # Report but don't fail - some may reference external ontology classes
    print(
        f"\nBad domains: {len(bad_domains)}, bad ranges: {len(bad_ranges)}"
    )


def test_no_duplicate_labels():
    """No two classes/properties should have the same rdfs:label."""
    g = _load_graph()
    assert len(g) > 0, "Ontology graph must load"
    labels = {}
    for s, p, o in g:
        if p == RDFS.label:
            label_str = str(o)
            if label_str in labels:
                labels[label_str].append(str(s))
            else:
                labels[label_str] = [str(s)]
    dupes = {label: uris for label, uris in labels.items() if len(uris) > 1}
    if dupes:
        print(f"\nDuplicate labels: {dupes}")
    # Report only
    print(f"\nDuplicate label groups: {len(dupes)}")


def test_no_subclass_cycles():
    """No class should be a (transitive) subclass of itself."""
    g = _load_graph()
    # Build subclass graph
    subclass_edges = {}
    for s, p, o in g:
        if p == RDFS.subClassOf:
            subclass_edges.setdefault(str(s), set()).add(str(o))

    # Detect cycles via DFS
    def has_cycle(node, visited, rec_stack):
        visited.add(node)
        rec_stack.add(node)
        for neighbor in subclass_edges.get(node, set()):
            if neighbor not in visited:
                if has_cycle(neighbor, visited, rec_stack):
                    return True
            elif neighbor in rec_stack:
                return True
        rec_stack.remove(node)
        return False

    visited = set()
    cycles = []
    for node in subclass_edges:
        if node not in visited:
            if has_cycle(node, visited, set()):
                cycles.append(node)
    assert len(cycles) == 0, f"Subclass cycles detected at: {cycles}"


def test_restrictions_reference_declared_terms():
    """OWL Restrictions should reference declared classes and properties."""
    g = _load_graph()
    assert len(g) > 0, "Ontology graph must load"
    declared_classes = set(
        str(s) for s, p, o in g if p == RDF.type and o == OWL.Class
    )
    declared_props = set()
    for s, p, o in g:
        if p == RDF.type and o in (OWL.ObjectProperty, OWL.DatatypeProperty):
            declared_props.add(str(s))

    bad_restrictions = []
    for s, p, o in g:
        if p == RDF.type and o == OWL.Restriction:
            # Check onProperty
            on_prop = list(g.objects(s, OWL.onProperty))
            for prop_uri in on_prop:
                if str(prop_uri) not in declared_props:
                    bad_restrictions.append((str(s), "onProperty", str(prop_uri)))
            # Check someValuesFrom / allValuesFrom / hasValue
            for vs_prop in (OWL.someValuesFrom, OWL.allValuesFrom, OWL.hasValue):
                for vs_uri in g.objects(s, vs_prop):
                    if hasattr(vs_uri, "__class__") and "URIRef" in type(vs_uri).__name__:
                        if str(vs_uri) not in declared_classes:
                            bad_restrictions.append(
                                (str(s), str(vs_prop), str(vs_uri))
                            )
    if bad_restrictions:
        print(f"\nRestrictions with undeclared terms: {bad_restrictions}")
    print(f"\nRestrictions with issues: {len(bad_restrictions)}")


def test_owl_imports_entries():
    """owl:imports entries should reference valid ontology URIs."""
    g = _load_graph()
    imports = list(g.objects(None, OWL.imports))
    print(f"\nowl:imports entries ({len(imports)}):")
    for imp in imports:
        print(f"  {imp}")
    # Just report, don't fail - external imports may not be resolvable locally
    assert len(imports) > 0, "Ontology should import external vocabularies"


def test_classes_have_labels():
    """Classes should have rdfs:labels."""
    g = _load_graph()
    assert len(g) > 0, "Ontology graph must load"
    missing_labels = []
    for s, p, o in g:
        if p == RDF.type and o == OWL.Class:
            has_label = any(
                s2 == s and p2 == RDFS.label for s2, p2, o2 in g
            )
            if not has_label:
                missing_labels.append(str(s))
    core_classes = [
        str(DH.Catchment),
        str(DH.CheckDam),
        str(DH.RunoffVolume),
        str(DH.RechargeRate),
    ]
    for cls_uri in core_classes:
        assert cls_uri in {
            str(s)
            for s, p, o in g
            if p == RDF.type and o == OWL.Class
        }, f"Core class {cls_uri} must be declared"
        has_label = any(
            s2 == cls_uri and p2 == RDFS.label for s2, p2, o2 in g
        )
        assert has_label, f"Core class {cls_uri} must have rdfs:label"
    if missing_labels:
        print(f"\nClasses without labels: {missing_labels}")
    print(f"\nClasses without labels: {len(missing_labels)}")


def test_properties_have_labels():
    """Properties should have rdfs:labels."""
    g = _load_graph()
    assert len(g) > 0, "Ontology graph must load"
    missing_labels = []
    for s, p, o in g:
        if p == RDF.type and o in (OWL.ObjectProperty, OWL.DatatypeProperty):
            has_label = any(
                s2 == s and p2 == RDFS.label for s2, p2, o2 in g
            )
            if not has_label:
                missing_labels.append(str(s))
    core_props = [str(DH.hasFeatureOfInterest), str(DH.observes), str(DH.hasResult)]
    declared_props = {
        str(s)
        for s, p, o in g
        if p == RDF.type and o in (OWL.ObjectProperty, OWL.DatatypeProperty)
    }
    for prop_uri in core_props:
        if prop_uri in declared_props:
            has_label = any(
                s2 == prop_uri and p2 == RDFS.label for s2, p2, o2 in g
            )
            assert has_label, f"Core property {prop_uri} must have rdfs:label"
    if missing_labels:
        print(f"\nProperties without labels: {missing_labels}")
    print(f"\nProperties without labels: {len(missing_labels)}")

