#!/usr/bin/env python3
"""
Tests for the knowledge graph module (src/data_acquisition/knowledge_graph.py).

Tests cover:
- Client initialization
- RDF graph creation and triples
- SPARQL query execution
- Metadata serialization
- Invalid input handling
"""


from pathlib import Path

import pytest
pytestmark = [pytest.mark.unit]
from rdflib import Graph, Namespace, RDF, RDFS, OWL, XSD, Literal, URIRef

from src.ontology.knowledge_graph import (
    KnowledgeGraph,
    KnowledgeGraphError,
)
from src.preprocessing.common_pipeline import DataCategory

# Ontology namespace
DH = Namespace("http://dryland-water-harvesting.org/ontology#")

# SWEET namespaces
SWEET_PHEN_PC = Namespace("http://sweetontology.net/phenPlanetClimate/")
SWEET_PHEN_ATMO_PC = Namespace("http://sweetontology.net/phenAtmoPrecipitation/")
SWEET_MATR_WATER = Namespace("http://sweetontology.net/matrWater/")
SWEET_REALM_HYDRO = Namespace("http://sweetontology.net/realmHydro/")
SWEET_REALM = Namespace("http://sweetontology.net/realm/")

# GeoSPARQL namespace
GEO = Namespace("http://www.opengis.net/ont/geosparql#")

# SSN/SOSA namespaces
SSN = Namespace("http://www.w3.org/ns/ssn/")
SOSA = Namespace("http://www.w3.org/ns/sosa/")

# WaterML namespace
WML = Namespace("http://www.opengis.net/waterml/2.0")


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def kg(tmp_path: Path) -> KnowledgeGraph:
    """Create a KnowledgeGraph instance with a temp output directory."""
    return KnowledgeGraph(output_dir=tmp_path / "kg_processed")


@pytest.fixture
def sample_graph() -> Graph:
    """Create a small RDF graph for testing."""
    g = Graph()
    DH = Namespace("http://dryland-water-harvesting.org/ontology#")
    SWEET = Namespace("http://sweetontology.net/")
    SOSA = Namespace("http://www.w3.org/ns/sosa/")

    # Add some triples
    g.add((DH.CheckDam, RDF.type, OWL.Class))
    g.add((DH.CheckDam, RDFS.label, Literal("Check Dam")))
    g.add((DH.CheckDam, RDFS.subClassOf, DH.WaterHarvestingStructure))
    g.add((DH.WaterHarvestingStructure, RDF.type, OWL.Class))
    g.add((DH.RainfallObservation, RDF.type, OWL.Class))
    g.add((DH.RainfallObservation, RDFS.subClassOf, SOSA.Observation))
    g.add((DH.WaterHarvestingStructure, RDF.type, OWL.Class))

    return g


# ---------------------------------------------------------------------------
# KnowledgeGraph initialization tests
# ---------------------------------------------------------------------------

def test_kg_initialization(kg: KnowledgeGraph, tmp_path: Path) -> None:
    """KnowledgeGraph should initialize with correct output dir."""
    assert kg.output_dir == tmp_path / "kg_processed"
    assert kg.output_dir.exists()


def test_kg_initialization_default_dir(kg: KnowledgeGraph) -> None:
    """KnowledgeGraph should initialize with default output dir."""
    kg2 = KnowledgeGraph()
    assert kg2.output_dir.exists()


def test_kg_graph_is_rdf_graph(kg: KnowledgeGraph) -> None:
    """KnowledgeGraph.graph should be an rdflib Graph."""
    assert isinstance(kg.graph, Graph)


def test_kg_has_ontology_loaded(kg: KnowledgeGraph) -> None:
    """KnowledgeGraph should load the ontology file."""
    assert len(kg.graph) > 0, "Ontology graph should not be empty"


def test_kg_get_data_dir(kg: KnowledgeGraph) -> None:
    """get_data_dir should return the data directory path."""
    assert kg.get_data_dir() == kg.data_dir


# ---------------------------------------------------------------------------
# Triple management tests
# ---------------------------------------------------------------------------

def test_add_triple(kg: KnowledgeGraph) -> None:
    """add_triple should add a triple to the graph."""
    subject = URIRef("http://dryland-water-harvesting.org/ontology#TestEntity")
    predicate = URIRef("http://www.w3.org/1999/02/22-rdf-syntax-ns#type")
    obj = URIRef("http://dryland-water-harvesting.org/ontology#Catchment")

    kg.add_triple(subject, predicate, obj)
    assert (subject, predicate, obj) in kg.graph


