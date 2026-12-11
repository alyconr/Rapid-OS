"""Coupon codes for the checkout."""

COUPONS = {"WELCOME10": 10, "SPRING25": 25}


def apply_coupon(total: float, code: str) -> float:
    """Return the total after the coupon's percentage discount. An unknown code changes nothing.

    The code is read without regard to case or surrounding spaces.
    """
    percent = COUPONS.get(code.strip().upper())
    if percent is None:
        return total
    return round(total * (100 - percent) / 100, 2)
