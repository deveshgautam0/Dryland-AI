#!/usr/bin/env python3
"""
Tests for the experiment runner module (Prompt 20).

Covers:
- ExperimentConfig creation and validation
- ExperimentDataConfig, ExperimentScenarioConfig, ExperimentStructureConfig
- ExperimentOptimisationConfig
- ExperimentRecorder (JSON and CSV output)
- ExperimentRunner (baseline, intervention, rainfall variation, annual scenarios)
- YAML config loading
- Comparison reports
- Optimisation experiment results
- Provenance tracking (all results marked as synthetic_test_fixture)

All tests use synthetic test fixtures — clearly labeled as such.
No performance results are presented as real-world model performance.
"""


import json
import os
import tempfile
from dataclasses import asdict
from pathlib import Path

import pytest
pytestmark = [pytest.mark.integration]
import yaml

from src.experiments import (
    ExperimentRunner,
    ExperimentConfig,
    ExperimentDataConfig,
    ExperimentScenarioConfig,
    ExperimentStructureConfig,
    ExperimentOptimisationConfig,
    ExperimentRecorder,
    ExperimentRecord,
    ScenarioResultRecord,
    OptimisationResultRecord,
    load_config_from_yaml,
    run_experiment_from_config,
    create_baseline_experiment_config,
    create_intervention_experiment_config,
    create_rainfall_variation_experiment_config,
    create_annual_experiment_config,
)
from src.simulation.water_balance import SoilGroup


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def tmp_output_dir():
    """Create a temporary output directory for experiment results."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_data_config():
    """Sample ExperimentDataConfig for testing."""
    return ExperimentDataConfig(
        rainfall_mm_per_step=[10.0, 20.0, 15.0, 5.0, 25.0, 8.0, 12.0],
        et_mm_per_step=[2.0, 3.0, 2.0, 1.0, 5.0, 1.5, 2.5],
        soil_group="C",
        land_use="agricultural",
        catchment_area_m2=10000.0,
        time_step_hr=24.0,
    )


@pytest.fixture
def sample_scenario_config():
    """Sample ExperimentScenarioConfig for testing."""
    return ExperimentScenarioConfig(
        scenario_id="test_scenario_001",
        scenario_type="seasonal",
        start_date="2024-06-01",
        end_date="2024-06-07",
        time_step_hr=24.0,
        rainfall_variation_factor=1.0,
        structures=[
            ExperimentStructureConfig(
                structure_type="check_dam",
                structure_id="cd_001",
                parameters={
                    "catchment_area_m2": 2500.0,
                    "dam_height_m": 2.0,
                    "trap_efficiency": 0.6,
                },
            ),
            ExperimentStructureConfig(
                structure_type="farm_pond",
                structure_id="fp_001",
                parameters={
                    "surface_area_m2": 500.0,
                    "average_depth_m": 3.0,
                    "fill_factor": 0.75,
                },
            ),
        ],
    )


@pytest.fixture
def sample_experiment_config(sample_data_config, sample_scenario_config):
    """Sample ExperimentConfig for testing."""
    return ExperimentConfig(
        experiment_id="test_exp_001",
        experiment_name="Test Experiment",
        description="Test experiment config",
        created_at="2026-12-14T00:00:00Z",
        data=sample_data_config,
        scenarios=[sample_scenario_config],
        optimisation=ExperimentOptimisationConfig(
            run_ga=True,
            run_rl=True,
            ga_population_size=10,
            ga_generations=5,
            rl_n_episodes=5,
            budget_inr=100000.0,
        ),
        random_seed=42,
        software_versions={},
    )


# ---------------------------------------------------------------------------
# ExperimentConfig dataclass tests
# ---------------------------------------------------------------------------


class TestExperimentConfig:
    """Tests for the ExperimentConfig dataclass."""

    def test_experiment_config_creation(self, sample_experiment_config):
        """ExperimentConfig should store all fields."""
        assert sample_experiment_config.experiment_id == "test_exp_001"
        assert sample_experiment_config.experiment_name == "Test Experiment"
        assert sample_experiment_config.random_seed == 42
        assert len(sample_experiment_config.scenarios) == 1
        assert sample_experiment_config.data.is_synthetic is True

    def test_experiment_config_to_dict(self, sample_experiment_config):
        """to_dict should return all fields as a dictionary."""
        d = asdict(sample_experiment_config)
        assert d["experiment_id"] == "test_exp_001"
        assert d["data"]["is_synthetic"] is True
        assert len(d["scenarios"]) == 1


# ---------------------------------------------------------------------------
# ExperimentDataConfig tests
# ---------------------------------------------------------------------------


class TestExperimentDataConfig:
    """Tests for ExperimentDataConfig."""

    def test_data_config_defaults(self):
        """Defaults should use synthetic test fixture."""
        config = ExperimentDataConfig()
        assert config.data_source == "synthetic_test_fixture"
        assert config.is_synthetic is True
        assert config.soil_group == "C"
        assert config.land_use == "agricultural"
        assert config.catchment_area_m2 == 10000.0


# ---------------------------------------------------------------------------
# ExperimentStructureConfig tests
# ---------------------------------------------------------------------------


class TestExperimentStructureConfig:
    """Tests for ExperimentStructureConfig."""

    def test_structure_config_creation(self):
        """Structure config should store type, ID, and parameters."""
        config = ExperimentStructureConfig(
            structure_type="check_dam",
            structure_id="cd_001",
            parameters={"dam_height_m": 2.0, "trap_efficiency": 0.6},
        )
        assert config.structure_type == "check_dam"
        assert config.structure_id == "cd_001"
        assert config.parameters["dam_height_m"] == 2.0


# ---------------------------------------------------------------------------
# ScenarioResultRecord tests
# ---------------------------------------------------------------------------


class TestScenarioResultRecord:
    """Tests for ScenarioResultRecord."""

    def test_scenario_result_record_creation(self):
        """Record should store all fields."""
        record = ScenarioResultRecord(
            scenario_id="scen_001",
            scenario_type="seasonal",
            period_start="2024-06-01",
            period_end="2024-06-10",
            total_rainfall_mm=50.0,
            total_runoff_mm=10.0,
            total_evapotranspiration_mm=5.0,
            total_infiltration_mm=20.0,
            total_recharge_m3=5.0,
            total_storage_m3=10.0,
            total_water_captured_m3=10.0,
            total_water_stored_m3=10.0,
            total_water_infiltrated_m3=20.0,
            total_water_losses_m3=2.0,
            water_available_mm=40.0,
            average_structure_utilisation=0.5,
            n_spill_events=1,
        )
        assert record.scenario_id == "scen_001"
        assert record.is_simulated is True
        assert record.data_source == "synthetic_test_fixture"

    def test_scenario_result_to_dict(self):
        """to_dict should include all fields."""
        record = ScenarioResultRecord(
            scenario_id="scen_001",
            scenario_type="seasonal",
            period_start="2024-06-01",
            period_end="2024-06-10",
            total_rainfall_mm=50.0,
            total_runoff_mm=10.0,
            total_evapotranspiration_mm=5.0,
            total_infiltration_mm=20.0,
            total_recharge_m3=5.0,
            total_storage_m3=10.0,
            total_water_captured_m3=10.0,
            total_water_stored_m3=10.0,
            total_water_infiltrated_m3=20.0,
            total_water_losses_m3=2.0,
            water_available_mm=40.0,
            average_structure_utilisation=0.5,
            n_spill_events=1,
        )
        d = record.to_dict()
        assert d["scenario_id"] == "scen_001"
        assert d["is_simulated"] is True
        assert d["data_source"] == "synthetic_test_fixture"


# ---------------------------------------------------------------------------
# OptimisationResultRecord tests
# ---------------------------------------------------------------------------


class TestOptimisationResultRecord:
    """Tests for OptimisationResultRecord."""

    def test_optimisation_result_record_creation(self):
        """Record should store all fields."""
        record = OptimisationResultRecord(
            method="genetic_algorithm",
            problem_id="prob_001",
            best_solution={"n_check_dams": 2, "n_farm_ponds": 1},
            best_objective_value=100.0,
            all_objective_values={"total_recharge_m3": 100.0},
            constraint_violations=[],
            n_evaluations=150,
            converged=True,
        )
        assert record.method == "genetic_algorithm"
        assert record.is_simulated is True


# ---------------------------------------------------------------------------
# ExperimentRecorder tests
# ---------------------------------------------------------------------------


class TestExperimentRecorder:
    """Tests for the ExperimentRecorder class."""

    def test_recorder_creation(self, tmp_output_dir):
        """Recorder should be created with output directory."""
        recorder = ExperimentRecorder(tmp_output_dir)
        assert recorder.output_dir == tmp_output_dir
        assert tmp_output_dir.exists()

    def test_save_experiment_record(self, tmp_output_dir):
        """save_experiment_record should write JSON and CSV files."""
        recorder = ExperimentRecorder(tmp_output_dir)
        record = ExperimentRecord(
            experiment_id="test_rec_001",
            experiment_name="Test Record",
            run_timestamp="2026-12-14T00:00:00Z",
            random_seed=42,
            software_versions={"python": "3.11.0"},
            data_source="synthetic_test_fixture",
            scenario_results=[
                ScenarioResultRecord(
                    scenario_id="scen_001",
                    scenario_type="seasonal",
                    period_start="2024-06-01",
                    period_end="2024-06-10",
                    total_rainfall_mm=50.0,
                    total_runoff_mm=10.0,
                    total_evapotranspiration_mm=5.0,
                    total_infiltration_mm=20.0,
                    total_recharge_m3=5.0,
                    total_storage_m3=10.0,
                    total_water_captured_m3=10.0,
                    total_water_stored_m3=10.0,
                    total_water_infiltrated_m3=20.0,
                    total_water_losses_m3=2.0,
                    water_available_mm=40.0,
                    average_structure_utilisation=0.5,
                    n_spill_events=1,
                ),
            ],
            optimisation_results=[
                OptimisationResultRecord(
                    method="genetic_algorithm",
                    problem_id="prob_001",
                    best_solution={"n_check_dams": 2},
                    best_objective_value=100.0,
                    all_objective_values={"total_recharge_m3": 100.0},
                    constraint_violations=[],
                    n_evaluations=150,
                    converged=True,
                ),
            ],
            execution_status="completed",
            limitations=["Synthetic data only"],
        )

        saved = recorder.save_experiment_record(record)

        # Check JSON file exists and is valid
        assert saved["json"].exists()
        json_content = json.loads(saved["json"].read_text())
        assert json_content["experiment_id"] == "test_rec_001"
        assert json_content["data_source"] == "synthetic_test_fixture"
        assert len(json_content["scenario_results"]) == 1
        assert len(json_content["optimisation_results"]) == 1

        # Check CSV file exists
        assert saved["csv"].exists()
        csv_content = saved["csv"].read_text()
        assert "scenario_id" in csv_content
        assert "scen_001" in csv_content

    def test_save_comparison_report(self, tmp_output_dir):
        """save_comparison_report should write a comparison JSON."""
        recorder = ExperimentRecorder(tmp_output_dir)
        baseline = ScenarioResultRecord(
            scenario_id="baseline_001",
            scenario_type="seasonal",
            period_start="2024-06-01",
            period_end="2024-06-10",
            total_rainfall_mm=50.0,
            total_runoff_mm=10.0,
            total_evapotranspiration_mm=5.0,
            total_infiltration_mm=20.0,
            total_recharge_m3=5.0,
            total_storage_m3=10.0,
            total_water_captured_m3=10.0,
            total_water_stored_m3=10.0,
            total_water_infiltrated_m3=20.0,
            total_water_losses_m3=2.0,
            water_available_mm=40.0,
            average_structure_utilisation=0.1,
            n_spill_events=0,
        )
        intervention = ScenarioResultRecord(
            scenario_id="intervention_001",
            scenario_type="seasonal",
            period_start="2024-06-01",
            period_end="2024-06-10",
            total_rainfall_mm=50.0,
            total_runoff_mm=10.0,
            total_evapotranspiration_mm=5.0,
            total_infiltration_mm=20.0,
            total_recharge_m3=15.0,
            total_storage_m3=25.0,
            total_water_captured_m3=25.0,
            total_water_stored_m3=25.0,
            total_water_infiltrated_m3=20.0,
            total_water_losses_m3=2.0,
            water_available_mm=40.0,
            average_structure_utilisation=0.5,
            n_spill_events=1,
        )

        report_path = recorder.save_comparison_report(
            "test_comp_001", baseline, [intervention]
        )
        assert report_path.exists()
        report = json.loads(report_path.read_text())
        assert report["experiment_id"] == "test_comp_001"
        assert report["baseline"]["scenario_id"] == "baseline_001"
        assert len(report["interventions"]) == 1
        assert len(report["comparisons"]) == 1
        # Improvement should be positive (15 vs 5 = 200% improvement)
        assert report["comparisons"][0]["recharge_improvement_m3"] == 10.0

    def test_save_optimisation_report(self, tmp_output_dir):
        """save_optimisation_report should write optimisation JSON."""
        recorder = ExperimentRecorder(tmp_output_dir)
        results = [
            OptimisationResultRecord(
                method="genetic_algorithm",
                problem_id="prob_001",
                best_solution={"n_check_dams": 2},
                best_objective_value=100.0,
                all_objective_values={"total_recharge_m3": 100.0},
                constraint_violations=[],
                n_evaluations=150,
                converged=True,
            ),
        ]

        report_path = recorder.save_optimisation_report("test_opt_001", results)
        assert report_path.exists()
        report = json.loads(report_path.read_text())
        assert report["experiment_id"] == "test_opt_001"
        assert len(report["results"]) == 1
        assert report["results"][0]["method"] == "genetic_algorithm"

    def test_list_saved_experiments(self, tmp_output_dir):
        """list_saved_experiments should return experiment IDs."""
        recorder = ExperimentRecorder(tmp_output_dir)
        # Initially empty
        assert recorder.list_saved_experiments() == []

        # Save a record
        record = ExperimentRecord(
            experiment_id="test_list_001",
            experiment_name="Test",
            run_timestamp="2026-12-14T00:00:00Z",
            random_seed=42,
            software_versions={},
        )
        recorder.save_experiment_record(record)
        assert "test_list_001" in recorder.list_saved_experiments()


# ---------------------------------------------------------------------------
# Pre-defined config factory tests
# ---------------------------------------------------------------------------


class TestPredefinedConfigs:
    """Tests for pre-defined experiment configuration factories."""

    def test_create_baseline_experiment_config(self):
        """Baseline config should have no structures."""
        config = create_baseline_experiment_config()
        assert config.experiment_id == "exp_baseline_001"
        assert len(config.scenarios) == 1
        assert len(config.scenarios[0].structures) == 0  # No structures
        assert config.data.is_synthetic is True

    def test_create_intervention_experiment_config(self):
        """Intervention config should have all four structure types."""
        config = create_intervention_experiment_config()
        assert config.experiment_id == "exp_intervention_001"
        assert len(config.scenarios[0].structures) == 4
        assert config.optimisation.run_ga is True
        assert config.optimisation.run_rl is True

    def test_create_rainfall_variation_experiment_config(self):
        """Rainfall variation config should have 3 scenarios."""
        config = create_rainfall_variation_experiment_config()
        assert config.experiment_id == "exp_rainfall_var_001"
        assert len(config.scenarios) == 3
        # Check variation factors
        factors = sorted(
            s.rainfall_variation_factor for s in config.scenarios
        )
        assert factors == [0.5, 1.0, 1.5]

    def test_create_annual_experiment_config(self):
        """Annual config should have one annual scenario."""
        config = create_annual_experiment_config()
        assert config.experiment_id == "exp_annual_001"
        assert len(config.scenarios) == 1
        assert config.scenarios[0].scenario_type == "annual"


# ---------------------------------------------------------------------------
# YAML config loading tests
# ---------------------------------------------------------------------------


class TestYamlConfigLoading:
    """Tests for YAML config loading."""

    def test_load_baseline_yaml(self, tmp_output_dir):
        """Loading baseline YAML should produce valid config."""
        yaml_path = Path(
            "configs/experiments/exp_baseline_001.yaml"
        )
        assert yaml_path.exists()
        config = load_config_from_yaml(yaml_path)
        assert config.experiment_id == "exp_baseline_001"
        assert len(config.scenarios[0].structures) == 0
        assert config.data.is_synthetic is True

    def test_load_intervention_yaml(self, tmp_output_dir):
        """Loading intervention YAML should produce valid config."""
        yaml_path = Path(
            "configs/experiments/exp_intervention_001.yaml"
        )
        config = load_config_from_yaml(yaml_path)
        assert config.experiment_id == "exp_intervention_001"
        assert len(config.scenarios[0].structures) == 4
        assert config.optimisation.run_ga is True
        assert config.optimisation.run_rl is True

    def test_load_rainfall_variation_yaml(self, tmp_output_dir):
        """Loading rainfall variation YAML should produce valid config."""
        yaml_path = Path(
            "configs/experiments/exp_rainfall_var_001.yaml"
        )
        config = load_config_from_yaml(yaml_path)
        assert config.experiment_id == "exp_rainfall_var_001"
        assert len(config.scenarios) == 3

    def test_load_annual_yaml(self, tmp_output_dir):
        """Loading annual YAML should produce valid config."""
        yaml_path = Path("configs/experiments/exp_annual_001.yaml")
        config = load_config_from_yaml(yaml_path)
        assert config.experiment_id == "exp_annual_001"
        assert config.scenarios[0].scenario_type == "annual"

    def test_load_nonexistent_yaml_raises(self):
        """Loading nonexistent YAML should raise FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            load_config_from_yaml("configs/experiments/nonexistent.yaml")


