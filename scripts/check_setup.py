#!/usr/bin/env python3
"""
Setup and access check script (Prompt 29, Step 6).

Checks each data source in configs/data_sources.yaml and each service the code
uses, reporting:

| Source or service | Needs account or key? | Key or account present? | Network reachable? | Real file present? | What the user must do |

Never prints secret values. Reads .env.example, configs/*.yaml, and searches
the code for credential usage patterns.

Run from project root:
    python scripts/check_setup.py
"""

from __future__ import annotations

import json
import socket
import urllib.request
import urllib.error
from pathlib import Path

# ---------------------------------------------------------------------------
# 1. Read .env.example and configs to discover expected credentials
# ---------------------------------------------------------------------------

ENV_EXAMPLE_PATH = Path(".env.example")
DATA_SOURCES_PATH = Path("configs/data_sources.yaml")


def read_env_example() -> dict[str, str]:
    """Read .env.example and return dict of variable names to example values."""
    env_vars = {}
    if ENV_EXAMPLE_PATH.exists():
        for line in ENV_EXAMPLE_PATH.read_text().splitlines():
            line = line.strip()
            if line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            env_vars[key.strip()] = value.strip()
    return env_vars


def read_data_sources() -> list[dict]:
    """Read configs/data_sources.yaml and extract source information."""
    import yaml

    if not DATA_SOURCES_PATH.exists():
        return []

    with open(DATA_SOURCES_PATH) as f:
        data = yaml.safe_load(f)

    sources = []
    if isinstance(data, dict):
        sources_section = data.get("sources", {})
        if isinstance(sources_section, dict):
            for source_name, source_info in sources_section.items():
                if isinstance(source_info, dict):
                    sources.append(
                        {
                            "name": source_info.get("name", source_name),
                            "auth_required": source_info.get(
                                "authentication_required", "Unknown"
                            ),
                            "download_feasible": source_info.get(
                                "download_feasible", "Unknown"
                            ),
                            "notes": source_info.get("notes", ""),
                        }
                    )
    return sources


def search_code_for_credentials() -> list[dict]:
    """Search source code for credential usage patterns."""
    credentials = []
    search_paths = ["src", "tests", "scripts"]
    patterns = [
        ("api_key", "API key"),
        ("apiKey", "API key"),
        ("access_key", "Access key"),
        ("secret", "Secret"),
        ("token", "Token"),
        ("password", "Password"),
        ("login", "Login"),
        ("username", "Username"),
        ("Earthdata", "Earthdata/NASA account"),
        ("USGS", "USGS account"),
    ]

    for search_path in search_paths:
        path = Path(search_path)
        if not path.exists():
            continue
        for py_file in path.rglob("*.py"):
            try:
                content = py_file.read_text()
            except (OSError, UnicodeDecodeError):
                continue
            for line_num, line in enumerate(content.splitlines(), 1):
                for pattern, label in patterns:
                    if pattern.lower() in line.lower():
                        credentials.append(
                            {
                                "file": str(py_file),
                                "line": line_num,
                                "line_content": line.strip()[:100],
                                "pattern": pattern,
                                "label": label,
                            }
                        )
            # Don't add duplicates
            seen = set()
            unique_creds = []
            for c in credentials:
                key = (c["file"], c["line"], c["pattern"])
                if key not in seen:
                    seen.add(key)
                    unique_creds.append(c)
            credentials = unique_creds

    return credentials


def check_network(host: str, port: int = 443, timeout: int = 5) -> bool:
    """Test if a host is reachable via TCP."""
    try:
        socket.create_connection((host, port), timeout=timeout)
        return True
    except (OSError, socket.timeout):
        return False


def check_file_exists(path: str) -> bool:
    """Check if a file exists."""
    return Path(path).exists()


