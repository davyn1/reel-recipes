import { useEffect, useState } from "react";

import { listRecipes } from "../api";
import { plural } from "../format";
import { browseHref, recipeHref, replaceRoute } from "../routes";
import { useLoad } from "../useLoad";

export const PAGE_SIZE = 20;
const TYPING_PAUSE_MS = 250;

export default function BrowsePage({ q, page }: { q: string; page: number }) {
  const [text, setText] = useState(q);

  // Keep the box in step when the route changes from outside (back button, a link).
  useEffect(() => {
    setText(q);
  }, [q]);

  // Search once typing pauses; the query lives in the URL, so a search can be reloaded or shared.
  useEffect(() => {
    if (text.trim() === q) return;
    const timer = window.setTimeout(() => replaceRoute(browseHref(text.trim())), TYPING_PAUSE_MS);
    return () => window.clearTimeout(timer);
  }, [text, q]);

  const result = useLoad((signal) => listRecipes({ q, page, pageSize: PAGE_SIZE }, signal), [q, page]);

  return (
    <>
      <form className="search" role="search" onSubmit={(e) => {
        e.preventDefault();
        replaceRoute(browseHref(text.trim()));
      }}>
        <label htmlFor="search">Find a recipe</label>
        <input
          id="search"
          type="search"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="A dish or an ingredient, like burrata or chipotle"
          autoComplete="off"
          maxLength={200}
        />
      </form>

      {result.state === "error" && (
        <div className="notice" role="alert">
          <p className="error">{result.error.message}</p>
          <button type="button" className="secondary" onClick={result.reload}>
            Try again
          </button>
        </div>
      )}
      {result.state === "loading" && <p className="muted">Loading recipes…</p>}
      {result.state === "ready" && <Results q={q} page={page} data={result.data} />}
    </>
  );
}

function Results({ q, page, data }: { q: string; page: number; data: Awaited<ReturnType<typeof listRecipes>> }) {
  if (data.total === 0) {
    return q ? (
      <div className="notice">
        <p>
          No recipe has “{q}” in its title or ingredients. Try part of the word, like “tomato” for cherry tomatoes,
          or <a href={browseHref("")}>show all recipes</a>.
        </p>
      </div>
    ) : (
      <div className="notice">
        <h1>No recipes yet</h1>
        <p>
          Put a Muse export in <code>data/</code> and run <code>python -m app.importer.run</code> from{" "}
          <code>backend/</code>. Recipes that need a check first wait in <a href="#/review">Review</a>.
        </p>
      </div>
    );
  }
  if (data.items.length === 0) {
    return (
      <div className="notice">
        <p>
          There is no page {page}. <a href={browseHref(q)}>Go to the first page</a>.
        </p>
      </div>
    );
  }
  return (
    <>
      <p className="result-count" aria-live="polite">
        {q ? `${plural(data.total, "recipe")} with “${q}”` : plural(data.total, "recipe")}
      </p>
      <ul className="recipe-list">
        {data.items.map((r) => (
          <li key={r.id}>
            <h2>
              <a href={recipeHref(r.id)}>{r.title ?? "Untitled recipe"}</a>
            </h2>
            <p className="byline">
              {[r.creator && `by ${r.creator}`, plural(r.ingredient_count, "ingredient")].filter(Boolean).join(", ")}
            </p>
            {r.tags.length > 0 && (
              <ul className="tags" aria-label="Tags">
                {r.tags.map((t) => (
                  <li key={t.normalized + t.tag}>{t.tag}</li>
                ))}
              </ul>
            )}
          </li>
        ))}
      </ul>
      {data.pages > 1 && (
        <nav className="pager" aria-label="Pages">
          <span className="muted">
            Page {data.page} of {data.pages}
          </span>
          {page > 1 && <a href={browseHref(q, page - 1)}>Previous page</a>}
          {page < data.pages && <a href={browseHref(q, page + 1)}>Next page</a>}
        </nav>
      )}
    </>
  );
}
