import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import App from "../App";
import { fakeApi, fakeRecipe, goTo, ingredient, requestedUrls } from "../test/fakeApi";

const queue = () => [
  fakeRecipe(1, "Pork Ragu", {
    review_status: "pending",
    review_reason: "most ingredients have no quantity and no note excusing it (to taste, optional, to serve, garnish)",
    ingredients: [
      ingredient("Pork shoulder", null, null),
      ingredient("Tomatoes", null, null),
      ingredient("Salt", null, null, { notes: "to taste" }), // excused: not counted as missing
      ingredient("Pappardelle", "400", "g"),
    ],
  }),
  fakeRecipe(2, "Smoothie", { review_status: "pending", review_reason: "no ingredients; no steps", ingredients: [], steps: [] }),
  fakeRecipe(3, "Noodles"),
];

const item = (title: string) => screen.getByRole("article", { name: title });

test("lists waiting recipes with the reason they were held back", async () => {
  goTo("#/review");
  fakeApi(queue());
  render(<App />);
  expect(await screen.findByRole("heading", { name: "Pork Ragu" })).toBeInTheDocument();
  expect(within(item("Pork Ragu")).getByText(/most ingredients have no quantity/)).toBeInTheDocument();
  expect(within(item("Smoothie")).getByText(/no ingredients; no steps/)).toBeInTheDocument();
  // Said again in a few words just above the decision, where a phone has scrolled the reason away
  expect(within(item("Pork Ragu")).getByText("2 of 4 amounts missing", { exact: false })).toHaveClass("reason-short");
  expect(within(item("Smoothie")).getByText(/no ingredients, no steps/)).toHaveClass("reason-short");
  expect(within(item("Pork Ragu")).getByRole("link", { name: "Check it against the reel" })).toHaveAttribute(
    "href",
    "https://www.instagram.com/reel/FAKE1/",
  );
  expect(screen.queryByRole("heading", { name: "Noodles" })).not.toBeInTheDocument();
  // Check, then decide: the reel link comes before the decision in reading and tab order
  const order = within(item("Pork Ragu"))
    .getAllByRole("link", { name: "Check it against the reel" })
    .concat(within(item("Pork Ragu")).getAllByRole("button", { name: /Approve|Reject/ }));
  expect(order[0].compareDocumentPosition(order[1]) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});

test("the part of the card a reason is about says Check this", async () => {
  const recipes = queue();
  recipes.push(
    fakeRecipe(4, "Stew", {
      review_status: "pending",
      review_reason: "servings couldn't be read as a number or range",
      servings: { text: "a crowd", min: null, max: null },
    }),
  );
  goTo("#/review");
  fakeApi(recipes);
  render(<App />);
  await screen.findByRole("heading", { name: "Stew" });
  // Each marker reads "Check this" in full (in a narrow tile, " this" is only visually hidden)
  const marks = (title: string) =>
    [...item(title).querySelectorAll(".check-this")].map((m) => {
      expect(m).toHaveTextContent(/^Check this$/);
      return m.closest(".section-title, .fact")!.textContent!.replace("Check this", "");
    });
  expect(marks("Pork Ragu")).toEqual(["Ingredients"]);
  expect(marks("Smoothie")).toEqual(["Ingredients", "Steps"]);
  expect(marks("Stew")).toEqual(["Servingsa crowd"]);
});

test("each decision button names the recipe it applies to", async () => {
  goTo("#/review");
  fakeApi(queue());
  render(<App />);
  await screen.findByRole("heading", { name: "Pork Ragu" });
  for (const name of ["Approve", "Reject"]) {
    expect(within(item("Pork Ragu")).getByRole("button", { name })).toHaveAccessibleDescription(
      "Pork Ragu Held back: 2 of 4 amounts missing",
    );
    expect(within(item("Smoothie")).getByRole("button", { name })).toHaveAccessibleDescription(
      "Smoothie Held back: no ingredients, no steps",
    );
  }
});

test("approving sends the decision, leaves a confirmation in its place and updates the count", async () => {
  goTo("#/review");
  const fetchMock = fakeApi(queue());
  render(<App />);
  await screen.findByRole("heading", { name: "Pork Ragu" });
  expect(await screen.findByRole("link", { name: "Review (2 waiting)" })).toBeInTheDocument();

  await userEvent.click(within(item("Pork Ragu")).getByRole("button", { name: "Approve" }));

  expect(await screen.findByRole("status")).toHaveTextContent("Approved “Pork Ragu”.");
  expect(screen.getByRole("link", { name: "Open it" })).toHaveAttribute("href", "#/recipe/1");
  const post = fetchMock.mock.calls.find(([, init]) => init?.method === "POST")!;
  expect([String(post[0]), post[1]!.body]).toEqual(["/api/review/1", JSON.stringify({ status: "approved" })]);
  expect(await screen.findByRole("link", { name: "Review (1 waiting)" })).toBeInTheDocument();
  expect(screen.queryByRole("heading", { name: "Pork Ragu" })).not.toBeInTheDocument();
  // The confirmation takes the card's place, and focus moves to it
  expect(screen.getByRole("status")).toHaveFocus();
  expect(screen.getByRole("article", { name: "Smoothie" })).toBeInTheDocument();
});

test("a decision can be undone", async () => {
  goTo("#/review");
  fakeApi(queue());
  render(<App />);
  await screen.findByRole("heading", { name: "Smoothie" });
  await userEvent.click(within(item("Smoothie")).getByRole("button", { name: "Reject" }));
  expect(await screen.findByRole("status")).toHaveTextContent("Rejected “Smoothie”.");
  await userEvent.click(screen.getByRole("button", { name: "Undo" }));
  // Back to waiting on the waiting tab: the full card returns where it was, with focus
  const smoothie = await screen.findByRole("article", { name: "Smoothie" });
  expect(smoothie).toHaveFocus();
  expect(screen.queryByRole("status")).not.toBeInTheDocument();
});

test("moving a decided recipe back can be undone", async () => {
  const recipes = queue();
  recipes[0].review_status = "approved";
  goTo("#/review?status=approved");
  const fetchMock = fakeApi(recipes);
  render(<App />);
  const ragu = await screen.findByRole("article", { name: "Pork Ragu" });
  await userEvent.click(within(ragu).getByRole("button", { name: "Move back to waiting" }));
  expect(await screen.findByRole("status")).toHaveTextContent("Moved back to waiting “Pork Ragu”.");
  await userEvent.click(screen.getByRole("button", { name: "Undo" }));
  expect(await screen.findByRole("article", { name: "Pork Ragu" })).toHaveFocus();
  const posts = fetchMock.mock.calls.filter(([, init]) => init?.method === "POST").map(([, init]) => init!.body);
  expect(posts).toEqual([JSON.stringify({ status: "pending" }), JSON.stringify({ status: "approved" })]);
});

test("show parsed values applies to one recipe at a time", async () => {
  goTo("#/review");
  fakeApi(queue());
  render(<App />);
  const ragu = await screen.findByRole("article", { name: "Pork Ragu" });
  await userEvent.click(within(ragu).getByRole("checkbox", { name: "Show parsed values" }));
  expect(within(ragu).getByRole("checkbox", { name: "Show parsed values" })).toBeChecked();
  expect(within(item("Smoothie")).getByRole("checkbox", { name: "Show parsed values" })).not.toBeChecked();
});

test("decided recipes are listed by tab and can be moved back", async () => {
  const recipes = queue();
  recipes[0].review_status = "approved";
  goTo("#/review?status=approved");
  const fetchMock = fakeApi(recipes);
  render(<App />);
  const ragu = await screen.findByRole("article", { name: "Pork Ragu" });
  expect(screen.getByRole("link", { name: "Approved" })).toHaveAttribute("aria-current", "page");
  expect(within(ragu).queryByRole("button", { name: "Approve" })).not.toBeInTheDocument();
  expect(within(ragu).getByRole("button", { name: "Move back to waiting" })).toBeInTheDocument();
  expect(requestedUrls(fetchMock)).toContain("/api/review?status=approved");
});

test("an empty queue says so", async () => {
  goTo("#/review");
  fakeApi([fakeRecipe(3, "Noodles")]);
  render(<App />);
  expect(await screen.findByText(/Nothing is waiting/)).toBeInTheDocument();
});

test("a failed decision is reported and nothing is removed", async () => {
  goTo("#/review");
  const fetchMock = fakeApi(queue());
  render(<App />);
  await screen.findByRole("heading", { name: "Pork Ragu" });
  const real = fetchMock.getMockImplementation()!;
  fetchMock.mockImplementation((input, init) =>
    init?.method === "POST"
      ? Promise.resolve(new Response(JSON.stringify({ detail: "recipe 1 wasn't flagged" }), { status: 409 }))
      : real(input, init),
  );
  await userEvent.click(within(item("Pork Ragu")).getByRole("button", { name: "Approve" }));
  // Reported on the card itself, not at the top of the page
  expect(await within(item("Pork Ragu")).findByRole("alert")).toHaveTextContent("recipe 1 wasn't flagged");
  expect(screen.getByRole("heading", { name: "Pork Ragu" })).toBeInTheDocument();
});
