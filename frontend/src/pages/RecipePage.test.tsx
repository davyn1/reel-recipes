import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import App from "../App";
import { fakeApi, fakeRecipe, goTo, ingredient, requestedUrls } from "../test/fakeApi";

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
  expect(facts).toEqual(["Servings4–6", "Prep1\u00a0hr", "CookNot stated"]);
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

const REEL = "https://www.instagram.com/reel/FAKESHARED/";

test("links the other recipes from the same reel, and only those", async () => {
  goTo("#/recipe/2");
  // Past the first page of 100, so the lookup has to page through everything
  const filler = Array.from({ length: 120 }, (_, i) => fakeRecipe(100 + i, `Filler ${i}`));
  const requests = fakeApi([
    fakeRecipe(2, "Sheet-Pan Chicken", { reel_url: REEL }),
    fakeRecipe(3, "Sticky Glaze", { reel_url: REEL }),
    fakeRecipe(4, "Pickled Onions", { reel_url: REEL }),
    fakeRecipe(5, "Held-Back Slaw", { reel_url: REEL, review_status: "pending" }), // not in the collection
    ...filler,
    fakeRecipe(300, "Last Page Crumble", { reel_url: REEL }),
  ]);
  render(<App />);
  const line = await screen.findByText(/Also in this reel/);
  expect(within(line).getAllByRole("link").map((a) => [a.textContent, a.getAttribute("href")])).toEqual([
    ["Sticky Glaze", "#/recipe/3"],
    ["Pickled Onions", "#/recipe/4"],
    ["Last Page Crumble", "#/recipe/300"],
  ]);
  expect(line).toHaveTextContent("Also in this reel: Sticky Glaze, Pickled Onions, Last Page Crumble");
  expect(requestedUrls(requests)).toContain("/api/recipes?page=2&page_size=100");
});

test("a recipe alone in its reel shows no same-reel line", async () => {
  goTo("#/recipe/9");
  fakeApi([beef(), fakeRecipe(10, "Other Dish")]);
  render(<App />);
  await screen.findByRole("heading", { level: 1, name: "Shaking Beef" });
  await waitFor(() => expect(screen.queryByText("Loading recipe…")).not.toBeInTheDocument());
  expect(screen.queryByText(/Also in this reel/)).not.toBeInTheDocument();
});

test("a failed same-reel lookup leaves the recipe as it is", async () => {
  goTo("#/recipe/2");
  const fetchMock = fakeApi([fakeRecipe(2, "Sheet-Pan Chicken", { reel_url: REEL }), fakeRecipe(3, "Sticky Glaze", { reel_url: REEL })]);
  const real = fetchMock.getMockImplementation()!;
  fetchMock.mockImplementation((input, init) =>
    String(input).startsWith("/api/recipes?")
      ? Promise.resolve(new Response("{}", { status: 500 }))
      : real(input, init),
  );
  render(<App />);
  expect(await screen.findByRole("heading", { level: 1, name: "Sheet-Pan Chicken" })).toBeInTheDocument();
  await waitFor(() => expect(fetchMock.mock.calls.some(([u]) => String(u).startsWith("/api/recipes?"))).toBe(true));
  expect(screen.queryByText(/Also in this reel/)).not.toBeInTheDocument();
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});
