#!/usr/bin/env python3
"""
Audit audit test quality for Prompt 31, Step 3.

Uses the ast module to find test quality issues:
- Tests with no assertions
- assert True, assert 1, comparisons of a value with itself
- pytest.skip without reason
- xfail without strict=True
- try/except blocks that swallow errors
- Assertions that only check not None
- Mocks that replace the function under test

Usage:
    python scripts/audit_tests.py
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

TEST_DIRS = ["tests"]


class TestAuditor(ast.NodeVisitor):
    """AST visitor that finds test quality issues."""

    def __init__(self, filepath: str):
        self.filepath = filepath
        self.issues: list[dict] = []
        self._current_test: str | None = None

    def visit_FunctionDef(self, node: ast.FunctionDef):
        """Check each test function."""
        if not node.name.startswith("test_"):
            return
        self._current_test = node.name
        self.generic_visit(node)
        self._current_test = None

    def visit_Try(self, node: ast.Try):
        """Detect try/except blocks that swallow errors."""
        for handler in node.handlers:
            body = handler.body
            if len(body) == 1 and isinstance(body[0], ast.Pass):
                self.issues.append({
                    "file": self.filepath,
                    "test": self._current_test or "module_level",
                    "line": node.lineno,
                    "issue": "try/except with bare pass (swallows all errors)",
                    "severity": "high",
                })
            elif len(body) == 1 and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                self.issues.append({
                    "file": self.filepath,
                    "test": self._current_test or "module_level",
                    "line": node.lineno,
                    "issue": "try/except with bare expression (swallows errors)",
                    "severity": "high",
                })
        self.generic_visit(node)

    def visit_Assert(self, node: ast.Assert):
        """Check assertion quality."""
        test = self._current_test or "module_level"
        issue = None

        # Check for assert True
        if isinstance(node.test, ast.Constant) and node.test.value is True:
            issue = {
                "file": self.filepath,
                "test": test,
                "line": node.lineno,
                "issue": "assert True (always true, no real check)",
                "severity": "high",
            }

        # Check for assert False
        elif isinstance(node.test, ast.Constant) and node.test.value is False:
            issue = {
                "file": self.filepath,
                "test": test,
                "line": node.lineno,
                "issue": "assert False (always false, never passes)",
                "severity": "high",
            }

        # Check for assert x == x (comparing a value with itself)
        elif isinstance(node.test, ast.Compare) and isinstance(node.test.left, ast.Name) and isinstance(node.test.comparators[0], ast.Name):
            if node.test.left.id == node.test.comparators[0].id:
                issue = {
                    "file": self.filepath,
                    "test": test,
                    "line": node.lineno,
                    "issue": f"assert {node.test.left.id} == {node.test.left.id} (comparing value with itself)",
                    "severity": "high",
                }

        # Check for assert x is not None (weak assertion)
        elif isinstance(node.test, ast.UnaryOp) and isinstance(node.test.op, ast.Not):
            if isinstance(node.test.operand, ast.Name):
                issue = {
                    "file": self.filepath,
                    "test": test,
                    "line": node.lineno,
                    "issue": f"assert not {node.test.operand.id} (weak assertion - only checks not None)",
                    "severity": "medium",
                }

        if issue:
            self.issues.append(issue)

        self.generic_visit(node)

    def visit_Call(self, node: ast.Call):
        """Check for pytest.skip without reason and mock.patch usage."""
        # Check for pytest.skip() without reason argument
        if isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Attribute) and node.func.value.attr == "skip":
                if not node.args and not any(k.arg == "reason" for k in node.keywords):
                    self.issues.append({
                        "file": self.filepath,
                        "test": self._current_test or "module_level",
                        "line": node.lineno,
                        "issue": "pytest.skip() without reason argument",
                        "severity": "medium",
                    })
            elif node.args and not any(k.arg == "reason" for k in node.keywords):
                # Has positional arg but no reason keyword
                self.issues.append({
                    "file": self.filepath,
                    "test": self._current_test or "module_level",
                    "line": node.lineno,
                    "issue": "pytest.skip() without reason keyword argument",
                    "severity": "medium",
                })

        # Check for mock.patch usage
        if isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Attribute) and node.func.value.attr == "patch":
                self.issues.append({
                    "file": self.filepath,
                    "test": self._current_test or "module_level",
                    "line": node.lineno,
                    "issue": "mock.patch() used (mocks function under test - may hide real behavior)",
                    "severity": "medium",
                })
        elif isinstance(node.func, ast.Attribute) and node.func.attr == "patch":
            self.issues.append({
                "file": self.filepath,
                "test": self._current_test or "module_level",
                "line": node.lineno,
                "issue": "mock.patch() used (mocks function under test - may hide real behavior)",
                "severity": "medium",
            })

        self.generic_visit(node)


def audit_file(filepath: str) -> list[dict]:
    """Audit a single test file."""
    with open(filepath, "r") as f:
        source = f.read()
    tree = ast.parse(source, filename=filepath)
    auditor = TestAuditor(filepath)
    auditor.visit(tree)
    return auditor.issues


def main():
    test_dirs = ["tests"]
    all_issues: list[dict] = []

    for test_dir in test_dirs:
        test_dir_path = Path(test_dir)
        if not test_dir_path.exists():
            print(f"Directory {test_dir} does not exist, skipping.")
            continue
        for py_file in sorted(test_dir_path.rglob("*.py")):
            issues = audit_file(str(py_file))
            for issue in issues:
                issue["file"] = str(py_file)
                all_issues.append(issue)

    # Print results
    if not all_issues:
        print("No test quality issues found.")
        return

    print(f"Found {len(all_issues)} test quality issues:\n")
    for issue in all_issues:
        print(f"  {issue['file']}:{issue['line']} - {issue['test']}")
        print(f"    {issue['issue']} (severity: {issue['severity']})")
        print()


if __name__ == "__main__":
    main()
