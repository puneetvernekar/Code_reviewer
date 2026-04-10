"""Simple order processor — entry point. Uses cart module."""

from cart import Cart


def process_order(cart, discount_code=None):
    """Apply discount and return final total."""
    subtotal = cart.get_total()

    if discount_code:
        discount = cart.get_discount(discount_code)
        # BUG: discount is None when code is unknown — no null check
        total = subtotal * (1 - discount.rate)
    else:
        total = subtotal

    return round(total, 2)


if __name__ == "__main__":
    c = Cart()
    c.add_item("Widget", 25.00, qty=2)
    c.add_item("Gadget", 49.99)

    # Works fine
    print("Total (no discount):", process_order(c))

    # Crashes — unknown code
    print("Total (BLACKFRIDAY):", process_order(c, discount_code="BLACKFRIDAY"))
