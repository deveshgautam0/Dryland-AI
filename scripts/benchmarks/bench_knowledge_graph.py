#!/usr/bin/env python3
"""
Benchmark: Ontology loading and knowledge-graph operations (Prompt 30, Step 3).

Measures:
- Loading DrylandHarvesting.owl into an rdflib Graph / KnowledgeGraph
- Adding triples (simulating knowledge-graph population)
- SPARQL queries: get_check_dams, get_farm_ponds, get_simulation_scenarios,
  get_rainfall_observations, get_groundwater_observations,
  get_soil_characteristics, get_land_use_categories, get_elevation_data,
  get_ai_model_outputs, query_custom
- SPARQL query performance at different graph sizes (scaling)

Usage:
    python scripts/benchmarks/bench_knowledge_graph.py [--quick|--full]

Outputs:
    reports/performance/bench_knowledge_graph_<iso>.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from rdflib import Graph, Namespace, RDF, RDFS, OWL, Literal, URIRef, XSD

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from src.ontology.knowledge_graph import KnowledgeGraph
from src.ontology.sparql_queries import SPARQLQueryEngine
from scripts.benchmarks.bench_common import bench, save_benchmark

DH = Namespace("http://dryland-water-harvesting.org/ontology#")
ONTOLOGY_PATH = Path("ontology/DrylandHarvesting.owl")


def _build_kg_with_triples(n_triples: int) -> KnowledgeGraph:
    """Build a KG with the ontology loaded plus n_triples synthetic triples."""
    kg = KnowledgeGraph()  # auto-loads ontology
    for i in range(n_triples):
        s = URIRef(f"http://example.org/test#Entity_{i}")
        p = DH.hasCheckDamHeight if i % 3 == 0 else DH.hasFarmPondVolume
        o = Literal(float(i), datatype=XSD.decimal) if i % 3 == 0 else Literal(float(i * 10), datatype=XSD.decimal)
        kg.add_triple(s, p, o)
    return kg


def bench_ontology_load() -> dict:
    """Benchmark loading the ontology into a KnowledgeGraph."""
    result = bench(lambda: KnowledgeGraph(), n_runs=10)
    return {"ontology_load_s": result}


def bench_sparql_queries() -> dict:
    """Benchmark each SPARQL query method on a graph with data."""
    kg = _build_kg_with_triples(1000)
    engine = SPARQLQueryEngine(kg)

    results = {}

    # Each get_* method
    result = bench(lambda: engine.get_check_dams(), n_runs=20)
    results["get_check_dams_s"] = result

    result = bench(lambda: engine.get_farm_ponds(), n_runs=20)
    results["get_farm_ponds_s"] = result

    result = bench(lambda: engine.get_simulation_scenarios(), n_runs=20)
    results["get_simulation_scenarios_s"] = result

    result = bench(lambda: engine.get_rainfall_observations(), n_runs=20)
    results["get_rainfall_observations_s"] = result

    result = bench(lambda: engine.get_groundwater_observations(), n_runs=20)
    results["get_groundwater_observations_s"] = result

    result = bench(lambda: engine.get_soil_characteristics(), n_runs=20)
    results["get_soil_characteristics_s"] = result

    result = bench(lambda: engine.get_land_use_categories(), n_runs=20)
    results["get_land_use_categories_s"] = result

    result = bench(lambda: engine.get_elevation_data(), n_runs=20)
    results["get_elevation_data_s"] = result

    result = bench(lambda: engine.get_ai_model_outputs(), n_runs=20)
    results["get_ai_model_outputs_s"] = result

    # Custom SPARQL query
    custom_query = """
    PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
    SELECT ?s ?o WHERE {
        ?s dh:hasCheckDamHeight ?o .
        FILTER(?o > 10.0)
    }
    """
    result = bench(lambda: kg.query_as_dict(custom_query), n_runs=20)
    results["query_custom_s"] = result

    return results


def bench_sparql_scaling() -> dict:
    """Benchmark SPARQL query performance at different graph sizes."""
    results = {}
    for factor_name, n_triples in [("1k", 1_000), ("5k", 5_000), ("10k", 10_000)]:
        kg = _build_kg_with_triples(n_triples)
        engine = SPARQLQueryEngine(kg)
        result = bench(lambda: engine.get_check_dams(), n_runs=10)
        results[f"get_check_dams_{n_triples}_triples_s"] = result

        result = bench(lambda: engine.get_check_dams(state="RAJASTHAN"), n_runs=10)
        results[f"get_check_dams_filtered_{n_triples}_triples_s"] = result

    return results


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Benchmark knowledge graph")
    parser.add_argument("--quick", action="store_true", help="Quick run")
    parser.add_argument("--full", action="store_true", help="Full run with scaling")
    args = parser.parse_args()

    all_results = {}

    print("=== Benchmark: Ontology Load ===")
    load = bench_ontology_load()
    all_results["ontology_load"] = load
    save_benchmark("bench_kg_ontology_load", load)

    print("=== Benchmark: SPARQL Queries ===")
    queries = bench_sparql_queries()
    all_results["sparql_queries"] = queries
    save_benchmark("bench_kg_sparql_queries", queries)

    if args.full:
        print("=== Benchmark: SPARQL Scaling ===")
        scaling = bench_sparql_scaling()
        all_results["sparql_scaling"] = scaling
        save_benchmark("bench_kg_sparql_scaling", scaling)

    print("\nDone. Results saved to reports/performance/")


if __name__ == "__main__":
    main()
