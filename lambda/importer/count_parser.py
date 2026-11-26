import csv
import io
import re
from datetime import date
from decimal import Decimal, InvalidOperation

EXPECTED_HEADER = ["item_name", "qty_on_hand"]
FILENAME_PATTERN = re.compile(r"^(\d{4}-\d{2}-\d{2})_inhouse_count\.csv$")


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


def count_date_from_filename(key, today=None):
    """The date of a count, taken from its file name.

    The name must be exactly YYYY-MM-DD_inhouse_count.csv, the date must be a
    real day, and with today given, it must not be in the future. A folder
    prefix in front of the name (an S3 key) is ignored.
    """
    filename = key.rsplit("/", 1)[-1]
    match = FILENAME_PATTERN.match(filename)
    if not match:
        raise CountFileError([f"The file name must look like 2026-11-18_inhouse_count.csv, not {filename!r}"])
    try:
        when = date.fromisoformat(match.group(1))
    except ValueError:
        raise CountFileError([f"The date in the file name is not a real day: {match.group(1)}"])
    if today is not None and when > today:
        raise CountFileError([f"The date in the file name is in the future: {when}"])
    return when


# Anything in quotes is an item name or a typed value.
QUOTED = re.compile(r"""'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*\"""")


def hide_values(problems):
    """The problems with every quoted item name or value hidden, for the logs.

    The line numbers and the kind of problem stay, so the file can be fixed.
    """
    return [QUOTED.sub("'...'", problem) for problem in problems]
