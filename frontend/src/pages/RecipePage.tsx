import { CookingPot, ExternalLink } from "lucide-react";
import { useState } from "react";

import { getRecipe, recipesFromReel, type Amount, type Recipe } from "../api";
import IngredientList from "../components/IngredientList";
import { formatMinutes, formatRange } from "../format";
import { type ReviewField } from "../reviewFields";
import { browseHref, cookHref, recipeHref, reviewHref } from "../routes";
import { useLoad, type Load } from "../useLoad";
import { useTitle } from "../useTitle";

export function ParsedToggle({ checked, onChange }: { checked: boolean; onChange: (v: boolean) => void }) {
  return (
    <label className="toggle">
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      Show parsed values
    </label>
  );
}

/** What a review card points at: the reason it was held back is about this. */
export function CheckThis() {
  return (
    <span className="check-this">
      Check<span className="check-this-rest"> this</span>
    </span>
  );
}

/** Servings, prep and cook, each on its own tile; an empty tile says what Muse didn't state. On a
    review card, a tile the reason is about says "Check this". */
export function FactTiles({ recipe, flagged }: { recipe: Recipe; flagged?: Set<ReviewField> }) {
  const facts: { field: ReviewField; label: string; value: string | null }[] = [
    { field: "servings", label: "Servings", value: servings(recipe.servings) },
    { field: "prep", label: "Prep", value: formatMinutes(recipe.prep_minutes) },
    { field: "cook", label: "Cook", value: formatMinutes(recipe.cook_minutes) },
  ];
  return (
    <dl className="fact-tiles">
      {facts.map((f) => {
        const flag = flagged?.has(f.field);
        return (
          <div key={f.label} className={["fact", !f.value && "empty-tile", flag && "flagged"].filter(Boolean).join(" ")}>
            <dt>{f.label}</dt>
            <dd>
              {f.value ?? "Not stated"}
              {flag && <CheckThis />}
            </dd>
          </div>
        );
      })}
    </dl>
  );
}

function servings(a: Amount): string | null {
  if (a.text === null) return null;
  return a.min === null ? a.text : formatRange(a);
}

export function RecipeHeader({ recipe, as: Heading = "h1", headingId }: { recipe: Recipe; as?: "h1" | "h2"; headingId?: string }) {
  return (
    <>
      <Heading id={headingId}>{recipe.title ?? "Untitled recipe"}</Heading>
      <p className="byline">{recipe.creator ? `by ${recipe.creator}` : "Creator not given"}</p>
    </>
  );
}

export function Steps({ steps }: { steps: string[] }) {
  if (steps.length === 0) return <p className="muted">Muse found no steps for this recipe.</p>;
  return (
    <ol className="steps">
      {steps.map((s, i) => (
        <li key={i}>{s}</li>
      ))}
    </ol>
  );
}

export function ReelLink({ href, children = "Open the reel" }: { href: string; children?: string }) {
  return (
    <a className="button secondary" href={href} target="_blank" rel="noreferrer">
      <ExternalLink size={18} strokeWidth={2.25} aria-hidden="true" />
      {children}
    </a>
  );
}

/** Links to the other recipes from this reel, which often belong together (a dish and its glaze).
    Shows nothing while loading, when there are none, or if the lookup fails: it's extra. */
function SameReel({ recipe }: { recipe: Recipe }) {
  const others = useLoad((signal) => recipesFromReel(recipe.reel_url, recipe.id, signal), [recipe.reel_url, recipe.id]);
  if (others.state !== "ready" || others.data.length === 0) return null;
  return (
    <p className="same-reel">
      Also in this reel:{" "}
      {others.data.map((r, i) => (
        <span key={r.id}>
          {i > 0 && ", "}
          <a href={recipeHref(r.id)}>{r.title ?? "Untitled recipe"}</a>
        </span>
      ))}
    </p>
  );
}

/** A recipe page's tab title: the dish once loaded, or what went wrong. */
export function pageTitle(result: Load<Recipe>, ready: (r: Recipe) => string): string | null {
  if (result.state === "ready") return ready(result.data);
  if (result.state === "error") return result.error.status === 404 ? "Not in your collection" : "Couldn't load the recipe";
  return null;
}

export function NotInCollection() {
  return (
    <div className="notice">
      <h1>This recipe isn't in your collection</h1>
      <p>
        It may be waiting in <a href={reviewHref()}>Review</a>, or it was rejected there.{" "}
        <a href={browseHref("")}>Back to your recipes</a>
      </p>
    </div>
  );
}

export default function RecipePage({ id }: { id: number }) {
  const result = useLoad((signal) => getRecipe(id, signal), [id]);
  useTitle(pageTitle(result, (r) => r.title ?? "Untitled recipe"));
  const [showParsed, setShowParsed] = useState(false);

  if (result.state === "loading") return <p className="loading">Loading recipe…</p>;
  if (result.state === "error") {
    if (result.error.status === 404) return <NotInCollection />;
    return (
      <div className="notice" role="alert">
        <p className="error">{result.error.message}</p>
        <button type="button" className="button secondary" onClick={result.reload}>
          Try again
        </button>
      </div>
    );
  }

  const recipe = result.data;
  return (
    <article className="recipe">
      <header className="recipe-head">
        <RecipeHeader recipe={recipe} />
        <FactTiles recipe={recipe} />
        <div className="recipe-actions">
          {recipe.steps.length > 0 && (
            <a className="button primary" href={cookHref(recipe.id)}>
              <CookingPot size={20} strokeWidth={2.25} aria-hidden="true" />
              Start cooking
            </a>
          )}
          <ReelLink href={recipe.reel_url} />
        </div>
        <SameReel recipe={recipe} />
        {recipe.tags.length > 0 && (
          <ul className="tags" aria-label="Tags">
            {recipe.tags.map((t) => (
              <li key={t.normalized + t.tag}>{t.tag}</li>
            ))}
          </ul>
        )}
      </header>
      <div className="recipe-body">
        <section className="panel" aria-labelledby="ingredients-heading">
          <div className="section-head">
            <h2 id="ingredients-heading">Ingredients</h2>
            <ParsedToggle checked={showParsed} onChange={setShowParsed} />
          </div>
          <IngredientList ingredients={recipe.ingredients} showParsed={showParsed} />
        </section>
        <section className="panel" aria-labelledby="steps-heading">
          <h2 id="steps-heading">Steps</h2>
          <Steps steps={recipe.steps} />
        </section>
      </div>
    </article>
  );
}
