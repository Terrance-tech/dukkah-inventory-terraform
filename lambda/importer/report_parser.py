import re
from datetime import date
from decimal import Decimal, InvalidOperation


class ReportError(Exception):
    """The file is not a POS report we can trust, so nothing should be stored."""


NUMBER = re.compile(r"\s*-?\d+(?:\.\d+)?\s*")
QTY_WITH_TAIL = re.compile(r"(.*?)(-?\d+(?:\.\d+)?)\s*")
DATES = re.compile(r"Report Dates\s*:\s*(\d{2})/(\d{2})/(\d{4})\s*->\s*(\d{2})/(\d{2})/(\d{4})")
DRNS = re.compile(r"Report DRNs\s*:\s*(\d+)\s*->\s*(\d+)")
DEPARTMENT = re.compile(r"\s*Department\s*:\s*(\d+)\s*(.*)")


def to_decimal(text, line_no):
    try:
        return Decimal(text.strip())
    except InvalidOperation:
        raise ReportError(f"Line {line_no}: cannot read the number {text.strip()!r}")


def read_item(fields, line_no):
    # The Item column is 20 characters wide. A longer name spills into the
    # Qty column, so Qty can hold the end of the name followed by the number.
    match = QTY_WITH_TAIL.fullmatch(fields[2])
    if not match:
        raise ReportError(f"Line {line_no}: cannot read the quantity")
    name_end, qty = match.groups()
    name = re.sub(r"\s+", " ", fields[1] + name_end).strip()
    return {
        "item_no": int(fields[0]),
        "name": name,
        "qty": to_decimal(qty, line_no),
        "total_sales": to_decimal(fields[9], line_no),
    }


def parse_report(raw):
    text = raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else raw
    text = text.replace("\x00", "")

    # The title lines have stray commas inside words and numbers, so look for
    # the dates and the DRN range in a copy of the text with commas removed.
    flat = text.replace(",", "")
    dates, drns = DATES.search(flat), DRNS.search(flat)
    if not dates or not drns:
        raise ReportError("Cannot find the report dates or the DRN range")
    d1, m1, y1, d2, m2, y2 = (int(x) for x in dates.groups())
    try:
        period_start, period_end = date(y1, m1, d1), date(y2, m2, d2)
    except ValueError:
        raise ReportError("The report dates are not real dates")
    if period_start > period_end:
        raise ReportError("The report starts after it ends")

    items, departments, grand = [], [], None
    current, after_divider = None, False

    for line_no, line in enumerate(text.splitlines(), 1):
        if "=======" in line:
            after_divider = True
            continue

        found = DEPARTMENT.match(line.replace(",", ""))
        if found:
            current = {
                "number": int(found.group(1)),
                "name": re.sub(r"\s+", " ", found.group(2)).strip(),
                "qty": Decimal(0),
                "sales": Decimal(0),
                "expected": None,
            }
            departments.append(current)
            continue

        fields = line.split(",")
        if len(fields) != 12:
            continue

        if fields[0].strip().isdigit():
            if current is None:
                raise ReportError(f"Line {line_no}: an item appears before any department")
            item = read_item(fields, line_no)
            item["department_no"] = current["number"]
            item["department"] = current["name"]
            items.append(item)
            current["qty"] += item["qty"]
            current["sales"] += item["total_sales"]
        elif not fields[0].strip() and not fields[1].strip() and NUMBER.fullmatch(fields[2]):
            totals = (to_decimal(fields[2], line_no), to_decimal(fields[9], line_no))
            if after_divider:
                grand = totals
                break
            if current is not None:
                current["expected"] = totals

    if not items:
        raise ReportError("No item rows found")
    if grand is None:
        raise ReportError("Cannot find the grand total, so the file may be cut short")

    # Trust check 1: item numbers must be unique, because they are the key.
    numbers = [i["item_no"] for i in items]
    if len(numbers) != len(set(numbers)):
        raise ReportError("An item number appears more than once")

    # Trust check 2: every department's items must add up to its own totals line.
    for d in departments:
        if d["expected"] is not None and (d["qty"], d["sales"]) != d["expected"]:
            raise ReportError(f"Department {d['number']} does not add up to its totals line")

    # Trust check 3: all items together must add up to the grand total.
    if (sum(i["qty"] for i in items), sum(i["total_sales"] for i in items)) != grand:
        raise ReportError("The items do not add up to the grand total")

    return {
        "period_start": period_start,
        "period_end": period_end,
        "drn_first": int(drns.group(1)),
        "drn_last": int(drns.group(2)),
        "items": items,
        "department_count": len(departments),
        "grand_qty": grand[0],
        "grand_sales": grand[1],
    }
