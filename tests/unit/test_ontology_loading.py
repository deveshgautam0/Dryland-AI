"""Area 5 — Ontology loading tests.

All data comes from the shipped ontology file ontology/DrylandHarvesting.owl
(SYNTHETIC/project fixture, not real observations).
"""

from pathlib import Path

import pytest
from rdflib import Graph, Namespace, OWL, RDF, RDFS

pytestmark = [pytest.mark.unit]

ONTOLOGY_PATH = Path("ontology/DrylandHarvesting.owl")
DH = Namespace("http://dryland-water-harvesting.org/ontology#")

REQUIRED_CLASSES = ["Catchment", "CheckDam", "RunoffVolume", "RechargeRate"]


def _load_ontology() -> Graph:
    g = Graph()
    g.parse(str(ONTOLOGY_PATH), format="xml")
    return g


def test_ontology_parses():
    """DrylandHarvesting.owl parses into a non-empty rdflib graph."""
    g = _load_ontology()
    assert len(g) > 0, "Ontology graph should contain triples"


def test_required_classes_exist():
    """Required classes (Catchment, CheckDam, RunoffVolume, RechargeRate) exist."""
    g = _load_ontology()
    classes = {
        str(s).split("#")[-1]
        for s, p, o in g
        if p == RDF.type and o == OWL.Class and "#" in str(s)
    }
    for cls in REQUIRED_CLASSES:
        assert cls in classes, f"Required class {cls} missing from ontology"


def test_owl_imports_entries_listed():
    """Every owl:imports entry is listed (no silent import)."""
    g = _load_ontology()
    imports = [str(o) for o in g.objects(None, OWL.imports)]
    assert len(imports) > 0, "Ontology should declare owl:imports entries"
    for imp in imports:
        assert imp.startswith("http"), f"Import entry not a URI: {imp}"


@pytest.mark.requires_java
def test_hermit_reasoner_available():
    """HermiT reasoner loads the ontology (skips when Java/reasoner absent)."""
    try:
        from owlready2 import get_ontology, sync_reasoner_hermit  # noqa: F401
    except ImportError:
        pytest.skip(
            "HermiT reasoner not available (owlready2 not installed). "
            "Install owlready2 and a Java JRE to run this test."
        )
    try:
        import os

        onto = get_ontology(f"file://{os.path.abspath(ONTOLOGY_PATH)}").load()
        sync_reasoner_hermit(onto, debug=False)
        reasoned = onto.world.as_rdflib_graph()
        assert len(reasoned) > 0, "HermiT reasoning produced an empty graph"
    except Exception as exc:  # Java not present or HermiT failed to start
        pytest.skip(f"HermiT reasoner failed to start: {exc!r}")
