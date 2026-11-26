import csv
import io
from decimal import Decimal, InvalidOperation

EXPECTED_HEADER = ["item_name", "qty_on_hand"]


class CountFileError(ValueError):
    """The count file cannot be trusted. problems lists everything wrong."""

    def __init__(self, problems):
        self.problems = problems
        super().__init__("; ".join(problems))


def parse_count(text, known_items):
    """Read a weekly count file. Nothing is saved here.

    text:        the file's contents
    known_items: the set of item names that exist in the ingredient list

    Returns a list of (item_name, qty). If anything is wrong, raises
    CountFileError with every problem found, so one fix covers them all.
    """
    # Excel can put an invisible mark at the very start of a file.
    text = text.lstrip("\ufeff")
    rows = list(csv.reader(io.StringIO(text)))

    if not rows or [c.strip() for c in rows[0]] != EXPECTED_HEADER:
        raise CountFileError(["The first line must be exactly: " + ",".join(EXPECTED_HEADER)])

    problems = []
    counts = []
    for line_number, row in enumerate(rows[1:], start=2):
        if not any(cell.strip() for cell in row):
            continue  # a blank line
        if len(row) != 2:
            problems.append(f"Line {line_number}: expected 2 columns, found {len(row)}")
            continue

        name, raw_qty = row[0], row[1].strip()
        if name not in known_items:
            problems.append(f"Line {line_number}: item not found: {name!r}")
            continue
        try:
            qty = Decimal(raw_qty)
        except InvalidOperation:
            problems.append(f"Line {line_number}: quantity is not a number: {raw_qty!r}")
            continue
        if not qty.is_finite() or qty < 0:
            problems.append(f"Line {line_number}: quantity must be zero or more: {raw_qty!r}")
            continue
        counts.append((name, qty))

    if not problems and not counts:
        problems.append("The file has no count rows")
    if problems:
        raise CountFileError(problems)
    return counts
