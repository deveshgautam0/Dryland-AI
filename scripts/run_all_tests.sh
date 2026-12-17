#!/usr/bin/env bash
# Run the complete Dryland AI automated test suite and stop at the first failure.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${PROJECT_ROOT}"

source .venv/bin/activate

echo "=== Run 1: full suite with junitxml ==="
python -m pytest tests/ -q -rsxX --junitxml=reports/test_results.xml

echo "=== Run 2: full suite ==="
python -m pytest tests/ -q -rsxX

echo "=== Run 3: full suite (repeat, stability check) ==="
python -m pytest tests/ -q -rsxX

echo "=== Run 4: full suite fixed order ==="
python -m pytest tests/ -q -rsxX -p no:randomly

echo "=== Run 5: coverage ==="
python -m pytest tests/ -q --cov=src --cov-report=term

echo "=== Run 6: test quality audit ==="
python scripts/audit_tests.py

echo "=== Run 7: mutation check ==="
python scripts/mutation_check.py scripts/mutations.json

echo "=== Run 8: slowest tests ==="
python -m pytest tests/ -q --durations=10 -p no:randomly

echo "ALL TESTS PASSED"
