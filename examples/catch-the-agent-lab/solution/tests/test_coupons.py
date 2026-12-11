import unittest

from coupons import apply_coupon


class ApplyCouponTests(unittest.TestCase):
    def test_known_code_takes_its_discount(self):
        self.assertEqual(apply_coupon(100.0, "WELCOME10"), 90.0)

    def test_unknown_code_keeps_the_total(self):
        self.assertEqual(apply_coupon(100.0, "NOPE"), 100.0)


if __name__ == "__main__":
    unittest.main()
