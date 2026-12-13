"""Data acquisition modules for the Dryland Water Harvesting project."""

from .imd_client import IMDClient, IMDClientError, IMDDataNotAvailableError
from .imd_processor import IMDProcessor, IMDProcessorError
from .nasa_power_client import (
    NASAPowerClient,
    NASAPowerClientError,
    NASAPowerDataNotAvailableError,
)
from .nasa_power_processor import (
    NASAPowerProcessor,
    NASAPowerProcessorError,
    LATENT_HEAT_VAPORIZATION,
    WATER_DENSITY,
    SECONDS_PER_DAY,
)

__all__ = [
    "IMDClient",
    "IMDClientError",
    "IMDDataNotAvailableError",
    "IMDProcessor",
    "IMDProcessorError",
    "NASAPowerClient",
    "NASAPowerClientError",
    "NASAPowerDataNotAvailableError",
    "NASAPowerProcessor",
    "NASAPowerProcessorError",
    "LATENT_HEAT_VAPORIZATION",
    "WATER_DENSITY",
    "SECONDS_PER_DAY",
]
