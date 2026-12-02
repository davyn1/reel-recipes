import type { Ingredient } from "../api";
import { formatRange } from "../format";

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

export default function IngredientList({ ingredients, showParsed }: { ingredients: Ingredient[]; showParsed: boolean }) {
  if (ingredients.length === 0) return <p className="muted">Muse found no ingredients for this recipe.</p>;
  return (
    <ul className="ingredients">
      {ingredients.map((i) => {
        const amount = [i.quantity.text, i.unit].filter(Boolean).join(" ");
        return (
          <li key={i.position}>
            <span className={amount ? "amount" : "amount amount-none"}>{amount || "–"}</span>
            <span className="what">
              <span className="item">{i.item ?? <em>No name given</em>}</span>
              {i.notes && <span className="notes">{i.notes}</span>}
              {showParsed && <Parsed ingredient={i} />}
            </span>
          </li>
        );
      })}
    </ul>
  );
}
