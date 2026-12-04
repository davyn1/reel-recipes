import { browseHref, cookHref, parseRoute, recipeHref, reviewHref } from "./routes";

test("parses every route", () => {
  expect(parseRoute("")).toEqual({ name: "browse", q: "", page: 1 });
  expect(parseRoute("#/")).toEqual({ name: "browse", q: "", page: 1 });
  expect(parseRoute("#/?q=cherry%20tomato&page=2")).toEqual({ name: "browse", q: "cherry tomato", page: 2 });
  expect(parseRoute("#/?page=-3")).toEqual({ name: "browse", q: "", page: 1 });
  expect(parseRoute("#/recipe/9")).toEqual({ name: "recipe", id: 9 });
  expect(parseRoute("#/recipe/9/cook")).toEqual({ name: "cook", id: 9, step: 1 });
  expect(parseRoute("#/recipe/9/cook?step=4")).toEqual({ name: "cook", id: 9, step: 4 });
  expect(parseRoute("#/recipe/9/cook?step=0")).toEqual({ name: "cook", id: 9, step: 1 });
  expect(parseRoute("#/review")).toEqual({ name: "review", status: "pending" });
  expect(parseRoute("#/review?status=approved")).toEqual({ name: "review", status: "approved" });
  expect(parseRoute("#/review?status=nonsense")).toEqual({ name: "review", status: "pending" });
  expect(parseRoute("#/recipe/abc")).toEqual({ name: "missing" });
  expect(parseRoute("#main")).toEqual({ name: "missing" });
});

test("links round-trip", () => {
  expect(parseRoute(browseHref("garlic & oil", 3))).toEqual({ name: "browse", q: "garlic & oil", page: 3 });
  expect(browseHref("")).toBe("#/");
  expect(recipeHref(4)).toBe("#/recipe/4");
  expect(cookHref(4)).toBe("#/recipe/4/cook");
  expect(parseRoute(cookHref(4, 3))).toEqual({ name: "cook", id: 4, step: 3 });
  expect(reviewHref()).toBe("#/review");
  expect(reviewHref("rejected")).toBe("#/review?status=rejected");
});
