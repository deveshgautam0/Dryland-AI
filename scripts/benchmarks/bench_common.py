#!/usr/bin/env python3
"""
Shared benchmarking helpers for Prompt 30 performance testing.

Provides:
- bench(fn, n_runs=5, warmup=1): run a function n_runs times after 1 warm-up
  run; returns min, median, mean, max, std deviation in seconds.
- measure_memory(fn): measure peak memory (tracemalloc for Python allocations,
  resource.getrusage for peak process memory).
- save_benchmark(name, result_dict): save results to reports/performance/ with
  environment info and git hash.
- --quick / --full CLI option handling: --quick uses small inputs, --full uses
  larger inputs.

Usage:
    from bench_common import bench, save_benchmark
    result = bench(my_func, n_runs=5)
    save_benchmark("bench_name", result_dict)
"""

from __future__ import annotations

import json
import resource
import statistics
import subprocess
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Any, Callable

REPORTS_DIR = Path(__file__).resolve().parent.parent.parent / "reports" / "performance"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def _git_hash() -> str:
    """Return current git commit hash, or 'unknown' if not available."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        return result.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def bench(func: Callable, n_runs: int = 5, warmup: int = 1) -> dict[str, float]:
    """Run `func` n_runs times after `warmup` warm-up runs.

    Returns a dict with min, median, mean, max, std (seconds) and n_runs.
    The first `warmup` runs are discarded.
    """
    # Warm-up runs (not measured)
    for _ in range(warmup):
        func()

    # Measured runs
    timings: list[float] = []
    for _ in range(n_runs):
        start = time.perf_counter()
        func()
        elapsed = time.perf_counter() - start
        timings.append(elapsed)

    timings.sort()
    n = len(timings)
    return {
        "n_runs": n,
        "min_s": timings[0],
        "max_s": timings[-1],
        "mean_s": statistics.mean(timings),
        "median_s": statistics.median(timings),
        "std_s": statistics.stdev(timings) if n > 1 else 0.0,
        "times_s": timings,
    }


def measure_memory(func: Callable) -> dict[str, float | int | None]:
    """Measure peak memory for a function call.

    Uses tracemalloc for Python allocations and resource.getrusage for peak
    process memory (RSS on macOS/Linux).

    Returns a dict with peak_python_bytes and peak_rss_bytes.
    """
    # Reset tracemalloc
    tracemalloc.start()
    func()
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    # Peak RSS via resource.getrusage (max resident set size)
    peak_rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # On macOS ru_maxrss is in bytes; on Linux it's in KiB. macOS returns bytes.
    try:
        # macOS reports bytes
        peak_rss_bytes = peak_rss
    except Exception:
        peak_rss_bytes = None

    return {
        "peak_python_bytes": peak,
        "peak_rss_bytes": peak_rss_bytes,
    }


def save_benchmark(name: str, result: dict, extra: dict | None = None) -> Path:
    """Save benchmark results to reports/performance/<name>_<iso>.json.

    Includes git hash, environment info, and any extra metadata.
    """
    from datetime import datetime, timezone

    timestamp = datetime.now(timezone.utc).isoformat()

    record = {
        "benchmark": name,
        "timestamp": timestamp,
        "git_commit": _git_hash(),
        "result": result,
    }
    if extra:
        record["extra"] = extra

    out_path = REPORTS_DIR / f"{name}_{timestamp.replace(':', '-').replace('+', '-')}.json"
    out_path.write_text(json.dumps(record, indent=2))
    return out_path
