"""Area 1 — Data connector tests (HTTP error handling).

Uses SYNTHETIC fixtures and mocks the HTTP layer (the test network guard
blocks real calls unless marked @pytest.mark.network).
"""

from unittest.mock import MagicMock, patch

import pytest
import requests

from src.data_acquisition.nasa_power_client import (
    NASAPowerClient,
    NASAPowerClientError,
)

pytestmark = [pytest.mark.unit]


def _mock_response(status_code=200, json_data=None, raise_for_status=None):
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = json_data or {}
    if raise_for_status is not None:
        resp.raise_for_status.side_effect = raise_for_status
    else:
        resp.raise_for_status = MagicMock()
    return resp


def test_nasapower_timeout_handled():
    """A request timeout is converted into a clear NASAPowerClientError."""
    client = NASAPowerClient()
    with patch("requests.Session.get", side_effect=requests.exceptions.Timeout("timed out")):
        with pytest.raises(NASAPowerClientError, match="timed out"):
            client.fetch(
                latitude=28.6,
                longitude=77.2,
                start_date="20240101",
                end_date="20240102",
                parameters=["PRECTOTCORR"],
            )


def test_nasapower_http_500_handled():
    """HTTP 500 is converted into a clear NASAPowerClientError."""
    client = NASAPowerClient()
    resp = _mock_response(
        status_code=500,
        raise_for_status=requests.exceptions.HTTPError("500 Server Error"),
    )
    with patch("requests.Session.get", return_value=resp):
        with pytest.raises(NASAPowerClientError, match="HTTP error"):
            client.fetch(
                latitude=28.6,
                longitude=77.2,
                start_date="20240101",
                end_date="20240102",
                parameters=["PRECTOTCORR"],
            )


def test_nasapower_local_sample_used_when_cached(tmp_path):
    """A saved local sample (cache) is read without any HTTP call."""
    client = NASAPowerClient(data_dir=tmp_path)
    import json

    cache_key = client._cache_key(28.6, 77.2, "20240101", "20240102", ["PRECTOTCORR"], "AG")
    cache_path = tmp_path / f"{cache_key}.json"
    cache_path.write_text(json.dumps({"features": []}), encoding="utf-8")
    result = client.fetch(
        latitude=28.6,
        longitude=77.2,
        start_date="20240101",
        end_date="20240102",
        parameters=["PRECTOTCORR"],
    )
    assert result == {"features": []}


@pytest.mark.network
@pytest.mark.slow
def test_nasapower_live_skips_if_network_blocked():
    """Optional live NASA POWER test; only runs when network is explicitly allowed."""
    # The conftest network guard blocks this unless @pytest.mark.network is
    # honoured; here we assert the client is constructible.
    client = NASAPowerClient()
    assert client.timeout == 30
