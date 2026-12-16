#!/usr/bin/env python3
"""
Semantic reasoning tests for DrylandHarvesting.owl (Prompt 29, Step 4).

Uses owlrl (OWL-RL semantics) and owlready2/HermiT (full OWL DL reasoner)
for reasoning. NOTE: owlrl is an OWL-RL rules engine, NOT a full OWL DL
reasoner. HermiT is a full OWL DL reasoner but requires Java.

Tests:
- Ontology is consistent (no class equivalent to owl:Nothing except
  owl:Nothing itself)
- No unsatisfiable classes (no class is a subclass of owl:Nothing
  except owl:Nothing itself)
- OWL-RL reasoning produces inferred triples
- Inferred subclass relationships are sensible
- HermiT full OWL DL reasoner confirms consistency (skipped if Java or
  owlready2/HermiT is unavailable)
"""

import os
from pathlib import Path

import pytest
from owlrl import DeductiveClosure, OWLRL_Semantics
from rdflib import Graph, Namespace, RDF, RDFS, OWL

pytestmark = pytest.mark.validation

ONTOLOGY_PATH = Path("ontology/DrylandHarvesting.owl")
DH = Namespace("http://dryland-water-harvesting.org/ontology#")
OWL_NS = Namespace("http://www.w3.org/2002/07/owl#")


def _load_graph() -> Graph:
    g = Graph()
    g.parse(str(ONTOLOGY_PATH), format="xml")
    return g


def _hermit_available() -> bool:
    """Check if owlready2 and HermiT reasoner are available."""
    try:
        from owlready2 import get_ontology, sync_reasoner_hermit
        return True
    except ImportError:
        return False


def _load_and_reason_owlrl() -> Graph:
    """Load ontology and apply OWL-RL reasoning."""
    g = Graph()
    g.parse(str(ONTOLOGY_PATH), format="xml")
    DeductiveClosure(OWLRL_Semantics).expand(g)
    return g


def _load_and_reason_hermit() -> Graph:
    """Load ontology and apply HermiT reasoning."""
    from owlready2 import get_ontology, sync_reasoner_hermit

    onto = get_ontology(f"file://{os.path.abspath(ONTOLOGY_PATH)}").load()
    sync_reasoner_hermit(onto, debug=False)
    return onto.world.as_rdflib_graph()


# ---------------------------------------------------------------------------
# Step 4: Semantic reasoning
# ---------------------------------------------------------------------------


def test_ontology_consistent_no_unsatisfiable_classes():
    """No class (except owl:Nothing) should be equivalent to or a subclass
    of owl:Nothing after OWL-RL reasoning."""
    g = _load_and_reason_owlrl()

    # Check: no class is equivalent to owl:Nothing (except owl:Nothing itself)
    nothing_equiv = []
    for s, p, o in g:
        if p == OWL.equivalentClass and str(o) == str(OWL_NS.Nothing):
            if str(s) != str(OWL_NS.Nothing):
                nothing_equiv.append(str(s))
    assert len(nothing_equiv) == 0, (
        f"Classes equivalent to owl:Nothing: {nothing_equiv}"
    )

    # Check: no class (except owl:Nothing) is a subclass of owl:Nothing
    unsat = []
    for s, p, o in g:
        if p == RDFS.subClassOf and str(o) == str(OWL_NS.Nothing):
            s_str = str(s)
            if 'dryland-water-harvesting' in s_str:
                unsat.append(s_str)
    assert len(unsat) == 0, (
        f"DH classes subclass of owl:Nothing (unsatisfiable): {unsat}"
    )


def test_reasoning_infers_triples():
    """OWL-RL reasoning should infer new triples."""
    g = _load_and_reason_owlrl()
    assert len(g) > 747, "Reasoning should add inferred triples"
    print(f"\nTriples before: 747, after: {len(g)}, inferred: {len(g) - 747}")


