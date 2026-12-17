"""Tests for the reporting module (Prompt 23).

Covers:
- ReportGenerator: report generation with all sections
- ChartGenerator: rainfall, scenario comparison, water balance, structure performance, seasonal charts
- DataExporter: CSV, GeoJSON, GeoTIFF, RDF exports
- Report output serialization and provenance tracking

All tests use synthetic test fixtures — clearly labeled as such.
No performance results are presented as real-world model performance.
"""


import json
import os
import tempfile
from pathlib import Path
import numpy as np
import pytest
pytestmark = [pytest.mark.unit]
import rasterio
from rasterio.transform import from_bounds
from shapely.geometry import Point

from src.experiments.experiment_recorder import (
    ExperimentRecord,
    OptimisationResultRecord,
    ScenarioResultRecord,
)
from src.reporting import (
    ChartGenerator,
    DataExporter,
    ReportGenerator,
    create_rainfall_chart,
    create_scenario_comparison_chart,
    create_water_balance_chart,
    export_to_csv,
    export_to_geojson,
    export_to_geotiff,
    export_to_rdf,
    generate_report,
)
from src.simulation.water_balance import SoilGroup


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def tmp_output_dir():
    """Create a temporary output directory for reports and exports."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_scenario_result():
    """Sample ScenarioResultRecord."""
    return ScenarioResultRecord(
        scenario_id="scen_001",
        scenario_type="seasonal",
        period_start="2024-06-01",
        period_end="2024-06-30",
        total_rainfall_mm=100.0,
        total_runoff_mm=30.0,
        total_evapotranspiration_mm=20.0,
        total_infiltration_mm=40.0,
        total_recharge_m3=5.0,
        total_storage_m3=10.0,
        total_water_captured_m3=25.0,
        total_water_stored_m3=8.0,
        total_water_infiltrated_m3=35.0,
        total_water_losses_m3=5.0,
        water_available_mm=70.0,
        average_structure_utilisation=0.6,
        n_spill_events=2,
        is_simulated=True,
        data_source="synthetic_test_fixture",
    )


@pytest.fixture
def sample_optimisation_result():
    """Sample OptimisationResultRecord."""
    return OptimisationResultRecord(
        method="genetic_algorithm",
        problem_id="prob_001",
        best_solution={"n_check_dams": 2, "n_farm_ponds": 1},
        best_objective_value=150.0,
        all_objective_values={
            "total_recharge_m3": 150.0,
            "total_storage_m3": 40.0,
            "total_cost_inr": 100000.0,
        },
        constraint_violations=[],
        n_evaluations=100,
        converged=True,
        is_simulated=True,
        random_seed=42,
        data_source="synthetic_test_fixture",
    )


@pytest.fixture
def sample_experiment_record(sample_scenario_result, sample_optimisation_result):
    """Sample ExperimentRecord."""
    return ExperimentRecord(
        experiment_id="exp_001",
        experiment_name="Test Experiment",
        run_timestamp="2026-12-14T00:00:00Z",
        random_seed=42,
        software_versions={"python": "3.11.0"},
        data_source="synthetic_test_fixture",
        scenario_results=[sample_scenario_result],
        optimisation_results=[sample_optimisation_result],
        execution_status="completed",
        limitations=["Synthetic test data only"],
    )


@pytest.fixture
def sample_simulation_output():
    """Sample SimulationOutput."""
    from src.simulation.simulation_engine import SimulationOutput

    return SimulationOutput(
        scenario_id="scen_001",
        scenario_type="seasonal",
        period_start="2024-06-01",
        period_end="2024-06-30",
        total_rainfall_mm=100.0,
        total_runoff_mm=30.0,
        total_evapotranspiration_mm=20.0,
        total_infiltration_mm=40.0,
        total_evaporation_mm=10.0,
        total_transpiration_mm=10.0,
        total_percolation_mm=5.0,
        total_groundwater_recharge_m3=5.0,
        total_storage_m3=10.0,
        water_available_mm=70.0,
        water_balance_errors_mm=[0.001, -0.002],
        max_water_balance_error_mm=0.002,
        all_water_balanced=True,
        structure_results={},
        time_step_results=[],
        is_simulated=True,
    )


# ---------------------------------------------------------------------------
# ReportGenerator tests
# ---------------------------------------------------------------------------


class TestReportGenerator:
    """Tests for the ReportGenerator class."""

    def test_generator_creation(self, tmp_output_dir):
        """Generator should be created with output directory."""
        generator = ReportGenerator(output_dir=tmp_output_dir)
        assert generator.output_dir == tmp_output_dir
        assert tmp_output_dir.exists()

    def test_generate_report_basic(self, tmp_output_dir, sample_experiment_record):
        """Basic report generation should work."""
        generator = ReportGenerator(output_dir=tmp_output_dir)
        report = generator.generate_report(
            report_id="report_001",
            report_title="Test Report",
            experiment_record=sample_experiment_record,
        )

        assert report.report_id == "report_001"
        assert report.report_title == "Test Report"
        assert report.is_simulated is True
        assert report.data_source == "synthetic_test_fixture"
        assert len(report.sections) > 0
        assert len(report.sections) == 11  # All sections

    def test_report_section_titles(self, tmp_output_dir, sample_experiment_record):
        """Report should contain all required sections."""
        generator = ReportGenerator(output_dir=tmp_output_dir)
        report = generator.generate_report(
            report_id="report_001",
            report_title="Test Report",
            experiment_record=sample_experiment_record,
        )

        section_titles = [s.title for s in report.sections]
        expected_titles = [
            "Study Area Information",
            "Dataset Sources and Coverage",
            "Input Assumptions",
            "Simulation Configuration",
            "Water-Harvesting Structure Details",
            "AI Model Outputs",
            "Scenario Comparison",
            "Optimisation Results",
            "Key Water-Resource Indicators",
            "Limitations and Uncertainty",
            "Data Provenance",
        ]
        for title in expected_titles:
            assert title in section_titles

    def test_report_without_experiment_record(self, tmp_output_dir):
        """Report should work with minimal inputs."""
        generator = ReportGenerator(output_dir=tmp_output_dir)
        report = generator.generate_report(
            report_id="report_minimal",
            report_title="Minimal Report",
        )

        assert report.report_id == "report_minimal"
        assert report.report_title == "Minimal Report"
        assert report.is_simulated is True
        assert len(report.sections) > 0

    def test_report_to_dict(self, tmp_output_dir, sample_experiment_record):
        """ReportOutput.to_dict should return all fields."""
        generator = ReportGenerator(output_dir=tmp_output_dir)
        report = generator.generate_report(
            report_id="report_dict",
            report_title="Dict Test",
            experiment_record=sample_experiment_record,
        )

        d = report.to_dict()
        assert d["report_id"] == "report_dict"
        assert d["report_title"] == "Dict Test"
        assert d["is_simulated"] is True
        assert d["data_source"] == "synthetic_test_fixture"
        assert len(d["sections"]) == 11
        assert "exported_files" in d
        assert "limitations" in d

    def test_save_report(self, tmp_output_dir, sample_experiment_record):
        """save_report should write a JSON file."""
        generator = ReportGenerator(output_dir=tmp_output_dir)
        report = generator.generate_report(
            report_id="report_save",
            report_title="Save Test",
            experiment_record=sample_experiment_record,
        )

        report_path = generator.save_report(report)
        assert report_path.exists()
        assert report_path.suffix == ".json"

        # Verify the saved JSON is valid
        saved = json.loads(report_path.read_text())
        assert saved["report_id"] == "report_save"
        assert saved["is_simulated"] is True


class TestReportGeneratorSections:
    """Tests for individual section builders."""

    def test_study_area_section(self, tmp_output_dir):
        """Study area section should contain study area info."""
        generator = ReportGenerator(output_dir=tmp_output_dir)
        study_area_info = {
            "name": "Test Watershed",
            "location": "Test Location",
            "area_km2": 150.0,
            "coordinates": [77.25, 22.25],
        }
        section = generator._build_study_area_section(study_area_info)

        assert section.title == "Study Area Information"
        assert section.content["name"] == "Test Watershed"
        assert section.content["area_km2"] == 150.0
        assert section.content["is_simulated"] is True

    def test_dataset_sources_section(self, tmp_output_dir):
        """Dataset sources section should contain source info."""
        generator = ReportGenerator(output_dir=tmp_output_dir)
        section = generator._build_dataset_sources_section(None)

        assert section.title == "Dataset Sources and Coverage"
        assert "sources" in section.content
        assert section.content["is_simulated"] is True
        assert "rainfall" in section.content["sources"]

    def test_input_assumptions_section(self, tmp_output_dir):
        """Input assumptions section should contain assumption info."""
        generator = ReportGenerator(output_dir=tmp_output_dir)
        section = generator._build_input_assumptions_section(None)

        assert section.title == "Input Assumptions"
        assert "assumptions" in section.content
        assert section.content["is_simulated"] is True

    def test_simulation_config_section(self, tmp_output_dir, sample_simulation_output):
        """Simulation config section should contain simulation info."""
        generator = ReportGenerator(output_dir=tmp_output_dir)
        section = generator._build_simulation_config_section(
            sample_simulation_output, None
        )

        assert section.title == "Simulation Configuration"
        assert section.content["configuration"]["scenario_id"] == "scen_001"
        assert section.content["is_simulated"] is True

    def test_structure_details_section(self, tmp_output_dir):
        """Structure details section should contain structure info."""
        generator = ReportGenerator(output_dir=tmp_output_dir)
        structure_details = {
            "structures": [
                {
                    "structure_id": "CD001",
                    "structure_type": "check_dam",
                    "storage_capacity_m3": 3000.0,
                }
            ]
        }
        section = generator._build_structure_details_section(
            structure_details, None
        )

        assert section.title == "Water-Harvesting Structure Details"
        assert len(section.content["structures"]) == 1
        assert section.content["structures"][0]["structure_id"] == "CD001"

    def test_limitations_section(self, tmp_output_dir):
        """Limitations section should contain limitation info."""
        generator = ReportGenerator(output_dir=tmp_output_dir)
        section = generator._build_limitations_section(
            ["Custom limitation"], None
        )

        assert section.title == "Limitations and Uncertainty"
        assert len(section.content["limitations"]) > 0
        assert "Custom limitation" in section.content["limitations"]

    def test_data_provenance_section(self, tmp_output_dir):
        """Data provenance section should contain provenance info."""
        generator = ReportGenerator(output_dir=tmp_output_dir)
        section = generator._build_data_provenance_section(None)

        assert section.title == "Data Provenance"
        assert section.content["data_source"] == "synthetic_test_fixture"
        assert section.content["is_simulated"] is True


# ---------------------------------------------------------------------------
# ChartGenerator tests
# ---------------------------------------------------------------------------


class TestChartGenerator:
    """Tests for the ChartGenerator class."""

    def test_generator_creation(self, tmp_output_dir):
        """Generator should be created with output directory."""
        generator = ChartGenerator(output_dir=tmp_output_dir)
        assert generator.output_dir == tmp_output_dir
        assert tmp_output_dir.exists()

    def test_rainfall_chart(self, tmp_output_dir):
        """Rainfall time series chart should be created."""
        generator = ChartGenerator(output_dir=tmp_output_dir)
        rainfall = [10.0, 20.0, 15.0, 5.0, 25.0]
        et = [2.0, 3.0, 2.0, 1.0, 5.0]

        out_path = generator.plot_rainfall_time_series(
            rainfall, et, filename="test_rainfall.png"
        )

        assert out_path.exists()
        assert out_path.suffix == ".png"

    def test_scenario_comparison_chart(self, tmp_output_dir):
        """Scenario comparison chart should be created."""
        generator = ChartGenerator(output_dir=tmp_output_dir)
        names = ["Baseline", "Check Dam", "Farm Pond"]
        recharge = [5.0, 15.0, 12.0]
        storage = [10.0, 25.0, 20.0]

        out_path = generator.plot_scenario_comparison(
            names, recharge, storage, filename="test_comparison.png"
        )

        assert out_path.exists()
        assert out_path.suffix == ".png"

    def test_water_balance_pie_chart(self, tmp_output_dir):
        """Water balance pie chart should be created."""
        generator = ChartGenerator(output_dir=tmp_output_dir)

        out_path = generator.plot_water_balance_pie(
            rainfall_mm=100.0,
            runoff_mm=30.0,
            infiltration_mm=40.0,
            et_mm=20.0,
            storage_change_mm=10.0,
            filename="test_water_balance.png",
        )

        assert out_path.exists()
        assert out_path.suffix == ".png"

    def test_structure_performance_chart(self, tmp_output_dir):
        """Structure performance chart should be created."""
        generator = ChartGenerator(output_dir=tmp_output_dir)
        structure_ids = ["CD001", "FP001"]
        capture = [25.0, 20.0]
        recharge = [15.0, 10.0]

        out_path = generator.plot_structure_performance(
            structure_ids, capture, recharge, filename="test_structures.png"
        )

        assert out_path.exists()
        assert out_path.suffix == ".png"

    def test_seasonal_chart(self, tmp_output_dir):
        """Seasonal chart should be created."""
        generator = ChartGenerator(output_dir=tmp_output_dir)
        seasons = ["Monsoon", "Post-Monsoon", "Winter", "Summer"]
        rainfall = [200.0, 50.0, 10.0, 30.0]
        runoff = [60.0, 15.0, 2.0, 5.0]
        recharge = [10.0, 5.0, 1.0, 3.0]

        out_path = generator.plot_seasonal_results(
            seasons, rainfall, runoff, recharge, filename="test_seasonal.png"
        )

        assert out_path.exists()
        assert out_path.suffix == ".png"


# ---------------------------------------------------------------------------
# DataExporter tests
# ---------------------------------------------------------------------------


class TestDataExporter:
    """Tests for the DataExporter class."""

    def test_exporter_creation(self, tmp_output_dir):
        """Exporter should be created with output directory."""
        exporter = DataExporter(output_dir=tmp_output_dir)
        assert exporter.output_dir == tmp_output_dir
        assert tmp_output_dir.exists()

    def test_export_csv(self, tmp_output_dir):
        """CSV export should work."""
        exporter = DataExporter(output_dir=tmp_output_dir)
        data = [
            {"scenario_id": "scen_001", "total_rainfall_mm": 100.0},
            {"scenario_id": "scen_002", "total_rainfall_mm": 150.0},
        ]

        out_path = exporter.export_csv(data, "test.csv")

        assert out_path.exists()
        assert out_path.suffix == ".csv"

        # Verify CSV content
        content = out_path.read_text()
        assert "scenario_id" in content
        assert "total_rainfall_mm" in content
        assert "scen_001" in content
        assert "scen_002" in content

    def test_export_csv_empty(self, tmp_output_dir):
        """CSV export with empty data should work."""
        exporter = DataExporter(output_dir=tmp_output_dir)
        out_path = exporter.export_csv([], "empty.csv")

        assert out_path.exists()

    def test_export_geojson(self, tmp_output_dir):
        """GeoJSON export should work."""
        exporter = DataExporter(output_dir=tmp_output_dir)
        features = [
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [77.25, 22.25],
                },
                "properties": {"name": "Structure 1"},
            }
        ]

        out_path = exporter.export_geojson(features, "test.geojson")

        assert out_path.exists()
        assert out_path.suffix == ".geojson"

        # Verify GeoJSON content
        content = json.loads(out_path.read_text())
        assert content["type"] == "FeatureCollection"
        assert len(content["features"]) == 1
        assert content["features"][0]["properties"]["name"] == "Structure 1"

    def test_export_geotiff(self, tmp_output_dir):
        """GeoTIFF export should work."""
        exporter = DataExporter(output_dir=tmp_output_dir)
        data = np.random.uniform(0, 100, size=(10, 10)).astype("float32")
        transform = from_bounds(77.0, 22.0, 77.5, 22.5, 10, 10)

        out_path = exporter.export_geotiff(
            data,
            transform,
            "EPSG:4326",
            "test.tif",
            units="mm",
        )

        assert out_path.exists()
        assert out_path.suffix == ".tif"

        # Verify GeoTIFF can be read back
        with rasterio.open(out_path) as dst:
            assert dst.crs is not None
            assert dst.count == 1

    def test_export_rdf(self, tmp_output_dir):
        """RDF export should work."""
        exporter = DataExporter(output_dir=tmp_output_dir)
        triples = [
            (
                "http://example.org/Result_001",
                "http://dryland-water-harvesting.org/ontology#totalRainfallMM",
                "100.0",
            ),
            (
                "http://example.org/Result_001",
                "http://dryland-water-harvesting.org/ontology#totalRunoffMM",
                "30.0",
            ),
        ]

        out_path = exporter.export_rdf(triples, "test.ttl")

        assert out_path.exists()
        assert out_path.suffix == ".ttl"

        # Verify RDF content
        content = out_path.read_text()
        assert "http://example.org/Result_001" in content

    def test_export_simulation_as_rdf(self, tmp_output_dir):
        """Export simulation as RDF should work."""
        exporter = DataExporter(output_dir=tmp_output_dir)

        out_path = exporter.export_simulation_as_rdf(
            scenario_id="scen_001",
            total_rainfall_mm=100.0,
            total_runoff_mm=30.0,
            total_recharge_m3=5.0,
            total_storage_m3=10.0,
            water_available_mm=70.0,
        )

        assert out_path.exists()
        assert out_path.suffix == ".ttl"

    def test_list_exports(self, tmp_output_dir):
        """list_exports should return exported file names."""
        exporter = DataExporter(output_dir=tmp_output_dir)
        assert exporter.list_exports() == []

        # Create a dummy file
        (tmp_output_dir / "test.csv").touch()
        assert "test.csv" in exporter.list_exports()


# ---------------------------------------------------------------------------
# Convenience function tests
# ---------------------------------------------------------------------------


class TestConvenienceFunctions:
    """Tests for convenience functions."""

    def test_generate_report(self, tmp_output_dir, sample_experiment_record):
        """generate_report convenience function should work."""
        report = generate_report(
            report_id="conv_test",
            report_title="Convenience Test",
            experiment_record=sample_experiment_record,
            output_dir=tmp_output_dir,
        )

        assert report.report_id == "conv_test"
        assert report.report_title == "Convenience Test"
        assert report.is_simulated is True

    def test_create_rainfall_chart(self, tmp_output_dir):
        """create_rainfall_chart convenience function should work."""
        out_path = create_rainfall_chart(
            [10.0, 20.0, 15.0],
            [2.0, 3.0, 2.0],
            output_dir=tmp_output_dir,
        )

        assert out_path.exists()
        assert out_path.suffix == ".png"

    def test_create_scenario_comparison_chart(self, tmp_output_dir):
        """create_scenario_comparison_chart convenience function should work."""
        out_path = create_scenario_comparison_chart(
            ["S1", "S2"],
            [10.0, 20.0],
            output_dir=tmp_output_dir,
        )

        assert out_path.exists()
        assert out_path.suffix == ".png"

    def test_create_water_balance_chart(self, tmp_output_dir):
        """create_water_balance_chart convenience function should work."""
        out_path = create_water_balance_chart(
            100.0, 30.0, 40.0, 20.0, 10.0,
            output_dir=tmp_output_dir,
        )

        assert out_path.exists()
        assert out_path.suffix == ".png"

