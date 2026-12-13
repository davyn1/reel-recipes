import type { Ingredient } from "../api";
import { amountText, formatRange } from "../format";

/** How the importer read one ingredient: shown with "Show parsed values", for checking Muse. */
function Parsed({ ingredient: i }: { ingredient: Ingredient }) {
  const parts: string[] = [];
  if (i.quantity.text !== null) {
    const range = formatRange(i.quantity);
    parts.push(range ? `quantity ${range}` : "quantity not read as a number");
  }
  if (i.unit !== null) parts.push(i.unit_normalized ? `unit ${i.unit_normalized}` : "unit not in the unit table");
  parts.push(i.item_normalized ? `searched as “${i.item_normalized}”` : "no item name");
  return <span className="parsed">{parts.join(", ")}</span>;
}

// Notes that make a missing amount expected (the importer's excusing notes): "to taste" salt has
// no amount to state, so its cell stays blank (no dashed frame) instead of saying "Not stated".
const EXCUSED = /\b(to taste|optional|to serve|for serving|garnish)\b/i;

/** No amount, and a note that says why ("to taste"): the note is what explains the blank tile. */
export function isExcused(ingredient: Ingredient): boolean {
  return !amountText(ingredient) && !!ingredient.notes && EXCUSED.test(ingredient.notes);
}

/** The amount tile: Muse's amount as written, or an empty, unglazed tile when it gave none. */
export function AmountTile({ ingredient }: { ingredient: Ingredient }) {
  const amount = amountText(ingredient);
  if (amount) return <span className="amount">{amount}</span>;
  if (isExcused(ingredient)) {
    return (
      <span className="amount excused">
        <span className="visually-hidden">No amount given</span>
      </span>
    );
  }
  return <span className="amount empty-tile not-stated">Not stated</span>;
}

export default function IngredientList({ ingredients, showParsed = false }: { ingredients: Ingredient[]; showParsed?: boolean }) {
  if (ingredients.length === 0) return <p className="muted">Muse found no ingredients for this recipe.</p>;
  return (
    <ul className="ingredients">
      {ingredients.map((i) => (
        <li key={i.position}>
          <AmountTile ingredient={i} />
          <span className="what">
            <span className="item">{i.item ?? <em>No name given</em>}</span>
            {i.notes && <span className="notes">{i.notes}</span>}
            {showParsed && <Parsed ingredient={i} />}
          </span>
        </li>
      ))}
    </ul>
  );
}
