#!/usr/bin/env python
"""Mutation sanity check on a temporary copy. Usage: python scripts/mutation_check.py scripts/mutations.json"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXCLUDE_NAMES = {".venv", ".git", "__pycache__", ".pytest_cache", "reports", "logs", "node_modules", ".mypy_cache"}
EXCLUDE_REL = {"data/raw", "data/processed", "data/generated"}


def _ignore(dirpath, names):
    rel = Path(dirpath).resolve().relative_to(ROOT).as_posix()
    out = []
    for n in names:
        relpath = n if rel == "." else f"{rel}/{n}"
        if n in EXCLUDE_NAMES or relpath in EXCLUDE_REL:
            out.append(n)
    return out


def run_pytest(work, tests):
    cmd = [sys.executable, "-m", "pytest", *tests, "-x", "-q", "-p", "no:randomly", "-p", "no:cacheprovider"]
    try:
        r = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=300,
                           env={**__import__("os").environ, "PYTHONPATH": str(work)})
        return r.returncode, r.stdout[-400:]
    except subprocess.TimeoutExpired:
        return "TIMEOUT", ""


def main():
    spec = json.loads(Path(sys.argv[1]).read_text())
    work = Path(tempfile.mkdtemp(prefix="mutation_")) / "proj"
    shutil.copytree(ROOT, work, ignore=_ignore)
    rows, baseline_ok = [], {}
    for m in spec:
        key = tuple(m["tests"])
        if key not in baseline_ok:
            rc, tail = run_pytest(work, m["tests"])
            baseline_ok[key] = (rc == 0)
            if rc != 0:
                print(f"BASELINE FAILS for {key}: rc={rc}\n{tail}")
        if not baseline_ok[key]:
            rows.append((m["id"], m["file"], "BASELINE_FAILS")); continue
        target = work / m["file"]
        original = target.read_text(encoding="utf-8")
        count = original.count(m["find"])
        if count != 1:
            rows.append((m["id"], m["file"], f"INVALID (snippet found {count} times)")); continue
        try:
            target.write_text(original.replace(m["find"], m["replace"], 1), encoding="utf-8")
            rc, _ = run_pytest(work, m["tests"])
        finally:
            target.write_text(original, encoding="utf-8")
        status = {1: "CAUGHT", 0: "SURVIVED"}.get(rc, f"REVIEW (rc={rc})")
        rows.append((m["id"], m["file"], status))
    lines = ["# Mutation sanity check", "", "| ID | File | Result |", "|---|---|---|"]
    lines += [f"| {i} | {f} | {s} |" for i, f, s in rows]
    survived = sum(1 for *_, s in rows if s == "SURVIVED")
    lines += ["", f"Mutations: {len(rows)}, survived: {survived}"]
    text = "\n".join(lines)
    print(text)
    Path("reports").mkdir(exist_ok=True)
    Path("reports/mutation_check.md").write_text(text + "\n", encoding="utf-8")
    shutil.rmtree(work.parent, ignore_errors=True)
    sys.exit(1 if survived else 0)


if __name__ == "__main__":
    main()
