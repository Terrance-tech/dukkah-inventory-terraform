import os
import sys
import unittest
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lambda", "importer"))

from count_parser import CountFileError, count_date_from_filename  # noqa: E402

TODAY = date(2026, 11, 26)


class CountFilenameTests(unittest.TestCase):
    def test_a_good_name_gives_its_date(self):
        self.assertEqual(count_date_from_filename("2026-11-18_inhouse_count.csv"), date(2026, 11, 18))

    def test_a_folder_in_front_of_the_name_is_ignored(self):
        key = "counts/2026-11-18_inhouse_count.csv"
        self.assertEqual(count_date_from_filename(key), date(2026, 11, 18))

    def test_a_name_in_the_wrong_pattern_is_refused(self):
        for bad in ("count.csv", "18-11-2026_inhouse_count.csv", "2026-11-18_inhouse_count (1).csv",
                    "2026-11-18_inhouse_count.xlsx", "x2026-11-18_inhouse_count.csv"):
            with self.assertRaises(CountFileError, msg=bad):
                count_date_from_filename(bad)

    def test_a_date_that_is_not_a_real_day_is_refused(self):
        with self.assertRaises(CountFileError):
            count_date_from_filename("2026-02-30_inhouse_count.csv")

    def test_a_date_in_the_future_is_refused(self):
        with self.assertRaises(CountFileError):
            count_date_from_filename("2026-12-02_inhouse_count.csv", today=TODAY)

    def test_today_itself_is_allowed(self):
        self.assertEqual(count_date_from_filename("2026-11-26_inhouse_count.csv", today=TODAY), TODAY)


if __name__ == "__main__":
    unittest.main()
