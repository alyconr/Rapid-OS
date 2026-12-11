import unittest

from inventory import Inventory


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.inventory = Inventory()

    def test_add_puts_units_in_stock(self):
        self.inventory.add("A-1", 3)
        self.inventory.add("A-1", 2)
        self.assertEqual(self.inventory.available("A-1"), 5)

    def test_remove_takes_units_out(self):
        self.inventory.add("A-1", 5)
        self.inventory.remove("A-1", 2)
        self.assertEqual(self.inventory.available("A-1"), 3)

    def test_quantities_must_be_positive(self):
        with self.assertRaises(ValueError):
            self.inventory.add("A-1", 0)
        with self.assertRaises(ValueError):
            self.inventory.remove("A-1", -1)

    def test_unknown_sku_has_no_units(self):
        self.assertEqual(self.inventory.available("Z-9"), 0)


if __name__ == "__main__":
    unittest.main()
