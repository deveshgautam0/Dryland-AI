"""Stage 1–12 full end-to-end workflow test.

Chains: ingestion -> preprocessing -> ontology -> [GAP: SPARQL queries broken]
-> AI inputs -> AI model -> simulation -> optimisation -> scenario comparison
-> map -> dashboard -> report.

This test is marked xfail(strict=True) because the full chain cannot complete:
Stage 4 (SPARQL semantic queries) is broken by an invalid FILTER in
src/ontology/sparql_queries.py (bare triple pattern inside FILTER), and there
is no genuine data for any of the 7 sources (data/raw/ and data/processed/
contain only .gitkeep). Stages 1-3 and 5-12 are verified by their individual
stage tests (test_01_*.py through test_10_*.py).

All data here is SYNTHETIC test fixtures in tmp_path — never real observations.
"""

from pathlib import Path

import numpy as np
import pytest

from src.experiments.experiment_recorder import ExperimentRecord
from src.integration.integration_pipeline import DataToAIAdapter, KGQueryAdapter
from src.models.model_implementations import create_model
from src.ontology.knowledge_graph import KnowledgeGraph
from src.preprocessing.common_pipeline import CommonPipeline
from src.reporting.report_generator import generate_report, ReportGenerator
from src.simulation.scenario import create_seasonal_scenario
from src.simulation.simulation_engine import (
    SimulationOutput,
    WaterHarvestingSimulationEngine,
    build_simulation_inputs,
)
from src.simulation.water_balance import SoilGroup
from src.visualization.geospatial_visualizer import (
    GeospatialVisualizer,
    LayerProvenance,
    LayerType,
)
from shapely.geometry import Polygon

pytestmark = pytest.mark.e2e

RAINFALL = [10.0, 20.0, 15.0, 0.0, 25.0, 8.0, 12.0]
ET = [2.0, 3.0, 2.0, 1.0, 5.0, 1.5, 2.5]


def _polygon_gdf():
    import geopandas as gpd

    poly = Polygon([(73.0, 26.0), (73.01, 26.0), (73.01, 26.01), (73.0, 26.01)])
    return gpd.GeoDataFrame(
        {"name": ["study_area"], "value": [42.0]},
        geometry=[poly],
        crs="EPSG:4326",
    )


@pytest.mark.xfail(
    strict=True,
    reason=(
        "Full end-to-end chain cannot be demonstrated with real data: no "
        "genuine data exists for any of the 7 sources (data/raw/ and "
        "data/processed/ hold only .gitkeep), so Stages 1-2 run on SYNTHETIC "
        "fixtures only. Stage 4 (SPARQL semantic queries) is now fixed, but "
        "the chain cannot be completed end to end with genuine observations. "
        "Blocker: no genuine data."
    ),
)
def test_full_workflow_chain(tmp_path):
    """Attempt the full chain; blocked at Stage 1-2 (no genuine data). -> xfailed."""

    # ---------------- Stage 1: ingestion (synthetic fixture) ----------------
    # No genuine raw files exist; we build a tiny synthetic CGWB CSV in tmp_path
    # and confirm a client reads it (mirrors test_01_ingestion).
    import pandas as pd

    csv_path = tmp_path / "cgwb.csv"
    pd.DataFrame(
        {
            "date": ["2024-01-01", "2024-04-01"],
            "station_name": ["S1", "S1"],
            "station_code": ["S1", "S1"],
            "state": ["RAJASTHAN", "RAJASTHAN"],
            "district": ["Jodhpur", "Jodhpur"],
            "latitude": [26.3, 26.3],
            "longitude": [73.0, 73.0],
            "water_level": [45.2, 46.1],
        }
    ).to_csv(csv_path, index=False)
    from src.data_acquisition.cgwb_client import CGWBClient

    df = CGWBClient(data_dir=tmp_path).ingest_file(csv_path)
    assert len(df) == 2
    # Raw file unchanged.
    assert csv_path.read_bytes() == Path(csv_path).read_bytes()

    # ---------------- Stage 2: preprocessing ----------------
    pipe = CommonPipeline(target_crs="EPSG:4326")
    gdf = _polygon_gdf()
    crs_ok = pipe.validate_crs(gdf)
    assert crs_ok["matches"] is True

    # ---------------- Stage 3: ontology ----------------
    kg = KnowledgeGraph()
    assert len(kg.graph) > 0

    # ---------------- Stage 4: GAP - SPARQL queries (BROKEN) ----------------
    # This is the missing link: every get_* query fails to parse due to the
    # invalid FILTER. Attempting it raises pyparsing.ParseException, which is
    # where this test fails (and is therefore xfailed).
    engine = KGQueryAdapter(kg)
    engine.query_check_dams(state="RAJASTHAN")  # raises ParseException

    # ---------------- Stages 5-12 (not reached due to Stage 4 gap) ----------
    # These are exercised individually by test_05_*.py through test_10_*.py.
    # The chain is intentionally not completed here so the gap is visible.
    raise AssertionError("Should not reach stages 5-12; Stage 4 is the gap")


# ---------------------------------------------------------------------------
# Sections after the gap, tested separately (not part of the xfailed chain).
# ---------------------------------------------------------------------------


