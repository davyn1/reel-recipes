import { fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import App from "../App";
import { fakeApi, fakeRecipe, goTo, ingredient } from "../test/fakeApi";

const noodles = () =>
  fakeRecipe(4, "Scallion Noodles", {
    ingredients: [
      ingredient("Noodles", "200", "g", { item_normalized: "noodles" }),
      ingredient("Soy sauce", "2", "tbsp", { item_normalized: "soy sauce" }),
      ingredient("Salt", null, null, { item_normalized: "salt", notes: "to taste" }),
    ],
    steps: ["Boil the noodles.", "Toss with soy sauce and salt.", "Serve."],
  });

const stepText = () => document.querySelector(".cook-text")?.textContent;
const tiles = () => within(screen.getByRole("navigation", { name: "Steps" })).getAllByRole("button");

test("starts on step 1 with the steps laid out as tiles, without the app's header", async () => {
  goTo("#/recipe/4/cook");
  fakeApi([noodles()]);
  render(<App />);
  expect(await screen.findByText("Step 1 of 3")).toBeInTheDocument();
  expect(stepText()).toBe("Boil the noodles.");
  expect(tiles().map((t) => t.getAttribute("aria-label"))).toEqual(["Step 1", "Step 2", "Step 3"]);
  expect(tiles()[0]).toHaveAttribute("aria-current", "step");
  expect(screen.queryByRole("search")).not.toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Leave cook mode" })).toHaveAttribute("href", "#/recipe/4");
  expect(screen.getByRole("button", { name: "Back" })).toBeDisabled();
});

test("shows the ingredients the step names, with amounts, and an empty tile where Muse gave none", async () => {
  goTo("#/recipe/4/cook?step=2");
  fakeApi([noodles()]);
  render(<App />);
  const named = await screen.findByRole("region", { name: "Ingredients in this step" });
  const rows = within(named).getAllByRole("listitem").map((li) => li.textContent);
  expect(rows).toEqual(["2 tbspSoy sauce", "No amount givenSalt to taste"]);
  // Phones hide notes to keep rows on one line, but not one that explains a blank amount
  expect(within(named).getAllByRole("listitem").map((li) => li.classList.contains("excused"))).toEqual([false, true]);
});

test("next, back, and tapping a tile move between steps without adding history", async () => {
  goTo("#/recipe/4/cook");
  fakeApi([noodles()]);
  render(<App />);
  await screen.findByText("Step 1 of 3");
  const before = window.history.length;
  await userEvent.click(screen.getByRole("button", { name: "Next step" }));
  expect(await screen.findByText("Step 2 of 3")).toBeInTheDocument();
  expect(window.location.hash).toBe("#/recipe/4/cook?step=2");
  expect(tiles()[0]).toHaveAccessibleName("Step 1, done");
  await userEvent.click(tiles()[2]);
  expect(await screen.findByText("Step 3 of 3")).toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: "Back" }));
  expect(await screen.findByText("Step 2 of 3")).toBeInTheDocument();
  expect(window.history.length).toBe(before);
});

test("arrow keys step through", async () => {
  goTo("#/recipe/4/cook");
  fakeApi([noodles()]);
  render(<App />);
  await screen.findByText("Step 1 of 3");
  fireEvent.keyDown(window, { key: "ArrowRight" });
  expect(await screen.findByText("Step 2 of 3")).toBeInTheDocument();
  fireEvent.keyDown(window, { key: "ArrowLeft" });
  expect(await screen.findByText("Step 1 of 3")).toBeInTheDocument();
});

test("a one-step recipe finishes without counting steps", async () => {
  goTo("#/recipe/4/cook");
  fakeApi([fakeRecipe(4, "Peanut Sauce", { steps: ["Whisk everything together."] })]);
  render(<App />);
  await userEvent.click(await screen.findByRole("button", { name: "Finish" }));
  expect(await screen.findByText("That was the only step. Enjoy it.")).toBeInTheDocument();
});

