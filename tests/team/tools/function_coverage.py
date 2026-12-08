#!/usr/bin/env python3
"""
Function-scoped statement + branch coverage gate.

coverage.py reports per file; the business logic of our two workflows is a set of
functions spread over large upstream modules. This script reads `coverage json` output
(run with --branch), resolves every function listed in coverage_scope.yaml to its line
range with `ast`, and reports statement and branch coverage for exactly those lines.
Accepted uncovered arcs/lines are listed (with reasons) under `justified:` and are
shown separately - they are not silently dropped.

Usage:
  python tests/team/tools/function_coverage.py coverage.json \
      --scope tests/team/tools/coverage_scope.yaml \
      --fail-under-statements 100 --fail-under-branches 100 \
      --markdown tests/team/reports/unit-function-coverage.md
Exit code 1 when a threshold is not met (used as a CI gate).
"""
from __future__ import annotations

import argparse
import ast
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class FunctionResult:
    file: str
    name: str
    start: int
    end: int
    statements: int = 0
    statements_hit: int = 0
    branches: int = 0
    branches_hit: int = 0
    missing_lines: list[int] = field(default_factory=list)
    missing_arcs: list[tuple[int, int]] = field(default_factory=list)
    justified: list[str] = field(default_factory=list)

    @property
    def stmt_pct(self) -> float:
        return 100.0 if self.statements == 0 else 100.0 * self.statements_hit / self.statements

    @property
    def branch_pct(self) -> float:
        return 100.0 if self.branches == 0 else 100.0 * self.branches_hit / self.branches


def collect_functions(source: str) -> dict[str, tuple[int, int]]:
    """Map qualified function name -> (first line incl. decorators, last line)."""
    tree = ast.parse(source)
    out: dict[str, tuple[int, int]] = {}

    def visit(node, prefix=""):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                start = min([d.lineno for d in child.decorator_list] + [child.lineno])
                out[prefix + child.name] = (start, child.end_lineno)
            elif isinstance(child, ast.ClassDef):
                visit(child, prefix + child.name + ".")
    visit(tree)
    return out


def resolve_justified(source_lines, start, end, needle):
    for lineno in range(start, end + 1):
        if needle in source_lines[lineno - 1]:
            return lineno
    return None


def analyse(cov: dict, scope: dict, justified: list[dict], root: Path) -> list[FunctionResult]:
    results: list[FunctionResult] = []
    # coverage.py keys files by path relative to where it ran, or absolute; normalise to repo-relative
    files = {}
    for key, value in cov["files"].items():
        rel = key.replace("\\", "/")
        if Path(rel).is_absolute():
            try:
                rel = str(Path(rel).resolve().relative_to(root.resolve()))
            except ValueError:          # measured in a container (/app/dojo/...), analysed on the host
                idx = rel.find("/dojo/")
                rel = rel[idx + 1:] if idx >= 0 else rel
        files[rel] = value
    for path, wanted in scope.items():
        src_path = root / path
        source = src_path.read_text(encoding="utf-8")
        lines = source.splitlines()
        funcs = collect_functions(source)
        names = list(funcs) if "*" in wanted else wanted
        data = files.get(path) or {}
        executed = set(data.get("executed_lines", []))
        missing = set(data.get("missing_lines", []))
        exec_arcs = {tuple(a) for a in data.get("executed_branches", [])}
        miss_arcs = {tuple(a) for a in data.get("missing_branches", [])}
        for name in names:
            if name not in funcs:
                raise SystemExit(f"{path}: function {name!r} not found (renamed upstream?)")
            start, end = funcs[name]
            r = FunctionResult(path, name, start, end)

            def inside(n, s=start, e=end):
                return s <= n <= e
            stmts_hit = {n for n in executed if inside(n)}
            stmts_miss = {n for n in missing if inside(n)}
            if not data:  # file never imported by the tests: everything is missing
                stmts_miss = {n for n in range(start, end + 1) if lines[n - 1].strip()}
            arcs_hit = {a for a in exec_arcs if inside(a[0])}
            arcs_miss = {a for a in miss_arcs if inside(a[0])}

            for j in justified:
                if j["file"] != path or j["function"] != name:
                    continue
                lineno = resolve_justified(lines, start, end, j["line_contains"])
                if lineno is None:
                    raise SystemExit(f"justified entry not found: {j}")
                if j["kind"] == "line":
                    if lineno in stmts_miss:
                        stmts_miss.discard(lineno)
                        r.justified.append(f"L{lineno} line: {j['reason']}")
                else:
                    # A condition line has two arcs; the False arc goes to the line after
                    # the if-block, the True arc to the first line of its body (lineno+1).
                    cand = sorted(a for a in arcs_miss if a[0] == lineno)
                    if not cand:
                        continue
                    body_first = min(b for (_, b) in
                                     ({a for a in exec_arcs | miss_arcs if a[0] == lineno}) if b > 0)
                    for arc in cand:
                        is_true_arc = arc[1] == body_first
                        if (j["kind"] == "branch-true") == is_true_arc:
                            arcs_miss.discard(arc)
                            r.justified.append(f"arc {arc[0]}->{arc[1]} ({j['kind']}): {j['reason']}")
            r.statements = len(stmts_hit) + len(stmts_miss)
            r.statements_hit = len(stmts_hit)
            r.branches = len(arcs_hit) + len(arcs_miss)
            r.branches_hit = len(arcs_hit)
            r.missing_lines = sorted(stmts_miss)
            r.missing_arcs = sorted(arcs_miss)
            results.append(r)
    return results


