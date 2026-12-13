"""Bhuvan NRSC (ISRO) land use/land cover data client.

Provides access to Bhuvan NRSC LULC (Land Use Land Cover) data via the
official Bhuvan WMS/WMTS services and the LULC API.

Official source: Bhuvan - ISRO's Geoportal
- Portal: https://bhuvan.nrsc.gov.in/
- API docs: https://bhuvan-app1.nrsc.gov.in/api/
- WMS endpoint: https://bhuvan-vec2.nrsc.gov.in/bhuvan/wms
- WMTS endpoint: https://bhuvan-vec2.nrsc.gov.in/bhuvan/gwc/service/wmts
- ALanCRIT download portal: https://bhuvan-app1.nrsc.gov.in/2dresources/datadownload/

Available LULC products:
- LULC 1:50,000 (25m resolution): 2005-06, 2011-12, 2015-16
- LULC 1:250,000: 2004-05 through 2022-23
- LULC 1:10,000 (SIS-DP): 637 districts, 2018-23

CRITICAL DISTINCTION:
- Bhuvan LULC provides LAND USE/LAND COVER CLASSIFICATION (built-up, forest,
  agriculture, water body, wasteland, etc.) - NOT infiltration rates.
- Classification codes must be preserved as-is from the source legend.
- No automated download without registration; users must register on Bhuvan
  portal or use ALanCRIT for shapefile downloads.

No scraping of restricted websites or bypassing access controls.
Raw data is never modified. All downloads go to data/raw/bhuvan/.
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Optional

import requests
import xarray as xr
from rasterio import MemoryFile

from src.utils.logging_config import get_logger
from src.utils.path_manager import RAW_DIR, ensure_directory, raw_path


class BhuvanClientError(Exception):
    """Base exception for Bhuvan client errors."""


class BhuvanDataNotAvailableError(BhuvanClientError):
    """Raised when requested Bhuvan data is not available."""


class BhuvanClient:
    """Client for accessing Bhuvan NRSC LULC data via WMS/WMTS services.

    Supports:
    - LULC GeoTIFF retrieval via WMS GetMap
    - LULC legend/class code retrieval via GetLegendGraphic
    - LULC AOI-wise statistics via Bhuvan API
    - Request caching for raw responses
    - Configurable periods, scales, and state codes

    Direct automated download from ALanCRIT is not implemented because
    registration is required. Users must manually download data or register
    on the Bhuvan portal.

    Parameters
    ----------
    data_dir : str or Path, optional
        Directory to cache raw WMS responses. Defaults to data/raw/bhuvan/.
    base_url : str, optional
        Bhuvan WMS base URL. Defaults to the official vec2 WMS endpoint.
    timeout : int
        Request timeout in seconds.
    max_retries : int
        Maximum number of retry attempts for failed requests.
    """

    # Official Bhuvan WMS endpoint for vector/LULC data
    DEFAULT_BASE_URL = "https://bhuvan-vec2.nrsc.gov.in/bhuvan/wms"

    # Available LULC periods per scale
    # 1:50K (25m): 2005-06, 2011-12, 2015-16
    # 1:250K: 2004-05 through 2022-23
    LULC_50K_PERIODS = ["2005-06", "2011-12", "2015-16"]
    LULC_250K_PERIODS = [
        "2004-05", "2005-06", "2006-07", "2007-08", "2008-09",
        "2009-10", "2010-11", "2011-12", "2012-13", "2013-14",
        "2014-15", "2015-16", "2016-17", "2017-18", "2018-19",
        "2019-20", "2020-21", "2021-22", "2022-23",
    ]

    # LULC class code mapping (standard Bhuvan LULC legend)
    # These are the standard class codes used in Bhuvan LULC products
    DEFAULT_LULC_CLASSES = {
        1: "Built-up",
        2: "Agricultural Crop Land - Kharif",
        3: "Agricultural Crop Land - Rabi",
        4: "Agricultural Crop Land - Zaid",
        5: "Agricultural Plantation",
        6: "Fallow Land",
        7: "Forest - Evergreen/Semi-evergreen",
        8: "Forest - Deciduous",
        9: "Forest - Forest Plantation",
        10: "Forest - Scrub Forest",
        11: "Grazing Land",
        12: "Barren/unculturable/Wastelands",
        13: "Snow and Glacier",
        14: "Water Bodies - River/Stream",
        15: "Water Bodies - Lake/Pond",
        16: "Water Bodies - Reservoir/Tank",
        99: "No Data",
    }

    def __init__(
        self,
        data_dir: Optional[str | Path] = None,
        base_url: Optional[str] = None,
        timeout: int = 30,
        max_retries: int = 3,
    ) -> None:
        self.logger = get_logger(__name__)
        self.timeout = timeout
        self.max_retries = max_retries

        if data_dir is None:
            self.data_dir = RAW_DIR / "bhuvan"
        else:
            self.data_dir = Path(data_dir)
        ensure_directory(self.data_dir)

        self.base_url = base_url or self.DEFAULT_BASE_URL

        # Configure requests session with retry strategy
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry

        self.session = requests.Session()
        retry_strategy = Retry(
            total=max_retries,
            backoff_factor=0.5,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

        self.logger.info(
            "BhuvanClient initialized: data_dir=%s, base_url=%s",
            self.data_dir,
            self.base_url,
        )

    # ------------------------------------------------------------------
    # WMS GetMap - LULC GeoTIFF retrieval
    # ------------------------------------------------------------------

    def download_lulc_geotiff(
        self,
        state_code: str,
        period: str,
        bbox: tuple[float, float, float, float],
        scale: str = "50K",
        cache: bool = True,
    ) -> bytes:
        """Download LULC GeoTIFF from Bhuvan WMS GetMap service.

        Parameters
        ----------
        state_code : str
            2-letter Indian state code (e.g., 'KL' for Kerala, 'RJ' for Rajasthan).
        period : str
            LULC period (e.g., '2011-12', '2015-16'). Must be valid for the
            selected scale.
        bbox : tuple of float
            Bounding box as (minx, miny, maxx, maxy) in EPSG:4326.
        scale : str
            LULC scale: '50K' (1:50,000, 25m) or '250K' (1:250,000).
        cache : bool
            If True, cache the raw response to data/raw/bhuvan/.

        Returns
        -------
        bytes
            Raw GeoTIFF response bytes.

        Raises
        ------
        BhuvanClientError
            If the WMS request fails or returns invalid data.
        BhuvanDataNotAvailableError
            If the requested period/scale combination is not available.
        """
        # Validate period for the selected scale
        valid_periods = (
            self.LULC_50K_PERIODS if scale == "50K" else self.LULC_250K_PERIODS
        )
        if period not in valid_periods:
            raise BhuvanDataNotAvailableError(
                f"Period '{period}' not available for scale '{scale}'. "
                f"Valid periods: {valid_periods[:5]}..."
            )

        # Construct layer name per Bhuvan convention
        # Format: lulc:<state>_LULC{scale}_{period_code}
        period_code = period.replace("-", "")
        if scale == "50K":
            layer_name = f"lulc:{state_code}_LULC50K_{period_code}"
            style_name = f"lulc:LULC50K_{period_code}_NEW"
        else:
            layer_name = f"lulc:{state_code}_LULC250K_{period_code}"
            style_name = layer_name

        # Estimate pixel dimensions (25m for 50K, ~250m for 250K)
        resolution_m = 25.0 if scale == "50K" else 250.0
        minx, miny, maxx, maxy = bbox
        width, height = self._estimate_dimensions(minx, miny, maxx, maxy, resolution_m)

        # Cap dimensions to avoid overly large requests
        max_dim = 4000
        if width > max_dim:
            width = max_dim
        if height > max_dim:
            height = max_dim

        params = {
            "REQUEST": "GetMap",
            "SERVICE": "WMS",
            "VERSION": "1.0.0",
            "LAYERS": layer_name,
            "STYLES": style_name,
            "CRS": "EPSG:4326",
            "BBOX": f"{minx},{miny},{maxx},{maxy}",
            "WIDTH": width,
            "HEIGHT": height,
            "FORMAT": "image/geotiff",
        }

        self.logger.info(
            "Bhuvan WMS GetMap: state=%s, period=%s, scale=%s, bbox=%s",
            state_code,
            period,
            scale,
            bbox,
        )

        # Check cache
        cache_key = self._cache_key(
            state_code, period, scale, bbox
        )
        cache_path = self.data_dir / f"{cache_key}.tif"

        if cache and cache_path.exists():
            self.logger.info("Using cached Bhuvan response: %s", cache_path)
            return cache_path.read_bytes()

        try:
            response = self.session.get(
                self.base_url,
                params=params,
                timeout=self.timeout,
            )
            response.raise_for_status()
        except requests.exceptions.HTTPError as exc:
            if response.status_code == 404:
                self.logger.error("Bhuvan LULC not found: %s", exc)
                raise BhuvanDataNotAvailableError(
                    f"Bhuvan LULC data not available for state={state_code}, "
                    f"period={period}, scale={scale}: {exc}"
                ) from exc
            self.logger.error("Bhuvan WMS HTTP error: %s", exc)
            raise BhuvanClientError(
                f"Bhuvan WMS API HTTP error: {exc}"
            ) from exc
        except requests.exceptions.ConnectionError as exc:
            self.logger.error("Bhuvan WMS connection error: %s", exc)
            raise BhuvanClientError(
                f"Bhuvan WMS API connection error: {exc}. Check internet connectivity."
            ) from exc
        except requests.exceptions.Timeout as exc:
            self.logger.error("Bhuvan WMS request timeout: %s", exc)
            raise BhuvanClientError(
                f"Bhuvan WMS API request timed out after {self.timeout}s: {exc}"
            ) from exc
        except requests.exceptions.RequestException as exc:  # noqa: BLE001
            self.logger.error("Bhuvan WMS request error: %s", exc)
            raise BhuvanClientError(
                f"Bhuvan WMS API request error: {exc}"
            ) from exc

        # Validate response is a GeoTIFF
        content_type = response.headers.get("Content-Type", "")
        if "tiff" not in content_type.lower() and not response.content[:4] in (
            b"II*\x00", b"MM\x00*",  # TIFF byte order markers
        ):
            self.logger.error(
                "Bhuvan WMS returned non-GeoTIFF content: %s", content_type
            )
            raise BhuvanClientError(
                f"Bhuvan WMS returned unexpected content type: {content_type}"
            )

        data = response.content

        # Cache the raw response
        if cache:
            ensure_directory(self.data_dir)
            cache_path.write_bytes(data)
            self.logger.info("Cached Bhuvan response: %s", cache_path)

        self.logger.info(
            "Bhuvan WMS GetMap completed: %d bytes", len(data)
        )
        return data

    # ------------------------------------------------------------------
    # WMS GetLegendGraphic - LULC class code mapping
    # ------------------------------------------------------------------

    def get_lulc_legend(
        self,
        state_code: str,
        period: str,
        scale: str = "50K",
    ) -> dict:
        """Retrieve LULC legend/class code mapping from Bhuvan WMS.

        Parameters
        ----------
        state_code : str
            2-letter Indian state code.
        period : str
            LULC period.
        scale : str
            LULC scale: '50K' or '250K'.

        Returns
        -------
        dict
            Mapping of class code to class name and color.

        Raises
        ------
        BhuvanClientError
            If the legend request fails.
        """
        period_code = period.replace("-", "")
        if scale == "50K":
            layer_name = f"lulc:{state_code}_LULC50K_{period_code}"
            style_name = f"lulc:LULC50K_{period_code}_NEW"
        else:
            layer_name = f"lulc:{state_code}_LULC250K_{period_code}"
            style_name = layer_name

        params = {
            "REQUEST": "GetLegendGraphic",
            "SERVICE": "WMS",
            "VERSION": "1.0.0",
            "LAYER": layer_name,
            "STYLE": style_name,
            "FORMAT": "application/json",
        }

        self.logger.info(
            "Bhuvan WMS GetLegendGraphic: state=%s, period=%s, scale=%s",
            state_code,
            period,
            scale,
        )

        try:
            response = self.session.get(
                self.base_url,
                params=params,
                timeout=self.timeout,
            )
            response.raise_for_status()
        except requests.exceptions.RequestException as exc:  # noqa: BLE001
            self.logger.error("Bhuvan legend request error: %s", exc)
            raise BhuvanClientError(
                f"Bhuvan WMS legend request error: {exc}"
            ) from exc

        try:
            legend_data = response.json()
        except ValueError as exc:
            self.logger.error("Bhuvan legend returned invalid JSON: %s", exc)
            raise BhuvanClientError(
                f"Bhuvan WMS legend returned invalid JSON: {exc}"
            ) from exc

        self.logger.info("Bhuvan WMS GetLegendGraphic completed")
        return legend_data

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    @staticmethod
    def _estimate_dimensions(
        minx: float, miny: float, maxx: float, maxy: float, resolution_m: float
    ) -> tuple[int, int]:
        """Estimate width/height in pixels for a bounding box at a given resolution.

        Uses approximate meter-per-degree conversion at the given latitude.
        """
        import math

        # Approximate meters per degree
        m_per_deg_lat = 111320.0
        m_per_deg_lon = 111320.0 * math.cos(math.radians((miny + maxy) / 2.0))

        width_m = (maxx - minx) * m_per_deg_lon
        height_m = (maxy - miny) * m_per_deg_lat

        width = max(1, int(round(width_m / resolution_m)))
        height = max(1, int(round(height_m / resolution_m)))

        return width, height

    @staticmethod
    def _cache_key(
        state_code: str,
        period: str,
        scale: str,
        bbox: tuple[float, float, float, float],
    ) -> str:
        """Generate a cache key for the request."""
        minx, miny, maxx, maxy = bbox
        return (
            f"bhuvan_{state_code}_{period}_{scale}_"
            f"{minx}_{miny}_{maxx}_{maxy}"
        )

    def list_cached_responses(self) -> list[Path]:
        """List cached raw WMS response files.

        Returns
        -------
        list of Path
            Paths to cached GeoTIFF files.
        """
        if not self.data_dir.exists():
            return []
        return sorted(self.data_dir.glob("*.tif"))

    def clear_cache(self) -> int:
        """Clear all cached WMS responses.

        Returns
        -------
        int
            Number of files deleted.
        """
        count = 0
        for f in self.list_cached_responses():
            f.unlink()
            count += 1
        self.logger.info("Cleared %d cached Bhuvan responses", count)
        return count

    # ------------------------------------------------------------------
    # Open cached/local GeoTIFF as xarray
    # ------------------------------------------------------------------

    def open_geotiff_as_xarray(
        self,
        file_path: str | Path,
    ) -> xr.Dataset:
        """Open a cached or local Bhuvan GeoTIFF as an xarray Dataset.

        Parameters
        ----------
        file_path : str or Path
            Path to the GeoTIFF file.

        Returns
        -------
        xr.Dataset
            Dataset with LULC bands and class information.
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise BhuvanDataNotAvailableError(
                f"Bhuvan GeoTIFF file not found: {file_path}"
            )

        with MemoryFile(file_path.read_bytes()) as memfile:
            with memfile.open(driver="GTiff") as ds:
                ds_xarray = xr.open_rasterio(ds).load()

        self.logger.info(
            "Opened Bhuvan GeoTIFF as xarray: %s, shape=%s",
            file_path,
            dict(ds_xarray.sizes),
        )
        return ds_xarray

    def get_data_dir(self) -> Path:
        """Return the data directory path."""
        return self.data_dir

    def get_acquisition_checklist(self) -> dict:
        """Return a checklist for obtaining Bhuvan LULC data.

        Returns
        -------
        dict
            Acquisition checklist with steps, contacts, and notes.
        """
        return {
            "source": "Bhuvan NRSC (ISRO) - Land Use Land Cover",
            "portal_url": "https://bhuvan.nrsc.gov.in/",
            "api_url": "https://bhuvan-app1.nrsc.gov.in/api/",
            "wms_url": self.DEFAULT_BASE_URL,
            "download_portal": "https://bhuvan-app1.nrsc.gov.in/2dresources/datadownload/",
            "contact_email": "bhuvan@nrsc.gov.in",
            "steps": [
                "1. Visit the Bhuvan portal at https://bhuvan.nrsc.gov.in/",
                "2. Register on the portal if required for download access",
                "3. Navigate to LULC section and select the desired scale:",
                "   - LULC 1:50,000 (25m): 2005-06, 2011-12, 2015-16",
                "   - LULC 1:250,000: 2004-05 through 2022-23",
                "   - LULC 1:10,000 (SIS-DP): 637 districts",
                "4. Or submit a formal data request to: bhuvan@nrsc.gov.in",
                "5. Download shapefile or GeoTIFF files",
                "6. Place downloaded files in data/raw/bhuvan/",
                "7. Use BhuvanClient to load and process the data",
            ],
            "available_products": [
                "LULC 1:50,000 (25m resolution) - 2005-06, 2011-12, 2015-16",
                "LULC 1:250,000 - 2004-05 through 2022-23",
                "LULC 1:10,000 (SIS-DP) - 637 districts, 2018-23",
            ],
            "not_directly_available": [
                "Infiltration rate - not a land cover property",
                "Real-time land cover - products are periodic",
            ],
            "notes": [
                "No scraping of restricted websites or bypassing access controls.",
                "Registration required per National Geospatial Policy 2022.",
                "CRS: EPSG:4326 for WMS services.",
                "Classification codes must be preserved from the source legend.",
            ],
        }
