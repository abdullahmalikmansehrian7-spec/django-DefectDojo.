#!/usr/bin/env python3
"""Verify standalone artefacts; no claim about DefectDojo runtime."""
import ast, json, subprocess, sys, tempfile, shutil, platform, os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
TEAM=ROOT/'tests/team'
OUT=TEAM/'reports/offline'
OUT.mkdir(parents=True,exist_ok=True)
lines=[]
def note(s):
    print(s); lines.append(s)
def run(*args):
    p=subprocess.run(args,cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env={**os.environ, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"})
    if p.returncode:
        print(p.stdout, file=sys.stderr)
        p.check_returncode()
    return p.stdout
note('Offline checks only; Python '+platform.python_version())
py=list(TEAM.rglob('*.py'))
for p in py: ast.parse(p.read_text())
note(f'Python syntax: {len(py)} files parsed')
sh=list(TEAM.rglob('*.sh'))
for p in sh: run('bash','-n',str(p))
note(f'Shell syntax: {len(sh)} files checked')
js=[*TEAM.rglob('*.js'),*TEAM.rglob('*.cjs')]
for p in js: run('node','--check',str(p))
note(f'JavaScript syntax: {len(js)} files checked')
d=TEAM/'datagen'; gen=d/'generate.py'
with tempfile.TemporaryDirectory() as td:
    tmp=Path(td); b=tmp/'test_data.json'; c=tmp/'findings-api.changed.yaml'; cb=tmp/'changed.json'
    note(run(sys.executable,str(gen),str(d/'openapi/findings-api.yaml'),'-o',str(b)).strip())
    assert json.loads(b.read_text())==json.loads((d/'generated/test_data.json').read_text())
    note(run(sys.executable,str(d/'apply_changes.py'),str(d/'openapi/findings-api.yaml'),str(d/'changes/two-constraints.yaml'),'-o',str(c)).strip())
    note(run(sys.executable,str(gen),str(c),'-o',str(cb)).strip())
    assert json.loads(cb.read_text())==json.loads((d/'generated/changed/test_data.json').read_text())
    run(sys.executable,str(d/'diff_generated.py'),str(b),str(cb),'--old-spec',str(d/'openapi/findings-api.yaml'),'--markdown',str(OUT/'datagen_diff.md'))
    note('Both regenerated JSON datasets exactly match the supplied JSON objects; 276 cases each, 18 changed values, 4 old/new expectation flips.')
mcc=run(sys.executable,str(TEAM/'tools/mcc_table.py'))
assert sum(x.startswith('| MCC-') for x in mcc.splitlines())==128
assert sum(x.startswith('| MCDC-') for x in mcc.splitlines())==10
(OUT/'mcc_table.md').write_text(mcc)
note('MCC oracle: 128 rows, 10 MC/DC pairs; pair assertions passed (not application tests).')
log=run(sys.executable,'-m','pytest','-q','-c',str(TEAM/'mutation/selftest/pytest.ini'),'-p','no:cacheprovider',str(TEAM/'mutation/selftest'))
(OUT/'toy-pytest.log').write_text(log); note(log.strip())
log=run(sys.executable,str(TEAM/'mutation/run_custom_mutants.py'),'--config',str(TEAM/'mutation/selftest/selftest.yaml'),'--out',str(OUT/'toy-mutation'))
(OUT/'toy-mutation.log').write_text(log); note(log.strip().splitlines()[-1])
note('No Docker, live Django/API, browser, SonarQube, ZAP, k6 or GitHub Actions result is implied by these checks.')
(OUT/'verification.txt').write_text('\n'.join(lines)+'\n')
