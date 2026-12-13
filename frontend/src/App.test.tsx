import { render, screen, waitFor } from "@testing-library/react";

import App from "./App";
import { fakeApi, fakeRecipe, goTo } from "./test/fakeApi";

afterEach(() => vi.unstubAllEnvs());

test("the public demo says it's a demo of invented recipes", async () => {
  vi.stubEnv("VITE_DEMO", "true");
  goTo("#/");
  fakeApi([fakeRecipe(1, "Garlic Noodles")]);
  render(<App />);
  await screen.findByText("Garlic Noodles");
  expect(screen.getByText(/A demo with invented recipes/)).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Source on GitHub" })).toHaveAttribute("href", "https://github.com/davyn1/reel-recipes");
});

test("your own app has no demo note", async () => {
  vi.stubEnv("VITE_DEMO", "");
  goTo("#/");
  fakeApi([fakeRecipe(1, "Garlic Noodles")]);
  render(<App />);
  await screen.findByText("Garlic Noodles");
  expect(screen.queryByText(/A demo with invented recipes/)).not.toBeInTheDocument();
});

test("each page names itself in the browser tab", async () => {
  fakeApi([fakeRecipe(1, "Garlic Noodles"), fakeRecipe(2, "Held Back", { review_status: "pending" })]);
  const at = async (hash: string, title: string) => {
    goTo(hash);
    const { unmount } = render(<App />);
    await waitFor(() => expect(document.title).toBe(title));
    unmount();
  };
  await at("#/", "Reel Recipes");
  await at("#/?q=garlic&page=2", "Recipes with “garlic”, page 2 – Reel Recipes");
  await at("#/recipe/1", "Garlic Noodles – Reel Recipes");
  await at("#/recipe/1/cook", "Cooking Garlic Noodles – Reel Recipes");
  await at("#/recipe/2", "Not in your collection – Reel Recipes");
  await at("#/review", "Review – Reel Recipes");
  await at("#/review?status=approved", "Review: approved – Reel Recipes");
  await at("#/nowhere", "No page here – Reel Recipes");
});
