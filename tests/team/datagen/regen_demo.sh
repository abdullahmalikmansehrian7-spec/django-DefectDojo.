#!/usr/bin/env bash
# Demo for the brief: change two constraints, regenerate, and show the effect.
#   1. apply changes/two-constraints.yaml to the spec -> generated/changed/findings-api.changed.yaml
#   2. regenerate test data from the changed spec
#   3. diff baseline vs regenerated data (which cases moved / flipped expectation)
#   4. optionally run the API EP/BVA tests with the regenerated data against the
#      UNCHANGED server: the flipped cases fail, proving the tests follow the spec.
# Usage: tests/team/datagen/regen_demo.sh [--run-api]
set -euo pipefail
cd "$(git rev-parse --show-toplevel)/tests/team/datagen"
mkdir -p generated/changed
python3 generate.py openapi/findings-api.yaml -o generated/test_data.json --markdown generated/summary.md
python3 apply_changes.py openapi/findings-api.yaml changes/two-constraints.yaml -o generated/changed/findings-api.changed.yaml
python3 generate.py generated/changed/findings-api.changed.yaml -o generated/changed/test_data.json \
  --markdown generated/changed/summary.md
python3 diff_generated.py generated/test_data.json generated/changed/test_data.json \
  --old-spec openapi/findings-api.yaml --markdown generated/changed/DIFF.md
if [ "${1:-}" = "--run-api" ]; then
  cd "$(git rev-parse --show-toplevel)"
  SQE_TEST_DATA=tests/team/datagen/generated/changed/test_data.json \
    python3 -m pytest -c tests/team/api/pytest.ini --rootdir . tests/team/api/test_ep_bva_generated.py \
      -k "title or cvssv3_score"
fi
