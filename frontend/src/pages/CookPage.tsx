import { ChevronLeft, ChevronRight, ExternalLink, X } from "lucide-react";
import { useEffect, useRef, type PointerEvent } from "react";

import { getRecipe, recipesFromReel, type Recipe } from "../api";
import { AmountTile, isExcused } from "../components/IngredientList";
import { ingredientsInStep, recipesInStep } from "../format";
import { cookHref, recipeHref, replaceRoute } from "../routes";
import { useLoad } from "../useLoad";
import { useTitle } from "../useTitle";
import { useWakeLock } from "../useWakeLock";
import { NotInCollection, ReelLink, pageTitle } from "./RecipePage";

const SWIPE_PX = 60;

/** Cook mode: one step at a time, big enough to read from the stove. `step` runs past the last
 * step by one, for the finished screen. Moving between steps replaces the URL, so the back button
 * leaves cook mode instead of walking back through every step. */
export default function CookPage({ id, step }: { id: number; step: number }) {
  const result = useLoad((signal) => getRecipe(id, signal), [id]);
  useTitle(pageTitle(result, (r) => `Cooking ${r.title ?? "an untitled recipe"}`));

  if (result.state === "loading") {
    return (
      <div className="cook">
        <p className="cook-loading">Loading recipe…</p>
      </div>
    );
  }
  if (result.state === "error") {
    return (
      <main className="cook-fallback" id="main">
        {result.error.status === 404 ? (
          <NotInCollection />
        ) : (
          <div className="notice" role="alert">
            <p className="error">{result.error.message}</p>
            <button type="button" className="button secondary" onClick={result.reload}>
              Try again
            </button>
          </div>
        )}
      </main>
    );
  }
  return <Cooking recipe={result.data} step={step} />;
}

