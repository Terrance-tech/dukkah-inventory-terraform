from decimal import Decimal


def calculate_variance(stock, usage):
    """Compare what should be on the shelf with what was counted.

    stock: {name: {"opening", "purchases", "adjustments", "counted", "cost_per_unit"}}
           all quantities in stored units (millilitres for spirits).
           "counted" is None when the item was not counted.
    usage: {name: qty used, in stored units} from calculate_usage.

    Returns {name: {"expected", "counted", "variance", "variance_cost"}}.
    """
    results = {}
    for name, row in stock.items():
        used = Decimal(usage.get(name, 0))
        # Expected = opening + purchases + adjustments - what the sales used.
        expected = (Decimal(row["opening"]) + Decimal(row["purchases"])
                    + Decimal(row["adjustments"]) - used)

        counted = row["counted"]
        if counted is None:
            # Never guess: no count means no variance.
            results[name] = {"expected": expected, "counted": None,
                             "variance": None, "variance_cost": None}
            continue

        counted = Decimal(counted)
        # Negative = stock missing. Positive = more than expected.
        variance = counted - expected
        cost = row.get("cost_per_unit")
        results[name] = {
            "expected": expected,
            "counted": counted,
            "variance": variance,
            "variance_cost": variance * Decimal(cost) if cost is not None else None,
        }
    return results
