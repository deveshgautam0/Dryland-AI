"""NASA POWER meteorological data processor.

Parses NASA POWER API JSON responses, converts to xarray/pandas, and produces
daily, monthly, and annual aggregations.

CRITICAL DISTINCTION - Evapotranspiration parameters:
NASA POWER does NOT provide a direct evapotranspiration parameter in mm/day.
The available ET-related parameters are:

1. EVPTRNS - Evapotranspiration Energy Flux (W/m²)
   - This is an ENERGY FLUX, not a water depth in mm/day
   - To convert to equivalent water depth: ET_mm_day = EVPTRNS_W_m2 * 86400 / (2.45e6 * 1000)
     where 2.45e6 J/kg is latent heat of vaporization, 1000 kg/m³ is water density
   - This is a DERIVED estimate requiring physical assumptions

2. EVLAND - Evaporation Land
   - Evaporation over land surface
   - Units vary by community; under AG community may be in mm/day
   - Must verify units from API response metadata

3. Meteorological inputs for Penman-Monteith ET estimation:
   T2M, T2M_MAX, T2M_MIN, RH2M, WS2M, ALLSKY_SFC_SW_DWN, PS, QV2M
   - These are INPUTS to ET estimation models, not ET values themselves

Raw API values are never modified. Missing values (-999) are identified but
not interpolated. All processed outputs go to data/processed/nasa_power/.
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


class NASAPowerProcessorError(Exception):
    """Base exception for NASA POWER processor errors."""


# Physical constants for ET conversion
LATENT_HEAT_VAPORIZATION = 2.45e6  # J/kg, latent heat of vaporization of water
WATER_DENSITY = 1000.0  # kg/m³
SECONDS_PER_DAY = 86400.0


def convert_evptrns_to_mm_day(evptrns_w_m2: float | np.ndarray) -> float | np.ndarray:
    """Convert Evapotranspiration Energy Flux (W/m²) to equivalent water depth (mm/day).

    Uses the physical relationship:
    ET_mm_day = EVPTRNS_W_m2 × 86400 s/day / (L_v × ρ_water × 1000)

    Where:
    - L_v = 2.45 × 10⁶ J/kg (latent heat of vaporization)
    - ρ_water = 1000 kg/m³ (water density)
    - 86400 = seconds per day

    This is a DERIVED estimate requiring physical assumptions.
    The result is equivalent water depth, not a directly measured ET.

    Parameters
    ----------
    evptrns_w_m2 : float or np.ndarray
        Evapotranspiration energy flux in W/m².

    Returns
    -------
    float or np.ndarray
        Equivalent evapotranspiration in mm/day.
    """
    return evptrns_w_m2 * SECONDS_PER_DAY / (LATENT_HEAT_VAPORIZATION * WATER_DENSITY)


class NASAPowerProcessor:
    """Processes NASA POWER daily meteorological data.

    Parameters
    ----------
    client : NASAPowerClient, optional
        NASAPowerClient instance. If None, a new client is created.
    output_dir : str or Path, optional
        Directory for processed outputs. Defaults to data/processed/nasa_power/.
    """

    def __init__(
        self,
        client: Optional["NASAPowerClient"] = None,
        output_dir: Optional[str | Path] = None,
    ) -> None:
        from src.data_acquisition.nasa_power_client import NASAPowerClient

        self.logger = get_logger(__name__)

        if client is None:
            self.client = NASAPowerClient()
        else:
            self.client = client

        if output_dir is None:
            self.output_dir = PROCESSED_DIR / "nasa_power"
        else:
            self.output_dir = Path(output_dir)

        ensure_directory(self.output_dir)
        self._registry = DatasetMetadataRegistry(self.output_dir)

        self.logger.info(
            "NASAPowerProcessor initialized: output_dir=%s", self.output_dir
        )

    # ------------------------------------------------------------------
    # Parse API response
    # ------------------------------------------------------------------

    def parse_response(self, data: dict) -> pd.DataFrame:
        """Parse NASA POWER JSON response into a pandas DataFrame.

        Parameters
        ----------
        data : dict
            Parsed JSON response from NASA POWER API.

        Returns
        -------
        pd.DataFrame
            DataFrame with datetime index and parameter columns.
            Missing values (-999) are converted to NaN.
        """
        if "features" not in data or not data["features"]:
            raise NASAPowerProcessorError(
                "NASA POWER response missing 'features' or empty"
            )

        props = data["features"][0].get("properties", {})
        parameter_values = props.get("parameter", {})

        if not parameter_values:
            raise NASAPowerProcessorError(
                "NASA POWER response contains no parameter data"
            )

        # Extract coordinates from geometry
        geometry = data["features"][0].get("geometry", {})
        coordinates = geometry.get("coordinates", [None, None])
        longitude = coordinates[0]
        latitude = coordinates[1]

        # Build records: one row per date
        records = []
        param_names = list(parameter_values.keys())

        # Get all dates from the first parameter
        first_param = param_names[0]
        dates = list(parameter_values[first_param].keys())

        for date_str in dates:
            record = {"date": date_str, "latitude": latitude, "longitude": longitude}
            for param in param_names:
                value = parameter_values[param].get(date_str)
                # NASA POWER uses -999 as missing value indicator
                if value == -999 or value is None:
                    value = np.nan
                record[param] = value
            records.append(record)

        df = pd.DataFrame(records)

        # Convert date from YYYYMMDD string/int to datetime
        df["date"] = pd.to_datetime(df["date"].astype(str), format="%Y%m%d", errors="coerce")
        df = df.set_index("date").sort_index()

        # Store coordinates as attributes
        df.attrs["latitude"] = latitude
        df.attrs["longitude"] = longitude
        df.attrs["source"] = "NASA POWER"
        df.attrs["api_endpoint"] = self.client.base_url
        df.attrs["retrieval_date"] = utc_now_iso()
        df.attrs["parameters"] = param_names

        self.logger.info(
            "Parsed NASA POWER response: %d records, %d parameters, "
            "lat=%f, lon=%f",
            len(df),
            len(param_names),
            latitude,
            longitude,
        )

        return df

    # ------------------------------------------------------------------
    # Unit validation
    # ------------------------------------------------------------------

    @staticmethod
    def validate_units(df: pd.DataFrame) -> dict:
        """Validate and document units for each parameter.

        NASA POWER units vary by parameter and community. This method
        records expected units based on parameter names. Actual units
        should be verified against API response metadata.

        Parameters
        ----------
        df : pd.DataFrame
            Parsed NASA POWER DataFrame.

        Returns
        -------
        dict
            Parameter name to expected unit mapping with notes.
        """
        unit_map = {
            "PRECTOTCORR": ("mm/day", "Precipitation - bias corrected"),
            "EVLAND": ("varies_by_community", "Evaporation over land - verify units"),
            "EVPTRNS": ("W/m²", "Evapotranspiration energy flux - NOT mm/day"),
            "T2M": ("°C", "Temperature at 2 meters"),
            "T2M_MAX": ("°C", "Maximum temperature"),
            "T2M_MIN": ("°C", "Minimum temperature"),
            "RH2M": ("%", "Relative humidity at 2 meters"),
            "WS2M": ("m/s", "Wind speed at 2 meters"),
            "ALLSKY_SFC_SW_DWN": ("W/m²", "Surface shortwave downward irradiance"),
            "PS": ("kPa", "Surface pressure"),
            "QV2M": ("kg/kg", "Specific humidity at 2 meters"),
        }

        result = {}
        for param in df.columns:
            if param in ("latitude", "longitude", "source", "api_endpoint",
                         "retrieval_date", "parameters"):
                continue
            if param in unit_map:
                unit, desc = unit_map[param]
                result[param] = {"unit": unit, "description": desc}
            else:
                result[param] = {"unit": "unknown", "description": "Unit not documented"}

        return result

    # ------------------------------------------------------------------
    # Aggregations
    # ------------------------------------------------------------------

    def daily_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Return daily data (already daily from NASA POWER).

        Parameters
        ----------
        df : pd.DataFrame
            Parsed NASA POWER DataFrame.

        Returns
        -------
        pd.DataFrame
            Daily data DataFrame.
        """
        return df.copy()

    def monthly_aggregation(self, df: pd.DataFrame) -> pd.DataFrame:
        """Aggregate daily data to monthly means/sums.

        Precipitation (PRECTOTCORR) is summed; other parameters are averaged.

        Parameters
        ----------
        df : pd.DataFrame
            Daily NASA POWER DataFrame.

        Returns
        -------
        pd.DataFrame
            Monthly aggregated DataFrame.
        """
        result = df.groupby(pd.Grouper(freq="ME")).agg({
            "PRECTOTCORR": "sum",
            "EVLAND": "mean",
            "EVPTRNS": "mean",
            "T2M": "mean",
            "T2M_MAX": "max",
            "T2M_MIN": "min",
            "RH2M": "mean",
            "WS2M": "mean",
            "ALLSKY_SFC_SW_DWN": "mean",
            "PS": "mean",
            "QV2M": "mean",
        })
        result = result.rename(columns={
            "PRECTOTCORR": "PRECTOTCORR_mm_month",
            "EVLAND": "EVLAND_mean",
            "EVPTRNS": "EVPTRNS_mean_W_m2",
            "T2M": "T2M_mean_C",
            "T2M_MAX": "T2M_MAX_max_C",
            "T2M_MIN": "T2M_MIN_min_C",
            "RH2M": "RH2M_mean_percent",
            "WS2M": "WS2M_mean_m_s",
            "ALLSKY_SFC_SW_DWN": "ALLSKY_SFC_SW_DWN_mean_W_m2",
            "PS": "PS_mean_kPa",
            "QV2M": "QV2M_mean_kg_kg",
        })
        result.attrs = df.attrs.copy()
        return result

    def annual_aggregation(self, df: pd.DataFrame) -> pd.DataFrame:
        """Aggregate daily data to annual means/sums.

        Parameters
        ----------
        df : pd.DataFrame
            Daily NASA POWER DataFrame.

        Returns
        -------
        pd.DataFrame
            Annual aggregated DataFrame.
        """
        result = df.groupby(pd.Grouper(freq="YE")).agg({
            "PRECTOTCORR": "sum",
            "EVLAND": "mean",
            "EVPTRNS": "mean",
            "T2M": "mean",
            "T2M_MAX": "max",
            "T2M_MIN": "min",
            "RH2M": "mean",
            "WS2M": "mean",
            "ALLSKY_SFC_SW_DWN": "mean",
            "PS": "mean",
            "QV2M": "mean",
        })
        result = result.rename(columns={
            "PRECTOTCORR": "PRECTOTCORR_mm_year",
            "EVLAND": "EVLAND_mean",
            "EVPTRNS": "EVPTRNS_mean_W_m2",
            "T2M": "T2M_mean_C",
            "T2M_MAX": "T2M_MAX_max_C",
            "T2M_MIN": "T2M_MIN_min_C",
            "RH2M": "RH2M_mean_percent",
            "WS2M": "WS2M_mean_m_s",
            "ALLSKY_SFC_SW_DWN": "ALLSKY_SFC_SW_DWN_mean_W_m2",
            "PS": "PS_mean_kPa",
            "QV2M": "QV2M_mean_kg_kg",
        })
        result.attrs = df.attrs.copy()
        return result

    # ------------------------------------------------------------------
    # Missing value identification
    # ------------------------------------------------------------------

    def identify_missing(self, df: pd.DataFrame) -> dict:
        """Identify missing values in the NASA POWER DataFrame.

        Parameters
        ----------
        df : pd.DataFrame
            NASA POWER DataFrame.

        Returns
        -------
        dict
            Missing value statistics per parameter.
        """
        stats = {}
        for col in df.columns:
            if col in ("latitude", "longitude", "source", "api_endpoint",
                       "retrieval_date", "parameters"):
                continue
            total = df[col].notna().size + df[col].isna().size
            missing = int(df[col].isna().sum())
            stats[col] = {
                "total_values": int(total),
                "missing_values": missing,
                "missing_percentage": float(missing / total * 100) if total > 0 else 0.0,
            }

        self.logger.info(
            "Missing value identification complete for %d parameters",
            len(stats),
        )
        return stats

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
            If True, save to data/processed/nasa_power/.
            If False, save to data/raw/nasa_power/.

        Returns
        -------
        Path
            Path to saved file.
        """
        if processed:
            out_dir = self.output_dir
        else:
            out_dir = RAW_DIR / "nasa_power"
            ensure_directory(out_dir)

        out_path = out_dir / filename
        df.to_csv(out_path)
        self.logger.info("Saved CSV: %s", out_path)
        return out_path

    def to_xarray(self, df: pd.DataFrame) -> xr.Dataset:
        """Convert DataFrame to xarray Dataset.

        Parameters
        ----------
        df : pd.DataFrame
            NASA POWER DataFrame.

        Returns
        -------
        xr.Dataset
            xarray Dataset with time dimension.
        """
        ds = df.drop(columns=["latitude", "longitude"], errors="ignore").to_xarray()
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
            If True, save to data/processed/nasa_power/.

        Returns
        -------
        Path
            Path to saved file.
        """
        if processed:
            out_dir = self.output_dir
        else:
            out_dir = RAW_DIR / "nasa_power"
            ensure_directory(out_dir)

        out_path = out_dir / filename
        # scipy's netCDF backend cannot write variable-length unicode string
        # arrays (e.g. a list of parameter names) as netCDF attributes.
        # Convert list/array attributes to JSON strings on a copy so the
        # original dataset is unchanged and the attribute can be decoded on read.
        import json as _json

        serializable_attrs = {}
        for key, value in ds.attrs.items():
            if isinstance(value, (list, tuple, np.ndarray)):
                serializable_attrs[key] = _json.dumps(list(value))
            else:
                serializable_attrs[key] = value
        ds_to_save = ds.copy()
        ds_to_save.attrs = serializable_attrs
        ds_to_save.to_netcdf(out_path)
        self.logger.info("Saved NetCDF: %s", out_path)
        return out_path

    # ------------------------------------------------------------------
    # Metadata
    # ------------------------------------------------------------------

    def create_metadata(
        self,
        file_path: str | Path,
        source: str = "NASA POWER",
        dataset_name: str = "NASA POWER daily meteorological data",
        time_coverage_start: Optional[str] = None,
        time_coverage_end: Optional[str] = None,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        spatial_resolution: str = "0.5 x 0.625 degree",
        temporal_resolution: str = "daily",
        file_format: str = "CSV",
        geographic_coverage: str = "Global point",
        access_method: str = "NASA POWER REST API",
        api_endpoint: Optional[str] = None,
        licensing: Optional[str] = None,
        missing_value_info: Optional[dict] = None,
        processing_history: Optional[list] = None,
        parameters: Optional[list] = None,
        units: Optional[dict] = None,
        notes: Optional[str] = None,
    ) -> DatasetMetadata:
        """Create a DatasetMetadata record for a NASA POWER dataset.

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
        latitude, longitude : float, optional
            Requested coordinates.
        spatial_resolution : str
            Spatial resolution.
        temporal_resolution : str
            Temporal resolution.
        file_format : str
            File format.
        geographic_coverage : str
            Geographic coverage description.
        access_method : str
            How the data was accessed.
        api_endpoint : str, optional
            NASA POWER API endpoint used.
        licensing : str, optional
            Licensing information.
        missing_value_info : dict, optional
            Missing value statistics.
        processing_history : list, optional
            Processing history entries.
        parameters : list, optional
            Parameter names requested.
        units : dict, optional
            Parameter units mapping.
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
            units=str(units) if units else "varies_by_parameter",
            crs="EPSG:4326",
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
                f"Coordinates: lat={latitude}, lon={longitude}; "
                f"Parameters: {parameters}; "
                f"Units: {units}; "
                f"API endpoint: {api_endpoint}; "
                f"Missing value info: {missing_value_info}; "
                f"Processing history: {processing_history}; "
                f"Notes: {notes or ''}"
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
