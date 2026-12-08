"""
Isolated tests of the exact checked-out DefectDojo status invariant.

Only the function AST is executed; Django ValidationError is replaced with a
minimal stand-in. This does not test Django integration or other functions.
"""
import ast
import csv
import itertools
import pathlib
import types
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
SOURCE = ROOT / "dojo/finding/services.py"
NAME = "_validate_status_invariants"
node = next(n for n in ast.parse(SOURCE.read_text()).body
            if isinstance(n, ast.FunctionDef) and n.name == NAME)


class ValidationError(Exception):
    pass


namespace = {"ValidationError": ValidationError}
module_code = compile(ast.Module(body=[node], type_ignores=[]), str(SOURCE), "exec")
function_code = next(c for c in module_code.co_consts if isinstance(c, types.CodeType) and c.co_name == NAME)
validate = types.FunctionType(function_code, namespace)


def expected(a, v, d, f, r, w, s):
    if d and (a or v):
        return "Duplicate findings cannot be verified or active"
    if f and v:
        return "False positive findings cannot be verified."
    if r and not w and not s:
        return "Simple risk acceptance is disabled for this product, use the UI to accept this finding."
    if a and r:
        return "Active findings cannot be risk accepted."
    return "OK"


def observed(function, a, v, d, f, r, w, s):
    try:
        function(is_active=a, is_verified=v, is_duplicate=d, is_false_p=f,
                 is_risk_accepted=r, was_risk_accepted=w,
                 product=types.SimpleNamespace(enable_simple_risk_acceptance=s))
    except ValidationError as error:
        return str(error)
    return "OK"


class StatusInvariantTests(unittest.TestCase):
    def test_mcc(self):
        rows = []
        for bits in itertools.product((False, True), repeat=7):
            actual = observed(validate, *bits)
            want = expected(*bits)
            rows.append((*map(int, bits), want, actual, actual == want))
        report = ROOT / "tests/team/reports/isolated-mcc.csv"
        report.parent.mkdir(parents=True, exist_ok=True)
        with report.open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["A", "V", "D", "F", "R", "W", "S", "expected", "actual", "pass"])
            writer.writerows(rows)
        for i, row in enumerate(rows):
            with self.subTest(case=i):
                self.assertTrue(row[-1], row)


if __name__ == "__main__":
    unittest.main(verbosity=2)
