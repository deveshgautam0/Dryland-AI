"""NASA POWER meteorological data client.

Provides access to NASA POWER (Prediction Of Worldwide Energy Resources)
daily meteorological and solar energy data via the official REST API.

IMPORTANT: NASA POWER does NOT provide a direct evapotranspiration parameter
in mm/day. The available ET-related parameters are:

1. EVPTRNS - Evapotranspiration Energy Flux (W/m²) - an energy flux, NOT a
   depth in mm/day. Requires physical conversion (divide by latent heat of
   vaporization ~2.45 MJ/kg) to express as equivalent water depth.

2. EVLAND - Evaporation Land - evaporation over land surface. Units vary by
   community; may or may not be in mm/day.

3. Meteorological inputs for Penman-Monteith ET estimation: T2M, T2M_MAX,
   T2M_MIN, RH2M, WS2M, ALLSKY_SFC_SW_DWN, PS, etc.

IMD remains the primary rainfall source per the original proposal. NASA POWER
supplements with ET-related and supporting meteorological parameters.

Raw API responses are never modified. All downloads go to data/raw/nasa_power/.
"""

from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.utils.logging_config import get_logger
from src.utils.path_manager import RAW_DIR, ensure_directory, raw_path


class NASAPowerClientError(Exception):
    """Base exception for NASA POWER client errors."""


class NASAPowerDataNotAvailableError(NASAPowerClientError):
    """Raised when requested NASA POWER data is not available."""


