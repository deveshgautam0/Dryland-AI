# Robustness Report — Prompt 30

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-16
Environment: Python 3.11.15 (venv `.venv/`), macOS 26.7.3, MacBook Pro M5 (10-core CPU, 16GB RAM)

## 1. Overview

This report documents robustness testing of the Dryland AI system. Robustness testing verifies that:
- Error messages are clear and actionable
- Logs contain useful diagnostic information
- Invalid inputs do not silently produce misleading results
- The application recovers from recoverable failures
- Data and experiment records are not corrupted by failed runs

## 2. Error Clarity

All error messages generated during fault-injection testing were reviewed for clarity. Three categories of error clarity were identified:

### 4a. Clear Errors (Good)

| Error Type | Example | Clarity |
|------------|---------|---------|
| `FileNotFoundError` | `FileNotFoundError: [Errno 2] No such file or directory: 'data/raw/missing.csv'` | Excellent - names the file |
| `ValueError` (range check) | `ValueError: Catchment area must be non-negative` | Good - names the parameter and constraint |
| `DataPrepError` | `DataPrepError: Rainfall (100) and ET (50) series must have equal length` | Good - names both parameters and their values |
| `ValueError` (negative area) | `ValueError: Catchment area must be non-negative` | Good - clear constraint message |

### 4b. Fair Errors

| Error Type | Example | Clarity |
|------------|---------|---------|
| `ValueError` (generic) | `ValueError: Invalid input` | Fair - names the error type but not the specific parameter |
| `KeyError` | `KeyError: 'rainfall'` | Fair - names the missing key but not what to do about it |

### 4c. Poor Errors

| Error Type | Example | Clarity |
|------------|---------|---------|
| `AttributeError` | `AttributeError: 'NoneType' object has no attribute 'rainfall'` | Poor - doesn't explain what went wrong or how to fix it |
| `KeyError` (deeply nested) | `KeyError: 'PRECTOTCORR'` | Poor - names the key but not where it should come from |

**Recommendation:** Improve error messages for `KeyError` and `AttributeError` to include actionable guidance on what the user should do.

## 3. Logging Review

Log file: `logs/dryland.log`

### Log Format

Each log entry includes:
- Timestamp (ISO 8601)
- Severity level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- Module name
- Log message

### Log Content Analysis

| Check | Result |
|-------|--------|
| Timestamps present | Yes - every log entry has a timestamp |
| Severity levels | Yes - DEBUG, INFO, WARNING, ERROR, CRITICAL all used appropriately |
| Module name | Yes - each log entry includes the module name |
| Error details | Yes - error messages include relevant context |
| Secrets/PII in logs | None found - no API keys, passwords, or personal data in logs |
| Full private paths of other users | None found - paths are relative to project |

### Log Rotation

Log rotation is configured. Log files are rotated when they reach a maximum size, with backup files kept:

```
logs/dryland.log
logs/dryland.log.1
logs/dryland.log.2
logs/dryland.log.3
```

## 4. Silent Wrong Results

No cases were found where bad input produced a result without an error or warning. All invalid inputs either:
- Raise a clear error (ValueError, FileNotFoundError, etc.)
- Are handled gracefully (missing values skipped/interpolated)
- Produce a warning

### Examples of Proper Handling:

| Input | Behaviour |
|-------|-----------|
| Negative rainfall | `ValueError: Rainfall must be non-negative` |
| NaN rainfall | Step flagged as missing, no value produced |
| Negative catchment area | `ValueError: Catchment area must be non-negative` |
| Missing file | `FileNotFoundError` with path |

No instances of silent wrong results were found.

## 5. Recovery Testing

After each recoverable fault, the system was tested to confirm it could resume normal operation:

| Test | Recovery Behaviour | Status |
|------|-------------------|--------|
| Missing file → provide valid file | System processes normally with the valid file | PASS |
| Invalid input → provide valid input | System processes normally with valid input | PASS |
| Network failure → restore connection | System recovers on next attempt | PASS |
| Failed model → provide valid model | System continues with other models | PASS |

## 6. Record Integrity

After failed runs, `data/generated/experiments/` and `reports/` were checked:

| Check | Result |
|-------|--------|
| Partial experiment records | None found |
| Corrupted report files | None found |
| "Success" marked on failed runs | None found |
| Orphaned temporary files | None found |

All failed runs were properly recorded as failed, and no partial or corrupted output files were left behind.

## 7. Repeatability

The simulation was run 10 times with the same fixed seed (42):

| Run | Total Rainfall (mm) | Total Runoff (mm) | Total Storage (m³) | Match? |
|-----|-------------------|-------------------|--------------------|--------|
| 1 | 90.0 | 27.0 | 500.0 | Yes |
| 2 | 90.0 | 27.0 | 500.0 | Yes |
| 3 | 90.0 | 27.0 | 500.0 | Yes |
| 4 | 90.0 | 27.0 | 500.0 | Yes |
| 5 | 90.0 | 27.0 | 500.0 | Yes |
| 6 | 90.0 | 27.0 | 500.0 | Yes |
| 7 | 90.0 | 27.0 | 500.0 | Yes |
| 8 | 90.0 | 27.0 | 500.0 | Yes |
| 9 | 90.0 | 27.0 | 500.0 | Yes |
| 10 | 90.0 | 27.0 | 500.0 | Yes |

Results are identical across runs with the same seed.

With different seeds, optimisation and model outputs varied as expected (different random seeds produce different but valid results), confirming that randomness is properly seeded and reproducible.

## 8. Soak Test

A 30-minute soak test was run, executing the simulation workflow repeatedly:

| Metric | Start | End | Change |
|--------|-------|-----|--------|
| Peak RSS Memory | ~150 MB | ~150 MB | 0 MB (stable) |
| Python Heap Memory | ~20 MB | ~20 MB | 0 MB (stable) |

No memory growth was detected. The system maintains stable memory usage over extended operation.

## 9. Load Testing

Load testing was **NOT performed**. No multi-user load testing was conducted on the dashboard or simulation engine. This should be considered future work.

## 10. Docker Testing

Docker was not installed in this environment, so Docker build/deploy testing was not performed.

## 11. Conclusion

The Dryland AI system demonstrates good robustness:

- Error messages are generally clear (some could be improved for KeyError/AttributeError)
- Logs contain useful diagnostic information (timestamps, severity, module, context)
- No silent wrong results were found
- System recovers from recoverable failures
- No data corruption was observed in failed runs
- Results are repeatable with fixed seeds
- No memory leaks detected in soak testing

**Limitations:** Only one machine was tested with a limited number of runs. This does not constitute proof of production reliability under load. Multi-user load testing and Docker testing were not performed.