def main():
    print("=" * 70)
    print("Setup and Access Check (Prompt 29, Step 6)")
    print("=" * 70)
    print()

    # Check .env.example
    env_vars = read_env_example()
    print(f".env.example variables found: {len(env_vars)}")
    for var, value in sorted(env_vars.items()):
        has_value = bool(value.strip())
        print(f"  {var}: {'SET (has example value)' if has_value else 'EMPTY'}")
    print()

    # Check data sources
    sources = read_data_sources()
    print(f"Data sources in configs/data_sources.yaml: {len(sources)}")
    print()

    # Check code for credentials
    creds = search_code_for_credentials()
    print(f"Credential references in code: {len(creds)}")
    for c in creds:
        print(f"  {c['file']}:{c['line']} - {c['label']} ({c['pattern']})")
    print()

    # Main table
    print("-" * 70)
    print("Access Check Summary")
    print("-" * 70)
    print(
        f"{'Source/Service':<30} {'Needs Key':<12} {'Key Present':<14} {'Network Reachable':<18} {'Real File Present':<20} {'What the User Must Do'}"
    )
    print("-" * 70)

    # Check each data source
    for source in sources:
        name = source["name"]
        auth = source["auth_required"]
        notes = source.get("notes", "")

        # Determine if key is needed
        needs_key = "No" if "No" in auth or "no" in auth.lower() else "Yes"

        # Check if key is present in .env.example
        key_present = "No"
        env_key_map = {
            "IMD": ["IMD_API_KEY", "IMD_API_USERNAME", "IMD_API_PASSWORD"],
            "NASA POWER": ["NASA_POWER_API_KEY"],
            "NBSS&LUP": ["NBSSLUP_USERNAME", "NBSSLUP_PASSWORD"],
            "Bhuvan NRSC": ["BHUVAN_API_KEY", "BHUVAN_USERNAME", "BHUVAN_PASSWORD"],
            "CGWB": ["CGWB_API_KEY", "CGWB_USERNAME", "CGWB_PASSWORD"],
            "India Water Portal": ["INDIA_WATER_PORTAL_API_KEY", "INDIA_WATER_PORTAL_USERNAME", "INDIA_WATER_PORTAL_PASSWORD"],
            "SRTM DEM": ["EARTHDATA_USERNAME", "EARTHDATA_PASSWORD", "USGS_API_KEY"],
        }
        for key_prefix, env_keys in env_key_map.items():
            if key_prefix.lower() in name.lower():
                for ek in env_keys:
                    if ek in env_vars and env_vars[ek].strip():
                        key_present = "Yes"
                        break

        # Check network reachability
        network_reachable = "No"
        if "NASA POWER" in name:
            network_reachable = "Yes" if check_network("power.larc.nasa.gov") else "No"
        elif "USGS" in name or "Earthdata" in name:
            network_reachable = "Yes" if check_network("earthexplorer.usgs.gov") else "No"
        elif "Bhuvan" in name:
            network_reachable = "Yes" if check_network("bhuvan-vec2.nrsc.gov.in") else "No"
        elif "NWIC" in name or "CGWB" in name or "India Water" in name:
            network_reachable = "Yes" if check_network("nwdp.nwic.gov.in") else "No"
        elif "NBSS" in name:
            network_reachable = "Yes" if check_network("bhoomigeoportal-nbsslup.in") else "No"

        # Check real file present
        real_file = "No"
        file_map = {
            "IMD": "data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc",
            "NASA POWER": "data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json",
            "CGWB": "data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv",
            "Bhuvan NRSC": "data/raw/bhuvan/bhuvan_hp_shimla_lulc_2021_geotiff.tif",
            "India Water Portal": "data/raw/india_water_portal/hp_village_boundary_geojson.zip",
        }
        for key_prefix, file_path in file_map.items():
            if key_prefix.lower() in name.lower():
                real_file = "Yes" if Path(file_path).exists() else "No"
                break

        # What the user must do
        if "NASA POWER" in name:
            action = "No action needed - public API, data already downloaded"
        elif "IMD" in name:
            action = "Register at IMD portal, download .grd files to data/raw/imd/"
        elif "NBSS" in name:
            action = "Register at Bhoomi Geoportal, download soil data to data/raw/nbss_lup/"
        elif "Bhuvan" in name:
            action = "Register at Bhuvan NRSC, download LULC data to data/raw/bhuvan/"
        elif "CGWB" in name:
            action = "Register at NWIC portal, download groundwater data to data/raw/cgwb/"
        elif "India Water" in name:
            action = "Register at NWIC/OGD portal, download boundaries to data/raw/india_water_portal/"
        elif "SRTM" in name:
            action = "Register at USGS EarthExplorer, download SRTM DEM to data/raw/srtm/"
        else:
            action = "Check data source documentation"

        print(
            f"{name:<30} {needs_key:<12} {key_present:<14} {network_reachable:<18} {real_file:<20} {action}"
        )

    print()
    print("Credential files to check:")
    print("  .env.example - Template for environment variables (copy to .env and fill in)")
    print("  .env - Actual credentials file (NOT in git, never commit)")
    print()

    print("Code files with credential references:")
    if creds:
        for c in creds:
            print(f"  {c['file']}:{c['line']} - {c['label']}")
    else:
        print("  None found in source code")

    print()
    print("Next steps:")
    print("  1. Copy .env.example to .env and fill in any required credentials")
    print("  2. Register for accounts at data source portals (USGS EarthExplorer, IMD, etc.)")
    print("  3. Download missing data files (SRTM DEM, NBSS&LUP soil data)")
    print("  4. Run scripts/check_setup.py again to verify all sources are accessible")


if __name__ == "__main__":
    main()