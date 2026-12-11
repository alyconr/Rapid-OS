import unittest

from coupons import apply_coupon


class CouponCodeFormatTests(unittest.TestCase):
    def test_ac1_lowercase_code_takes_its_discount(self):
        self.assertEqual(apply_coupon(100.0, "welcome10"), 90.0)

    def test_ac2_code_with_spaces_takes_its_discount(self):
        self.assertEqual(apply_coupon(100.0, "  SPRING25 "), 75.0)


if __name__ == "__main__":
    unittest.main()
