"""Pytest configuration and fixtures for end-to-end integration tests."""

import socket

import pytest


def pytest_configure(config):
    config.addinivalue_line("markers", "e2e: end-to-end integration test")
    config.addinivalue_line("markers", "real_data: needs verified real datasets")


@pytest.fixture
def no_network(monkeypatch):
    """Refuse all network access during offline tests."""

    def refuse(*args, **kwargs):
        raise RuntimeError("Network access attempted during an offline test")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    return refuse


@pytest.fixture
def tmp_study_area(tmp_path):
    """A small synthetic study area for end-to-end workflow tests.

    Returns a dict with paths and parameters that label all data as
    SYNTHETIC test fixtures (never real observations).
    """
    area = tmp_path / "study_area"
    area.mkdir(parents=True, exist_ok=True)
    return {
        "root": area,
        "catchment_area_m2": 10000.0,
        "soil_group": "C",
        "land_use": "agricultural",
        "rainfall_mm_per_step": [10.0, 20.0, 15.0, 5.0, 25.0, 8.0, 12.0],
        "et_mm_per_step": [2.0, 3.0, 2.0, 1.0, 5.0, 1.5, 2.5],
        "start_date": "2024-06-01",
        "end_date": "2024-06-07",
        "seed": 42,
        "label": "SYNTHETIC_TEST_FIXTURE",
    }

