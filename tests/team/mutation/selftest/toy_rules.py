"""Toy module used only to self-test the custom mutation runner (not DefectDojo code)."""


class Rejected(Exception):
    pass


def check_ticket(*, open_, approved, blocked, waived):
    if (open_ or approved) and blocked:
        raise Rejected("blocked tickets cannot be open or approved")
    if waived and not approved:
        raise Rejected("only approved tickets can be waived")


def close_ticket(ticket):
    ticket.active = False
    ticket.is_mitigated = True


def priority_code(level):
    if level == "Critical":
        return "S0"
    if level == "High":
        return "S1"
    return "S5"
