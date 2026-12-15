"""Stage 1 — Data ingestion end-to-end tests.

Real signatures (copied from source):
- IMDClient(data_dir=None, var_type="rain"); open_local(start_year, end_year,
  file_dir=None, fn_format=None) -> imdlib.IMD
  raises IMDClientError / IMDDataNotAvailableError
- CGWBClient(data_dir=None); ingest_file(file_path, date_column=None,
  parse_dates=True) -> pd.DataFrame; EXPECTED_COLUMNS incl. date/water_level
  raises CGWBClientError / CGWBDataNotAvailableError
- SoilClient(data_dir=None); ingest_file(file_path, layer=None,
  target_crs=None) -> gpd.GeoDataFrame; SUPPORTED_EXTENSIONS={.shp,.gpkg,.parquet}
  raises SoilClientError / SoilDataNotAvailableError
- NASAPowerClient(data_dir=None, base_url=...); fetch(...) requires network

All fixtures are SYNTHETIC test data in tmp_path — never written to data/,
never presented as real observations.
"""

from pathlib import Path

import pandas as pd
import pytest

from src.data_acquisition.cgwb_client import (
    CGWBClient,
    CGWBClientError,
    CGWBDataNotAvailableError,
)
from src.data_acquisition.imd_client import (
    IMDClient,
    IMDClientError,
    IMDDataNotAvailableError,
)
from src.data_acquisition.nasa_power_client import NASAPowerClient
from src.data_acquisition.soil_client import (
    SoilClient,
    SoilClientError,
    SoilDataNotAvailableError,
)

pytestmark = pytest.mark.e2e

CGWB_CSV_COLUMNS = [
    "date",
    "station_name",
    "station_code",
    "state",
    "district",
    "latitude",
    "longitude",
    "water_level",
]


