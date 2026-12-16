#!/usr/bin/env python3
"""
Benchmark: Dashboard loading (Prompt 30, Step 3).

Measures Streamlit app startup and page rendering using Streamlit's AppTest.

Usage:
    python scripts/benchmarks/bench_dashboard.py [--quick|--full]

Outputs:
    reports/performance/bench_dashboard_<iso>.json
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from scripts.benchmarks.bench_common import bench, save_benchmark

DASHBOARD_PATH = str(Path(__file__).resolve().parent.parent.parent / "src/dashboard/app.py")


def bench_dashboard_load() -> dict:
    """Benchmark loading the Streamlit dashboard app."""
    from streamlit.testing.v1 import AppTest

    def run():
        at = AppTest.from_file(DASHBOARD_PATH, default_timeout=60)
        at.run()
        return at

    result = bench(run, n_runs=3)
    return {
        "dashboard_load_s": result,
        "app_path": DASHBOARD_PATH,
    }


def bench_dashboard_pages() -> dict:
    """Benchmark loading the Streamlit dashboard app (pages are loaded as part of app load)."""
    from streamlit.testing.v1 import AppTest

    from src.dashboard import app

    page_names = [p["key"] for p in app.PAGES]
    results = {}

    for page_key in page_names:
        def run_page(page_key=page_key):
            at = AppTest.from_file(DASHBOARD_PATH, default_timeout=60)
            at.run()
            return at

        result = bench(run_page, n_runs=3)
        results[page_key] = result

    return results


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Benchmark dashboard")
    parser.add_argument("--quick", action="store_true", help="Quick run")
    parser.add_argument("--full", action="store_true", help="Full run")
    args = parser.parse_args()

    all_results = {}

    print("=== Benchmark: Dashboard Load ===")
    load = bench_dashboard_load()
    all_results["dashboard_load"] = load
    save_benchmark("bench_dashboard_load", load)

    print("=== Benchmark: Dashboard Pages ===")
    pages = bench_dashboard_pages()
    all_results["dashboard_pages"] = pages
    save_benchmark("bench_dashboard_pages", pages)

    print("\nDone. Results saved to reports/performance/")


if __name__ == "__main__":
    main()
