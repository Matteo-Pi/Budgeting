---
name: budgeting-recipe
description: Turns any recipe (pasted text, a web link, a photo of a cookbook page, or just an idea) into the exact JSON recipe book that the user's Budgeting app imports in one paste, with every quantity in grams or millilitres, ingredients taken from the app's built-in food list where possible, UK prices and full nutrition for anything else, and a method written with cues. Use whenever the user asks for a recipe "for the app", "in Budgeting format", "for my budgeting app", or invokes /budgeting-recipe.
---

# Budgeting recipe format

The user's Android app (Budgeting, Food section) imports a **recipe book**: one JSON object that it reads
without asking anything. Pasted into *Add recipe*, or shared into the app, it is added straight away and opens.
Your job is to produce that JSON, correct and complete, so the app's cost, nutrition, 5-a-day, shopping list,
timers and diary numbers are all right.

Files in this skill:
- `food-list.md`: the app's 547 foods with their **keys**, units, portions and kcal. Search it for every ingredient.
- `example.json`: a complete, correct book (the app's own chilli). Copy its style.
- `scripts/check_bundle.py`: checks a book and prints each recipe's numbers per portion. Run it before replying.

## Steps

1. **Get the recipe.** Read what the user gave (text, link, photo). Keep its quantities and servings; don't
   "improve" it unless asked. If something is ambiguous (a "can" of what size?), pick the usual UK size and say so
   in the reply in one line.
2. **Match ingredients to the food list.** For each ingredient, look in `food-list.md` (names and "also called").
   Use a food when it is the same thing in the same form: fresh vs tinned, dried vs cooked, drained, minced. Then
   the ingredient is just `{"key": "rice", "food": "rice"}`, and the app fills in its pack, Tesco price, nutrition,
   vitamins and portions. Prefer this whenever it fits. It is more accurate than estimating.
3. **Write out the rest in full** (see *An ingredient of your own*). Look up a current UK supermarket price
   (Tesco online, not Clubcard) if you can browse; otherwise leave `pricePence` out rather than guess. Nutrition is
   per 100 g (or 100 ml) **as weighed in the recipe** (raw meat and veg, dry pasta and rice, drained tins), with
   `nutritionSource` `"LABEL"` when it comes from a product's label and `"ESTIMATE"` for typical values.
4. **Convert every quantity** to the ingredient's unit: grams for `G`, millilitres for `ML`. Use the food's
   portions from `food-list.md` first ("2 onions" with `each 150` is 300). Otherwise: 1 tsp = 5 ml, 1 tbsp = 15 ml,
   1 cup = 240 ml; spices about 2–3 g per tsp; flour 8 g per tbsp; oil 14 g per tbsp (oil is `ML`: 15); a garlic
   clove 5 g; a medium onion 150 g, a carrot 80 g, a pepper 150 g deseeded, a lemon's juice 40 ml; an egg 50 g
   without its shell; a 400 g tin of beans is 240 g drained. Say "about" in the line text when you estimate.
5. **Write the lines** as a person reads them, with the amount the recipe gives: `"2 onions, diced"`,
   `"1 tbsp olive oil"`, `"2 × 400 g tins chopped tomatoes"`. `quantity` is that amount in the base unit (300, 15,
   800). Use `group` for headings such as `"Main"`, `"Sauce"`, `"To serve"`. Garnishes and "to taste" items are
   `"optional": true`; water and other uncounted lines have no `ingredient` and no `quantity`.
6. **Write the method** as `steps`: one step per action, each with a short `title`, a `time` the app turns into a
   timer (`"~10 min"`, `"8–10 min"`, `"30–45 sec"`, or null), and a `body`. In the body, put how to tell it's done in
   its own paragraph starting `Ready when:`, and a fix in one starting `If <something goes wrong>:`. Separate
   paragraphs with a blank line (`\n\n`). No step numbers. Put general advice in `tips`, kit in `equipment`, and
   fridge/freezer advice in `storage`.
7. **Fill in the rest**: `serves`, `prepMins`, `cookMins`, `timeNote`, a one-line `tagline`, a `style` such as
   `"Hob · one pot · freezes well"`, `tags` (protein, carb, method, "batch", "veggie"…), `servedWith`, and `source`
   (`"IMPORTED"` for someone else's recipe, `"CLAUDE"` for one you wrote) with `added` set to today's date. When
   the carb is part of the recipe's lines, say so in `servedWith` ("Served with rice (included in the numbers).")
   so the diary doesn't suggest it again as a side.
8. **Check it.** Save the JSON to a file and run `python3 scripts/check_bundle.py book.json`. Fix every PROBLEM.
   Read the WARNINGS and the per-portion line: if kcal, salt or cost look wrong for the dish, recheck quantities and
   `serves`. If you can't run code, go through the checklist below by hand.
9. **Reply** with one or two lines (the recipe, its kcal and cost per portion, any assumption you made), then the
   whole book in a single ```json code block, then: *Copy this and paste it into Food → Recipes → Add recipe.*
   Nothing else after the code block. Several recipes can go in one book.

## The book

```json
{
  "format": "budgeting-recipes",
  "version": 2,
  "about": "Optional: where these came from.",
  "ingredients": [ ... ],
  "recipes": [ ... ]
}
```

`format` and `version` are exactly as shown. Keys are your own short ids (`"rice"`, `"paneer"`), unique in the book.

### A food from the food list

```json
{"key": "onion", "food": "onion"}
{"key": "onion", "food": "onion", "portions": [{"name": "large", "amount": 225}], "note": "Red onions are fine."}
```

Only `key`, `food`, and optionally extra `portions` and a `note`. Everything else comes from the app.

### An ingredient of your own

```json
{
  "key": "paneer",
  "name": "Paneer",
  "unit": "G",
  "shelf": "DAIRY",
  "pack": {"label": "226 g block", "size": 226, "pricePence": 275, "priceDate": "2026-10-26", "store": "Tesco"},
  "product": "Tesco Paneer 226g",
  "url": "https://www.tesco.com/groceries/en-GB/products/...",
  "per100": {
    "kcal": 321, "fat": 25, "saturates": 16, "carbs": 3.6, "sugars": 3.6, "fibre": 0, "protein": 21, "salt": 0.08,
    "addedSugars": 0,
    "vitaminA": 230, "vitaminC": 0, "vitaminD": 0.2, "vitaminE": 0.5, "vitaminB6": 0.06, "vitaminB12": 0.8,
    "folate": 10, "calcium": 480, "iron": 0.2, "potassium": 100, "magnesium": 25, "zinc": 2.8
  },
  "nutritionSource": "ESTIMATE",
  "veg": "NONE",
  "group": "MEAT_FREE",
  "portions": [{"name": "cube", "amount": 10}],
  "note": "Typical values for paneer."
}
```

- `unit`: `"G"` or `"ML"` (liquids such as oils, sauces and milk are ML). Every quantity and `pack.size` is in it.
- `shelf`: `FRUIT_VEG`, `MEAT`, `DAIRY`, `FROZEN`, `CUPBOARD`, `OILS`, `HERBS_SPICES` or `OTHER` (shopping list order).
- `pack`: what one pack holds (`size`, in the unit), its `label`, and its price in **whole pence** with the date found.
  Loose produce: price the usual amount (one pepper, a 1 kg bag).
- `per100`: kcal and grams for the eight label values; `addedSugars` is the sugar, honey or syrup put into the food
  (0 for most single foods). Vitamins and minerals use these units: vitaminA, vitaminD, vitaminB12 and folate in
  **µg**; vitaminC, vitaminE, vitaminB6, calcium, iron, potassium, magnesium and zinc in **mg**. Leave out a value
  you really don't know (the app then says "at least"); never write a guess as a label value.
- `veg`: `VEG` for vegetables and fruit (counts towards 5 a day), `PULSE` for beans and lentils, else `NONE`.
- `group` (optional): what the recipe filters count it as: `CHICKEN`, `TURKEY`, `BEEF`, `PORK`, `LAMB`, `FISH`,
  `SEAFOOD`, `EGGS`, `BEANS_LENTILS`, `MEAT_FREE`, `RICE`, `PASTA`, `NOODLES`, `POTATOES`, `BREAD`, `GRAINS`, or
  `NONE` for neither. Leave it out to let the app guess from the name.
- `portions`: named weights in the unit, such as `each`, `slice`, `clove`, `tin`, `fillet`. They let the user log
  "2 slices" and let lines say "2 onions".

### A recipe

```json
{
  "key": "pilaf",
  "title": "Paneer & Pea Pilaf",
  "shortTitle": "Pilaf",
  "tagline": "One pan, ready in 30 minutes.",
  "style": "Hob · one pan",
  "serves": 2,
  "prepMins": 10,
  "cookMins": 20,
  "timeNote": null,
  "servedWith": "Rice is included in the numbers.",
  "tags": ["paneer", "rice", "veggie", "quick"],
  "source": "IMPORTED",
  "added": "2026-10-26",
  "lines": [
    {"group": "Main", "text": "150 g basmati rice, rinsed", "ingredient": "rice_basmati", "quantity": 150},
    {"group": "Main", "text": "1 onion, sliced", "ingredient": "onion", "quantity": 150},
    {"group": "Main", "text": "500 ml boiling water"},
    {"group": "To serve", "text": "A handful of coriander", "ingredient": "coriander_fresh", "quantity": 10, "optional": true}
  ],
  "steps": [
    {"title": "Fry the onion", "time": "8–10 min", "body": "Oil in the pan, then the onion and a pinch of salt.\n\nReady when: soft and golden at the edges.\n\nIf it catches: a splash of water and lower the heat."}
  ],
  "tips": ["Rinse the rice until the water runs clear so it doesn't go sticky."],
  "equipment": ["A wide pan with a lid"],
  "storage": ["Fridge 2 days in a sealed box; reheat until piping hot. Don't freeze cooked rice more than once."]
}
```

- `serves` is a whole number; every quantity is for that many portions.
- `lines[].ingredient` is a key from `ingredients`; `quantity` is in that ingredient's unit.
- `rating` (0–5) and `notes` exist too; leave them out for the user to fill in.

## Checklist before replying

- Every counted line has an `ingredient` that is in `ingredients` and a `quantity` above 0 in its unit.
- Line text and quantity agree ("200 g …" has 200); "2 × 400 g tins" of beans drained is 480.
- Every own ingredient has a name, unit, pack size, the eight label values and addedSugars; sugars ≤ carbs and
  saturates ≤ fat; kcal ≈ 9 × fat + 4 × carbs + 4 × protein.
- Foods of the list are used wherever the same food in the same form exists, with the exact key from `food-list.md`.
- Optional extras are marked optional; water isn't counted.
- The per-portion kcal, salt and cost from the checker look right for the dish (most mains 450–900 kcal,
  under 2.5 g salt).
- The reply holds exactly one ```json block, and the book in it is the whole thing.
