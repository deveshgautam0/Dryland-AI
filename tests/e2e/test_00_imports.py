"""Trivial import / collection smoke tests for the e2e suite.

Verifies the main packages under src/ import cleanly before any stage
tests are written. These tests never touch the network or real data.
"""

import pytest

pytestmark = pytest.mark.e2e


def test_imports_data_acquisition():
    from src.data_acquisition import __init__  # noqa: F401


def test_imports_preprocessing():
    from src.preprocessing import common_pipeline  # noqa: F401


def test_imports_ontology():
    from src.ontology import knowledge_graph, sparql_queries  # noqa: F401


def test_imports_models():
    from src.models import model_implementations, ai_architecture  # noqa: F401


def test_imports_simulation():
    from src.simulation import simulation_engine, water_balance, structures, scenario  # noqa: F401


def test_imports_optimisation_engine():
    from src.simulation import optimisation_engine  # noqa: F401


def test_imports_integration():
    from src.integration import integration_pipeline  # noqa: F401


def test_imports_visualization():
    from src.visualization import geospatial_visualizer  # noqa: F401


def test_imports_reporting():
    from src.reporting import report_generator  # noqa: F401


def test_imports_dashboard_app():
    from src.dashboard import app  # noqa: F401


def test_imports_experiments():
    from src.experiments import experiment_config, experiment_runner  # noqa: F401


def test_ontology_parses():
    """DrylandHarvesting.owl parses into a non-empty rdflib graph."""
    from pathlib import Path

    from rdflib import Graph

    project_root = Path(__file__).resolve().parent.parent.parent
    ontology_path = project_root / "ontology" / "DrylandHarvesting.owl"
    g = Graph()
    g.parse(str(ontology_path), format="xml")
    assert len(g) > 0, "Ontology graph should contain triples"
