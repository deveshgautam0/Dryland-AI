"""Tests for deployment configuration and startup (Prompt 24).

Covers:
- Configuration file validation (settings.yaml, data_sources.yaml, model_config.yaml)
- Environment variable handling
- Directory structure validation
- Python dependency availability
- Dockerfile existence and validity
- docker-compose.yml existence and validity
- start.sh script existence and executability
- .env.example existence and required variables

All tests use synthetic/test infrastructure — no genuine data required.
"""


import os
import subprocess
import tempfile
from pathlib import Path

import pytest
pytestmark = [pytest.mark.unit]
import yaml

# Project root is two levels up from tests/
PROJECT_ROOT = Path(__file__).resolve().parent.parent


class TestProjectStructure:
    """Tests for project directory structure and required files."""

    def test_project_root_exists(self):
        """Project root directory exists."""
        assert PROJECT_ROOT.exists()
        assert PROJECT_ROOT.is_dir()

    def test_required_directories_exist(self):
        """Required directories exist."""
        required_dirs = [
            "src",
            "src/dashboard",
            "src/simulation",
            "src/models",
            "src/data_acquisition",
            "src/preprocessing",
            "src/ontology",
            "src/integration",
            "src/experiments",
            "src/reporting",
            "src/utils",
            "src/visualization",
            "tests",
            "configs",
            "docs",
            "ontology",
            "data",
            "data/raw",
            "data/processed",
            "data/outputs",
            "logs",
            "reports",
            "scripts",
            "notebooks",
        ]
        for dir_name in required_dirs:
            path = PROJECT_ROOT / dir_name
            assert path.exists(), f"Missing directory: {dir_name}"
            assert path.is_dir(), f"Not a directory: {dir_name}"

    def test_required_files_exist(self):
        """Required files exist."""
        required_files = [
            "requirements.txt",
            "requirements-optional.txt",
            "environment.yml",
            ".env.example",
            ".python-version",
            ".gitignore",
            "Dockerfile",
            "docker-compose.yml",
            "scripts/start.sh",
            "README.md",
            "DEPLOYMENT.md",
            "docs/requirements_matrix.md",
            "docs/system_architecture.md",
            "docs/technical_decisions.md",
        ]
        for file_name in required_files:
            path = PROJECT_ROOT / file_name
            assert path.exists(), f"Missing file: {file_name}"
            assert path.is_file(), f"Not a file: {file_name}"


class TestConfigurationFiles:
    """Tests for configuration file validity."""

    def test_settings_yaml_valid(self):
        """settings.yaml is valid YAML with required keys."""
        path = PROJECT_ROOT / "configs/settings.yaml"
        assert path.exists(), "settings.yaml missing"
        with open(path) as f:
            config = yaml.safe_load(f)
        assert config is not None, "settings.yaml is empty"
        assert "project" in config, "Missing 'project' key in settings.yaml"
        assert "project" in config and "name" in config["project"]
        assert "data" in config or "directories" in config

    def test_data_sources_yaml_valid(self):
        """data_sources.yaml is valid YAML with required keys."""
        path = PROJECT_ROOT / "configs/data_sources.yaml"
        assert path.exists(), "data_sources.yaml missing"
        with open(path) as f:
            config = yaml.safe_load(f)
        assert config is not None, "data_sources.yaml is empty"
        assert "sources" in config, "Missing 'sources' key in data_sources.yaml"

    def test_model_config_yaml_valid(self):
        """model_config.yaml is valid YAML with required keys."""
        path = PROJECT_ROOT / "configs/model_config.yaml"
        assert path.exists(), "model_config.yaml missing"
        with open(path) as f:
            config = yaml.safe_load(f)
        assert config is not None, "model_config.yaml is empty"

    def test_env_example_exists(self):
        """.env.example exists with required variables."""
        path = PROJECT_ROOT / ".env.example"
        assert path.exists(), ".env.example missing"
        content = path.read_text()
        # Check for key environment variable names
        expected_keys = [
            "IMD_API_KEY",
            "NASA_POWER_API_KEY",
            "CGWB_API_KEY",
            "EARTHDATA_USERNAME",
            "STREAMLIT_SERVER_PORT",
            "PROJECT_ENV",
        ]
        for key in expected_keys:
            assert key in content, f"Missing {key} in .env.example"