def to_markdown(results: list[FunctionResult]) -> str:
    rows = ["| File | Function | Stmts | Stmt % | Branches | Branch % | Missing | Justified |",
            "|---|---|---:|---:|---:|---:|---|---|"]
    for r in results:
        miss = ", ".join([f"L{n}" for n in r.missing_lines] + [f"{a}->{b}" for a, b in r.missing_arcs]) or "-"
        rows.append(f"| {r.file} | {r.name} | {r.statements} | {r.stmt_pct:.1f} | {r.branches} | "
                    f"{r.branch_pct:.1f} | {miss} | {'; '.join(r.justified) or '-'} |")
    s_tot = sum(r.statements for r in results)
    s_hit = sum(r.statements_hit for r in results)
    b_tot = sum(r.branches for r in results)
    b_hit = sum(r.branches_hit for r in results)
    rows.append(f"| **Total** | {len(results)} functions | {s_tot} | {100 * s_hit / max(s_tot, 1):.1f} | "
                f"{b_tot} | {100 * b_hit / max(b_tot, 1):.1f} | | |")
    return "\n".join(rows) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("coverage_json")
    ap.add_argument("--scope", default="tests/team/tools/coverage_scope.yaml")
    ap.add_argument("--root", default=".")
    ap.add_argument("--fail-under-statements", type=float, default=100.0)
    ap.add_argument("--fail-under-branches", type=float, default=100.0)
    ap.add_argument("--markdown")
    args = ap.parse_args(argv)

    cov = json.loads(Path(args.coverage_json).read_text())
    cfg = yaml.safe_load(Path(args.scope).read_text())
    results = analyse(cov, cfg["scope"], cfg.get("justified", []), Path(args.root))
    md = to_markdown(results)
    print(md)
    if args.markdown:
        Path(args.markdown).parent.mkdir(parents=True, exist_ok=True)
        Path(args.markdown).write_text(md)

    s_tot = sum(r.statements for r in results)
    b_tot = sum(r.branches for r in results)
    s_pct = 100.0 * sum(r.statements_hit for r in results) / max(s_tot, 1)
    b_pct = 100.0 * sum(r.branches_hit for r in results) / max(b_tot, 1)
    ok = s_pct >= args.fail_under_statements and b_pct >= args.fail_under_branches
    print(f"business-logic statement coverage {s_pct:.2f}% (gate {args.fail_under_statements}%), "
          f"branch coverage {b_pct:.2f}% (gate {args.fail_under_branches}%) -> {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
