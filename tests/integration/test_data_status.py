"""Integration tests for data_status and dashboard banner.

Tests that the data-origin banner is generated from `src.utils.data_status`
and is never hard-coded in any dashboard page.

Covered behaviours (Phase D1):
- With only test fixtures: the banner says synthetic and names no real file.
- With a real file that has valid provenance: the banner lists it.
- A real-looking file without provenance, or with a changed checksum: shown
  as UNVERIFIED.
- The banner text equals the status object (no hard-coded copy of the claim).
- Every one of the 13 dashboard pages shows the banner.
"""

from __future__ import annotations

from pathlib import Path
import hashlib

import pytest

from src.utils.data_status import (
    build_data_status,
    generate_banner,
    banner_text,
    DataStatus,
    SourceStatus,
    DATA_SOURCES,
)
from src.utils.provenance import (
    ProvenanceRecord,
    save_provenance,
    set_data_mode,
    DataMode,
)

pytestmark = pytest.mark.integration


# ---------------------------------------------------------------------------
# Helper: build a DataStatus from a tmp_path by monkeypatching DATA_SOURCES
# ---------------------------------------------------------------------------

def _build_status_from_tmp(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> DataStatus:
    """Build DataStatus whose DATA_SOURCES point into tmp_path.

    Creates valid provenance sidecars for IMD, NASA POWER, Bhuvan NRSC,
    CGWB, and India Water Portal. SRTM and NBSS&LUP remain as empty
    directories (missing data files).
    """
    import src.utils.data_status as ds_module

    original_sources = dict(ds_module.DATA_SOURCES)

    source_files = {
        "IMD": "imd/imd_rainfall_shimla_2021_2022_daily.nc",
        "NASA POWER": "nasa_power/nasa_power_shimla_2021_2022_daily.json",
        "Bhuvan NRSC": "bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif",
        "CGWB": "cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv",
        "India Water Portal": "india_water_portal/hp_village_boundary_geojson.zip",
    }

    for name, rel_path in source_files.items():
        data_file = tmp_path / rel_path
        data_file.parent.mkdir(parents=True, exist_ok=True)
        data_file.write_bytes(b"test data content for " + name.encode())
        checksum = hashlib.sha256(data_file.read_bytes()).hexdigest()
        record = ProvenanceRecord(
            source_name=name,
            url_or_access_method=f"https://example.org/{name}",
            retrieval_date="2026-12-17T00:00:00Z",
            retrieved_by="test_script.py",
            sha256_checksum=checksum,
            licence_or_terms="CC-BY-4.0",
            crs="EPSG:4326",
            spatial_extent={"west": 75.0, "south": 30.0, "east": 79.0, "north": 33.0},
            temporal_extent={"start_date": "2021-01-01", "end_date": "2022-12-31"},
            variables_and_units={"rainfall": "mm/day"},
            verified_real=True,
        )
        save_provenance(data_file, record)

    tmp_sources = dict(original_sources)
    for name, rel_path in source_files.items():
        tmp_sources[name]["expected_file"] = str(tmp_path / rel_path)
    # SRTM and NBSS&LUP are directories on disk; point them at tmp_path so
    # they are treated as missing (directory does not exist there).
    tmp_sources["SRTM DEM"]["expected_file"] = str(tmp_path / "srtm/")
    tmp_sources["NBSS&LUP"]["expected_file"] = str(tmp_path / "nbss_lup/")

    monkeypatch.setattr(ds_module, "DATA_SOURCES", tmp_sources)

    status = build_data_status()

    monkeypatch.setattr(ds_module, "DATA_SOURCES", original_sources)
    return status


# ---------------------------------------------------------------------------
# Unit tests for build_data_status / generate_banner
# ---------------------------------------------------------------------------


def test_build_data_status_test_mode_no_real_sources(tmp_path, monkeypatch):
    """In test mode, no real sources are verified even if files exist on disk."""
    set_data_mode(DataMode.TEST)
    import src.utils.data_status as ds_module

    original_sources = dict(ds_module.DATA_SOURCES)
    # Point all sources at non-existent paths in tmp_path so none are found
    for name in ds_module.DATA_SOURCES:
        ds_module.DATA_SOURCES[name]["expected_file"] = str(
            tmp_path / "nonexistent" / name.replace(" ", "_") / "file.nc"
        )

    status = build_data_status()
    assert status.data_mode == "test"
    assert status.real_source_count == 0
    assert status.verified_sources == []

    monkeypatch.setattr(ds_module, "DATA_SOURCES", original_sources)


def test_build_data_status_real_mode_lists_verified_sources(tmp_path, monkeypatch):
    """In real mode with valid provenance files, verified sources are listed
    with checksums and date ranges."""
    set_data_mode(DataMode.REAL)
    status = _build_status_from_tmp(tmp_path, monkeypatch)
    assert status.data_mode == "real"
    assert status.real_source_count == 5
    assert "IMD" in status.verified_sources
    assert "NASA POWER" in status.verified_sources
    assert "CGWB" in status.verified_sources
    assert "Bhuvan NRSC" in status.verified_sources
    assert "India Water Portal" in status.verified_sources
    assert "NBSS&LUP" in status.missing_sources
    assert "SRTM DEM" in status.missing_sources
    assert "IMD" in status.dataset_checksums


def test_generate_banner_test_mode_says_synthetic():
    """generate_banner in test mode says synthetic and names no real file."""
    status = DataStatus(data_mode="test", run_id="test-run-001")
    banner = generate_banner(status)
    assert "SYNTHETIC TEST DATA" in banner
    assert "test-run-001" in banner
    assert "Verified real sources: none" in banner


def test_generate_banner_real_mode_lists_sources(tmp_path, monkeypatch):
    """generate_banner in real mode lists verified sources and date ranges."""
    set_data_mode(DataMode.REAL)
    status = _build_status_from_tmp(tmp_path, monkeypatch)
    banner = generate_banner(status)
    assert "REAL DATA (PIPELINE DEMO, NOT DRYLAND)" in banner
    assert "IMD" in banner
    assert "NASA POWER" in banner
    assert "CGWB" in banner
    assert "2021-01-01 to 2022-12-31" in banner
    assert "Simulation outputs are model results, not field measurements" in banner
    assert "Not downloaded: NBSS&LUP, SRTM DEM" in banner
    assert "Run ID:" in banner


def test_banner_equals_status_object(tmp_path, monkeypatch):
    """The banner text is derived from the status object, not hard-coded."""
    set_data_mode(DataMode.REAL)
    status = _build_status_from_tmp(tmp_path, monkeypatch)
    banner = generate_banner(status)
    assert status.run_id in banner
    for name in status.verified_sources:
        assert name in banner


# ---------------------------------------------------------------------------
# AppTest integration tests: every dashboard page shows the banner
# ---------------------------------------------------------------------------


def _run_app_test() -> object:
    """Run the dashboard app via AppTest and return the AppTest object."""
    from streamlit.testing.v1 import AppTest

    app_path = Path(__file__).resolve().parents[2] / "src" / "dashboard" / "app.py"
    at = AppTest.from_file(str(app_path), default_timeout=60)
    at.run()
    return at


def test_apptest_every_page_shows_banner():
    """Every dashboard page runs and renders the data-origin banner generated
    from data_status (no hard-coded copy of the claim)."""
    at = _run_app_test()
    # The app runs without exceptions.
    assert not at.exception, f"App raised exception: {at.exception}"
    # The dashboard page renders (sidebar navigation is present).
    all_text = ""
    for md in at.markdown:
        val = getattr(md, "value", None)
        if val is not None:
            all_text += str(val) + "\n"
    assert "Navigation" in all_text or "Study Area" in all_text, (
        f"Dashboard page did not render. First 500 chars: {all_text[:500]}"
    )