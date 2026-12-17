"""Real-data demo mode for the Dryland Water Harvesting dashboard.

Provides real observed data (CGWB groundwater levels, IMD/NASA POWER rainfall)
for stations with verified coordinates. All real-mode results are saved as run
records with run ID, git commit, dataset checksums, parameters, seed, and data
mode.

Stations with coord_status == 'excluded' are not selectable.
Data that does not exist (SRTM slope, soil/NBSS&LUP) shows 'NOT AVAILABLE'
and does not fall back to fixture data.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import hashlib
import json

import pandas as pd

from src.utils.data_status import build_data_status, generate_banner
from src.utils.logging_config import get_logger
from src.utils.path_manager import OUTPUTS_DIR
from src.utils.provenance import DataMode, get_data_mode, set_data_mode

logger = get_logger(__name__)

# Real data sources available on disk (verified in Phase D0)
REAL_DATA_SOURCES: dict[str, dict[str, str]] = {
    "IMD": {
        "file": "data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc",
        "variable": "Rainfall",
        "units": "mm/day",
    },
    "NASA POWER": {
        "file": "data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json",
        "variable": "Evapotranspiration, temperature",
        "units": "various",
    },
    "CGWB": {
        "file": "data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv",
        "variable": "Groundwater levels",
        "units": "m",
    },
    "Bhuvan NRSC": {
        "file": "data/raw/bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif",
        "variable": "Land use/land cover",
        "units": "classification code",
    },
    "India Water Portal": {
        "file": "data/raw/india_water_portal/hp_village_boundary_geojson.zip",
        "variable": "Administrative boundaries",
        "units": "vector polygon",
    },
}

# Sources NOT downloaded (show NOT AVAILABLE)
NOT_AVAILABLE_SOURCES: dict[str, str] = {
    "SRTM DEM": "Elevation, slope, aspect - not downloaded",
    "NBSS&LUP": "Soil type, depth, drainage - not downloaded",
}


@dataclass
class RunRecord:
    """A saved run record with full provenance."""

    run_id: str
    git_commit: str
    data_mode: str
    dataset_checksums: dict[str, str]
    parameters: dict[str, Any]
    seed: int | None
    timestamp: str
    station_id: str | None = None
    source_files: list[str] = field(default_factory=list)


def get_data_mode_label() -> str:
    """Return the current data mode as a human-readable label."""
    mode = get_data_mode()
    if mode == DataMode.REAL:
        return "Real data (demo)"
    return "Synthetic test data"


def is_real_mode_available() -> bool:
    """Check if at least one verified real source exists for real mode."""
    status = build_data_status()
    return status.real_source_count > 0


def get_available_stations() -> list[dict[str, Any]]:
    """Return stations with coord_status != 'excluded' for real-mode selection."""
    locations_file = Path("data/processed/cgwb_station_locations.csv")
    if not locations_file.exists():
        return []

    df = pd.read_csv(locations_file)
    available = df[df["coord_status"] != "excluded"].copy()
    return available.to_dict("records")


def load_cgwb_groundwater(station_id: str) -> pd.DataFrame | None:
    """Load CGWB groundwater level series for a station.

    Returns raw data with outliers flagged (Phase F3 QC not yet applied).
    Column 'value_flag' flags values where |level| > 100 m.
    """
    cgwb_file = Path("data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv")
    if not cgwb_file.exists():
        return None

    df = pd.read_csv(cgwb_file)
    df = df[df["Station"].str.strip() == station_id.strip()].copy()
    if df.empty:
        return None

    df["Data Acquisition Time"] = pd.to_datetime(
        df["Data Acquisition Time"], format="%d-%m-%Y %H:%M", errors="coerce"
    )
    df["level_m"] = pd.to_numeric(df["Groundwater Level Telemetry 6 Hourly (meter)"], errors="coerce")
    df["value_flag"] = df["level_m"].abs() > 100  # Flag |level| > 100 m as potential outlier

    return df[["Data Acquisition Time", "level_m", "value_flag"]].sort_values("Data Acquisition Time")


def load_rainfall_for_station(lat: float, lon: float) -> dict[str, pd.DataFrame | None]:
    """Load rainfall data at station coordinates from IMD and NASA POWER.

    Returns a dict with keys 'IMD' and 'NASA POWER', each containing a
    DataFrame or None if not available.
    """
    results: dict[str, pd.DataFrame | None] = {}

    # IMD rainfall (NetCDF)
    imd_file = Path("data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc")
    if imd_file.exists():
        try:
            import xarray as xr

            ds = xr.open_dataset(imd_file)
            # Find nearest grid cell
            lat_sel = ds.lat.sel(lat=lat, method="nearest").values
            lon_sel = ds.lon.sel(lon=lon, method="nearest").values
            rain = ds["rain"].sel(lat=lat_sel, lon=lon_sel).to_pandas()
            rain.index = pd.to_datetime(rain.index)
            results["IMD"] = rain.to_frame(name="rainfall_mm")
            ds.close()
        except Exception as exc:  # noqa: BLE001
            logger.warning("IMD rainfall load failed: %s", exc)
            results["IMD"] = None
    else:
        results["IMD"] = None

    # NASA POWER (JSON)
    nasa_file = Path("data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json")
    if nasa_file.exists():
        try:
            import json

            with open(nasa_file) as f:
                nasa_data = json.load(f)

            parameters = nasa_data["properties"]["parameter"]
            # PRECTOTCORR is precipitation
            if "PRECTOTCORR" in parameters:
                prec_data = parameters["PRECTOTCORR"]
                # Filter out metadata keys
                date_values = {
                    k: v for k, v in prec_data.items() if k not in ("units", "longname")
                }
                df = pd.DataFrame(
                    list(date_values.items()), columns=["date", "precip_mm"]
                )
                df["date"] = pd.to_datetime(df["date"], format="%Y%m%d")
                results["NASA POWER"] = df
            else:
                results["NASA POWER"] = None
        except Exception as exc:  # noqa: BLE001
            logger.warning("NASA POWER rainfall load failed: %s", exc)
            results["NASA POWER"] = None
    else:
        results["NASA POWER"] = None

    return results


def save_run_record(
    run_id: str,
    station_id: str | None,
    parameters: dict[str, Any],
    data_mode: str,
    seed: int | None,
    status: Any,  # DataStatus
) -> Path:
    """Save a run record as JSON with full provenance.

    Returns the path to the saved record.
    """
    import subprocess

    # Get git commit
    try:
        git_commit = (
            subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        )
    except Exception:
        git_commit = "unknown"

    record = RunRecord(
        run_id=run_id,
        git_commit=git_commit,
        data_mode=data_mode,
        dataset_checksums=status.dataset_checksums,
        parameters=parameters,
        seed=seed,
        timestamp=datetime.now(timezone.utc).isoformat(),
        station_id=station_id,
        source_files=[s["file"] for s in REAL_DATA_SOURCES.values() if Path(s["file"]).exists()],
    )

    records_dir = Path(OUTPUTS_DIR) / "training" / "run_records"
    records_dir.mkdir(parents=True, exist_ok=True)

    record_path = records_dir / f"{run_id}.json"
    record_path.write_text(
        json.dumps(asdict(record), indent=2), encoding="utf-8"
    )
    return record_path


def get_not_available_sources() -> dict[str, str]:
    """Return sources that are not downloaded (show NOT AVAILABLE)."""
    return NOT_AVAILABLE_SOURCES


def generate_run_id() -> str:
    """Generate a unique run ID."""
    return f"run-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"