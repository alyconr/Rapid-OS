"""Stock levels of a small warehouse, by SKU."""


class Inventory:
    def __init__(self) -> None:
        self._stock: dict[str, int] = {}

    def add(self, sku: str, quantity: int) -> None:
        """Put `quantity` units of `sku` into stock."""
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        self._stock[sku] = self._stock.get(sku, 0) + quantity

    def remove(self, sku: str, quantity: int) -> None:
        """Take `quantity` units of `sku` out of stock, for an order."""
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        self._stock[sku] = self._stock.get(sku, 0) - quantity

    def available(self, sku: str) -> int:
        """Units of `sku` in stock."""
        return self._stock.get(sku, 0)

    def skus(self) -> list[str]:
        return sorted(self._stock)
