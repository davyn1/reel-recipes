import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import App from "../App";
import { fakeApi, fakeRecipe, goTo, ingredient } from "../test/fakeApi";

const beef = () =>
  fakeRecipe(9, "Shaking Beef", {
    servings: { text: "4-6", min: 4, max: 6 },
    prep_minutes: { text: "1 hr", min: 60, max: 60 },
    cook_minutes: { text: null, min: null, max: null },
    ingredients: [
      ingredient("Cubed beef", "1-2", "lbs", { quantity: { text: "1-2", min: 1, max: 2 }, unit_normalized: "lb" }),
      ingredient("Salt", null, null, { notes: "to taste" }),
      ingredient("Butter", "a knob", "knob", { quantity: { text: "a knob", min: null, max: null }, unit_normalized: null }),
    ],
    steps: ["Marinate for 1 hr.", "Sear."],
    tags: [{ tag: "Vietnamese", normalized: "vietnamese" }],
  });

const ingredientRows = () => [...document.querySelectorAll(".ingredients > li")].map((li) => li.textContent);

test("shows the whole recipe with the original text", async () => {
  goTo("#/recipe/9");
  fakeApi([beef()]);
  render(<App />);
  expect(await screen.findByRole("heading", { level: 1, name: "Shaking Beef" })).toBeInTheDocument();
  expect(screen.getByText("by fake_cook")).toBeInTheDocument();
  // Each fact on its own tile; what Muse didn't state says so instead of being left out or guessed.
  const facts = [...document.querySelectorAll(".fact-tiles > div")].map((d) => d.textContent);
  expect(facts).toEqual(["Serves4–6", "Prep1\u00a0hr", "CookNot stated"]);
  expect(within(screen.getByRole("list", { name: "Tags" })).getByText("Vietnamese")).toBeInTheDocument();
  // Search doesn't cover tags, so a tag is text, not something to tap
  expect(screen.queryByRole("link", { name: "Vietnamese" })).not.toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Open the reel" })).toHaveAttribute("href", "https://www.instagram.com/reel/FAKE9/");
  expect(screen.getByRole("link", { name: "Start cooking" })).toHaveAttribute("href", "#/recipe/9/cook");
  expect(ingredientRows()).toEqual(["1-2 lbsCubed beef", "No amount givenSaltto taste", "a knob knobButter"]);
  expect([...document.querySelectorAll(".steps > li")].map((li) => li.textContent)).toEqual([
    "Marinate for 1 hr.",
    "Sear.",
  ]);
});

test("parsed values show how each ingredient was read", async () => {
  goTo("#/recipe/9");
  fakeApi([beef()]);
  render(<App />);
  await screen.findByText("Cubed beef");
  expect(screen.queryByText(/searched as/)).not.toBeInTheDocument();
  await userEvent.click(screen.getByRole("checkbox", { name: "Show parsed values" }));
  expect(screen.getByText("quantity 1–2, unit lb, searched as “cubed beef”")).toBeInTheDocument();
  expect(screen.getByText("searched as “salt”")).toBeInTheDocument();
  expect(
    screen.getByText("quantity not read as a number, unit not in the unit table, searched as “butter”"),
  ).toBeInTheDocument();
});

test("a recipe that isn't in the collection points to review", async () => {
  goTo("#/recipe/3");
  fakeApi([fakeRecipe(3, "Mystery Stew", { review_status: "pending" })]);
  render(<App />);
  expect(await screen.findByRole("heading", { name: "This recipe isn't in your collection" })).toBeInTheDocument();
  expect(screen.getAllByRole("link", { name: /Review/ }).map((a) => a.getAttribute("href"))).toContain("#/review");
});

test("missing ingredients and steps are said plainly", async () => {
  goTo("#/recipe/7");
  fakeApi([fakeRecipe(7, "Smoothie", { ingredients: [], steps: [], review_status: "approved" })]);
  render(<App />);
  expect(await screen.findByText("Muse found no ingredients for this recipe.")).toBeInTheDocument();
  expect(screen.getByText("Muse found no steps for this recipe.")).toBeInTheDocument();
  expect(screen.queryByRole("link", { name: "Start cooking" })).not.toBeInTheDocument(); // nothing to follow
});

test("an amount Muse didn't give says so, unless a note like 'to taste' explains it", async () => {
  goTo("#/recipe/8");
  fakeApi([
    fakeRecipe(8, "Fried Rice", {
      ingredients: [
        ingredient("Cooked rice", null, null, { notes: "day old" }),
        ingredient("Eggs", null, null),
        ingredient("White pepper", null, null, { notes: "to taste" }),
        ingredient("Scallions", null, null, { notes: "to serve" }),
      ],
    }),
  ]);
  render(<App />);
  await screen.findByText("Cooked rice");
  expect(ingredientRows()).toEqual([
    "Not statedCooked riceday old",
    "Not statedEggs",
    "No amount givenWhite pepperto taste",
    "No amount givenScallionsto serve",
  ]);
});
