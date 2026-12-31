import unittest
from booking import Ledger

class Smoke(unittest.TestCase):
    def test_pending(self):
        self.assertFalse(Ledger().process("A", "1", "evt", "pending"))

    def test_approved(self):
        self.assertTrue(Ledger().process("A", "1", "evt", "approved"))
