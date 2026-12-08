#!/usr/bin/env python3
"""
Run the business-rule mutation operators (custom_operators.py) against target modules.

For every mutant: back up the module, write the mutated source, run the test command,
classify (killed = tests fail, survived = tests pass, timeout), and ALWAYS restore the
original file. Results: <out>.json and <out>.md (one row per mutant, with status).

Usage:
  python tests/team/mutation/run_custom_mutants.py --config tests/team/mutation/custom_mutation.yaml \
      --out tests/team/reports/mutation/custom
  python tests/team/mutation/run_custom_mutants.py --config ... --list    # only list mutants
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from custom_operators import generate  # noqa: E402


def invalidate_pyc(path: Path) -> None:
    """Remove cached bytecode of the target. Python validates .pyc by source mtime+size; two
    mutants of equal length written within the same second would otherwise reuse the stale
    bytecode of the previous mutant and be mis-classified."""
    cache = path.parent / "__pycache__"
    if cache.is_dir():
        for pyc in cache.glob(f"{path.stem}.*.pyc"):
            pyc.unlink(missing_ok=True)


def run_tests(cmd: str, timeout: int, cwd: Path) -> str:
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        proc = subprocess.run(shlex.split(cmd), cwd=cwd, timeout=timeout, env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return "timeout"
    return {0: "survived", 1: "killed"}.get(proc.returncode, "error")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("tests/team/reports/mutation/custom"))
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args(argv)
    cfg = yaml.safe_load(args.config.read_text())
    root = args.root.resolve()

    results = []
    baseline = run_tests(cfg["test_command"], cfg.get("timeout", 600), root) if not args.list else "skipped"
    if baseline not in ("survived", "skipped"):
        print("baseline test run FAILS - fix the tests before mutation testing", file=sys.stderr)
        return 2

    for target in cfg["targets"]:
        path = root / target["file"]
        original = path.read_text(encoding="utf-8")
        mutants = generate(original, target["operators"])
        print(f"{target['file']}: {len(mutants)} custom mutants")
        for n, m in enumerate(mutants, 1):
            tp = Path(target["file"])
            mid = f"{tp.parent.name}.{tp.stem}-{m.operator.split('-')[0]}-{n:03d}"
            row = {"id": mid, "file": target["file"], "operator": m.operator, "function": m.function,
                   "line": m.lineno, "description": m.description}
            if args.list:
                print(f"  {mid} L{m.lineno} {m.function}: {m.description}")
                continue
            backup = path.with_suffix(path.suffix + ".sqe-orig")
            shutil.copyfile(path, backup)
            try:
                mutated = m.source()
                path.write_text(mutated, encoding="utf-8")
                invalidate_pyc(path)
                started = time.time()
                row["status"] = run_tests(cfg["test_command"], cfg.get("timeout", 600), root)
                row["seconds"] = round(time.time() - started, 1)
                normalised = __import__("ast").unparse(__import__("ast").parse(original)) + "\n"
                row["diff"] = "".join(list(difflib.unified_diff(
                    normalised.splitlines(True), mutated.splitlines(True), n=0))[2:12])
            finally:
                shutil.move(backup, path)        # always restore the real module
                invalidate_pyc(path)
            print(f"  {mid}: {row['status']:9} {m.description}")
            results.append(row)

    if args.list:
        return 0
    killed = sum(r["status"] == "killed" for r in results)
    total = len(results)
    score = 100.0 * killed / total if total else 0.0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.with_suffix(".json").write_text(json.dumps({"score": score, "killed": killed, "total": total,
                                                         "mutants": results}, indent=2))
    lines = [f"# Custom business-rule mutants: {killed}/{total} killed ({score:.1f}%)", "",
             "| Mutant | Operator | Function | Line | Mutation | Status |", "|---|---|---|---:|---|---|"]
    lines += [f"| {r['id']} | {r['operator']} | {r['function']} | {r['line']} | {r['description'].replace('|', '/')} | {r['status']} |"
              for r in results]
    args.out.with_suffix(".md").write_text("\n".join(lines) + "\n")
    print(f"custom mutation score {score:.1f}% ({killed}/{total})")
    threshold = cfg.get("fail_under")
    return 1 if not total or any(r["status"] in ("error", "timeout") for r in results) or (threshold is not None and score < threshold) else 0


if __name__ == "__main__":
    sys.exit(main())
