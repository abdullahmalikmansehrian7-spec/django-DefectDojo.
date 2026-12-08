# 10. Defensive security assessment (owner: M3)

Local copy only, synthetic data and test accounts, passive inspection + source review + normal
application use. No active scanning, no exploit payloads.

## 10.1 Attack surface of the two workflows
| Route | Method | Workflow | Data | Authorization (source) |
|---|---|---|---|---|
| `/login`, `/logout` | GET/POST | both | credentials, session | Django auth |
| `/test/{id}/add_findings` | GET/POST | WF1 | finding fields | URL map: Test "add" |
| `/finding/{id}` | GET | WF2 | finding, notes | Finding "view" |
| `/finding/{id}/edit` | GET/POST | WF2 | status flags, severity | Finding "edit" |
| `/finding/{id}/close` | GET/POST | WF2 | note, reason flags | `url_permissions.py`: Finding "edit" |
| `/finding/{id}/open`, `/simple_risk_accept`, `/simple_risk_unaccept` | POST (`@require_POST`) | WF2 | status | Finding "edit" |
| `/finding/{id}/delete` | POST | WF2 | – | Finding "delete" (staff only) |
| `/api/v2/findings/` (+ `{id}/`, `{id}/close/`) | GET/POST/PATCH/DELETE | both | JSON | `UserHasFindingPermission`, `UserHasFindingRelatedObjectPermission`; token/session/basic auth |

## 10.2 Access matrix (expected) and automated verification
| Action | staff (R1) | member (R2) | outsider | Check |
|---|---|---|---|---|
| view finding, any product | allow | deny (404) unless authorized | deny | AC-4 (R2 deny), AC-5 (R1 allow) |
| add finding to authorized / unauthorized product | allow / allow | allow / deny | deny / deny | AC-6 (R2 deny), API `test_member_may_create…` |
| close finding (authorized product) | allow | allow | deny | AC-3 (R2 allow), UC4-EXC2 |
| delete finding | allow | **deny (403)** | deny | AC-1 (R1 allow), AC-2 (R2 deny) |

Results (`reports/security/access-checks.json` + screenshots):

| Check | Role | Action | Expected | Observed | Evidence |
|---|---|---|---|---|---|
| AC-1 | staff | delete finding | allowed | ⟦⟧ | ⟦⟧ |
| AC-2 | member | delete finding | denied | ⟦⟧ | ⟦⟧ |
| AC-3 | member | close finding (authorized) | allowed | ⟦⟧ | ⟦⟧ |
| AC-4 | member | view unauthorized finding | denied | ⟦⟧ | ⟦⟧ |
| AC-5 | staff | view any finding | allowed | ⟦⟧ | ⟦⟧ |
| AC-6 | member | add finding to unauthorized product | denied | ⟦⟧ | ⟦⟧ |

## 10.3 Security controls reviewed (observed + corroborated in source/config)
| Control | Observation (test) | Source / configuration | Assessment |
|---|---|---|---|
| SC-1 session cookie | HttpOnly ⟦⟧, SameSite ⟦⟧, Secure ⟦⟧, lifetime ⟦⟧ d (`controls.spec.js`) | `settings.dist.py`: `DD_SESSION_COOKIE_HTTPONLY=True`, `DD_SESSION_COOKIE_SAMESITE="Lax"`, `DD_SESSION_COOKIE_SECURE=False`, `DD_SESSION_COOKIE_AGE=1209600` | Secure=False by default is acceptable only behind HTTP in a lab; production must set it (SEC-02) |
| SC-2 CSRF | POST close without token → ⟦403⟧, finding unchanged | Django `CsrfViewMiddleware`; templates include `{% csrf_token %}`; state changes are `@require_POST` | ⟦⟧ |
| SC-3 logout | old session cookie after logout → redirected to login ⟦⟧ | `logout_view` → `django.contrib.auth.logout` (session flushed) | ⟦⟧ |
| SC-4 role checks | AC-1…AC-6 | `dojo/authorization/authorization.py`: delete requires `is_staff`; membership chain Finding→Test→Engagement→Product | ⟦⟧ |

## 10.4 OWASP ZAP (passive) while Playwright runs both workflows
`tests/team/security/zap/run_zap_passive.sh` → `reports/security/zap-passive.{html,json,md}`.
| Alert | Risk | URLs | Corroboration | Finding |
|---|---|---|---|---|
| ⟦from zap-passive.md⟧ | | | | |

## 10.5 Dependency audit
`tests/team/security/dependency-audit.sh`: pip-audit on `requirements.txt` (⟦N⟧ packages, listed with
versions in `packages-checked.txt`) and `npm audit` on `components/`.
| Component | Version | Advisory | Evidence | Likely impact on WF1/WF2 | Recommended correction |
|---|---|---|---|---|---|
| ⟦⟧ | | | | | |
If no advisory is found: record "0 known vulnerabilities in ⟦N⟧ packages on ⟦date⟧" — together with
SC-1…SC-4 this is the documented set of verified controls.

## 10.6 Findings (each linked to the risk register)
| ID | Finding | Evidence | Severity | Risk | Root cause | Fix |
|---|---|---|---|---|---|---|
| SEC-01 | ⟦from ZAP/audit⟧ | | | PR10 | | |
| SEC-02 | Session/CSRF cookies not `Secure` by default | SC-1, settings | Low (lab) / Medium (prod over HTTPS) | PR10 | insecure default for dev convenience | set `DD_SESSION_COOKIE_SECURE=True`, `DD_CSRF_COOKIE_SECURE=True` behind TLS |
| SEC-03 | Unbounded `limit` on list endpoint (API-W3) | API EP/BVA | Medium | PR7, PR10 | paginator without `max_limit` | set `max_limit` |
