import os
import sys
import unittest
from decimal import Decimal as D

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lambda", "importer"))

from count_parser import CountFileError, parse_count  # noqa: E402

KNOWN = {"SAMPLE Vodka", "SAMPLE Whisky", "SAMPLE Lager"}
HEADER = "item_name,qty_on_hand\n"


class CountParserTests(unittest.TestCase):
    def test_a_good_file_gives_the_counts(self):
        counts = parse_count(HEADER + "SAMPLE Vodka,2250\nSAMPLE Lager,24\n", KNOWN)
        self.assertEqual(counts, [("SAMPLE Vodka", D(2250)), ("SAMPLE Lager", D(24))])

    def test_decimal_quantities_stay_exact(self):
        counts = parse_count(HEADER + "SAMPLE Vodka,2250.5\n", KNOWN)
        self.assertEqual(counts[0][1], D("2250.5"))

    def test_zero_is_a_valid_count(self):
        counts = parse_count(HEADER + "SAMPLE Whisky,0\n", KNOWN)
        self.assertEqual(counts, [("SAMPLE Whisky", D(0))])

    def test_an_invisible_mark_from_excel_is_ignored(self):
        counts = parse_count("\ufeff" + HEADER + "SAMPLE Vodka,100\n", KNOWN)
        self.assertEqual(len(counts), 1)

    def test_blank_lines_are_ignored(self):
        counts = parse_count(HEADER + "SAMPLE Vodka,100\n\n,\nSAMPLE Lager,5\n", KNOWN)
        self.assertEqual(len(counts), 2)

    def test_the_wrong_header_is_refused(self):
        with self.assertRaises(CountFileError):
            parse_count("Item,Qty\nSAMPLE Vodka,100\n", KNOWN)

    def test_an_unknown_item_rejects_the_whole_file(self):
        with self.assertRaises(CountFileError) as caught:
            parse_count(HEADER + "SAMPLE Vodka,100\nSAMPLE Vodkka,50\n", KNOWN)
        self.assertEqual(caught.exception.problems, ["Line 3: item not found: 'SAMPLE Vodkka'"])

    def test_a_quantity_that_is_not_a_number_is_refused(self):
        with self.assertRaises(CountFileError) as caught:
            parse_count(HEADER + "SAMPLE Vodka,abc\n", KNOWN)
        self.assertIn("not a number", caught.exception.problems[0])

    def test_a_negative_quantity_is_refused(self):
        with self.assertRaises(CountFileError):
            parse_count(HEADER + "SAMPLE Vodka,-5\n", KNOWN)

    def test_nan_and_infinity_are_refused(self):
        for bad in ("NaN", "Infinity"):
            with self.assertRaises(CountFileError):
                parse_count(HEADER + f"SAMPLE Vodka,{bad}\n", KNOWN)

    def test_a_blank_quantity_is_refused(self):
        with self.assertRaises(CountFileError):
            parse_count(HEADER + "SAMPLE Vodka,\n", KNOWN)

    def test_every_problem_is_reported_at_once(self):
        with self.assertRaises(CountFileError) as caught:
            parse_count(HEADER + "Nope,1\nSAMPLE Vodka,x\nSAMPLE Lager,5\n", KNOWN)
        self.assertEqual(len(caught.exception.problems), 2)

    def test_a_file_with_no_rows_is_refused(self):
        with self.assertRaises(CountFileError):
            parse_count(HEADER, KNOWN)


if __name__ == "__main__":
    unittest.main()
