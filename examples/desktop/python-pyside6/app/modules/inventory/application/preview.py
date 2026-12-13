from ..domain.stock import available


def preview(quantity: int) -> str:
    return f"{available(12, quantity)} available"
