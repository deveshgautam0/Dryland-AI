"""Stage 4 — Knowledge-graph semantic query tests.

Tests that SPARQL queries return exact results on a tiny graph with known
answers, that non-matching locations are excluded, that empty graphs return
empty results, and that query-injection attempts cannot break queries.

All triples are synthetic test fixtures — never real observations.
"""

from rdflib import Literal, Namespace, RDF, URIRef

import pytest

from src.ontology.knowledge_graph import KnowledgeGraph
from src.ontology.sparql_queries import SPARQLQueryEngine

pytestmark = [pytest.mark.validation, pytest.mark.real_data]

DH = Namespace("http://dryland-water-harvesting.org/ontology#")


def _build_tiny_graph():
    """Build a tiny graph with known check dam locations."""
    kg = KnowledgeGraph()
    dam_rj = URIRef("http://example.org/test#Dam_Rajasthan")
    dam_gj = URIRef("http://example.org/test#Dam_Gujarat")
    catch_rj = URIRef("http://example.org/test#Catchment_RJ")
    catch_gj = URIRef("http://example.org/test#Catchment_Gujarat")

    triples = [
        (dam_rj, RDF.type, DH.CheckDam),
        (dam_rj, DH.hasState, Literal("RAJASTHAN")),
        (dam_rj, DH.hasCatchment, catch_rj),
        (dam_rj, DH.hasCheckDamHeight, Literal(2.0)),
        (dam_rj, DH.hasCheckDamWidth, Literal(5.0)),
        (dam_gj, RDF.type, DH.CheckDam),
        (dam_gj, DH.hasState, Literal("GUJARAT")),
        (dam_gj, DH.hasCatchment, catch_gj),
        (dam_gj, DH.hasCheckDamHeight, Literal(3.0)),
        (dam_gj, DH.hasCheckDamWidth, Literal(6.0)),
    ]
    kg.add_triples(triples)
    return kg


def test_empty_graph_queries_return_empty():
    """Queries on an empty graph return [] (no fabricated results)."""
    kg = KnowledgeGraph()
    engine = SPARQLQueryEngine(kg)
    assert engine.get_check_dams() == []
    assert engine.get_farm_ponds() == []
    assert engine.get_simulation_scenarios() == []
    assert engine.get_rainfall_observations() == []
    assert engine.get_groundwater_observations() == []


def test_state_filter_returns_only_matching():
    """get_check_dams(state='RAJASTHAN') returns only the Rajasthan dam."""
    kg = _build_tiny_graph()
    engine = SPARQLQueryEngine(kg)

    rj = engine.get_check_dams(state="RAJASTHAN")
    assert len(rj) == 1

    gj = engine.get_check_dams(state="GUJARAT")
    assert len(gj) == 1

    punjab = engine.get_check_dams(state="PUNJAB")
    assert punjab == []


def test_query_injection_does_not_break():
    """Query-injection attempts in state filter must not break queries."""
    kg = _build_tiny_graph()
    engine = SPARQLQueryEngine(kg)

    # Double-quote injection
    rj = engine.get_check_dams(state='RAJASTHAN"')
    assert len(rj) == 0

    # Single-quote injection
    rj = engine.get_check_dams(state="O'BRIEN")
    assert len(rj) == 0

    # Newline injection
    rj = engine.get_check_dams(state="RAJASTHAN\nPUNJAB")
    assert len(rj) == 0