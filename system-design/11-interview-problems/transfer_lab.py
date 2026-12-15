"""Python 3.9+. Verified facts for one transfer, with no bank connections."""
from itertools import permutations


def submit(journal, payer, request, beneficiary, paise):
    key = (payer, request)
    payload = (beneficiary, paise, "INR")
    previous, reference = journal.setdefault(key, (payload, len(journal) + 1))
    if previous != payload:
        raise ValueError("Instruction changed")
    return reference


def status(facts):
    if "credit" in facts and facts.intersection({"noncredit", "restored"}):
        return "review"
    if {"debit", "credit"} <= facts:
        return "success"
    if {"debit", "noncredit", "restored"} <= facts:
        return "reversed"
    if {"debit", "noncredit"} <= facts:
        return "resolving"
    return "pending"


def replay(events, expected):
    count = 0
    for order in permutations(events):
        facts = set()
        for event in order:
            facts.add(event)
            first = status(facts)
            facts.add(event)
            assert status(facts) == first
            if first == "success":
                assert {"debit", "credit"} <= facts
            if first == "reversed":
                assert "restored" in facts and "credit" not in facts
        assert status(facts) == expected
        count += 1
    print(expected, count, "orders")
    return count


if __name__ == "__main__":
    journal = {}
    ref = submit(journal, "Priya", "r1", "Arun", 75000)
    assert submit(journal, "Priya", "r1", "Arun", 75000) == ref
    try:
        submit(journal, "Priya", "r1", "Arun", 75001)
    except ValueError:
        pass
    else:
        raise AssertionError("Changed amount accepted")
    assert len(journal) == 1
    assert submit(journal, "Priya", "r2", "Arun", 75000) != ref
    total = sum(replay(events, expected) for events, expected in [
        (("timeout", "credit", "debit", "pending"), "success"),
        (("debit", "timeout"), "pending"),
        (("debit", "noncredit", "timeout"), "resolving"),
        (("debit", "noncredit", "restored", "timeout"), "reversed"),
        (("debit", "credit", "restored"), "review"),
        (("debit", "credit", "noncredit"), "review"),
    ])
    assert total == 68
    print(total, "orders with duplicate deliveries and request checks passed")