def test_add_triples(kg: KnowledgeGraph) -> None:
    """add_triples should add multiple triples to the graph."""
    triples = [
        (URIRef("http://dryland-water-harvesting.org/ontology#Entity1"),
         RDF.type, DH.Catchment),
        (URIRef("http://dryland-water-harvesting.org/ontology#Entity2"),
         RDF.type, DH.CheckDam),
    ]
    kg.add_triples(triples)
    assert (URIRef("http://dryland-water-harvesting.org/ontology#Entity1"), RDF.type, DH.Catchment) in kg.graph
    assert (URIRef("http://dryland-water-harvesting.org/ontology#Entity2"), RDF.type, DH.CheckDam) in kg.graph


def test_add_triple_closed_graph(kg: KnowledgeGraph) -> None:
    """add_triple should raise KnowledgeGraphError if graph is closed."""
    kg.close()
    with pytest.raises(KnowledgeGraphError, match="Knowledge graph is closed"):
        kg.add_triple(
            URIRef("http://dryland-water-harvesting.org/ontology#Test"),
            RDF.type, DH.CheckDam
        )


# ---------------------------------------------------------------------------
# Query tests
# ---------------------------------------------------------------------------

def test_query(kg: KnowledgeGraph) -> None:
    """query should execute a SPARQL query."""
    results = kg.query("SELECT ?s ?p ?o WHERE { ?s ?p ?o } LIMIT 5")
    assert len(results) > 0


def test_query_as_dict(kg: KnowledgeGraph) -> None:
    """query_as_dict should return results as list of dicts."""
    results = kg.query_as_dict("SELECT ?s ?p ?o WHERE { ?s ?p ?o } LIMIT 5")
    assert isinstance(results, list)
    if len(results) > 0:
        assert isinstance(results[0], dict)


def test_query_closed_graph(kg: KnowledgeGraph) -> None:
    """query should raise KnowledgeGraphError if graph is closed."""
    kg.close()
    with pytest.raises(KnowledgeGraphError, match="Knowledge graph is closed"):
        kg.query("SELECT ?s WHERE { ?s ?p ?o }")


# ---------------------------------------------------------------------------
# Path/URI tests
# ---------------------------------------------------------------------------

def test_get_subjects(kg: KnowledgeGraph) -> None:
    """get_subjects should return subjects matching predicate/object."""
    # Add a triple first
    kg.add_triple(
        URIRef("http://dryland-water-harvesting.org/ontology#TestCatchment"),
        RDF.type, DH.Catchment
    )
    subjects = kg.get_subjects(predicate=RDF.type, obj=DH.Catchment)
    assert URIRef("http://dryland-water-harvesting.org/ontology#TestCatchment") in subjects


def test_get_objects(kg: KnowledgeGraph) -> None:
    """get_objects should return objects matching subject/predicate."""
    kg.add_triple(
        URIRef("http://dryland-water-harvesting.org/ontology#TestCatchment"),
        RDF.type, DH.Catchment
    )
    objects = kg.get_objects(subject=URIRef("http://dryland-water-harvesting.org/ontology#TestCatchment"), predicate=RDF.type)
    assert DH.Catchment in objects


def test_get_predicates(kg: KnowledgeGraph) -> None:
    """get_predicates should return predicates matching subject/object."""
    kg.add_triple(
        URIRef("http://dryland-water-harvesting.org/ontology#TestCatchment"),
        RDF.type, DH.Catchment
    )
    predicates = kg.get_predicates(subject=URIRef("http://dryland-water-harvesting.org/ontology#TestCatchment"))
    assert RDF.type in predicates


# ---------------------------------------------------------------------------
# Serialize tests
# ---------------------------------------------------------------------------

def test_serialize(kg: KnowledgeGraph, tmp_path: Path) -> None:
    """serialize should write the graph to a file."""
    output_path = tmp_path / "test_output.ttl"
    kg.serialize(filename=str(output_path), format="turtle")
    assert output_path.exists()
    assert output_path.read_text().strip() != ""


def test_serialize_invalid_format(kg: KnowledgeGraph) -> None:
    """serialize should raise ValueError for invalid format."""
    with pytest.raises(ValueError, match="Unsupported format"):
        kg.serialize(filename="test.xyz", format="invalid")


# ---------------------------------------------------------------------------
# Metadata tests
# ---------------------------------------------------------------------------

