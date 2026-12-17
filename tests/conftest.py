"""Pytest configuration and fixtures shared across the whole test suite.

Appended fixtures must not remove existing fixtures defined in sibling
conftest files (tests/e2e/conftest.py, tests/reliability/conftest.py).
"""

import socket
from pathlib import Path

import pytest

_REAL_CONNECT = socket.socket.connect
_REAL_CREATE = socket.create_connection
_LOOPBACK = {"127.0.0.1", "::1", "localhost"}
_ROOT = Path(__file__).resolve().parent.parent


def _allowed(address):
    if isinstance(address, (str, bytes)):  # unix socket path
        return True
    try:
        return address[0] in _LOOPBACK
    except (TypeError, IndexError):
        return True


@pytest.fixture(autouse=True)
def _block_network(request, monkeypatch):
    """Block outside network access unless the test is marked 'network'."""
    if request.node.get_closest_marker("network"):
        return

    def guarded_connect(self, address):
        if _allowed(address):
            return _REAL_CONNECT(self, address)
        raise RuntimeError(
            f"Network access blocked in test (not marked 'network'): {address!r}"
        )

    def guarded_create(address, *args, **kwargs):
        if _allowed(address):
            return _REAL_CREATE(address, *args, **kwargs)
        raise RuntimeError(
            f"Network access blocked in test (not marked 'network'): {address!r}"
        )

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
    monkeypatch.setattr(socket, "create_connection", guarded_create)


def pytest_collection_modifyitems(config, items):
    has_real = any((_ROOT / "data" / "raw").glob("*/*.provenance.json"))
    if has_real:
        return
    skip = pytest.mark.skip(
        reason="real datasets with provenance records not present in data/raw"
    )
    for item in items:
        if "real_data" in item.keywords:
            item.add_marker(skip)
