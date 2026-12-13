"""NBSS&LUP (ICAR) soil data client.

Provides ingestion of soil data from the National Bureau of Soil Survey and
Land Use Planning (NBSS&LUP), Indian Council of Agricultural Research (ICAR).

Official source: Bhoomi Geoportal - https://bhoomigeoportal-nbsslup.in/

Available datasets:
- Soil Resource Database 1:250K (41,984 polygons) - Shapefile/GeoParquet
- Soil Resource Database 1:1M
- Soil Resource Database 1:50K (50 districts)
- Soil Resource Database 1:10K (146 blocks)
- INSG (Indian National Soil Grid) - raster grid

CRITICAL DISTINCTION - Infiltration:
The NBSS&LUP soil map provides SOIL CLASSIFICATION attributes (texture class,
depth class, drainage class, etc.) but does NOT provide direct infiltration
rates (mm/hr or mm/day). Infiltration must be estimated using pedotransfer
functions or lookup tables with authoritative hydrological references.

No scraping of restricted websites or bypassing of access controls.
Raw data is never modified. All downloads go to data/raw/nbss_lup/.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import geopandas as gpd
from shapely.geometry import mapping, shape

from src.utils.logging_config import get_logger
from src.utils.path_manager import RAW_DIR, ensure_directory, raw_path


class SoilClientError(Exception):
    """Base exception for soil client errors."""


class SoilDataNotAvailableError(SoilClientError):
    """Raised when requested soil data is not available."""


class SoilClient:
    """Client for ingesting NBSS&LUP soil data from local files.

    Supports:
    - Shapefile (.shp) ingestion via geopandas
    - GeoPackage (.gpkg) ingestion via geopandas
    - Attribute inspection and CRS inspection
    - Geometry validation
    - Spatial clipping to a bounding box or study area
    - Soil classification extraction

    Direct automated download from Bhoomi Geoportal is not implemented
    because access may require manual registration or a formal request.
    Users must manually download data and place it in data/raw/nbss_lup/.

    Parameters
    ----------
    data_dir : str or Path, optional
        Directory containing soil data files. Defaults to data/raw/nbss_lup/.
    """

    # Supported file extensions
    SUPPORTED_EXTENSIONS = {".shp", ".gpkg", ".parquet"}

    # Known NBSS&LUP 1:250K soil attribute columns
    # (dominant = _D_T, sub-dominant = _SD_T suffixes)
    SOIL_ATTRIBUTE_COLUMNS = [
        "STATE",
        "srm_id",
        "Depth_D_T",
        "Depth_SD_T",
        "Stex_D_T",
        "Stex_SD_T",
        "Miner_D_T",
        "Miner_SD_T",
        "Drain_D_T",
        "Drain_SD_T",
        "pH_D_T",
        "pH_SD_T",
        "SurF_D_T",
        "SurF_SD_T",
        "Eros_D_T",
        "Eros_SD_T",
        "Calc_D_T",
        "Calc_SD_T",
        "Drain_D_T",
        "Slope_D_T",
        "Slop_SD_T",
        "Gwat_D_T",
        "Gwat_SD_T",
        "Salin_D_T",
        "Salin_SD_T",
        "Sodi_D_T",
        "Sodi_SD_T",
        "Temp_D_T",
        "Temp_SD_T",
        "Stoni_D_T",
        "Ston_SD_T",
        "Flood_D_T",
        "Flood_SD_T",
        "Pmat_D_T",
        "Pmat_SD_T",
        "Prtsz_D_IT",
        "Prtsz_SD_T",
        "Taxa_D_T",
        "Taxa_SD_T",
        "Area_ha",
    ]

    def __init__(self, data_dir: Optional[str | Path] = None) -> None:
        self.logger = get_logger(__name__)

        if data_dir is None:
            self.data_dir = RAW_DIR / "nbss_lup"
        else:
            self.data_dir = Path(data_dir)

        ensure_directory(self.data_dir)

        self.logger.info(
            "SoilClient initialized: data_dir=%s", self.data_dir
        )

    # ------------------------------------------------------------------
    # File discovery
    # ------------------------------------------------------------------

    def list_available_files(self) -> list[Path]:
        """List supported soil data files in the data directory.

        Returns
        -------
        list of Path
            Paths to supported soil data files found under data_dir.
        """
        if not self.data_dir.exists():
            return []
        files = []
        for ext in self.SUPPORTED_EXTENSIONS:
            files.extend(sorted(self.data_dir.rglob(f"*{ext}")))
        return files

    def find_soil_files(self) -> dict[str, list[Path]]:
        """Group available soil files by extension.

        Returns
        -------
        dict
            Keys are file extensions (.shp, .gpkg, .parquet), values are
            lists of file paths.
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
        """Ingest a soil data file into a GeoDataFrame.

        Supports Shapefile (.shp), GeoPackage (.gpkg), and GeoParquet
        (.parquet) formats.

        Parameters
        ----------
        file_path : str or Path
            Path to the soil data file.
        layer : str, optional
            Layer name (for GeoPackage with multiple layers).
        target_crs : str, optional
            Target CRS to reproject to. If None, keeps the source CRS.

        Returns
        -------
        gpd.GeoDataFrame
            Ingested soil data with geometry and attributes.

        Raises
        ------
        SoilClientError
            If the file format is unsupported or ingestion fails.
        SoilDataNotAvailableError
            If the file does not exist or contains no data.
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise SoilDataNotAvailableError(
                f"Soil data file not found: {file_path}"
            )

        ext = file_path.suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            raise SoilClientError(
                f"Unsupported file extension '{ext}'. "
                f"Supported: {sorted(self.SUPPORTED_EXTENSIONS)}"
            )

        self.logger.info(
            "Ingesting soil file: %s (format=%s)", file_path, ext
        )

        try:
            if ext == ".parquet":
                gdf = gpd.read_parquet(file_path)
            elif ext == ".gpkg":
                gdf = gpd.read_file(file_path, layer=layer)
            else:  # .shp
                gdf = gpd.read_file(file_path)

        except Exception as exc:  # noqa: BLE001
            self.logger.error("Failed to ingest soil file: %s", exc)
            raise SoilClientError(
                f"Failed to ingest soil file {file_path}: {exc}"
            ) from exc

        if gdf is None or len(gdf) == 0:
            raise SoilDataNotAvailableError(
                f"Soil data file {file_path} contains no features"
            )

        # Reproject if target CRS specified
        if target_crs is not None:
            source_crs = gdf.crs
            gdf = gdf.to_crs(target_crs)
            self.logger.info(
                "Reprojected from %s to %s", source_crs, target_crs
            )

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
        """Inspect attribute columns of a soil GeoDataFrame.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Soil data GeoDataFrame.

        Returns
        -------
        dict
            Attribute inspection results including column names, dtypes,
            null counts, and unique value counts for categorical columns.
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

            # For categorical/object columns, list unique values (top 20)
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
        """Inspect the CRS of a soil GeoDataFrame.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Soil data GeoDataFrame.

        Returns
        -------
        dict
            CRS information including EPSG code, WKT, and whether it matches
            the project default (EPSG:4326).
        """
        crs = gdf.crs
        if crs is None:
            return {
                "crs": None,
                "epsg": None,
                "wkt": None,
                "matches_project_default": False,
                "project_default": "EPSG:4326",
                "reprojection_needed": True,
            }

        epsg = None
        try:
            epsg = crs.to_epsg()
        except Exception:  # noqa: BLE001
            epsg = None

        wkt = crs.to_wkt() if hasattr(crs, "to_wkt") else str(crs)

        return {
            "crs": str(crs),
            "epsg": epsg,
            "wkt": wkt,
            "matches_project_default": epsg == 4326,
            "project_default": "EPSG:4326",
            "reprojection_needed": epsg != 4326,
        }

    @staticmethod
    def validate_geometries(gdf: gpd.GeoDataFrame) -> dict:
        """Validate geometries in a soil GeoDataFrame.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Soil data GeoDataFrame.

        Returns
        -------
        dict
            Geometry validation results including valid/invalid counts,
            geometry types, and bounds.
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

        # Check validity
        valid_mask = gdf.is_valid
        invalid_features = gdf.index[~valid_mask].tolist()

        # Geometry types
        type_counts = gdf.geometry.type.value_counts().to_dict()

        # Bounds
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
        """Clip soil data to a bounding box.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Soil data GeoDataFrame.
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

    @staticmethod
    def extract_soil_classifications(
        gdf: gpd.GeoDataFrame,
    ) -> dict:
        """Extract unique soil classification values from attribute columns.

        Identifies NBSS&LUP classification columns and returns their unique
        values for understanding the soil taxonomy and properties available.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Soil data GeoDataFrame.

        Returns
        -------
        dict
            Classification categories and their unique values.
        """
        classifications: dict[str, list[str]] = {}

        # Map of classification category to column patterns
        category_patterns = {
            "soil_order": ["Taxa_D_T", "Taxa_SD_T"],
            "soil_depth": ["Depth_D_T", "Depth_SD_T"],
            "soil_texture": ["Stex_D_T", "Stex_SD_T", "Prtsz_D_IT", "Prtsz_SD_T"],
            "soil_drainage": ["Drain_D_T", "Drain_SD_T"],
            "soil_ph": ["pH_D_T", "pH_SD_T"],
            "soil_erosion": ["Eros_D_T", "Eros_SD_T"],
            "soil_slope": ["Slope_D_T", "Slop_SD_T"],
            "soil_salinity": ["Salin_D_T", "Salin_SD_T"],
            "soil_sodicity": ["Sodi_D_T", "Sodi_SD_T"],
            "soil_parent_material": ["Pmat_D_T", "Pmat_SD_T"],
            "soil_temperature": ["Temp_D_T", "Temp_SD_T"],
            "soil_stoniness": ["Stoni_D_T", "Ston_SD_T"],
            "soil_flooding": ["Flood_D_T", "Flood_SD_T"],
            "soil_mineralogy": ["Miner_D_T", "Miner_SD_T"],
            "groundwater": ["Gwat_D_T", "Gwat_SD_T"],
        }

        for category, columns in category_patterns.items():
            values = set()
            for col in columns:
                if col in gdf.columns:
                    unique = gdf[col].dropna().unique()
                    values.update(str(v) for v in unique)
            if values:
                classifications[category] = sorted(values)

        return classifications

    # ------------------------------------------------------------------
    # Acquisition guidance
    # ------------------------------------------------------------------

    def get_data_dir(self) -> Path:
        """Return the data directory path."""
        return self.data_dir

    def get_acquisition_checklist(self) -> dict:
        """Return a checklist for obtaining NBSS&LUP soil data.

        Since direct automated download is not implemented (access may
        require manual registration or formal request), this provides
        the steps needed to acquire the data.

        Returns
        -------
        dict
            Acquisition checklist with steps, contacts, and notes.
        """
        return {
            "source": "NBSS&LUP (ICAR) - Bhoomi Geoportal",
            "portal_url": "https://bhoomigeoportal-nbsslup.in/",
            "contact_email": "director-nbsslup@icar.org.in",
            "alternate_email": "director.nbsslupngp@gmail.com",
            "steps": [
                "1. Visit the Bhoomi Geoportal at https://bhoomigeoportal-nbsslup.in/",
                "2. Navigate to Soils section and select the desired scale:",
                "   - Soil Resource Database 1:250K (national coverage)",
                "   - Soil Resource Database 1:50K (50 districts)",
                "   - Soil Resource Database 1:10K (146 blocks)",
                "   - INSG (Indian National Soil Grid) raster grid",
                "3. Register on the portal if required for download access",
                "4. Or submit a formal data request to: director-nbsslup@icar.org.in",
                "5. Download shapefile (.shp) or GeoPackage (.gpkg) files",
                "6. Place downloaded files in data/raw/nbss_lup/",
                "7. Use SoilClient.ingest_file() to load the data",
            ],
            "available_attributes": [
                "Soil taxonomy (order, suborder, great group, subgroup)",
                "Soil depth class (shallow, moderately deep, deep, very deep)",
                "Soil texture class (clayey, loamy, sandy)",
                "Soil pH class (acidic, neutral, alkaline)",
                "Soil drainage class (poor, moderate, well, excessively)",
                "Soil erosion class (slight, moderate, severe)",
                "Soil slope class",
                "Soil salinity class",
                "Soil sodicity class",
                "Parent material",
                "Soil temperature regime",
                "Stoniness and flooding hazard",
                "Polygon area (hectares)",
            ],
            "not_directly_available": [
                "Infiltration rate (mm/hr or mm/day) - must be estimated",
                "Hydraulic conductivity - must be estimated",
                "Available water capacity (from INSG raster if available)",
                "Bulk density - not in standard soil map",
            ],
            "notes": [
                "No scraping of restricted websites or bypassing access controls.",
                "Some data available on payment basis - contact NBSS&LUP.",
                "CRS: EPSG:4326 for the 1:250K GeoParquet dataset.",
                "Infiltration estimates require pedotransfer functions with "
                "authoritative hydrological references.",
            ],
        }
