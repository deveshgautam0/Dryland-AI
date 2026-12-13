"""SRTM DEM (NASA/USGS) elevation data client.

Provides ingestion of SRTM (Shuttle Radar Topography Mission) elevation
data from local GeoTIFF files.

Official source: USGS EarthExplorer
- Portal: https://earthexplorer.usgs.gov/
- M2M API: https://m2m.cr.usgs.gov/
- DOI: /10.5066/F7PR7TFT (SRTM 1 Arc-Second Global)

Available SRTM products:
- SRTM 1 Arc-Second Global (~30m): void-filled, worldwide coverage
- SRTM 3 Arc-Second (~90m): global coverage (resampled)
- SRTM Non-Void Filled: original processing

Product specifications:
- Projection: Geographic
- Horizontal Datum: WGS84 (EPSG:4326)
- Vertical Datum: EGM96
- Vertical Units: Meters
- Spatial Resolution: 1 arc-second (~30m) or 3 arc-seconds (~90m)
- Raster Size: 1 degree tiles

CRITICAL DISTINCTION:
- SRTM provides ELEVATION (meters above EGM96 geoid) - NOT infiltration,
  land cover, or soil properties.
- Slope and aspect are DERIVED from elevation, not directly measured.
- Flow direction and flow accumulation are DERIVED hydrological terrain
  attributes requiring algorithms (D8, etc.).
- Direct automated download from USGS M2M API requires ERS registration
  and credentials; not implemented here.

No scraping of restricted websites or bypassing access controls.
Raw DEM data is never modified. All downloads go to data/raw/srtm/.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import numpy as np
import rasterio
from rasterio.transform import from_bounds

from src.utils.logging_config import get_logger
from src.utils.path_manager import RAW_DIR, ensure_directory, raw_path


class SRTMClientError(Exception):
    """Base exception for SRTM client errors."""


class SRTMDataNotAvailableError(SRTMClientError):
    """Raised when requested SRTM data is not available."""


class SRTMClient:
    """Client for ingesting SRTM DEM data from local GeoTIFF files.

    Supports:
    - GeoTIFF ingestion via rasterio
    - CRS inspection
    - Bounds inspection
    - Resolution documentation
    - Tile discovery

    Direct automated download from USGS M2M API is not implemented because
    ERS registration and credentials are required. Users must manually
    download SRTM tiles from EarthExplorer.

    Parameters
    ----------
    data_dir : str or Path, optional
        Directory containing SRTM GeoTIFF files. Defaults to data/raw/srtm/.
    """

    # Supported file extensions
    SUPPORTED_EXTENSIONS = {".tif", ".tiff"}

    # SRTM product specifications
    PRODUCT_SPECS = {
        "SRTM1": {
            "resolution_arcsec": 1,
            "resolution_meters": 30,
            "coverage": "United States primarily",
        },
        "SRTM3": {
            "resolution_arcsec": 3,
            "resolution_meters": 90,
            "coverage": "Global (60N to 56S)",
        },
        "SRTM1_Global": {
            "resolution_arcsec": 1,
            "resolution_meters": 30,
            "coverage": "Global void-filled (some tiles may have voids)",
        },
    }

    # Vertical datum
    VERTICAL_DATUM = "EGM96"
    HORIZONTAL_DATUM = "WGS84"
    VERTICAL_UNITS = "meters"

    def __init__(self, data_dir: Optional[str | Path] = None) -> None:
        self.logger = get_logger(__name__)

        if data_dir is None:
            self.data_dir = RAW_DIR / "srtm"
        else:
            self.data_dir = Path(data_dir)

        ensure_directory(self.data_dir)

        self.logger.info(
            "SRTMClient initialized: data_dir=%s", self.data_dir
        )

    # ------------------------------------------------------------------
    # File discovery
    # ------------------------------------------------------------------

    def list_available_files(self) -> list[Path]:
        """List supported SRTM GeoTIFF files in the data directory.

        Returns
        -------
        list of Path
            Paths to supported SRTM files found under data_dir.
        """
        if not self.data_dir.exists():
            return []
        files = []
        for ext in self.SUPPORTED_EXTENSIONS:
            files.extend(sorted(self.data_dir.rglob(f"*{ext}")))
        return files

    def find_srtm_files(self) -> dict[str, list[Path]]:
        """Group available SRTM files by extension.

        Returns
        -------
        dict
            Keys are file extensions (.tif, .tiff), values are lists of
            file paths.
        """
        files = self.list_available_files()
        grouped: dict[str, list[Path]] = {}
        for f in files:
            ext = f.suffix.lower()
            grouped.setdefault(ext, []).append(f)
        return grouped

    # ------------------------------------------------------------------
    # Ingestion
    # ------------------------------------------------------------------

    def ingest_file(
        self,
        file_path: str | Path,
    ) -> dict:
        """Ingest a SRTM DEM GeoTIFF file and return metadata.

        Parameters
        ----------
        file_path : str or Path
            Path to the SRTM GeoTIFF file.

        Returns
        -------
        dict
            Dictionary containing the rasterio dataset handle, metadata,
            CRS, bounds, resolution, and statistics.

        Raises
        ------
        SRTMClientError
            If the file format is unsupported or ingestion fails.
        SRTMDataNotAvailableError
            If the file does not exist or cannot be read.
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise SRTMDataNotAvailableError(
                f"SRTM DEM file not found: {file_path}"
            )

        ext = file_path.suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            raise SRTMClientError(
                f"Unsupported file extension '{ext}'. "
                f"Supported: {sorted(self.SUPPORTED_EXTENSIONS)}"
            )

        self.logger.info(
            "Ingesting SRTM DEM file: %s (format=%s)", file_path, ext
        )

        try:
            ds = rasterio.open(file_path)
        except Exception as exc:  # noqa: BLE001
            self.logger.error("Failed to ingest SRTM file: %s", exc)
            raise SRTMClientError(
                f"Failed to ingest SRTM file {file_path}: {exc}"
            ) from exc

        # Extract metadata
        crs = ds.crs
        bounds = ds.bounds
        transform = ds.transform
        width = ds.width
        height = ds.height
        count = ds.count
        dtype = ds.dtypes[0] if count > 0 else None
        nodata = ds.nodata

        # Compute pixel resolution (approximate, in degrees)
        pixel_width_deg = abs(transform.a)
        pixel_height_deg = abs(transform.e)

        # Estimate resolution in meters at the centroid latitude
        centroid_lat = (bounds.top + bounds.bottom) / 2
        # Approximate: 1 degree latitude = 111,320 meters
        # 1 degree longitude = 111,320 * cos(lat) meters
        import math

        res_m_y = pixel_height_deg * 111320.0
        res_m_x = pixel_width_deg * 111320.0 * math.cos(
            math.radians(centroid_lat)
        )
        resolution_m = (res_m_x + res_m_y) / 2.0

        # Determine product type from resolution
        if resolution_m <= 45:
            product_type = "SRTM1 (~30m)"
        elif resolution_m <= 135:
            product_type = "SRTM3 (~90m)"
        else:
            product_type = "Unknown"

        # Read a small sample for statistics (avoid loading entire tile)
        try:
            sample = ds.read(1)
            valid_mask = sample != nodata if nodata is not None else np.ones_like(sample, dtype=bool)
            if valid_mask.any():
                elevation_min = float(np.min(sample[valid_mask]))
                elevation_max = float(np.max(sample[valid_mask]))
                elevation_mean = float(np.mean(sample[valid_mask]))
            else:
                elevation_min = elevation_max = elevation_mean = None
        except Exception as exc:  # noqa: BLE001
            self.logger.warning("Could not compute elevation statistics: %s", exc)
            elevation_min = elevation_max = elevation_mean = None

        result = {
            "dataset": ds,
            "file_path": str(file_path),
            "crs": str(crs) if crs is not None else None,
            "epsg": crs.to_epsg() if crs is not None else None,
            "horizontal_datum": self.HORIZONTAL_DATUM,
            "vertical_datum": self.VERTICAL_DATUM,
            "vertical_units": self.VERTICAL_UNITS,
            "bounds": {
                "left": float(bounds.left),
                "bottom": float(bounds.bottom),
                "right": float(bounds.right),
                "top": float(bounds.top),
            },
            "width": width,
            "height": height,
            "count": count,
            "dtype": str(dtype),
            "nodata": nodata,
            "transform": transform,
            "pixel_width_deg": pixel_width_deg,
            "pixel_height_deg": pixel_height_deg,
            "resolution_meters": resolution_m,
            "product_type": product_type,
            "elevation_min_m": elevation_min,
            "elevation_max_m": elevation_max,
            "elevation_mean_m": elevation_mean,
        }

        self.logger.info(
            "Ingested SRTM DEM: %s, CRS=%s, resolution=%.1fm, "
            "elevation range=%.1f to %.1f m",
            file_path,
            crs,
            resolution_m,
            elevation_min if elevation_min is not None else 0,
            elevation_max if elevation_max is not None else 0,
        )

        return result

    def close_dataset(self, result: dict) -> None:
        """Close a rasterio dataset handle obtained from ingest_file.

        Parameters
        ----------
        result : dict
            Result dictionary from ingest_file containing 'dataset' key.
        """
        ds = result.get("dataset")
        if ds is not None:
            ds.close()
            self.logger.info("Closed SRTM dataset: %s", result["file_path"])

    # ------------------------------------------------------------------
    # Inspection
    # ------------------------------------------------------------------

    @staticmethod
    def inspect_crs(result: dict) -> dict:
        """Inspect the CRS of a SRTM dataset result.

        Parameters
        ----------
        result : dict
            Result dictionary from ingest_file.

        Returns
        -------
        dict
            CRS information.
        """
        crs_str = result.get("crs")
        epsg = result.get("epsg")

        return {
            "crs": crs_str,
            "epsg": epsg,
            "horizontal_datum": result.get("horizontal_datum"),
            "vertical_datum": result.get("vertical_datum"),
            "vertical_units": result.get("vertical_units"),
            "matches_project_default": epsg == 4326,
            "project_default": "EPSG:4326",
            "reprojection_needed": epsg != 4326,
        }

    @staticmethod
    def validate_elevation_data(result: dict) -> dict:
        """Validate SRTM elevation data.

        Parameters
        ----------
        result : dict
            Result dictionary from ingest_file.

        Returns
        -------
        dict
            Validation results including elevation range and no-data stats.
        """
        return {
            "file_path": result.get("file_path"),
            "product_type": result.get("product_type"),
            "resolution_meters": result.get("resolution_meters"),
            "elevation_min_m": result.get("elevation_min_m"),
            "elevation_max_m": result.get("elevation_max_m"),
            "elevation_mean_m": result.get("elevation_mean_m"),
            "vertical_units": result.get("vertical_units"),
            "vertical_datum": result.get("vertical_datum"),
            "nodata_value": result.get("nodata"),
            "width": result.get("width"),
            "height": result.get("height"),
            "bounds": result.get("bounds"),
        }

    # ------------------------------------------------------------------
    # Acquisition guidance
    # ------------------------------------------------------------------

    def get_data_dir(self) -> Path:
        """Return the data directory path."""
        return self.data_dir

    def get_acquisition_checklist(self) -> dict:
        """Return a checklist for obtaining SRTM DEM data.

        Returns
        -------
        dict
            Acquisition checklist with steps, contacts, and notes.
        """
        return {
            "source": "SRTM DEM (NASA/USGS)",
            "portal_url": "https://earthexplorer.usgs.gov/",
            "m2m_api_url": "https://m2m.cr.usgs.gov/",
            "doi": "/10.5066/F7PR7TFT",
            "contact_email": "custserv@usgs.gov",
            "steps": [
                "1. Register for a USGS EROS Registration System (ERS) account:",
                "   https://ers.cr.usgs.gov/",
                "2. Visit EarthExplorer at https://earthexplorer.usgs.gov/",
                "3. Log in with your ERS credentials",
                "4. Define your area of interest (bounding box or shapefile)",
                "5. Select Data Set: Digital Elevation > SRTM",
                "   - SRTM 1 Arc-Second Global (~30m, void-filled)",
                "   - SRTM 3 Arc-Second (~90m, global)",
                "6. Click Results and download the GeoTIFF tile(s)",
                "7. Place downloaded .tif files in data/raw/srtm/",
                "8. Use SRTMClient.ingest_file() to load the data",
            ],
            "available_products": [
                "SRTM 1 Arc-Second Global (~30m) - void-filled, worldwide",
                "SRTM 3 Arc-Second (~90m) - global coverage",
                "SRTM Non-Void Filled - original processing",
            ],
            "specs": {
                "projection": "Geographic",
                "horizontal_datum": "WGS84 (EPSG:4326)",
                "vertical_datum": "EGM96",
                "vertical_units": "meters",
                "tile_size": "1 degree",
            },
            "notes": [
                "No scraping of restricted websites or bypassing access controls.",
                "ERS registration required for USGS downloads.",
                "Vertical units are meters above EGM96 geoid.",
                "1 arc-second data is only full resolution for the US; "
                "global coverage is typically 3 arc-seconds (~90m).",
                "Some tiles may contain voids (no-data values).",
            ],
        }
