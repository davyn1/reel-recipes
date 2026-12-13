import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import App from "../App";
import { fakeApi, fakeRecipe, goTo, ingredient, requestedUrls } from "../test/fakeApi";

const recipes = () => [
  fakeRecipe(1, "Caprese Pasta", { ingredients: [ingredient("Cherry tomatoes", "1", "cup")] }),
  fakeRecipe(2, "Honey Chipotle Beef", { ingredients: [ingredient("Chipotle peppers", "2", null)] }),
  fakeRecipe(3, "Mystery Stew", { review_status: "pending", review_reason: "no steps" }),
  fakeRecipe(4, "Old Soup", { review_status: "rejected" }),
  fakeRecipe(5, "Pork Ragu", { review_status: "approved" }),
];

const titles = () => screen.getAllByRole("heading", { level: 2 }).map((h) => h.textContent);

test("lists imported and approved recipes, never pending or rejected ones", async () => {
  fakeApi(recipes());
  render(<App />);
  expect(await screen.findByText("3 recipes")).toBeInTheDocument();
  expect(titles()).toEqual(["Caprese Pasta", "Honey Chipotle Beef", "Pork Ragu"]);
  expect(screen.getByRole("link", { name: "Caprese Pasta" })).toHaveAttribute("href", "#/recipe/1");
  expect(screen.getAllByText("by fake_cook")).toHaveLength(3);
  expect([...document.querySelectorAll(".ingredient-count")].map((p) => p.textContent)).toEqual(["1 ingredient", "1 ingredient", "1 ingredient"]);
});

test("search waits for a pause in typing, then searches and puts the query in the URL", async () => {
  const fetchMock = fakeApi(recipes());
  render(<App />);
  await screen.findByText("3 recipes");
  await userEvent.type(screen.getByRole("searchbox", { name: "Find a recipe" }), "Tomato");
  expect(await screen.findByText("1 recipe with “Tomato”")).toBeInTheDocument();
  expect(titles()).toEqual(["Caprese Pasta"]);
  expect(window.location.hash).toBe("#/?q=Tomato");
  const searches = requestedUrls(fetchMock).filter((u) => u.includes("q="));
  expect(searches).toEqual(["/api/recipes?q=Tomato&page_size=20"]); // once, not per keystroke
});

test("a search in the URL is run on load", async () => {
  goTo("#/?q=chipotle");
  fakeApi(recipes());
  render(<App />);
  expect(await screen.findByText("1 recipe with “chipotle”")).toBeInTheDocument();
  expect(screen.getByRole("searchbox")).toHaveValue("chipotle");
});

test("no match says what to try", async () => {
  goTo("#/?q=durian");
  fakeApi(recipes());
  render(<App />);
  expect(await screen.findByText(/No recipe has “durian”/)).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "show all recipes" })).toHaveAttribute("href", "#/");
});

test("an empty collection explains how to import", async () => {
  fakeApi([]);
  render(<App />);
  expect(await screen.findByRole("heading", { name: "No recipes yet" })).toBeInTheDocument();
});

test("pages", async () => {
  const many = Array.from({ length: 45 }, (_, i) => fakeRecipe(i + 1, `Recipe ${String(i + 1).padStart(2, "0")}`));
  goTo("#/?page=2");
  fakeApi(many);
  render(<App />);
  expect(await screen.findByText("Page 2 of 3")).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Recipe 21" })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Previous page" })).toHaveAttribute("href", "#/");
  expect(screen.getByRole("link", { name: "Next page" })).toHaveAttribute("href", "#/?page=3");
});

test("a server that can't be reached is reported, with a retry", async () => {
  vi.stubGlobal("fetch", vi.fn(() => Promise.reject(new TypeError("Failed to fetch"))));
  render(<App />);
  expect(await screen.findByRole("alert")).toHaveTextContent("Can't reach the server");
  expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
});

test("the review link shows how many recipes are waiting", async () => {
  fakeApi(recipes());
  render(<App />);
  expect(await screen.findByRole("link", { name: "Review (1 waiting)" })).toBeInTheDocument();
  expect(document.querySelector(".count")).toHaveTextContent("1");
});

test("a recipe Muse found no ingredients for says so on its card", async () => {
  fakeApi([fakeRecipe(1, "Mystery Soup", { ingredients: [] }), fakeRecipe(2, "Toast", { ingredients: [ingredient("Bread", "2", "slices"), ingredient("Butter", null, null)] })]);
  render(<App />);
  await screen.findByText("2 recipes");
  expect([...document.querySelectorAll(".ingredient-count")].map((p) => p.textContent)).toEqual(["No ingredients", "2 ingredients"]);
});
