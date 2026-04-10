"""Shopping cart with discount lookup."""


class Discount:
    def __init__(self, code, rate):
        self.code = code
        self.rate = rate  # e.g. 0.20 for 20%


DISCOUNTS = {
    "SAVE10": Discount("SAVE10", 0.10),
    "SAVE20": Discount("SAVE20", 0.20),
}


class Cart:
    def __init__(self):
        self.items = []

    def add_item(self, name, price, qty=1):
        self.items.append({"name": name, "price": price, "qty": qty})

    def get_total(self):
        return sum(i["price"] * i["qty"] for i in self.items)

    def get_discount(self, code):
        """Return Discount for code, or None if not found."""
        return DISCOUNTS.get(code)  # returns None for unknown codes
