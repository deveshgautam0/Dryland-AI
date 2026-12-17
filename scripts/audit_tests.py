#!/usr/bin/env python
"""Static audit of test quality. Usage: python scripts/audit_tests.py [tests_dir]"""
import ast
import sys
from pathlib import Path

CHECK_WITH_ATTRS = {"raises", "warns", "deprecated_call"}


def dec_info(dec):
    node, kws, has_args = dec, [], False
    if isinstance(dec, ast.Call):
        node, kws, has_args = dec.func, dec.keywords, bool(dec.args)
    name = node.attr if isinstance(node, ast.Attribute) else getattr(node, "id", "")
    return name, kws, has_args


def has_check(func, helper_names):
    for n in ast.walk(func):
        if isinstance(n, ast.Assert):
            return True
        if isinstance(n, ast.With):
            for item in n.items:
                c = item.context_expr
                if isinstance(c, ast.Call):
                    f = c.func
                    nm = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
                    if nm in CHECK_WITH_ATTRS:
                        return True
        if isinstance(n, ast.Call):
            f = n.func
            nm = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
            if nm.startswith("assert") or nm == "fail" or nm in helper_names:
                return True
    return False


def audit_file(path):
    findings = []
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    helpers = {
        f.name for f in ast.walk(tree)
        if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))
        and not f.name.startswith("test")
        and any(isinstance(x, ast.Assert) for x in ast.walk(f))
    }
    for f in ast.walk(tree):
        if not isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) or not f.name.startswith("test"):
            continue
        where = f"{path}:{f.lineno} {f.name}"
        if not has_check(f, helpers):
            findings.append(("NO_ASSERT", where))
        asserts = [n for n in ast.walk(f) if isinstance(n, ast.Assert)]
        for a in asserts:
            t = a.test
            if isinstance(t, ast.Constant) and t.value:
                findings.append(("TRIVIAL_ASSERT", f"{path}:{a.lineno} {f.name}: assert {t.value!r}"))
            if isinstance(t, ast.Compare) and len(t.ops) == 1 and isinstance(t.ops[0], ast.Eq):
                if ast.dump(t.left) == ast.dump(t.comparators[0]):
                    findings.append(("SELF_COMPARE", f"{path}:{a.lineno} {f.name}"))
        if asserts and all(
            isinstance(a.test, ast.Compare) and len(a.test.ops) == 1
            and isinstance(a.test.ops[0], ast.IsNot)
            and isinstance(a.test.comparators[0], ast.Constant)
            and a.test.comparators[0].value is None
            for a in asserts
        ):
            findings.append(("WEAK_ONLY_NOT_NONE", where))
        for n in ast.walk(f):
            if isinstance(n, ast.Try):
                for h in n.handlers:
                    if all(isinstance(s, (ast.Pass, ast.Continue)) for s in h.body):
                        findings.append(("SWALLOWED_EXCEPTION", f"{path}:{h.lineno} {f.name}"))
            if isinstance(n, ast.Call):
                fn = n.func
                nm = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", "")
                if nm == "skip" and not n.args and not n.keywords:
                    findings.append(("SKIP_NO_REASON", f"{path}:{n.lineno} {f.name}"))
        for d in f.decorator_list:
            name, kws, has_args = dec_info(d)
            kwnames = {k.arg for k in kws}
            if name == "skip" and not has_args and "reason" not in kwnames:
                findings.append(("SKIP_NO_REASON", where))
            if name == "skipif" and "reason" not in kwnames:
                findings.append(("SKIP_NO_REASON", where))
            if name == "xfail":
                strict = any(k.arg == "strict" and isinstance(k.value, ast.Constant) and k.value.value is True
                             for k in kws)
                if not strict:
                    findings.append(("XFAIL_NOT_STRICT (info)", where))
    return findings


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("tests")
    allf = []
    for p in sorted(root.rglob("test_*.py")):
        allf.extend(audit_file(p))
    out = ["# Test quality audit", ""]
    for kind, where in allf:
        out.append(f"- {kind}: {where}")
    out.append("")
    out.append(f"Total findings: {len(allf)}")
    text = "\n".join(out)
    print(text)
    Path("reports").mkdir(exist_ok=True)
    Path("reports/test_audit.md").write_text(text + "\n", encoding="utf-8")
    sys.exit(1 if any(not k.endswith("(info)") for k, _ in allf) else 0)


if __name__ == "__main__":
    main()
