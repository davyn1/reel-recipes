// A fake backend for page tests: answers fetch() from made-up recipes, like the backend would.
import { vi } from "vitest";

import type { Ingredient, Recipe, RecipeSummary, ReviewStatus } from "../api";

const amount = (text: string | null, min: number | null = null, max = min) => ({ text, min, max });

export function ingredient(item: string, quantity: string | null, unit: string | null, extra: Partial<Ingredient> = {}): Ingredient {
  const n = quantity === null ? null : Number(quantity);
  return {
    position: 0,
    item,
    item_normalized: item.toLowerCase(),
    quantity: amount(quantity, Number.isNaN(n) ? null : n),
    unit,
    unit_normalized: unit,
    notes: null,
    ...extra,
  };
}

export function fakeRecipe(id: number, title: string, extra: Partial<Recipe> = {}): Recipe {
  const ingredients = (extra.ingredients ?? [ingredient("Garlic", "4", "cloves", { unit_normalized: "clove" })]).map(
    (i, position) => ({ ...i, position }),
  );
  return {
    id,
    title,
    creator: "fake_cook",
    reel_url: `https://www.instagram.com/reel/FAKE${id}/`,
    source: "caption",
    servings: amount("2", 2),
    prep_minutes: amount("10", 10),
    cook_minutes: amount("1h 30m", 90),
    steps: ["Chop.", "Cook."],
    tags: [{ tag: "Quick", normalized: "quick" }],
    flags: [],
    review_status: null,
    review_reason: null,
    ...extra,
    ingredients,
  };
}

const summary = (r: Recipe): RecipeSummary => ({
  id: r.id,
  title: r.title,
  creator: r.creator,
  reel_url: r.reel_url,
  tags: r.tags,
  ingredient_count: r.ingredients.length,
  review_status: r.review_status,
});

const json = (body: unknown, status = 200) =>
  Promise.resolve(new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }));

/** Install a fake fetch over `recipes`. Returns the mock, to inspect calls. */
export function fakeApi(recipes: Recipe[]) {
  const visible = (r: Recipe) => r.review_status === null || r.review_status === "approved";
  const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(String(input), "http://test");
    const path = url.pathname;
    if (path === "/api/recipes") {
      const q = (url.searchParams.get("q") ?? "").toLowerCase();
      const page = Number(url.searchParams.get("page") ?? 1);
      const size = Number(url.searchParams.get("page_size") ?? 20);
      const found = recipes
        .filter(visible)
        .filter((r) => !q || (r.title ?? "").toLowerCase().includes(q) || r.ingredients.some((i) => i.item_normalized?.includes(q)));
      return json({
        items: found.slice((page - 1) * size, page * size).map(summary),
        total: found.length,
        page,
        page_size: size,
        pages: Math.ceil(found.length / size),
      });
    }
    const one = path.match(/^\/api\/recipes\/(\d+)$/);
    if (one) {
      const r = recipes.find((x) => x.id === Number(one[1]));
      return r && visible(r) ? json(r) : json({ detail: `no recipe ${one[1]}` }, 404);
    }
    if (path === "/api/review" && (!init?.method || init.method === "GET")) {
      const status = url.searchParams.get("status") ?? "pending";
      const items = recipes.filter((r) => r.review_status === status);
      return json({ items, total: items.length });
    }
    const decision = path.match(/^\/api\/review\/(\d+)$/);
    if (decision && init?.method === "POST") {
      const r = recipes.find((x) => x.id === Number(decision[1]));
      if (!r) return json({ detail: "no recipe" }, 404);
      r.review_status = (JSON.parse(String(init.body)) as { status: ReviewStatus }).status;
      return json(r);
    }
    return json({ detail: "Not Found" }, 404);
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

/** Point the app at a route before rendering it. */
export function goTo(hash: string) {
  window.history.replaceState(null, "", `/${hash}`);
}

export const requestedUrls = (fetchMock: ReturnType<typeof fakeApi>) => fetchMock.mock.calls.map(([u]) => String(u));
