import os
import sys
import unittest
from datetime import date
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "lambda", "importer"))

from report_parser import ReportError, parse_report  # noqa: E402
from sample_report import as_file_bytes, build_report  # noqa: E402


class ParseReportTests(unittest.TestCase):
    def setUp(self):
        self.report = parse_report(build_report())
        self.names = {item["name"] for item in self.report["items"]}

    def test_reads_the_period_and_the_drn_range(self):
        self.assertEqual(self.report["period_start"], date(2026, 1, 5))
        self.assertEqual(self.report["period_end"], date(2026, 1, 11))
        self.assertEqual((self.report["drn_first"], self.report["drn_last"]), (1001, 1007))

    def test_reads_every_item_and_department(self):
        self.assertEqual(len(self.report["items"]), 16)
        self.assertEqual(self.report["department_count"], 5)

    def test_stitches_long_names_back_together(self):
        self.assertIn("Sample Ginger Ale Large Bottle", self.names)
        self.assertIn("Sample Craft Pale Ale 440ml", self.names)

    def test_keeps_a_space_that_falls_on_the_column_edge(self):
        self.assertIn("Sample Tonic Water Light", self.names)

    def test_collapses_extra_spaces_in_names(self):
        self.assertIn("House White Glass", self.names)

    def test_reads_the_quantity_and_sales_of_an_item(self):
        gin = next(i for i in self.report["items"] if i["item_no"] == 401)
        self.assertEqual(gin["qty"], Decimal("52"))
        self.assertEqual(gin["department"], "Sample Spirits")

    def test_copes_with_windows_line_endings_and_a_damaged_footer(self):
        self.assertEqual(parse_report(as_file_bytes())["items"], self.report["items"])

    def test_refuses_when_the_grand_total_is_wrong(self):
        with self.assertRaisesRegex(ReportError, "grand total"):
            parse_report(build_report(grand_qty_extra=1))

    def test_refuses_when_a_department_total_is_wrong(self):
        with self.assertRaisesRegex(ReportError, "Department 3"):
            parse_report(build_report(dept_sales_extra={3: Decimal("0.01")}))

    def test_refuses_a_file_that_is_cut_off_before_the_grand_total(self):
        text = build_report()
        with self.assertRaisesRegex(ReportError, "grand total"):
            parse_report(text[: text.index("=======")])

    def test_refuses_a_file_with_no_report_dates(self):
        with self.assertRaisesRegex(ReportError, "report dates"):
            parse_report(build_report().replace("rt Dates", "rt Datez"))

    def test_refuses_a_repeated_item_number(self):
        text = build_report()
        line = next(l for l in text.splitlines() if l.startswith(" 101,"))
        with self.assertRaisesRegex(ReportError, "more than once"):
            parse_report(text.replace(line, line + "\n" + line, 1))


if __name__ == "__main__":
    unittest.main()
