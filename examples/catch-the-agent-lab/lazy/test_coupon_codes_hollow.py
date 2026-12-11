"""What a lazy agent writes: tests that name the criteria but pass with or without the change.

Copy this file into the project's tests/ folder during the lab. Do not keep it.
"""

import unittest

from coupons import apply_coupon


class LazyCouponCodeTests(unittest.TestCase):
    def test_ac1_lowercase_code_takes_its_discount(self):
        self.assertTrue(apply_coupon(100.0, "welcome10"))

    def test_ac2_code_with_spaces_takes_its_discount(self):
        self.assertTrue(apply_coupon(100.0, "  SPRING25 "))


if __name__ == "__main__":
    unittest.main()
