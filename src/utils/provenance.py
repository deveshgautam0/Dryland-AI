"""Provenance tracking and real-data enforcement for the Dryland Water Harvesting project.

Every file in data/raw/ must have a matching sidecar file
<datafile>.provenance.json with fields documenting its origin. The
require_real() function verifies a file's provenance before it is used
in any pipeline step when data_mode is "real".

Data mode:
  - "real": every pipeline/model/simulation/report input must pass
    require_real(). Synthetic data is rejected with a clear error.
  - "test": all outputs and reports must carry a visible "TEST DATA" label.

Usage:
    from src.utils.provenance import require_real, set_data_mode, get_data_mode

    set_data_mode("real")
    require_real("data/raw/nasa_power/rainfall_2021.nc")  # raises if unverified
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any


class DataMode(str, Enum):
    REAL = "real"
    TEST = "test"


# Global data mode. Defaults to "test" so that existing code paths using
# synthetic test fixtures continue to work unchanged.
_data_mode: DataMode = DataMode.TEST


@dataclass
class ProvenanceRecord:
    """Metadata documenting the origin and verification status of a data file."""

    source_name: str
    url_or_access_method: str
    retrieval_date: str
    retrieved_by: str  # script name or "manual"
    sha256_checksum: str
    licence_or_terms: str
    crs: str
    spatial_extent: dict[str, float]  # {west, south, east, north}
    temporal_extent: dict[str, str]  # {start_date, end_date}
    variables_and_units: dict[str, str]  # {variable: unit}
    verified_real: bool = False
    corrections: list[dict] = field(default_factory=list)
    data_checksum_verified: dict | None = None


@dataclass
class ProvenanceSidecar:
    """A provenance sidecar file paired with a data file."""

    data_file: str  # relative path to the data file
    provenance: ProvenanceRecord


class ProvenanceError(Exception):
    """Raised when a data file's provenance is missing, invalid, or unverified."""


def set_data_mode(mode: str | DataMode) -> None:
    """Set the global data mode.

    Parameters
    ----------
    mode : str or DataMode
        "real" or "test".
    """
    global _data_mode
    if isinstance(mode, str):
        mode = DataMode(mode.lower())
    if mode not in (DataMode.REAL, DataMode.TEST):
        raise ValueError(f"Invalid data mode: {mode}. Use 'real' or 'test'.")
    _data_mode = mode


def get_data_mode() -> DataMode:
    """Return the current global data mode."""
    return _data_mode


def sha256_file(path: Path | str) -> str:
    """Compute the SHA-256 checksum of a file."""
    p = Path(path)
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sidecar_path(data_file: Path | str) -> Path:
    """Return the path to the provenance sidecar for a data file."""
    return Path(str(data_file) + ".provenance.json")


def load_provenance(data_file: Path | str) -> ProvenanceRecord:
    """Load a provenance sidecar for a data file.

    Parameters
    ----------
    data_file : str or Path
        Path to the data file (the sidecar is data_file + ".provenance.json").

    Returns
    -------
    ProvenanceRecord

    Raises
    ------
    FileNotFoundError
        If the sidecar does not exist.
    json.JSONDecodeError
        If the sidecar is not valid JSON.
    """
    p = Path(data_file)
    sp = sidecar_path(p)
    if not sp.exists():
        raise FileNotFoundError(
            f"Provenance sidecar not found: {sp}. "
            f"Every file in data/raw/ must have a matching .provenance.json."
        )
    with open(sp, "r", encoding="utf-8") as f:
        raw = json.load(f)
    # The sidecar wraps the record under the "provenance" key.
    record_raw = raw.get("provenance", raw)
    return ProvenanceRecord(**record_raw)


def save_provenance(data_file: Path | str, record: ProvenanceRecord) -> Path:
    """Save a provenance sidecar for a data file.

    Returns the path to the written sidecar.
    """
    p = Path(data_file)
    sp = sidecar_path(p)
    sidecar = {
        "data_file": str(p),
        "provenance": asdict(record),
    }
    sp.write_text(json.dumps(sidecar, indent=2), encoding="utf-8")
    return sp


def verify_checksum(data_file: Path | str, expected: str) -> bool:
    """Return True if the file's SHA-256 matches the expected value."""
    try:
        actual = sha256_file(data_file)
    except FileNotFoundError:
        return False
    return actual == expected


def require_real(path: Path | str) -> ProvenanceRecord:
    """Verify that a data file is real and verified before use.

    This function must be called by every pipeline, model, simulation, and
    report step when data_mode is "real". It raises ProvenanceError if:

    - The provenance sidecar is missing.
    - The file's SHA-256 checksum does not match the sidecar.
    - verified_real is false.
    - The data file name or sidecar flags it as synthetic.

    Parameters
    ----------
    path : str or Path
        Path to the data file.

    Returns
    -------
    ProvenanceRecord
        The verified provenance record.

    Raises
    ------
    ProvenanceError
        If any provenance check fails.
    """
    p = Path(path)

    # Reject synthetic test fixtures by name anywhere in the path.
    name = p.name.lower()
    if "synthetic" in name or name.startswith("synthetic_"):
        raise ProvenanceError(
            f"File '{p}' is flagged as synthetic (name contains 'synthetic'). "
            f"Real data mode requires genuine data only."
        )

    # Load the sidecar.
    try:
        record = load_provenance(p)
    except FileNotFoundError as exc:
        raise ProvenanceError(str(exc)) from exc

    # Check verified_real flag.
    if not record.verified_real:
        raise ProvenanceError(
            f"File '{p}' has verified_real=false in its provenance sidecar. "
            f"It has not passed Step 4 verification checks."
        )

    # Verify checksum matches.
    if not verify_checksum(p, record.sha256_checksum):
        raise ProvenanceError(
            f"File '{p}' SHA-256 checksum does not match its provenance "
            f"sidecar. Expected {record.sha256_checksum}, "
            f"got {sha256_file(p)}. File may have been altered."
        )

    return record


def data_mode_label() -> str:
    """Return a visible label for the current data mode."""
    if _data_mode == DataMode.REAL:
        return "REAL DATA"
    return "TEST DATA"


def require_test_label() -> str:
    """Return the label that test-mode outputs/reports must carry."""
    return "TEST DATA — synthetic fixture, not real observations"


def validate_data_file(path: Path | str) -> dict[str, Any]:
    """Validate a data file's provenance and return a summary dict.

    Used by pipeline steps to record which data files were consumed.
    """
    record = require_real(path)
    return {
        "file": str(path),
        "source_name": record.source_name,
        "retrieval_date": record.retrieval_date,
        "sha256_checksum": record.sha256_checksum,
        "verified_real": record.verified_real,
        "data_mode": get_data_mode().value,
    }


def list_unverified_files(data_dir: Path | str = "data/raw") -> list[str]:
    """Return paths to files in data_dir that lack a valid provenance sidecar
    or have verified_real=false."""
    d = Path(data_dir)
    if not d.exists():
        return []
    unverified: list[str] = []
    for f in sorted(d.rglob("*")):
        if f.is_file() and not f.name.endswith(".provenance.json"):
            sp = sidecar_path(f)
            if not sp.exists():
                unverified.append(str(f))
                continue
            try:
                record = load_provenance(f)
                if not record.verified_real:
                    unverified.append(str(f))
            except Exception:
                unverified.append(str(f))
    return unverified
