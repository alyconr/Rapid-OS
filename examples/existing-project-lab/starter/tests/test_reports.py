import unittest

from inventory import Inventory
from reports import low_stock


class LowStockTests(unittest.TestCase):
    def test_lists_skus_under_the_threshold(self):
        inventory = Inventory()
        inventory.add("A-1", 2)
        inventory.add("B-2", 10)
        inventory.add("C-3", 4)
        self.assertEqual(low_stock(inventory, 5), ["A-1", "C-3"])


if __name__ == "__main__":
    unittest.main()
