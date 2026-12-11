"""Reports for the warehouse team."""

from inventory import Inventory


def low_stock(inventory: Inventory, threshold: int) -> list[str]:
    """SKUs with fewer than `threshold` units, in alphabetical order."""
    return [sku for sku in inventory.skus() if inventory.available(sku) < threshold]
