def available(stock: int, reserved: int) -> int:
    if type(reserved) is not int or not 0 <= reserved <= stock:
        raise ValueError("Invalid reservation")
    return stock - reserved
