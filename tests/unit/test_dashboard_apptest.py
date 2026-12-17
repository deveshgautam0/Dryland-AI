"""Area 13 — Dashboard functionality tests (AppTest).

Loads each dashboard page with Streamlit AppTest and asserts no exception.
All data SYNTHETIC; page files identified from src/dashboard/app.py PAGES
plus src/dashboard/app.py itself.
"""

from pathlib import Path

import pytest

try:
    from streamlit.testing.v1 import AppTest
except Exception:  # pragma: no cover - streamlit test helper missing
    AppTest = None

pytestmark = [pytest.mark.unit]

ROOT = Path(__file__).resolve().parent.parent.parent
PAGE_FILES = [
    "src/dashboard/app.py",
    "src/dashboard/pages/overview.py",
    "src/dashboard/pages/study_area.py",
    "src/dashboard/pages/geographic_map.py",
    "src/dashboard/pages/environmental_data.py",
    "src/dashboard/pages/structures.py",
    "src/dashboard/pages/scenarios.py",
    "src/dashboard/pages/simulation.py",
    "src/dashboard/pages/ai_predictions.py",
    "src/dashboard/pages/optimisation.py",
    "src/dashboard/pages/comparison.py",
    "src/dashboard/pages/export.py",
    "src/dashboard/pages/reporting.py",
]


@pytest.mark.skipif(AppTest is None, reason="streamlit.testing.AppTest not available")
@pytest.mark.parametrize("page", PAGE_FILES)
def test_dashboard_page_loads_without_exception(page):
    """Every dashboard page loads via AppTest with no exception."""
    at = AppTest.from_file(str(ROOT / page), default_timeout=60)
    at.run()
    assert not at.exception, f"Page {page} raised: {at.exception}"
