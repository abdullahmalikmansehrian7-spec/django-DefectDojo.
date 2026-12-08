"""Create a standalone test module from the actual checked-out upstream AST."""
import ast
from pathlib import Path

root = Path(__file__).resolve().parents[3]
source = root / "dojo/finding/services.py"
work = root / "isolated-mutation-work"
work.mkdir(exist_ok=True)
text = source.read_text()
node = next(n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == "_validate_status_invariants")
exact = "\n".join(text.splitlines()[node.lineno - 1:node.end_lineno]) + "\n"
(work / "status_rules.py").write_text("class ValidationError(Exception):\n    pass\n\n" + exact)
(work / "setup.cfg").write_text("[mutmut]\npaths_to_mutate = status_rules.py\ntests_dir = tests/\npytest_add_cli_args_test_selection = tests/\n")
(work / "tests").mkdir(exist_ok=True)
(work / "tests/test_status_rules.py").write_text("""import itertools
from types import SimpleNamespace
import pytest
from status_rules import ValidationError, _validate_status_invariants

@pytest.mark.parametrize("bits", list(itertools.product((False, True), repeat=7)))
def test_all_status_combinations(bits):
    a,v,d,f,r,w,s = bits
    expected = None
    if d and (a or v):
        expected = "Duplicate findings cannot be verified or active"
    elif f and v:
        expected = "False positive findings cannot be verified."
    elif r and not w and not s:
        expected = "Simple risk acceptance is disabled for this product, use the UI to accept this finding."
    elif a and r:
        expected = "Active findings cannot be risk accepted."
    kwargs = dict(is_active=a, is_verified=v, is_duplicate=d, is_false_p=f, is_risk_accepted=r,
                  was_risk_accepted=w, product=SimpleNamespace(enable_simple_risk_acceptance=s))
    if expected is None:
        assert _validate_status_invariants(**kwargs) is None
    else:
        with pytest.raises(ValidationError) as exc:
            _validate_status_invariants(**kwargs)
        assert str(exc.value) == expected
""")
print(f"Copied exact {source.relative_to(root)}:{node.lineno}-{node.end_lineno}")
