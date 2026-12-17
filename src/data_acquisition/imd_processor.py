"""IMD rainfall data processor.

Reads IMD gridded daily rainfall data from an IMDClient or local files,
converts to xarray, and produces daily, monthly, and annual aggregations.
Supports spatial subsetting and missing-value identification.

IMPORTANT: Raw rainfall values are never modified during ingestion.
Missing values are identified but not interpolated. All processed
outputs go to data/processed/imd/. Raw downloads stay in data/raw/imd/.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
import xarray as xr

from src.utils.logging_config import get_logger
from src.utils.metadata import DatasetMetadata, DatasetMetadataRegistry, utc_now_iso
from src.utils.path_manager import (
    DATA_DIR,
    PROCESSED_DIR,
    RAW_DIR,
    ensure_directory,
    outputs_path,
)


class IMDProcessorError(Exception):
    """Base exception for IMD processor errors."""


class IMDProcessor:
    """Processes IMD gridded daily rainfall data.

    Parameters
    ----------
    client : IMDClient, optional
        IMDClient instance for accessing data. If None, a new client is created.
    output_dir : str or Path, optional
        Directory for processed outputs. Defaults to data/processed/imd/.
    """

    def __init__(
        self,
        client: Optional["IMDClient"] = None,
        output_dir: Optional[str | Path] = None,
    ) -> None:
        from src.data_acquisition.imd_client import IMDClient

        self.logger = get_logger(__name__)

        if client is None:
            self.client = IMDClient()
        else:
            self.client = client

        if output_dir is None:
            self.output_dir = PROCESSED_DIR / "imd"
        else:
            self.output_dir = Path(output_dir)

        ensure_directory(self.output_dir)
        self._registry = DatasetMetadataRegistry(self.output_dir)

        self.logger.info(
            "IMDProcessor initialized: output_dir=%s", self.output_dir
        )

    # ------------------------------------------------------------------
    # Load from IMD client
    # ------------------------------------------------------------------

    def load_from_client(
        self,
        start_year: int,
        end_year: int,
        use_local: bool = True,
        download_if_missing: bool = False,
    ) -> xr.Dataset:
        """Load IMD rainfall data as an xarray Dataset.

        Parameters
        ----------
        start_year : int
            Starting year.
        end_year : int
            Ending year.
        use_local : bool
            If True, try local files first via imdlib.open_data.
        download_if_missing : bool
            If True and local files are missing, attempt server download
            via imdlib.get_data.

        Returns
        -------
        xr.Dataset
            Rainfall dataset with dimensions (time, lat, lon) and
            variable 'rainfall' in mm/day. Missing values are NaN.

        Raises
        ------
        IMDProcessorError
            If data cannot be loaded from any source.
        """
        imd_obj = None
        source = None

        if use_local:
            try:
                imd_obj = self.client.open_local(start_year, end_year)
                source = "local"
                self.logger.info("Loaded IMD data from local files")
            except Exception as exc:  # noqa: BLE001
                self.logger.warning(
                    "Local IMD load failed: %s; download_if_missing=%s",
                    exc,
                    download_if_missing,
                )

        if imd_obj is None and download_if_missing:
            try:
                imd_obj = self.client.download(start_year, end_year)
                source = "server"
                self.logger.info("Loaded IMD data from server download")
            except Exception as exc:  # noqa: BLE001
                self.logger.error("Server IMD download failed: %s", exc)

        if imd_obj is None:
            raise IMDProcessorError(
                f"Could not load IMD rainfall data for years {start_year}-{end_year}. "
                "No local files found and server download not available or disabled."
            )

        ds = imd_obj.get_xarray()
        self.logger.info(
            "Converted IMD data to xarray: shape=%s, variables=%s",
            dict(ds.sizes),
            list(ds.data_vars),
        )

        # Rename variable to 'rainfall' if needed
        if "rain" in ds.data_vars:
            ds = ds.rename({"rain": "rainfall"})
        elif "rainfall" not in ds.data_vars:
            # Try the first data variable
            first_var = list(ds.data_vars)[0]
            ds = ds.rename({first_var: "rainfall"})

        # Ensure units attribute
        ds["rainfall"].attrs["units"] = "mm/day"
        ds["rainfall"].attrs["long_name"] = "Daily rainfall"
        ds["rainfall"].attrs["source"] = "IMD gridded rainfall"
        ds.attrs["crs"] = "EPSG:4326"
        ds.attrs["spatial_resolution"] = "0.25 degree"
        ds.attrs["temporal_resolution"] = "daily"

        # Add processing history
        processing = ds.attrs.get("processing_history", [])
        processing.append(
            {
                "step": "load_from_client",
                "timestamp": utc_now_iso(),
                "start_year": start_year,
                "end_year": end_year,
                "source": source,
                "description": "Loaded IMD gridded rainfall data",
            }
        )
        ds.attrs["processing_history"] = processing

        return ds

    # ------------------------------------------------------------------
    # Aggregations
    # ------------------------------------------------------------------

    def daily_rainfall(self, ds: xr.Dataset) -> xr.Dataset:
        """Return daily rainfall data (already daily from IMD).

        Parameters
        ----------
        ds : xr.Dataset
            Rainfall dataset with 'rainfall' variable.

        Returns
        -------
        xr.Dataset
            Daily rainfall dataset.
        """
        if "rainfall" not in ds.data_vars:
            raise IMDProcessorError("Dataset must contain 'rainfall' variable")
        return ds

    def monthly_rainfall(self, ds: xr.Dataset) -> xr.Dataset:
        """Aggregate daily rainfall to monthly totals.

        Parameters
        ----------
        ds : xr.Dataset
            Daily rainfall dataset.

        Returns
        -------
        xr.Dataset
            Monthly rainfall totals in mm/month.
        """
        if "rainfall" not in ds.data_vars:
            raise IMDProcessorError("Dataset must contain 'rainfall' variable")

        monthly = ds["rainfall"].resample(time="1ME").sum(skipna=False)
        monthly = monthly.rename("rainfall")
        monthly.attrs["units"] = "mm/month"
        monthly.attrs["long_name"] = "Monthly total rainfall"
        monthly.attrs["source"] = "IMD gridded rainfall (aggregated from daily)"

        result = monthly.to_dataset(name="rainfall")
        result.attrs = ds.attrs.copy()
        processing = result.attrs.get("processing_history", [])
        processing.append(
            {
                "step": "monthly_rainfall",
                "timestamp": utc_now_iso(),
                "description": "Aggregated daily rainfall to monthly totals (mm/month)",
            }
        )
        result.attrs["processing_history"] = processing

        self.logger.info(
            "Monthly rainfall aggregation complete: shape=%s",
            dict(result.sizes),
        )
        return result

    def annual_rainfall(self, ds: xr.Dataset) -> xr.Dataset:
        """Aggregate daily rainfall to annual totals.

        Parameters
        ----------
        ds : xr.Dataset
            Daily rainfall dataset.

        Returns
        -------
        xr.Dataset
            Annual rainfall totals in mm/year.
        """
        if "rainfall" not in ds.data_vars:
            raise IMDProcessorError("Dataset must contain 'rainfall' variable")

        annual = ds["rainfall"].resample(time="1YE").sum(skipna=False)
        annual = annual.rename("rainfall")
        annual.attrs["units"] = "mm/year"
        annual.attrs["long_name"] = "Annual total rainfall"
        annual.attrs["source"] = "IMD gridded rainfall (aggregated from daily)"

        result = annual.to_dataset(name="rainfall")
        result.attrs = ds.attrs.copy()
        processing = result.attrs.get("processing_history", [])
        processing.append(
            {
                "step": "annual_rainfall",
                "timestamp": utc_now_iso(),
                "description": "Aggregated daily rainfall to annual totals (mm/year)",
            }
        )
        result.attrs["processing_history"] = processing

        self.logger.info(
            "Annual rainfall aggregation complete: shape=%s",
            dict(result.sizes),
        )
        return result

    # ------------------------------------------------------------------
    # Spatial subsetting
    # ------------------------------------------------------------------

    def spatial_subset(
        self,
        ds: xr.Dataset,
        lat_min: float,
        lat_max: float,
        lon_min: float,
        lon_max: float,
    ) -> xr.Dataset:
        """Subset the dataset to a spatial bounding box.

        Parameters
        ----------
        ds : xr.Dataset
            Rainfall dataset.
        lat_min, lat_max : float
            Latitude bounds (degrees).
        lon_min, lon_max : float
            Longitude bounds (degrees).

        Returns
        -------
        xr.Dataset
            Spatially subsetted dataset.
        """
        subset = ds.sel(lat=slice(lat_min, lat_max), lon=slice(lon_min, lon_max))
        self.logger.info(
            "Spatial subset: lat=[%f, %f], lon=[%f, %f], shape=%s",
            lat_min,
            lat_max,
            lon_min,
            lon_max,
            dict(subset.sizes),
        )
        return subset

    # ------------------------------------------------------------------
    # Missing value identification
    # ------------------------------------------------------------------

    def identify_missing(self, ds: xr.Dataset) -> dict:
        """Identify missing values in the rainfall dataset.

        Parameters
        ----------
        ds : xr.Dataset
            Rainfall dataset.

        Returns
        -------
        dict
            Missing value statistics including total count, percentage,
            and per-time-step counts.
        """
        if "rainfall" not in ds.data_vars:
            raise IMDProcessorError("Dataset must contain 'rainfall' variable")

        rainfall = ds["rainfall"]
        total = rainfall.size
        missing_count = int(rainfall.isnull().sum().values)
        missing_pct = float(missing_count / total * 100) if total > 0 else 0.0

        # Per-time-step missing counts
        missing_by_time = rainfall.isnull().sum(dim=["lat", "lon"])
        missing_dates = missing_by_time.where(missing_by_time > 0, drop=True)

        stats = {
            "total_cells": total,
            "missing_cells": missing_count,
            "missing_percentage": missing_pct,
            "missing_by_date": {
                str(np.datetime_as_string(t, unit="D")): int(v)
                for t, v in zip(missing_dates.time.values, missing_dates.values)
            },
            "units": "mm/day",
        }

        self.logger.info(
            "Missing value identification: %d/%d cells missing (%.2f%%)",
            missing_count,
            total,
            missing_pct,
        )
        return stats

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
            If True, save to data/processed/imd/. If False, save to data/raw/imd/.

        Returns
        -------
        Path
            Path to the saved file.
        """
        if processed:
            out_dir = self.output_dir
        else:
            out_dir = RAW_DIR / "imd"
            ensure_directory(out_dir)

        out_path = out_dir / filename
        ds.to_netcdf(out_path)
        self.logger.info("Saved NetCDF: %s", out_path)
        return out_path

    def save_csv(
        self,
        ds: xr.Dataset,
        filename: str,
        processed: bool = True,
    ) -> Path:
        """Save spatial mean rainfall time series to CSV.

        Parameters
        ----------
        ds : xr.Dataset
            Rainfall dataset.
        filename : str
            Output filename.
        processed : bool
            If True, save to data/processed/imd/. If False, save to data/raw/imd/.

        Returns
        -------
        Path
            Path to the saved file.
        """
        if processed:
            out_dir = self.output_dir
        else:
            out_dir = RAW_DIR / "imd"
            ensure_directory(out_dir)

        # Compute spatial mean time series
        spatial_mean = ds["rainfall"].mean(dim=["lat", "lon"], skipna=True)
        df = spatial_mean.to_dataframe(name="rainfall_mm_day")
        df.index.name = "date"
        df = df.reset_index()

        out_path = out_dir / filename
        df.to_csv(out_path, index=False)
        self.logger.info("Saved CSV: %s", out_path)
        return out_path

    def save_geotiff(
        self,
        ds: xr.Dataset,
        filename: str,
        time_index: int = 0,
        processed: bool = True,
    ) -> Path:
        """Save a single time step as GeoTIFF.

        Parameters
        ----------
        ds : xr.Dataset
            Rainfall dataset.
        filename : str
            Output filename.
        time_index : int
            Index of the time step to save.
        processed : bool
            If True, save to data/processed/imd/. If False, save to data/raw/imd/.

        Returns
        -------
        Path
            Path to the saved file.
        """
        if processed:
            out_dir = self.output_dir
        else:
            out_dir = RAW_DIR / "imd"
            ensure_directory(out_dir)

        import rasterio
        from rasterio.transform import from_bounds

        rainfall_2d = ds["rainfall"].isel(time=time_index).values
        lats = ds["lat"].values
        lons = ds["lon"].values

        # Compute pixel size
        lat_res = abs(float(lats[1] - lats[0])) if len(lats) > 1 else 0.25
        lon_res = abs(float(lons[1] - lons[0])) if len(lons) > 1 else 0.25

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
            height=rainfall_2d.shape[0],
            width=rainfall_2d.shape[1],
            count=1,
            dtype=rainfall_2d.dtype,
            crs="EPSG:4326",
            transform=transform,
            nodata=np.nan,
        ) as dst:
            dst.write(rainfall_2d, 1)

        self.logger.info("Saved GeoTIFF: %s", out_path)
        return out_path

    # ------------------------------------------------------------------
    # Metadata
    # ------------------------------------------------------------------

    def create_metadata(
        self,
        file_path: str | Path,
        source: str = "IMD",
        dataset_name: str = "IMD gridded daily rainfall",
        time_coverage_start: Optional[str] = None,
        time_coverage_end: Optional[str] = None,
        spatial_resolution: str = "0.25 degree",
        temporal_resolution: str = "daily",
        units: str = "mm/day",
        crs: str = "EPSG:4326",
        file_format: str = "NetCDF",
        geographic_coverage: str = "India",
        access_method: str = "imdlib",
        licensing: Optional[str] = None,
        missing_value_info: Optional[dict] = None,
        processing_history: Optional[list] = None,
    ) -> DatasetMetadata:
        """Create a DatasetMetadata record for an IMD dataset.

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
            Physical units.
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
                f"Time coverage: {time_coverage_start} to {time_coverage_end}; "
                f"Missing value info: {missing_value_info}; "
                f"Processing history: {processing_history}"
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