def test_inferred_subclass_hierarchy_sensible():
    """Inferred subclass relationships should be sensible (no cycles,
    no class is both subclass and superclass of another in a cycle)."""
    g = _load_and_reason_owlrl()

    # Build subclass graph, excluding reflexive (X subClassOf X) edges
    # which OWL-RL infers trivially for every class
    sub_edges = {}
    for s, p, o in g:
        if p == RDFS.subClassOf and str(s) != str(o):
            sub_edges.setdefault(str(s), set()).add(str(o))

    # Check for cycles
    def has_cycle(node, visited, rec_stack):
        visited.add(node)
        rec_stack.add(node)
        for neighbor in sub_edges.get(node, set()):
            if neighbor not in visited:
                if has_cycle(neighbor, visited, rec_stack):
                    return True
            elif neighbor in rec_stack:
                return True
        rec_stack.remove(node)
        return False

    visited = set()
    cycles = []
    for node in sub_edges:
        if node not in visited:
            if has_cycle(node, visited, set()):
                cycles.append(node)
    assert len(cycles) == 0, f"Subclass cycles after reasoning: {cycles}"


def test_dh_classes_subclass_of_thing():
    """DH classes should be subclasses of owl:Thing (or have a path to it)."""
    g = _load_and_reason_owlrl()

    dh_classes = set(
        str(s) for s, p, o in g
        if p == RDF.type and o == OWL.Class
        and 'dryland-water-harvesting' in str(s)
    )
    thing = str(OWL_NS.Thing)

    # Each DH class should either be Thing itself or have a path to Thing
    # via rdfs:subClassOf
    def reaches_thing(node, visited):
        if node == thing:
            return True
        visited.add(node)
        # Find all superclasses
        for s, p, o in g:
            if str(s) == node and p == RDFS.subClassOf:
                if str(o) not in visited:
                    if reaches_thing(str(o), visited):
                        return True
        return False

    not_reaching = []
    for cls in dh_classes:
        if not reaches_thing(cls, set()):
            not_reaching.append(cls)
    assert len(not_reaching) == 0, (
        f"DH classes not reaching Thing: {not_reaching}"
    )


def test_reasoning_preserves_required_classes():
    """Required classes should still exist after reasoning."""
    g = _load_and_reason_owlrl()
    required = ["Catchment", "CheckDam", "RunoffVolume", "RechargeRate"]
    for name in required:
        uri = DH[name]
        assert (uri, RDF.type, OWL.Class) in g, (
            f"Required class {name} lost after reasoning"
        )


# ---------------------------------------------------------------------------
# HermiT full OWL DL reasoner test
# ---------------------------------------------------------------------------


def test_hermit_reasoner_consistent():
    """HermiT full OWL DL reasoner should find the ontology consistent
    with no unsatisfiable classes. Skipped if Java or owlready2/HermiT
    is not available."""
    if not _hermit_available():
        pytest.skip(
            "HermiT reasoner not available (owlready2 or Java JRE missing). "
            "Install owlready2 and a Java JRE to run this test."
        )

    g = _load_and_reason_hermit()

    owl_ns = "http://www.w3.org/2002/07/owl#"
    nothing_uri = f"{owl_ns}Nothing"

    # Check: no class is equivalent to owl:Nothing (except owl:Nothing itself)
    nothing_equiv = []
    for s, p, o in g:
        if str(p) == f"{owl_ns}equivalentClass" and str(o) == nothing_uri:
            if str(s) != nothing_uri:
                nothing_equiv.append(str(s))
    assert len(nothing_equiv) == 0, (
        f"Classes equivalent to owl:Nothing: {nothing_equiv}"
    )

    # Check: no class (except owl:Nothing) is a subclass of owl:Nothing
    unsat = []
    for s, p, o in g:
        if str(p) == f"{owl_ns}subClassOf" and str(o) == nothing_uri:
            if 'dryland-water-harvesting' in str(s):
                unsat.append(str(s))
    assert len(unsat) == 0, (
        f"DH classes subclass of owl:Nothing (unsatisfiable): {unsat}"
    )


def _load_and_reason() -> Graph:
    """Load ontology and apply OWL-RL reasoning."""
    g = Graph()
    g.parse(str(ONTOLOGY_PATH), format="xml")
    initial_count = len(g)
    DeductiveClosure(OWLRL_Semantics).expand(g)
    return g, initial_count


