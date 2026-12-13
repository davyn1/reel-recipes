import { render, screen } from "@testing-library/react";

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
