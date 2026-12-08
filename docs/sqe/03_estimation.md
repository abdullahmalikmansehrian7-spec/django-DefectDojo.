# 3. Three-point estimation (PERT) and actual effort

E = (O + 4M + P) / 6, SD = (P − O) / 6, in person-hours. "Actual" is filled from the time log in the
weekly reports at the end of the project; variance = Actual − E.

| Area | Owner | O | M | P | E | SD | Actual | Variance | Note |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| Setup, baseline, seed/reset scripts | all | 4 | 8 | 16 | 8.7 | 2.0 | ⟦⟧ | ⟦⟧ | first DefectDojo build is slow |
| Scope, test basis, requirements, rules | all | 4 | 6 | 10 | 6.3 | 1.0 | ⟦⟧ | ⟦⟧ | |
| SonarQube + hand CC | M1 | 3 | 5 | 10 | 5.5 | 1.2 | ⟦⟧ | ⟦⟧ | |
| Unit tests, MCC/MC-DC, coverage gate | M1 | 12 | 18 | 30 | 19.0 | 3.0 | ⟦⟧ | ⟦⟧ | highest-risk area |
| Mutation (mutmut + custom operators, 15 survivors) | M1 | 8 | 12 | 20 | 12.7 | 2.0 | ⟦⟧ | ⟦⟧ | |
| CI gate, fix PR, blocked PR | M1 | 6 | 10 | 18 | 10.7 | 2.0 | ⟦⟧ | ⟦⟧ | |
| OpenAPI spec + generator + regeneration | M2 | 8 | 12 | 20 | 12.7 | 2.0 | ⟦⟧ | ⟦⟧ | |
| API & integration tests, API coverage | M2 | 10 | 16 | 26 | 16.7 | 2.7 | ⟦⟧ | ⟦⟧ | |
| Use-case specs + Playwright (6 UC × 5 flows) | all | 12 | 18 | 30 | 19.0 | 3.0 | ⟦⟧ | ⟦⟧ | |
| Usability + accessibility (before/after) | M3 | 6 | 10 | 16 | 10.3 | 1.7 | ⟦⟧ | ⟦⟧ | |
| Security (access matrix, ZAP, audit) | M3 | 6 | 9 | 15 | 9.5 | 1.5 | ⟦⟧ | ⟦⟧ | |
| Performance (k6) + recovery | M3 | 5 | 8 | 14 | 8.5 | 1.5 | ⟦⟧ | ⟦⟧ | |
| Test management (plan, risks, RTM, defects, RCA, reports) | all | 10 | 14 | 22 | 14.7 | 2.0 | ⟦⟧ | ⟦⟧ | |
| Report + viva preparation | all | 8 | 12 | 18 | 12.3 | 1.7 | ⟦⟧ | ⟦⟧ | |
| **Total** | | **102** | **158** | **265** | **166.5** | **7.6** ¹ | ⟦⟧ | ⟦⟧ | |

¹ Total SD = √Σ SD² (areas assumed independent). 95 % interval ≈ 166.5 ± 1.96 × 7.6 ≈ 152 – 181 h.

Comparison at the end (completion report): explain each area whose actual lies outside E ± 2 SD.
