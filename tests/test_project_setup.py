"""Tests for the Dryland Water Harvesting project setup.

Verifies:
- Configuration loading (settings, data_sources, model_config)
- Directory creation and separation
- Logging setup
- Dataset metadata validation
- Path handling
"""


from __future__ import annotations

import json
import logging
import tempfile
from pathlib import Path

import pytest
pytestmark = [pytest.mark.unit]
import yaml

from src.utils.config_loader import (
    ConfigLoader,
    DataSource,
    DataSourcesConfig,
    ModelConfig,
    ProjectConfig,
    load_yaml,
)
from src.utils.logging_config import get_logger, load_logging_config, setup_logging
from src.utils.metadata import DatasetMetadata, DatasetMetadataRegistry, utc_now_iso
from src.utils.path_manager import (
    CONFIGS_DIR,
    DATA_DIR,
    LOGS_DIR,
    OUTPUTS_DIR,
    PROCESSED_DIR,
    PROJECT_ROOT,
    RAW_DIR,
    TESTS_DIR,
    ensure_all_project_dirs,
    ensure_directory,
    is_within_directory,
    outputs_path,
    data_path,
    processed_path,
    project_path,
    raw_path,
    validate_dir_separation,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def config_loader() -> ConfigLoader:
    """Return a ConfigLoader pointed at the project configs directory."""
    return ConfigLoader(configs_dir=str(PROJECT_ROOT / "configs"))


@pytest.fixture
def temp_dir() -> Path:
    """Return a temporary directory path for isolated tests."""
    with tempfile.TemporaryDirectory() as tmp:
        yield Path(tmp)


# ---------------------------------------------------------------------------
# Project root and path tests
# ---------------------------------------------------------------------------

def test_project_root_exists() -> None:
    """The project root directory must exist and contain the proposal PDF."""
    assert PROJECT_ROOT.exists()
    assert PROJECT_ROOT.is_dir()
    assert (PROJECT_ROOT / "MSc Thesis proposal 6.pdf").exists()


def test_project_path_resolution() -> None:
    """project_path() must resolve to a path under PROJECT_ROOT."""
    p = project_path("configs", "settings.yaml")
    assert p.is_absolute()
    assert PROJECT_ROOT in p.parents or p == PROJECT_ROOT
    assert p.name == "settings.yaml"


def test_data_path_helpers() -> None:
    """data_path(), raw_path(), processed_path(), outputs_path() must resolve correctly."""
    assert raw_path("test.csv") == RAW_DIR / "test.csv"
    assert processed_path("test.tif") == PROCESSED_DIR / "test.tif"
    assert outputs_path("result.png") == OUTPUTS_DIR / "result.png"
    assert data_path("raw", "test.csv") == DATA_DIR / "raw" / "test.csv"


# ---------------------------------------------------------------------------
# Directory creation tests
# ---------------------------------------------------------------------------

def test_ensure_directory_creates_missing_dir(temp_dir: Path) -> None:
    """ensure_directory() must create a directory that does not exist."""
    new_dir = temp_dir / "new_subdir"
    assert not new_dir.exists()
    result = ensure_directory(new_dir)
    assert result == new_dir
    assert new_dir.exists()
    assert new_dir.is_dir()


def test_ensure_directory_idempotent(temp_dir: Path) -> None:
    """ensure_directory() must not raise if the directory already exists."""
    new_dir = temp_dir / "existing_subdir"
    new_dir.mkdir()
    result = ensure_directory(new_dir)
    assert result == new_dir
    assert new_dir.exists()


def test_ensure_all_project_dirs() -> None:
    """ensure_all_project_dirs() must create all required project directories."""
    ensure_all_project_dirs()
    for d in [RAW_DIR, PROCESSED_DIR, OUTPUTS_DIR, LOGS_DIR, CONFIGS_DIR, TESTS_DIR]:
        assert d.exists(), f"Directory missing: {d}"


def test_validate_dir_separation() -> None:
    """validate_dir_separation() must pass when raw/processed/outputs are distinct."""
    assert validate_dir_separation() is None


# ---------------------------------------------------------------------------
# Path containment tests
# ---------------------------------------------------------------------------

def test_is_within_directory_positive() -> None:
    """is_within_directory() must return True for paths inside a directory."""
    assert is_within_directory(RAW_DIR / "file.csv", RAW_DIR)
    assert is_within_directory(PROCESSED_DIR / "sub" / "file.tif", PROCESSED_DIR)


def test_is_within_directory_negative() -> None:
    """is_within_directory() must return False for paths outside a directory."""
    assert not is_within_directory(PROCESSED_DIR / "file.tif", RAW_DIR)
    assert not is_within_directory(PROJECT_ROOT / "configs" / "settings.yaml", RAW_DIR)


# ---------------------------------------------------------------------------
# Configuration loading tests
# ---------------------------------------------------------------------------

def test_load_project_config(config_loader: ConfigLoader) -> None:
    """load_project_config() must load and validate settings.yaml."""
    config = config_loader.load_project_config()
    assert isinstance(config, ProjectConfig)
    assert config.name == "dryland-water-harvesting"
    assert config.authoritative_spec == "MSc Thesis proposal 6.pdf"
    assert config.study_area.country == "India"
    assert config.study_area.region_type == "dryland"


def test_load_data_sources(config_loader: ConfigLoader) -> None:
    """load_data_sources() must load and validate data_sources.yaml."""
    config = config_loader.load_data_sources()
    assert isinstance(config, DataSourcesConfig)
    assert "rainfall_imd" in config.sources
    assert "evapotranspiration_nasa_power" in config.sources
    assert "soil_type_infiltration_nbsslup" in config.sources
    assert "land_use_vegetation_bhuvan" in config.sources
    assert "elevation_slope_srtm" in config.sources
    assert "groundwater_cgwb" in config.sources
    assert "administrative_hydrological_units_india_water_portal" in config.sources

    # Verify a specific source entry
    rainfall = config.sources["rainfall_imd"]
    assert isinstance(rainfall, DataSource)
    assert rainfall.id == "DATA-001"
    assert rainfall.provider == "India Meteorological Department (IMD)"
    assert rainfall.format == "Binary .grd (IMD native); CSV via imdlib export"
    assert rainfall.status == "partially_verified"


def test_load_model_config(config_loader: ConfigLoader) -> None:
    """load_model_config() must load and validate model_config.yaml."""
    config = config_loader.load_model_config()
    assert isinstance(config, ModelConfig)
    assert "techniques" in config.water_yield
    assert "techniques" in config.runoff_recharge
    assert "techniques" in config.structure_siting
    assert "techniques" in config.suitability_classification


def test_load_yaml(temp_dir: Path) -> None:
    """load_yaml() must parse a YAML file into a dictionary."""
    yaml_file = temp_dir / "test.yaml"
    yaml_file.write_text("key: value\nnumber: 42\n", encoding="utf-8")
    data = load_yaml(yaml_file)
    assert data == {"key": "value", "number": 42}


def test_load_yaml_missing_file(temp_dir: Path) -> None:
    """load_yaml() must raise FileNotFoundError for a missing file."""
    with pytest.raises(FileNotFoundError):
        load_yaml(temp_dir / "nonexistent.yaml")


def test_config_loader_validate_all(config_loader: ConfigLoader) -> None:
    """validate_all() must load all three config files without error."""
    config_loader.validate_all()
    proj = config_loader.get_project_config()
    assert proj is not None
    assert isinstance(proj.name, str) and len(proj.name) > 0
    assert isinstance(proj.title, str) and len(proj.title) > 0
    assert proj.study_area is not None
    assert config_loader.get_data_sources() is not None
    assert config_loader.get_model_config() is not None


# ---------------------------------------------------------------------------
# Logging tests
# ---------------------------------------------------------------------------

def test_setup_logging_does_not_raise() -> None:
    """setup_logging() must not raise even if config has issues."""
    logger = setup_logging(config_path=str(PROJECT_ROOT / "configs" / "settings.yaml"))
    import logging

    assert isinstance(logger, logging.Logger)


def test_get_logger_returns_logger() -> None:
    """get_logger() must return a logging.Logger instance."""
    logger = get_logger("test_module")
    assert isinstance(logger, logging.Logger)
    assert logger.name == "test_module"


def test_load_logging_config_returns_dict() -> None:
    """load_logging_config() must return a dict with logging configuration."""
    config = load_logging_config(str(PROJECT_ROOT / "configs" / "settings.yaml"))
    assert isinstance(config, dict)
    assert "version" in config
    assert "handlers" in config


# ---------------------------------------------------------------------------
# Dataset metadata tests
# ---------------------------------------------------------------------------

def test_dataset_metadata_creation() -> None:
    """DatasetMetadata must be creatable with required fields."""
    meta = DatasetMetadata(
        source="IMD",
        download_date=utc_now_iso(),
        format="CSV",
        units="mm",
        crs="EPSG:4326",
        geographic_coverage="India",
    )
    assert meta.source == "IMD"
    assert meta.format == "CSV"
    assert meta.units == "mm"
    assert meta.crs == "EPSG:4326"


def test_dataset_metadata_download_date_validation() -> None:
    """DatasetMetadata must reject invalid download_date formats."""
    with pytest.raises(ValueError):
            DatasetMetadata(
                source="IMD",
                download_date="not-a-date",
                format="CSV",
            )


def test_dataset_metadata_serialization() -> None:
    """DatasetMetadata must serialize to dict and JSON correctly."""
    meta = DatasetMetadata(
        source="SRTM DEM",
        download_date="2026-12-13T00:00:00+00:00",
        format="GeoTIFF",
        units="m",
        crs="EPSG:4326",
        resolution="30m",
    )
    d = meta.to_dict()
    assert d["source"] == "SRTM DEM"
    assert d["format"] == "GeoTIFF"
    assert d["units"] == "m"

    json_str = meta.to_json()
    parsed = json.loads(json_str)
    assert parsed["source"] == "SRTM DEM"


def test_dataset_metadata_from_dict() -> None:
    """DatasetMetadata.from_dict() must reconstruct from a dictionary."""
    data = {
        "source": "CGWB",
        "download_date": "2026-12-13T00:00:00+00:00",
        "format": "CSV",
        "units": "m",
        "crs": "EPSG:4326",
    }
    meta = DatasetMetadata.from_dict(data)
    assert meta.source == "CGWB"
    assert meta.format == "CSV"


def test_metadata_registry_save_and_load(temp_dir: Path) -> None:
    """DatasetMetadataRegistry must save and load metadata alongside a dataset."""
    registry = DatasetMetadataRegistry(temp_dir)
    dataset_file = temp_dir / "rainfall.csv"
    dataset_file.write_text("date,rainfall\n2026-01-01,10.5\n", encoding="utf-8")

    meta = DatasetMetadata(
        source="IMD",
        download_date="2026-12-13T00:00:00+00:00",
        format="CSV",
        units="mm",
    )
    meta_path = registry.save_metadata(dataset_file, meta)

    assert meta_path.exists()
    assert meta_path.name == "rainfall.csv.meta.json"

    loaded = registry.load_metadata(dataset_file)
    assert loaded is not None
    assert loaded.source == "IMD"
    assert loaded.format == "CSV"
    assert loaded.units == "mm"


def test_metadata_registry_missing_metadata(temp_dir: Path) -> None:
    """load_metadata() must return None when no metadata file exists."""
    registry = DatasetMetadataRegistry(temp_dir)
    dataset_file = temp_dir / "no_meta.csv"
    result = registry.load_metadata(dataset_file)
    assert result is None


def test_utc_now_iso_format() -> None:
    """utc_now_iso() must return a valid ISO-8601 string."""
    iso_str = utc_now_iso()
    from datetime import datetime

    datetime.fromisoformat(iso_str)
    assert isinstance(iso_str, str)
    assert len(iso_str) > 0
