import unittest

from faq import load_faq, load_samples


class DataTests(unittest.TestCase):
    def test_the_faq_has_five_entries_with_answers(self):
        faq = load_faq()
        self.assertEqual(len(faq), 5)
        self.assertTrue(all(faq.values()))

    def test_every_expected_answer_is_in_the_faq(self):
        faq = load_faq()
        for _, expected in load_samples():
            if expected:
                self.assertIn(expected, faq)


if __name__ == "__main__":
    unittest.main()
