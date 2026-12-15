"""Provenance system tests for Prompt 28.

Tests that require_real():
- rejects a file with a missing provenance sidecar
- rejects a file whose SHA-256 checksum does not match the sidecar
- rejects a file with verified_real=false
- rejects a synthetic test fixture (name contains "synthetic")
- accepts a valid file with matching checksum and verified_real=true

All tests use tmp_path so no files are written to data/.
"""

import json
from pathlib import Path

import pytest

from src.utils.provenance import (
    DataMode,
    ProvenanceError,
    ProvenanceRecord,
    data_mode_label,
    get_data_mode,
    load_provenance,
    require_real,
    save_provenance,
    set_data_mode,
    sha256_file,
)

pytestmark = pytest.mark.validation


def _make_provenance_record(
    data_file: Path,
    verified_real: bool = True,
    source_name: str = "test-source",
) -> ProvenanceRecord:
    """Build a ProvenanceRecord for a test file."""
    return ProvenanceRecord(
        source_name=source_name,
        url_or_access_method="https://example.org/data/test.nc",
        retrieval_date="2026-12-15T00:00:00Z",
        retrieved_by="test_script.py",
        sha256_checksum=sha256_file(data_file),
        licence_or_terms="CC-BY-4.0",
        crs="EPSG:4326",
        spatial_extent={"west": 77.0, "south": 31.0, "east": 78.0, "north": 32.0},
        temporal_extent={"start_date": "2021-01-01", "end_date": "2022-12-31"},
        variables_and_units={"rainfall": "mm/day"},
        verified_real=verified_real,
    )


def _write_valid_sidecar(tmp_path: Path, filename: str) -> Path:
    """Create a data file and its valid provenance sidecar, return data file path."""
    data_file = tmp_path / filename
    data_file.write_text("test data content", encoding="utf-8")
    record = _make_provenance_record(data_file, verified_real=True)
    save_provenance(data_file, record)
    return data_file


def _write_unverified_sidecar(tmp_path: Path, filename: str) -> Path:
    """Create a data file with verified_real=false sidecar."""
    data_file = tmp_path / filename
    data_file.write_text("test data content", encoding="utf-8")
    record = _make_provenance_record(data_file, verified_real=False)
    save_provenance(data_file, record)
    return data_file


def _write_synthetic_sidecar(tmp_path: Path, filename: str) -> Path:
    """Create a synthetic-named data file with valid sidecar."""
    data_file = tmp_path / filename
    data_file.write_text("synthetic data", encoding="utf-8")
    record = _make_provenance_record(
        data_file, verified_real=True, source_name="synthetic-test"
    )
    save_provenance(data_file, record)
    return data_file


# ---------------------------------------------------------------------------
# require_real tests
# ---------------------------------------------------------------------------


def test_require_real_valid_file_passes(tmp_path):
    """A valid file with matching checksum and verified_real=true passes."""
    set_data_mode(DataMode.REAL)
    data_file = _write_valid_sidecar(tmp_path, "rainfall_2021.nc")
    record = require_real(data_file)
    assert record.verified_real is True
    assert record.source_name == "test-source"


def test_require_real_missing_sidecar_fails(tmp_path):
    """A data file with no provenance sidecar raises ProvenanceError."""
    set_data_mode(DataMode.REAL)
    data_file = tmp_path / "orphan.nc"
    data_file.write_text("no sidecar", encoding="utf-8")
    with pytest.raises(ProvenanceError, match="Provenance sidecar not found"):
        require_real(data_file)


def test_require_real_checksum_mismatch_fails(tmp_path):
    """An altered file whose checksum no longer matches raises ProvenanceError."""
    set_data_mode(DataMode.REAL)
    data_file = tmp_path / "rainfall.nc"
    data_file.write_text("original content", encoding="utf-8")
    record = _make_provenance_record(data_file, verified_real=True)
    save_provenance(data_file, record)

    # Alter the file after saving the sidecar.
    data_file.write_text("altered content", encoding="utf-8")
    with pytest.raises(ProvenanceError, match="checksum does not match"):
        require_real(data_file)


def test_require_real_unverified_fails(tmp_path):
    """A file with verified_real=false raises ProvenanceError."""
    set_data_mode(DataMode.REAL)
    data_file = _write_unverified_sidecar(tmp_path, "unverified.nc")
    with pytest.raises(ProvenanceError, match="verified_real=false"):
        require_real(data_file)


