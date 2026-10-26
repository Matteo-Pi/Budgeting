package io.github.matteopi.budgeting.core.recipes

import java.io.File
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertIs
import kotlin.test.assertTrue

/**
 * The recipe skill (`skills/budgeting-recipe`) stays in step with the app: its example book imports and works out to
 * the starter chilli's numbers, and its copy of the food list has every food. When this fails, run
 * `python3 skills/budgeting-recipe/scripts/make_food_list.py` from the repository root.
 */
class FoodListSkillTest {
    private val skill = File("../skills/budgeting-recipe")

    @Test
    fun `the skill's example imports and gives the chilli's numbers`() {
        val bundle = assertIs<BundleDecodeResult.Success>(RecipeBundle.decode(File(skill, "example.json").readText())).bundle
        val models = bundle.toModels()
        val chilli = models.recipes.single()
        val numbers = RecipeMaths.analyse(chilli, models.ingredients.associateBy { it.id }, Prices.resolveAll(models.ingredients, emptyList(), StarterBook.today))
        assertEquals(StarterBook.numbers("chilli").nutrition.perPortion.kcal, numbers.nutrition.perPortion.kcal, 1e-6)
        assertEquals(StarterBook.numbers("chilli").cost.perPortion, numbers.cost.perPortion)
    }

    @Test
    fun `the skill's food list has every food of the app, with its key and name`() {
        val text = File(skill, "food-list.md").readText()
        val json = File(skill, "scripts/food-list.json").readText()
        for (food in FoodDatabase.all()) {
            assertTrue("| ${food.key} | ${food.name} |" in text, "${food.key} in food-list.md")
            assertTrue("\"${food.key}\":{\"name\":" in json, "${food.key} in food-list.json")
        }
        assertTrue(text.contains("${FoodDatabase.all().size} foods"), "the count")
    }
}
