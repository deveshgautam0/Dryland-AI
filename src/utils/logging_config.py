"""Logging configuration for the Dryland Water Harvesting project.

Provides consistent logging across all modules. Reads logging settings from
configs/settings.yaml and configures the root logger accordingly.
"""

from __future__ import annotations

import logging
import logging.config
import os
from pathlib import Path
from typing import Any, Dict, Optional

import yaml


def load_logging_config(config_path: str | Path = "configs/settings.yaml") -> Dict[str, Any]:
    """Load the logging configuration section from settings.yaml.

    Args:
        config_path: Path to settings.yaml relative to project root.

    Returns:
        Logging configuration dictionary.

    Raises:
        FileNotFoundError: If config file does not exist.
        KeyError: If logging section is missing.
    """
    config_path = Path(config_path)
    if not config_path.exists():
        raise FileNotFoundError(f"Logging config file not found: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        settings = yaml.safe_load(f)

    if "logging" not in settings:
        raise KeyError("Missing 'logging' section in settings.yaml")

    return settings["logging"]


def setup_logging(config_path: str | Path = "configs/settings.yaml") -> None:
    """Configure logging from settings.yaml.

    Falls back to a basic configuration if the YAML config cannot be loaded,
    ensuring logging always works.

    Args:
        config_path: Path to settings.yaml relative to project root.
    """
    try:
        logging_config = load_logging_config(config_path)
        logging.config.dictConfig(logging_config)
    except Exception:  # noqa: BLE001 - fallback to basic config
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )
        logging.getLogger(__name__).warning(
            "Failed to load logging config from %s; using basic config", config_path
        )


def get_logger(name: str) -> logging.Logger:
    """Return a logger for the given module name.

    Args:
        name: Typically __name__ of the calling module.

    Returns:
        Configured logging.Logger instance.
    """
    return logging.getLogger(name)
