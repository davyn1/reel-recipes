import { Ban, Check, Undo2 } from "lucide-react";
import { useEffect, useState } from "react";

import { ApiError, decide, getReviewQueue, type Recipe, type ReviewStatus } from "../api";
import IngredientList from "../components/IngredientList";
import { reviewFields, shortReasons } from "../reviewFields";
import { recipeHref, reviewHref } from "../routes";
import { useLoad } from "../useLoad";
import { useTitle } from "../useTitle";
import { CheckThis, FactTiles, ParsedToggle, ReelLink, RecipeHeader, Steps } from "./RecipePage";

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

/** A recipe decided on this visit: what it became, and what Undo puts it back to. */
type Decided = { status: ReviewStatus; was: ReviewStatus };

const without = <T,>(map: Record<number, T>, id: number) => {
  const next = { ...map };
  delete next[id];
  return next;
};

export default function ReviewPage({ status, onDecided }: { status: ReviewStatus; onDecided: () => void }) {
  const result = useLoad((signal) => getReviewQueue(status, signal), [status]);
  useTitle(status === "pending" ? "Review" : `Review: ${status}`);
  // A decided recipe stays where it was, as a short row with Undo, until you change tabs: the
  // confirmation is where you acted, not at the top of a long page.
  const [decided, setDecided] = useState<Record<number, Decided>>({});
  const [errors, setErrors] = useState<Record<number, string>>({});
  const [parsed, setParsed] = useState<Record<number, boolean>>({});
  const [busy, setBusy] = useState<number | null>(null);
  const [focus, setFocus] = useState<string | null>(null);

  useEffect(() => {
    setDecided({});
    setErrors({});
    setParsed({});
  }, [status]);

  // The button you pressed is gone once the card changes, so focus follows the card.
  useEffect(() => {
    if (focus === null) return;
    document.getElementById(focus)?.focus();
    setFocus(null);
  }, [focus]);

  async function apply(recipe: Recipe, next: ReviewStatus, was: ReviewStatus) {
    setBusy(recipe.id);
    setErrors((e) => without(e, recipe.id));
    try {
      await decide(recipe.id, next);
      onDecided();
      const back = next === status; // undone: the full card returns to this tab
      setDecided((d) => (back ? without(d, recipe.id) : { ...d, [recipe.id]: { status: next, was } }));
      setFocus(back ? `card-${recipe.id}` : `decided-${recipe.id}`);
    } catch (e) {
      const why = e instanceof ApiError ? e.message : String(e);
      setErrors((errs) => ({ ...errs, [recipe.id]: `Couldn't save that: ${why}. Nothing changed, so you can try again.` }));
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

      {result.state === "loading" && <p className="loading">Loading the review queue…</p>}
      {result.state === "error" && (
        <div className="notice" role="alert">
          <p className="error">Couldn't load the review queue: {result.error.message}</p>
          <button type="button" className="button secondary" onClick={result.reload}>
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
        result.data.items.map((recipe) => {
          const d = decided[recipe.id];
          const error = errors[recipe.id];
          const flagged = reviewFields(recipe.review_reason);
          const short = shortReasons(recipe);
          // Each decision button is described by the dish, then the short reason.
          const describedBy = [`review-${recipe.id}`, short.length > 0 && `reason-${recipe.id}`].filter(Boolean).join(" ");
          const title = recipe.title ?? "Untitled recipe";
          if (d) {
            return (
              <div className={`decided ${d.status}`} id={`decided-${recipe.id}`} tabIndex={-1} role="status" key={recipe.id}>
                <p>
                  {DONE[d.status]} “{title}”.
                </p>
                <div className="decided-actions">
                  {d.status === "approved" && <a href={recipeHref(recipe.id)}>Open it</a>}
                  <button
                    type="button"
                    className="link-button"
                    disabled={busy !== null}
                    onClick={() => apply(recipe, d.was, d.status)}
                  >
                    Undo
                  </button>
                </div>
                {error && (
                  <p className="error" role="alert">
                    {error}
                  </p>
                )}
              </div>
            );
          }
          return (
            <article
              className={`review-item ${status}`}
              id={`card-${recipe.id}`}
              tabIndex={-1}
              key={recipe.id}
              aria-labelledby={`review-${recipe.id}`}
            >
              <header className="review-head">
                <RecipeHeader recipe={recipe} as="h2" headingId={`review-${recipe.id}`} />
                <p className="reason">
                  <strong>Held back because </strong>
                  {recipe.review_reason}.
                </p>
                <FactTiles recipe={recipe} flagged={flagged} />
              </header>
              <div className="review-columns">
                <section className={flagged.has("ingredients") ? "flagged" : undefined}>
                  <div className="section-head">
                    <div className="section-title">
                      <h3>Ingredients</h3>
                      {flagged.has("ingredients") && <CheckThis />}
                    </div>
                    <ParsedToggle
                      checked={parsed[recipe.id] ?? false}
                      onChange={(v) => setParsed((p) => ({ ...p, [recipe.id]: v }))}
                    />
                  </div>
                  <IngredientList ingredients={recipe.ingredients} showParsed={parsed[recipe.id] ?? false} />
                </section>
                <section className={flagged.has("steps") ? "flagged" : undefined}>
                  <div className="section-title">
                    <h3>Steps</h3>
                    {flagged.has("steps") && <CheckThis />}
                  </div>
                  <Steps steps={recipe.steps} />
                </section>
              </div>
              {error && (
                <p className="status-note error" role="alert">
                  {error}
                </p>
              )}
              {/* Check first, then decide: the reel link leads in reading and tab order alike. Each
                  decision button is described by the dish name, so "Approve" never stands alone
                  in a list of buttons. */}
              <div className="actions">
                {/* By the buttons the reason at the top has long scrolled away on a phone: repeat
                    it in a few words where the decision is made. */}
                {short.length > 0 && (
                  <p className="reason-short" id={`reason-${recipe.id}`}>
                    <strong>Held back:</strong> {short.join(", ")}
                  </p>
                )}
                <ReelLink href={recipe.reel_url}>Check it against the reel</ReelLink>
                <div className="decision">
                  {status !== "approved" && (
                    <button
                      type="button"
                      className="button approve"
                      aria-describedby={describedBy}
                      disabled={busy !== null}
                      onClick={() => apply(recipe, "approved", status)}
                    >
                      <Check size={20} strokeWidth={2.5} aria-hidden="true" />
                      Approve
                    </button>
                  )}
                  {status !== "rejected" && (
                    <button
                      type="button"
                      className="button reject"
                      aria-describedby={describedBy}
                      disabled={busy !== null}
                      onClick={() => apply(recipe, "rejected", status)}
                    >
                      <Ban size={20} strokeWidth={2.25} aria-hidden="true" />
                      Reject
                    </button>
                  )}
                  {status !== "pending" && (
                    <button
                      type="button"
                      className="button secondary"
                      aria-describedby={describedBy}
                      disabled={busy !== null}
                      onClick={() => apply(recipe, "pending", status)}
                    >
                      <Undo2 size={20} strokeWidth={2.25} aria-hidden="true" />
                      Move back to waiting
                    </button>
                  )}
                </div>
              </div>
            </article>
          );
        })}
    </>
  );
}
