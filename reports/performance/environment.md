# Performance Test Environment

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-16
Branch: performance-testing

## Machine

| Property | Value |
|----------|-------|
| Model | MacBook Pro |
| Model Identifier | Mac17,2 |
| Chip | Apple M5 |
| Total CPU Cores | 10 (4 performance + 6 efficiency) |
| Memory | 16 GB |
| OS | macOS 26.7.3 (Build 25G342) |
| Python | 3.11.15 (venv at `.venv/`) |

## Key Package Versions

| Package | Version |
|---------|---------|
| numpy | 1.26.4 |
| pandas | 2.3.3 |
| xarray | 2024.2.0 |
| rasterio | 1.4.4 |
| geopandas | 0.14.4 |
| shapely | 2.2.0 |
| scikit-learn | 1.5.2 |
| streamlit | 1.68.0 |
| rdflib | 7.6.0 |
| rioxarray | 0.15.7 |
| pytest | 8.4.2 |

TensorFlow: **not installed** (AI-001 LSTM, AI-002 GRU, AI-009 CNN blocked)
XGBoost: **not installed** (AI-004 runoff, AI-006 recharge blocked)

## Git Commit

`d226553` — Prompt 29 follow-up: Ontology validation with HermiT reasoner, real data proof, and status docs

## Other Notes

- No other heavy programs were running during testing.
- All benchmark scripts fix `random_seed=42` for reproducibility.
- All timing uses `time.perf_counter` with 1 warm-up run and 5 measured runs.
- Memory is measured with `tracemalloc` for Python allocations and `resource.getrusage` for peak process memory.
- All benchmark results are saved to `reports/performance/<name>_<date>.json`.