test("finishing the last step says so and leads back to the recipe", async () => {
  goTo("#/recipe/4/cook?step=3");
  fakeApi([noodles()]);
  render(<App />);
  await userEvent.click(await screen.findByRole("button", { name: "Finish" }));
  expect(await screen.findByText("All 3 steps done. Enjoy it.")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Back to recipe" })).toHaveAttribute("href", "#/recipe/4");
  // The reel, to compare the result
  expect(screen.getByRole("link", { name: "Open the reel" })).toHaveAttribute("href", "https://www.instagram.com/reel/FAKE4/");
  await userEvent.click(screen.getByRole("button", { name: "Start again" }));
  expect(await screen.findByText("Step 1 of 3")).toBeInTheDocument();
});

test("all ingredients are one tap away", async () => {
  goTo("#/recipe/4/cook");
  fakeApi([noodles()]);
  render(<App />);
  const summary = await screen.findByText("All ingredients (3)");
  await userEvent.click(summary);
  const all = summary.closest("details")!;
  expect(all).toHaveAttribute("open");
  expect([...all.querySelectorAll("li")].map((li) => li.textContent)).toEqual([
    "200 gNoodles",
    "2 tbspSoy sauce",
    "No amount givenSalt to taste",
  ]);
});

test("a recipe without steps points to the reel", async () => {
  goTo("#/recipe/4/cook");
  fakeApi([fakeRecipe(4, "Peanut Sauce", { steps: [] })]);
  render(<App />);
  expect(await screen.findByText("Muse found no steps for this recipe.")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Open the reel" })).toHaveAttribute("href", "https://www.instagram.com/reel/FAKE4/");
});

test("a recipe outside the collection isn't cooked from", async () => {
  goTo("#/recipe/3/cook");
  fakeApi([fakeRecipe(3, "Mystery Stew", { review_status: "pending" })]);
  render(<App />);
  expect(await screen.findByRole("heading", { name: "This recipe isn't in your collection" })).toBeInTheDocument();
});

test("asks to keep the screen on, and says so when it's granted", async () => {
  const release = vi.fn(() => Promise.resolve());
  const sentinel = Object.assign(new EventTarget(), { release });
  const request = vi.fn(() => Promise.resolve(sentinel));
  Object.defineProperty(navigator, "wakeLock", { value: { request }, configurable: true });
  goTo("#/recipe/4/cook");
  fakeApi([noodles()]);
  const { unmount } = render(<App />);
  expect(await screen.findByText("Screen stays on")).toBeInTheDocument();
  expect(request).toHaveBeenCalledWith("screen");
  unmount();
  expect(release).toHaveBeenCalled();
  delete (navigator as { wakeLock?: unknown }).wakeLock;
});

test("a step that uses another recipe from the same reel links to it", async () => {
  const reel = "https://www.instagram.com/reel/FAKESAME/";
  goTo("#/recipe/5/cook?step=2");
  fakeApi([
    fakeRecipe(5, "Sticky Chicken", { reel_url: reel, steps: ["Roast the chicken.", "Brush with the sticky glaze."] }),
    fakeRecipe(6, "Sticky Glaze", { reel_url: reel }),
    fakeRecipe(7, "Other Glaze"), // another reel: never linked
  ]);
  render(<App />);
  const line = await screen.findByText(/Also in this reel/);
  expect(within(line).getByRole("link", { name: "Sticky Glaze" })).toHaveAttribute("href", "#/recipe/6");
  expect(within(line).getAllByRole("link")).toHaveLength(1);
  // Step 1 doesn't use it, so it shows no link
  await userEvent.click(screen.getByRole("button", { name: "Back" }));
  expect(await screen.findByText("Roast the chicken.")).toBeInTheDocument();
  expect(screen.queryByText(/Also in this reel/)).not.toBeInTheDocument();
});
