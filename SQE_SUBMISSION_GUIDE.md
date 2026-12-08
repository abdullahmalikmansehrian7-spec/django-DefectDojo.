# How to turn this package into the final submission

This folder is an **overlay**: copy its contents into the root of your fork of DefectDojo. It adds
only new files (`tests/team/`, `docs/sqe/`, `.github/workflows/sqe-quality-gate.yml`,
`.github/ISSUE_TEMPLATE/defect.yml`, `sonar-project.properties`, `setup.cfg`, this guide) and changes
no upstream file.

## Step 1 — baseline (one member)
```bash
# fork https://github.com/DefectDojo/django-DefectDojo on GitHub first (public)
git clone https://github.com/<you>/django-DefectDojo && cd django-DefectDojo
git checkout -b sqe-main e124099062ddb7fc91d2121071cac15875eace69
git tag sqe-baseline && git push -u origin sqe-main --tags
```
On GitHub: make `sqe-main` the default branch; Settings → Branches → protect `sqe-main`
(require PR + the two status checks of "SQE quality gate"); Actions → allow workflows.
Register the repository in your section's Google Sheet.

## Step 2 — commit your own area (each member, own account)
Copy only the files you own (see `docs/sqe/16_ownership_and_evidence.md`), read every line, run
them, fix what does not match your environment, and commit in small commits. Test management files
are shared — split the editing. Commit history is checked in the viva.

## Step 3 — run everything and fill the report
Follow `tests/team/README.md`. First time only: `cd tests/team/e2e && npm install` and commit the generated
`package-lock.json` (CI uses `npm ci`, which needs it). Order that works: start/reset → unit → mutation → Sonar (first run
writes `tests/team/static/quality_gate.conf`; commit it) → API → Playwright → a11y before → fix PR
for the close screen → a11y after → ZAP → dependency audit → k6.
Triage failures: real defects → GitHub issue from the template → strict xfail with the issue id.
Replace every ⟦…⟧ in the report with your numbers, screenshots and links.

## Step 4 — the two required pull requests
* Documented fix: DEF-03 (`docs/sqe/13_ci_quality_gate.md` §13.2): commit that removes the xfail
  (red run), commit with the one-line fix (green run), merge.
* Blocked PR: §13.3 — weaken the duplicate rule, let the gate fail, leave it unmerged.

## Step 5 — package
```bash
cd .. && zip -r Project_23I-XXXX_23I-YYYY_23I-ZZZZ_A.zip django-DefectDojo -x "*/node_modules/*" "*/__pycache__/*"
```
The zip must include `.git`. Export the report to `Project_23I-XXXX_23I-YYYY_23I-ZZZZ_A.pdf`
(pairs omit the third roll number).

## Before you submit
* Complete `docs/sqe/17_ai_use_record.md` honestly (tool, purpose, output, what you checked/changed)
  and keep the prompts — undisclosed AI use is penalised.
* Every number, screenshot and pipeline link must come from your own runs.
* Each member must be able to rerun and explain their area's tests.

## Review update
Read `docs/sqe/19_evidence_status.md` first. Run `python tests/team/tools/verify_offline.py` for independent checks; these are not application test results. A measured `tests/team/static/quality_gate.conf` must be committed before CI can pass. Use `npm install` locally to generate the lockfile. Do not publish `.seed.json`, credentials, secret-bearing traces or `.env`.
