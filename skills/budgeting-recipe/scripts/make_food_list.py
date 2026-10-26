#!/usr/bin/env python3
"""Regenerates food-list.md, scripts/food-list.json and example.json from the app's food list and starter book.

Run from the repository root whenever core/src/main/resources/recipes/food-database.json changes:
    python3 skills/budgeting-recipe/scripts/make_food_list.py
FoodListSkillTest (core) fails when they are out of date.
"""
import json

FOODS = "core/src/main/resources/recipes/food-database.json"
STARTER = "core/src/main/resources/recipes/starter-book.json"
OUT = "skills/budgeting-recipe/"

foods = json.load(open(FOODS, encoding="utf-8"))["ingredients"]
lines = [
    "# The app's food list", "",
    f"{len(foods)} foods. Use the **key** as `\"food\"`. Quantities are in the food's unit (g or ml); portions are named "
    "weights you can use when converting (\"1 onion\" = its `each`).", "",
    "Nutrition is per 100 g/ml as weighed in recipes: raw meat and veg, dry rice, pasta and pulses, drained tins.", "",
    "| key | name | unit | portions | kcal/100 | also called |", "|---|---|---|---|---|---|",
]
for f in sorted(foods, key=lambda f: f["key"]):
    portions = ", ".join(f"{p['name']} {p['amount']:g}" for p in f["portions"])
    lines.append(f"| {f['key']} | {f['name']} | {f['unit'].lower()} | {portions} | {f['per100']['kcal']:g} | {', '.join(f.get('aliases', []))} |")
open(OUT + "food-list.md", "w", encoding="utf-8").write("\n".join(lines) + "\n")

compact = {
    f["key"]: {
        "name": f["name"], "unit": f["unit"], "packSize": f["pack"]["size"], "pricePence": f["pack"].get("pricePence"),
        "portions": {p["name"]: p["amount"] for p in f["portions"]},
        "per100": {k: f["per100"].get(k) for k in ["kcal", "fat", "saturates", "carbs", "sugars", "fibre", "protein", "salt"]},
        "veg": f.get("veg", "NONE"),
    }
    for f in foods
}
json.dump(compact, open(OUT + "scripts/food-list.json", "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False)

chilli = next(r for r in json.load(open(STARTER, encoding="utf-8"))["recipes"] if r["key"] == "chilli")
used = []
for line in chilli["lines"]:
    if line.get("ingredient") and line["ingredient"] not in used:
        used.append(line["ingredient"])
example = {
    "format": "budgeting-recipes", "version": 2,
    "about": "Example: the starter book's chilli, every ingredient taken from the app's food list.",
    "ingredients": [{"key": key, "food": key} for key in used],
    "recipes": [chilli],
}
open(OUT + "example.json", "w", encoding="utf-8").write(json.dumps(example, indent=1, ensure_ascii=False) + "\n")
print(f"{len(foods)} foods, example with {len(used)} ingredients")
