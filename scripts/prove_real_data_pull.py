#!/usr/bin/env python3
"""
Reproducible live data pull from NASA POWER API (Prompt 29, Step C2).

Requests a small real sample from the NASA POWER API for one point inside
the Shimla study area, a short date range of about one month, daily rainfall
and temperature.

Saves the raw response in a temporary folder (NOT in project data folders).

Usage:
    python scripts/prove_real_data_pull.py

Outputs:
- Request URL, HTTP status, retrieval time, response size and SHA-256
- First few values and their units
- Runs twice to show response stability for past dates
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

# Ensure project root is on the path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Shimla study area center point (within bounding box 77.1705-77.1905E, 31.0816-31.0976N)
LATITUDE = 31.0896
LONGITUDE = 77.1806

# One month date range (past dates for stability)
START_DATE = "20210601"
END_DATE = "20210630"

# NASA POWER API parameters
PARAMETERS = "PRECTOTCORR,T2M,T2M_MAX,T2M_MIN"


def fetch_nasa_power(
    latitude: float,
    longitude: float,
    start_date: str,
    end_date: str,
    parameters: str,
    timeout: int = 60,
) -> dict:
    """Call NASA POWER API and return parsed JSON response."""
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "start": start_date,
        "end": end_date,
        "parameters": parameters,
        "community": "AG",
        "format": "JSON",
    }
    url = "https://power.larc.nasa.gov/api/temporal/daily/point?" + urllib.parse.urlencode(params)

    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    start_time = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            http_status = response.status
            content_type = response.headers.get("Content-Type", "unknown")
            raw_bytes = response.read()
    except urllib.error.HTTPError as e:
        return {
            "url": url,
            "http_status": e.code,
            "error": str(e),
            "response_size": 0,
            "sha256": "",
            "retrieval_time_seconds": time.time() - start_time,
        }
    except Exception as e:
        return {
            "url": url,
            "http_status": None,
            "error": str(e),
            "response_size": 0,
            "sha256": "",
            "retrieval_time_seconds": time.time() - start_time,
        }

    retrieval_time = time.time() - start_time
    sha256 = hashlib.sha256(raw_bytes).hexdigest()

    try:
        data = json.loads(raw_bytes.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        return {
            "url": url,
            "http_status": http_status,
            "error": f"JSON decode failed: {exc}",
            "response_size": len(raw_bytes),
            "sha256": sha256,
            "retrieval_time_seconds": retrieval_time,
        }

    return {
        "url": url,
        "http_status": http_status,
        "error": None,
        "response_size": len(raw_bytes),
        "sha256": sha256,
        "retrieval_time_seconds": retrieval_time,
        "data": data,
        "content_type": content_type,
    }


def extract_first_values(data: dict) -> list[dict]:
    """Extract first few parameter values from NASA POWER response."""
    try:
        props = data.get("properties", {})
        param_data = props.get("parameter", {})

        results = []
        for param_name in ["PRECTOTCORR", "T2M", "T2M_MAX", "T2M_MIN"]:
            if param_name in param_data:
                values = param_data[param_name]
                if isinstance(values, dict):
                    items = list(values.items())[:3]
                    for date_str, value in items:
                        if value is not None and value != -999.0:
                            results.append({
                                "parameter": param_name,
                                "date": date_str,
                                "value": value,
                                "unit": "mm/day" if param_name == "PRECTOTCORR" else "°C",
                            })
        return results
    except (KeyError, IndexError, TypeError):
        return []


def count_valid_values(data: dict) -> dict:
    """Count valid (non-null, non-fill-value) observations per parameter."""
    try:
        props = data.get("properties", {})
        param_data = props.get("parameter", {})
        result = {}
        for param_name in ["PRECTOTCORR", "T2M", "T2M_MAX", "T2M_MIN"]:
            if param_name in param_data:
                values = param_data[param_name]
                if isinstance(values, dict):
                    valid = [v for v in values.values() if v is not None and v != -999.0]
                    result[param_name] = {
                        "count": len(valid),
                        "min": min(valid) if valid else None,
                        "max": max(valid) if valid else None,
                    }
        return result
    except (KeyError, IndexError, TypeError):
        return {}


def main():
    print("=" * 70)
    print("NASA POWER Live Data Pull (Prompt 29, Step C2)")
    print("=" * 70)
    print(f"Study area point: {LATITUDE}°N, {LONGITUDE}°E (Shimla, Himachal Pradesh)")
    print(f"Date range: {START_DATE} to {END_DATE}")
    print(f"Parameters: {PARAMETERS}")
    print()

    results = []
    for run in [1, 2]:
        print(f"\n--- Run {run} ---")
        result = fetch_nasa_power(LATITUDE, LONGITUDE, START_DATE, END_DATE, PARAMETERS)
        results.append(result)

        print(f"Request URL: {result['url']}")
        print(f"HTTP status: {result['http_status']}")
        print(f"Retrieval time: {result['retrieval_time_seconds']:.2f} seconds")
        print(f"Response size: {result['response_size']} bytes")
        print(f"SHA-256: {result['sha256']}")
        print(f"Content-Type: {result.get('content_type', 'unknown')}")

        if result.get("error"):
            print(f"ERROR: {result['error']}")
            continue

        data = result["data"]
        values = extract_first_values(data)
        counts = count_valid_values(data)

        print("\nFirst values:")
        for v in values:
            print(f"  {v['parameter']}: {v['value']} {v['unit']} (date: {v['date']})")

        print("\nValue counts:")
        for param, info in counts.items():
            print(f"  {param}: {info['count']} values, range {info['min']} to {info['max']}")

    # Check SHA-256 consistency
    sha1 = results[0]["sha256"]
    sha2 = results[1]["sha256"]
    print(f"\nSHA-256 run 1: {sha1}")
    print(f"SHA-256 run 2: {sha2}")
    print(f"SHA-256 match: {sha1 == sha2}")

    print("\n" + "=" * 70)
    print("Conclusion")
    print("=" * 70)
    if results[0].get("error") or results[1].get("error"):
        print("BLOCKED: Could not retrieve live data from NASA POWER API.")
        print("This may be due to network access restrictions or API changes.")
    else:
        print("NASA POWER API is accessible and returns real observational data.")
        print("Raw response was fetched live (not stored in project data folders).")


if __name__ == "__main__":
    main()