function Cooking({ recipe, step }: { recipe: Recipe; step: number }) {
  const awake = useWakeLock();
  const total = recipe.steps.length;
  const current = Math.min(step, total + 1); // past the end: finished
  const finished = total > 0 && current > total;
  const go = (n: number) => replaceRoute(cookHref(recipe.id, Math.max(1, Math.min(n, total + 1))));

  // Arrow keys step through, for a keyboard or a page-turner pedal.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.altKey || e.ctrlKey || e.metaKey) return;
      if (e.key === "ArrowRight") go(current + 1);
      if (e.key === "ArrowLeft") go(current - 1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  // A swipe across the step, for a floury hand that can't aim at a button.
  const start = useRef<{ x: number; y: number } | null>(null);
  const onPointerDown = (e: PointerEvent) => {
    start.current = e.pointerType === "mouse" ? null : { x: e.clientX, y: e.clientY };
  };
  const onPointerUp = (e: PointerEvent) => {
    if (!start.current) return;
    const dx = e.clientX - start.current.x;
    const dy = e.clientY - start.current.y;
    start.current = null;
    if (Math.abs(dx) > SWIPE_PX && Math.abs(dx) > Math.abs(dy) * 1.5) go(dx < 0 ? current + 1 : current - 1);
  };

  const title = recipe.title ?? "Untitled recipe";
  const text = recipe.steps[current - 1];
  const named = text ? ingredientsInStep(text, recipe.ingredients) : [];
  // Other recipes from this reel that the step uses ("brush with the glaze"): one tap to see how
  // to make it. Loaded once; if the lookup fails, the step simply shows no link.
  const sameReel = useLoad((signal) => recipesFromReel(recipe.reel_url, recipe.id, signal), [recipe.reel_url, recipe.id]);
  const usedHere = text && sameReel.state === "ready" ? recipesInStep(text, sameReel.data) : [];

  return (
    <div className="cook">
      <header className="cook-top">
        <div className="cook-title">
          <h1>{title}</h1>
          {awake && <p className="cook-awake">Screen stays on</p>}
        </div>
        <a className="cook-close" href={recipeHref(recipe.id)} aria-label="Leave cook mode">
          <X size={26} strokeWidth={2.5} aria-hidden="true" />
        </a>
      </header>

      {total > 0 && (
        <nav className="step-tiles" aria-label="Steps">
          <ol>
            {recipe.steps.map((_, i) => {
              const n = i + 1;
              const state = n < current ? "done" : n === current ? "current" : "todo";
              return (
                <li key={n}>
                  <button
                    type="button"
                    className={`step-tile ${state}`}
                    aria-current={state === "current" ? "step" : undefined}
                    aria-label={`Step ${n}${state === "done" ? ", done" : ""}`}
                    onClick={() => go(n)}
                  >
                    {n}
                  </button>
                </li>
              );
            })}
          </ol>
        </nav>
      )}

      <main className="cook-main" id="main" aria-live="polite" onPointerDown={onPointerDown} onPointerUp={onPointerUp}>
        {total === 0 ? (
          <NoSteps recipe={recipe} />
        ) : finished ? (
          <div className="cook-step cook-done">
            <p className="cook-text">{total === 1 ? "That was the only step." : `All ${total} steps done.`} Enjoy it.</p>
            <ReelLink href={recipe.reel_url} />
          </div>
        ) : (
          <div className="cook-step" key={current}>
            <p className="visually-hidden">
              Step {current} of {total}
            </p>
            <p className="cook-text">{text}</p>
            {named.length > 0 && (
              <section className="cook-named" aria-label="Ingredients in this step">
                <ul>
                  {named.map((i) => (
                    <li key={i.position} className={isExcused(i) ? "excused" : undefined}>
                      <AmountTile ingredient={i} />
                      <span className="cook-item">
                        {i.item}
                        {i.notes && <span className="notes"> {i.notes}</span>}
                      </span>
                    </li>
                  ))}
                </ul>
              </section>
            )}
            {usedHere.length > 0 && (
              <p className="same-reel cook-same-reel">
                Also in this reel:{" "}
                {usedHere.map((r, i) => (
                  <span key={r.id}>
                    {i > 0 && ", "}
                    <a href={recipeHref(r.id)}>{r.title ?? "Untitled recipe"}</a>
                  </span>
                ))}
              </p>
            )}
          </div>
        )}
      </main>

      {finished && (
        <footer className="cook-controls even">
          <button type="button" className="cook-back" onClick={() => go(1)}>
            Start again
          </button>
          <a className="cook-next" href={recipeHref(recipe.id)}>
            Back to recipe
          </a>
        </footer>
      )}

      {total > 0 && !finished && (
        <div className="cook-dock">
          <details className="cook-all">
            <summary>All ingredients ({recipe.ingredients.length})</summary>
            <AllIngredients recipe={recipe} />
          </details>
          <footer className="cook-controls">
            <button type="button" className="cook-back" onClick={() => go(current - 1)} disabled={current === 1}>
              <ChevronLeft size={24} strokeWidth={2.5} aria-hidden="true" />
              Back
            </button>
            <button type="button" className="cook-next" onClick={() => go(current + 1)}>
              {current === total ? "Finish" : "Next step"}
              <ChevronRight size={24} strokeWidth={2.5} aria-hidden="true" />
            </button>
          </footer>
        </div>
      )}
    </div>
  );
}

function AllIngredients({ recipe }: { recipe: Recipe }) {
  if (recipe.ingredients.length === 0) return <p>Muse found no ingredients for this recipe.</p>;
  return (
    <ul className="cook-ingredients">
      {recipe.ingredients.map((i) => (
        <li key={i.position}>
          <AmountTile ingredient={i} />
          <span className="cook-item">
            {i.item ?? "No name given"}
            {i.notes && <span className="notes"> {i.notes}</span>}
          </span>
        </li>
      ))}
    </ul>
  );
}

function NoSteps({ recipe }: { recipe: Recipe }) {
  return (
    <div className="cook-step">
      <p className="cook-text">Muse found no steps for this recipe.</p>
      <p className="cook-hint">Follow the reel instead; the ingredients are below.</p>
      <a className="cook-next" href={recipe.reel_url} target="_blank" rel="noreferrer">
        <ExternalLink size={20} strokeWidth={2.5} aria-hidden="true" />
        Open the reel
      </a>
      <AllIngredients recipe={recipe} />
    </div>
  );
}
