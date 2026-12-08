# Actual remote assessment record (2026-12-08)

- Full suite PR #3: https://github.com/abdullahmalikmansehrian7-spec/django-DefectDojo./pull/3
- Full CI run: https://github.com/abdullahmalikmansehrian7-spec/django-DefectDojo./actions/runs/48003955642
- Sonar artifact: https://github.com/abdullahmalikmansehrian7-spec/django-DefectDojo./actions/runs/48003955642/artifacts/16143085677
- Baseline static scan: 131584 ncloc, 28881 complexity, 34256 cognitive complexity, 16 bugs, 124 vulnerabilities, 57 smells, 2.3% duplication, 585 min debt. Quality gate OK on baseline scan; no coverage report imported. Security/reliability D/E. A project release is not approved by this baseline result.
- Test-infrastructure defect SQE-ENV-01: stale toy mutation left active=True, so the initial API job preflight failed. Commit ec860d restores original toy code and isolates pytest. Local retest 8/8 passed; remote retry passed preflight.
- SQE-ENV-02: unit-container dependency installation failed because the pinned mutmut transitive libcst dependency required a Rust compiler in Python 3.14. Commit 2d49680 separates unit requirements and attempts compatible wheel-only mutmut installation; retry failed with permission denied on /nonexistent (container user home). Correction: set PYTHONUSERBASE=/tmp/sqe-python-user, export its bin path, and use a writable audit user base; retest required.
- SQE-ENV-03: application images built and initializer exited; seed failed because a cached System_Settings instance cannot be saved. Corrective change fetches System_Settings.objects.get(no_cache=True). Retest required.
- GitHub Issues creation was rejected with HTTP 410 (disabled on fork); this document records actual infrastructure defects without claiming issue URLs.
- Negative-control PR #2 remains deliberately unmerged; protected-branch enforcement not verified.
- No invented results, product defect confirmations, participant details or screenshots. HOLD until release criteria are supported by actual evidence.