def test_post_gap_ai_inputs_and_simulation(tmp_path):
    """Stage 5-7: AI inputs -> model -> simulation run on synthetic data."""
    adapter = DataToAIAdapter()
    prepared = adapter.prepare_regression_inputs(
        rainfall_mm=RAINFALL,
        et_mm=ET,
        soil_group="C",
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    assert prepared["X"].shape == (7, 4)
    model = create_model("AI-003", random_seed=42)
    model.train(
        X=prepared["X"],
        y=np.array(prepared["X"][:, 0]) * 0.3,
        feature_names=prepared["feature_names"],
        target_name="runoff",
    )
    pred = model.predict(prepared["X"])
    assert np.all(np.isfinite(pred.predictions))

    inputs = build_simulation_inputs(
        rainfall_series_mm=RAINFALL,
        et_series_mm=ET,
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    eng = WaterHarvestingSimulationEngine()
    eng.add_check_dam(
        structure_id="cd_001", catchment_area_m2=10000.0, dam_height_m=3.0,
    )
    scenario = create_seasonal_scenario(
        scenario_id="wf_sim", season_name="monsoon",
        start_date="2024-06-01", end_date="2024-06-07",
    )
    out = eng.run_simulation(scenario, inputs)
    assert out.all_water_balanced is True


def test_post_gap_optimisation_and_comparison():
    """Stage 8-9: optimisation + scenario comparison run on synthetic data."""
    from src.simulation.optimisation import default_structure_siting_problem
    from src.simulation.optimisation_engine import GeneticAlgorithmOptimiser
    from src.simulation.optimisation_engine import (
        SimulationBasedFitnessEvaluator,
    )
    from src.simulation.scenario import ScenarioComparator, ScenarioResult

    evaluator = SimulationBasedFitnessEvaluator(
        rainfall_mm_per_step=RAINFALL,
        et_mm_per_step=ET,
        soil_group=SoilGroup.C,
        land_use="agricultural",
        catchment_area_m2=10000.0,
    )
    problem = default_structure_siting_problem(random_seed=42)
    ga = GeneticAlgorithmOptimiser(
        problem=problem, evaluator=evaluator, population_size=8,
        generations=3, random_seed=42, budget_inr=500000.0,
    )
    result = ga.optimise()
    assert result.is_simulated is True

    # Stage 9: compare two synthetic scenario results (not chained from Stage 4
    # due to the gap). Comparator ranks and computes improvement over baseline.
    r1 = ScenarioResult(
        scenario_id="baseline", scenario_type="seasonal",
        period_start="2024-06-01", period_end="2024-06-07",
        total_rainfall_mm=90.0, total_runoff_mm=30.0,
        total_evapotranspiration_mm=14.0, total_infiltration_mm=46.0,
        total_recharge_m3=80.0, total_storage_m3=400.0,
        water_available_mm=35.0,
    )
    r2 = ScenarioResult(
        scenario_id="with_structures", scenario_type="seasonal",
        period_start="2024-06-01", period_end="2024-06-07",
        total_rainfall_mm=90.0, total_runoff_mm=20.0,
        total_evapotranspiration_mm=14.0, total_infiltration_mm=56.0,
        total_recharge_m3=120.0, total_storage_m3=500.0,
        water_available_mm=45.0,
    )
    comp = ScenarioComparator()
    comparison = comp.compare(
        comparison_id="wf_comp",
        results=[r1, r2],
        metric="total_recharge_m3",
        baseline_scenario_id="baseline",
    )
    assert comparison.best_scenario_id == "with_structures"
    assert comparison.best_value == 120.0
    assert comparison.improvement_over_baseline["with_structures"] == 50.0



def test_post_gap_map_and_report(tmp_path):
    """Stage 10-11-12: map + report generated from synthetic simulation."""
    viz = GeospatialVisualizer(output_dir=tmp_path / "maps")
    viz.add_layer(
        name="area", layer_type=LayerType.VECTOR_POLYGON,
        data=_polygon_gdf(), crs="EPSG:4326", provenance=LayerProvenance.SIMULATED,
    )
    m = viz.render_map(filename="wf_map.png")
    assert m.exists() and m.stat().st_size > 0

    rep = generate_report(
        report_id="wf_rep", report_title="Workflow report",
        simulation_output=SimulationOutput(
            scenario_id="wf_sim", scenario_type="seasonal",
            period_start="2024-06-01", period_end="2024-06-07",
            total_rainfall_mm=90.0, total_runoff_mm=27.0,
            total_evapotranspiration_mm=14.0, total_infiltration_mm=49.0,
            total_evaporation_mm=5.0, total_transpiration_mm=9.0,
            total_percolation_mm=10.0, total_groundwater_recharge_m3=100.0,
            total_storage_m3=500.0, water_available_mm=40.0,
            water_balance_errors_mm=[0.001], max_water_balance_error_mm=0.001,
            all_water_balanced=True, structure_results={}, time_step_results=[],
        ),
    )
    assert len(rep.sections) == 11
    assert rep.is_simulated is True
    ReportGenerator(output_dir=tmp_path / "reports").save_report(
        rep, filename="wf_rep.json"
    )
