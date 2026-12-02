import { formatMinutes, formatRange, plural, recipeFacts } from "./format";

const a = (text: string | null, min: number | null = null, max = min) => ({ text, min, max });

test("ranges", () => {
  expect(formatRange(a("2", 2))).toBe("2");
  expect(formatRange(a("1-2", 1, 2))).toBe("1–2");
  expect(formatRange(a("1/3", 1 / 3))).toBe("0.33");
  expect(formatRange(a("a pinch"))).toBe("");
});

test("minutes read as stated, never guessed", () => {
  expect(formatMinutes(a("1 hr", 60))).toBe("1 hr");
  expect(formatMinutes(a("1h 30m", 90))).toBe("1 hr 30 min");
  expect(formatMinutes(a("10-15 min", 10, 15))).toBe("10–15 min");
  expect(formatMinutes(a("1-2 hours", 60, 120))).toBe("1 hr to 2 hr");
  expect(formatMinutes(a("overnight"))).toBe("overnight"); // unreadable: its text
  expect(formatMinutes(a(null))).toBeNull();
});

test("recipe facts leave out what Muse didn't state", () => {
  expect(recipeFacts({ servings: a("4-6", 4, 6), prep_minutes: a(null), cook_minutes: a("25", 25) })).toEqual([
    "Serves 4–6",
    "Cook 25 min",
  ]);
  expect(recipeFacts({ servings: a("a crowd"), prep_minutes: a(null), cook_minutes: a(null) })).toEqual(["Serves a crowd"]);
});

test("plural", () => {
  expect(plural(1, "recipe")).toBe("1 recipe");
  expect(plural(3, "recipe")).toBe("3 recipes");
});
