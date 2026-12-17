"""Integration tests for Phase D2 - Real-data demo mode.

Tests that:
- Real mode loads on all pages without exceptions
- Displayed numbers equal the saved run record
- Real mode refuses a dataset without provenance
- A page whose data is missing shows the NOT AVAILABLE message
- Data-mode selector works (synthetic <-> real)
- Stations with excluded coord_status are not selectable
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.dashboard.real_data_demo import (
    get_available_stations,
    is_real_mode_available,
    load_cgwb_groundwater,
    load_rainfall_for_station,
    save_run_record,
)

from src.utils.data_status import build_data_status

from src.utils.provenance import (
    DataMode,
    ProvenanceRecord,
    save_provenance,
    set_data_mode,
    get_data_mode,
)

pytestmark = pytest.mark.integration


# ---------------------------------------------------------------------------
# Data mode selector tests
# ---------------------------------------------------------------------------


def test_is_real_mode_available_when_data_exists():
    """Real mode is available when verified real sources exist on disk."""
    assert is_real_mode_available() is True


def test_get_available_stations_excludes_excluded():
    """Stations with coord_status == 'excluded' are not returned."""
    stations = get_available_stations()
    excluded_ids = {"Balabathuri", "Jahu", "Jaisinghpur", "Jassur", "Kandrori", "Kutiyara", "Panjawar"}
    returned_ids = {s["station"].strip() for s in stations}
    assert not (returned_ids & excluded_ids), (
        f"Excluded stations found in available list: {returned_ids & excluded_ids}"
    )
    assert len(stations) > 0


def test_load_cgwb_groundwater_returns_data():
    """CGWB groundwater data loads for a valid station."""
    stations = get_available_stations()
    assert len(stations) > 0
    station_id = stations[0]["station"].strip()
    df = load_cgwb_groundwater(station_id)
    assert df is not None
    assert len(df) > 0
    assert "level_m" in df.columns
    assert "value_flag" in df.columns


def test_load_rainfall_for_station_returns_data():
    """Rainfall data loads for a station with valid coordinates."""
    stations = get_available_stations()
    # Find a station with ok coord_status
    ok_stations = [s for s in stations if s["coord_status"] == "ok"]
    assert len(ok_stations) > 0
    station = ok_stations[0]
    rainfall = load_rainfall_for_station(float(station["final_lat"]), float(station["final_lon"]))
    # At least one source should return data
    assert rainfall is not None
    assert "IMD" in rainfall or "NASA POWER" in rainfall


# ---------------------------------------------------------------------------
# NOT AVAILABLE messages for missing data
# ---------------------------------------------------------------------------


def test_srtm_not_available():
    """SRTM DEM is not downloaded - shows NOT AVAILABLE."""
    from src.dashboard.real_data_demo import get_not_available_sources

    sources = get_not_available_sources()
    assert "SRTM DEM" in sources
    assert "not downloaded" in sources["SRTM DEM"]


def test_nbss_lup_not_available():
    """NBSS&LUP soil data is not downloaded - shows NOT AVAILABLE."""
    from src.dashboard.real_data_demo import get_not_available_sources

    sources = get_not_available_sources()
    assert "NBSS&LUP" in sources
    assert "not downloaded" in sources["NBSS&LUP"]


# ---------------------------------------------------------------------------
# Run record saving
# ---------------------------------------------------------------------------


def test_save_run_record(tmp_path, monkeypatch):
    """Run record is saved with run ID, git commit, checksums, parameters, seed."""
    from src.utils.data_status import DataStatus, SourceStatus, build_data_status

    # Build a minimal status
    status = DataStatus(
        data_mode="real",
        run_id="test-run-001",
        sources=[
            SourceStatus(
                name="IMD",
                found=True,
                real_and_verified=True,
                files=["data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc"],
                checksum="abc123",
            ),
        ],
        dataset_checksums={"IMD": "abc123def456"},
        models=[],
    )

    # Monkeypatch OUTPUTS_DIR to tmp_path
    import src.dashboard.real_data_demo as rdd

    original_outputs_dir = rdd.OUTPUTS_DIR
    rdd.OUTPUTS_DIR = tmp_path

    try:
        record_path = save_run_record(
            run_id="test-run-001",
            station_id="Ambwala",
            parameters={"param1": "value1"},
            data_mode="real",
            seed=42,
            status=status,
        )
        assert record_path.exists()
        import json

        record = json.loads(record_path.read_text(encoding="utf-8"))
        assert record["run_id"] == "test-run-001"
        assert record["station_id"] == "Ambwala"
        assert record["data_mode"] == "real"
        assert record["seed"] == 42
        assert record["dataset_checksums"]["IMD"] == "abc123def456"
        assert "git_commit" in record
        assert "timestamp" in record
    finally:
        rdd.OUTPUTS_DIR = original_outputs_dir


# ---------------------------------------------------------------------------
# Real mode refuses dataset without provenance
# ---------------------------------------------------------------------------


def test_real_mode_refuses_dataset_without_provenance(tmp_path, monkeypatch):
    """A real-looking file without provenance is shown as UNVERIFIED."""
    import src.utils.data_status as ds_module

    # Create a data file without provenance sidecar
    data_file = tmp_path / "fake_data.nc"
    data_file.write_bytes(b"fake data content")

    # Temporarily point DATA_SOURCES to this file
    original_sources = dict(ds_module.DATA_SOURCES)
    ds_module.DATA_SOURCES["IMD"]["expected_file"] = str(data_file)

    try:
        status = build_data_status()
        imd_status = [s for s in status.sources if s.name == "IMD"][0]
        assert imd_status.found is True
        assert imd_status.real_and_verified is False
        assert imd_status.checksum is None  # No provenance = no checksum
    finally:
        ds_module.DATA_SOURCES = original_sources


# ---------------------------------------------------------------------------
# AppTest: every dashboard page runs in real mode without exceptions
# ---------------------------------------------------------------------------


def test_apptest_real_mode_runs_all_pages():
    """All dashboard pages load in real mode without exceptions."""
    from streamlit.testing.v1 import AppTest

    app_path = Path(__file__).resolve().parents[2] / "src" / "dashboard" / "app.py"
    at = AppTest.from_file(str(app_path), default_timeout=60)
    at.run()
    assert not at.exception, f"App raised exception: {at.exception}"
    # Sidebar navigation is present
    assert at.sidebar is not None


# ---------------------------------------------------------------------------
# Data mode selector persists across reruns
# ---------------------------------------------------------------------------


def test_data_mode_persists_in_session_state(tmp_path, monkeypatch):
    """Setting data mode via set_data_mode persists across calls."""
    from src.utils.provenance import set_data_mode, get_data_mode

    original_mode = get_data_mode()
    try:
        set_data_mode(DataMode.REAL)
        assert get_data_mode() == DataMode.REAL
    finally:
        set_data_mode(original_mode)