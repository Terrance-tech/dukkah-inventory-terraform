import os
import sys
import unittest
from decimal import Decimal as D

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lambda", "variance"))

from variance import calculate_variance  # noqa: E402


def row(opening, purchases, adjustments, counted, cost="0.45"):
    return {"opening": D(opening), "purchases": D(purchases), "adjustments": D(adjustments),
            "counted": None if counted is None else D(counted),
            "cost_per_unit": None if cost is None else D(cost)}


class VarianceTests(unittest.TestCase):
    def test_the_worked_example_from_the_book(self):
        stock = {"SAMPLE Vodka": row(3000, 1500, 0, 2250)}
        r = calculate_variance(stock, {"SAMPLE Vodka": D(2100)})["SAMPLE Vodka"]
        self.assertEqual(r["expected"], D(2400))
        self.assertEqual(r["variance"], D(-150))

    def test_missing_stock_has_a_cost(self):
        stock = {"SAMPLE Vodka": row(3000, 1500, 0, 2250)}
        r = calculate_variance(stock, {"SAMPLE Vodka": D(2100)})["SAMPLE Vodka"]
        self.assertEqual(r["variance_cost"], D("-67.50"))  # -150 x 0.45

    def test_more_than_expected_is_positive(self):
        stock = {"SAMPLE Vodka": row(3000, 0, 0, 1000)}
        r = calculate_variance(stock, {"SAMPLE Vodka": D(1900)})["SAMPLE Vodka"]
        self.assertEqual(r["variance"], D(-100))
        r = calculate_variance(stock, {"SAMPLE Vodka": D(2100)})["SAMPLE Vodka"]
        self.assertEqual(r["variance"], D(100))

    def test_adjustments_move_the_expected_amount(self):
        stock = {"SAMPLE Vodka": row(3000, 0, -750, 2250)}  # a bottle broke
        r = calculate_variance(stock, {})["SAMPLE Vodka"]
        self.assertEqual(r["expected"], D(2250))
        self.assertEqual(r["variance"], D(0))

    def test_no_sales_means_no_usage(self):
        stock = {"SAMPLE Vodka": row(3000, 0, 0, 3000)}
        r = calculate_variance(stock, {})["SAMPLE Vodka"]
        self.assertEqual(r["variance"], D(0))

    def test_an_uncounted_item_has_no_variance(self):
        stock = {"SAMPLE Vodka": row(3000, 0, 0, None)}
        r = calculate_variance(stock, {"SAMPLE Vodka": D(500)})["SAMPLE Vodka"]
        self.assertEqual(r["expected"], D(2500))
        self.assertIsNone(r["variance"])
        self.assertIsNone(r["variance_cost"])

    def test_a_missing_cost_stays_empty(self):
        stock = {"SAMPLE Free Gift": row(10, 0, 0, 8, cost=None)}
        r = calculate_variance(stock, {})["SAMPLE Free Gift"]
        self.assertEqual(r["variance"], D(-2))
        self.assertIsNone(r["variance_cost"])

    def test_each_item_is_worked_out_on_its_own(self):
        stock = {"SAMPLE Vodka": row(1000, 0, 0, 900), "SAMPLE Whisky": row(500, 0, 0, 500)}
        r = calculate_variance(stock, {"SAMPLE Vodka": D(100)})
        self.assertEqual(r["SAMPLE Vodka"]["variance"], D(0))
        self.assertEqual(r["SAMPLE Whisky"]["variance"], D(0))


if __name__ == "__main__":
    unittest.main()
