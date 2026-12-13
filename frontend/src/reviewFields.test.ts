import { shortReasons, reviewFields } from "./reviewFields";
import { ingredient } from "./test/fakeApi";

test("each review reason points at the part of the card it is about", () => {
  expect([...reviewFields("no ingredients; no steps")]).toEqual(["ingredients", "steps"]);
  expect([
    ...reviewFields(
      "most ingredients have no quantity and no note excusing it (to taste, optional, to serve, garnish)",
    ),
  ]).toEqual(["ingredients"]);
  expect([
    ...reviewFields(
      "servings couldn't be read as a number or range; prep time couldn't be read as minutes; cook time couldn't be read as minutes",
    ),
  ]).toEqual(["servings", "prep", "cook"]);
});

test("an unknown or missing reason marks nothing", () => {
  expect(reviewFields("something new").size).toBe(0);
  expect(reviewFields(null).size).toBe(0);
});

test("each reason in a few words, counting only amounts nothing excuses", () => {
  const ingredients = [
    ingredient("Eggs", null, null),
    ingredient("Rice", null, null, { notes: "day old" }), // a note that doesn't excuse it
    ingredient("Pepper", null, null, { notes: "to taste" }),
    ingredient("Oil", "2", "tbsp"),
  ];
  const most = "most ingredients have no quantity and no note excusing it (to taste, optional, to serve, garnish)";
  expect(shortReasons({ review_reason: most, ingredients })).toEqual(["2 of 4 amounts missing"]);
  expect(shortReasons({ review_reason: "no ingredients; no steps", ingredients: [] })).toEqual(["no ingredients", "no steps"]);
  expect(
    shortReasons({
      review_reason: "servings couldn't be read as a number or range; prep time couldn't be read as minutes; cook time couldn't be read as minutes",
      ingredients,
    }),
  ).toEqual(["servings unreadable", "prep time unreadable", "cook time unreadable"]);
  expect(shortReasons({ review_reason: "something new", ingredients })).toEqual([]);
  expect(shortReasons({ review_reason: null, ingredients })).toEqual([]);
});
