"""Regression tests for issue #42: an order larger than the stock left it negative."""

import unittest

from inventory import Inventory


class NegativeStockTests(unittest.TestCase):
    def setUp(self):
        self.inventory = Inventory()
        self.inventory.add("A-1", 3)

    def test_ac1_an_order_larger_than_the_stock_is_refused(self):
        # InsufficientStockError is a ValueError: the test runs on the old code too, and fails there.
        with self.assertRaises(ValueError):
            self.inventory.remove("A-1", 5)

    def test_ac2_the_stock_is_unchanged_after_a_refused_order(self):
        try:
            self.inventory.remove("A-1", 5)
        except ValueError:
            pass
        self.assertEqual(self.inventory.available("A-1"), 3)

    def test_an_order_for_all_the_stock_is_accepted(self):
        self.inventory.remove("A-1", 3)
        self.assertEqual(self.inventory.available("A-1"), 0)


if __name__ == "__main__":
    unittest.main()
