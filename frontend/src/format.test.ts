import { amountText, formatMinutes, formatRange, ingredientsInStep, plural, recipesInStep } from "./format";

const a = (text: string | null, min: number | null = null, max = min) => ({ text, min, max });

test("ranges", () => {
  expect(formatRange(a("2", 2))).toBe("2");
  expect(formatRange(a("1-2", 1, 2))).toBe("1–2");
  expect(formatRange(a("1/3", 1 / 3))).toBe("0.33");
  expect(formatRange(a("a pinch"))).toBe("");
});

test("minutes read as stated, never guessed", () => {
  expect(formatMinutes(a("1 hr", 60))).toBe("1\u00a0hr");
  expect(formatMinutes(a("1h 30m", 90))).toBe("1\u00a0hr 30\u00a0min");
  expect(formatMinutes(a("10-15 min", 10, 15))).toBe("10–15\u00a0min");
  expect(formatMinutes(a("1-2 hours", 60, 120))).toBe("1\u00a0hr to 2\u00a0hr");
  expect(formatMinutes(a("overnight"))).toBe("overnight"); // unreadable: its text
  expect(formatMinutes(a(null))).toBeNull();
});

test("plural", () => {
  expect(plural(1, "recipe")).toBe("1 recipe");
  expect(plural(3, "recipe")).toBe("3 recipes");
});

test("amounts as Muse wrote them", () => {
  expect(amountText({ quantity: a("1 1/2", 1.5), unit: "cups" })).toBe("1 1/2 cups");
  expect(amountText({ quantity: a("a glug"), unit: null })).toBe("a glug");
  expect(amountText({ quantity: a(null), unit: null })).toBe("");
});

test("the ingredients a step names", () => {
  const ing = (item_normalized: string) => ({ item_normalized });
  const list = [ing("soy sauce"), ing("dark soy sauce"), ing("eggs"), ing("garlic"), ing("rice vinegar"), ing("soy sauce")];
  const names = (step: string) => ingredientsInStep(step, list).map((i) => i.item_normalized);
  expect(names("Stir in the soy sauce, dark soy sauce and sugar.")).toEqual(["soy sauce", "dark soy sauce", "soy sauce"]);
  expect(names("Add the dark soy sauce.")).toEqual(["dark soy sauce"]); // not the plain soy sauce's amount
  expect(names("Beat the egg yolks.")).toEqual(["eggs"]);
  expect(names("Fry the GARLIC until golden.")).toEqual(["garlic"]);
  expect(names("Season with vinegar.")).toEqual([]); // whole names only
  expect(names("Toss with garlicky oil.")).toEqual([]);
});

test("the recipes from the same reel a step names", () => {
  const glaze = { title: "Gochujang Glaze" };
  const pickles = { title: "Quick Pickled Onions" };
  const dip = { title: "Herb Dip" };
  const all = [glaze, pickles, dip];
  expect(recipesInStep("Brush the chicken with the gochujang glaze.", all)).toEqual([glaze]);
  expect(recipesInStep("Spoon over the rest of the glaze", all)).toEqual([glaze]); // by its last word
  expect(recipesInStep("Top with the pickled onions and serve.", all)).toEqual([pickles]);
  expect(recipesInStep("Pile on the onions", all)).toEqual([pickles]); // plural or singular
  expect(recipesInStep("Dip the bread in oil.", all)).toEqual([]); // "dip": too short to trust
  expect(recipesInStep("Glazed carrots, not the glazes", [{ title: null }])).toEqual([]);
  expect(recipesInStep("Roast for an hour.", all)).toEqual([]);
});
