"""
Business-rule mutation operators (complement mutmut's generic operators).

Each operator walks the AST of a target module, restricted to the configured functions,
and yields Mutant objects. A mutant is applied by rebuilding the module source with
ast.unparse (formatting changes, behaviour does not).

  BRM1 ConditionDrop    (BR2/BR3, MC/DC)  drop ONE operand of an and/or inside an `if` test, or
                                           drop a `not`. A survivor means the tests never showed
                                           that this condition independently affects the decision.
  BRM2 RuleOrderSwap    (BR2)             swap two consecutive `if ...: raise` guards. Survives
                                           when no test violates both rules at once and checks
                                           WHICH message wins (rule priority).
  BRM3 StatusFlagFlip   (BR4)             flip True/False in `finding.<status flag> = <const>`
                                           (active, verified, risk_accepted, is_mitigated, ...):
                                           the state a transition leaves the finding in.
  BRM4 SeverityMapShift (BR5)             shift a severity mapping result to the neighbouring
                                           class (S0->S1, 4->3, ...).
"""
from __future__ import annotations

import ast
import copy
from dataclasses import dataclass, field

STATUS_FLAGS = {"active", "verified", "risk_accepted", "is_mitigated", "false_p", "duplicate",
                "out_of_scope", "under_review", "mitigated", "risk_accepted"}
SEVERITY_SHIFT = {"S0": "S1", "S1": "S2", "S2": "S3", "S3": "S4", "S4": "S0", "S5": "S4",
                  4: 3, 3: 2, 2: 1, 1: 0, 0: 1, 5: 4}


@dataclass
class Mutant:
    operator: str
    function: str
    lineno: int
    description: str
    tree: ast.Module = field(repr=False)

    def source(self) -> str:
        return ast.unparse(ast.fix_missing_locations(self.tree)) + "\n"


def _functions(tree: ast.Module, wanted: set[str] | None):
    """Yield (qualified name, node path) for module functions and class methods."""
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if wanted is None or node.name in wanted:
                yield node.name, node
        elif isinstance(node, ast.ClassDef):
            for sub in node.body:
                if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    q = f"{node.name}.{sub.name}"
                    if wanted is None or q in wanted:
                        yield q, sub


def _locate(tree, qualname):
    for q, node in _functions(tree, None):
        if q == qualname:
            return node
    raise KeyError(qualname)


def _clone_and_get(tree, qualname, path):
    """Deep-copy the module and return (copy, node at `path` inside function `qualname`)."""
    new = copy.deepcopy(tree)
    node = _locate(new, qualname)
    for step in path:
        node = getattr(node, step[0]) if step[1] is None else getattr(node, step[0])[step[1]]
    return new, node


def _walk_with_path(node, path=()):
    for name, value in ast.iter_fields(node):
        if isinstance(value, list):
            for i, item in enumerate(value):
                if isinstance(item, ast.AST):
                    p = path + ((name, i),)
                    yield p, item
                    yield from _walk_with_path(item, p)
        elif isinstance(value, ast.AST):
            p = path + ((name, None),)
            yield p, value
            yield from _walk_with_path(value, p)


# ----------------------------------------------------------------------------- BRM1
def condition_drop(tree, qualname, func):
    for path, node in _walk_with_path(func):
        if not isinstance(node, ast.If):
            continue
        for tpath, tnode in [((), node.test)] + list(_walk_with_path(node.test)):
            full = path + (("test", None),) + tpath
            if isinstance(tnode, ast.BoolOp) and len(tnode.values) >= 2:
                for i in range(len(tnode.values)):
                    new, target = _clone_and_get(tree, qualname, full)
                    dropped = ast.unparse(target.values[i])
                    del target.values[i]
                    if len(target.values) == 1:
                        _replace(new, qualname, full, target.values[0])
                    yield Mutant("BRM1-ConditionDrop", qualname, node.lineno,
                                 f"drop operand `{dropped}` from `{ast.unparse(tnode)}`", new)
            if isinstance(tnode, ast.UnaryOp) and isinstance(tnode.op, ast.Not):
                new, target = _clone_and_get(tree, qualname, full)
                _replace(new, qualname, full, target.operand)
                yield Mutant("BRM1-ConditionDrop", qualname, node.lineno,
                             f"drop `not` in `{ast.unparse(tnode)}`", new)


def _replace(tree, qualname, path, replacement):
    parent_path, last = path[:-1], path[-1]
    node = _locate(tree, qualname)
    for step in parent_path:
        node = getattr(node, step[0]) if step[1] is None else getattr(node, step[0])[step[1]]
    if last[1] is None:
        setattr(node, last[0], replacement)
    else:
        getattr(node, last[0])[last[1]] = replacement


# ----------------------------------------------------------------------------- BRM2
def _is_guard(stmt):
    return isinstance(stmt, ast.If) and not stmt.orelse and any(isinstance(s, ast.Raise) for s in stmt.body)


def rule_order_swap(tree, qualname, func):
    for path, node in [((), func)] + list(_walk_with_path(func)):
        body = getattr(node, "body", None)
        if not isinstance(body, list):
            continue
        for i in range(len(body) - 1):
            if _is_guard(body[i]) and _is_guard(body[i + 1]):
                new = copy.deepcopy(tree)
                target = _locate(new, qualname)
                for step in path:
                    target = getattr(target, step[0]) if step[1] is None else getattr(target, step[0])[step[1]]
                target.body[i], target.body[i + 1] = target.body[i + 1], target.body[i]
                yield Mutant("BRM2-RuleOrderSwap", qualname, body[i].lineno,
                             f"swap guard `if {ast.unparse(body[i].test)}` with `if {ast.unparse(body[i + 1].test)}`", new)


# ----------------------------------------------------------------------------- BRM3
def status_flag_flip(tree, qualname, func):
    for path, node in _walk_with_path(func):
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Attribute) and node.targets[0].attr in STATUS_FLAGS
                and isinstance(node.value, ast.Constant) and isinstance(node.value.value, bool)):
            new, target = _clone_and_get(tree, qualname, path)
            target.value = ast.Constant(not node.value.value)
            yield Mutant("BRM3-StatusFlagFlip", qualname, node.lineno,
                         f"`{ast.unparse(node)}` -> `{ast.unparse(target)}`", new)


# ----------------------------------------------------------------------------- BRM4
def severity_map_shift(tree, qualname, func):
    for path, node in _walk_with_path(func):
        if isinstance(node, ast.Return) and isinstance(node.value, ast.Constant) \
                and node.value.value in SEVERITY_SHIFT and not isinstance(node.value.value, bool):
            new, target = _clone_and_get(tree, qualname, path)
            target.value = ast.Constant(SEVERITY_SHIFT[node.value.value])
            yield Mutant("BRM4-SeverityMapShift", qualname, node.lineno,
                         f"return {node.value.value!r} -> return {SEVERITY_SHIFT[node.value.value]!r}", new)


OPERATORS = {
    "BRM1": condition_drop,
    "BRM2": rule_order_swap,
    "BRM3": status_flag_flip,
    "BRM4": severity_map_shift,
}


def generate(source: str, functions: dict[str, list[str]]) -> list[Mutant]:
    """functions: operator id -> list of qualified function names it applies to."""
    tree = ast.parse(source)
    mutants: list[Mutant] = []
    for op_id, names in functions.items():
        op = OPERATORS[op_id]
        for qualname, func in _functions(tree, set(names)):
            mutants.extend(op(tree, qualname, func))
    return mutants
