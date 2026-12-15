"""Stage 9 — Dashboard integration end-to-end tests.

Real signatures (copied from source):
- src/dashboard/app.py: main() -> None; PAGES (list of 12 page dicts with
  key/title/module/func); each page module exposes render().
- Streamlit AppTest.from_file("src/dashboard/app.py").run() -> AppTest
  with .exception attribute.

A page that loads is NOT a working feature; this test checks that the app
and every page module import/load without exceptions, and that page count
matches the expected 12. Value parity with the backend is checked in
Step 6 (test_10_reports / test_11_full_workflow).
"""

import importlib

import pytest

from src.dashboard import app

pytestmark = pytest.mark.e2e

EXPECTED_PAGE_KEYS = [
    "overview", "study_area", "geographic_map", "environmental_data",
    "structures", "scenarios", "simulation", "ai_predictions",
    "optimisation", "comparison", "export", "reporting",
]


def test_dashboard_app_imports():
    """The dashboard app module imports without exception."""
    import src.dashboard.app as dashboard_app  # noqa: F401
    assert dashboard_app is app


def test_pages_structure():
    """PAGES has 12 entries, each with key/title/module/func."""
    assert len(app.PAGES) == len(EXPECTED_PAGE_KEYS)
    for page in app.PAGES:
        assert set(page.keys()) == {"key", "title", "module", "func"}
        assert page["func"] == "render"


def test_all_page_keys_match_expected():
    """The page keys are exactly the expected 12."""
    keys = [p["key"] for p in app.PAGES]
    assert keys == EXPECTED_PAGE_KEYS


def test_every_page_module_has_render():
    """Each page module imports and exposes a callable render()."""
    for page in app.PAGES:
        module = importlib.import_module(page["module"])
        assert hasattr(module, page["func"]), (
            f"Page '{page['key']}' module {page['module']} missing render()"
        )
        assert callable(getattr(module, page["func"]))


def test_session_state_defaults_contain_backend_keys():
    """Session-state defaults include the backend result keys used by pages."""
    defaults_keys = set()
    # _init_session_state defines defaults; inspect by reading source behavior
    # via a small rendering probe is not possible without a Streamlit runtime,
    # so we verify the documented default keys exist in the source.
    import inspect
    src = inspect.getsource(app._init_session_state)
    for key in [
        "simulation_output", "optimisation_output", "comparison_results",
        "rainfall_series", "et_series", "soil_group", "land_use",
        "catchment_area_m2", "groundwater_data",
    ]:
        assert key in src, f"Session state missing backend key '{key}'"


def test_apptest_app_loads_without_exception():
    """AppTest runs src/dashboard/app.py without raising an exception."""
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    project_root = Path(__file__).resolve().parent.parent.parent
    app_path = project_root / "src/dashboard/app.py"

    at = AppTest.from_file(str(app_path), default_timeout=60)
    at.run()
    # In this Streamlit version, at.exception is an empty ElementList (falsy)
    # when no exception occurred, not None.
    assert not at.exception, f"App threw: {at.exception}"
