// Types mirror backend/app/api/schemas.py. Every normalized value arrives next to its original.

export interface Amount {
  text: string | null; // as Muse gave it: "1 1/2", "6-7", "a pinch"
  min: number | null; // null when the text couldn't be read as a number
  max: number | null;
}

export interface Tag {
  tag: string; // as written, for display
  normalized: string;
}

export interface RecipeSummary {
  id: number;
  title: string | null;
  creator: string | null;
  reel_url: string;
  tags: Tag[];
  ingredient_count: number;
  review_status: ReviewStatus | null;
}

export interface Page {
  items: RecipeSummary[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface Ingredient {
  position: number;
  item: string | null;
  item_normalized: string | null;
  quantity: Amount;
  unit: string | null;
  unit_normalized: string | null;
  notes: string | null;
}

export type ReviewStatus = "pending" | "approved" | "rejected";

export interface Recipe {
  id: number;
  title: string | null;
  creator: string | null;
  reel_url: string;
  source: string | null;
  servings: Amount;
  prep_minutes: Amount;
  cook_minutes: Amount;
  ingredients: Ingredient[];
  steps: string[];
  tags: Tag[];
  flags: string[];
  review_status: ReviewStatus | null;
  review_reason: string | null;
}

export interface ReviewQueue {
  items: Recipe[];
  total: number;
}

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number | null, // null: the server couldn't be reached
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, { headers: { "Content-Type": "application/json" }, ...init });
  } catch (e) {
    if (e instanceof DOMException && e.name === "AbortError") throw e;
    throw new ApiError("Can't reach the server. Start the backend on port 8000 and try again.", null);
  }
  if (!res.ok) {
    let detail = `The server answered ${res.status}.`;
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
    } catch {
      // not JSON; keep the status message
    }
    throw new ApiError(detail, res.status);
  }
  return res.json() as Promise<T>;
}

export function listRecipes(params: { q?: string; page?: number; pageSize?: number }, signal?: AbortSignal) {
  const query = new URLSearchParams();
  if (params.q) query.set("q", params.q);
  if (params.page && params.page > 1) query.set("page", String(params.page));
  if (params.pageSize) query.set("page_size", String(params.pageSize));
  const qs = query.toString();
  return request<Page>(`/api/recipes${qs ? `?${qs}` : ""}`, { signal });
}

/** The other recipes from the same reel (a dish and its sauce, say), by title. The API has no
    filter for this, so it pages through the whole collection and matches on the reel URL. */
export async function recipesFromReel(reelUrl: string, exceptId: number, signal?: AbortSignal) {
  const found: RecipeSummary[] = [];
  for (let page = 1, pages = 1; page <= pages; page++) {
    const result = await listRecipes({ page, pageSize: 100 }, signal);
    found.push(...result.items.filter((r) => r.reel_url === reelUrl && r.id !== exceptId));
    pages = result.pages;
  }
  return found;
}

export function getRecipe(id: number, signal?: AbortSignal) {
  return request<Recipe>(`/api/recipes/${id}`, { signal });
}

export function getReviewQueue(status: ReviewStatus = "pending", signal?: AbortSignal) {
  return request<ReviewQueue>(`/api/review?status=${status}`, { signal });
}

export function decide(id: number, status: ReviewStatus) {
  return request<Recipe>(`/api/review/${id}`, { method: "POST", body: JSON.stringify({ status }) });
}
