"""NBSS&LUP (ICAR) soil data processor.

Processes NBSS&LUP soil data from GeoDataFrames, producing:
- Soil property interpretation tables
- Spatial clipping and rasterization
- CRS alignment to project default (EPSG:4326)
- Soil class mapping for hydrological modelling

CRITICAL DISTINCTION - Infiltration:
The NBSS&LUP soil map provides SOIL CLASSIFICATION attributes (texture class,
depth class, drainage class, etc.) but does NOT provide direct infiltration
rates (mm/hr or mm/day). Infiltration must be estimated using pedotransfer
functions or lookup tables with authoritative hydrological references.

Raw soil values are never modified. Missing attributes are identified but
not interpolated. All processed outputs go to data/processed/nbss_lup/.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import geopandas as gpd
import numpy as np
import pandas as pd
import xarray as xr

from src.utils.logging_config import get_logger
from src.utils.metadata import DatasetMetadata, DatasetMetadataRegistry, utc_now_iso
from src.utils.path_manager import PROCESSED_DIR, RAW_DIR, ensure_directory


class SoilProcessorError(Exception):
    """Base exception for soil processor errors."""


class SoilProcessor:
    """Processes NBSS&LUP soil data.

    Parameters
    ----------
    client : SoilClient, optional
        SoilClient instance. If None, a new client is created.
    output_dir : str or Path, optional
        Directory for processed outputs. Defaults to data/processed/nbss_lup/.
    target_crs : str, optional
        Target CRS for all outputs. Defaults to EPSG:4326.
    """

    def __init__(
        self,
        client: Optional["SoilClient"] = None,
        output_dir: Optional[str | Path] = None,
        target_crs: str = "EPSG:4326",
    ) -> None:
        from src.data_acquisition.soil_client import SoilClient

        self.logger = get_logger(__name__)

        if client is None:
            self.client = SoilClient()
        else:
            self.client = client

        if output_dir is None:
            self.output_dir = PROCESSED_DIR / "nbss_lup"
        else:
            self.output_dir = Path(output_dir)

        self.target_crs = target_crs
        ensure_directory(self.output_dir)
        self._registry = DatasetMetadataRegistry(self.output_dir)

        self.logger.info(
            "SoilProcessor initialized: output_dir=%s, target_crs=%s",
            self.output_dir,
            self.target_crs,
        )

    # ------------------------------------------------------------------
    # Load from client
    # ------------------------------------------------------------------

    def load_from_client(
        self,
        file_path: str | Path,
        layer: Optional[str] = None,
    ) -> gpd.GeoDataFrame:
        """Load soil data from a file via SoilClient.

        Parameters
        ----------
        file_path : str or Path
            Path to the soil data file.
        layer : str, optional
            Layer name for GeoPackage files.

        Returns
        -------
        gpd.GeoDataFrame
            Loaded soil data, reprojected to target CRS if needed.

        Raises
        ------
        SoilProcessorError
            If data cannot be loaded.
        """
        try:
            gdf = self.client.ingest_file(
                file_path, layer=layer, target_crs=self.target_crs
            )
        except Exception as exc:  # noqa: BLE001
            self.logger.error("Failed to load soil data: %s", exc)
            raise SoilProcessorError(
                f"Could not load soil data from {file_path}: {exc}"
            ) from exc

        self.logger.info(
            "Loaded soil data: %d features, CRS=%s",
            len(gdf),
            gdf.crs,
        )
        return gdf

    # ------------------------------------------------------------------
    # Soil property interpretation
    # ------------------------------------------------------------------

    def interpret_soil_properties(self, gdf: gpd.GeoDataFrame) -> pd.DataFrame:
        """Interpret soil properties for hydrological modelling.

        Extracts classification attributes and documents which properties
        are directly available vs. which require estimation.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Soil data GeoDataFrame.

        Returns
        -------
        pd.DataFrame
            Summary table of soil property availability with columns:
            property, available, source_column, notes.
        """
        rows = []

        # Directly available classification attributes
        available_props = {
            "soil_texture_class": (
                ["Stex_D_T", "Stex_SD_T", "Prtsz_D_IT", "Prtsz_SD_T"],
                "Directly available from soil map classification",
            ),
            "soil_depth_class": (
                ["Depth_D_T", "Depth_SD_T"],
                "Directly available from soil map classification",
            ),
            "soil_drainage_class": (
                ["Drain_D_T", "Drain_SD_T"],
                "Directly available from soil map classification",
            ),
            "soil_ph_class": (
                ["pH_D_T", "pH_SD_T"],
                "Directly available from soil map classification",
            ),
            "soil_taxonomy": (
                ["Taxa_D_T", "Taxa_SD_T"],
                "Directly available from soil map classification",
            ),
            "soil_erosion_class": (
                ["Eros_D_T", "Eros_SD_T"],
                "Directly available from soil map classification",
            ),
            "soil_slope_class": (
                ["Slope_D_T", "Slop_SD_T"],
                "Directly available from soil map classification",
            ),
            "soil_salinity_class": (
                ["Salin_D_T", "Salin_SD_T"],
                "Directly available from soil map classification",
            ),
            "parent_material": (
                ["Pmat_D_T", "Pmat_SD_T"],
                "Directly available from soil map classification",
            ),
            "polygon_area_ha": (
                ["Area_ha"],
                "Directly available from soil map",
            ),
        }

        # Properties NOT directly available (require estimation)
        estimated_props = {
            "infiltration_rate_mm_day": (
                None,
                "NOT directly available - must be estimated using "
                "pedotransfer functions or lookup tables with "
                "authoritative hydrological references. Do not "
                "automatically convert texture to infiltration.",
            ),
            "hydraulic_conductivity_mm_day": (
                None,
                "NOT directly available - must be estimated from soil "
                "properties using pedotransfer functions.",
            ),
            "bulk_density_g_cm3": (
                None,
                "NOT directly available in standard NBSS&LUP soil map.",
            ),
            "available_water_capacity_mm": (
                None,
                "May be available from INSG raster grid if downloaded; "
                "otherwise must be estimated.",
            ),
        }

        for prop, (columns, notes) in available_props.items():
            found_cols = [c for c in columns if c in gdf.columns]
            rows.append({
                "property": prop,
                "available": len(found_cols) > 0,
                "source_columns": ", ".join(found_cols) if found_cols else None,
                "notes": notes,
                "estimation_required": False,
            })

        for prop, (columns, notes) in estimated_props.items():
            found_cols = [c for c in (columns or []) if c in gdf.columns]
            rows.append({
                "property": prop,
                "available": len(found_cols) > 0,
                "source_columns": ", ".join(found_cols) if found_cols else None,
                "notes": notes,
                "estimation_required": True,
            })

        result = pd.DataFrame(rows)
        self.logger.info(
            "Soil property interpretation: %d properties, %d available, "
            "%d require estimation",
            len(result),
            int(result["available"].sum()),
            int(result["estimation_required"].sum()),
        )
        return result

    # ------------------------------------------------------------------
    # Soil class mapping for hydrological modelling
    # ------------------------------------------------------------------

    def map_soil_classes_for_runoff(
        self,
        gdf: gpd.GeoDataFrame,
        texture_column: str = "Stex_D_T",
        depth_column: str = "Depth_D_T",
        drainage_column: str = "Drain_D_T",
    ) -> gpd.GeoDataFrame:
        """Map soil classes to runoff-relevant categories.

        Creates a simplified runoff susceptibility classification based on
        soil texture, depth, and drainage. This is a CLASSIFICATION mapping,
        NOT a measured infiltration rate.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Soil data GeoDataFrame.
        texture_column : str
            Column name for soil texture class.
        depth_column : str
            Column name for soil depth class.
        drainage_column : str
            Column name for soil drainage class.

        Returns
        -------
        gpd.GeoDataFrame
            GeoDataFrame with added 'runoff_susceptibility' column.
        """
        gdf = gdf.copy()

        def classify_runoff(row) -> str:
            texture = str(row.get(texture_column, "")).lower()
            depth = str(row.get(depth_column, "")).lower()
            drainage = str(row.get(drainage_column, "")).lower()

            # High runoff susceptibility: clayey, shallow, poorly drained
            high = (
                "clay" in texture
                or "shallow" in depth
                or "very shallow" in depth
                or "poor" in drainage
            )
            # Low runoff susceptibility: sandy, deep, well/excessively drained
            low = (
                "sandy" in texture
                and ("deep" in depth or "very deep" in depth)
                and ("well" in drainage or "excessive" in drainage)
            )

            if high:
                return "high"
            if low:
                return "low"
            return "moderate"

        gdf["runoff_susceptibility"] = gdf.apply(classify_runoff, axis=1)
        gdf["runoff_susceptibility_source"] = (
            "Derived from texture/depth/drainage classes - "
            "classification only, not measured infiltration"
        )

        self.logger.info(
            "Runoff susceptibility mapping complete. Distribution: %s",
            gdf["runoff_susceptibility"].value_counts().to_dict(),
        )
        return gdf

    def map_soil_classes_for_recharge(
        self,
        gdf: gpd.GeoDataFrame,
        texture_column: str = "Stex_D_T",
        depth_column: str = "Depth_D_T",
        drainage_column: str = "Drain_D_T",
    ) -> gpd.GeoDataFrame:
        """Map soil classes to recharge-relevant categories.

        Creates a simplified groundwater recharge suitability classification
        based on soil texture, depth, and drainage. This is a CLASSIFICATION
        mapping, NOT a measured recharge rate.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Soil data GeoDataFrame.
        texture_column : str
            Column name for soil texture class.
        depth_column : str
            Column name for soil depth class.
        drainage_column : str
            Column name for soil drainage class.

        Returns
        -------
        gpd.GeoDataFrame
            GeoDataFrame with added 'recharge_suitability' column.
        """
        gdf = gdf.copy()

        def classify_recharge(row) -> str:
            texture = str(row.get(texture_column, "")).lower()
            depth = str(row.get(depth_column, "")).lower()
            drainage = str(row.get(drainage_column, "")).lower()

            # High recharge suitability: sandy, deep, well/excessively drained
            high = (
                "sandy" in texture
                and ("deep" in depth or "very deep" in depth)
                and ("well" in drainage or "excessive" in drainage)
            )
            # Low recharge suitability: clayey, shallow, poorly drained
            low = (
                "clay" in texture
                or "shallow" in depth
                or "very shallow" in depth
                or "poor" in drainage
            )

            if high:
                return "high"
            if low:
                return "low"
            return "moderate"

        gdf["recharge_suitability"] = gdf.apply(classify_recharge, axis=1)
        gdf["recharge_suitability_source"] = (
            "Derived from texture/depth/drainage classes - "
            "classification only, not measured recharge rate"
        )

        self.logger.info(
            "Recharge suitability mapping complete. Distribution: %s",
            gdf["recharge_suitability"].value_counts().to_dict(),
        )
        return gdf

    # ------------------------------------------------------------------
    # Spatial processing
    # ------------------------------------------------------------------

    def clip_to_study_area(
        self,
        gdf: gpd.GeoDataFrame,
        minx: float,
        miny: float,
        maxx: float,
        maxy: float,
    ) -> gpd.GeoDataFrame:
        """Clip soil data to a study area bounding box.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Soil data GeoDataFrame.
        minx, miny, maxx, maxy : float
            Bounding box in the GeoDataFrame's CRS.

        Returns
        -------
        gpd.GeoDataFrame
            Clipped soil data.
        """
        clipped = self.client.clip_to_bbox(gdf, minx, miny, maxx, maxy)
        self.logger.info(
            "Clipped to study area: %d -> %d features",
            len(gdf),
            len(clipped),
        )
        return clipped

    def validate_crs_consistency(
        self,
        gdf: gpd.GeoDataFrame,
    ) -> dict:
        """Validate that the GeoDataFrame CRS matches the target CRS.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Soil data GeoDataFrame.

        Returns
        -------
        dict
            CRS consistency check results.
        """
        source_crs_str = str(gdf.crs) if gdf.crs is not None else None
        matches = source_crs_str == self.target_crs

        result = {
            "source_crs": source_crs_str,
            "target_crs": self.target_crs,
            "matches": matches,
            "reprojection_needed": not matches,
        }

        if not matches:
            self.logger.warning(
                "CRS mismatch: source=%s, target=%s. Reprojection needed.",
                source_crs_str,
                self.target_crs,
            )
        else:
            self.logger.info("CRS consistent: %s", self.target_crs)

        return result

    # ------------------------------------------------------------------
    # Missing attribute identification
    # ------------------------------------------------------------------

    def identify_missing_attributes(
        self,
        gdf: gpd.GeoDataFrame,
        required_attributes: Optional[list[str]] = None,
    ) -> dict:
        """Identify missing attributes in the soil GeoDataFrame.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Soil data GeoDataFrame.
        required_attributes : list of str, optional
            List of attribute column names expected to be present.
            Defaults to the known NBSS&LUP attribute columns.

        Returns
        -------
        dict
            Missing attribute statistics.
        """
        if required_attributes is None:
            required_attributes = self.client.SOIL_ATTRIBUTE_COLUMNS

        missing = []
        present = []
        for col in required_attributes:
            if col in gdf.columns:
                present.append(col)
            else:
                missing.append(col)

        result = {
            "required_count": len(required_attributes),
            "present_count": len(present),
            "missing_count": len(missing),
            "present_attributes": present,
            "missing_attributes": missing,
            "missing_percentage": float(
                len(missing) / len(required_attributes) * 100
            ),
        }

        self.logger.info(
            "Missing attribute identification: %d/%d present, %d missing",
            len(present),
            len(required_attributes),
            len(missing),
        )
        return result

    # ------------------------------------------------------------------
    # Output
    # ------------------------------------------------------------------

    def save_geopackage(
        self,
        gdf: gpd.GeoDataFrame,
        filename: str,
        processed: bool = True,
    ) -> Path:
        """Save GeoDataFrame to GeoPackage.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Data to save.
        filename : str
            Output filename.
        processed : bool
            If True, save to data/processed/nbss_lup/.
            If False, save to data/raw/nbss_lup/.

        Returns
        -------
        Path
            Path to saved file.
        """
        if processed:
            out_dir = self.output_dir
        else:
            out_dir = RAW_DIR / "nbss_lup"
            ensure_directory(out_dir)

        out_path = out_dir / filename
        gdf.to_file(out_path, driver="GPKG")
        self.logger.info("Saved GeoPackage: %s", out_path)
        return out_path

    def save_csv(
        self,
        gdf: gpd.GeoDataFrame,
        filename: str,
        processed: bool = True,
    ) -> Path:
        """Save attribute table to CSV (geometry excluded).

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Data to save.
        filename : str
            Output filename.
        processed : bool
            If True, save to data/processed/nbss_lup/.

        Returns
        -------
        Path
            Path to saved file.
        """
        if processed:
            out_dir = self.output_dir
        else:
            out_dir = RAW_DIR / "nbss_lup"
            ensure_directory(out_dir)

        out_path = out_dir / filename
        df = gdf.drop(columns="geometry")
        df.to_csv(out_path, index=False)
        self.logger.info("Saved CSV: %s", out_path)
        return out_path

    def to_xarray(
        self,
        gdf: gpd.GeoDataFrame,
        attribute: str,
    ) -> xr.Dataset:
        """Convert a soil attribute column to xarray Dataset.

        This creates a simple point-based xarray representation of a
        soil attribute for future raster alignment.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Soil data GeoDataFrame.
        attribute : str
            Attribute column name to convert.

        Returns
        -------
        xr.Dataset
            Dataset with the attribute as a variable indexed by feature.
        """
        if attribute not in gdf.columns:
            raise SoilProcessorError(
                f"Attribute '{attribute}' not found in GeoDataFrame"
            )

        # Extract centroids for point representation.
        # Reproject to a projected CRS before computing centroids to avoid
        # inaccurate results from geographic (degree) coordinates, then
        # transform back to geographic for storage as lons/lats.
        if gdf.crs is not None and gdf.crs.is_geographic:
            # Select a UTM zone based on the data's mean longitude
            # Use total_bounds instead of centroids to avoid geographic-CRS
            # centroid computation warnings.
            bounds = gdf.total_bounds  # [minx, miny, maxx, maxy]
            mean_lon = (bounds[0] + bounds[2]) / 2.0
            utm_zone = int((mean_lon + 180) / 6) + 1
            utm_zone = max(1, min(60, utm_zone))
            utm_crs = f"EPSG:326{utm_zone:02d}"
            gdf_for_centroid = gdf.to_crs(utm_crs)
        else:
            gdf_for_centroid = gdf

        centroids = gdf_for_centroid.geometry.centroid

        # Transform centroids back to the original CRS for lons/lats storage
        if gdf.crs is not None and gdf.crs.is_geographic:
            centroids = centroids.to_crs(gdf.crs)

        lons = np.asarray(centroids.x.values, dtype=float)
        lats = np.asarray(centroids.y.values, dtype=float)
        values = np.asarray(gdf[attribute].values)

        # Convert string/object arrays to numpy str array for xarray compatibility
        if values.dtype == object or str(values.dtype).startswith("string"):
            values = np.array([str(v) if v is not None and pd.notna(v) else "" for v in values])

        ds = xr.Dataset(
            {
                attribute: (["feature"], values),
            },
            coords={
                "feature": np.arange(len(gdf)),
                "lon": (["feature"], lons),
                "lat": (["feature"], lats),
            },
        )
        ds.attrs = {
            "source": "NBSS&LUP (ICAR)",
            "crs": str(gdf.crs) if gdf.crs else "unknown",
            "attribute": attribute,
        }
        return ds

    def save_netcdf(
        self,
        ds: xr.Dataset,
        filename: str,
        processed: bool = True,
    ) -> Path:
        """Save xarray Dataset to NetCDF.

        Parameters
        ----------
        ds : xr.Dataset
            Dataset to save.
        filename : str
            Output filename.
        processed : bool
            If True, save to data/processed/nbss_lup/.

        Returns
        -------
        Path
            Path to saved file.
        """
        if processed:
            out_dir = self.output_dir
        else:
            out_dir = RAW_DIR / "nbss_lup"
            ensure_directory(out_dir)

        out_path = out_dir / filename
        ds.to_netcdf(out_path)
        self.logger.info("Saved NetCDF: %s", out_path)
        return out_path

    # ------------------------------------------------------------------
    # Metadata
    # ------------------------------------------------------------------

    def create_metadata(
        self,
        file_path: str | Path,
        source: str = "NBSS&LUP (ICAR)",
        dataset_name: str = "NBSS&LUP soil resource database",
        time_coverage_start: Optional[str] = None,
        time_coverage_end: Optional[str] = None,
        spatial_resolution: str = "1:250,000 scale",
        temporal_resolution: str = "static",
        units: Optional[str] = None,
        crs: str = "EPSG:4326",
        file_format: str = "GeoPackage",
        geographic_coverage: str = "India",
        access_method: str = "manual download from Bhoomi Geoportal",
        licensing: Optional[str] = None,
        missing_value_info: Optional[dict] = None,
        processing_history: Optional[list] = None,
        attributes: Optional[list] = None,
        notes: Optional[str] = None,
    ) -> DatasetMetadata:
        """Create a DatasetMetadata record for a soil dataset.

        Parameters
        ----------
        file_path : str or Path
            Path to the dataset file.
        source : str
            Original data source.
        dataset_name : str
            Name of the dataset.
        time_coverage_start : str, optional
            Start of time coverage (ISO-8601).
        time_coverage_end : str, optional
            End of time coverage (ISO-8601).
        spatial_resolution : str
            Spatial resolution (e.g., "1:250,000 scale").
        temporal_resolution : str
            Temporal resolution (typically "static" for soil maps).
        units : str, optional
            Physical units (classification attributes are unitless).
        crs : str
            Coordinate reference system.
        file_format : str
            File format.
        geographic_coverage : str
            Geographic coverage.
        access_method : str
            How the data was accessed.
        licensing : str, optional
            Licensing information.
        missing_value_info : dict, optional
            Missing value statistics.
        processing_history : list, optional
            Processing history entries.
        attributes : list, optional
            List of attribute column names.
        notes : str, optional
            Additional notes.

        Returns
        -------
        DatasetMetadata
            The created metadata record.
        """
        meta = DatasetMetadata(
            source=source,
            download_date=utc_now_iso(),
            format=file_format,
            units=units or "unitless (classification)",
            crs=crs,
            resolution=spatial_resolution,
            geographic_coverage=geographic_coverage,
            temporal_resolution=temporal_resolution,
            access_method=access_method,
            licensing=licensing,
            file_path=str(file_path),
            spatial_resolution=spatial_resolution,
            notes=(
                f"Dataset: {dataset_name}; "
                f"Time coverage: {time_coverage_start} to {time_coverage_end}; "
                f"Attributes: {attributes}; "
                f"Missing value info: {missing_value_info}; "
                f"Processing history: {processing_history}; "
                f"Notes: {notes or ''}"
                "\nIMPORTANT: Soil map provides classification attributes "
                "(texture, depth, drainage classes) but NOT direct "
                "infiltration rates. Infiltration must be estimated using "
                "pedotransfer functions with authoritative references."
            ),
            raw_file=not str(file_path).startswith(str(self.output_dir)),
        )
        return meta

    def save_metadata(self, file_path: str | Path, metadata: DatasetMetadata) -> Path:
        """Save metadata alongside a dataset file.

        Parameters
        ----------
        file_path : str or Path
            Path to the dataset file.
        metadata : DatasetMetadata
            Metadata to save.

        Returns
        -------
        Path
            Path to the written metadata file.
        """
        return self._registry.save_metadata(file_path, metadata)
