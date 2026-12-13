import { listRecipes, type Page } from "../api";
import { plural } from "../format";
import { browseHref, recipeHref } from "../routes";
import { useLoad } from "../useLoad";
import { useTitle } from "../useTitle";

export const PAGE_SIZE = 20;

export default function BrowsePage({ q, page }: { q: string; page: number }) {
  const result = useLoad((signal) => listRecipes({ q, page, pageSize: PAGE_SIZE }, signal), [q, page]);
  useTitle([q.trim() && `Recipes with “${q.trim()}”`, page > 1 && `page ${page}`].filter(Boolean).join(", ") || null);

  if (result.state === "error") {
    return (
      <div className="notice" role="alert">
        <p className="error">{result.error.message}</p>
        <button type="button" className="button secondary" onClick={result.reload}>
          Try again
        </button>
      </div>
    );
  }
  if (result.state === "loading") return <p className="loading">Loading recipes…</p>;
  return <Results q={q} page={page} data={result.data} />;
}

function Results({ q, page, data }: { q: string; page: number; data: Page }) {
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
      <ul className="recipe-tiles">
        {data.items.map((r) => (
          <li key={r.id} className="recipe-tile">
            <h2>
              <a href={recipeHref(r.id)}>{r.title ?? "Untitled recipe"}</a>
            </h2>
            <p className="byline">{r.creator ? `by ${r.creator}` : "Creator not given"}</p>
            {/* Plain words, read the same by eye and screen reader: "7 ingredients" */}
            <p className={r.ingredient_count ? "ingredient-count" : "ingredient-count empty-tile"}>
              {r.ingredient_count ? (
                <>
                  <strong>{r.ingredient_count}</strong> {r.ingredient_count === 1 ? "ingredient" : "ingredients"}
                </>
              ) : (
                "No ingredients"
              )}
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
          {page > 1 && (
            <a className="button secondary" href={browseHref(q, page - 1)}>
              Previous page
            </a>
          )}
          {page < data.pages && (
            <a className="button secondary" href={browseHref(q, page + 1)}>
              Next page
            </a>
          )}
        </nav>
      )}
    </>
  );
}
