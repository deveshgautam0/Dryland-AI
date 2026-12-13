"""India Water Portal (NWIC) geographic boundary data client.

Provides ingestion of administrative and hydrological boundary data from
India Water Portal / National Water Data Portal (NWIC).

Official sources:
- National Water Data Portal (NWIC): https://nwdp.nwic.gov.in/
- India-WRIS Portal: https://indiawris.gov.in/
- OGD Platform India: https://data.gov.in/

Available boundary datasets:
- State Boundary (KML, GeoJSON, SHP) - all states and UTs
- District Boundary (KML, GeoJSON, SHP) - 733 districts
- Basin (KML, GeoJSON, SHP) - 22 major river basins
- Hydrological Boundaries: Basin, Sub-basin, Watershed (Shapefile)
- Village Boundary, Sub District Boundary
- River polygon, River Network
- Surface Waterbodies
- Aquifer Spread Area (GeoJSON, KML, SHP)

Data specifications:
- Format: Shapefile, GeoJSON, KML
- License: NDSAP (National Data Sharing and Accessibility Policy)
- Geographic coverage: India
- Static boundaries (may change over time)

CRITICAL DISTINCTION:
- India Water Portal provides ADMINISTRATIVE AND HYDROLOGICAL BOUNDARIES
- These are vector polygon boundaries — NOT groundwater levels or rainfall
- Boundary vintage and completeness must be verified per study area
- Watershed boundaries from India-WRIS are at 1:50,000 scale

No scraping of restricted websites or bypassing access controls.
Raw data is never modified. All downloads go to data/raw/india_water_portal/.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import geopandas as gpd
import pandas as pd

from src.utils.logging_config import get_logger
from src.utils.path_manager import RAW_DIR, ensure_directory, raw_path


class IndiaWaterPortalClientError(Exception):
    """Base exception for India Water Portal client errors."""


class IndiaWaterPortalDataNotAvailableError(IndiaWaterPortalClientError):
    """Raised when requested India Water Portal data is not available."""


class IndiaWaterPortalClient:
    """Client for ingesting India Water Portal boundary data.

    Supports:
    - Shapefile (.shp) ingestion via geopandas
    - GeoJSON (.geojson, .json) ingestion via geopandas
    - KML (.kml, .kmz) ingestion via geopandas
    - Attribute inspection and CRS inspection
    - Geometry validation
    - Spatial clipping to a bounding box
    - Boundary type classification (state, district, basin, watershed)

    Direct automated download from NWIC is not implemented because
    registration may be required. Users must manually download data and
    place it in data/raw/india_water_portal/.

    Parameters
    ----------
    data_dir : str or Path, optional
        Directory containing boundary data files. Defaults to
        data/raw/india_water_portal/.
    """

    # Supported file extensions
    SUPPORTED_EXTENSIONS = {".shp", ".geojson", ".json", ".kml", ".kmz"}

    # Known boundary type keywords for classification
    BOUNDARY_TYPE_KEYWORDS = {
        "state": ["state", "states"],
        "district": ["district", "districts"],
        "basin": ["basin", "basins"],
        "sub_basin": ["sub_basin", "subbasin"],
        "watershed": ["watershed", "watersheds"],
        "village": ["village", "villages"],
        "sub_district": ["sub_district", "subdistrict", "tehsil", "taluka"],
        "river": ["river", "rivers"],
        "waterbody": ["waterbody", "water_bodies", "surface_water"],
        "aquifer": ["aquifer"],
    }

    def __init__(self, data_dir: Optional[str | Path] = None) -> None:
        self.logger = get_logger(__name__)

        if data_dir is None:
            self.data_dir = RAW_DIR / "india_water_portal"
        else:
            self.data_dir = Path(data_dir)

        ensure_directory(self.data_dir)

        self.logger.info(
            "IndiaWaterPortalClient initialized: data_dir=%s",
            self.data_dir,
        )

    # ------------------------------------------------------------------
    # File discovery
    # ------------------------------------------------------------------

    def list_available_files(self) -> list[Path]:
        """List supported boundary files in the data directory.

        Returns
        -------
        list of Path
            Paths to supported boundary files found under data_dir.
        """
        if not self.data_dir.exists():
            return []
        files = []
        for ext in self.SUPPORTED_EXTENSIONS:
            files.extend(sorted(self.data_dir.rglob(f"*{ext}")))
        return files

    def find_boundary_files(self) -> dict[str, list[Path]]:
        """Group available boundary files by extension.

        Returns
        -------
        dict
            Keys are file extensions, values are lists of file paths.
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
        layer: Optional[str] = None,
        target_crs: Optional[str] = None,
    ) -> gpd.GeoDataFrame:
        """Ingest a boundary data file into a GeoDataFrame.

        Supports Shapefile (.shp), GeoJSON (.geojson, .json), and KML
        (.kml, .kmz) formats.

        Parameters
        ----------
        file_path : str or Path
            Path to the boundary data file.
        layer : str, optional
            Layer name (for multi-layer files).
        target_crs : str, optional
            Target CRS to reproject to. If None, keeps the source CRS.

        Returns
        -------
        gpd.GeoDataFrame
            Ingested boundary data with geometry and attributes.

        Raises
        ------
        IndiaWaterPortalClientError
            If the file format is unsupported or ingestion fails.
        IndiaWaterPortalDataNotAvailableError
            If the file does not exist or contains no data.
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise IndiaWaterPortalDataNotAvailableError(
                f"Boundary data file not found: {file_path}"
            )

        ext = file_path.suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            raise IndiaWaterPortalClientError(
                f"Unsupported file extension '{ext}'. "
                f"Supported: {sorted(self.SUPPORTED_EXTENSIONS)}"
            )

        self.logger.info(
            "Ingesting boundary file: %s (format=%s)", file_path, ext
        )

        try:
            if ext == ".kmz":
                # KML files inside KMZ need special handling
                gdf = gpd.read_file(file_path, layer=layer, driver="KML")
            else:
                gdf = gpd.read_file(file_path, layer=layer)
        except Exception as exc:  # noqa: BLE001
            self.logger.error("Failed to ingest boundary file: %s", exc)
            raise IndiaWaterPortalClientError(
                f"Failed to ingest boundary file {file_path}: {exc}"
            ) from exc

        if gdf is None or len(gdf) == 0:
            raise IndiaWaterPortalDataNotAvailableError(
                f"Boundary data file {file_path} contains no features"
            )

        # Reproject if target CRS specified
        if target_crs is not None:
            source_crs = gdf.crs
            gdf = gdf.to_crs(target_crs)
            self.logger.info(
                "Reprojected from %s to %s", source_crs, target_crs
            )

        # Add source metadata
        gdf.attrs["source_file"] = str(file_path)
        gdf.attrs["source"] = "India Water Portal / NWIC"
        gdf.attrs["ingestion_date"] = pd.Timestamp.utcnow().isoformat()
        gdf.attrs["crs"] = str(gdf.crs) if gdf.crs else "unknown"
        gdf.attrs["license"] = "NDSAP"

        self.logger.info(
            "Ingested %d features from %s (CRS=%s)",
            len(gdf),
            file_path,
            gdf.crs,
        )

        return gdf

    # ------------------------------------------------------------------
    # Inspection
    # ------------------------------------------------------------------

    @staticmethod
    def inspect_attributes(gdf: gpd.GeoDataFrame) -> dict:
        """Inspect attribute columns of a boundary GeoDataFrame.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Boundary data GeoDataFrame.

        Returns
        -------
        dict
            Attribute inspection results.
        """
        info = {
            "num_features": len(gdf),
            "num_columns": len(gdf.columns),
            "columns": list(gdf.columns),
            "crs": str(gdf.crs) if gdf.crs is not None else None,
            "geometry_type": str(gdf.geometry.type.iloc[0])
            if len(gdf) > 0
            else None,
            "column_details": {},
        }

        for col in gdf.columns:
            if col == "geometry":
                continue
            col_info = {
                "dtype": str(gdf[col].dtype),
                "null_count": int(gdf[col].isna().sum()),
                "null_percentage": float(
                    gdf[col].isna().sum() / len(gdf) * 100
                ),
            }

            if gdf[col].dtype == "object" or str(gdf[col].dtype) == "string":
                unique_vals = gdf[col].dropna().unique()
                col_info["unique_count"] = int(len(unique_vals))
                col_info["sample_values"] = [
                    str(v) for v in unique_vals[:20]
                ]

            info["column_details"][col] = col_info

        return info

    @staticmethod
    def inspect_crs(gdf: gpd.GeoDataFrame) -> dict:
        """Inspect the CRS of a boundary GeoDataFrame.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Boundary data GeoDataFrame.

        Returns
        -------
        dict
            CRS information.
        """
        crs = gdf.crs
        if crs is None:
            return {
                "crs": None,
                "epsg": None,
                "matches_project_default": False,
                "project_default": "EPSG:4326",
                "reprojection_needed": True,
            }

        epsg = None
        try:
            epsg = crs.to_epsg()
        except Exception:  # noqa: BLE001
            epsg = None

        return {
            "crs": str(crs),
            "epsg": epsg,
            "matches_project_default": epsg == 4326,
            "project_default": "EPSG:4326",
            "reprojection_needed": epsg != 4326,
        }

    @staticmethod
    def validate_geometries(gdf: gpd.GeoDataFrame) -> dict:
        """Validate geometries in a boundary GeoDataFrame.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Boundary data GeoDataFrame.

        Returns
        -------
        dict
            Geometry validation results.
        """
        if len(gdf) == 0:
            return {
                "num_features": 0,
                "valid_count": 0,
                "invalid_count": 0,
                "invalid_features": [],
                "geometry_types": {},
                "bounds": None,
            }

        valid_mask = gdf.is_valid
        invalid_features = gdf.index[~valid_mask].tolist()
        type_counts = gdf.geometry.type.value_counts().to_dict()
        bounds = gdf.total_bounds

        return {
            "num_features": len(gdf),
            "valid_count": int(valid_mask.sum()),
            "invalid_count": int((~valid_mask).sum()),
            "invalid_features": invalid_features,
            "geometry_types": {k: int(v) for k, v in type_counts.items()},
            "bounds": {
                "minx": float(bounds[0]),
                "miny": float(bounds[1]),
                "maxx": float(bounds[2]),
                "maxy": float(bounds[3]),
            },
        }

    # ------------------------------------------------------------------
    # Boundary type classification
    # ------------------------------------------------------------------

    @staticmethod
    def classify_boundary_type(
        gdf: gpd.GeoDataFrame,
    ) -> str:
        """Classify the boundary type based on attribute names and values.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Boundary data GeoDataFrame.

        Returns
        -------
        str
            Classified boundary type (e.g., 'state', 'district', 'basin',
            'watershed', 'unknown').
        """
        import re

        # Check column names for exact keyword matches (word boundary)
        col_names = " ".join(gdf.columns).lower()

        # Check attribute values for type hints
        value_text = ""
        for col in gdf.columns:
            if gdf[col].dtype == "object":
                value_text += " " + " ".join(
                    str(v).lower() for v in gdf[col].dropna().head(50)
                )

        combined = (col_names + " " + value_text).lower()

        # Use word boundary matching to avoid partial matches
        # (e.g., "state_name" should not match "state" alone when
        # "district_name" is also present)
        for boundary_type, keywords in (
            IndiaWaterPortalClient.BOUNDARY_TYPE_KEYWORDS.items()
        ):
            for keyword in keywords:
                # Match whole words only: \bkeyword\b
                if re.search(r"\b" + re.escape(keyword) + r"\b", combined):
                    return boundary_type

        return "unknown"

    # ------------------------------------------------------------------
    # Spatial clipping
    # ------------------------------------------------------------------

    @staticmethod
    def clip_to_bbox(
        gdf: gpd.GeoDataFrame,
        minx: float,
        miny: float,
        maxx: float,
        maxy: float,
    ) -> gpd.GeoDataFrame:
        """Clip boundary data to a bounding box.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Boundary data GeoDataFrame.
        minx, miny, maxx, maxy : float
            Bounding box coordinates in the GeoDataFrame's CRS.

        Returns
        -------
        gpd.GeoDataFrame
            Clipped GeoDataFrame.
        """
        from shapely.geometry import box

        clip_box = box(minx, miny, maxx, maxy)
        clipped = gdf[gdf.intersects(clip_box)].copy()
        clipped = clipped.clip(clip_box)

        return clipped

    # ------------------------------------------------------------------
    # Acquisition guidance
    # ------------------------------------------------------------------

    def get_data_dir(self) -> Path:
        """Return the data directory path."""
        return self.data_dir

    def get_acquisition_checklist(self) -> dict:
        """Return a checklist for obtaining India Water Portal data.

        Returns
        -------
        dict
            Acquisition checklist with steps, contacts, and notes.
        """
        return {
            "source": "India Water Portal / NWIC (National Water Data Portal)",
            "portal_url": "https://nwdp.nwic.gov.in/",
            "india_wris": "https://indiawris.gov.in/",
            "ogd_platform": "https://data.gov.in/",
            "steps": [
                "1. Visit the National Water Data Portal at https://nwdp.nwic.gov.in/",
                "2. Browse 'Water Planning' group for boundary datasets",
                "3. Select the desired boundary type:",
                "   - State Boundary, District Boundary, Basin",
                "   - Hydrological Boundaries (Basin, Sub-basin, Watershed)",
                "   - Village Boundary, Sub District Boundary",
                "   - River polygon, River Network, Surface Waterbodies",
                "4. Download in GeoJSON, Shapefile, or KML format",
                "5. Place downloaded files in data/raw/india_water_portal/",
                "6. Use IndiaWaterPortalClient.ingest_file() to load the data",
            ],
            "available_datasets": [
                "State Boundary - GeoJSON, KML, SHP",
                "District Boundary - GeoJSON, KML, SHP",
                "Basin - GeoJSON, KML, SHP",
                "Hydrological Boundaries (Basin, Sub-basin, Watershed) - SHP",
                "Village Boundary - GeoJSON, KML, SHP",
                "Sub District Boundary - GeoJSON, KML, SHP",
                "River polygon, River Network - GeoJSON, KML, SHP",
                "Surface Waterbodies - GeoJSON, KML, SHP",
                "Aquifer Spread Area - GeoJSON, KML, SHP",
            ],
            "notes": [
                "No scraping of restricted websites or bypassing access controls.",
                "License: NDSAP (National Data Sharing and Accessibility Policy).",
                "Boundary vintage and completeness must be verified per study area.",
                "Watershed boundaries from India-WRIS are at 1:50,000 scale.",
                "CRS: Typically EPSG:4326 for GeoJSON/KML downloads.",
            ],
        }
