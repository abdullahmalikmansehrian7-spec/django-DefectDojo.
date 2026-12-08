# 17. AI-use record

Generative AI was used. Every output listed here must be read, run and checked by the member who
owns the area before it is committed under their name; prompts are kept in `docs/sqe/ai-prompts/`.

| # | Date | Tool | Member | Purpose | Output produced | What we checked / changed |
|---|---|---|---|---|---|---|
| 1 | 2026-12-03 | Claude (Anthropic), Claude Opus 5.5 in claude.ai | ⟦who ran the session⟧ | Read the brief and the DefectDojo source at e1240990; propose workflows, rules, test design; draft test code, scripts, CI workflow and documents | First draft of everything under `tests/team/`, `docs/sqe/`, `.github/`, `sonar-project.properties`, `setup.cfg`, the report draft | ⟦per area: list what you ran, what failed, what you rewrote. Must cover: every test executed against our stack; every number in the report produced by our own runs; source references re-checked⟧ |
| 2 | | | | | | |

Facts about item 1 that the team must know:
* The AI could not run DefectDojo, SonarQube, ZAP, Lighthouse, k6, mutmut or GitHub Actions (no
  network/package installs in its sandbox). It **did** run: the OpenAPI generator and the regeneration
  diff, the custom mutation runner on its toy self-test, the CFG/complexity count, the MCC table and
  pair check, and syntax checks of all scripts. No test results, metrics or screenshots in the report
  come from the AI — every ⟦RESULT⟧ placeholder must be filled from our own runs.
* Defects DEF-01…DEF-06 and API-W1…W6 are **predictions from source review**, to be confirmed or
  rejected by running the named tests.
* Selectors, field names and status codes were derived from the templates/serializers at the baseline
  commit and may need adjustment on first run.

## Additional AI review — 2026-12-07
ChatGPT reviewed the supplied report and overlay, reran independent generator/MCC/toy mutation checks, strengthened proposed CI fail-closed logic and revised report status. The team must identify the requesting member and verify these edits, run the full stack and record any changes. No generated screenshots. See `19_evidence_status.md` and `tests/team/reports/offline/`.
