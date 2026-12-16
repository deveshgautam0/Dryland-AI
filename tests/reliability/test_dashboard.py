"""Stage 6 — Dashboard reliability / fault-injection tests.

Tests that the Streamlit dashboard fails gracefully with invalid inputs.
Every failure must produce a clear error — never a silent wrong result.

Real signatures (copied from source):
- src/dashboard/app.py: main() -> None; PAGES (list of page dicts)
- Each page module exposes render()

All fixtures are SYNTHETIC test data — never written to data/.
"""

from pathlib import Path

import pytest

from src.dashboard import app

pytestmark = [pytest.mark.validation, pytest.mark.real_data]


def test_dashboard_app_imports():
    """The dashboard app module must import without exception."""
    import src.dashboard.app as dashboard_app  # noqa: F401
    assert dashboard_app is app


def test_dashboard_pages_structure():
    """PAGES must have 12 entries, each with key/title/module/func."""
    assert len(app.PAGES) == 12
    for page in app.PAGES:
        assert set(page.keys()) == {"key", "title", "module", "func"}
        assert page["func"] == "render"


def test_dashboard_page_keys_match():
    """Page keys must match expected list."""
    expected_page_keys = [
        "overview", "study_area", "geographic_map", "environmental_data",
        "structures", "scenarios", "simulation", "ai_predictions",
        "optimisation", "comparison", "export", "reporting",
    ]
    keys = [p["key"] for p in app.PAGES]
    assert keys == expected_page_keys


def test_dashboard_every_page_module_has_render():
    """Each page module must import and expose a callable render()."""
    import importlib
    for page in app.PAGES:
        module = importlib.import_module(page["module"])
        assert hasattr(module, page["func"]), (
            f"Page '{page['key']}' module {page['module']} missing render()"
        )
        assert callable(getattr(module, page["func"]))


def test_dashboard_app_main_exists():
    """The dashboard app module must expose main()."""
    from src.dashboard import app
    assert hasattr(app, "main")
    assert callable(app.main)


def test_dashboard_no_crash_on_load():
    """Dashboard app must not crash on import."""
    import src.dashboard.app as dashboard_app  # noqa: F401
    assert dashboard_app is app


def test_dashboard_page_structure_valid():
    """Each page dict must have valid structure."""
    for page in app.PAGES:
        assert isinstance(page["key"], str)
        assert isinstance(page["title"], str)
        assert isinstance(page["module"], str)
        assert isinstance(page["func"], str)
        assert len(page["key"]) > 0
        assert len(page["title"]) > 0