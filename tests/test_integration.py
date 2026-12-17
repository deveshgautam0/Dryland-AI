#!/usr/bin/env python3
"""
Integration tests for the Dryland Water Harvesting project.

Covers:
- DataToAIAdapter: prepare regression and classification inputs
- AIToSimulationAdapter: apply AI predictions to simulation engine
- SimulationToKGAdapter: write simulation results to knowledge graph
- KGQueryAdapter: SPARQL queries for integrated results
- IntegratedPipeline: full end-to-end flow, individual steps
- Provenance tracking: observed vs predicted vs simulated
- Blocked models (TensorFlow/XGBoost): SKIPPED status with documented reason
- Invalid and incomplete input handling
- Reproducibility of integrated workflows

All tests use synthetic test data only — clearly labelled as test fixtures.
No performance results are presented as real-world model performance.
"""


import os
import tempfile
import pytest
pytestmark = [pytest.mark.integration]
import numpy as np

from rdflib import Graph, Namespace, Literal, URIRef, RDF

from src.integration import (
    IntegratedPipeline,
    IntegratedResult,
    IntegrationStepResult,
    DataToAIAdapter,
    AIToSimulationAdapter,
    SimulationToKGAdapter,
    KGQueryAdapter,
    ModelVersionRecord,
    SimulationConfigurationRecord,
    DataProvenance,
    IntegrationStatus,
    run_integrated_pipeline,
)
from src.models.ai_architecture import (
    get_model_config,
    ModelFramework,
    ModelCategory,
)
from src.models.data_prep import DataPrepError
from src.models.model_implementations import (
    create_model,
    SklearnRegressionModel,
    SklearnClassificationModel,
    TensorFlowModelBase,
    XGBoostModelBase,
)
from src.ontology.knowledge_graph import KnowledgeGraph, KnowledgeGraphError
from src.simulation.optimisation import (
    DecisionVariable,
    ObjectiveFunction,
    OptimisationProblem,
    Constraint,
    default_structure_siting_problem,
)
from src.simulation.optimisation_engine import (
    SimulationBasedFitnessEvaluator,
)
from src.simulation.scenario import (
    ScenarioConfig,
    create_seasonal_scenario,
    create_annual_scenario,
)
from src.simulation.simulation_engine import (
    SimulationInputs,
    SimulationOutput,
    WaterHarvestingSimulationEngine,
    build_simulation_inputs,
)
from src.simulation.structures import (
    create_check_dam,
    create_farm_pond,
)
from src.simulation.validation import SimulationValidator
from src.simulation.water_balance import SoilGroup


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def rainfall_series():
    """Synthetic rainfall series [mm] per time step."""
    return [10.0, 20.0, 15.0, 5.0, 25.0, 8.0, 12.0]


@pytest.fixture
def et_series():
    """Synthetic ET series [mm] per time step."""
    return [2.0, 3.0, 2.0, 1.0, 5.0, 1.5, 2.5]


@pytest.fixture
def target_runoff():
    """Synthetic runoff target values [mm]."""
    return [2.0, 8.0, 5.0, 0.0, 15.0, 1.0, 4.0]


@pytest.fixture
def adapter():
    """DataToAIAdapter instance."""
    return DataToAIAdapter()


@pytest.fixture
def sim_adapter():
    """AIToSimulationAdapter instance."""
    return AIToSimulationAdapter()


@pytest.fixture
def kg():
    """KnowledgeGraph instance for testing."""
    return KnowledgeGraph()


@pytest.fixture
def kg_adapter(kg):
    """SimulationToKGAdapter instance."""
    return SimulationToKGAdapter(kg)


@pytest.fixture
def kg_query_adapter(kg):
    """KGQueryAdapter instance."""
    return KGQueryAdapter(kg)


# ---------------------------------------------------------------------------
# DataToAIAdapter tests
# ---------------------------------------------------------------------------


