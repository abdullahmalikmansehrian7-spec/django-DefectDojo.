# 11. Performance and recovery (owner: M3)

## 11.1 Operation and targets (set before testing)
Operation: `GET /api/v2/findings/?test={id}&active=true&limit=25` — the open-findings list that WF1
users check after recording and WF2 users pick their next finding from; 50 synthetic open findings.

| Workload | p95 limit | Unexpected failures | Why these limits |
|---|---|---|---|
| 1 virtual user | ≤ 500 ms | < 1 % | single analyst working through a list: under ~0.5 s the list feels immediate and does not break the triage flow (Nielsen's 0.1 s / 1 s / 10 s limits); a list of 25 rows is a light read |
| 5 virtual users | ≤ 1000 ms | < 1 % | a small team triaging after a scan import; 1 s keeps the user's flow of thought; doubling the 1-VU limit allows for contention in the default single uwsgi container |

"Unexpected failure" = non-200 status or a body without a `results` array (k6 check). Measured per run:
p95 (ms), requests/s, unexpected-failure %, only during the 65 s steady phase after a 15 s warm-up.

## 11.2 Runs (same build, machine, starting data — `reset.sh` + 50 findings before each)
`tests/team/perf/run_k6.sh` → `reports/perf/` (raw summaries, stdout, `environment.txt`).

| Run | VUs | p95 (ms) | target | req/s | unexpected % | Verdict |
|---|---:|---:|---|---:|---:|---|
| vu1-run1 | 1 | ⟦⟧ | ≤ 500 | ⟦⟧ | ⟦⟧ | ⟦⟧ |
| vu1-run2 | 1 | ⟦⟧ | ≤ 500 | ⟦⟧ | ⟦⟧ | ⟦⟧ |
| vu5-run1 | 5 | ⟦⟧ | ≤ 1000 | ⟦⟧ | ⟦⟧ | ⟦⟧ |
| vu5-run2 | 5 | ⟦⟧ | ≤ 1000 | ⟦⟧ | ⟦⟧ | ⟦⟧ |

Interpretation to write: run-to-run variation (are the two runs within ~10 %?), how p95 and req/s scale
from 1 to 5 VUs (throughput should rise roughly ×5 if the server is not saturated; flat throughput with
rising p95 means saturation), and the verdict against X3. Environment: ⟦from environment.txt⟧.

## 11.3 Controlled failure and recovery
`tests/team/recovery/test_recovery_close_finding.py` (real PostgreSQL):
1. **Close (WF2):** JIRA lookup inside the save step raises `ConnectionError` before the finding is
   written → assert finding still active, not mitigated, **no orphan note** → dependency restored, retry
   → assert inactive, mitigated, mitigated_by = user, exactly **one** closing note, one finding.
2. **Create (WF1):** `save_cwes` raises `DatabaseError` after the finding row was saved → client retry
   → assert exactly one new finding.

Results: ⟦pass/fail per assertion⟧. Source review predicts the orphan-note assertion (DEF-05) and the
single-finding assertion (create is not atomic) fail; if confirmed they are logged, linked to PR8, and
the tests are marked strict xfail until fixed.