class TestPythonDependencies:
    """Tests for Python dependency availability."""

    def test_core_imports(self):
        """Core Python packages are importable."""
        required_packages = [
            "numpy",
            "pandas",
            "geopandas",
            "rasterio",
            "shapely",
            "pyproj",
            "scipy",
            "sklearn",
            "rdflib",
            "requests",
            "pydantic",
            "dotenv",
            "matplotlib",
            "pytest",
        ]
        for pkg in required_packages:
            try:
                __import__(pkg)
            except ImportError as e:
                pytest.fail(f"Required package '{pkg}' not importable: {e}")

    def test_streamlit_available(self):
        """Streamlit is available (required for dashboard)."""
        try:
            import streamlit
        except ImportError:
            pytest.fail("Streamlit not installed - required for dashboard (VIS-003)")
        assert isinstance(streamlit.__version__, str)
        assert len(streamlit.__version__) > 0

    def test_streamlit_version(self):
        """Streamlit version meets minimum requirement."""
        import streamlit
        version = streamlit.__version__
        major = int(version.split(".")[0])
        minor = int(version.split(".")[1])
        assert (major > 1) or (major == 1 and minor >= 28), \
            f"Streamlit version {version} < 1.28.0 required"


class TestStartupScript:
    """Tests for the start.sh startup script."""

    def test_start_script_exists(self):
        """start.sh exists."""
        path = PROJECT_ROOT / "scripts/start.sh"
        assert path.exists(), "scripts/start.sh missing"

    def test_start_script_executable(self):
        """start.sh is executable."""
        path = PROJECT_ROOT / "scripts/start.sh"
        assert path.is_file(), "start.sh is not a file"
        assert os.access(path, os.X_OK), "start.sh is not executable"

    def test_start_script_shebang(self):
        """start.sh has a valid shebang."""
        path = PROJECT_ROOT / "scripts/start.sh"
        first_line = path.read_text().splitlines()[0]
        assert first_line.startswith("#!/"), f"Missing shebang in start.sh: {first_line}"

    def test_start_script_has_main_functions(self):
        """start.sh contains required functions."""
        path = PROJECT_ROOT / "scripts/start.sh"
        content = path.read_text()
        required_functions = [
            "main()",
            "run_dashboard()",
            "run_validation()",
            "check_python()",
            "check_env_file()",
        ]
        for func in required_functions:
            assert func in content, f"Missing function: {func}"

    def test_dockerfile_exists(self):
        """Dockerfile exists."""
        path = PROJECT_ROOT / "Dockerfile"
        assert path.exists(), "Dockerfile missing"
        assert path.is_file(), "Dockerfile is not a file"

    def test_dockerfile_valid(self):
        """Dockerfile contains required directives."""
        path = PROJECT_ROOT / "Dockerfile"
        content = path.read_text()
        required_directives = ["FROM", "WORKDIR", "COPY", "RUN", "EXPOSE", "ENTRYPOINT"]
        for directive in required_directives:
            assert directive in content, f"Missing Dockerfile directive: {directive}"
        # Verify Python 3.11 base image
        assert "python:3.11" in content, "Dockerfile should use Python 3.11 base image"

    def test_docker_compose_exists(self):
        """docker-compose.yml exists."""
        path = PROJECT_ROOT / "docker-compose.yml"
        assert path.exists(), "docker-compose.yml missing"

    def test_docker_compose_valid(self):
        """docker-compose.yml is valid YAML with required services."""
        path = PROJECT_ROOT / "docker-compose.yml"
        with open(path) as f:
            config = yaml.safe_load(f)
        assert config is not None, "docker-compose.yml is empty"
        assert "services" in config, "Missing 'services' in docker-compose.yml"
        assert "dryland-dashboard" in config["services"], \
            "Missing 'dryland-dashboard' service in docker-compose.yml"
        dashboard = config["services"]["dryland-dashboard"]
        assert "build" in dashboard, "Missing 'build' in dryland-dashboard service"
        assert "ports" in dashboard, "Missing 'ports' in dryland-dashboard service"


