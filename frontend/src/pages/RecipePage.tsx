import { useState } from "react";

import { getRecipe, type Recipe } from "../api";
import IngredientList from "../components/IngredientList";
import { recipeFacts } from "../format";
import { browseHref, reviewHref } from "../routes";
import { useLoad } from "../useLoad";

export function ParsedToggle({ checked, onChange }: { checked: boolean; onChange: (v: boolean) => void }) {
  return (
    <label className="toggle">
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      Show parsed values
    </label>
  );
}

export function RecipeHeader({ recipe, as: Heading = "h1", headingId }: { recipe: Recipe; as?: "h1" | "h2"; headingId?: string }) {
  const facts = recipeFacts(recipe);
  return (
    <>
      <Heading id={headingId}>{recipe.title ?? "Untitled recipe"}</Heading>
      {recipe.creator && <p className="byline">by {recipe.creator}</p>}
      {facts.length > 0 && (
        <ul className="facts">
          {facts.map((f) => (
            <li key={f}>{f}</li>
          ))}
        </ul>
      )}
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

export default function RecipePage({ id }: { id: number }) {
  const result = useLoad((signal) => getRecipe(id, signal), [id]);
  const [showParsed, setShowParsed] = useState(false);

  if (result.state === "loading") return <p className="muted">Loading recipe…</p>;
  if (result.state === "error") {
    if (result.error.status === 404) {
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
    return (
      <div className="notice" role="alert">
        <p className="error">{result.error.message}</p>
        <button type="button" className="secondary" onClick={result.reload}>
          Try again
        </button>
      </div>
    );
  }

  const recipe = result.data;
  return (
    <article>
      <header className="recipe-head">
        <RecipeHeader recipe={recipe} />
        {recipe.tags.length > 0 && (
          <ul className="tags" aria-label="Tags">
            {recipe.tags.map((t) => (
              <li key={t.normalized + t.tag}>{t.tag}</li>
            ))}
          </ul>
        )}
        <a className="reel-link" href={recipe.reel_url} target="_blank" rel="noreferrer">
          Watch the reel on Instagram
        </a>
      </header>
      <div className="recipe-body">
        <section aria-labelledby="ingredients-heading">
          <div className="section-head">
            <h2 id="ingredients-heading">Ingredients</h2>
            <ParsedToggle checked={showParsed} onChange={setShowParsed} />
          </div>
          <IngredientList ingredients={recipe.ingredients} showParsed={showParsed} />
        </section>
        <section aria-labelledby="steps-heading">
          <h2 id="steps-heading">Steps</h2>
          <Steps steps={recipe.steps} />
        </section>
      </div>
    </article>
  );
}
