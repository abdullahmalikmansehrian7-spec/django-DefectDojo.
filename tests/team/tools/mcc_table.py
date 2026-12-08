#!/usr/bin/env python3
"""Print the complete MCC table of _validate_status_invariants (docs/sqe/18_appendix_mcc_table.md) and
verify the MC/DC pairs derived from it. The oracle is the BR2/BR3 decision table of the test basis."""
import itertools

C = ("A", "V", "D", "F", "R", "W", "S")


def outcome(A, V, D, F, R, W, S):
    if (A or V) and D:
        return "D1"
    if F and V:
        return "D2"
    if R and not W and not S:
        return "D3"
    if A and R:
        return "D4"
    return "OK"


def idx(**bits):
    return sum(int(bits.get(c, 0)) << (6 - i) for i, c in enumerate(C))


PAIRS = [("D1", "A", dict(A=1, D=1)), ("D1", "V", dict(V=1, D=1)), ("D1", "D", dict(A=1, D=1)),
         ("D2", "F", dict(F=1, V=1)), ("D2", "V", dict(F=1, V=1)),
         ("D3", "R", dict(R=1)), ("D3", "W", dict(R=1)), ("D3", "S", dict(R=1)),
         ("D4", "A", dict(A=1, R=1, W=1)), ("D4", "R", dict(A=1, R=1, W=1))]

rows = list(itertools.product((0, 1), repeat=7))
print("| Row | A | V | D | F | R | W | S | D1 (A∨V)∧D | D2 F∧V | D3 R∧¬W∧¬S | D4 A∧R | Outcome |")
print("|---:|---|---|---|---|---|---|---|---|---|---|---|---|")
for i, r in enumerate(rows):
    b = dict(zip(C, r))
    d1 = (b["A"] or b["V"]) and b["D"]
    d2 = b["F"] and b["V"]
    d3 = b["R"] and not b["W"] and not b["S"]
    d4 = b["A"] and b["R"]
    t = lambda x: "T" if x else "F"
    print(f"| MCC-{i:03d} | " + " | ".join(str(v) for v in r) + f" | {t(d1)} | {t(d2)} | {t(d3)} | {t(d4)} | {outcome(*r)} |")
print()
print("| Pair | Decision | Condition | True row | Outcome | False row | Outcome |")
print("|---|---|---|---|---|---|---|")
for dec, cond, true_bits in PAIRS:
    t_idx = idx(**true_bits)
    false_bits = dict(true_bits)
    false_bits[cond] = 1 - true_bits.get(cond, 0)
    f_idx = idx(**false_bits)
    to, fo = outcome(*rows[t_idx]), outcome(*rows[f_idx])
    assert to == dec and fo == "OK", (dec, cond, to, fo)
    print(f"| MCDC-{dec}-{cond} | {dec} | {cond} | MCC-{t_idx:03d} | {to} | MCC-{f_idx:03d} | {fo} |")
