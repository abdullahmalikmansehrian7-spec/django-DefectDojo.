"""Emit exact pinned direct dependencies for a non-resolving advisory audit."""
from pathlib import Path
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

root = Path(__file__).resolve().parents[3]
pins = {}
unversioned = []
for line in (root / "requirements.txt").read_text().splitlines():
    clean = line.split("#", 1)[0].strip()
    if not clean:
        continue
    req = Requirement(clean)
    specs = list(req.specifier)
    if len(specs) == 1 and specs[0].operator == "==" and "*" not in specs[0].version:
        name = canonicalize_name(req.name)
        pins[name] = specs[0].version
    else:
        unversioned.append(canonicalize_name(req.name))
assert all(name in pins for name in unversioned), f"Unpinned direct dependencies: {unversioned}"
for name, version in sorted(pins.items()):
    print(f"{name}=={version}")
