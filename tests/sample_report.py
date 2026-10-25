import sys
from decimal import Decimal, ROUND_HALF_UP

CENTS = Decimal("0.01")
VAT = Decimal("1.15")

# Made-up menu. Each department: (number, name, [(item number, name, qty, price incl. VAT)]).
# Several names are longer than 19 characters on purpose, to spill into the Qty column.
MENU = [
    (0, "n/a", [(901, "Open Food", 3, "45.00"), (902, "Open Drink", 2, "30.00")]),
    (1, "Sample Soft Drinks", [
        (101, "Sample Cola", 40, "28.00"),
        (102, "Sample Ginger Ale Large Bottle", 12, "35.00"),
        (103, "Sample Club Soda", 25, "22.00"),
        (104, "Sample Tonic Water Light", 31, "25.00"),
        (105, "Sample Lime Cordial", 9, "18.00"),
    ]),
    (2, "Sample Beers", [
        (201, "Sample Lager 340ml", 60, "38.00"),
        (202, "Sample Craft Pale Ale 440ml", 14, "55.00"),
        (203, "Sample Cider", 22, "42.00"),
    ]),
    (3, "Sample Glass Wines", [
        (301, "House Red Glass", 18, "48.00"),
        (302, "House White   Glass", 11, "48.00"),
        (303, "Sample Sparkling Brut Glass", 7, "65.00"),
    ]),
    (4, "Sample Spirits", [
        (401, "Sample Gin", 52, "40.00"),
        (402, "Sample Vodka", 47, "36.00"),
        (403, "Sample Whisky 12 Year Old", 8, "70.00"),
    ]),
]

HEAD1 = "    ,                    ,               ,       Cost ,           ,             ,            GP,           GP ,,,,"
HEAD2 = "    ,                    ,               ,       per  ,       Sell,        Sell ,        before,        after ,      Total ,     Total ,            ,    % of"
HEAD3 = " No.,Item                ,           Qty ,       Item ,       Excl,        Incl ,     Discounts,    Discounts ,       Cost ,     Sales ,     Profit ,     T/O"
FOOTER = [
    "    ,                    ,               , ,Sa,les , S,ales , % ,of ,,",
    "Prim,ary Department , , Cost, E,xcl , Vat ,Incl Pr,ofit T,/O,,",
    ",,, 0.00, 0,.00 ,0.00 ,0.00 ,0.00 0.0,0% ,,",
]


def money(value):
    return f"{value.quantize(CENTS, ROUND_HALF_UP):.2f}"


def rule(char):
    widths = (4, 20, 15, 12, 11, 13, 14, 14, 12, 11, 12, 9)
    cells = [" " * 4, " " * 20, " " * 8 + char * 7] + [char * w for w in widths[3:]]
    return ",".join(cells)


def title_line(text):
    # The real report is printed in fixed columns and then split at those
    # columns, so commas land inside words and numbers.
    return ",".join([text[:4], text[4:24], text[24:]] + [""] * 9)


def department_line(number, name):
    text = f"Department : {number} {name}"
    return ",".join([text[:4], text[4:24].ljust(20), text[24:39].ljust(15), text[39:]] + [""] * 8)


def figures(qty, sales, incl, share):
    # The nine number columns shared by item rows and totals rows.
    return [
        f"{qty:>14} ", f"{'0.00':>11} ", f"{money(sales):>11}", f"{money(incl):>12} ",
        f"{'0.00%':>14}", f"{'0.00%':>13} ", f"{'0.00':>11} ", f"{money(sales):>11}",
        f"{money(sales):>12}", f"{share:>9} ",
    ]


def item_line(number, name, qty, sales, incl, share):
    first, tail = " " + name[:19].ljust(19), name[19:]
    cells = figures(qty, sales, incl, share)
    if tail:  # a long name continues in the Qty column
        assert len(tail) + len(str(qty)) <= 14, "sample name is too long to fit"
        cells[0] = tail + str(qty).rjust(14 - len(tail)) + " "
    return ",".join([f"{number:>4}", first] + cells)


def totals_line(qty, sales, incl, share):
    return ",".join([" " * 4, " " * 20] + figures(qty, sales, incl, share))


def build_report(grand_qty_extra=0, dept_sales_extra=None):
    """Return a fake POS report as text. The two arguments let a test print a
    wrong total, to prove the parser refuses a report that does not add up."""
    dept_sales_extra = dept_sales_extra or {}
    rows = []  # per department: list of (number, name, qty, sales, incl)
    for number, name, items in MENU:
        entries = []
        for item_no, item_name, qty, price in items:
            incl = Decimal(qty) * Decimal(price)
            entries.append((item_no, item_name, qty, (incl / VAT).quantize(CENTS, ROUND_HALF_UP), incl))
        rows.append((number, name, entries))
    grand_sales = sum(e[3] for _, _, entries in rows for e in entries)
    grand_qty = sum(e[2] for _, _, entries in rows for e in entries)

    def share(sales):
        return f"{(sales / grand_sales * 100).quantize(CENTS, ROUND_HALF_UP)}%"

    out = [
        title_line("Recorded Daily Menu Item Report"),
        title_line("~" * 31),
        title_line("Sample Bistro".ljust(34)),
        title_line("Date : 12/01/2026"),
        title_line("Time : 08:50:56"),
        title_line("Report Dates : 05/01/2026 -> 11/01/2026"),
        title_line("Report DRNs : 1001 -> 1007"),
        "",
        "",
    ]
    for number, name, entries in rows:
        out += [department_line(number, name), HEAD1, HEAD2, HEAD3]
        for item_no, item_name, qty, sales, incl in entries:
            out.append(item_line(item_no, item_name, qty, sales, incl, share(sales)))
        dept_qty = sum(e[2] for e in entries)
        dept_sales = sum(e[3] for e in entries)
        dept_incl = sum(e[4] for e in entries)
        shown_sales = dept_sales + dept_sales_extra.get(number, Decimal(0))
        out += [rule("-"), totals_line(dept_qty, shown_sales, dept_incl, share(dept_sales)), rule("-"), ""]
    out += [
        rule("="),
        totals_line(grand_qty + grand_qty_extra, grand_sales, sum(e[4] for _, _, es in rows for e in es), "100.00%"),
        rule("="),
        "",
    ]
    return "\n".join(out + FOOTER + [""])


def as_file_bytes(text=None):
    """The text as the POS saves it: Windows line endings, and a damaged
    footer with null bytes in it."""
    text = build_report() if text is None else text
    data = text.replace("\n", "\r\n").encode("ascii")
    return data.replace(b"Prim,ary", b"\x00" * 40 + b"Prim,ary")


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "/tmp/fake_pos_report.csv"
    data = as_file_bytes()
    with open(path, "wb") as handle:
        handle.write(data)
    print(f"Wrote {path} ({len(data)} bytes)")
