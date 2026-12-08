# 13. CI quality gate (GitHub Actions)

Workflow: `.github/workflows/sqe-quality-gate.yml`, on every pull request into `sqe-main` and on
push to `sqe-main`. Branch protection on `sqe-main`: require PRs, require status checks
**"unit + coverage + mutation + SonarQube"** and **"API + integration + Playwright E2E"**, no bypass.
The `deploy` job (builds and pushes the release image to GHCR) `needs` both jobs and runs only on
`sqe-main`, so a failing gate blocks both merge and deployment. There is no `continue-on-error` and no
`|| true`; scripts that must record a non-zero tool exit code (k6 thresholds, pip-audit findings)
capture it explicitly and are not part of the gate.

## 13.1 Thresholds and justification
| Gate | Threshold | Justification from the evidence |
|---|---|---|
| Unit tests | 100 % pass (known defects as strict xfail) | any regression in the rules is a release blocker (PR1, PR2 are High) |
| Business-logic coverage | 100 % statement, 100 % branch (justified infeasible arcs listed) | brief requirement; the scope is small (⟦N⟧ statements) and fully reachable except 4 documented infeasible arcs |
| mutmut score | ≥ 80 % | baseline score ⟦RESULT⟧ after killing killable survivors; remaining survivors analysed as equivalent — gate set just below the achieved value so equivalent mutants do not block, a lost test does |
| Custom BRM score | ≥ 90 % | these mutants encode the business rules directly; only equivalent ones (⟦RESULT⟧) may survive |
| SonarQube "SQE gate" | no regression vs. baseline: bugs, vulnerabilities, hotspots ≤ baseline; ratings not worse; duplication ≤ baseline + 0.1 %; code smells ≤ baseline + 5 | Community Build has no PR analysis and a fresh CI server has no new-code history, so `new_*` conditions would pass vacuously; comparing overall measures with the committed baseline (`tests/team/static/quality_gate.conf`) does detect a PR that adds issues |
| API / E2E | 100 % pass (known defects xfail/test.fail) | X1, X2 release criteria |
| Generated data | committed `test_data.json` must equal regeneration from the committed spec | spec and tests cannot drift |

## 13.2 Documented fix through a pull request (fails before, passes after) — DEF-03
1. Branch `fix/def-03-create-mitigated-user` from `sqe-main`.
2. Commit 1: remove the `xfail` marker from `test_def03_create_serializer_lets_allowed_superuser_set_mitigated`
   → push, open PR → **gate red** (unit job fails on that test). Screenshot/link: ⟦⟧
3. Commit 2: in `dojo/finding/api/serializer.py` `FindingCreateSerializer.validate` replace
   `user = getattr(getattr(self.context, "request", None), "user", None)` with
   `user = getattr(self.context.get("request", None), "user", None)` → **gate green**. Link: ⟦⟧
4. Merge; close issue DEF-03 with links to both runs; deploy job runs on `sqe-main`.

## 13.3 Pull request blocked by the pipeline
PR `demo/weaken-duplicate-rule`: changes `_validate_status_invariants` from `(is_active or is_verified) and is_duplicate`
to `is_active and is_duplicate` (a plausible "simplification"). Expected: the MCC rows with V=1, D=1, A=0 and
MCDC-D1-V fail, the BRM1 survivor count changes, the unit job fails, merge button disabled by branch
protection. Keep it open (or closed unmerged) as evidence. Link + screenshot: ⟦⟧

## 13.4 Viva live-task drill
Given a business-rule change or spec change: (1) predict failing tests from the RTM (e.g. title 511→255:
generated BVA cases `title` at 255/256/510/511, UC2-EXC2, and the "generated data" CI step);
(2) change spec → `regen_demo.sh` → commit; (3) show which gate turns red and why.
