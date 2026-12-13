"""Path management for the Dryland Water Harvesting project.

Provides reusable project paths, safe directory creation, and validation
that raw/processed/output directories are kept separate.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

# Project root is two levels up from this file (src/utils/ -> project root)
PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]

# Core data directories (must remain separate)
DATA_DIR: Path = PROJECT_ROOT / "data"
RAW_DIR: Path = DATA_DIR / "raw"
PROCESSED_DIR: Path = DATA_DIR / "processed"
OUTPUTS_DIR: Path = DATA_DIR / "outputs"

# Other project directories
NOTEBOOKS_DIR: Path = PROJECT_ROOT / "notebooks"
SRC_DIR: Path = PROJECT_ROOT / "src"
ONTOLOGY_DIR: Path = PROJECT_ROOT / "ontology"
APP_DIR: Path = PROJECT_ROOT / "app"
TESTS_DIR: Path = PROJECT_ROOT / "tests"
CONFIGS_DIR: Path = PROJECT_ROOT / "configs"
LOGS_DIR: Path = PROJECT_ROOT / "logs"
REPORTS_DIR: Path = PROJECT_ROOT / "reports"
DOCS_DIR: Path = PROJECT_ROOT / "docs"

# Config files
SETTINGS_PATH: Path = CONFIGS_DIR / "settings.yaml"
DATA_SOURCES_PATH: Path = CONFIGS_DIR / "data_sources.yaml"
MODEL_CONFIG_PATH: Path = CONFIGS_DIR / "model_config.yaml"
ENV_EXAMPLE_PATH: Path = PROJECT_ROOT / ".env.example"

# Proposal PDF
PROPOSAL_PDF: Path = PROJECT_ROOT / "MSc Thesis proposal 6.pdf"

# All directories that must exist
REQUIRED_DIRS: list[Path] = [
    DATA_DIR,
    RAW_DIR,
    PROCESSED_DIR,
    OUTPUTS_DIR,
    NOTEBOOKS_DIR,
    SRC_DIR,
    ONTOLOGY_DIR,
    APP_DIR,
    TESTS_DIR,
    CONFIGS_DIR,
    LOGS_DIR,
    REPORTS_DIR,
    DOCS_DIR,
]


def ensure_directory(path: Path | str, parents: bool = True, exist_ok: bool = True) -> Path:
    """Safely create a directory if it does not exist.

    Args:
        path: Directory path to create.
        parents: Create parent directories as needed.
        exist_ok: Do not raise if directory already exists.

    Returns:
        The created (or existing) Path object.
    """
    dir_path = Path(path)
    dir_path.mkdir(parents=parents, exist_ok=exist_ok)
    return dir_path


def ensure_all_project_dirs() -> None:
    """Create all required project directories."""
    for directory in REQUIRED_DIRS:
        ensure_directory(directory)


def validate_dir_separation() -> None:
    """Validate that raw, processed, and outputs directories are distinct.

    Raises:
        ValueError: If any two of raw/processed/outputs resolve to the same path.
    """
    resolved = {
        "raw": RAW_DIR.resolve(),
        "processed": PROCESSED_DIR.resolve(),
        "outputs": OUTPUTS_DIR.resolve(),
    }
    names = list(resolved.keys())
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            if resolved[names[i]] == resolved[names[j]]:
                raise ValueError(
                    f"Directory separation violation: {names[i]} and {names[j]} "
                    f"resolve to the same path: {resolved[names[i]]}"
                )


def is_within_directory(path: Path | str, directory: Path | str) -> bool:
    """Check if a path is within a given directory.

    Args:
        path: Path to check.
        directory: Directory to check against.

    Returns:
        True if path is within directory.
    """
    path_obj = Path(path).resolve()
    dir_obj = Path(directory).resolve()
    try:
        path_obj.relative_to(dir_obj)
        return True
    except ValueError:
        return False


def project_path(*parts: str) -> Path:
    """Build a path relative to the project root.

    Args:
        *parts: Path components to join.

    Returns:
        Absolute Path under the project root.
    """
    return PROJECT_ROOT.joinpath(*parts)


def data_path(*parts: str) -> Path:
    """Build a path under the data directory."""
    return DATA_DIR.joinpath(*parts)


def raw_path(*parts: str) -> Path:
    """Build a path under the raw data directory."""
    return RAW_DIR.joinpath(*parts)


def processed_path(*parts: str) -> Path:
    """Build a path under the processed data directory."""
    return PROCESSED_DIR.joinpath(*parts)


def outputs_path(*parts: str) -> Path:
    """Build a path under the outputs directory."""
    return OUTPUTS_DIR.joinpath(*parts)
