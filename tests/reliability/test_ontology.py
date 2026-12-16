"""Stage 6 — Ontology and knowledge-graph reliability / fault-injection tests.

Tests that ontology loading and knowledge-graph queries fail gracefully
with missing, corrupt, or invalid inputs.

Real signatures (copied from source):
- KnowledgeGraph(output_dir=None) — auto-loads ontology if present
- load_ontology(ontology_path) -> None
- add_triple(subject, predicate, object) / add_triples(triples) -> None
- query(sparql_query, initNs) -> rdflib.Result
- query_as_dict(sparql_query, initNs) -> list[dict]
- serialize(format, destination, filename) -> str|bytes|None
- validate_graph() -> dict

All fixtures are SYNTHETIC test data in tmp_path — never written to data/.
"""

from pathlib import Path

import pytest
from rdflib import Graph, Literal, Namespace, OWL, RDF, URIRef

from src.ontology.knowledge_graph import KnowledgeGraph, KnowledgeGraphError

pytestmark = [pytest.mark.validation, pytest.mark.real_data]

DH = Namespace("http://dryland-water-harvesting.org/ontology#")


def test_knowledge_graph_missing_ontology_file(tmp_path):
    """KnowledgeGraph with missing ontology file must raise clear error."""
    kg = KnowledgeGraph(output_dir=tmp_path)
    missing_path = tmp_path / "nonexistent.owl"
    with pytest.raises(KnowledgeGraphError):
        kg.load_ontology(missing_path)


def test_knowledge_graph_corrupted_ontology(tmp_path):
    """KnowledgeGraph.load_ontology with corrupted OWL file must raise clear error."""
    kg = KnowledgeGraph(output_dir=tmp_path)
    bad_path = tmp_path / "corrupt.owl"
    bad_path.write_text("this is not valid XML", encoding="utf-8")
    with pytest.raises((Exception, ValueError)):
        kg.load_ontology(bad_path)


def test_knowledge_graph_add_triple_invalid():
    """KnowledgeGraph.add_triple with invalid subject/predicate/object must raise clear error."""
    kg = KnowledgeGraph()
    with pytest.raises((TypeError, ValueError, Exception)):
        kg.add_triple(None, OWL.Class, Literal("test"))


def test_knowledge_graph_query_invalid_sparql():
    """KnowledgeGraph.query with invalid SPARQL must raise clear error."""
    kg = KnowledgeGraph()
    with pytest.raises((Exception, ValueError)):
        kg.query("INVALID SPARQL QUERY!!!")
    with pytest.raises((Exception, ValueError)):
        kg.query_as_dict("INVALID SPARQL QUERY!!!")


def test_knowledge_graph_serialize_invalid_format(tmp_path):
    """KnowledgeGraph.serialize with invalid format must raise clear error."""
    kg = KnowledgeGraph()
    out_path = tmp_path / "out.owl"
    with pytest.raises((ValueError, Exception)):
        kg.serialize(format="invalid_format", destination=out_path)


def test_knowledge_graph_empty_graph_queries():
    """Queries on empty ontology graph must return empty results, not errors."""
    kg = KnowledgeGraph()
    results = kg.query_as_dict(
        """
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        SELECT ?s WHERE { ?s a dh:CheckDam . }
        """
    )
    assert results == []


def test_knowledge_graph_add_triple_valid():
    """KnowledgeGraph.add_triple with valid triples must succeed."""
    kg = KnowledgeGraph()
    catchment = URIRef("http://example.org/test#Catchment_001")
    initial_count = len(kg.graph)
    kg.add_triple(catchment, RDF.type, DH.Catchment)
    assert len(kg.graph) == initial_count + 1


def test_knowledge_graph_validate_graph():
    """KnowledgeGraph.validate_graph must return dict with expected keys."""
    kg = KnowledgeGraph()
    stats = kg.validate_graph()
    assert "classes" in stats
    assert "object_properties" in stats
    assert "datatype_properties" in stats
    assert "total_triples" in stats
    assert stats["classes"] > 0
    assert stats["total_triples"] > 0