#!/usr/bin/env python
"""Update regression baselines (manual, audited action).

Usage:
    python scripts/update_baselines.py --reason "<text>"

Writes the before-and-after values and the reason to
tests/regression/CHANGELOG.md. Baselines are NEVER updated automatically by
tests; only this script (run deliberately by a developer) may change them.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASELINE_DIR = ROOT / "tests" / "regression" / "baselines"
CHANGELOG = ROOT / "tests" / "regression" / "CHANGELOG.md"


def _git_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        )
        return out.stdout.strip()
    except Exception:
        return "unknown"


def _file_checksum(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description="Update a regression baseline")
    ap.add_argument("--reason", required=True, help="Reason for the baseline change")
    ap.add_argument("baseline", help="Baseline file name (e.g. water_balance_scs_cn.json)")
    args = ap.parse_args()

    target = BASELINE_DIR / args.baseline
    if not target.exists():
        print(f"Baseline not found: {target}", file=sys.stderr)
        return 1

    data = json.loads(target.read_text(encoding="utf-8"))
    before = json.dumps(data, sort_keys=True)

    # Update the metadata block only; never the expected analytical values.
    data.setdefault("metadata", {})
    data["metadata"]["git_commit"] = _git_commit()
    data["metadata"]["date"] = datetime.now(timezone.utc).isoformat()
    data["metadata"]["input_checksums"] = {
        "baseline_file": _file_checksum(target)
    }

    target.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    after = json.dumps(json.loads(target.read_text(encoding="utf-8")), sort_keys=True)

    CHANGELOG.parent.mkdir(parents=True, exist_ok=True)
    entry = [
        f"## Baseline update — {args.baseline}",
        f"- Reason: {args.reason}",
        f"- Commit: {data['metadata']['git_commit']}",
        f"- Date: {data['metadata']['date']}",
        "- Before:",
        "```json",
        before,
        "```",
        "- After:",
        "```json",
        after,
        "```",
        "",
    ]
    CHANGELOG.write_text("\n".join(entry) + "\n", encoding="utf-8")
    print(f"Updated baseline {args.baseline}; changelog written to {CHANGELOG}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