def test_require_real_synthetic_name_fails(tmp_path):
    """A file whose name contains 'synthetic' raises ProvenanceError."""
    set_data_mode(DataMode.REAL)
    data_file = _write_synthetic_sidecar(tmp_path, "SYNTHETIC_rainfall.nc")
    with pytest.raises(ProvenanceError, match="synthetic"):
        require_real(data_file)


def test_require_real_synthetic_prefix_fails(tmp_path):
    """A file whose name starts with synthetic_ raises ProvenanceError."""
    set_data_mode(DataMode.REAL)
    data_file = _write_synthetic_sidecar(tmp_path, "synthetic_rainfall.nc")
    with pytest.raises(ProvenanceError, match="synthetic"):
        require_real(data_file)


def test_require_real_nonexistent_file_fails(tmp_path):
    """A file that does not exist raises ProvenanceError."""
    set_data_mode(DataMode.REAL)
    missing = tmp_path / "does_not_exist.nc"
    with pytest.raises(ProvenanceError, match="Provenance sidecar not found"):
        require_real(missing)


# ---------------------------------------------------------------------------
# data_mode switch tests
# ---------------------------------------------------------------------------


def test_set_and_get_data_mode():
    """set_data_mode / get_data_mode toggle correctly."""
    set_data_mode(DataMode.REAL)
    assert get_data_mode() == DataMode.REAL
    set_data_mode("test")
    assert get_data_mode() == DataMode.TEST


def test_data_mode_label():
    """data_mode_label returns the correct visible label."""
    set_data_mode(DataMode.REAL)
    assert data_mode_label() == "REAL DATA"
    set_data_mode(DataMode.TEST)
    assert data_mode_label() == "TEST DATA"


# ---------------------------------------------------------------------------
# provenance round-trip test
# ---------------------------------------------------------------------------


def test_save_and_load_provenance_round_trip(tmp_path):
    """A provenance record saved and re-loaded matches the original."""
    data_file = tmp_path / "round_trip.nc"
    data_file.write_bytes(b"\x00\x01\x02\x03")
    record = _make_provenance_record(data_file, verified_real=True)
    saved_path = save_provenance(data_file, record)
    assert saved_path.exists()

    loaded = load_provenance(data_file)
    assert loaded.source_name == record.source_name
    assert loaded.sha256_checksum == record.sha256_checksum
    assert loaded.verified_real == record.verified_real
    assert loaded.crs == record.crs


def test_verify_checksum_matches():
    """verify_checksum returns True for a matching checksum."""
    p = Path("/tmp/_prov_checksum_test.nc")
    p.write_bytes(b"checksum test data")
    expected = sha256_file(p)
    from src.utils.provenance import verify_checksum

    assert verify_checksum(p, expected) is True
    assert verify_checksum(p, "wrong-checksum") is False
    p.unlink()


# ---------------------------------------------------------------------------
# list_unverified_files tests
# ---------------------------------------------------------------------------


def test_list_unverified_files_missing_sidecar(tmp_path):
    """A file with no sidecar is listed as unverified."""
    from src.utils.provenance import list_unverified_files

    data_dir = tmp_path / "raw"
    data_dir.mkdir()
    (data_dir / "orphan.nc").write_text("no sidecar", encoding="utf-8")
    result = list_unverified_files(data_dir)
    assert str(data_dir / "orphan.nc") in result


def test_list_unverified_files_unverified_flag(tmp_path):
    """A file with verified_real=false is listed as unverified."""
    from src.utils.provenance import list_unverified_files

    data_dir = tmp_path / "raw"
    data_dir.mkdir()
    _write_unverified_sidecar(data_dir, "unverified.nc")
    result = list_unverified_files(data_dir)
    assert any("unverified.nc" in r for r in result)


def test_list_unverified_files_valid_not_listed(tmp_path):
    """A valid verified file is NOT listed as unverified."""
    from src.utils.provenance import list_unverified_files

    data_dir = tmp_path / "raw"
    data_dir.mkdir()
    _write_valid_sidecar(data_dir, "valid.nc")
    result = list_unverified_files(data_dir)
    assert not any("valid.nc" in r for r in result)
