from psycopg2.extras import execute_values

from count_parser import CountFileError

REFERENCE = "inhouse_count"

ITEMS_SQL = "SELECT name, id FROM ingredients"

SAME_DATE_SQL = """
SELECT 1 FROM stock_movements
WHERE movement_type = 'opening_count' AND reference = %s AND movement_date = %s
LIMIT 1
"""

INSERT_SQL = """
INSERT INTO stock_movements
    (ingredient_id, movement_date, movement_type, qty, reference, notes)
VALUES %s
"""


def load_ingredient_ids(conn):
    """Every ingredient name in the database, with its id."""
    with conn.cursor() as cur:
        cur.execute(ITEMS_SQL)
        return dict(cur.fetchall())


def save_count(conn, when, counts):
    """Save one weekly count as stock events, all in one transaction.

    when:   the count's date, from the file name
    counts: the list of (item_name, qty) from parse_count
    """
    ids = load_ingredient_ids(conn)
    missing = sorted({name for name, _ in counts if name not in ids})
    if missing:
        raise CountFileError([f"item not found: {name!r}" for name in missing])

    with conn.cursor() as cur:
        # A date that already has a count is never counted twice.
        cur.execute(SAME_DATE_SQL, (REFERENCE, when))
        if cur.fetchone():
            return {"outcome": "refused_duplicate_date", "date": str(when)}

        rows = [(ids[name], when, "opening_count", qty, REFERENCE, "Weekly in-house stock count")
                for name, qty in counts]
        execute_values(cur, INSERT_SQL, rows)

    conn.commit()
    return {"outcome": "imported", "date": str(when), "rows": len(rows)}
