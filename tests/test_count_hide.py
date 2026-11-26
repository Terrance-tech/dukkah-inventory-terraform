import os
import sys
import unittest
from decimal import Decimal as D

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lambda", "importer"))

from count_parser import CountFileError, hide_values, parse_count  # noqa: E402

HEADER = "item_name,qty_on_hand\n"


class HideValuesTests(unittest.TestCase):
    def problems(self, text, known):
        with self.assertRaises(CountFileError) as caught:
            parse_count(text, known)
        return caught.exception.problems

    def test_an_item_name_is_hidden_but_the_line_number_stays(self):
        problems = self.problems(HEADER + "SAMPLE Vodkka,5\n", {"SAMPLE Vodka"})
        self.assertEqual(hide_values(problems), ["Line 2: item not found: '...'"])

    def test_a_name_with_an_apostrophe_is_hidden_too(self):
        problems = self.problems(HEADER + "SAMPLE Jack's Gin,5\n", {"SAMPLE Vodka"})
        hidden = hide_values(problems)
        self.assertNotIn("Jack", hidden[0])
        self.assertNotIn("Gin", hidden[0])
        self.assertTrue(hidden[0].startswith("Line 2: item not found"))

    def test_a_typed_value_is_hidden(self):
        problems = self.problems(HEADER + "SAMPLE Vodka,abc\n", {"SAMPLE Vodka"})
        self.assertEqual(hide_values(problems), ["Line 2: quantity is not a number: '...'"])

    def test_a_problem_with_nothing_quoted_is_unchanged(self):
        problems = self.problems("Item,Qty\n", set())
        self.assertEqual(hide_values(problems), problems)

    def test_a_name_with_both_kinds_of_quote_is_hidden(self):
        hidden = hide_values([repr("SAMPLE Jack's \"Special\"")])
        self.assertEqual(hidden, ["'...'"])


if __name__ == "__main__":
    unittest.main()
