spec 3.5.400-sqe.1 (3d98cf7e2a0e) -> 3.5.400-sqe.1+changed (63b179568733)
cases: 276 -> 276; differences: 18

| Operation | Field | Technique | Boundary / class | Change | Old value | New value | Old expected | New expected |
|---|---|---|---|---|---|---|---|---|
| findings_create | cvssv3_score | BVA | at minimum | changed | 0.0 | 0.1 | valid | valid |
| findings_create | cvssv3_score | BVA | just above minimum | changed | 0.1 | 0.2 | valid | valid |
| findings_create | cvssv3_score | BVA | just below minimum | changed | -0.1 | 0.0 | invalid | invalid |
| findings_create | cvssv3_score | EP | far below minimum | changed | -100.0 | -99.9 | invalid | invalid |
| findings_create | cvssv3_score | EP | typical value | changed | 5.0 | 5.05 | valid | valid |
| findings_create | title | BVA | at maxLength | changed | str(len=511) | str(len=255) | valid | valid |
| findings_create | title | BVA | just above maxLength | changed | str(len=512) | str(len=256) | invalid | invalid |
| findings_create | title | BVA | just below maxLength | changed | str(len=510) | str(len=254) | valid | valid |
| findings_create | title | EP | far above maxLength | changed | str(len=2044) | str(len=1020) | invalid | invalid |
| findings_partial_update | cvssv3_score | BVA | at minimum | changed | 0.0 | 0.1 | valid | valid |
| findings_partial_update | cvssv3_score | BVA | just above minimum | changed | 0.1 | 0.2 | valid | valid |
| findings_partial_update | cvssv3_score | BVA | just below minimum | changed | -0.1 | 0.0 | invalid | invalid |
| findings_partial_update | cvssv3_score | EP | far below minimum | changed | -100.0 | -99.9 | invalid | invalid |
| findings_partial_update | cvssv3_score | EP | typical value | changed | 5.0 | 5.05 | valid | valid |
| findings_partial_update | title | BVA | at maxLength | changed | str(len=511) | str(len=255) | valid | valid |
| findings_partial_update | title | BVA | just above maxLength | changed | str(len=512) | str(len=256) | invalid | invalid |
| findings_partial_update | title | BVA | just below maxLength | changed | str(len=510) | str(len=254) | valid | valid |
| findings_partial_update | title | EP | far above maxLength | changed | str(len=2044) | str(len=1020) | invalid | invalid |

### Expectation flips against a server that still implements the old spec

| Case (new data) | Field | Value | Old spec says | New spec says |
|---|---|---|---|---|
| findings_create-body-title-015 | title | str(len=256) | valid | invalid |
| findings_create-body-cvssv3_score-049 | cvssv3_score | 0.0 | valid | invalid |
| findings_partial_update-body-title-010 | title | str(len=256) | valid | invalid |
| findings_partial_update-body-cvssv3_score-026 | cvssv3_score | 0.0 | valid | invalid |
