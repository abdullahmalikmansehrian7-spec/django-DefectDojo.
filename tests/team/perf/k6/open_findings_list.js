// k6 workload: "list the open findings of a test" - GET /api/v2/findings/?test=<id>&active=true
// The read used by BOTH workflows: WF1 users check the finding appeared, WF2 users pick the
// next finding to triage from this list.
//
// Two scenarios in one run so only the steady state is measured:
//   warmup  - VUS virtual users for 15 s (not measured)
//   measure - VUS virtual users for 65 s starting at 15 s (>= 60 s measured at full load)
// Targets (docs/sqe/11_performance_recovery.md):
//   1 VU : p95 <= 500 ms,  unexpected failures < 1 %
//   5 VUs: p95 <= 1000 ms, unexpected failures < 1 %
//
// Usage: k6 run -e VUS=1 -e LABEL=vu1-run1 tests/team/perf/k6/open_findings_list.js
import http from 'k6/http';
import { check } from 'k6';
import { Rate, Trend } from 'k6/metrics';

const SEED = JSON.parse(open('../../setup/.seed.json'));
const BASE = __ENV.DD_BASE_URL || 'http://localhost:8080';
const VUS = Number(__ENV.VUS || 1);
const LABEL = __ENV.LABEL || `vu${VUS}`;
const P95_LIMIT = VUS === 1 ? 500 : 1000;

const unexpected = new Rate('unexpected_failures');
const listTime = new Trend('list_duration_ms', true);

export const options = {
  scenarios: {
    warmup: { executor: 'constant-vus', vus: VUS, duration: '15s', tags: { phase: 'warmup' } },
    measure: { executor: 'constant-vus', vus: VUS, duration: '65s', startTime: '15s', tags: { phase: 'measure' } },
  },
  thresholds: {
    'http_req_duration{phase:measure}': [`p(95)<=${P95_LIMIT}`],
    'unexpected_failures{phase:measure}': ['rate<0.01'],
    'http_reqs{phase:measure}': ['count>=0'],   // forces a sub-metric so req/s excludes the warm-up
  },
  summaryTrendStats: ['avg', 'min', 'med', 'p(90)', 'p(95)', 'p(99)', 'max'],
};

const params = {
  headers: { Authorization: `Token ${SEED.users.staff.token}`, Accept: 'application/json' },
  tags: { name: 'GET /api/v2/findings/?test&active' },
};

export default function () {
  const url = `${BASE}/api/v2/findings/?test=${SEED.products.ra_on.test}&active=true&limit=25`;
  const res = http.get(url, params);
  const ok = check(res, {
    'status is 200': (r) => r.status === 200,
    'body has results': (r) => { try { return Array.isArray(r.json('results')); } catch (e) { return false; } },
  });
  unexpected.add(!ok);
  listTime.add(res.timings.duration);
}

export function handleSummary(data) {
  const m = data.metrics;
  const measured = m['http_req_duration{phase:measure}'] || m.http_req_duration;
  const reqs = m['http_reqs{phase:measure}'] || m.http_reqs;
  const fail = m['unexpected_failures{phase:measure}'] || m.unexpected_failures;
  const summary = {
    label: LABEL, vus: VUS, p95_ms: measured.values['p(95)'], p95_limit_ms: P95_LIMIT,
    requests: reqs.values.count, rps: reqs.values.count / 65,
    unexpected_failure_pct: 100 * (fail ? fail.values.rate : 0),
    thresholds_passed: Object.values(data.metrics).every((x) => !x.thresholds || Object.values(x.thresholds).every((t) => t.ok)),
  };
  return {
    stdout: `\n${JSON.stringify(summary)}\n`,
    [`../../reports/perf/${LABEL}-summary.json`]: JSON.stringify(summary, null, 2),
    [`../../reports/perf/${LABEL}-raw-summary.json`]: JSON.stringify(data, null, 2),
  };
}
