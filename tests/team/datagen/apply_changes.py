#!/usr/bin/env python3
"""Apply a constraint-change file to an OpenAPI spec and write the updated spec.

Usage: python apply_changes.py SPEC CHANGES -o UPDATED_SPEC
"""
import argparse
import sys
from pathlib import Path

import yaml


def apply(spec: dict, changes: list[dict]) -> list[str]:
    log = []
    for ch in changes:
        keys = ch["path"].split(".")
        node = spec
        for k in keys[:-1]:
            node = node[k]
        current = node.get(keys[-1])
        if current != ch["from"]:
            raise SystemExit(f"{ch['id']}: expected {ch['from']!r} at {ch['path']}, found {current!r}")
        node[keys[-1]] = ch["to"]
        log.append(f"{ch['id']}: {ch['path']} {ch['from']!r} -> {ch['to']!r}")
    spec["info"]["version"] = spec["info"]["version"] + "+changed"
    return log


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("spec", type=Path)
    ap.add_argument("changes", type=Path)
    ap.add_argument("-o", "--output", type=Path, required=True)
    a = ap.parse_args(argv)
    spec = yaml.safe_load(a.spec.read_text())
    log = apply(spec, yaml.safe_load(a.changes.read_text())["changes"])
    a.output.write_text(yaml.safe_dump(spec, sort_keys=False))
    print("\n".join(log))
    return 0


if __name__ == "__main__":
    sys.exit(main())
