import { reviewFields } from "./reviewFields";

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
