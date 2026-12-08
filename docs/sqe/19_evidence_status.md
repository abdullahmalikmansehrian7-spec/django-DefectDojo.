# Evidence status — 7 December 2026

The supplied ZIP is an overlay, not the upstream repository or a fork. No `.git` directory, application runtime reports, PR links, or actual team effort log was supplied. The selected baseline hash is recorded by the team; the public repository is verified, but the exact hash could not be cloned or independently confirmed here (DNS/network unavailable; Docker absent).

## Verified independently in this review
- Baseline and changed OpenAPI JSON regenerated: 276 cases each (219 EP, 57 BVA); 153 valid, 100 invalid, 13 fallback, 2 empty, 8 not-found. 18 cases change values; four values flip old/new expected validity. These are generated data, not API passes.
- MCC oracle: 128 rows and 10 MC/DC pairs checked; not executed on DefectDojo.
- Toy mutation runner: 8 toy tests passed; 9 of 13 mutants killed (69.2%); 4 survived. These are not DefectDojo mutants.
- Python, shell and JavaScript syntax checks passed. See `tests/team/reports/offline/verification.txt` and raw text/JSON alongside it.

## Changes made in review
- Fail CI when measured Sonar baseline gate configuration is absent; do not write a baseline after scanner failure.
- Mutation runner now treats pytest errors/timeouts as non-passing infrastructure outcomes rather than kills, refuses empty custom mutation runs; generic score excludes timeout/segfault from kills and blocks incomplete outcomes. These edits need validation against actual pinned tool versions.
- Changed-spec optional API demonstration now propagates test exit status instead of printing success for any failure. GitHub Actions artifact missing-file behavior is explicit.
- Preserve original diagrams as design artefacts; no new screenshots were generated. Screenshots, reports, and links must be captured from actual local or CI runs. Review trace/video/report contents for secrets before public upload.

## Remaining work before submission
1. Verify the exact baseline with `git cat-file -t e124099062ddb7fc91d2121071cac15875eace69`. If absent, consult team before changing baseline; reconcile source/spec/tests if necessary.
2. Register the fork; add member names, rolls and section. Clone fork, create `sqe-main`, tag baseline; copy overlay without silently overwriting any upstream tracked configuration. Review `git status` and `git diff`; ensure each member commits actual owned work. Generate and commit npm lockfile with `npm install` in `tests/team/e2e/`.
3. Run setup and all tests on local synthetic data. Do not run scanners against public demo or production. Run Sonar baseline locally and commit measured quality_gate.conf. Fix mismatches; do not suppress unexpected failures. Strict xfails require confirmed issue and do not count as successful release tests.
4. Use actual reports to fill all tables. Confirm defects before logging issues/Pareto/RCA, analyse at least 15 actual survivors, kill killable mutants, obtain real before/after accessibility evidence, four k6 runs and recovery checks. Resolve discrepancy between 21 planned state transitions and table total 22 by counting actual collected cases (including any additional cross-state test). Check complete page 4 and page 7 of brief if available.
5. Open the documented fix and deliberately failing PR on your own fork. Require both named status checks; capture red and green run URLs and blocked merge evidence. Do not merge the intentionally weakened rule. Verify deployment gate, not just workflow YAML. Capture real screenshots using browser/OS tools or Playwright.
6. Complete actual effort and weekly reports, release decision and AI record; export PDF and ZIP the full repository including `.git` per brief. Exclude seed credentials, tokens, `.env`, node_modules, caches and private browser traces. Verify archive listing before upload. This overlay alone is NOT the required final repository ZIP.

Release decision: HOLD pending measured X1–X3 and confirmed absence of Critical/P1 defects. Unknown is not a pass.
