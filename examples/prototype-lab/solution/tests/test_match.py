import unittest

from faq import load_faq, match, score


class MatchTests(unittest.TestCase):
    def setUp(self):
        self.faq = load_faq()

    def test_a_question_in_other_words_finds_its_entry(self):
        self.assertEqual(match("i forgot my password, how can I reset it?", self.faq), "How do I reset my password?")

    def test_a_question_the_faq_does_not_cover_gets_no_answer(self):
        self.assertIsNone(match("what is the weather today", self.faq))

    def test_the_hypothesis_holds_for_8_of_10_sample_questions(self):
        hits, total = score()
        self.assertEqual(total, 10)
        self.assertGreaterEqual(hits, 8)


if __name__ == "__main__":
    unittest.main()
