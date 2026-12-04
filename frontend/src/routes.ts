// Hash routes (as in reel-map): no router dependency, and links work when the page is reloaded.
//   #/             browse      #/?q=tomato&page=2   search
//   #/recipe/9     one recipe  #/recipe/9/cook?step=3   cook mode, on step 3
//   #/review       review queue (#/review?status=approved)

import type { ReviewStatus } from "./api";

export type Route =
  | { name: "browse"; q: string; page: number }
  | { name: "recipe"; id: number }
  | { name: "cook"; id: number; step: number }
  | { name: "review"; status: ReviewStatus }
  | { name: "missing" };

const REVIEW_STATUSES: ReviewStatus[] = ["pending", "approved", "rejected"];

export function parseRoute(hash: string): Route {
  const [path, query = ""] = hash.replace(/^#/, "").split("?", 2);
  const params = new URLSearchParams(query);
  if (path === "" || path === "/") {
    const page = Number.parseInt(params.get("page") ?? "1", 10);
    return { name: "browse", q: params.get("q") ?? "", page: Number.isFinite(page) && page > 0 ? page : 1 };
  }
  const recipe = path.match(/^\/recipe\/(\d+)$/);
  if (recipe) return { name: "recipe", id: Number(recipe[1]) };
  const cook = path.match(/^\/recipe\/(\d+)\/cook$/);
  if (cook) {
    const step = Number.parseInt(params.get("step") ?? "1", 10);
    return { name: "cook", id: Number(cook[1]), step: Number.isFinite(step) && step > 0 ? step : 1 };
  }
  if (path === "/review") {
    const status = params.get("status") as ReviewStatus | null;
    return { name: "review", status: status && REVIEW_STATUSES.includes(status) ? status : "pending" };
  }
  return { name: "missing" };
}

export function browseHref(q: string, page = 1): string {
  const params = new URLSearchParams();
  if (q) params.set("q", q);
  if (page > 1) params.set("page", String(page));
  const qs = params.toString();
  return `#/${qs ? `?${qs}` : ""}`;
}

export const recipeHref = (id: number) => `#/recipe/${id}`;

export const cookHref = (id: number, step = 1) => `#/recipe/${id}/cook${step > 1 ? `?step=${step}` : ""}`;

export const reviewHref = (status: ReviewStatus = "pending") =>
  status === "pending" ? "#/review" : `#/review?status=${status}`;

export const ROUTE_CHANGED = "routechange";

/** Change the route without a new history entry (typing in the search box). */
export function replaceRoute(hash: string): void {
  if (window.location.hash === hash) return;
  window.history.replaceState(null, "", hash);
  window.dispatchEvent(new Event(ROUTE_CHANGED));
}
