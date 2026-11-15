from decimal import Decimal

# The two numbers your app uses, kept in one place.
ML_PER_TOT = Decimal(25)
ML_PER_LITRE = Decimal(1000)


def calculate_usage(sales, recipes, ingredients, voids=None):
    """What should have left the shelves, worked out from sales and recipes.

    sales:       list of (item_name, qty_sold) from the till
    recipes:     {drink: [(ingredient_name, qty), ...]}. The qty is already in
                 stored units: millilitres for spirits, so one tot is 25.
    ingredients: {name: {"sale_type", "display_unit", "cost_per_unit",
                         "category", "super_category"}}
    voids:       {item_name: qty_voided}

    Returns (results, unmapped): one row per ingredient used, and the till
    items that matched no recipe and no ingredient.
    """
    voids = voids or {}

    # Add up the till's rows for each item first, so voids come off only once.
    sold = {}
    for item_name, qty_sold in sales:
        sold[item_name] = sold.get(item_name, Decimal(0)) + Decimal(qty_sold)

    usage = {}
    unmapped = []

    def add(name, qty):
        usage[name] = usage.get(name, Decimal(0)) + qty

    for item_name, qty_sold in sold.items():
        # A voided sale never happened. The net is never below zero.
        net = max(Decimal(0), qty_sold - Decimal(voids.get(item_name, 0)))
        if net == 0:
            continue

        # Rule 1: a recipe adds each of its ingredients, times the number sold.
        if item_name in recipes:
            for ingredient_name, qty in recipes[item_name]:
                add(ingredient_name, Decimal(qty) * net)
            continue

        # Rule 2: otherwise the item is an ingredient sold on its own.
        ingredient = ingredients.get(item_name)
        if ingredient is None:
            unmapped.append(item_name)  # Rule 3: never guess.
        elif ingredient["sale_type"] == "tot":
            add(item_name, net * ML_PER_TOT)
        elif ingredient["sale_type"] == "litre":
            add(item_name, net * ML_PER_LITRE)
        else:
            add(item_name, net)

    results = {}
    for name, stored in usage.items():
        info = ingredients.get(name)
        if info is None:
            results[name] = {"usage_display": stored, "usage_stored": stored,
                             "display_unit": "?", "cost": None,
                             "category": "UNKNOWN", "super_category": "UNKNOWN"}
            continue
        cost = info.get("cost_per_unit")
        results[name] = {
            "usage_display": display_qty(info, stored),
            "usage_stored": stored,
            "display_unit": info["display_unit"],
            "cost": stored * Decimal(cost) if cost is not None else None,
            "category": info["category"],
            "super_category": info["super_category"],
        }
    return results, unmapped


def display_qty(info, stored):
    # Litre items are counted in millilitres inside, and shown in litres.
    if info["sale_type"] == "litre" and info["display_unit"] == "L":
        return stored / ML_PER_LITRE
    return stored
