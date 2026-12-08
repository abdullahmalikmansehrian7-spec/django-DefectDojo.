# 9. Usability and accessibility evaluation (owner: M3)

All checks are automated with test accounts; no participants.

## 9.1 Automated task tests (`tests/team/e2e/usability/task-tests.spec.js`)
| Test | Workflow | What is asserted | Result |
|---|---|---|---|
| USE-WF1 | WF1 | open *Add Finding*, complete with test data, confirmation "Finding added successfully.", record exists; task time annotated | ⟦⟧ |
| USE-WF2 | WF2 | submit a whitespace-only closing reason (rejected by BR1) → message says what is wrong (*reason … required*) and how to fix (*use the text area*); finding unchanged; correct → "Finding closed." | ⟦⟧ |
| USE-KB | WF2 | keyboard only: Tab reaches *Notes* → *False Positive* → *Out of Scope* → *Duplicate* → *Close Finding* in that order; typing and Enter submit the form | ⟦⟧ |

## 9.2 Lighthouse and axe-core
Key screens: add finding (UC1), edit finding (UC2/UC4), close finding incl. error state (UC3/UC4),
view finding (UC5/UC6), plus login. Lighthouse CI (accessibility, best practices, SEO, logged in via
`lh-login.cjs`) and a full axe scan (`@axe-core/playwright`, WCAG 2.0/2.1/2.2 A+AA + best practice).
`merge_findings.py` counts an issue reported by both tools once (key = screen + rule id; Lighthouse's
accessibility audits are axe rules).

| Screen | Lighthouse a11y / BP / SEO (before) | axe violations (before) | after |
|---|---|---|---|
| add finding | ⟦⟧ | ⟦⟧ | – |
| edit finding | ⟦⟧ | ⟦⟧ | – |
| close finding | ⟦⟧ | ⟦⟧ | ⟦⟧ |
| view finding | ⟦⟧ | ⟦⟧ | – |

## 9.3 Issue list (one row per distinct issue; fill from `reports/a11y/before/issues.csv`)
| # | Screen | Rule | Tools | Element | User impact | Proposed fix | Priority | Risk |
|---|---|---|---|---|---|---|---|---|
| ⟦⟧ | | | | | | | | PR9 |

Issues predicted from the templates (verify against the tools — do not report unless the tools find them):
`base.html` has no `<main>` landmark and the pages use `<h3>` as top heading (landmark-one-main,
page-has-heading-one, region); the add-finding script renames required textareas to `id="req"`, which
breaks `<label for="id_description">` and leaves the EasyMDE editor without an accessible name; field
error messages are not linked to their inputs (`aria-describedby`); icon-only help popovers have no name.

## 9.4 Fix and re-measure
Fixed screen: **Close a Finding** (`tests/team/a11y/fixed-screen/close_finding.after.html` → applied
to `dojo/templates/dojo/close_finding.html` in PR ⟦link⟧): `<main>` landmark, `<h1>`, instructions
linked with `aria-describedby`, error summary with `role="alert"` that receives focus, invalid control
gets `aria-invalid` + `aria-describedby`, typo "atleast" fixed.
Before → after: Lighthouse a11y ⟦⟧ → ⟦⟧; axe ⟦⟧ → ⟦⟧ violations; `merge_findings.py --compare`:
⟦fixed / new⟧. The axe test "fixed screen has no serious or critical violations" is the regression check.