def _write_cgwb_csv(path: Path) -> bytes:
    """Write a tiny synthetic CGWB CSV and return its original bytes."""
    df = pd.DataFrame(
        {
            "date": ["2024-01-01", "2024-04-01", "2024-08-01"],
            "station_name": ["Station A", "Station A", "Station A"],
            "station_code": ["STA001", "STA001", "STA001"],
            "state": ["RAJASTHAN", "RAJASTHAN", "RAJASTHAN"],
            "district": ["Jodhpur", "Jodhpur", "Jodhpur"],
            "latitude": [26.3, 26.3, 26.3],
            "longitude": [73.0, 73.0, 73.0],
            "water_level": [45.2, 46.1, 47.0],
        }
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(df.to_csv(index=False), encoding="utf-8")
    return path.read_bytes()


def test_imd_open_local_missing_files_raises_clear_error(tmp_path):
    """IMDClient.open_local must raise a clear error when .grd files are absent."""
    empty_dir = tmp_path / "imd_empty"
    empty_dir.mkdir()
    client = IMDClient(data_dir=empty_dir, var_type="rain")
    with pytest.raises(IMDClientError, match="not found"):
        client.open_local(start_year=2020, end_year=2020)


def test_imd_client_rejects_bad_var_type():
    with pytest.raises(ValueError, match="Only 'rain' variable type is supported"):
        IMDClient(data_dir="/tmp", var_type="temperature")


def test_cgwb_ingest_file_missing_file_raises_clear_error():
    """CGWBClient.ingest_file must raise a clear error for a missing file."""
    client = CGWBClient(data_dir="/tmp")
    with pytest.raises(CGWBDataNotAvailableError, match="not found"):
        client.ingest_file("/nonexistent/cgwb.csv")


def test_cgwb_ingest_file_unsupported_extension_raises_clear_error(tmp_path):
    bad = tmp_path / "bad.xyz"
    bad.write_text("not csv", encoding="utf-8")
    client = CGWBClient(data_dir=tmp_path)
    with pytest.raises(CGWBClientError, match="Unsupported file extension"):
        client.ingest_file(bad)


def test_cgwb_ingest_file_reads_valid_csv_and_leaves_raw_unchanged(tmp_path):
    """A valid synthetic CGWB CSV is read into a DataFrame; raw bytes unchanged."""
    csv_path = tmp_path / "cgwb_sample.csv"
    original_bytes = _write_cgwb_csv(csv_path)

    client = CGWBClient(data_dir=tmp_path)
    df = client.ingest_file(csv_path)

    assert isinstance(df, pd.DataFrame)
    assert len(df) == 3
    assert "water_level" in df.columns
    # Raw file must be unchanged by ingestion.
    assert csv_path.read_bytes() == original_bytes


def test_soil_ingest_file_missing_file_raises_clear_error():
    """SoilClient.ingest_file must raise a clear error for a missing file."""
    client = SoilClient(data_dir="/tmp")
    with pytest.raises(SoilDataNotAvailableError, match="not found"):
        client.ingest_file("/nonexistent/soil.shp")


def test_soil_ingest_file_unsupported_extension_raises_clear_error(tmp_path):
    bad = tmp_path / "bad.txt"
    bad.write_text("not a soil file", encoding="utf-8")
    client = SoilClient(data_dir=tmp_path)
    with pytest.raises(SoilClientError, match="Unsupported file extension"):
        client.ingest_file(bad)


def test_nasapower_client_refuses_network(no_network):
    """NASA POWER client must not access the network during an offline test."""
    client = NASAPowerClient(data_dir="/tmp/nasapower")
    with pytest.raises(RuntimeError, match="Network access attempted"):
        client.fetch(
            latitude=26.3,
            longitude=73.0,
            start_date="20240101",
            end_date="20240107",
            parameters=["PRECTOTCORR"],
        )


def test_data_sources_have_genuine_raw_files():
    """Stage 1: genuine raw data present for sources that were downloaded.

    5 of 7 sources have genuine data downloaded and verified:
    - IMD (rainfall), NASA POWER (meteorology), CGWB (groundwater),
    - Bhuvan NRSC (LULC), India Water Portal (boundaries)
    
    2 sources remain without data:
    - SRTM DEM (requires USGS ERS registration)
    - NBSS&LUP soil (requires portal registration/payment)
    """
    project_root = Path(__file__).resolve().parent.parent.parent
    expected_sources = {
        "imd": ["imd_rainfall_shimla_2021_2022_daily.nc"],
        "nasa_power": ["nasa_power_shimla_2021_2022_daily.json"],
        "cgwb": ["cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv"],
        "bhuvan": ["bhuvan_hp_shimla_lulc_2021_geotiff.tif"],
        "india_water_portal": ["hp_village_boundary_geojson.zip"],
    }
    missing_sources = {
        "srtm": "USGS ERS registration required",
        "nbss_lup": "Portal registration/payment required",
    }
    for source, expected_files in expected_sources.items():
        raw_dir = project_root / "data" / "raw" / source
        assert raw_dir.is_dir(), f"data/raw/{source} directory missing"
        files = [p for p in raw_dir.iterdir() if p.is_file() and p.name != ".gitkeep"]
        real_files = [f for f in files if not f.name.startswith(".DS_Store")]
        assert len(real_files) >= len(expected_files), (
            f"Missing genuine raw files in data/raw/{source}: expected {expected_files}, "
            f"found {[f.name for f in real_files]}"
        )
        # Verify each expected file exists
        for ef in expected_files:
            assert any(f.name == ef for f in real_files), (
                f"Expected file {ef} not found in data/raw/{source}"
            )
    # Verify missing sources have no data files
    for source, reason in missing_sources.items():
        raw_dir = project_root / "data" / "raw" / source
        if raw_dir.is_dir():
            files = [p for p in raw_dir.iterdir() if p.is_file() and p.name != ".gitkeep"]
            assert len(files) == 0, (
                f"Unexpected file in data/raw/{source} (should be empty): {[f.name for f in files]}"
            )