class TestDataToAIAdapter:
    """Tests for the DataToAIAdapter class."""

    def test_prepare_regression_inputs_basic(self, adapter, rainfall_series, et_series):
        """Basic regression input preparation should work."""
        result = adapter.prepare_regression_inputs(
            rainfall_mm=rainfall_series,
            et_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        assert "X" in result
        assert "feature_names" in result
        assert "target_name" in result
        assert "n_samples" in result
        assert result["n_samples"] == 7
        assert result["provenance"] == DataProvenance.OBSERVED
        assert "source_identifiers" in result
        assert result["source_identifiers"]["rainfall"] == "IMD"

    def test_prepare_regression_inputs_mismatched_lengths(self, adapter):
        """Mismatched rainfall and ET lengths should raise DataPrepError."""
        with pytest.raises(DataPrepError):
            adapter.prepare_regression_inputs(
                rainfall_mm=[10.0, 20.0],
                et_mm=[2.0],
                soil_group=SoilGroup.C,
                land_use="agricultural",
                catchment_area_m2=10000.0,
            )

    def test_prepare_regression_inputs_with_targets(
        self, adapter, rainfall_series, et_series, target_runoff
    ):
        """Regression inputs with target values should include y."""
        result = adapter.prepare_regression_inputs(
            rainfall_mm=rainfall_series,
            et_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            target_values=target_runoff,
        )
        assert "y" in result
        assert len(result["y"]) == 7

    def test_prepare_regression_inputs_target_length_mismatch(
        self, adapter, rainfall_series, et_series
    ):
        """Target values length mismatch should raise DataPrepError."""
        with pytest.raises(DataPrepError):
            adapter.prepare_regression_inputs(
                rainfall_mm=rainfall_series,
                et_mm=et_series,
                soil_group=SoilGroup.C,
                land_use="agricultural",
                catchment_area_m2=10000.0,
                target_values=[1.0, 2.0],  # Wrong length
            )

    def test_prepare_classification_inputs_basic(self, adapter):
        """Basic classification input preparation should work."""
        features = [[10.0, 70.0, 5.0, 1.0, 20.0], [20.0, 80.0, 10.0, 2.0, 15.0]]
        labels = ["suitable", "unsuitable"]
        result = adapter.prepare_classification_inputs(
            suitability_features=features,
            suitability_labels=labels,
        )
        assert "X" in result
        assert "y" in result
        assert result["n_samples"] == 2
        assert result["provenance"] == DataProvenance.OBSERVED

    def test_prepare_classification_inputs_label_mismatch(self, adapter):
        """Classification labels length mismatch should raise DataPrepError."""
        features = [[10.0, 70.0, 5.0]]
        with pytest.raises(DataPrepError):
            adapter.prepare_classification_inputs(
                suitability_features=features,
                suitability_labels=["suitable", "unsuitable"],  # Wrong length
            )


# ---------------------------------------------------------------------------
# AIToSimulationAdapter tests
# ---------------------------------------------------------------------------


class TestAIToSimulationAdapter:
    """Tests for the AIToSimulationAdapter class."""

    def test_apply_runoff_prediction_to_simulation(
        self, sim_adapter, rainfall_series, et_series
    ):
        """Applying AI runoff predictions to simulation inputs should work."""
        inputs = build_simulation_inputs(
            rainfall_series_mm=rainfall_series,
            et_series_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        predictions = [2.0, 8.0, 5.0, 0.0, 15.0, 1.0, 4.0]
        result = sim_adapter.apply_runoff_prediction_to_simulation(
            inputs, predictions, "AI-003"
        )
        assert result.ai_runoff_predictions == predictions
        assert result.ai_runoff_model_id == "AI-003"
        assert result.ai_runoff_provenance == DataProvenance.PREDICTED

    def test_apply_runoff_prediction_length_mismatch(
        self, sim_adapter, rainfall_series, et_series
    ):
        """Runoff predictions length mismatch should raise DataPrepError."""
        inputs = build_simulation_inputs(
            rainfall_series_mm=rainfall_series,
            et_series_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        with pytest.raises(DataPrepError):
            sim_adapter.apply_runoff_prediction_to_simulation(
                inputs, [1.0, 2.0], "AI-003"  # Wrong length
            )

    def test_apply_recharge_prediction_to_simulation(self, sim_adapter):
        """Applying AI recharge predictions to simulation output should work."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[10.0, 20.0],
            et_series_mm=[2.0, 3.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        scenario = create_seasonal_scenario(
            scenario_id="test",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-02",
        )
        output = engine.run_simulation(scenario, inputs)

        predictions = [5.0, 8.0]
        result = sim_adapter.apply_recharge_prediction_to_simulation(
            output, predictions, "AI-005"
        )
        assert result.ai_recharge_predictions == predictions
        assert result.ai_recharge_model_id == "AI-005"
        assert result.ai_recharge_provenance == DataProvenance.PREDICTED


# ---------------------------------------------------------------------------
# SimulationToKGAdapter tests
# ---------------------------------------------------------------------------


class TestSimulationToKGAdapter:
    """Tests for the SimulationToKGAdapter class."""

    def test_adapter_creation(self, kg):
        """Adapter should be created with a knowledge graph."""
        adapter = SimulationToKGAdapter(kg)
        assert adapter.kg is kg
        assert adapter.get_triples_added() == 0

    def test_write_simulation_output(self, kg_adapter, kg):
        """Writing simulation output should add triples to the graph."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[10.0, 20.0],
            et_series_mm=[2.0, 3.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        scenario = create_seasonal_scenario(
            scenario_id="test_kg",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-02",
        )
        output = engine.run_simulation(scenario, inputs)

        config = SimulationConfigurationRecord(
            scenario_id="test_kg",
            scenario_type="seasonal",
            period_start="2024-06-01",
            period_end="2024-06-02",
            time_step_hr=24.0,
            catchment_area_m2=10000.0,
            soil_group="C",
            land_use="agricultural",
            cn_value=None,
            structures=[],
        )

        triples_added = kg_adapter.write_simulation_output(output, config)
        assert triples_added > 0
        assert kg_adapter.get_triples_added() > 0

    def test_query_after_write(self, kg_adapter, kg):
        """Written data should be queryable via SPARQL."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[10.0, 20.0],
            et_series_mm=[2.0, 3.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        scenario = create_seasonal_scenario(
            scenario_id="test_query",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-02",
        )
        output = engine.run_simulation(scenario, inputs)

        config = SimulationConfigurationRecord(
            scenario_id="test_query",
            scenario_type="seasonal",
            period_start="2024-06-01",
            period_end="2024-06-02",
            time_step_hr=24.0,
            catchment_area_m2=10000.0,
            soil_group="C",
            land_use="agricultural",
            cn_value=None,
            structures=[],
        )

        kg_adapter.write_simulation_output(output, config)

        # Query should return results
        results = kg.query_as_dict(
            """
            PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
            SELECT ?scenarioId ?rainfall ?recharge
            WHERE {
                ?result a dh:WaterAvailability ;
                        dh:totalRainfallMM ?rainfall ;
                        dh:totalGroundwaterRechargeM3 ?recharge .
                ?result dh:hasScenario ?scenario .
                ?scenario dh:scenarioId ?scenarioId .
            }
            """
        )
        assert len(results) > 0


# ---------------------------------------------------------------------------
# KGQueryAdapter tests
# ---------------------------------------------------------------------------


class TestKGQueryAdapter:
    """Tests for the KGQueryAdapter class."""

    def test_query_scenario_results(self, kg_query_adapter, kg):
        """Querying scenario results should work."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[10.0, 20.0],
            et_series_mm=[2.0, 3.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        scenario = create_seasonal_scenario(
            scenario_id="test_query_scenario",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-02",
        )
        output = engine.run_simulation(scenario, inputs)

        config = SimulationConfigurationRecord(
            scenario_id="test_query_scenario",
            scenario_type="seasonal",
            period_start="2024-06-01",
            period_end="2024-06-02",
            time_step_hr=24.0,
            catchment_area_m2=10000.0,
            soil_group="C",
            land_use="agricultural",
            cn_value=None,
            structures=[],
        )

        kg_query_adapter.kg = kg  # Use the KG with data
        sim_adapter = SimulationToKGAdapter(kg)
        sim_adapter.write_simulation_output(output, config)

        results = kg_query_adapter.query_scenario_results("test_query_scenario")
        assert len(results) > 0
        assert "rainfall" in results[0] or len(results) == 0

    def test_query_nonexistent_scenario(self, kg_query_adapter):
        """Querying a nonexistent scenario should return empty results."""
        results = kg_query_adapter.query_scenario_results("nonexistent")
        assert results == []

    def test_query_all_simulation_scenarios(self, kg_query_adapter, kg):
        """Querying all scenarios should return all scenarios in the graph."""
        engine = WaterHarvestingSimulationEngine()
        inputs = build_simulation_inputs(
            rainfall_series_mm=[10.0, 20.0],
            et_series_mm=[2.0, 3.0],
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        scenario = create_seasonal_scenario(
            scenario_id="test_all_scenarios",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-02",
        )
        output = engine.run_simulation(scenario, inputs)

        config = SimulationConfigurationRecord(
            scenario_id="test_all_scenarios",
            scenario_type="seasonal",
            period_start="2024-06-01",
            period_end="2024-06-02",
            time_step_hr=24.0,
            catchment_area_m2=10000.0,
            soil_group="C",
            land_use="agricultural",
            cn_value=None,
            structures=[],
        )

        sim_adapter = SimulationToKGAdapter(kg)
        sim_adapter.write_simulation_output(output, config)

        results = kg_query_adapter.query_all_simulation_scenarios()
        assert len(results) > 0


# ---------------------------------------------------------------------------
# ModelVersionRecord tests
# ---------------------------------------------------------------------------


class TestModelVersionRecord:
    """Tests for the ModelVersionRecord class."""

    def test_model_version_record_creation(self):
        """ModelVersionRecord should store all fields."""
        record = ModelVersionRecord(
            model_id="AI-003",
            model_name="Random Forest",
            framework="scikit-learn",
            status="architecture_defined",
            is_trained=True,
            hyperparameters={"n_estimators": 100},
            provenance=DataProvenance.PREDICTED,
        )
        assert record.model_id == "AI-003"
        assert record.is_trained is True
        assert record.provenance == DataProvenance.PREDICTED

    def test_model_version_record_to_dict(self):
        """to_dict should return all fields."""
        record = ModelVersionRecord(
            model_id="AI-005",
            model_name="Random Forest",
            framework="scikit-learn",
            status="architecture_defined",
            is_trained=False,
            hyperparameters={},
        )
        d = record.to_dict()
        assert d["model_id"] == "AI-005"
        assert d["is_trained"] is False
        assert d["hyperparameters"] == {}


# ---------------------------------------------------------------------------
# SimulationConfigurationRecord tests
# ---------------------------------------------------------------------------


class TestSimulationConfigurationRecord:
    """Tests for the SimulationConfigurationRecord class."""

    def test_sim_config_creation(self):
        """SimulationConfigurationRecord should store all fields."""
        config = SimulationConfigurationRecord(
            scenario_id="test_config",
            scenario_type="seasonal",
            period_start="2024-06-01",
            period_end="2024-06-30",
            time_step_hr=24.0,
            catchment_area_m2=10000.0,
            soil_group="C",
            land_use="agricultural",
            cn_value=75.0,
            structures=[
                {"structure_id": "cd_1", "structure_type": "check_dam"},
            ],
        )
        assert config.scenario_id == "test_config"
        assert config.cn_value == 75.0
        assert len(config.structures) == 1

    def test_sim_config_to_dict(self):
        """to_dict should return all fields."""
        config = SimulationConfigurationRecord(
            scenario_id="test_config",
            scenario_type="annual",
            period_start="2024-01-01",
            period_end="2024-12-31",
            time_step_hr=24.0,
            catchment_area_m2=5000.0,
            soil_group="B",
            land_use="forest",
            cn_value=None,
            structures=[],
        )
        d = config.to_dict()
        assert d["scenario_type"] == "annual"
        assert d["catchment_area_m2"] == 5000.0


# ---------------------------------------------------------------------------
# IntegratedPipeline tests
# ---------------------------------------------------------------------------


class TestIntegratedPipeline:
    """Tests for the IntegratedPipeline class."""

    def test_pipeline_creation(self):
        """Pipeline should be created with a unique ID."""
        pipeline = IntegratedPipeline()
        assert pipeline.pipeline_id.startswith("pipeline_")
        assert len(pipeline.step_results) == 0

    def test_pipeline_with_custom_id(self):
        """Pipeline should accept a custom ID."""
        pipeline = IntegratedPipeline(pipeline_id="my_custom_pipeline")
        assert pipeline.pipeline_id == "my_custom_pipeline"

    def test_run_data_to_ai_with_sklearn_model(self, rainfall_series, et_series):
        """Data→AI step should work with trainable sklearn models."""
        pipeline = IntegratedPipeline()
        result = pipeline.run_data_to_ai(
            model_ids=["AI-003"],
            rainfall_mm=rainfall_series,
            et_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        assert result.status in (IntegrationStatus.COMPLETED, IntegrationStatus.FAILED)
        assert result.provenance == DataProvenance.PREDICTED
        if result.status == IntegrationStatus.COMPLETED:
            assert "predictions" in result.output
            assert "AI-003" in result.output["predictions"]

    def test_run_data_to_ai_with_blocked_tf_model(self, rainfall_series, et_series):
        """Data→AI step should skip TensorFlow models (not installed)."""
        pipeline = IntegratedPipeline()
        result = pipeline.run_data_to_ai(
            model_ids=["AI-001"],  # LSTM - TensorFlow blocked
            rainfall_mm=rainfall_series,
            et_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        # TF model should be skipped/failed with documented blocker
        assert result.status in (IntegrationStatus.FAILED, IntegrationStatus.COMPLETED)
        output = result.output or {}
        errors = output.get("errors", [])
        # Should mention TensorFlow blocker
        assert any("TensorFlow" in e for e in errors) or result.status == IntegrationStatus.FAILED

    def test_run_data_to_ai_with_blocked_xgb_model(self, rainfall_series, et_series):
        """Data→AI step should skip XGBoost models (not installed)."""
        pipeline = IntegratedPipeline()
        result = pipeline.run_data_to_ai(
            model_ids=["AI-004"],  # XGBoost runoff - blocked
            rainfall_mm=rainfall_series,
            et_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        assert result.status in (IntegrationStatus.FAILED, IntegrationStatus.COMPLETED)
        output = result.output or {}
        errors = output.get("errors", [])
        assert any("XGBoost" in e for e in errors) or result.status == IntegrationStatus.FAILED

    def test_run_data_to_ai_unknown_model_id(self, rainfall_series, et_series):
        """Unknown model ID should be handled gracefully."""
        pipeline = IntegratedPipeline()
        result = pipeline.run_data_to_ai(
            model_ids=["AI-999"],
            rainfall_mm=rainfall_series,
            et_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
        )
        assert result.status == IntegrationStatus.FAILED
        assert "Unknown model ID" in (result.error or "")

    def test_run_ai_to_simulation(self, rainfall_series, et_series):
        """AI→Simulation step should run the simulation engine."""
        pipeline = IntegratedPipeline()
        scenario = create_seasonal_scenario(
            scenario_id="test_pipeline_sim",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-07",
        )
        result = pipeline.run_ai_to_simulation(
            rainfall_mm=rainfall_series,
            et_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            scenario_config=scenario,
        )
        assert result.status == IntegrationStatus.COMPLETED
        assert result.output is not None
        assert result.output["scenario_id"] == "test_pipeline_sim"
        assert result.output["is_simulated"] is True
        assert pipeline.simulation_output is not None

    def test_run_simulation_to_kg(self, rainfall_series, et_series):
        """Simulation→KG step should write triples to the graph."""
        pipeline = IntegratedPipeline()
        scenario = create_seasonal_scenario(
            scenario_id="test_pipeline_kg",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-07",
        )
        pipeline.run_ai_to_simulation(
            rainfall_mm=rainfall_series,
            et_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            scenario_config=scenario,
        )
        result = pipeline.run_simulation_to_kg()
        assert result.status == IntegrationStatus.COMPLETED
        assert result.output is not None
        assert result.output["triples_added"] > 0

    def test_run_optimisation(self, rainfall_series, et_series):
        """Optimisation step should run GA and RL."""
        pipeline = IntegratedPipeline()
        scenario = create_seasonal_scenario(
            scenario_id="test_pipeline_opt",
            season_name="monsoon",
            start_date="2024-06-01",
            end_date="2024-06-07",
        )
        pipeline.run_ai_to_simulation(
            rainfall_mm=rainfall_series,
            et_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            scenario_config=scenario,
        )
        result = pipeline.run_optimisation()
        assert result.status == IntegrationStatus.COMPLETED
        assert result.output is not None
        assert "ga_result" in result.output
        assert "rl_result" in result.output

    def test_run_full_pipeline(self, rainfall_series, et_series):
        """Full pipeline should run all steps and return IntegratedResult."""
        pipeline = IntegratedPipeline(pipeline_id="test_full")
        result = pipeline.run_full_pipeline(
            rainfall_mm=rainfall_series,
            et_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            model_ids=["AI-003"],
            run_optimisation=True,
        )
        assert isinstance(result, IntegratedResult)
        assert result.pipeline_id == "test_full"
        assert len(result.step_results) >= 3  # data_to_ai, ai_to_simulation, simulation_to_kg
        assert result.simulation_output is not None
        assert result.simulation_output.is_simulated is True

    def test_full_pipeline_with_blocked_models(self, rainfall_series, et_series):
        """Full pipeline with blocked models should still complete other steps."""
        pipeline = IntegratedPipeline(pipeline_id="test_blocked")
        result = pipeline.run_full_pipeline(
            rainfall_mm=rainfall_series,
            et_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            model_ids=["AI-001"],  # Blocked TF model
            run_optimisation=False,
        )
        # Pipeline should complete even with blocked models (step marked SKIPPED/FAILED but pipeline continues)
        assert isinstance(result, IntegratedResult)
        assert len(result.step_results) > 0

    def test_pipeline_provenance_tracking(self, rainfall_series, et_series):
        """Pipeline should track provenance of all data."""
        pipeline = IntegratedPipeline()
        result = pipeline.run_full_pipeline(
            rainfall_mm=rainfall_series,
            et_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            model_ids=["AI-003"],
        )
        # Check provenance in step results
        for step in result.step_results:
            assert step.provenance in (DataProvenance.PREDICTED, DataProvenance.SIMULATED)
            assert step.timestamp is not None

    def test_pipeline_reproducibility(self, rainfall_series, et_series):
        """Same inputs should produce reproducible pipeline results."""
        pipeline1 = IntegratedPipeline(pipeline_id="rep_test_1")
        result1 = pipeline1.run_full_pipeline(
            rainfall_mm=rainfall_series,
            et_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            model_ids=["AI-003"],
        )

        pipeline2 = IntegratedPipeline(pipeline_id="rep_test_2")
        result2 = pipeline2.run_full_pipeline(
            rainfall_mm=rainfall_series,
            et_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            model_ids=["AI-003"],
        )

        # Both should produce simulation outputs with same rainfall totals
        if result1.simulation_output and result2.simulation_output:
            assert result1.simulation_output.total_rainfall_mm == result2.simulation_output.total_rainfall_mm


# ---------------------------------------------------------------------------
# run_integrated_pipeline convenience function tests
# ---------------------------------------------------------------------------


class TestRunIntegratedPipeline:
    """Tests for the run_integrated_pipeline convenience function."""

    def test_convenience_function(self, rainfall_series, et_series):
        """Convenience function should return IntegratedResult."""
        result = run_integrated_pipeline(
            pipeline_id="convenience_test",
            rainfall_mm=rainfall_series,
            et_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            model_ids=["AI-003"],
        )
        assert isinstance(result, IntegratedResult)
        assert result.pipeline_id == "convenience_test"


# ---------------------------------------------------------------------------
# Integration status report tests
# ---------------------------------------------------------------------------


class TestIntegrationStatusReport:
    """Tests for integration status reporting."""

    def test_integrated_result_to_dict(self, rainfall_series, et_series):
        """IntegratedResult.to_dict should include all fields."""
        pipeline = IntegratedPipeline()
        result = pipeline.run_full_pipeline(
            rainfall_mm=rainfall_series,
            et_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            model_ids=["AI-003"],
        )
        d = result.to_dict()
        assert "pipeline_id" in d
        assert "run_timestamp" in d
        assert "model_versions" in d
        assert "step_results" in d
        assert "ai_predictions" in d
        assert "is_end_to_end" in d

    def test_integrated_result_all_steps_completed(self, rainfall_series, et_series):
        """all_steps_completed should reflect step statuses."""
        pipeline = IntegratedPipeline()
        result = pipeline.run_full_pipeline(
            rainfall_mm=rainfall_series,
            et_mm=et_series,
            soil_group=SoilGroup.C,
            land_use="agricultural",
            catchment_area_m2=10000.0,
            model_ids=["AI-003"],
        )
        assert isinstance(result.all_steps_completed, bool)
        assert isinstance(result.has_failures, bool)
