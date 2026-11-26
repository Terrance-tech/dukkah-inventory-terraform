import os
import sys
import unittest
from datetime import date
from decimal import Decimal as D

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lambda", "importer"))

try:
    import psycopg2
    from count_store import save_count
    from count_parser import CountFileError
except ImportError:  # no database library on this computer
    psycopg2 = None

DSN = os.environ.get("TEST_DATABASE_URL")
WED1, WED2 = date(2026, 11, 4), date(2026, 11, 11)

SCHEMA_SQL = """
DROP SCHEMA IF EXISTS count_store_test CASCADE;
CREATE SCHEMA count_store_test;
CREATE TABLE ingredients (id SERIAL PRIMARY KEY, name TEXT UNIQUE NOT NULL);
CREATE TABLE stock_movements (
    id SERIAL PRIMARY KEY,
    ingredient_id INTEGER NOT NULL REFERENCES ingredients(id),
    movement_date DATE NOT NULL,
    movement_type TEXT NOT NULL CHECK (movement_type IN ('opening_count','purchase','manual_adjustment')),
    qty NUMERIC(12,4) NOT NULL,
    unit_cost NUMERIC,
    reference TEXT,
    notes TEXT,
    location TEXT
);
INSERT INTO ingredients (name) VALUES ('SAMPLE Vodka'), ('SAMPLE Whisky'), ('SAMPLE Lager');
"""


@unittest.skipUnless(psycopg2 and DSN, "set TEST_DATABASE_URL to run the database tests")
class CountStoreTests(unittest.TestCase):
    def setUp(self):
        # Everything happens in a schema of its own, so nothing real is touched.
        self.conn = psycopg2.connect(DSN, options="-c search_path=count_store_test,public")
        with self.conn.cursor() as cur:
            cur.execute(SCHEMA_SQL)
        self.conn.commit()

    def tearDown(self):
        self.conn.rollback()
        with self.conn.cursor() as cur:
            cur.execute("DROP SCHEMA IF EXISTS count_store_test CASCADE")
        self.conn.commit()
        self.conn.close()

    def rows(self):
        with self.conn.cursor() as cur:
            cur.execute("""SELECT i.name, m.movement_date, m.movement_type, m.qty, m.reference
                           FROM stock_movements m JOIN ingredients i ON i.id = m.ingredient_id
                           ORDER BY m.id""")
            return cur.fetchall()

    def test_every_row_is_saved_as_an_opening_count(self):
        result = save_count(self.conn, WED1, [("SAMPLE Vodka", D(2250)), ("SAMPLE Lager", D(24))])
        self.assertEqual(result, {"outcome": "imported", "date": "2026-11-04", "rows": 2})
        self.assertEqual(self.rows(), [
            ("SAMPLE Vodka", WED1, "opening_count", D(2250), "inhouse_count"),
            ("SAMPLE Lager", WED1, "opening_count", D(24), "inhouse_count"),
        ])

    def test_decimal_quantities_are_stored_exactly(self):
        save_count(self.conn, WED1, [("SAMPLE Vodka", D("2250.5"))])
        self.assertEqual(self.rows()[0][3], D("2250.5"))

    def test_the_same_date_is_never_counted_twice(self):
        save_count(self.conn, WED1, [("SAMPLE Vodka", D(100))])
        result = save_count(self.conn, WED1, [("SAMPLE Vodka", D(999))])
        self.assertEqual(result["outcome"], "refused_duplicate_date")
        self.assertEqual(len(self.rows()), 1)

    def test_a_different_week_is_saved_beside_the_first(self):
        save_count(self.conn, WED1, [("SAMPLE Vodka", D(100))])
        result = save_count(self.conn, WED2, [("SAMPLE Vodka", D(80))])
        self.assertEqual(result["outcome"], "imported")
        self.assertEqual(len(self.rows()), 2)

    def test_a_manual_baseline_on_the_same_date_is_not_a_clash(self):
        with self.conn.cursor() as cur:
            cur.execute("""INSERT INTO stock_movements (ingredient_id, movement_date, movement_type, qty, reference)
                           VALUES (1, %s, 'opening_count', 500, 'manual_baseline')""", (WED1,))
        self.conn.commit()
        result = save_count(self.conn, WED1, [("SAMPLE Vodka", D(100))])
        self.assertEqual(result["outcome"], "imported")

    def test_an_item_missing_from_the_database_saves_nothing(self):
        with self.assertRaises(CountFileError):
            save_count(self.conn, WED1, [("SAMPLE Vodka", D(100)), ("SAMPLE Ghost", D(5))])
        self.assertEqual(self.rows(), [])

    def test_all_or_nothing_when_the_database_fails_halfway(self):
        too_big = D("99999999999")  # does not fit the qty column
        with self.assertRaises(psycopg2.Error):
            save_count(self.conn, WED1, [("SAMPLE Vodka", D(100)), ("SAMPLE Lager", too_big)])
        self.conn.rollback()
        self.assertEqual(self.rows(), [])


if __name__ == "__main__":
    unittest.main()
