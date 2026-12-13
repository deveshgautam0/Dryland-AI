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
from .soil_client import (
    SoilClient,
    SoilClientError,
    SoilDataNotAvailableError,
)
from .soil_processor import (
    SoilProcessor,
    SoilProcessorError,
)
from .bhuvan_client import (
    BhuvanClient,
    BhuvanClientError,
    BhuvanDataNotAvailableError,
)
from .bhuvan_processor import (
    BhuvanProcessor,
    BhuvanProcessorError,
)
from .srtm_client import (
    SRTMClient,
    SRTMClientError,
    SRTMDataNotAvailableError,
)
from .srtm_processor import (
    SRTMProcessor,
    SRTMProcessorError,
)
from .cgwb_client import (
    CGWBClient,
    CGWBClientError,
    CGWBDataNotAvailableError,
)
from .cgwb_processor import (
    CGWBProcessor,
    CGWBProcessorError,
)
from .india_water_portal_client import (
    IndiaWaterPortalClient,
    IndiaWaterPortalClientError,
    IndiaWaterPortalDataNotAvailableError,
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
    "SoilClient",
    "SoilClientError",
    "SoilDataNotAvailableError",
    "SoilProcessor",
    "SoilProcessorError",
    "BhuvanClient",
    "BhuvanClientError",
    "BhuvanDataNotAvailableError",
    "BhuvanProcessor",
    "BhuvanProcessorError",
    "SRTMClient",
    "SRTMClientError",
    "SRTMDataNotAvailableError",
    "SRTMProcessor",
    "SRTMProcessorError",
    "CGWBClient",
    "CGWBClientError",
    "CGWBDataNotAvailableError",
    "CGWBProcessor",
    "CGWBProcessorError",
    "IndiaWaterPortalClient",
    "IndiaWaterPortalClientError",
    "IndiaWaterPortalDataNotAvailableError",
]
