"""Tests for the NASA POWER data acquisition client (src/data_acquisition/nasa_power_client.py).

All tests use MOCKED API responses - no actual NASA POWER API calls are made.
NASA POWER data access is unverified (see docs/data_sources.md).
"""


from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
pytestmark = [pytest.mark.unit]
import requests

from src.data_acquisition.nasa_power_client import (
    NASAPowerClient,
    NASAPowerClientError,
    NASAPowerDataNotAvailableError,
)


# ---------------------------------------------------------------------------
# Fixtures: mocked NASA POWER API response
# ---------------------------------------------------------------------------

@pytest.fixture
def nasa_power_client(tmp_path: Path) -> NASAPowerClient:
    """Create a NASAPowerClient pointing at a temp directory."""
    return NASAPowerClient(data_dir=tmp_path / "nasa_power")


@pytest.fixture
def mock_nasa_power_response() -> dict:
    """Return a mocked NASA POWER JSON API response for a single point.

    This is SYNTHETIC test data - NOT real NASA POWER observations.
    Mimics the API response structure with features > properties > parameter.
    """
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [73.0, 26.0],  # [longitude, latitude]
                },
                "properties": {
                    "parameter": {
                        "PRECTOTCORR": {
                            "20200101": 0.0,
                            "20200102": 5.2,
                            "20200103": -999,  # missing value
                        },
                        "T2M": {
                            "20200101": 15.5,
                            "20200102": 16.1,
                            "20200103": 14.8,
                        },
                        "EVPTRNS": {
                            "20200101": 100.0,
                            "20200102": 120.0,
                            "20200103": 90.0,
                        },
                    }
                },
            }
        ],
    }


# ---------------------------------------------------------------------------
# Client initialization tests
# ---------------------------------------------------------------------------

def test_client_initialization(nasa_power_client: NASAPowerClient) -> None:
    """NASPowerClient should initialize with correct defaults."""
    assert nasa_power_client.base_url == NASAPowerClient.BASE_URL
    assert nasa_power_client.timeout == 30
    assert nasa_power_client.max_retries == 3
    assert nasa_power_client.data_dir.exists()


def test_client_custom_params(tmp_path: Path) -> None:
    """NASPowerClient should accept custom parameters."""
    client = NASAPowerClient(
        data_dir=tmp_path / "custom",
        timeout=60,
        max_retries=5,
        backoff_factor=1.0,
    )
    assert client.timeout == 60
    assert client.max_retries == 5


def test_default_parameters_count(nasa_power_client: NASAPowerClient) -> None:
    """Default parameters should not exceed the 20-parameter API limit."""
    assert len(nasa_power_client.DEFAULT_PARAMETERS) <= 20
    assert "PRECTOTCORR" in nasa_power_client.DEFAULT_PARAMETERS
    assert "EVPTRNS" in nasa_power_client.DEFAULT_PARAMETERS
    assert "EVLAND" in nasa_power_client.DEFAULT_PARAMETERS


# ---------------------------------------------------------------------------
# Date validation tests
# ---------------------------------------------------------------------------

def test_fetch_invalid_date_format(nasa_power_client: NASAPowerClient) -> None:
    """fetch should raise NASAPowerClientError for invalid date format."""
    with pytest.raises(NASAPowerClientError, match="YYYYMMDD format"):
        nasa_power_client.fetch(
            latitude=26.0,
            longitude=73.0,
            start_date="2020-01-01",  # wrong format
            end_date="20200131",
        )


def test_fetch_too_many_parameters(nasa_power_client: NASAPowerClient) -> None:
    """fetch should raise NASAPowerClientError for >20 parameters."""
    too_many = [f"PARAM_{i}" for i in range(21)]
    with pytest.raises(NASAPowerClientError, match="Maximum 20 parameters"):
        nasa_power_client.fetch(
            latitude=26.0,
            longitude=73.0,
            start_date="20200101",
            end_date="20200131",
            parameters=too_many,
        )


# ---------------------------------------------------------------------------
# Mocked API response tests
# ---------------------------------------------------------------------------

