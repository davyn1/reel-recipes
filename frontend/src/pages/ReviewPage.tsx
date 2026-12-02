import { useState } from "react";

import { ApiError, decide, getReviewQueue, type Recipe, type ReviewStatus } from "../api";
import IngredientList from "../components/IngredientList";
import { recipeHref, reviewHref } from "../routes";
import { useLoad } from "../useLoad";
import { ParsedToggle, RecipeHeader, Steps } from "./RecipePage";

const TABS: { status: ReviewStatus; label: string }[] = [
  { status: "pending", label: "Waiting" },
  { status: "approved", label: "Approved" },
  { status: "rejected", label: "Rejected" },
];

const DONE: Record<ReviewStatus, string> = {
  approved: "Approved",
  rejected: "Rejected",
  pending: "Moved back to waiting",
};

type Note = { recipe: Recipe; status: ReviewStatus } | { error: string };

export default function ReviewPage({ status, onDecided }: { status: ReviewStatus; onDecided: () => void }) {
  const result = useLoad((signal) => getReviewQueue(status, signal), [status]);
  const [note, setNote] = useState<Note | null>(null);
  const [busy, setBusy] = useState<number | null>(null);
  const [showParsed, setShowParsed] = useState(false);

  async function apply(recipe: Recipe, next: ReviewStatus) {
    setBusy(recipe.id);
    try {
      await decide(recipe.id, next);
      setNote({ recipe, status: next });
      onDecided();
      result.reload();
    } catch (e) {
      setNote({ error: e instanceof ApiError ? e.message : String(e) });
    } finally {
      setBusy(null);
    }
  }

  return (
    <>
      <div className="review-intro">
        <h1>Review</h1>
        <p>
          The importer holds back recipes Muse may have read badly: no ingredients, no steps, most quantities missing,
          or servings and times it couldn't read. Check each against its reel, then approve it into your recipes or
          reject it.
        </p>
      </div>
      <ul className="status-tabs">
        {TABS.map((t) => (
          <li key={t.status}>
            <a href={reviewHref(t.status)} aria-current={t.status === status ? "page" : undefined}>
              {t.label}
            </a>
          </li>
        ))}
      </ul>

      {note && "error" in note && (
        <p className="status-note error" role="alert">
          {note.error}
        </p>
      )}
      {note && "recipe" in note && (
        <p className="status-note" role="status">
          {DONE[note.status]} “{note.recipe.title ?? "Untitled recipe"}”.{" "}
          {note.status === "approved" && <a href={recipeHref(note.recipe.id)}>Open it</a>}{" "}
          {note.status !== "pending" && (
            <button type="button" className="link" onClick={() => apply(note.recipe, "pending")}>
              Undo
            </button>
          )}
        </p>
      )}

      {result.state === "loading" && <p className="muted">Loading the review queue…</p>}
      {result.state === "error" && (
        <div className="notice" role="alert">
          <p className="error">{result.error.message}</p>
          <button type="button" className="secondary" onClick={result.reload}>
            Try again
          </button>
        </div>
      )}
      {result.state === "ready" && result.data.total === 0 && (
        <p className="notice">
          {status === "pending"
            ? "Nothing is waiting. Recipes the importer flags will show up here after the next import."
            : `No ${status} recipes.`}
        </p>
      )}
      {result.state === "ready" &&
        result.data.items.map((recipe) => (
          <article className="review-item" key={recipe.id} aria-labelledby={`review-${recipe.id}`}>
            <RecipeHeader recipe={recipe} as="h2" headingId={`review-${recipe.id}`} />
            <p className="reason">
              <strong>Held back because </strong>
              {recipe.review_reason}.
            </p>
            <div className="review-columns">
              <section>
                <div className="section-head">
                  <h3>Ingredients</h3>
                  <ParsedToggle checked={showParsed} onChange={setShowParsed} />
                </div>
                <IngredientList ingredients={recipe.ingredients} showParsed={showParsed} />
              </section>
              <section>
                <h3>Steps</h3>
                <Steps steps={recipe.steps} />
                <a className="reel-link" href={recipe.reel_url} target="_blank" rel="noreferrer">
                  Check it against the reel
                </a>
              </section>
            </div>
            <div className="actions">
              {recipe.review_status !== "approved" && (
                <button type="button" className="primary" disabled={busy !== null} onClick={() => apply(recipe, "approved")}>
                  Approve
                </button>
              )}
              {recipe.review_status !== "rejected" && (
                <button type="button" className="secondary" disabled={busy !== null} onClick={() => apply(recipe, "rejected")}>
                  Reject
                </button>
              )}
              {recipe.review_status !== "pending" && (
                <button type="button" className="secondary" disabled={busy !== null} onClick={() => apply(recipe, "pending")}>
                  Move back to waiting
                </button>
              )}
            </div>
          </article>
        ))}
    </>
  );
}
