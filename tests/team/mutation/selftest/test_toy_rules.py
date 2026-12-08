from types import SimpleNamespace

import pytest

from toy_rules import Rejected, check_ticket, close_ticket, priority_code


@pytest.mark.parametrize(("o", "a", "b", "w", "msg"), [
    (True, False, True, False, "blocked"),
    (False, True, True, False, "blocked"),
    (True, False, False, False, None),
    (False, False, False, True, "waived"),
    (False, True, False, True, None),
    (False, True, True, True, "blocked"),     # both rules violated: priority of rule 1
])
def test_check_ticket(o, a, b, w, msg):
    if msg is None:
        check_ticket(open_=o, approved=a, blocked=b, waived=w)
    else:
        with pytest.raises(Rejected, match=msg):
            check_ticket(open_=o, approved=a, blocked=b, waived=w)


def test_close_ticket():
    t = SimpleNamespace(active=True, is_mitigated=False)
    close_ticket(t)
    assert t.active is False  # is_mitigated deliberately not asserted (weak assertion)


def test_priority_code():
    assert priority_code("Critical") == "S0"
    # deliberately weak: "High" is not checked, so its mutant must SURVIVE
    assert priority_code("Low") == "S5"
