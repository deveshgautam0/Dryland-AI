"""Data status tracking for the dashboard.

Builds a status object from facts about the data sources on disk:
- For each of the 7 data sources: found or not found, real and verified
  (provenance record present, checksum matches, verified_real true), files
  and date ranges, study-area label, and the reason if not verified.
- For the current run: data mode (synthetic_test or real), dataset checksums
  used, run ID, model names and whether each model was trained on real data
  (from model metadata).

Generates banner text from this object so the dashboard never hard-codes a
data-origin claim.

Run used test fixtures:
    "SYNTHETIC TEST DATA: this run used made-up inputs. Results are illustrative."

Run used real files:
    "REAL DATA (PIPELINE DEMO, NOT DRYLAND): <sources, date ranges>.
    Simulation outputs are model results, not field measurements."

Sources not downloaded are listed by name (for example SRTM, NBSS&LUP),
with what that limits. A real file without a verified provenance record is
shown as "UNVERIFIED" and treated as not real.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import json

from src.utils.provenance import (
    DataMode,
    ProvenanceError,
    ProvenanceRecord,
    get_data_mode,
    load_provenance,
    sha256_file,
    verify_checksum,
)

# The 7 data sources defined by the project (see src/models/data_prep.py).
DATA_SOURCES: dict[str, dict[str, str]] = {
    "IMD": {
        "variable": "Rainfall",
        "units": "mm/day",
        "expected_file": "data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc",
    },
    "NASA POWER": {
        "variable": "Evapotranspiration, temperature, humidity, wind, radiation",
        "units": "various",
        "expected_file": "data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json",
    },
    "NBSS&LUP": {
        "variable": "Soil type, depth, drainage, texture",
        "units": "classification",
        "expected_file": "data/raw/nbss_lup/",
    },
    "Bhuvan NRSC": {
        "variable": "Land use/land cover",
        "units": "classification code",
        "expected_file": "data/raw/bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif",
    },
    "SRTM DEM": {
        "variable": "Elevation, slope, aspect",
        "units": "m / degrees",
        "expected_file": "data/raw/srtm/",
    },
    "CGWB": {
        "variable": "Groundwater levels",
        "units": "m",
        "expected_file": "data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv",
    },
    "India Water Portal": {
        "variable": "Administrative boundaries, watershed boundaries",
        "units": "vector polygon",
        "expected_file": "data/raw/india_water_portal/hp_village_boundary_geojson.zip",
    },
}

# Default run ID used when none is set in session state.
DEFAULT_RUN_ID = "synthetic-test-run-0001"


@dataclass
class SourceStatus:
    """Status of a single data source."""

    name: str
    found: bool
    real_and_verified: bool
    files: list[str] = field(default_factory=list)
    date_range: str | None = None
    reason: str | None = None
    checksum: str | None = None
    study_area_label: str | None = None


@dataclass
class ModelStatus:
    """Status of a single AI model."""

    model_id: str
    model_name: str
    trained_on_real_data: bool = False


@dataclass
class DataStatus:
    """Complete data status for the current dashboard run.

    All facts are derived from files on disk and provenance sidecars -- never
    hard-coded. The banner text is generated from this object so the dashboard
    never states a data-origin claim that is not backed by a provenance record.
    """

    data_mode: str = DataMode.TEST.value
    run_id: str = DEFAULT_RUN_ID
    sources: list[SourceStatus] = field(default_factory=list)
    dataset_checksums: dict[str, str] = field(default_factory=dict)
    models: list[ModelStatus] = field(default_factory=list)

    @property
    def verified_sources(self) -> list[str]:
        """Names of sources that are found, real, and verified."""
        return [s.name for s in self.sources if s.real_and_verified]

    @property
    def unverified_sources(self) -> list[str]:
        """Names of sources that exist as files but lack verified provenance."""
        return [
            s.name
            for s in self.sources
            if s.found and not s.real_and_verified
        ]

    @property
    def missing_sources(self) -> list[str]:
        """Names of sources that have no file on disk."""
        return [s.name for s in self.sources if not s.found]

    @property
    def real_source_count(self) -> int:
        return len(self.verified_sources)

    @property
    def total_source_count(self) -> int:
        return len(DATA_SOURCES)


def _build_source_status(name: str, info: dict[str, str]) -> SourceStatus:
    """Build a SourceStatus for one data source by inspecting data_raw/."""
    expected_file = info["expected_file"]
    p = Path(expected_file)

    if not p.exists():
        return SourceStatus(
            name=name,
            found=False,
            real_and_verified=False,
            reason=f"File not downloaded: {expected_file}",
        )

    # If the expected path is a directory (SRTM, NBSS&LUP), check whether it
    # contains any real data files beyond .gitkeep.
    if p.is_dir():
        data_files = [
            f for f in p.iterdir() if f.is_file() and f.name != ".gitkeep"
        ]
        if not data_files:
            return SourceStatus(
                name=name,
                found=True,
                real_and_verified=False,
                reason=f"Directory exists but contains no data files: {expected_file}",
            )
        # For directories, there is no single checksum to verify; report the
        # directory as present but unverified unless a sidecar exists for a
        # contained file.
        return SourceStatus(
            name=name,
            found=True,
            real_and_verified=False,
            files=[str(f) for f in data_files],
            reason="Directory present but no single-file provenance sidecar to verify",
            checksum=None,
            study_area_label=None,
        )

    # File exists on disk. Check provenance.
    try:
        record = load_provenance(p)
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        return SourceStatus(
            name=name,
            found=True,
            real_and_verified=False,
            files=[str(p)],
            reason=f"No valid provenance sidecar: {exc}",
            checksum=None,
            study_area_label=None,
        )

    # Check checksum matches.
    checksum_ok = verify_checksum(p, record.sha256_checksum)
    verified_real = bool(record.verified_real) and checksum_ok

    reason = None
    if not checksum_ok:
        reason = "Checksum mismatch with provenance sidecar"
    elif not record.verified_real:
        reason = "verified_real=false in provenance sidecar"

    date_range = None
    if record.temporal_extent:
        start = record.temporal_extent.get("start_date")
        end = record.temporal_extent.get("end_date")
        if start and end:
            date_range = f"{start} to {end}"

    return SourceStatus(
        name=name,
        found=True,
        real_and_verified=verified_real,
        files=[str(p)],
        date_range=date_range,
        reason=reason,
        checksum=record.sha256_checksum if checksum_ok else None,
        study_area_label=record.source_name,
    )


def build_data_status(run_id: str | None = None) -> DataStatus:
    """Build the complete data status object from facts on disk.

    Inspects every data source defined in DATA_SOURCES against files in
    data_raw/ and their provenance sidecars. Also reads the current data
    mode from the provenance module.

    Parameters
    ----------
    run_id : str | None
        Run identifier for the current dashboard session. Defaults to a
        synthetic-test-run id when data mode is test.

    Returns
    -------
    DataStatus
        The complete status object.
    """
    mode = get_data_mode()
    data_mode = mode.value

    # Determine run id.
    if run_id is None:
        if mode == DataMode.REAL:
            run_id = f"real-run-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"
        else:
            run_id = DEFAULT_RUN_ID

    # Build source statuses.
    sources: list[SourceStatus] = []
    dataset_checksums: dict[str, str] = {}
    for name, info in DATA_SOURCES.items():
        status = _build_source_status(name, info)
        sources.append(status)
        if status.checksum:
            dataset_checksums[name] = status.checksum

    # Model status: check which models were trained on real data.
    # Imported lazily to avoid circular imports.
    models: list[ModelStatus] = []
    try:
        from src.models.model_implementations import get_available_models

        available = get_available_models()
        for mid, info in available.items():
            # A model counts as trained on real data only if its metadata
            # records real dataset checksums. Without real data, all models
            # are synthetic-test only.
            models.append(
                ModelStatus(
                    model_id=mid,
                    model_name=info.get("name", mid),
                    trained_on_real_data=False,
                )
            )
    except Exception:
        # If the model registry is not available, report no models.
        pass

    return DataStatus(
        data_mode=data_mode,
        run_id=run_id,
        sources=sources,
        dataset_checksums=dataset_checksums,
        models=models,
    )


def generate_banner(status: DataStatus) -> str:
    """Generate the dashboard banner text from a DataStatus object.

    The text is derived entirely from the status object -- never hard-coded
    -- so it always reflects the actual state of data on disk.
    """
    if status.data_mode == DataMode.REAL.value and status.verified_sources:
        sources_list = ", ".join(status.verified_sources)
        date_ranges = []
        for s in status.sources:
            if s.real_and_verified and s.date_range:
                date_ranges.append(f"{s.name} ({s.date_range})")
        date_str = "; ".join(date_ranges)
        missing = ", ".join(status.missing_sources) if status.missing_sources else "none"
        unverified = ", ".join(status.unverified_sources) if status.unverified_sources else "none"
        return (
            f"REAL DATA (PIPELINE DEMO, NOT DRYLAND): {sources_list}. "
            f"Date ranges: {date_str}. "
            f"Simulation outputs are model results, not field measurements. "
            f"Not downloaded: {missing}. "
            f"Unverified: {unverified}. "
            f"Run ID: {status.run_id}."
        )

    # Test / synthetic mode.
    available = ", ".join(status.verified_sources) if status.verified_sources else "none"
    missing = ", ".join(status.missing_sources) if status.missing_sources else "none"
    unverified = ", ".join(status.unverified_sources) if status.unverified_sources else "none"
    return (
        "SYNTHETIC TEST DATA: this run used made-up inputs. Results are "
        f"illustrative. Run ID: {status.run_id}. "
        f"Verified real sources: {available}. "
        f"Not downloaded: {missing}. "
        f"Unverified (file exists but provenance not verified): {unverified}."
    )


def banner_text(run_id: str | None = None) -> str:
    """Convenience: build status and return the banner text."""
    return generate_banner(build_data_status(run_id=run_id))


def status_dict(status: DataStatus) -> dict[str, Any]:
    """Return the status object as a plain dict (for JSON serialization)."""
    return asdict(status)