def test_create_metadata(kg: KnowledgeGraph, tmp_path: Path) -> None:
    """create_metadata should return a valid DatasetMetadata."""
    test_file = tmp_path / "test.ttl"
    test_file.write_bytes(b"dummy")

    meta = kg.create_metadata(
        file_path=test_file,
        source="Test Source",
        dataset_name="Test Dataset",
    )
    assert meta.source == "Test Source"
    assert meta.source == "Test Source"


def test_save_metadata(kg: KnowledgeGraph, tmp_path: Path) -> None:
    """save_metadata should write metadata file."""
    test_file = tmp_path / "test.ttl"
    test_file.write_bytes(b"dummy")

    meta = kg.create_metadata(
        file_path=test_file,
        source="Test Source",
        dataset_name="Test Dataset",
    )
    meta_path = kg.save_metadata(test_file, meta)
    assert meta_path.exists()
    assert meta_path.name == "test.ttl.meta.json"


# ---------------------------------------------------------------------------
# Data category tests
# ---------------------------------------------------------------------------

def test_is_synthetic(kg: KnowledgeGraph) -> None:
    """is_synthetic should detect synthetic data."""
    df_placeholder = None  # Not used in this test
    assert kg.is_synthetic(None) is False

    marked = KnowledgeGraph.mark_synthetic(None)
    assert kg.is_synthetic(marked) is True


def test_mark_synthetic(kg: KnowledgeGraph) -> None:
    """mark_synthetic should mark data as synthetic."""
    marked = KnowledgeGraph.mark_synthetic(None)
    assert marked.attrs.get("data_category") == "synthetic"


# ---------------------------------------------------------------------------
# Data category constants tests
# ---------------------------------------------------------------------------

def test_data_category_constants() -> None:
    """DataCategory should have expected values."""
    assert DataCategory.RAW == "raw"
    assert DataCategory.CLEANED == "cleaned"
    assert DataCategory.DERIVED == "derived"
    assert DataCategory.SYNTHETIC == "synthetic"


# ---------------------------------------------------------------------------
# Integration with existing ontology
# ---------------------------------------------------------------------------

def test_ontology_has_required_classes(kg: KnowledgeGraph) -> None:
    """Ontology should contain required classes from requirements matrix."""
    required_classes = [
        DH.Catchment,
        DH.CheckDam,
        DH.FarmPond,
        DH.RunoffVolume,
        DH.RechargeRate,
    ]
    for cls in required_classes:
        assert (cls, RDF.type, OWL.Class) in kg.graph, f"Missing class: {cls}"


def test_ontology_has_object_properties(kg: KnowledgeGraph) -> None:
    """Ontology should contain object properties."""
    obj_props = list(kg.graph.subjects(RDF.type, OWL.ObjectProperty))
    assert len(obj_props) > 0, "No object properties found"


def test_ontology_has_datatype_properties(kg: KnowledgeGraph) -> None:
    """Ontology should contain datatype properties."""
    dt_props = list(kg.graph.subjects(RDF.type, OWL.DatatypeProperty))
    assert len(dt_props) > 0, "No datatype properties found"


def test_geoSPARQL_classes(kg: KnowledgeGraph) -> None:
    """Ontology should contain GeoSPARQL classes."""
    assert (GEO.Feature, RDF.type, OWL.Class) in kg.graph
    assert (GEO.Geometry, RDF.type, OWL.Class) in kg.graph


def test_SSN_SOSA_classes(kg: KnowledgeGraph) -> None:
    """Ontology should contain SSN/SOSA classes."""
    assert (SSN.Sensor, RDF.type, OWL.Class) in kg.graph
    assert (SOSA.Observation, RDF.type, OWL.Class) in kg.graph
    assert (SOSA.FeatureOfInterest, RDF.type, OWL.Class) in kg.graph


def test_WML_datatype_properties(kg: KnowledgeGraph) -> None:
    """Ontology should contain WaterML datatype properties."""
    assert (WML.observationIdentifier, RDF.type, OWL.DatatypeProperty) in kg.graph
    assert (WML.phenomenonTime, RDF.type, OWL.DatatypeProperty) in kg.graph


# ---------------------------------------------------------------------------
# Data category tests
# ---------------------------------------------------------------------------

def test_data_category_constants() -> None:
    """DataCategory should have expected values."""
    assert DataCategory.RAW == "raw"
    assert DataCategory.CLEANED == "cleaned"
    assert DataCategory.DERIVED == "derived"
    assert DataCategory.SYNTHETIC == "synthetic"