class NASAPowerClient:
    """Client for NASA POWER daily meteorological data API.

    Uses the official NASA POWER REST API at power.larc.nasa.gov.
    No API key or authentication is required (public service).

    Parameters
    ----------
    data_dir : str or Path, optional
        Directory to cache raw API responses. Defaults to data/raw/nasa_power/.
    base_url : str, optional
        NASA POWER API base URL. Defaults to the official endpoint.
    timeout : int
        Request timeout in seconds.
    max_retries : int
        Maximum number of retry attempts for failed requests.
    backoff_factor : float
        Backoff factor for retry delays.
    """

    BASE_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"

    # ET-related and supporting meteorological parameters per NASA POWER
    # EVPTRNS is an energy flux (W/m²), not mm/day - requires conversion
    # EVLAND is evaporation over land - units vary by community
    DEFAULT_PARAMETERS = [
        "PRECTOTCORR",   # Precipitation Corrected (mm/day) - supports IMD rainfall
        "EVLAND",        # Evaporation Land - ET-related
        "EVPTRNS",       # Evapotranspiration Energy Flux (W/m²) - requires conversion
        "T2M",           # Temperature at 2 Meters (°C)
        "T2M_MAX",       # Temperature Max (°C)
        "T2M_MIN",       # Temperature Min (°C)
        "RH2M",          # Relative Humidity at 2 Meters (%)
        "WS2M",          # Wind Speed at 2 Meters (m/s)
        "ALLSKY_SFC_SW_DWN",  # All Sky Surface Shortwave Downward Irradiance (W/m²)
        "PS",            # Surface Pressure (kPa)
        "QV2M",          # Specific Humidity at 2 Meters (kg/kg)
    ]

    def __init__(
        self,
        data_dir: Optional[str | Path] = None,
        base_url: Optional[str] = None,
        timeout: int = 30,
        max_retries: int = 3,
        backoff_factor: float = 0.5,
    ) -> None:
        self.logger = get_logger(__name__)
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor

        if data_dir is None:
            self.data_dir = RAW_DIR / "nasa_power"
        else:
            self.data_dir = Path(data_dir)
        ensure_directory(self.data_dir)

        self.base_url = base_url or self.BASE_URL

        # Configure requests session with retry strategy
        self.session = requests.Session()
        retry_strategy = Retry(
            total=max_retries,
            backoff_factor=backoff_factor,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

        self.logger.info(
            "NASAPowerClient initialized: data_dir=%s, base_url=%s",
            self.data_dir,
            self.base_url,
        )

    # ------------------------------------------------------------------
    # API request
    # ------------------------------------------------------------------

    def fetch(
        self,
        latitude: float,
        longitude: float,
        start_date: str,
        end_date: str,
        parameters: Optional[list[str]] = None,
        community: str = "AG",
        time_standard: str = "UTC",
        format: str = "JSON",
        cache: bool = True,
    ) -> dict:
        """Fetch NASA POWER daily data for a single point.

        Parameters
        ----------
        latitude : float
            Latitude in decimal degrees.
        longitude : float
            Longitude in decimal degrees.
        start_date : str
            Start date in YYYYMMDD format.
        end_date : str
            End date in YYYYMMDD format.
        parameters : list of str, optional
            Parameter short names. Defaults to DEFAULT_PARAMETERS.
        community : str
            User community: AG (Agroclimatology), SB (Sustainable Buildings),
            or RE (Renewable Energy). Default AG for ET-relevant parameters.
        time_standard : str
            UTC or LST. Default UTC.
        format : str
            Response format: JSON, CSV, ASCII, NetCDF. Default JSON.
        cache : bool
            If True, cache the raw response to data/raw/nasa_power/.

        Returns
        -------
        dict
            Parsed JSON response from NASA POWER API.

        Raises
        ------
        NASAPowerClientError
            If the API request fails or returns invalid data.
        NASAPowerDataNotAvailableError
            If no data is available for the requested parameters/location.
        """
        if parameters is None:
            parameters = self.DEFAULT_PARAMETERS

        if len(parameters) > 20:
            raise NASAPowerClientError(
                f"Maximum 20 parameters allowed per request, got {len(parameters)}"
            )

        # Validate date format
        try:
            datetime.strptime(start_date, "%Y%m%d")
            datetime.strptime(end_date, "%Y%m%d")
        except ValueError as exc:
            raise NASAPowerClientError(
                f"Dates must be in YYYYMMDD format, got start={start_date}, end={end_date}"
            ) from exc

        # Validate coordinates
        if not -90 <= latitude <= 90:
            raise NASAPowerClientError(
                f"Invalid latitude: {latitude}. Must be between -90 and 90."
            )
        if not -180 <= longitude <= 180:
            raise NASAPowerClientError(
                f"Invalid longitude: {longitude}. Must be between -180 and 180."
            )

        params = {
            "parameters": ",".join(parameters),
            "community": community,
            "longitude": longitude,
            "latitude": latitude,
            "start": start_date,
            "end": end_date,
            "format": format,
            "time-standard": time_standard,
        }

        self.logger.info(
            "NASA POWER API request: lat=%f, lon=%f, start=%s, end=%s, "
            "community=%s, parameters=%d",
            latitude,
            longitude,
            start_date,
            end_date,
            community,
            len(parameters),
        )

        # Check cache first
        cache_key = self._cache_key(latitude, longitude, start_date, end_date, parameters, community)
        cache_path = self.data_dir / f"{cache_key}.json"

        if cache and cache_path.exists():
            self.logger.info("Using cached NASA POWER response: %s", cache_path)
            with open(cache_path, "r", encoding="utf-8") as f:
                return json.load(f)

        try:
            response = self.session.get(
                self.base_url,
                params=params,
                timeout=self.timeout,
            )
            response.raise_for_status()
        except requests.exceptions.HTTPError as exc:
            if response.status_code == 404:
                self.logger.error("NASA POWER data not found: %s", exc)
                raise NASAPowerDataNotAvailableError(
                    f"NASA POWER data not available for lat={latitude}, lon={longitude}, "
                    f"{start_date} to {end_date}: {exc}"
                ) from exc
            self.logger.error("NASA POWER HTTP error: %s", exc)
            raise NASAPowerClientError(
                f"NASA POWER API HTTP error: {exc}"
            ) from exc
        except requests.exceptions.ConnectionError as exc:
            self.logger.error("NASA POWER connection error: %s", exc)
            raise NASAPowerClientError(
                f"NASA POWER API connection error: {exc}. Check internet connectivity."
            ) from exc
        except requests.exceptions.Timeout as exc:
            self.logger.error("NASA POWER request timeout: %s", exc)
            raise NASAPowerClientError(
                f"NASA POWER API request timed out after {self.timeout}s: {exc}"
            ) from exc
        except requests.exceptions.RequestException as exc:  # noqa: BLE001
            self.logger.error("NASA POWER request error: %s", exc)
            raise NASAPowerClientError(
                f"NASA POWER API request error: {exc}"
            ) from exc

        try:
            data = response.json()
        except json.JSONDecodeError as exc:
            self.logger.error("NASA POWER invalid JSON response: %s", exc)
            raise NASAPowerClientError(
                f"NASA POWER API returned invalid JSON: {exc}"
            ) from exc

        # Validate response structure
        self._validate_response(data, latitude, longitude, start_date, end_date)

        # Cache the raw response
        if cache:
            ensure_directory(self.data_dir)
            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            self.logger.info("Cached NASA POWER response: %s", cache_path)

        self.logger.info("NASA POWER API request completed successfully")
        return data

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_response(
        data: dict,
        latitude: float,
        longitude: float,
        start_date: str,
        end_date: str,
    ) -> None:
        """Validate the NASA POWER API response structure.

        Parameters
        ----------
        data : dict
            Parsed JSON response.
        latitude, longitude : float
            Requested coordinates.
        start_date, end_date : str
            Requested date range.

        Raises
        ------
        NASAPowerClientError
            If the response structure is invalid or contains no data.
        NASAPowerDataNotAvailableError
            If the API reports no data for the requested parameters.
        """
        if "features" not in data:
            raise NASAPowerClientError(
                "NASA POWER response missing 'features' key - invalid response structure"
            )

        features = data["features"]
        if not features:
            raise NASAPowerDataNotAvailableError(
                f"NASA POWER returned no features for lat={latitude}, lon={longitude}, "
                f"{start_date} to {end_date}"
            )

        # Check the first feature's properties
        props = features[0].get("properties", {})
        parameter_values = props.get("parameter", {})

        if not parameter_values:
            raise NASAPowerDataNotAvailableError(
                f"NASA POWER returned no parameter data for lat={latitude}, lon={longitude}"
            )

    # ------------------------------------------------------------------
    # Caching
    # ------------------------------------------------------------------

    def _cache_key(
        self,
        latitude: float,
        longitude: float,
        start_date: str,
        end_date: str,
        parameters: list[str],
        community: str,
    ) -> str:
        """Generate a cache key for the request."""
        param_str = "_".join(sorted(parameters))
        return (
            f"nasapower_lat{latitude}_lon{longitude}_"
            f"{start_date}_{end_date}_{community}_{param_str}"
        )

    def list_cached_responses(self) -> list[Path]:
        """List cached raw API response files.

        Returns
        -------
        list of Path
            Paths to cached JSON files.
        """
        if not self.data_dir.exists():
            return []
        return sorted(self.data_dir.glob("*.json"))

    def clear_cache(self) -> int:
        """Clear all cached API responses.

        Returns
        -------
        int
            Number of files deleted.
        """
        count = 0
        for f in self.list_cached_responses():
            f.unlink()
            count += 1
        self.logger.info("Cleared %d cached NASA POWER responses", count)
        return count

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    def get_data_dir(self) -> Path:
        """Return the data directory path."""
        return self.data_dir
