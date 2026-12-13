"""Bhuvan NRSC (ISRO) land use/land cover data processor.

Processes Bhuvan LULC GeoTIFF data into xarray/pandas formats, preserving
original classification values and documenting their meanings.

CRITICAL DISTINCTION - Classification only:
Bhuvan LULC provides LAND USE/LAND COVER CLASSIFICATION (built-up, forest,
agriculture, water body, wasteland, etc.) - it does NOT provide infiltration
rates or soil properties directly. Classification codes must be preserved as-is
from the source legend.

Raw LULC values are never modified. Missing values (class 99 = No Data) are
identified but not interpolated. All processed outputs go to
data/processed/bhuvan/.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
import xarray as xr

from src.utils.logging_config import get_logger
from src.utils.metadata import DatasetMetadata, DatasetMetadataRegistry, utc_now_iso
from src.utils.path_manager import PROCESSED_DIR, RAW_DIR, ensure_directory


class BhuvanProcessorError(Exception):
    """Base exception for Bhuvan processor errors."""


class BhuvanProcessor:
    """Processes Bhuvan NRSC LULC data.

    Parameters
    ----------
    client : BhuvanClient, optional
        BhuvanClient instance. If None, a new client is created.
    output_dir : str or Path, optional
        Directory for processed outputs. Defaults to data/processed/bhuvan/.
    """

    # Standard Bhuvan LULC class codes (from source legend)
    # These are preserved as-is from the Bhuvan source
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

    # Hydrological relevance grouping (for analysis, not modification)
    # Groups LULC classes by their hydrological behavior
    HYDROLOGICAL_GROUPS = {
        "water_bodies": [14, 15, 16],
        "forest": [7, 8, 9, 10],
        "agriculture": [2, 3, 4, 5, 6],
        "built_up": [1],
        "wasteland_barren": [12],
        "grazing": [11],
        "snow_glacier": [13],
        "no_data": [99],
    }

    def __init__(
        self,
        client: Optional["BhuvanClient"] = None,
        output_dir: Optional[str | Path] = None,
    ) -> None:
        from src.data_acquisition.bhuvan_client import BhuvanClient

        self.logger = get_logger(__name__)

        if client is None:
            self.client = BhuvanClient()
        else:
            self.client = client

        if output_dir is None:
            self.output_dir = PROCESSED_DIR / "bhuvan"
        else:
            self.output_dir = Path(output_dir)

        ensure_directory(self.output_dir)
        self._registry = DatasetMetadataRegistry(self.output_dir)

        self.logger.info(
            "BhuvanProcessor initialized: output_dir=%s", self.output_dir
        )

    # ------------------------------------------------------------------
    # Load from client / file
    # ------------------------------------------------------------------

    def load_from_client(
        self,
        state_code: str,
        period: str,
        scale: str = "50K",
        bbox: Optional[tuple[float, float, float, float]] = None,
        use_cached: bool = True,
    ) -> xr.Dataset:
        """Load Bhuvan LULC data via the client.

        Parameters
        ----------
        state_code : str
            2-letter Indian state code.
        period : str
            LULC period.
        scale : str
            LULC scale: '50K' or '250K'.
        bbox : tuple of float, optional
            Bounding box (minx, miny, maxx, maxy) in EPSG:4326.
        use_cached : bool
            If True, use cached response if available.

        Returns
        -------
        xr.Dataset
            LULC dataset with class codes preserved.

        Raises
        ------
        BhuvanProcessorError
            If data cannot be loaded.
        """
        if bbox is None:
            # Default to a reasonable study area bbox (will be overridden)
            bbox = (73.0, 26.0, 73.2, 26.2)

        try:
            tif_bytes = self.client.download_lulc_geotiff(
                state_code=state_code,
                period=period,
                scale=scale,
                bbox=bbox,
                cache=use_cached,
            )
        except Exception as exc:  # noqa: BLE001
            self.logger.error("Failed to download Bhuvan LULC: %s", exc)
            raise BhuvanProcessorError(
                f"Could not load Bhuvan LULC data: {exc}"
            ) from exc

        try:
            from io import BytesIO
            from rasterio.memory import MemoryFile

            with MemoryFile(BytesIO(tif_bytes)) as memfile:
                with memfile.open(driver="GTiff") as ds:
                    ds_xarray = xr.open_rasterio(ds).load()
        except Exception as exc:  # noqa: BLE001
            self.logger.error("Failed to open Bhuvan GeoTIFF: %s", exc)
            raise BhuvanProcessorError(
                f"Could not open Bhuvan LULC GeoTIFF: {exc}"
            ) from exc

        # Rename the first band to 'lulc_class' for clarity
        band_names = list(ds_xarray.data_vars)
        if band_names:
            first_band = band_names[0]
            ds_xarray = ds_xarray.rename({first_band: "lulc_class"})

        # Add metadata attributes
        ds_xarray["lulc_class"].attrs["units"] = "class_code"
        ds_xarray["lulc_class"].attrs["long_name"] = "Bhuvan LULC class code"
        ds_xarray["lulc_class"].attrs["source"] = "Bhuvan NRSC (ISRO)"
        ds_xarray["lulc_class"].attrs["scale"] = scale
        ds_xarray["lulc_class"].attrs["period"] = period
        ds_xarray.attrs["crs"] = "EPSG:4326"
        ds_xarray.attrs["spatial_resolution"] = (
            "25m" if scale == "50K" else "250m"
        )
        ds_xarray.attrs["temporal_resolution"] = "periodic"

        # Add processing history
        processing = ds_xarray.attrs.get("processing_history", [])
        processing.append(
            {
                "step": "load_from_client",
                "timestamp": utc_now_iso(),
                "state_code": state_code,
                "period": period,
                "scale": scale,
                "bbox": bbox,
                "description": "Loaded Bhuvan LULC data via WMS GetMap",
            }
        )
        ds_xarray.attrs["processing_history"] = processing

        self.logger.info(
            "Loaded Bhuvan LULC: shape=%s, classes=%s",
            dict(ds_xarray.sizes),
            sorted(ds_xarray["lulc_class"].dropna().unique().tolist()),
        )

        return ds_xarray

    # ------------------------------------------------------------------
    # Classification preservation
    # ------------------------------------------------------------------

    def preserve_classification_codes(
        self,
        ds: xr.Dataset,
    ) -> xr.Dataset:
        """Ensure LULC classification codes are preserved as integers.

        Parameters
        ----------
        ds : xr.Dataset
            LULC dataset.

        Returns
        -------
        xr.Dataset
            Dataset with class codes preserved as integers.
        """
        if "lulc_class" not in ds.data_vars:
            raise BhuvanProcessorError(
                "Dataset must contain 'lulc_class' variable"
            )

        ds = ds.copy()
        ds["lulc_class"] = ds["lulc_class"].astype("int32")
        ds["lulc_class"].attrs["class_codes_preserved"] = True
        ds["lulc_class"].attrs[
            "class_code_meaning"
        ] = "Integer class codes from Bhuvan LULC legend - see DEFAULT_LULC_CLASSES"

        self.logger.info("Classification codes preserved as int32")
        return ds

    # ------------------------------------------------------------------
    # Missing value identification
    # ------------------------------------------------------------------

    def identify_missing(self, ds: xr.Dataset) -> dict:
        """Identify missing/no-data values in the LULC dataset.

        Class 99 = No Data in Bhuvan LULC legend.

        Parameters
        ----------
        ds : xr.Dataset
            LULC dataset.

        Returns
        -------
        dict
            Missing value statistics including class 99 count.
        """
        if "lulc_class" not in ds.data_vars:
            raise BhuvanProcessorError(
                "Dataset must contain 'lulc_class' variable"
            )

        lulc = ds["lulc_class"]
        total = lulc.size

        # Count class 99 (No Data) as missing
        no_data_mask = lulc == 99
        missing_count = int(no_data_mask.sum().values)
        missing_pct = float(missing_count / total * 100) if total > 0 else 0.0

        # Count NaN values
        nan_count = int(lulc.isnull().sum().values)

        # Class distribution
        unique_vals, counts = np.unique(
            lulc.values[~np.isnan(lulc.values)], return_counts=True
        )
        class_distribution = {
            int(val): int(count) for val, count in zip(unique_vals, counts)
        }

        stats = {
            "total_cells": total,
            "missing_cells_no_data_class_99": missing_count,
            "missing_cells_nan": nan_count,
            "missing_percentage": missing_pct,
            "class_distribution": class_distribution,
            "no_data_class_code": 99,
            "no_data_class_name": "No Data",
        }

        self.logger.info(
            "Missing value identification: %d/%d cells are No Data (class 99)",
            missing_count,
            total,
        )
        return stats

    # ------------------------------------------------------------------
    # Class to name mapping
    # ------------------------------------------------------------------

    def class_code_to_name(
        self,
        class_code: int,
        custom_classes: Optional[dict[int, str]] = None,
    ) -> str:
        """Convert a LULC class code to its name.

        Parameters
        ----------
        class_code : int
            LULC class code.
        custom_classes : dict, optional
            Custom class code mapping. If None, uses DEFAULT_LULC_CLASSES.

        Returns
        -------
        str
            Class name.
        """
        classes = custom_classes or self.DEFAULT_LULC_CLASSES
        return classes.get(class_code, f"Unknown ({class_code})")

    def add_class_names(
        self,
        ds: xr.Dataset,
    ) -> xr.Dataset:
        """Add class name coordinates to the dataset.

        Parameters
        ----------
        ds : xr.Dataset
            LULC dataset.

        Returns
        -------
        xr.Dataset
            Dataset with class name mapping added as attributes.
        """
        if "lulc_class" not in ds.data_vars:
            raise BhuvanProcessorError(
                "Dataset must contain 'lulc_class' variable"
            )

        ds = ds.copy()
        ds["lulc_class"].attrs["class_code_mapping"] = str(
            self.DEFAULT_LULC_CLASSES
        )
        ds.attrs["lulc_class_codes"] = str(self.DEFAULT_LULC_CLASSES)

        self.logger.info("Class name mapping added to dataset attributes")
        return ds

    # ------------------------------------------------------------------
    # Hydrological grouping (for analysis only)
    # ------------------------------------------------------------------

    def group_by_hydrological_relevance(
        self,
        ds: xr.Dataset,
    ) -> xr.Dataset:
        """Group LULC classes by hydrological relevance.

        Creates a new variable 'hydro_group' that groups class codes into
        hydrologically meaningful categories. This is for ANALYSIS ONLY -
        original class codes are preserved.

        Parameters
        ----------
        ds : xr.Dataset
            LULC dataset.

        Returns
        -------
        xr.Dataset
            Dataset with added 'hydro_group' variable.
        """
        if "lulc_class" not in ds.data_vars:
            raise BhuvanProcessorError(
                "Dataset must contain 'lulc_class' variable"
            )

        ds = ds.copy()

        # Build mapping from class code to hydro group
        code_to_group = {}
        for group, codes in self.HYDROLOGICAL_GROUPS.items():
            for code in codes:
                code_to_group[code] = group

        # Map class codes to hydro groups
        lulc_values = ds["lulc_class"].values
        hydro_values = np.full_like(lulc_values, "no_data", dtype="<U20")
        for code, group in code_to_group.items():
            hydro_values[lulc_values == code] = group

        ds["hydro_group"] = (ds["lulc_class"].dims, hydro_values)
        ds["hydro_group"].attrs["units"] = "category"
        ds["hydro_group"].attrs[
            "long_name"
        ] = "Hydrological relevance group (derived from LULC class)"
        ds["hydro_group"].attrs[
            "source"
        ] = "Derived from Bhuvan LULC class codes - analysis only"

        self.logger.info(
            "Hydrological grouping added. Groups: %s",
            list(self.HYDROLOGICAL_GROUPS.keys()),
        )
        return ds

    # ------------------------------------------------------------------
    # Spatial alignment with other datasets
    # ------------------------------------------------------------------

    def align_to_reference(
        self,
        ds: xr.Dataset,
        reference_ds: xr.Dataset,
    ) -> xr.Dataset:
        """Align LULC dataset to a reference dataset's spatial grid.

        Uses nearest-neighbor resampling to preserve classification codes
        (categorical data should not be interpolated).

        Parameters
        ----------
        ds : xr.Dataset
            LULC dataset to align.
        reference_ds : xr.Dataset
            Reference dataset with target spatial grid.

        Returns
        -------
        xr.Dataset
            Aligned LULC dataset.
        """
        if "lulc_class" not in ds.data_vars:
            raise BhuvanProcessorError(
                "Dataset must contain 'lulc_class' variable"
            )

        # Get reference spatial coordinates
        ref_lat = reference_ds["lat"].values if "lat" in reference_ds.coords else None
        ref_lon = reference_ds["lon"].values if "lon" in reference_ds.coords else None
        ref_y = reference_ds["y"].values if "y" in reference_ds.coords else None
        ref_x = reference_ds["x"].values if "x" in reference_ds.coords else None

        # Determine target coordinates
        target_coords = {}
        if ref_lat is not None and ref_lon is not None:
            target_coords = {"lat": ref_lat, "lon": ref_lon}
        elif ref_y is not None and ref_x is not None:
            target_coords = {"y": ref_y, "x": ref_x}
        else:
            self.logger.warning(
                "No spatial coordinates found in reference dataset; "
                "skipping alignment"
            )
            return ds

        # Interpolate using nearest-neighbor to preserve class codes
        aligned = ds.interp(
            target_coords,
            method="nearest",
        )

        self.logger.info(
            "LULC dataset aligned to reference grid using nearest-neighbor"
        )
        return aligned

    # ------------------------------------------------------------------
    # Output
    # ------------------------------------------------------------------

    def save_netcdf(
        self,
        ds: xr.Dataset,
        filename: str,
        processed: bool = True,
    ) -> Path:
        """Save dataset to NetCDF.

        Parameters
        ----------
        ds : xr.Dataset
            Dataset to save.
        filename : str
            Output filename.
        processed : bool
            If True, save to data/processed/bhuvan/.
            If False, save to data/raw/bhuvan/.

        Returns
        -------
        Path
            Path to saved file.
        """
        if processed:
            out_dir = self.output_dir
        else:
            out_dir = RAW_DIR / "bhuvan"
            ensure_directory(out_dir)

        out_path = out_dir / filename
        ds.to_netcdf(out_path)
        self.logger.info("Saved NetCDF: %s", out_path)
        return out_path

    def save_geotiff(
        self,
        ds: xr.Dataset,
        filename: str,
        processed: bool = True,
    ) -> Path:
        """Save LULC class band to GeoTIFF.

        Parameters
        ----------
        ds : xr.Dataset
            Dataset with 'lulc_class' variable.
        filename : str
            Output filename.
        processed : bool
            If True, save to data/processed/bhuvan/.

        Returns
        -------
        Path
            Path to saved file.
        """
        if processed:
            out_dir = self.output_dir
        else:
            out_dir = RAW_DIR / "bhuvan"
            ensure_directory(out_dir)

        import rasterio
        from rasterio.transform import from_bounds

        if "lulc_class" not in ds.data_vars:
            raise BhuvanProcessorError(
                "Dataset must contain 'lulc_class' variable"
            )

        lulc_2d = ds["lulc_class"].values
        lats = ds["lat"].values if "lat" in ds.coords else ds["y"].values
        lons = ds["lon"].values if "lon" in ds.coords else ds["x"].values

        lat_res = abs(float(lats[1] - lats[0])) if len(lats) > 1 else 0.00025
        lon_res = abs(float(lons[1] - lons[0])) if len(lons) > 1 else 0.00025

        transform = from_bounds(
            float(lons.min()) - lon_res / 2,
            float(lats.min()) - lat_res / 2,
            float(lons.max()) + lon_res / 2,
            float(lats.max()) + lat_res / 2,
            len(lons),
            len(lats),
        )

        out_path = out_dir / filename
        with rasterio.open(
            out_path,
            "w",
            driver="GTiff",
            height=lulc_2d.shape[0],
            width=lulc_2d.shape[1],
            count=1,
            dtype=lulc_2d.dtype,
            crs="EPSG:4326",
            transform=transform,
            nodata=99,
        ) as dst:
            dst.write(lulc_2d.astype("int32"), 1)

        self.logger.info("Saved GeoTIFF: %s", out_path)
        return out_path

    # ------------------------------------------------------------------
    # Metadata
    # ------------------------------------------------------------------

    def create_metadata(
        self,
        file_path: str | Path,
        source: str = "Bhuvan NRSC (ISRO)",
        dataset_name: str = "Bhuvan LULC (Land Use Land Cover)",
        time_coverage_start: Optional[str] = None,
        time_coverage_end: Optional[str] = None,
        spatial_resolution: str = "25m (1:50,000)",
        temporal_resolution: str = "periodic",
        units: str = "class_code",
        crs: str = "EPSG:4326",
        file_format: str = "NetCDF",
        geographic_coverage: str = "India",
        access_method: str = "Bhuvan WMS GetMap",
        api_endpoint: Optional[str] = None,
        licensing: Optional[str] = None,
        missing_value_info: Optional[dict] = None,
        processing_history: Optional[list] = None,
        state_code: Optional[str] = None,
        period: Optional[str] = None,
        scale: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> DatasetMetadata:
        """Create a DatasetMetadata record for a Bhuvan LULC dataset.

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
            Spatial resolution.
        temporal_resolution : str
            Temporal resolution.
        units : str
            Physical units (class_code for LULC).
        crs : str
            Coordinate reference system.
        file_format : str
            File format.
        geographic_coverage : str
            Geographic coverage.
        access_method : str
            How the data was accessed.
        api_endpoint : str, optional
            Bhuvan WMS API endpoint.
        licensing : str, optional
            Licensing information.
        missing_value_info : dict, optional
            Missing value statistics.
        processing_history : list, optional
            Processing history entries.
        state_code : str, optional
            Indian state code.
        period : str, optional
            LULC period.
        scale : str, optional
            LULC scale.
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
            units=units,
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
                f"State: {state_code or 'N/A'}; "
                f"Period: {period or 'N/A'}; "
                f"Scale: {scale or 'N/A'}; "
                f"Time coverage: {time_coverage_start} to {time_coverage_end}; "
                f"Classification codes preserved from Bhuvan LULC legend; "
                f"Missing value info: {missing_value_info}; "
                f"Processing history: {processing_history}; "
                f"Notes: {notes or ''}"
                "\nIMPORTANT: Bhuvan LULC provides land use/land cover "
                "classification only. It does NOT provide infiltration rates, "
                "soil properties, or terrain elevation. Class 99 = No Data."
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