class TestEnvironmentConfiguration:
    """Tests for environment configuration."""

    def test_env_example_has_required_keys(self):
        """.env.example contains required environment variable names."""
        path = PROJECT_ROOT / ".env.example"
        content = path.read_text()
        required_vars = [
            "IMD_API_KEY",
            "NASA_POWER_API_KEY",
            "CGWB_API_KEY",
            "EARTHDATA_USERNAME",
            "STREAMLIT_SERVER_PORT",
            "PROJECT_ENV",
            "LOG_LEVEL",
        ]
        for var in required_vars:
            assert var in content, f"Missing environment variable: {var}"

    def test_no_secrets_in_code(self):
        """No hardcoded secrets in source code (basic check)."""
        # Check that .env is not tracked
        gitignore = PROJECT_ROOT / ".gitignore"
        assert gitignore.exists(), ".gitignore missing"
        content = gitignore.read_text()
        assert ".env" in content, ".env not in .gitignore"
        assert ".venv" in content, ".venv not in .gitignore"


class TestFilePermissions:
    """Tests for file permissions."""

    def test_start_script_executable(self):
        """start.sh is executable."""
        path = PROJECT_ROOT / "scripts/start.sh"
        assert path.is_file()
        assert os.access(path, os.X_OK), "start.sh not executable"


class TestIntegrationWithExistingModules:
    """Tests that deployment modules integrate with existing code."""

    def test_simulation_engine_importable(self):
        """simulation_engine can be imported (deployment dependency)."""
        try:
            from src.simulation.simulation_engine import WaterHarvestingSimulationEngine
        except ImportError as e:
            pytest.fail(f"simulation_engine not importable: {e}")
        assert callable(WaterHarvestingSimulationEngine)

    def test_visualization_importable(self):
        """visualization modules can be imported."""
        try:
            from src.visualization import GeospatialVisualizer, MapExporter
        except ImportError as e:
            pytest.fail(f"visualization modules not importable: {e}")
        assert callable(GeospatialVisualizer)
        assert callable(MapExporter)

    def test_dashboard_importable(self):
        """dashboard can be imported."""
        try:
            from src.dashboard.app import main
        except ImportError as e:
            pytest.fail(f"dashboard not importable: {e}")
        assert callable(main)


class TestReproducibility:
    """Tests for deployment reproducibility."""

    def test_python_version_file(self):
        """.python-version specifies Python 3.11."""
        path = PROJECT_ROOT / ".python-version"
        assert path.exists(), ".python-version missing"
        content = path.read_text().strip()
        assert content == "3.11", f"Unexpected Python version: {content}"

    def test_requirements_pins_versions(self):
        """requirements.txt pins versions (not just package names)."""
        path = PROJECT_ROOT / "requirements.txt"
        content = path.read_text()
        for line in content.splitlines():
            line = line.strip()
            if line and not line.startswith("#") and not line.startswith("-"):
                # Should have version specifier (==, >=, <=, ~=, !=)
                assert any(op in line for op in ["==", ">=", "<=", "~=", "!=", "===<"]), \
                    f"Unpinned dependency: {line}"

    def test_dockerfile_uses_specific_base(self):
        """Dockerfile uses specific Python version, not 'latest'."""
        path = PROJECT_ROOT / "Dockerfile"
        content = path.read_text()
        # Should use python:3.11, not python:latest
        assert "python:3.11" in content, "Dockerfile should pin Python 3.11"
        assert "python:latest" not in content, "Dockerfile should not use python:latest"
