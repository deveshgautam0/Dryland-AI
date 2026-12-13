"""CGWB (Central Ground Water Board) groundwater data client.

Provides ingestion of groundwater level data from CGWB sources.

Official sources:
- CGWB website: https://www.cgwb.gov.in/
- National Water Data Portal (NWIC): https://nwdp.nwic.gov.in/
- India-WRIS Portal: https://indiawris.gov.in/

Available datasets:
- Ground Water Level (Manual - Quarterly): CSV, state-wise files, ~1991-2020+
- Ground Water Level (Telemetry - Hourly/Six Hourly): CSV
- CGWB - Changes in Depth to Water Level: 22,965 observation wells,
  quarterly (Jan, Mar/Apr/May, Aug, Nov) since 1969, 2013-2022

Data specifications:
- Format: CSV
- Units: meters (depth to water level below ground level)
- Station metadata: station name, lat, long, state, district, basin, sub-basin
- Frequency: Quarterly (manual) or Hourly/Six-hourly (telemetry)
- License: Open Data Commons Attribution License (India Data Portal)
  / NDSAP (NWIC)

CRITICAL DISTINCTION:
- CGWB provides GROUNDWATER LEVEL OBSERVATIONS (measured depth to water)
- These are GENUINE MEASUREMENTS from observation wells — NOT model output
- Values must be preserved as-is; no fabrication or substitution
- Station-sparse in some dryland areas — coverage must be verified per study area

No scraping of restricted websites or bypassing access controls.
Raw data is never modified. All downloads go to data/raw/cgwb/.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd

from src.utils.logging_config import get_logger
from src.utils.path_manager import RAW_DIR, ensure_directory, raw_path


class CGWBClientError(Exception):
    """Base exception for CGWB client errors."""


class CGWBDataNotAvailableError(CGWBClientError):
    """Raised when requested CGWB data is not available."""


class CGWBClient:
    """Client for ingesting CGWB groundwater level data from local CSV files.

    Supports:
    - CSV ingestion via pandas
    - Station metadata inspection
    - Date-range filtering
    - Missing-value identification
    - Spatial filtering by state/district/basin

    Direct automated download from NWIC/India-WRIS is not implemented because
    registration may be required. Users must manually download CSV files and
    place them in data/raw/cgwb/.

    Parameters
    ----------
    data_dir : str or Path, optional
        Directory containing CGWB CSV files. Defaults to data/raw/cgwb/.
    """

    # Supported file extensions
    SUPPORTED_EXTENSIONS = {".csv"}

    # Expected CGWB column names (may vary by dataset variant)
    EXPECTED_COLUMNS = {
        "date": ["date", "Date", "DATE", "observation_date"],
        "station_name": ["station_name", "Station Name", "STATION_NAME"],
        "station_code": ["station_code", "Station Code", "STATION_CODE"],
        "state": ["state_name", "State Name", "STATE_NAME", "state"],
        "district": ["district_name", "District Name", "DISTRICT_NAME", "district"],
        "latitude": ["latitude", "Latitude", "LATITUDE", "lat"],
        "longitude": ["longitude", "Longitude", "LONGITUDE", "lon"],
        "basin": ["basin", "Basin", "BASIN"],
        "sub_basin": ["sub_basin", "Sub Basin", "SUB_BASIN"],
        "water_level": [
            "currentlevel",
            "Current Level",
            "depth_to_water_level",
            "Depth to Water Level",
            "water_level",
            "Water Level",
            "gwl",
            "GWL",
        ],
    }

    # Standard CGWB monitoring periods (quarterly)
    MONITORING_MONTHS = [1, 3, 4, 5, 8, 11]  # Jan, Mar/Apr/May, Aug, Nov

    def __init__(self, data_dir: Optional[str | Path] = None) -> None:
        self.logger = get_logger(__name__)

        if data_dir is None:
            self.data_dir = RAW_DIR / "cgwb"
        else:
            self.data_dir = Path(data_dir)

        ensure_directory(self.data_dir)

        self.logger.info(
            "CGWBClient initialized: data_dir=%s", self.data_dir
        )

    # ------------------------------------------------------------------
    # File discovery
    # ------------------------------------------------------------------

    def list_available_files(self) -> list[Path]:
        """List supported CGWB CSV files in the data directory.

        Returns
        -------
        list of Path
            Paths to supported CSV files found under data_dir.
        """
        if not self.data_dir.exists():
            return []
        return sorted(self.data_dir.rglob("*.csv"))

    # ------------------------------------------------------------------
    # Ingestion
    # ------------------------------------------------------------------

    def ingest_file(
        self,
        file_path: str | Path,
        date_column: Optional[str] = None,
        parse_dates: bool = True,
    ) -> pd.DataFrame:
        """Ingest a CGWB groundwater CSV file into a pandas DataFrame.

        Parameters
        ----------
        file_path : str or Path
            Path to the CGWB CSV file.
        date_column : str, optional
            Name of the date column. If None, auto-detected.
        parse_dates : bool
            If True, parse the date column as datetime.

        Returns
        -------
        pd.DataFrame
            Groundwater level data with standardized columns.

        Raises
        ------
        CGWBClientError
            If the file format is unsupported or ingestion fails.
        CGWBDataNotAvailableError
            If the file does not exist or contains no data.
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise CGWBDataNotAvailableError(
                f"CGWB data file not found: {file_path}"
            )

        ext = file_path.suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            raise CGWBClientError(
                f"Unsupported file extension '{ext}'. "
                f"Supported: {sorted(self.SUPPORTED_EXTENSIONS)}"
            )

        self.logger.info(
            "Ingesting CGWB file: %s (format=%s)", file_path, ext
        )

        try:
            df = pd.read_csv(file_path, low_memory=False)
        except pd.errors.EmptyDataError as exc:
            raise CGWBDataNotAvailableError(
                f"CGWB data file {file_path} is empty"
            ) from exc
        except Exception as exc:  # noqa: BLE001
            self.logger.error("Failed to ingest CGWB file: %s", exc)
            raise CGWBClientError(
                f"Failed to ingest CGWB file {file_path}: {exc}"
            ) from exc

        if df is None or len(df) == 0:
            raise CGWBDataNotAvailableError(
                f"CGWB data file {file_path} contains no records"
            )

        # Standardize column names
        df = self._standardize_columns(df, date_column)

        # Parse dates if requested
        if parse_dates and "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"], errors="coerce")
            # Drop rows with invalid dates
            invalid_dates = df["date"].isna()
            if invalid_dates.any():
                self.logger.warning(
                    "Dropped %d rows with invalid dates", invalid_dates.sum()
                )
                df = df[~invalid_dates].copy()

        # Add source metadata
        df.attrs["source_file"] = str(file_path)
        df.attrs["source"] = "CGWB"
        df.attrs["ingestion_date"] = pd.Timestamp.utcnow().isoformat()
        df.attrs["units"] = "meters"  # depth to water level in meters
        df.attrs["vertical_datum"] = "ground_level"

        self.logger.info(
            "Ingested %d records from %s",
            len(df),
            file_path,
        )

        return df

    # ------------------------------------------------------------------
    # Column standardization
    # ------------------------------------------------------------------

    @staticmethod
    def _standardize_columns(
        df: pd.DataFrame,
        date_column: Optional[str] = None,
    ) -> pd.DataFrame:
        """Standardize CGWB column names to a consistent schema.

        Parameters
        ----------
        df : pd.DataFrame
            Raw CGWB DataFrame.
        date_column : str, optional
            Name of the date column.

        Returns
        -------
        pd.DataFrame
            DataFrame with standardized column names.
        """
        df = df.copy()
        column_map: dict[str, str] = {}

        for target, candidates in CGWBClient.EXPECTED_COLUMNS.items():
            for candidate in candidates:
                if candidate in df.columns:
                    column_map[candidate] = target
                    break

        # Handle date column override
        if date_column and date_column in df.columns:
            column_map[date_column] = "date"

        # Only rename columns that exist
        rename_map = {k: v for k, v in column_map.items() if k in df.columns}
        df = df.rename(columns=rename_map)

        return df

    # ------------------------------------------------------------------
    # Inspection
    # ------------------------------------------------------------------

    @staticmethod
    def inspect_columns(df: pd.DataFrame) -> dict:
        """Inspect CGWB DataFrame columns.

        Parameters
        ----------
        df : pd.DataFrame
            CGWB groundwater DataFrame.

        Returns
        -------
        dict
            Column inspection results.
        """
        info = {
            "num_records": len(df),
            "num_columns": len(df.columns),
            "columns": list(df.columns),
            "column_details": {},
        }

        for col in df.columns:
            col_info = {
                "dtype": str(df[col].dtype),
                "null_count": int(df[col].isna().sum()),
                "null_percentage": float(
                    df[col].isna().sum() / len(df) * 100
                ),
            }

            # For categorical columns, list unique values (top 20)
            if df[col].dtype == "object" or str(df[col].dtype) == "string":
                unique_vals = df[col].dropna().unique()
                col_info["unique_count"] = int(len(unique_vals))
                col_info["sample_values"] = [
                    str(v) for v in unique_vals[:20]
                ]

            # For numeric columns, list basic statistics
            if pd.api.types.is_numeric_dtype(df[col]):
                col_info["min"] = float(df[col].min())
                col_info["max"] = float(df[col].max())
                col_info["mean"] = float(df[col].mean())

            info["column_details"][col] = col_info

        return info

    @staticmethod
    def identify_missing_values(df: pd.DataFrame) -> dict:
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
        stats = {}
        for col in df.columns:
            total = len(df[col])
            missing = int(df[col].isna().sum())
            stats[col] = {
                "total_values": total,
                "missing_values": missing,
                "missing_percentage": float(missing / total * 100) if total > 0 else 0.0,
            }

        return stats

    # ------------------------------------------------------------------
    # Filtering
    # ------------------------------------------------------------------

    @staticmethod
    def filter_by_state(
        df: pd.DataFrame,
        state: str,
    ) -> pd.DataFrame:
        """Filter CGWB data by state name.

        Parameters
        ----------
        df : pd.DataFrame
            CGWB groundwater DataFrame.
        state : str
            State name to filter by.

        Returns
        -------
        pd.DataFrame
            Filtered DataFrame.
        """
        if "state" not in df.columns:
            raise CGWBClientError(
                "DataFrame does not contain 'state' column"
            )

        filtered = df[df["state"].str.contains(state, case=False, na=False)].copy()
        return filtered

    @staticmethod
    def filter_by_date_range(
        df: pd.DataFrame,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> pd.DataFrame:
        """Filter CGWB data by date range.

        Parameters
        ----------
        df : pd.DataFrame
            CGWB groundwater DataFrame with 'date' column.
        start_date : str, optional
            Start date (ISO-8601).
        end_date : str, optional
            End date (ISO-8601).

        Returns
        -------
        pd.DataFrame
            Filtered DataFrame.
        """
        if "date" not in df.columns:
            raise CGWBClientError(
                "DataFrame does not contain 'date' column"
            )

        filtered = df.copy()

        if start_date is not None:
            start = pd.Timestamp(start_date)
            filtered = filtered[filtered["date"] >= start]

        if end_date is not None:
            end = pd.Timestamp(end_date)
            filtered = filtered[filtered["date"] <= end]

        return filtered

    @staticmethod
    def filter_by_location(
        df: pd.DataFrame,
        lat_min: float,
        lat_max: float,
        lon_min: float,
        lon_max: float,
    ) -> pd.DataFrame:
        """Filter CGWB data by geographic bounding box.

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
        if "latitude" not in df.columns or "longitude" not in df.columns:
            raise CGWBClientError(
                "DataFrame does not contain 'latitude' and 'longitude' columns"
            )

        filtered = df[
            (df["latitude"] >= lat_min)
            & (df["latitude"] <= lat_max)
            & (df["longitude"] >= lon_min)
            & (df["longitude"] <= lon_max)
        ].copy()

        return filtered

    # ------------------------------------------------------------------
    # Water level validation
    # ------------------------------------------------------------------

    @staticmethod
    def validate_water_levels(df: pd.DataFrame) -> dict:
        """Validate groundwater level values.

        Checks for physically implausible values (negative depths,
        extremely deep water tables).

        Parameters
        ----------
        df : pd.DataFrame
            CGWB groundwater DataFrame.

        Returns
        -------
        dict
            Validation results.
        """
        if "water_level" not in df.columns:
            return {
                "valid": False,
                "error": "No 'water_level' column found",
            }

        levels = df["water_level"].dropna()

        result = {
            "total_values": len(levels),
            "negative_values": int((levels < 0).sum()),
            "zero_values": int((levels == 0).sum()),
            "extremely_deep": int((levels > 100).sum()),  # >100m is unusual
            "min_m": float(levels.min()) if len(levels) > 0 else None,
            "max_m": float(levels.max()) if len(levels) > 0 else None,
            "mean_m": float(levels.mean()) if len(levels) > 0 else None,
        }

        result["valid"] = result["negative_values"] == 0

        return result

    # ------------------------------------------------------------------
    # Acquisition guidance
    # ------------------------------------------------------------------

    def get_data_dir(self) -> Path:
        """Return the data directory path."""
        return self.data_dir

    def get_acquisition_checklist(self) -> dict:
        """Return a checklist for obtaining CGWB groundwater data.

        Returns
        -------
        dict
            Acquisition checklist with steps, contacts, and notes.
        """
        return {
            "source": "CGWB (Central Ground Water Board)",
            "portal_url": "https://nwdp.nwic.gov.in/",
            "cgwb_website": "https://www.cgwb.gov.in/",
            "india_wris": "https://indiawris.gov.in/wris/#/groundWater",
            "contact_email": "gisndc-cgwb@nic.in",
            "steps": [
                "1. Visit the National Water Data Portal at https://nwdp.nwic.gov.in/",
                "2. Search for 'Central Ground Water Board' datasets",
                "3. Select 'Ground Water Level (Manual - Quarterly)' or "
                "appropriate dataset",
                "4. Download state-wise CSV files",
                "5. Or access India-WRIS Portal for WFS/shapefile download",
                "6. Place downloaded CSV files in data/raw/cgwb/",
                "7. Use CGWBClient.ingest_file() to load the data",
            ],
            "available_datasets": [
                "Ground Water Level (Manual - Quarterly) - CSV",
                "Ground Water Level (Telemetry - Hourly) - CSV",
                "Ground Water Level (Telemetry - Six Hourly) - CSV",
                "CGWB - Changes in Depth to Water Level - CSV",
                "Aquifer Spread Area - GeoJSON, KML, SHP",
            ],
            "data_fields": [
                "Date (observation date)",
                "Station Name / Station Code",
                "State Name / State Code",
                "District Name / District Code",
                "Latitude / Longitude (degrees)",
                "Basin / Sub Basin",
                "Depth to Water Level (meters)",
                "Level Difference (meters)",
            ],
            "notes": [
                "No scraping of restricted websites or bypassing access controls.",
                "Data is station-based point data — sparse in some dryland areas.",
                "Units: meters (depth to water level below ground level).",
                "Frequency: Quarterly (manual) or Hourly/Six-hourly (telemetry).",
                "Groundwater levels are GENUINE MEASUREMENTS — do not fabricate "
                "or substitute with synthetic values.",
                "License: Open Data Commons Attribution License / NDSAP.",
            ],
        }
