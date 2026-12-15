"""Stage 3 — Ontology / knowledge-graph loading end-to-end tests.

Real signatures (copied from source):
- KnowledgeGraph(output_dir=None) -> auto-loads ontology if present
- load_ontology(ontology_path) -> None
- add_triple(subject, predicate, object) / add_triples(triples) -> None
- query(sparql_query, initNs) -> rdflib.Result
- query_as_dict(sparql_query, initNs) -> list[dict]
- serialize(format="xml", destination=None, filename=None) -> str|bytes|None
- validate_graph() -> dict {classes, object_properties, datatype_properties, individuals, total_triples}

The ontology file ontology/DrylandHarvesting.owl is a real project file.
All test triples added are synthetic test fixtures, never real observations.
"""

from rdflib import Graph, Literal, Namespace, OWL, RDF, RDFS, URIRef

import pytest

from src.ontology.knowledge_graph import KnowledgeGraph

pytestmark = pytest.mark.e2e

DH = Namespace("http://dryland-water-harvesting.org/ontology#")

EXPECTED_CLASSES = [
    DH.Catchment,
    DH.CheckDam,
    DH.RunoffVolume,
    DH.RechargeRate,
    DH.FarmPond,
    DH.WaterAvailability,
    DH.SimulationScenario,
]


def _project_ontology_path():
    from pathlib import Path
    return Path(__file__).resolve().parent.parent.parent / "ontology" / "DrylandHarvesting.owl"


def test_ontology_file_parses_non_empty():
    """DrylandHarvesting.owl parses into a non-empty rdflib graph."""
    g = Graph()
    g.parse(str(_project_ontology_path()), format="xml")
    assert len(g) > 0, "Ontology graph should contain triples"


def test_knowledge_graph_auto_loads_ontology():
    """KnowledgeGraph() auto-loads DrylandHarvesting.owl and is non-empty."""
    kg = KnowledgeGraph()
    assert not kg.is_closed
    assert len(kg.graph) > 0


def test_validate_graph_counts():
    """validate_graph returns positive counts for classes, properties, triples."""
    kg = KnowledgeGraph()
    stats = kg.validate_graph()
    assert stats["classes"] > 0
    assert stats["object_properties"] > 0
    assert stats["datatype_properties"] > 0
    assert stats["total_triples"] > 0


def test_expected_classes_declared():
    """Core proposal classes (Catchment, CheckDam, RunoffVolume, RechargeRate) exist."""
    kg = KnowledgeGraph()
    declared = {str(s) for s in kg.graph.subjects(RDF.type, OWL.Class)}
    for cls in EXPECTED_CLASSES:
        assert str(cls) in declared, f"Expected class {cls} not declared in ontology"


def test_add_and_query_triple_round_trip():
    """A synthetic triple can be added and retrieved via SPARQL."""
    kg = KnowledgeGraph()
    catchment = URIRef("http://example.org/test#Catchment_001")
    before = len(kg.graph)
    kg.add_triple(catchment, RDF.type, DH.Catchment)
    kg.add_triple(catchment, DH.hasSimulationScenario, Literal("scenario_001"))
    assert len(kg.graph) == before + 2

    results = kg.query_as_dict(
        """
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        SELECT ?catchment WHERE {
            ?catchment a dh:Catchment .
        }
        """
    )
    uris = [str(r["catchment"]) for r in results]
    assert str(catchment) in uris


def test_serialize_round_trip(tmp_path):
    """The graph serializes to XML and can be re-parsed."""
    kg = KnowledgeGraph()
    out = tmp_path / "out.owl"
    result = kg.serialize(format="xml", destination=out)
    assert out.exists()
    assert out.read_bytes()  # non-empty
    g2 = Graph()
    g2.parse(str(out), format="xml")
    assert len(g2) > 0
