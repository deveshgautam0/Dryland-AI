#!/usr/bin/env python3
"""
Benchmark: Data ingestion and preprocessing (Prompt 30, Step 3).

Measures:
- Loading each real source file (NASA POWER JSON, IMD NetCDF, CGWB CSV,
  Bhuvan GeoTIFF, village boundary GeoJSON)
- CommonPipeline CRS validation, reprojection, time-series alignment,
  missing-data reporting, unit checks, quality report generation

Scaling: tests with 1x, 2x, 4x subsets of the real data where applicable.

Usage:
    python scripts/benchmarks/bench_preprocessing.py [--quick|--full]

Outputs:
    reports/performance/bench_preprocessing_<iso>.json
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import xarray as xr

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from src.preprocessing.common_pipeline import CommonPipeline
from scripts.benchmarks.bench_common import bench, save_benchmark

RAW_DIR = Path("data/raw")


def _load_nasa_power() -> dict:
    path = RAW_DIR / "nasa_power" / "nasa_power_shimla_2021_2022_daily.json"
    with open(path) as f:
        return json.load(f)


def _get_rainfall_et(data: dict):
    """Extract rainfall and ET series from NASA POWER data."""
    props = data["properties"]["parameter"]
    rain = {k: v for k, v in props["PRECTOTCORR"].items() if v is not None and v != -999.0}
    et = {k: v for k, v in props.get("EVPTRNS", {}).items() if v is not None and v != -999.0}
    return rain, et


def _load_imd() -> xr.Dataset:
    path = RAW_DIR / "imd" / "imd_rainfall_shimla_2021_2022_daily.nc"
    return xr.open_dataset(path)


def _load_cgwb() -> pd.DataFrame:
    path = RAW_DIR / "cgwb" / "cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv"
    return pd.read_csv(path)


def _load_bhuvan() -> object:
    """Load the Bhuvan LULC GeoTIFF using rasterio."""
    path = RAW_DIR / "bhuvan" / "bhuvan_hp_shimla_lulc_2021_geotiff.tif"
    return rasterio.open(path)


def _load_village_boundary() -> gpd.GeoDataFrame:
    import zipfile

    zip_path = RAW_DIR / "india_water_portal" / "hp_village_boundary_geojson.zip"
    extract_dir = Path("/tmp/dryland_iwp_extract")
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(extract_dir)
    geojson_files = list(extract_dir.glob("*.GeoJSON")) + list(
        extract_dir.glob("*.geojson")
    )
    if not geojson_files:
        raise FileNotFoundError("No GeoJSON found in village boundary zip")
    return gpd.read_file(geojson_files[0])


def _subset(data, fraction: float) -> object:
    """Return roughly `fraction` of a dataset for scaling tests."""
    if fraction >= 1.0:
        return data
    if isinstance(data, list):
        n = max(1, int(len(data) * fraction))
        return data[:n]
    if isinstance(data, pd.DataFrame):
        n = max(1, int(len(data) * fraction))
        return data.iloc[:n]
    if isinstance(data, xr.Dataset):
        n = max(1, int(len(data.time) * fraction))
        return data.isel(time=slice(0, n))
    if isinstance(data, gpd.GeoDataFrame):
        n = max(1, int(len(data) * fraction))
        return data.iloc[:n]
    return data


def bench_ingestion() -> dict:
    """Benchmark loading each real source file once."""
    results = {}

    # NASA POWER JSON
    result = bench(lambda: _load_nasa_power(), n_runs=5)
    results["nasa_power_json_load_s"] = result

    # IMD NetCDF
    result = bench(lambda: _load_imd(), n_runs=5)
    results["imd_netcdf_load_s"] = result

    # CGWB CSV
    result = bench(lambda: _load_cgwb(), n_runs=5)
    results["cgwb_csv_load_s"] = result

    # Bhuvan GeoTIFF
    result = bench(lambda: _load_bhuvan(), n_runs=3)
    results["bhuvan_geotiff_load_s"] = result

    # Village boundary GeoJSON (from zip)
    result = bench(lambda: _load_village_boundary(), n_runs=3)
    results["village_boundary_geojson_load_s"] = result

    return results


def bench_preprocessing_pipeline() -> dict:
    """Benchmark the CommonPipeline operations on real data."""
    pipe = CommonPipeline(target_crs="EPSG:4326")

    # Load data once
    data = _load_nasa_power()
    rainfall, et = _get_rainfall_et(data)

    # Build time series DataFrames for alignment testing
    n = min(len(rainfall), len(et))
    rainfall_items = list(rainfall.items())[:n]
    et_items = list(et.items())[:n]
    dates = [k for k, _ in rainfall_items]
    rainfall_df = pd.DataFrame(
        {
            "date": pd.to_datetime(dates, format="%Y%m%d"),
            "rainfall": [v for _, v in rainfall_items],
        }
    )
    et_df = pd.DataFrame(
        {
            "date": pd.to_datetime(dates, format="%Y%m%d"),
            "et": [v for _, v in et_items[:n]],
        }
    )

    results = {}

    # Load village boundary for CRS/reprojection tests
    gdf = _load_village_boundary()

    # CRS validation
    result = bench(lambda: pipe.validate_crs(gdf), n_runs=10)
    results["validate_crs_s"] = result

    # Reprojection
    result = bench(lambda: pipe.reproject_gdf(gdf), n_runs=10)
    results["reproject_gdf_s"] = result

    # Time series alignment
    result = bench(
        lambda: pipe.align_time_series(
            [rainfall_df, et_df], date_column="date", freq="D", method="inner"
        ),
        n_runs=10,
    )
    results["align_time_series_s"] = result

    # Missing data report
    result = bench(lambda: pipe.report_missing(rainfall_df), n_runs=10)
    results["report_missing_s"] = result

    # Unit check
    rainfall_df_attrs = rainfall_df.copy()
    rainfall_df_attrs.attrs = {"units": "mm"}
    result = bench(lambda: pipe.check_units(rainfall_df_attrs, {"rainfall": "mm"}), n_runs=10)
    results["check_units_s"] = result

    # Quality report
    result = bench(lambda: pipe.generate_quality_report(rainfall_df_attrs), n_runs=5)
    results["generate_quality_report_s"] = result

    return results


def bench_preprocessing_scaling() -> dict:
    """Benchmark preprocessing with 1x, 2x, 4x data subsets for scaling."""
    pipe = CommonPipeline(target_crs="EPSG:4326")
    gdf = _load_village_boundary()

    results = {}
    for factor_name, factor in [("1x", 1.0), ("2x", 2.0), ("4x", 4.0)]:
        # Duplicate rows to simulate larger dataset
        gdf_sub = gpd.GeoDataFrame(
            pd.concat([gdf] * int(factor), ignore_index=True),
            crs=gdf.crs,
        )
        result = bench(lambda: pipe.reproject_gdf(gdf_sub), n_runs=5)
        results[f"reproject_gdf_{factor_name}_s"] = result

    return results


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Benchmark preprocessing")
    parser.add_argument("--quick", action="store_true", help="Quick run with smaller inputs")
    parser.add_argument("--full", action="store_true", help="Full run with scaling tests")
    args = parser.parse_args()

    all_results = {}

    print("=== Benchmark: Data Ingestion ===")
    ingestion = bench_ingestion()
    all_results["ingestion"] = ingestion
    save_benchmark("bench_preprocessing_ingestion", ingestion)

    print("=== Benchmark: Preprocessing Pipeline ===")
    pipeline = bench_preprocessing_pipeline()
    all_results["preprocessing_pipeline"] = pipeline
    save_benchmark("bench_preprocessing_pipeline", pipeline)

    if args.full:
        print("=== Benchmark: Preprocessing Scaling ===")
        scaling = bench_preprocessing_scaling()
        all_results["preprocessing_scaling"] = scaling
        save_benchmark("bench_preprocessing_scaling", scaling)

    print("\nDone. Results saved to reports/performance/")


if __name__ == "__main__":
    main()
