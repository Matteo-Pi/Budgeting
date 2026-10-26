#!/usr/bin/env python3
"""Checks a Budgeting recipe book (format "budgeting-recipes", version 2) before it is given to the user.

Usage:  python3 check_bundle.py recipe.json      (or pipe the JSON, or a whole reply with a ```json block, on stdin)

It reports PROBLEMS (the app would refuse the file) and WARNINGS (it would import, but something looks wrong),
then the numbers per portion worked out the way the app does, so they can be sanity-checked. Exit code 1 when
there are problems.
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FOODS = json.load(open(os.path.join(HERE, "food-list.json"), encoding="utf-8"))

UNITS = {"G", "ML"}
SHELVES = {"FRUIT_VEG", "MEAT", "DAIRY", "FROZEN", "CUPBOARD", "OILS", "HERBS_SPICES", "OTHER"}
VEG = {"NONE", "VEG", "PULSE"}
SOURCES = {"LABEL", "BARCODE", "TYPED", "ESTIMATE"}
GROUPS = {"CHICKEN", "TURKEY", "BEEF", "PORK", "LAMB", "FISH", "SEAFOOD", "EGGS", "BEANS_LENTILS", "MEAT_FREE",
          "RICE", "PASTA", "NOODLES", "POTATOES", "BREAD", "GRAINS", "NONE"}
RECIPE_SOURCES = {"MINE", "CLAUDE", "IMPORTED"}
LABEL = ["kcal", "fat", "saturates", "carbs", "sugars", "fibre", "protein", "salt"]
MICROS = ["vitaminA", "vitaminC", "vitaminD", "vitaminE", "vitaminB6", "vitaminB12", "folate", "calcium", "iron",
          "potassium", "magnesium", "zinc"]
LEADING = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*(g|kg|ml|l)\b", re.I)
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def extract(text):
    block = re.search(r"```(?:json|JSON)?\s*\n([\s\S]*?)```", text)
    if block and block.group(1).strip().startswith("{"):
        return block.group(1)
    start, end = text.find("{"), text.rfind("}")
    return text[start:end + 1] if 0 <= start < end else text


def main():
    raw = open(sys.argv[1], encoding="utf-8").read() if len(sys.argv) > 1 else sys.stdin.read()
    problems, warnings = [], []
    try:
        book = json.loads(extract(raw))
    except json.JSONDecodeError as e:
        print(f"PROBLEM: not valid JSON: {e}")
        return 1

    if book.get("format") != "budgeting-recipes":
        problems.append('"format" must be "budgeting-recipes"')
    if book.get("version") not in (1, 2):
        problems.append('"version" must be 2')

    ingredients = {}
    for i, ing in enumerate(book.get("ingredients", [])):
        key = ing.get("key")
        label = f'ingredient "{key or i}"'
        if not key:
            problems.append(f"ingredient {i} has no key")
            continue
        if key in ingredients:
            problems.append(f"{label} appears twice")
        food = ing.get("food")
        if food is not None:
            if food not in FOODS:
                problems.append(f'{label}: "{food}" is not a key of the food list (see food-list.md)')
                continue
            f = FOODS[food]
            portions = dict(f["portions"])
            portions.update({p["name"]: p["amount"] for p in ing.get("portions", [])})
            ingredients[key] = {"name": f["name"], "unit": f["unit"], "packSize": f["packSize"], "pricePence": f["pricePence"],
                                "per100": f["per100"], "portions": portions, "veg": f["veg"], "listed": True}
            extra = set(ing) - {"key", "food", "portions", "note"}
            if extra:
                warnings.append(f"{label} names a food, so these fields are ignored: {', '.join(sorted(extra))}")
            continue
        if not str(ing.get("name", "")).strip():
            problems.append(f'{label} has no name (or give "food")')
        if ing.get("unit") not in UNITS:
            problems.append(f'{label}: "unit" must be "G" or "ML"')
        pack = ing.get("pack") or {}
        if not isinstance(pack.get("size"), (int, float)) or pack.get("size", 0) <= 0:
            problems.append(f'{label}: "pack.size" must be a number above 0 (in its unit)')
        if pack.get("pricePence") is not None and (not isinstance(pack["pricePence"], int) or pack["pricePence"] < 0):
            problems.append(f'{label}: "pack.pricePence" must be whole pence')
        if pack.get("priceDate") and not DATE.match(pack["priceDate"]):
            problems.append(f'{label}: "pack.priceDate" must look like 2026-10-26')
        if pack.get("pricePence") is None:
            warnings.append(f"{label} has no price: the recipe's cost will say 'at least'")
        if ing.get("shelf", "OTHER") not in SHELVES:
            problems.append(f'{label}: unknown shelf "{ing.get("shelf")}"')
        if ing.get("veg", "NONE") not in VEG:
            problems.append(f'{label}: "veg" must be NONE, VEG or PULSE')
        if ing.get("nutritionSource", "TYPED") not in SOURCES:
            problems.append(f'{label}: unknown nutritionSource')
        if ing.get("group") is not None and ing["group"] not in GROUPS:
            problems.append(f'{label}: unknown group "{ing["group"]}"')
        per100 = ing.get("per100", {})
        missing = [k for k in LABEL if per100.get(k) is None]
        if missing:
            warnings.append(f"{label} has no {', '.join(missing)}: its numbers will say 'at least'")
        if per100.get("addedSugars") is None:
            warnings.append(f"{label} has no addedSugars (0 unless sugar, honey or syrup was put in it)")
        absent = [k for k in MICROS if per100.get(k) is None]
        if absent and len(absent) < len(MICROS):
            warnings.append(f"{label} is missing some vitamins: {', '.join(absent)}")
        elif absent:
            warnings.append(f"{label} has no vitamins or minerals")
        for k in LABEL + ["addedSugars"] + MICROS:
            v = per100.get(k)
            if v is not None and (not isinstance(v, (int, float)) or v < 0):
                problems.append(f"{label}: per100.{k} must be a number of 0 or more")
        if all(isinstance(per100.get(k), (int, float)) for k in ["kcal", "fat", "carbs", "protein"]):
            est = 9 * per100["fat"] + 4 * per100["carbs"] + 4 * per100["protein"] + 2 * (per100.get("fibre") or 0)
            if per100["kcal"] > 20 and abs(est - per100["kcal"]) > 0.25 * per100["kcal"] + 15:
                warnings.append(f"{label}: {per100['kcal']} kcal doesn't fit its macros (about {est:.0f}); check the values")
        if isinstance(per100.get("sugars"), (int, float)) and isinstance(per100.get("carbs"), (int, float)) and per100["sugars"] > per100["carbs"] + 0.1:
            problems.append(f"{label}: sugars are more than carbs")
        if isinstance(per100.get("saturates"), (int, float)) and isinstance(per100.get("fat"), (int, float)) and per100["saturates"] > per100["fat"] + 0.1:
            problems.append(f"{label}: saturates are more than fat")
        for p in ing.get("portions", []):
            if not p.get("name") or not isinstance(p.get("amount"), (int, float)) or p["amount"] <= 0:
                problems.append(f"{label} has a portion without a name or amount")
        ingredients[key] = {"name": ing.get("name"), "unit": ing.get("unit"), "packSize": pack.get("size") or 1,
                            "pricePence": pack.get("pricePence"), "per100": per100,
                            "portions": {p.get("name"): p.get("amount") for p in ing.get("portions", [])},
                            "veg": ing.get("veg", "NONE"), "listed": False}

    used = set()
    for r in book.get("recipes", []):
        title = r.get("title") or r.get("key")
        label = f'recipe "{title}"'
        for field in ("key", "title"):
            if not str(r.get(field, "")).strip():
                problems.append(f'{label} has no "{field}"')
        serves = r.get("serves")
        if not isinstance(serves, int) or serves < 1:
            problems.append(f'{label}: "serves" must be a whole number of 1 or more')
            serves = 1
        if r.get("source", "IMPORTED") not in RECIPE_SOURCES:
            problems.append(f'{label}: "source" must be MINE, CLAUDE or IMPORTED')
        if r.get("added") and not DATE.match(r["added"]):
            problems.append(f'{label}: "added" must look like 2026-10-26')
        if not r.get("steps"):
            warnings.append(f"{label} has no method steps")
        for s in r.get("steps", []):
            if not str(s.get("body", "")).strip():
                problems.append(f"{label} has a step with no body")
        kcal = protein = salt = pence = veg = pulses = 0.0
        unpriced = set()
        for n, line in enumerate(r.get("lines", []), 1):
            where = f'{label}, line {n} ("{line.get("text", "")}")'
            if not str(line.get("text", "")).strip():
                problems.append(f"{label}, line {n} has no text")
            key = line.get("ingredient")
            q = line.get("quantity")
            if key is None:
                if q is not None:
                    warnings.append(f"{where} has a quantity but no ingredient: it isn't counted")
                continue
            if key not in ingredients:
                problems.append(f'{where} points at "{key}", which isn\'t in "ingredients"')
                continue
            if not isinstance(q, (int, float)) or q <= 0:
                problems.append(f'{where}: "quantity" must be the amount in {ingredients[key]["unit"] or "g"} (a number above 0)')
                continue
            used.add(key)
            ing = ingredients[key]
            m = LEADING.match(line.get("text", ""))
            if m:
                amount = float(m.group(1)) * (1000 if m.group(2).lower() in ("kg", "l") else 1)
                if abs(amount - q) > max(1.0, 0.02 * amount) and " × " not in line.get("text", "") and " x " not in line.get("text", ""):
                    warnings.append(f"{where}: the text says {amount:g} but the quantity is {q:g}")
            # Optional lines count, as the app counts them by default ("Count optional extras").
            p100 = ing["per100"]
            kcal += q / 100 * (p100.get("kcal") or 0)
            protein += q / 100 * (p100.get("protein") or 0)
            salt += q / 100 * (p100.get("salt") or 0)
            if ing["veg"] == "VEG":
                veg += q
            elif ing["veg"] == "PULSE":
                pulses += q
            if ing["pricePence"] is not None and ing["packSize"]:
                pence += q * ing["pricePence"] / ing["packSize"]
            else:
                unpriced.add(ing["name"])
        per = serves
        vegp = veg / per / 80 + min(1, pulses / per / 80)
        print(f"{title} (serves {serves}), per portion: {kcal / per:.0f} kcal, {protein / per:.1f} g protein, "
              f"{salt / per:.2f} g salt, {vegp:.1f} of 5 a day, cost £{math.floor(pence / per + 0.5) / 100:.2f}"
              + (f" (no price for {', '.join(sorted(unpriced))})" if unpriced else ""))
        if not 100 <= kcal / per <= 1800:
            warnings.append(f"{label}: {kcal / per:.0f} kcal a portion looks wrong; check the quantities and serves")
        if salt / per > 3:
            warnings.append(f"{label}: {salt / per:.1f} g salt a portion is a lot; check the salt and stock quantities")

    for key in set(ingredients) - used:
        warnings.append(f'ingredient "{key}" isn\'t used by any counted line')
    for w in warnings:
        print("WARNING:", w)
    for p in problems:
        print("PROBLEM:", p)
    listed = sum(1 for i in ingredients.values() if i["listed"])
    print(f"{len(book.get('recipes', []))} recipe(s), {len(ingredients)} ingredients ({listed} from the food list). "
          + ("OK to give to the user." if not problems else f"{len(problems)} problem(s): fix them first."))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
