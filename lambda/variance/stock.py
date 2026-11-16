from decimal import Decimal


def build_stock(movements, ingredients):
    """Sort the stock events into the four numbers the variance calculator needs.

    movements:   list of (ingredient_name, movement_date, movement_type, qty)
                 movement_type is opening_count, purchase or manual_adjustment.
                 qty is in stored units (millilitres for spirits).
    ingredients: {name: {"cost_per_unit": ...}}

    The week runs from the earlier of the two latest count dates, up to but not
    including the later one. Events on the earlier date belong to this week,
    events on the later date belong to the next week.

    Returns (stock, incomplete). incomplete lists the items with fewer than
    two count dates: they are never guessed.
    """
    by_item = {}
    for name, when, kind, qty in movements:
        by_item.setdefault(name, []).append((when, kind, Decimal(qty)))

    stock = {}
    incomplete = []
    for name, events in by_item.items():
        # Add up every count on the same date, across locations.
        counts = {}
        for when, kind, qty in events:
            if kind == "opening_count":
                counts[when] = counts.get(when, Decimal(0)) + qty

        dates = sorted(counts)
        if len(dates) < 2:
            incomplete.append(name)
            continue
        start, end = dates[-2], dates[-1]

        purchases = Decimal(0)
        adjustments = Decimal(0)
        for when, kind, qty in events:
            if start <= when < end:
                if kind == "purchase":
                    purchases += qty
                elif kind == "manual_adjustment":
                    adjustments += qty

        info = ingredients.get(name, {})
        stock[name] = {
            "opening": counts[start],
            "purchases": purchases,
            "adjustments": adjustments,
            "counted": counts[end],
            "cost_per_unit": info.get("cost_per_unit"),
        }
    return stock, sorted(incomplete)
