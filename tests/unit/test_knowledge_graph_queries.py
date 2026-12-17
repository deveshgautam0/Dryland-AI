"""Area 6 — Knowledge-graph query tests.

All graphs SYNTHETIC / built from the shipped ontology fixture.
Documents the Phase 9 known problem (sosa:hasResultTime, sosa:isMadeBySensor,
sosa:hasUnit are not defined in the SOSA vocabulary).
"""

from pathlib import Path

import pytest
from rdflib import Namespace

from src.ontology.knowledge_graph import KnowledgeGraph
from src.ontology.sparql_queries import SPARQLQueryEngine, _sparql_escape

pytestmark = [pytest.mark.unit]

ONTOLOGY_PATH = Path("ontology/DrylandHarvesting.owl")
SOSA = Namespace("http://www.w3.org/ns/sosa/")

# Valid SOSA terms actually used by the query engine.
VALID_SOSA_TERMS = {"hasResult", "hasSimpleResult", "hasResultTime"}
# Terms used by the engine that are NOT defined in SOSA (Phase 9 known gap).
INVALID_SOSA_TERMS = {"isMadeBySensor", "hasUnit"}


def _load_engine() -> SPARQLQueryEngine:
    kg = KnowledgeGraph()
    kg.load_ontology(ONTOLOGY_PATH)
    return SPARQLQueryEngine(kg)


def test_sparql_escape_special_chars():
    """Double quote, single quote, backslash and newline are escaped."""
    assert _sparql_escape('a"b') == 'a\\"b'
    assert _sparql_escape("a'b") == "a'b"  # single quote needs no escaping
    assert _sparql_escape("a\\b") == "a\\\\b"
    assert _sparql_escape("line1\nline2") == "line1\\nline2"
    assert _sparql_escape("line1\rline2") == "line1\\rline2"


def test_query_methods_return_list_on_loaded_ontology():
    """Each query method returns a list on a loaded ontology graph."""
    engine = _load_engine()
    for method_name in (
        "get_rainfall_observations",
        "get_groundwater_observations",
        "get_soil_characteristics",
        "get_land_use_categories",
        "get_elevation_data",
        "get_check_dams",
        "get_farm_ponds",
    ):
        method = getattr(engine, method_name)
        result = method()
        assert isinstance(result, list)


def test_query_returns_nothing_on_empty_graph():
    """Queries on an empty graph return an empty list, not an error."""
    from src.ontology.knowledge_graph import KnowledgeGraph as KG
    engine = SPARQLQueryEngine(KG())
    result = engine.get_rainfall_observations()
    assert result == []


def test_sosa_terms_extracted():
    """Every sosa: term used in sparql_queries.py is extracted; valid SOSA
    terms exist, invalid ones (isMadeBySensor, hasUnit) are the Phase 9 gap."""
    import re
    from pathlib import Path as _P
    text = _P("src/ontology/sparql_queries.py").read_text()
    used = set(re.findall(r"sosa:([A-Za-z]+)", text))
    assert used, "No sosa: terms found"
    for term in VALID_SOSA_TERMS:
        assert term in used, f"Expected valid SOSA term sosa:{term} to be used"
    # Invalid terms are used by the engine (Phase 9 known problem); record them.
    for term in INVALID_SOSA_TERMS:
        assert term in used, f"Expected Phase-9-gap term sosa:{term} to be used"
