"""
Critical module: dojo/finding/services.py :: _validate_status_invariants
(BR2 status invariants + BR3 simple-risk-acceptance gate).

The function evaluates four decisions in order; the first one that is true raises:

  D1  (A or V) and D          -> "Duplicate findings cannot be verified or active"
  D2  F and V                 -> "False positive findings cannot be verified."
  D3  R and not W and not S   -> "Simple risk acceptance is disabled for this product, ..."
  D4  A and R                 -> "Active findings cannot be risk accepted."

  A=is_active V=is_verified D=is_duplicate F=is_false_p R=is_risk_accepted
  W=was_risk_accepted S=product.enable_simple_risk_acceptance

Multiple-condition coverage (MCC): the 7 conditions are independent inputs, so the
complete MCC table is all 2**7 = 128 combinations. Every row is executed below and the
outcome is compared with the decision table in docs/sqe/01_scope_and_test_basis.md
(oracle `expected_outcome`). Row ids (e.g. MCC-045) match the table in
docs/sqe/07_whitebox_static_mutation.md.
"""
import itertools

import pytest
from rest_framework.exceptions import ValidationError

from dojo.finding.services import _validate_status_invariants

from team_doubles import make_product

MESSAGES = {
    "D1": "Duplicate findings cannot be verified or active",
    "D2": "False positive findings cannot be verified.",
    "D3": "Simple risk acceptance is disabled for this product, use the UI to accept this finding.",
    "D4": "Active findings cannot be risk accepted.",
}

CONDITIONS = ("A", "V", "D", "F", "R", "W", "S")


def expected_outcome(A, V, D, F, R, W, S):
    """Decision table from the test basis, rules applied in documented priority order."""
    rules = [
        ("D1", (A or V) and D),
        ("D2", F and V),
        ("D3", R and not W and not S),
        ("D4", A and R),
    ]
    for rule_id, fires in rules:
        if fires:
            return rule_id
    return "OK"


ROWS = [dict(zip(CONDITIONS, bits)) for bits in itertools.product((False, True), repeat=7)]


def _row_id(index):
    row = ROWS[index]
    return f"MCC-{index:03d}-" + "".join(k if row[k] else k.lower() for k in CONDITIONS)


@pytest.mark.br2
@pytest.mark.br3
@pytest.mark.mcc
@pytest.mark.parametrize("index", range(len(ROWS)), ids=_row_id)
def test_status_invariants_full_mcc(index):
    row = ROWS[index]
    expected = expected_outcome(**row)
    call = dict(
        is_active=row["A"], is_verified=row["V"], is_duplicate=row["D"], is_false_p=row["F"],
        is_risk_accepted=row["R"], was_risk_accepted=row["W"], product=make_product(simple_ra=row["S"]),
    )
    if expected == "OK":
        assert _validate_status_invariants(**call) is None
    else:
        with pytest.raises(ValidationError) as excinfo:
            _validate_status_invariants(**call)
        # Weak assertions let mutants survive: check the exact rule that fired.
        assert str(excinfo.value.detail[0]) == MESSAGES[expected]


def test_mcc_table_has_every_outcome():
    """Sanity check on the test design itself: all five outcomes are reachable."""
    outcomes = {expected_outcome(**row) for row in ROWS}
    assert outcomes == {"D1", "D2", "D3", "D4", "OK"}


@pytest.mark.br2
@pytest.mark.parametrize("value", [None, 0, ""], ids=["None", "zero", "empty"])
def test_falsy_non_bool_inputs_behave_as_false(value):
    """PATCH defaults can be None when a field is absent; falsy must not trip a rule."""
    _validate_status_invariants(
        is_active=value, is_verified=value, is_duplicate=True, is_false_p=value,
        is_risk_accepted=value, was_risk_accepted=False, product=make_product(simple_ra=False),
    )
