"""Python 3.9+. Simulate crashes with durable journal and provider state."""
from dataclasses import dataclass


@dataclass
class Sale:
    payment: str
    intent: bool = False
    evidence: bool = False
    drops: int = 0  # Test oracle, unavailable to recovery.
    refunds: int = 0
    captures: int = 0
    inventory: str = "reserved"

    def recover(self):
        # Assume an authoritative payment lookup succeeds on each restart.
        if self.evidence:
            self.inventory = "sold"
            if self.payment == "authorized":
                self.payment = "captured"
                self.captures += 1
        else:
            self.inventory = "quarantined" if self.intent else "available"
            if self.payment == "captured":
                self.payment = "refunded"
                self.refunds += 1
            elif self.payment == "authorized":
                self.payment = "released"


def interrupt(mode, boundary):
    sale = Sale(mode, captures=int(mode == "captured"))
    if boundary >= 1:
        sale.intent = True
    if boundary >= 2:
        sale.drops += 1
    if boundary >= 3:
        sale.evidence = True
    if boundary >= 4 and mode == "authorized":
        sale.payment = "captured"  # Provider succeeded, response lost.
        sale.captures += 1
    return sale


if __name__ == "__main__":
    losses = 0
    for mode in ("authorized", "captured"):
        for cut, label in enumerate(("payment", "intent", "drop", "evidence", "settled")):
            sale = interrupt(mode, cut)
            sale.recover()
            first = vars(sale).copy()
            sale.recover()
            assert first == vars(sale)
            assert sale.drops == int(cut >= 2)
            assert sale.captures <= 1 and sale.refunds <= 1
            assert sale.captures - sale.refunds == int(cut >= 3)
            assert sale.inventory == ("available", "quarantined", "quarantined",
                                      "sold", "sold")[cut]
            losses += int(sale.drops and sale.payment != "captured")
            print(mode, label, sale.payment, sale.inventory)
    assert losses == 2
    print("Unproven deliveries absorbed by merchant:", losses)
