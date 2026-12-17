"""Pytest configuration and fixtures for reliability / fault-injection tests."""

import socket

import pytest


@pytest.fixture
def no_network(monkeypatch):
    """Refuse all network access during offline tests."""

    def refuse(*args, **kwargs):
        raise RuntimeError("Network access attempted during an offline test")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    return refuse
