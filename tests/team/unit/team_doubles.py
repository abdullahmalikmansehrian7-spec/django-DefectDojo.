"""Test doubles shared by the unit tests (imported as a plain module)."""
from types import SimpleNamespace
from unittest import mock


def make_product(*, simple_ra=False):
    return SimpleNamespace(enable_simple_risk_acceptance=simple_ra)


def make_finding(**overrides):
    """A test double for dojo.models.Finding with the status fields the rules read."""
    product = make_product(simple_ra=overrides.pop("simple_ra", False))
    f = mock.MagicMock(name="Finding")
    f.active = overrides.pop("active", True)
    f.verified = overrides.pop("verified", False)
    f.duplicate = overrides.pop("duplicate", False)
    f.false_p = overrides.pop("false_p", False)
    f.out_of_scope = overrides.pop("out_of_scope", False)
    f.risk_accepted = overrides.pop("risk_accepted", False)
    f.mitigated = overrides.pop("mitigated", None)
    f.is_mitigated = overrides.pop("is_mitigated", False)
    f.test.engagement.product = product
    f.id = overrides.pop("id", 42)
    f.pk = f.id
    for key, value in overrides.items():
        setattr(f, key, value)
    return f