# ---------------------------------------------------------------------------
# Step 4: Semantic reasoning
# ---------------------------------------------------------------------------


def test_ontology_consistent_no_unsatisfiable_classes():
    """No class (except owl:Nothing) should be equivalent to or a subclass
    of owl:Nothing after OWL-RL reasoning."""
    g, _ = _load_and_reason()

    # Check: no class is equivalent to owl:Nothing (except owl:Nothing itself)
    nothing_equiv = []
    for s, p, o in g:
        if p == OWL.equivalentClass and str(o) == str(OWL_NS.Nothing):
            if str(s) != str(OWL_NS.Nothing):
                nothing_equiv.append(str(s))
    assert len(nothing_equiv) == 0, (
        f"Classes equivalent to owl:Nothing: {nothing_equiv}"
    )

    # Check: no class (except owl:Nothing) is a subclass of owl:Nothing
    unsat = []
    for s, p, o in g:
        if p == RDFS.subClassOf and str(o) == str(OWL_NS.Nothing):
            s_str = str(s)
            if 'dryland-water-harvesting' in s_str:
                unsat.append(s_str)
    assert len(unsat) == 0, (
        f"DH classes subclass of owl:Nothing (unsatisfiable): {unsat}"
    )


def test_reasoning_infers_triples():
    """OWL-RL reasoning should infer new triples."""
    g, initial = _load_and_reason()
    assert len(g) > initial, "Reasoning should add inferred triples"
    print(f"\nTriples before: {initial}, after: {len(g)}, inferred: {len(g) - initial}")


def test_inferred_subclass_hierarchy_sensible():
    """Inferred subclass relationships should be sensible (no cycles,
    no class is both subclass and superclass of another in a cycle)."""
    g, _ = _load_and_reason()

    # Build subclass graph, excluding reflexive (X subClassOf X) edges
    # which OWL-RL infers trivially for every class
    sub_edges = {}
    for s, p, o in g:
        if p == RDFS.subClassOf and str(s) != str(o):
            sub_edges.setdefault(str(s), set()).add(str(o))

    # Check for cycles
    def has_cycle(node, visited, rec_stack):
        visited.add(node)
        rec_stack.add(node)
        for neighbor in sub_edges.get(node, set()):
            if neighbor not in visited:
                if has_cycle(neighbor, visited, rec_stack):
                    return True
            elif neighbor in rec_stack:
                return True
        rec_stack.remove(node)
        return False

    visited = set()
    cycles = []
    for node in sub_edges:
        if node not in visited:
            if has_cycle(node, visited, set()):
                cycles.append(node)
    assert len(cycles) == 0, f"Subclass cycles after reasoning: {cycles}"


def test_dh_classes_subclass_of_thing():
    """DH classes should be subclasses of owl:Thing (or have a path to it)."""
    g, _ = _load_and_reason()

    dh_classes = set(
        str(s) for s, p, o in g
        if p == RDF.type and o == OWL.Class
        and 'dryland-water-harvesting' in str(s)
    )
    thing = str(OWL_NS.Thing)

    # Each DH class should either be Thing itself or have a path to Thing
    # via rdfs:subClassOf
    def reaches_thing(node, visited):
        if node == thing:
            return True
        visited.add(node)
        # Find all superclasses
        for s, p, o in g:
            if str(s) == node and p == RDFS.subClassOf:
                if str(o) not in visited:
                    if reaches_thing(str(o), visited):
                        return True
        return False

    not_reaching = []
    for cls in dh_classes:
        if not reaches_thing(cls, set()):
            not_reaching.append(cls)
    assert len(not_reaching) == 0, (
        f"DH classes not reaching Thing: {not_reaching}"
    )


def test_reasoning_preserves_required_classes():
    """Required classes should still exist after reasoning."""
    g, _ = _load_and_reason()
    required = ["Catchment", "CheckDam", "RunoffVolume", "RechargeRate"]
    for name in required:
        uri = DH[name]
        assert (uri, RDF.type, OWL.Class) in g, (
            f"Required class {name} lost after reasoning"
        )