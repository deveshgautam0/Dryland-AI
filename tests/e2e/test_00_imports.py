"""Trivial import / collection smoke tests for the e2e suite.

Verifies the main packages under src/ import cleanly before any stage
tests are written. These tests never touch the network or real data.
"""

import pytest

pytestmark = pytest.mark.e2e


def test_imports_data_acquisition():
    from src.data_acquisition import bhuvan_client, cgwb_client, imd_client, nasa_power_client, srtm_client, soil_client, india_water_portal_client
    expected = {
        bhuvan_client: "BhuvanClient",
        cgwb_client: "CGWBClient",
        imd_client: "IMDClient",
        nasa_power_client: "NASAPowerClient",
        srtm_client: "SRTMClient",
        soil_client: "SoilClient",
        india_water_portal_client: "IndiaWaterPortalClient",
    }
    for m, client_name in expected.items():
        assert m is not None
        assert hasattr(m, client_name), f"{m.__name__} missing {client_name}"


def test_imports_preprocessing():
    from src.preprocessing import common_pipeline
    assert common_pipeline is not None
    assert hasattr(common_pipeline, "CommonPipeline")


def test_imports_ontology():
    from src.ontology import knowledge_graph, sparql_queries
    assert knowledge_graph is not None
    assert sparql_queries is not None
    assert hasattr(knowledge_graph, "KnowledgeGraph")
    assert hasattr(sparql_queries, "SPARQLQueryEngine")


def test_imports_models():
    from src.models import model_implementations, ai_architecture
    assert model_implementations is not None
    assert ai_architecture is not None
    assert hasattr(model_implementations, "BaseAIModel")


def test_imports_simulation():
    from src.simulation import simulation_engine, water_balance, structures, scenario
    assert simulation_engine is not None
    assert water_balance is not None
    assert structures is not None
    assert scenario is not None
    assert callable(simulation_engine.WaterHarvestingSimulationEngine)
    assert callable(water_balance.scs_cn_runoff)
    assert callable(structures.CheckDam)
    assert callable(scenario.create_seasonal_scenario)


def test_imports_optimisation_engine():
    from src.simulation import optimisation_engine
    assert optimisation_engine is not None
    assert hasattr(optimisation_engine, "GeneticAlgorithmOptimiser")


def test_imports_integration():
    from src.integration import integration_pipeline
    assert integration_pipeline is not None
    assert hasattr(integration_pipeline, "IntegratedPipeline")


def test_imports_visualization():
    from src.visualization import geospatial_visualizer
    assert geospatial_visualizer is not None
    assert hasattr(geospatial_visualizer, "GeospatialVisualizer")


def test_imports_reporting():
    from src.reporting import report_generator
    assert report_generator is not None
    assert hasattr(report_generator, "ReportGenerator")


def test_imports_dashboard_app():
    from src.dashboard import app
    assert app is not None
    assert callable(app.main)


def test_imports_experiments():
    from src.experiments import experiment_config, experiment_runner
    assert experiment_config is not None
    assert experiment_runner is not None
    assert callable(experiment_config.ExperimentConfig)
    assert callable(experiment_runner.ExperimentRunner)


def test_ontology_parses():
    """DrylandHarvesting.owl parses into a non-empty rdflib graph."""
    from pathlib import Path

    from rdflib import Graph

    project_root = Path(__file__).resolve().parent.parent.parent
    ontology_path = project_root / "ontology" / "DrylandHarvesting.owl"
    g = Graph()
    g.parse(str(ontology_path), format="xml")
    assert len(g) > 0, "Ontology graph should contain triples"
