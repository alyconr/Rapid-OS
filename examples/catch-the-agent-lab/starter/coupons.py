"""Coupon codes for the checkout."""

COUPONS = {"WELCOME10": 10, "SPRING25": 25}


def apply_coupon(total: float, code: str) -> float:
    """Return the total after the coupon's percentage discount. An unknown code changes nothing."""
    percent = COUPONS.get(code)
    if percent is None:
        return total
    return round(total * (100 - percent) / 100, 2)
