"""Configuration loading and validation for the Dryland Water Harvesting project.

Loads YAML configuration files and validates their structure using pydantic.
Provides typed access to project settings, data source parameters, and model configs.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from pydantic import BaseModel, Field, ValidationError, validator

from src.utils.provenance import DataMode, set_data_mode


class CRSConfig(BaseModel):
    name: str
    epsg: Optional[int] = None
    wkt: Optional[str] = None


class StudyAreaConfig(BaseModel):
    watershed_name: Optional[str] = None
    watershed_boundary_file: Optional[str] = None
    country: str = "India"
    region_type: str = "dryland"
    default_crs: str = "EPSG:4326"
    target_crs: Optional[str] = None
    crs: Optional[CRSConfig] = None


class DirectoriesConfig(BaseModel):
    raw: str = "data/raw"
    processed: str = "data/processed"
    outputs: str = "data/outputs"
    notebooks: str = "notebooks"
    src: str = "src"
    ontology: str = "ontology"
    app: str = "app"
    tests: str = "tests"
    configs: str = "configs"
    logs: str = "logs"
    reports: str = "reports"


class LoggingConfig(BaseModel):
    version: int = 1
    disable_existing_loggers: bool = False


class ProjectConfig(BaseModel):
    name: str
    title: str
    version: str
    description: str
    authoritative_spec: str
    data_mode: str = "test"
    study_area: StudyAreaConfig
    directories: DirectoriesConfig
    logging: LoggingConfig
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DataSource(BaseModel):
    id: str
    name: str
    provider: str
    provider_full: Optional[str] = None
    data_type: str
    format: str
    spatial_resolution: Optional[str] = None
    temporal_resolution: Optional[str] = None
    geographic_coverage: Optional[str] = None
    access_method: Optional[str] = None
    authentication_required: Optional[Any] = None
    licensing: Optional[str] = None
    download_feasible: Optional[Any] = None
    api_endpoint: Optional[str] = None
    status: str = "unverified"
    notes: Optional[str] = None


class DataSourcesConfig(BaseModel):
    sources: Dict[str, DataSource]
    preprocessing: Dict[str, Any] = Field(default_factory=dict)


class ModelParameter(BaseModel):
    id: str
    name: str
    category: str
    framework: str
    status: str = "unresolved"
    parameters: Dict[str, Any] = Field(default_factory=dict)
    inputs: list[str] = Field(default_factory=list)
    outputs: list[str] = Field(default_factory=list)
    evaluation_metrics: Optional[Any] = None


class ModelConfig(BaseModel):
    water_yield: Dict[str, Any] = Field(default_factory=dict)
    runoff_recharge: Dict[str, Any] = Field(default_factory=dict)
    structure_siting: Dict[str, Any] = Field(default_factory=dict)
    suitability_classification: Dict[str, Any] = Field(default_factory=dict)
    simulation: Dict[str, Any] = Field(default_factory=dict)
    validation: Dict[str, Any] = Field(default_factory=dict)


class ConfigLoader:
    """Loads and validates project configuration files."""

    def __init__(self, configs_dir: Path | str = "configs") -> None:
        self.configs_dir = Path(configs_dir)
        self._project_config: Optional[ProjectConfig] = None
        self._data_sources_config: Optional[DataSourcesConfig] = None
        self._model_config: Optional[ModelConfig] = None

    def load_project_config(self, path: Path | str | None = None) -> ProjectConfig:
        """Load and validate settings.yaml.

        Args:
            path: Optional override path to settings.yaml.

        Returns:
            Validated ProjectConfig instance.

        Raises:
            FileNotFoundError: If the config file does not exist.
            ValidationError: If the config does not match the expected schema.
        """
        config_path = Path(path) if path else self.configs_dir / "settings.yaml"
        if not config_path.exists():
            raise FileNotFoundError(f"Settings file not found: {config_path}")

        with open(config_path, "r", encoding="utf-8") as f:
            raw = yaml.safe_load(f)

        # settings.yaml nests core project fields under a "project" key,
        # while study_area, directories, logging, and metadata are top-level.
        # Merge them into a single dict for ProjectConfig validation.
        merged: Dict[str, Any] = {}
        if "project" in raw:
            merged.update(raw["project"])
        for key in ("study_area", "directories", "logging", "metadata"):
            if key in raw:
                merged[key] = raw[key]

        self._project_config = ProjectConfig(**merged)
        # Set the global data mode from config
        set_data_mode(self._project_config.data_mode)
        return self._project_config

    def load_data_sources(self, path: Path | str | None = None) -> DataSourcesConfig:
        """Load and validate data_sources.yaml.

        Args:
            path: Optional override path to data_sources.yaml.

        Returns:
            Validated DataSourcesConfig instance.

        Raises:
            FileNotFoundError: If the config file does not exist.
            ValidationError: If the config does not match the expected schema.
        """
        config_path = Path(path) if path else self.configs_dir / "data_sources.yaml"
        if not config_path.exists():
            raise FileNotFoundError(f"Data sources file not found: {config_path}")

        with open(config_path, "r", encoding="utf-8") as f:
            raw = yaml.safe_load(f)

        self._data_sources_config = DataSourcesConfig(**raw)
        return self._data_sources_config

    def load_model_config(self, path: Path | str | None = None) -> ModelConfig:
        """Load and validate model_config.yaml.

        Args:
            path: Optional override path to model_config.yaml.

        Returns:
            Validated ModelConfig instance.

        Raises:
            FileNotFoundError: If the config file does not exist.
            ValidationError: If the config does not match the expected schema.
        """
        config_path = Path(path) if path else self.configs_dir / "model_config.yaml"
        if not config_path.exists():
            raise FileNotFoundError(f"Model config file not found: {config_path}")

        with open(config_path, "r", encoding="utf-8") as f:
            raw = yaml.safe_load(f)

        self._model_config = ModelConfig(**raw)
        return self._model_config

    def get_project_config(self) -> ProjectConfig:
        """Return the cached project config, loading it first if needed."""
        if self._project_config is None:
            return self.load_project_config()
        return self._project_config

    def get_data_sources(self) -> DataSourcesConfig:
        """Return the cached data sources config, loading it first if needed."""
        if self._data_sources_config is None:
            return self.load_data_sources()
        return self._data_sources_config

    def get_model_config(self) -> ModelConfig:
        """Return the cached model config, loading it first if needed."""
        if self._model_config is None:
            return self.load_model_config()
        return self._model_config

    def validate_all(self) -> None:
        """Load and validate all configuration files."""
        self.load_project_config()
        self.load_data_sources()
        self.load_model_config()


def load_yaml(path: Path | str) -> Dict[str, Any]:
    """Load a YAML file and return its contents as a dictionary.

    Args:
        path: Path to the YAML file.

    Returns:
        Parsed YAML contents.

    Raises:
        FileNotFoundError: If the file does not exist.
        yaml.YAMLError: If the YAML is malformed.
    """
    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"YAML file not found: {config_path}")
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)
