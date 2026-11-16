import os
import sys
import unittest
from datetime import date
from decimal import Decimal as D

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lambda", "variance"))

from stock import build_stock  # noqa: E402

V = "SAMPLE Vodka"
INGREDIENTS = {V: {"cost_per_unit": D("0.45")}}
WED1, THU, WED2, WED3 = date(2026, 11, 4), date(2026, 11, 5), date(2026, 11, 11), date(2026, 11, 18)


class StockTests(unittest.TestCase):
    def build(self, movements):
        return build_stock(movements, INGREDIENTS)

    def test_the_two_latest_counts_give_opening_and_counted(self):
        stock, _ = self.build([(V, WED1, "opening_count", 3000), (V, WED2, "opening_count", 2250)])
        self.assertEqual(stock[V]["opening"], D(3000))
        self.assertEqual(stock[V]["counted"], D(2250))

    def test_only_the_two_latest_counts_are_used(self):
        old = date(2026, 10, 28)
        stock, _ = self.build([(V, old, "opening_count", 9999), (V, WED1, "opening_count", 3000),
                               (V, WED2, "opening_count", 2250)])
        self.assertEqual(stock[V]["opening"], D(3000))

    def test_a_delivery_inside_the_week_counts(self):
        stock, _ = self.build([(V, WED1, "opening_count", 3000), (V, THU, "purchase", 1500),
                               (V, WED2, "opening_count", 2250)])
        self.assertEqual(stock[V]["purchases"], D(1500))

    def test_a_delivery_on_the_first_count_date_belongs_to_this_week(self):
        stock, _ = self.build([(V, WED1, "opening_count", 3000), (V, WED1, "purchase", 750),
                               (V, WED2, "opening_count", 2250)])
        self.assertEqual(stock[V]["purchases"], D(750))

    def test_a_delivery_on_the_second_count_date_waits_for_next_week(self):
        stock, _ = self.build([(V, WED1, "opening_count", 3000), (V, WED2, "purchase", 750),
                               (V, WED2, "opening_count", 2250)])
        self.assertEqual(stock[V]["purchases"], D(0))

    def test_adjustments_keep_their_sign(self):
        stock, _ = self.build([(V, WED1, "opening_count", 3000), (V, THU, "manual_adjustment", -750),
                               (V, WED2, "opening_count", 2250)])
        self.assertEqual(stock[V]["adjustments"], D(-750))

    def test_counts_on_one_date_are_added_across_locations(self):
        stock, _ = self.build([(V, WED1, "opening_count", 2000), (V, WED1, "opening_count", 1000),
                               (V, WED2, "opening_count", 1500), (V, WED2, "opening_count", 750)])
        self.assertEqual(stock[V]["opening"], D(3000))
        self.assertEqual(stock[V]["counted"], D(2250))

    def test_an_item_with_one_count_is_listed_and_never_guessed(self):
        stock, incomplete = self.build([(V, WED1, "opening_count", 3000)])
        self.assertEqual(stock, {})
        self.assertEqual(incomplete, [V])

    def test_the_cost_comes_from_the_ingredient(self):
        stock, _ = self.build([(V, WED1, "opening_count", 3000), (V, WED2, "opening_count", 2250)])
        self.assertEqual(stock[V]["cost_per_unit"], D("0.45"))

    def test_the_result_feeds_the_variance_calculator(self):
        from variance import calculate_variance
        stock, _ = self.build([(V, WED1, "opening_count", 3000), (V, THU, "purchase", 1500),
                               (V, WED2, "opening_count", 2250)])
        result = calculate_variance(stock, {V: D(2100)})
        self.assertEqual(result[V]["variance"], D(-150))


if __name__ == "__main__":
    unittest.main()