# ---------------------------------------------------------------------------
# ExperimentRunner integration tests
# ---------------------------------------------------------------------------


class TestExperimentRunner:
    """Tests for the ExperimentRunner class."""

    def test_runner_creation(self, tmp_output_dir):
        """Runner should be created with output directory."""
        runner = ExperimentRunner(output_dir=tmp_output_dir)
        assert runner.output_dir == tmp_output_dir
        assert runner.recorder.output_dir == tmp_output_dir

    def test_run_baseline_experiment(self, tmp_output_dir):
        """Running baseline experiment should produce results."""
        config = create_baseline_experiment_config()
        runner = ExperimentRunner(output_dir=tmp_output_dir)
        record = runner.run_experiment(config)

        assert record.experiment_id == "exp_baseline_001"
        assert record.execution_status == "completed"
        assert len(record.scenario_results) == 1
        assert record.scenario_results[0].is_simulated is True
        assert record.scenario_results[0].data_source == "synthetic_test_fixture"

    def test_run_intervention_experiment(self, tmp_output_dir):
        """Running intervention experiment should produce results."""
        config = create_intervention_experiment_config()
        runner = ExperimentRunner(output_dir=tmp_output_dir)
        record = runner.run_experiment(config)

        assert record.experiment_id == "exp_intervention_001"
        assert record.execution_status == "completed"
        assert len(record.scenario_results) == 1
        assert record.scenario_results[0].is_simulated is True
        # Should have optimisation results
        assert len(record.optimisation_results) == 2  # GA + RL

    def test_run_rainfall_variation_experiment(self, tmp_output_dir):
        """Running rainfall variation experiment should produce 3 results."""
        config = create_rainfall_variation_experiment_config()
        runner = ExperimentRunner(output_dir=tmp_output_dir)
        record = runner.run_experiment(config)

        assert record.experiment_id == "exp_rainfall_var_001"
        assert len(record.scenario_results) == 3

    def test_run_annual_experiment(self, tmp_output_dir):
        """Running annual experiment should produce 1 result."""
        config = create_annual_experiment_config()
        runner = ExperimentRunner(output_dir=tmp_output_dir)
        record = runner.run_experiment(config)

        assert record.experiment_id == "exp_annual_001"
        assert len(record.scenario_results) == 1
        assert record.scenario_results[0].scenario_type == "annual"

    def test_run_experiment_saves_files(self, tmp_output_dir):
        """Running experiment should save JSON and CSV files."""
        config = create_baseline_experiment_config()
        runner = ExperimentRunner(output_dir=tmp_output_dir)
        record = runner.run_experiment(config)

        # Check JSON file exists
        json_path = tmp_output_dir / f"{record.experiment_id}.json"
        assert json_path.exists()
        csv_path = tmp_output_dir / f"{record.experiment_id}_scenarios.csv"
        assert csv_path.exists()

    def test_run_experiment_from_config_convenience(
        self, tmp_output_dir, sample_experiment_config
    ):
        """run_experiment_from_config should work."""
        record = run_experiment_from_config(
            sample_experiment_config, output_dir=tmp_output_dir
        )
        assert record.experiment_id == "test_exp_001"
        assert record.execution_status == "completed"

    def test_results_are_simulated_not_observed(self, tmp_output_dir):
        """All experiment results should be marked as simulated."""
        config = create_intervention_experiment_config()
        runner = ExperimentRunner(output_dir=tmp_output_dir)
        record = runner.run_experiment(config)

        for scenario_result in record.scenario_results:
            assert scenario_result.is_simulated is True
            assert scenario_result.data_source == "synthetic_test_fixture"
        for opt_result in record.optimisation_results:
            assert opt_result.is_simulated is True
            assert opt_result.data_source == "synthetic_test_fixture"

    def test_limitations_recorded(self, tmp_output_dir):
        """Experiment record should document limitations."""
        config = create_baseline_experiment_config()
        runner = ExperimentRunner(output_dir=tmp_output_dir)
        record = runner.run_experiment(config)

        assert len(record.limitations) > 0
        assert any("synthetic" in l.lower() for l in record.limitations)


# ---------------------------------------------------------------------------
# Reproducibility tests
# ---------------------------------------------------------------------------


class TestReproducibility:
    """Tests for experiment reproducibility."""

    def test_same_config_produces_same_results(self, tmp_output_dir):
        """Running same config twice should produce same results."""
        config1 = create_baseline_experiment_config()
        config2 = create_baseline_experiment_config()

        runner1 = ExperimentRunner(output_dir=tmp_output_dir / "run1")
        runner2 = ExperimentRunner(output_dir=tmp_output_dir / "run2")

        record1 = runner1.run_experiment(config1)
        record2 = runner2.run_experiment(config2)

        # Same rainfall totals
        assert (
            record1.scenario_results[0].total_rainfall_mm
            == record2.scenario_results[0].total_rainfall_mm
        )
        # Same runoff
        assert (
            record1.scenario_results[0].total_runoff_mm
            == record2.scenario_results[0].total_runoff_mm
        )
        # Same recharge
        assert (
            record1.scenario_results[0].total_recharge_m3
            == record2.scenario_results[0].total_recharge_m3
        )
