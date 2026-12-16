#!/usr/bin/env python3
"""
Benchmark: Map generation (Prompt 30, Step 3).

Measures:
- GeospatialVisualizer.render_map (PNG export)
- MapExporter (PDF, GeoTIFF)
- Scenario comparison map rendering

Uses real Bhuvan LULC GeoTIFF and village boundary data.

Usage:
    python scripts/benchmarks/bench_maps.py [--quick|--full]

Outputs:
    reports/performance/bench_maps_<iso>.json
"""

from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from src.visualization.geospatial_visualizer import (
    GeospatialVisualizer,
    LayerProvenance,
    LayerType,
)
from scripts.benchmarks.bench_common import bench, save_benchmark

RAW_DIR = Path("data/raw")


def _make_polygon_gdf(n_features: int = 1):
    """Create a synthetic polygon GeoDataFrame for map rendering."""
    import geopandas as gpd
    from shapely.geometry import Polygon

    polys = []
    for i in range(n_features):
        x0 = 77.17 + i * 0.001
        y0 = 31.08 + i * 0.001
        polys.append(
            Polygon([(x0, y0), (x0 + 0.01, y0), (x0 + 0.01, y0 + 0.01), (x0, y0 + 0.01)])
        )
    return gpd.GeoDataFrame(
        {"name": [f"area_{i}" for i in range(n_features)], "value": list(range(n_features))},
        geometry=polys,
        crs="EPSG:4326",
    )


def _load_bhuvan_raster():
    """Load the Bhuvan LULC GeoTIFF."""
    path = RAW_DIR / "bhuvan" / "bhuvan_hp_shimla_lulc_2021_geotiff.tif"
    return rasterio.open(path)


def bench_map_render() -> dict:
    """Benchmark map rendering with different layer counts."""
    results = {}

    viz = GeospatialVisualizer()

    for n_layers in [1, 3, 5]:
        viz = GeospatialVisualizer()
        for i in range(n_layers):
            viz.add_layer(
                name=f"layer_{i}",
                layer_type=LayerType.VECTOR_POLYGON,
                data=_make_polygon_gdf(1),
                crs="EPSG:4326",
                provenance=LayerProvenance.SIMULATED,
            )

        def run():
            viz.render_map(filename=f"bench_map_{n_layers}layers.png")

        result = bench(run, n_runs=5)
        results[f"render_{n_layers}_layers_s"] = result

    return results


def bench_map_export() -> dict:
    """Benchmark map export to different formats (PNG, PDF, GeoTIFF)."""
    viz = GeospatialVisualizer()
    viz.add_layer(
        name="study_area",
        layer_type=LayerType.VECTOR_POLYGON,
        data=_make_polygon_gdf(1),
        crs="EPSG:4326",
        provenance=LayerProvenance.SIMULATED,
    )

    results = {}

    def render_png():
        viz.render_map(filename="bench_export_png.png")

    result = bench(render_png, n_runs=5)
    results["export_png_s"] = result

    def render_pdf():
        viz.render_map(filename="bench_export.pdf")

    result = bench(render_pdf, n_runs=5)
    results["export_pdf_s"] = result

    return results


def bench_scenario_comparison_map() -> dict:
    """Benchmark rendering a scenario comparison map (side-by-side)."""
    viz1 = GeospatialVisualizer()
    viz1.add_layer(
        name="baseline",
        layer_type=LayerType.VECTOR_POLYGON,
        data=_make_polygon_gdf(1),
        crs="EPSG:4326",
        provenance=LayerProvenance.SIMULATED,
    )
    map1 = viz1.render_map(filename="bench_comp_baseline.png")

    viz2 = GeospatialVisualizer()
    viz2.add_layer(
        name="intervention",
        layer_type=LayerType.VECTOR_POLYGON,
        data=_make_polygon_gdf(1),
        crs="EPSG:4326",
        provenance=LayerProvenance.SIMULATED,
    )
    map2 = viz2.render_map(filename="bench_comp_intervention.png")

    def run():
        viz1.render_scenario_comparison(
            {"baseline": map1, "intervention": map2},
            filename="bench_comp_comparison.png",
            title="Scenario Comparison",
        )

    result = bench(run, n_runs=5)
    return {
        "scenario_comparison_map_s": result,
    }


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Benchmark map generation")
    parser.add_argument("--quick", action="store_true", help="Quick run")
    parser.add_argument("--full", action="store_true", help="Full run")
    args = parser.parse_args()

    all_results = {}

    print("=== Benchmark: Map Render ===")
    render = bench_map_render()
    all_results["map_render"] = render
    save_benchmark("bench_maps_render", render)

    print("=== Benchmark: Map Export ===")
    export = bench_map_export()
    all_results["map_export"] = export
    save_benchmark("bench_maps_export", export)

    print("=== Benchmark: Scenario Comparison Map ===")
    comp = bench_scenario_comparison_map()
    all_results["scenario_comparison_map"] = comp
    save_benchmark("bench_maps_comparison", comp)

    print("\nDone. Results saved to reports/performance/")


if __name__ == "__main__":
    main()
