"""CGWB (Central Ground Water Board) groundwater data processor.

Processes CGWB groundwater level data from pandas DataFrames, producing:
- Daily/monthly/annual aggregations
- Station-level statistics
- Missing-value identification
- Unit validation
- Spatial processing
- Metadata

CRITICAL DISTINCTION - Genuine measurements:
CGWB provides GROUNDWATER LEVEL OBSERVATIONS (measured depth to water)
from observation wells. These are GENUINE MEASUREMENTS — NOT model output,
NOT synthetic data. Values must be preserved as-is. No interpolation or
modification of raw observations.

Raw groundwater values are never modified. Missing values are identified
but not interpolated. All processed outputs go to data/processed/cgwb/.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
import xarray as xr

from src.data_acquisition.cgwb_client import CGWBClient
from src.utils.logging_config import get_logger
from src.utils.metadata import DatasetMetadata, DatasetMetadataRegistry, utc_now_iso
from src.utils.path_manager import PROCESSED_DIR, RAW_DIR, ensure_directory


class CGWBProcessorError(Exception):
    """Base exception for CGWB processor errors."""


class CGWBProcessor:
    """Processes CGWB groundwater level data.

    Parameters
    ----------
    client : CGWBClient, optional
        CGWBClient instance. If None, a new client is created.
    output_dir : str or Path, optional
        Directory for processed outputs. Defaults to data/processed/cgwb/.
    """

    def __init__(
        self,
        client: Optional["CGWBClient"] = None,
        output_dir: Optional[str | Path] = None,
    ) -> None:
        from src.data_acquisition.cgwb_client import CGWBClient

        self.logger = get_logger(__name__)

        if client is None:
            self.client = CGWBClient()
        else:
            self.client = client

        if output_dir is None:
            self.output_dir = PROCESSED_DIR / "cgwb"
        else:
            self.output_dir = Path(output_dir)

        ensure_directory(self.output_dir)
        self._registry = DatasetMetadataRegistry(self.output_dir)

        self.logger.info(
            "CGWBProcessor initialized: output_dir=%s", self.output_dir
        )

    # ------------------------------------------------------------------
    # Load from client
    # ------------------------------------------------------------------

    def load_from_client(
        self,
        file_path: str | Path,
        date_column: Optional[str] = None,
    ) -> pd.DataFrame:
        """Load CGWB groundwater data from a CSV file via CGWBClient.

        Parameters
        ----------
        file_path : str or Path
            Path to the CGWB CSV file.
        date_column : str, optional
            Name of the date column.

        Returns
        -------
        pd.DataFrame
            Loaded groundwater data with standardized columns.

        Raises
        ------
        CGWBProcessorError
            If data cannot be loaded.
        """
        try:
            df = self.client.ingest_file(
                file_path, date_column=date_column, parse_dates=True
            )
        except Exception as exc:  # noqa: BLE001
            self.logger.error("Failed to load CGWB data: %s", exc)
            raise CGWBProcessorError(
                f"Could not load CGWB data from {file_path}: {exc}"
            ) from exc

        self.logger.info(
            "Loaded CGWB data: %d records, %d columns",
            len(df),
            len(df.columns),
        )
        return df

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def validate_levels(
        self,
        df: pd.DataFrame,
    ) -> dict:
        """Validate groundwater level values.

        Parameters
        ----------
        df : pd.DataFrame
            CGWB groundwater DataFrame.

        Returns
        -------
        dict
            Validation results including negative values, extremes, etc.
        """
        result = CGWBClient.validate_water_levels(df)
        self.logger.info(
            "Groundwater level validation: %d valid, %d negative, "
            "min=%.2f m, max=%.2f m",
            result.get("total_values", 0),
            result.get("negative_values", 0),
            result.get("min_m", 0) or 0,
            result.get("max_m", 0) or 0,
        )
        return result

    # ------------------------------------------------------------------
    # Missing value identification
    # ------------------------------------------------------------------

    def identify_missing(
        self,
        df: pd.DataFrame,
    ) -> dict:
        """Identify missing values in the CGWB DataFrame.

        Parameters
        ----------
        df : pd.DataFrame
            CGWB groundwater DataFrame.

        Returns
        -------
        dict
            Missing value statistics per column.
        """
        stats = CGWBClient.identify_missing_values(df)
        self.logger.info(
            "Missing value identification complete for %d columns",
            len(stats),
        )
        return stats

    # ------------------------------------------------------------------
    # Aggregations
    # ------------------------------------------------------------------

    def daily_levels(
        self,
        df: pd.DataFrame,
    ) -> pd.DataFrame:
        """Return daily groundwater level data (if already daily).

        Parameters
        ----------
        df : pd.DataFrame
            CGWB groundwater DataFrame with 'date' column.

        Returns
        -------
        pd.DataFrame
            Daily groundwater data.
        """
        if "date" not in df.columns:
            raise CGWBProcessorError(
                "DataFrame must contain 'date' column"
            )

        if "water_level" not in df.columns:
            raise CGWBProcessorError(
                "DataFrame must contain 'water_level' column"
            )

        return df.copy()

    def monthly_levels(
        self,
        df: pd.DataFrame,
    ) -> pd.DataFrame:
        """Aggregate groundwater levels to monthly means.

        Parameters
        ----------
        df : pd.DataFrame
            CGWB groundwater DataFrame with 'date' and 'water_level' columns.

        Returns
        -------
        pd.DataFrame
            Monthly groundwater levels.
        """
        if "date" not in df.columns or "water_level" not in df.columns:
            raise CGWBProcessorError(
                "DataFrame must contain 'date' and 'water_level' columns"
            )

        df_copy = df.copy()
        df_copy["month"] = df_copy["date"].dt.to_period("M")

        monthly = (
            df_copy.groupby("month")["water_level"]
            .agg(["mean", "min", "max", "count"])
            .reset_index()
        )
        monthly.columns = [
            "month",
            "water_level_mean_m",
            "water_level_min_m",
            "water_level_max_m",
            "n_observations",
        ]

        monthly.attrs = df.attrs.copy()
        monthly.attrs["aggregation"] = "monthly_mean"
        monthly.attrs["units"] = "meters"

        self.logger.info(
            "Monthly aggregation complete: %d months",
            len(monthly),
        )
        return monthly

    def annual_levels(
        self,
        df: pd.DataFrame,
    ) -> pd.DataFrame:
        """Aggregate groundwater levels to annual means.

        Parameters
        ----------
        df : pd.DataFrame
            CGWB groundwater DataFrame with 'date' and 'water_level' columns.

        Returns
        -------
        pd.DataFrame
            Annual groundwater levels.
        """
        if "date" not in df.columns or "water_level" not in df.columns:
            raise CGWBProcessorError(
                "DataFrame must contain 'date' and 'water_level' columns"
            )

        df_copy = df.copy()
        df_copy["year"] = df_copy["date"].dt.year

        annual = (
            df_copy.groupby("year")["water_level"]
            .agg(["mean", "min", "max", "count"])
            .reset_index()
        )
        annual.columns = [
            "year",
            "water_level_mean_m",
            "water_level_min_m",
            "water_level_max_m",
            "n_observations",
        ]

        annual.attrs = df.attrs.copy()
        annual.attrs["aggregation"] = "annual_mean"
        annual.attrs["units"] = "meters"

        self.logger.info(
            "Annual aggregation complete: %d years",
            len(annual),
        )
        return annual

    # ------------------------------------------------------------------
    # Station-level statistics
    # ------------------------------------------------------------------

    def station_statistics(
        self,
        df: pd.DataFrame,
    ) -> pd.DataFrame:
        """Compute per-station groundwater statistics.

        Parameters
        ----------
        df : pd.DataFrame
            CGWB groundwater DataFrame with 'station_name' and
            'water_level' columns.

        Returns
        -------
        pd.DataFrame
            Per-station statistics.
        """
        if "station_name" not in df.columns:
            raise CGWBProcessorError(
                "DataFrame must contain 'station_name' column"
            )

        if "water_level" not in df.columns:
            raise CGWBProcessorError(
                "DataFrame must contain 'water_level' column"
            )

        stats = (
            df.groupby("station_name")["water_level"]
            .agg(["mean", "min", "max", "count", "std"])
            .reset_index()
        )
        stats.columns = [
            "station_name",
            "mean_water_level_m",
            "min_water_level_m",
            "max_water_level_m",
            "n_observations",
            "std_water_level_m",
        ]

        self.logger.info(
            "Station statistics computed for %d stations",
            len(stats),
        )
        return stats

    # ------------------------------------------------------------------
    # Spatial processing
    # ------------------------------------------------------------------

    def stations_within_bbox(
        self,
        df: pd.DataFrame,
        lat_min: float,
        lat_max: float,
        lon_min: float,
        lon_max: float,
    ) -> pd.DataFrame:
        """Filter stations within a bounding box.

        Parameters
        ----------
        df : pd.DataFrame
            CGWB groundwater DataFrame.
        lat_min, lat_max : float
            Latitude bounds (degrees).
        lon_min, lon_max : float
            Longitude bounds (degrees).

        Returns
        -------
        pd.DataFrame
            Filtered DataFrame.
        """
        return CGWBClient.filter_by_location(
            df, lat_min, lat_max, lon_min, lon_max
        )

    def unique_stations(
        self,
        df: pd.DataFrame,
    ) -> pd.DataFrame:
        """Extract unique station metadata.

        Parameters
        ----------
        df : pd.DataFrame
            CGWB groundwater DataFrame.

        Returns
        -------
        pd.DataFrame
            Unique station metadata (one row per station).
        """
        station_cols = [
            c
            for c in [
                "station_name",
                "station_code",
                "state",
                "district",
                "latitude",
                "longitude",
                "basin",
                "sub_basin",
            ]
            if c in df.columns
        ]

        if not station_cols:
            raise CGWBProcessorError(
                "No station metadata columns found in DataFrame"
            )

        stations = df[station_cols].drop_duplicates(subset=["station_name"])
        stations = stations.reset_index(drop=True)

        self.logger.info(
            "Extracted %d unique stations",
            len(stations),
        )
        return stations

    # ------------------------------------------------------------------
    # Output
    # ------------------------------------------------------------------

    def save_csv(
        self,
        df: pd.DataFrame,
        filename: str,
        processed: bool = True,
    ) -> Path:
        """Save DataFrame to CSV.

        Parameters
        ----------
        df : pd.DataFrame
            Data to save.
        filename : str
            Output filename.
        processed : bool
            If True, save to data/processed/cgwb/.
            If False, save to data/raw/cgwb/.

        Returns
        -------
        Path
            Path to saved file.
        """
        if processed:
            out_dir = self.output_dir
        else:
            out_dir = RAW_DIR / "cgwb"
            ensure_directory(out_dir)

        out_path = out_dir / filename
        df.to_csv(out_path, index=False)
        self.logger.info("Saved CSV: %s", out_path)
        return out_path

    def to_xarray(
        self,
        df: pd.DataFrame,
    ) -> xr.Dataset:
        """Convert station-based groundwater DataFrame to xarray Dataset.

        Parameters
        ----------
        df : pd.DataFrame
            CGWB groundwater DataFrame.

        Returns
        -------
        xr.Dataset
            Dataset with groundwater data indexed by station and time.
        """
        if "date" not in df.columns:
            raise CGWBProcessorError(
                "DataFrame must contain 'date' column"
            )

        if "water_level" not in df.columns:
            raise CGWBProcessorError(
                "DataFrame must contain 'water_level' column"
            )

        # Pivot to station x time matrix if station_name exists
        if "station_name" in df.columns:
            pivot = df.pivot_table(
                index="station_name",
                columns="date",
                values="water_level",
                aggfunc="mean",
            )
            ds = pivot.to_xarray()

            # Rename dimensions safely
            rename_map = {}
            for dim_name in list(ds.dims):
                if dim_name == "station_name":
                    rename_map[dim_name] = "station"
                elif dim_name not in ("station", "time"):
                    # This is the date dimension from pivot columns
                    rename_map[dim_name] = "time"
            if rename_map:
                ds = ds.rename(rename_map)

            # Rename the data variable(s) to "water_level"
            # After pivot, each date column is a separate data variable.
            # Stack them into a single variable with a time dimension.
            data_vars = list(ds.data_vars)
            if len(data_vars) == 1:
                old_name = data_vars[0]
                ds = ds.rename({old_name: "water_level"})
            else:
                stacked = ds.to_array(dim="time")
                stacked = stacked.rename("water_level")
                ds = stacked.to_dataset()
                if "time" in ds.coords:
                    time_vals = pd.to_datetime(ds.time.values)
                    ds = ds.assign_coords(time=time_vals)

        else:
            ds = df.set_index("date")[["water_level"]].to_xarray()

        ds.attrs = df.attrs.copy()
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
            If True, save to data/processed/cgwb/.

        Returns
        -------
        Path
            Path to saved file.
        """
        if processed:
            out_dir = self.output_dir
        else:
            out_dir = RAW_DIR / "cgwb"
            ensure_directory(out_dir)

        out_path = out_dir / filename

        # Convert datetime column names to strings for NetCDF compatibility
        ds_save = ds.copy()
        new_vars = {}
        for var_name in list(ds_save.data_vars):
            if not isinstance(var_name, str):
                new_vars[var_name] = str(var_name)
        if new_vars:
            ds_save = ds_save.rename(new_vars)

        # Also handle non-string coordinate names
        new_coords = {}
        for coord_name in list(ds_save.coords):
            if not isinstance(coord_name, str):
                new_coords[coord_name] = str(coord_name)
        if new_coords:
            ds_save = ds_save.rename(new_coords)

        ds_save.to_netcdf(out_path)
        self.logger.info("Saved NetCDF: %s", out_path)
        return out_path

    # ------------------------------------------------------------------
    # Metadata
    # ------------------------------------------------------------------

    def create_metadata(
        self,
        file_path: str | Path,
        source: str = "CGWB",
        dataset_name: str = "CGWB groundwater level observations",
        time_coverage_start: Optional[str] = None,
        time_coverage_end: Optional[str] = None,
        spatial_resolution: str = "station-based point data",
        temporal_resolution: str = "quarterly",
        units: str = "meters",
        crs: str = "EPSG:4326",
        file_format: str = "CSV",
        geographic_coverage: str = "India",
        access_method: str = "manual download from NWIC/India-WRIS",
        api_endpoint: Optional[str] = None,
        licensing: Optional[str] = None,
        missing_value_info: Optional[dict] = None,
        processing_history: Optional[list] = None,
        state: Optional[str] = None,
        district: Optional[str] = None,
        n_stations: Optional[int] = None,
        notes: Optional[str] = None,
    ) -> DatasetMetadata:
        """Create a DatasetMetadata record for a CGWB dataset.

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
            Spatial resolution description.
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
        api_endpoint : str, optional
            CGWB/NWIC API endpoint.
        licensing : str, optional
            Licensing information.
        missing_value_info : dict, optional
            Missing value statistics.
        processing_history : list, optional
            Processing history entries.
        state : str, optional
            State filter applied.
        district : str, optional
            District filter applied.
        n_stations : int, optional
            Number of observation stations.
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
                f"State: {state or 'N/A'}; "
                f"District: {district or 'N/A'}; "
                f"Time coverage: {time_coverage_start} to {time_coverage_end}; "
                f"Stations: {n_stations or 'N/A'}; "
                f"Missing value info: {missing_value_info}; "
                f"Processing history: {processing_history}; "
                f"Notes: {notes or ''}"
                "\nIMPORTANT: CGWB groundwater levels are GENUINE MEASUREMENTS "
                "from observation wells. Do not fabricate or substitute with "
                "synthetic values. Units: meters (depth to water level below "
                "ground level)."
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