def test_fetch_success_with_mock(nasa_power_client: NASAPowerClient, mock_nasa_power_response: dict) -> None:
    """fetch should return parsed data on successful mocked API response."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = mock_nasa_power_response
    mock_response.raise_for_status.return_value = None

    with patch.object(nasa_power_client.session, "get", return_value=mock_response):
        result = nasa_power_client.fetch(
            latitude=26.0,
            longitude=73.0,
            start_date="20200101",
            end_date="20200103",
        )

    assert result == mock_nasa_power_response
    assert "features" in result


def test_fetch_404_raises_data_not_available(nasa_power_client: NASAPowerClient) -> None:
    """fetch should raise NASAPowerDataNotAvailableError on 404."""
    mock_response = MagicMock()
    mock_response.status_code = 404
    mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError("404")

    with patch.object(nasa_power_client.session, "get", return_value=mock_response):
        with pytest.raises(NASAPowerDataNotAvailableError):
            nasa_power_client.fetch(
                latitude=26.0,
                longitude=73.0,
                start_date="20200101",
                end_date="20200131",
            )


def test_fetch_connection_error(nasa_power_client: NASAPowerClient) -> None:
    """fetch should raise NASAPowerClientError on connection error."""
    with patch.object(
        nasa_power_client.session,
        "get",
        side_effect=requests.exceptions.ConnectionError("Network unreachable"),
    ):
        with pytest.raises(NASAPowerClientError, match="connection error"):
            nasa_power_client.fetch(
                latitude=26.0,
                longitude=73.0,
                start_date="20200101",
                end_date="20200131",
            )


def test_fetch_timeout(nasa_power_client: NASAPowerClient) -> None:
    """fetch should raise NASAPowerClientError on timeout."""
    with patch.object(
        nasa_power_client.session,
        "get",
        side_effect=requests.exceptions.Timeout("Request timed out"),
    ):
        with pytest.raises(NASAPowerClientError, match="timed out"):
            nasa_power_client.fetch(
                latitude=26.0,
                longitude=73.0,
                start_date="20200101",
                end_date="20200131",
            )


def test_fetch_invalid_json(nasa_power_client: NASAPowerClient) -> None:
    """fetch should raise NASAPowerClientError on invalid JSON response."""
    import json as json_module

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.raise_for_status.return_value = None
    mock_response.json.side_effect = json_module.JSONDecodeError(
        "Invalid JSON", "", 0
    )

    with patch.object(nasa_power_client.session, "get", return_value=mock_response):
        with pytest.raises(NASAPowerClientError, match="invalid JSON"):
            nasa_power_client.fetch(
                latitude=26.0,
                longitude=73.0,
                start_date="20200101",
                end_date="20200131",
            )


def test_fetch_missing_features(nasa_power_client: NASAPowerClient) -> None:
    """fetch should raise NASAPowerClientError on response missing features."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {"no_features": {}}

    with patch.object(nasa_power_client.session, "get", return_value=mock_response):
        with pytest.raises(NASAPowerClientError, match="missing 'features'"):
            nasa_power_client.fetch(
                latitude=26.0,
                longitude=73.0,
                start_date="20200101",
                end_date="20200131",
            )


# ---------------------------------------------------------------------------
# Caching tests
# ---------------------------------------------------------------------------

def test_cache_key_generation(nasa_power_client: NASAPowerClient) -> None:
    """_cache_key should generate a consistent string key."""
    key1 = nasa_power_client._cache_key(26.0, 73.0, "20200101", "20200131", ["PRECTOTCORR"], "AG")
    key2 = nasa_power_client._cache_key(26.0, 73.0, "20200101", "20200131", ["PRECTOTCORR"], "AG")
    assert key1 == key2
    assert "lat26.0" in key1
    assert "lon73.0" in key1


def test_list_cached_responses_empty(nasa_power_client: NASAPowerClient) -> None:
    """list_cached_responses should return empty list when no cache exists."""
    assert nasa_power_client.list_cached_responses() == []


def test_clear_cache(nasa_power_client: NASAPowerClient) -> None:
    """clear_cache should return 0 when no cache files exist."""
    count = nasa_power_client.clear_cache()
    assert count == 0


# ---------------------------------------------------------------------------
# Utility tests
# ---------------------------------------------------------------------------

def test_get_data_dir(nasa_power_client: NASAPowerClient) -> None:
    """get_data_dir should return the data directory path."""
    assert nasa_power_client.get_data_dir() == nasa_power_client.data_dir
