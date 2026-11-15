import os
import sys
import unittest
from decimal import Decimal as D

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lambda", "variance"))

from usage import calculate_usage  # noqa: E402


def ingredient(sale_type, display_unit, cost, category):
    return {"sale_type": sale_type, "display_unit": display_unit, "cost_per_unit": cost,
            "category": category, "super_category": "Bar"}


# Made-up ingredients. Costs are per stored unit, so per millilitre for spirits.
INGREDIENTS = {
    "SAMPLE Vodka": ingredient("tot", "tot", D("0.45"), "Spirits"),
    "SAMPLE Whisky": ingredient("tot", "tot", D("0.60"), "Spirits"),
    "SAMPLE Tonic Water": ingredient("mixer", "unit", D("0.12"), "Mixers"),
    "SAMPLE Lager": ingredient("unit", "unit", D("14.00"), "Beer"),
    "SAMPLE House Red": ingredient("litre", "L", D("0.08"), "Wine"),
    "SAMPLE Free Gift": ingredient("unit", "unit", None, "Other"),
}

# One vodka tonic is 25 ml of vodka and one tonic. The 25 is written on the card.
RECIPES = {"Vodka tonic": [("SAMPLE Vodka", D(25)), ("SAMPLE Tonic Water", D(1))]}


class UsageTests(unittest.TestCase):
    def run_usage(self, sales, voids=None, recipes=RECIPES):
        return calculate_usage(sales, recipes, INGREDIENTS, voids)

    def test_a_recipe_adds_each_ingredient_times_the_number_sold(self):
        results, unmapped = self.run_usage([("Vodka tonic", 52)])
        self.assertEqual(results["SAMPLE Vodka"]["usage_stored"], D(1300))  # 52 x 25 ml
        self.assertEqual(results["SAMPLE Tonic Water"]["usage_stored"], D(52))
        self.assertEqual(unmapped, [])

    def test_the_cost_is_the_amount_times_the_cost_per_unit(self):
        results, _ = self.run_usage([("Vodka tonic", 52)])
        self.assertEqual(results["SAMPLE Vodka"]["cost"], D("585.00"))  # 1300 x 0.45

    def test_a_tot_sold_on_its_own_counts_25_ml(self):
        results, _ = self.run_usage([("SAMPLE Whisky", 10)])
        self.assertEqual(results["SAMPLE Whisky"]["usage_stored"], D(250))

    def test_a_litre_item_counts_1000_ml_and_shows_in_litres(self):
        results, _ = self.run_usage([("SAMPLE House Red", 3)])
        self.assertEqual(results["SAMPLE House Red"]["usage_stored"], D(3000))
        self.assertEqual(results["SAMPLE House Red"]["usage_display"], D(3))

    def test_anything_else_counts_as_itself(self):
        results, _ = self.run_usage([("SAMPLE Lager", 24)])
        self.assertEqual(results["SAMPLE Lager"]["usage_stored"], D(24))

    def test_voids_are_taken_off_before_counting(self):
        results, _ = self.run_usage([("Vodka tonic", 52)], voids={"Vodka tonic": 2})
        self.assertEqual(results["SAMPLE Vodka"]["usage_stored"], D(1250))  # 50 x 25 ml

    def test_voids_never_push_a_sale_below_zero(self):
        results, _ = self.run_usage([("Vodka tonic", 3)], voids={"Vodka tonic": 5})
        self.assertEqual(results, {})

    def test_an_item_that_matches_nothing_is_listed_and_never_guessed(self):
        results, unmapped = self.run_usage([("Mystery Special", 4)])
        self.assertEqual(results, {})
        self.assertEqual(unmapped, ["Mystery Special"])

    def test_a_missing_cost_stays_empty(self):
        results, _ = self.run_usage([("SAMPLE Free Gift", 2)])
        self.assertIsNone(results["SAMPLE Free Gift"]["cost"])

    def test_a_recipe_naming_an_unknown_ingredient_shows_as_unknown(self):
        recipes = {"Ghost drink": [("SAMPLE Unicorn", D(30))]}
        results, _ = self.run_usage([("Ghost drink", 2)], recipes=recipes)
        self.assertEqual(results["SAMPLE Unicorn"]["category"], "UNKNOWN")
        self.assertIsNone(results["SAMPLE Unicorn"]["cost"])

    def test_two_till_rows_for_one_item_are_added_before_voids(self):
        results, _ = self.run_usage([("Vodka tonic", 30), ("Vodka tonic", 22)], voids={"Vodka tonic": 2})
        self.assertEqual(results["SAMPLE Vodka"]["usage_stored"], D(1250))

    def test_decimals_stay_exact(self):
        results, _ = self.run_usage([("Vodka tonic", D("0.1"))] * 3)
        self.assertEqual(results["SAMPLE Vodka"]["usage_stored"], D("7.5"))  # 0.3 x 25, not 7.500000000000001


if __name__ == "__main__":
    unittest.main()
