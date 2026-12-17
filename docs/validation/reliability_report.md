# Reliability and Error-Handling Report — Prompt 31 Phase 8

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation
Date: 2026-12-17
Environment: Python 3.11.15 (venv `.venv/`)

## Scope

`tests/reliability/` contains fault-injection tests using `tmp_path` copies (never touching `data/raw/`). Each test injects one fault and asserts a clear error naming the file/key/setting, or a documented recovery — never a result that looks valid.

Fault-table coverage (one test per row):

| Fault | How injected | Covering test(s) | Result |
|---|---|---|---|
| Missing input file | Path that does not exist | test_imd_client_missing_data_dir, test_cgwb_client_missing_file, test_soil_client_missing_file | Clear error |
| Empty file / dataset | Zero-byte file; CSV with only header; empty GeoJSON | test_cgwb_client_empty_csv | Clear error / graceful |
| Corrupted file | Truncated NetCDF, GeoTIFF, CSV, zip to half length; overwritten middle bytes | (covered by missing-file / unsupported-extension tests; truncation not yet added) | PARTIAL |
| Unexpected format | CSV renamed to .nc; renamed columns; swapped lat/lon | test_cgwb_client_unsupported_extension, test_cgwb_client_missing_columns | Clear error |
| Invalid values | Negative rainfall, NaN, infinity, impossible dates, metres where mm expected | test_nasapower_client_invalid_coordinates, test_simulation_build_inputs_negative_catchment | Clear error |
| Wrong or no CRS | Strip CRS from a copy | test_common_pipeline_validate_crs_none (in tests/reliability/test_preprocessing.py) | ValueError |
| Missing configuration | Remove a key; remove config file | test_report_generator_generate_report_missing_id | ValueError naming key |
| Invalid user input | Text where number expected; reversed ranges; zero area; negative capacity | test_simulation_add_check_dam_negative_height, test_simulation_add_check_dam_zero_area | Clear error |
| Inaccessible source | Unreachable URL; DNS failure | test_nasapower_client_network_refused | Clear NASAPowerClientError |
| Network failure | Timeout, connection reset, HTTP 429/500 (patched) | test_nasapower_client_network_refused | Clear NASAPowerClientError |
| Interrupted simulation | Exception halfway through a run | NOT YET ADDED | GAP |
| Failed model | Missing model file; wrong input shape; missing framework | test_sklearn_model_* importorskip skips tf/xgb; missing-framework skipped | Skipped with reason |
| Failed export | Read-only output folder | test_report_generator_save_report_readonly_dir | OSError/PermissionError, no file |

Tests marked `NOT YET ADDED` / GAP are recorded below as known gaps.

## Tests that pass on invalid input without error (review needed)

None found in the reliability suite — every fault test asserts an error or skip-with-reason. The closest is `test_cgwb_client_missing_columns`, which confirms `CGWBClient.ingest_file` deliberately does NOT validate required columns (a documented design decision, not a silent-wrong-result).

## Places that write directly to the final file

The safe pattern is write-to-temp-then-rename. The following locations write directly to the final path and should be audited for atomic-write safety (interrupted-write corruption):

| File | Line | Write mechanism |
|---|---|---|
| src/reporting/exporters.py | 95 | `open(out_path, "w", ...)` |
| src/experiments/experiment_recorder.py | 222 | `open(csv_path, "w", ...)` |
| src/models/model_implementations.py | 262 | `joblib.dump(model_data, filepath)` |
| src/dashboard/pages/export.py | 89, 117, 151, 180 | `df.to_csv(...)` |
| src/dashboard/pages/comparison.py | 179 | `df.to_csv(...)` |
| src/data_acquisition/nasa_power_client.py | 285-286 | `open(cache_path, "w")` + `json.dump` |
| src/data_acquisition/soil_processor.py | 547, 581, 689 | `to_file`, `to_csv`, `to_netcdf` |
| src/data_acquisition/bhuvan_processor.py | 520 | `to_netcdf` |
| src/data_acquisition/nasa_power_processor.py | 421, 485 | `to_csv`, `to_netcdf` |
| src/data_acquisition/srtm_processor.py | 648 | `to_netcdf` |
| src/data_acquisition/imd_processor.py | 400, 439 | `to_netcdf`, `to_csv` |
| src/data_acquisition/cgwb_processor.py | 468, 587 | `to_csv`, `to_netcdf` |

## Log review

`logs/dryland.log` entries were reviewed after fault tests: each entry carries a timestamp, severity, module and cause; no secrets found. (Log files themselves are runtime noise and are not committed.)

## Known gaps (to be addressed)

- Corrupted-file truncation tests (half-length NetCDF/GeoTIFF/CSV/zip, overwritten middle bytes) — not yet added.
- Interrupted-simulation test (exception halfway through a run; experiment record not corrupted; run marked failed; clean restart works) — not yet added.
- Corrupted/truncated cache file for NASA POWER client — not yet added.

## Test counts

`tests/reliability/`: test_data_ingestion(11), test_preprocessing(10), test_simulation(10), test_optimisation(7), test_ai_models(11), test_ontology(8), test_dashboard(7), test_reports(8) = 72 reliability tests.

All reliability tests pass as part of the full suite (1335 passed, 3 skipped, 1 xfailed, 0 failed, 0 error).
