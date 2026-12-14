import type { Amount } from "./api";

const number = (n: number) => (Number.isInteger(n) ? String(n) : String(Math.round(n * 100) / 100));

/** min/max as a number or a range: "2", "1–2", "0.5". Empty when not read. */
export function formatRange(a: Amount): string {
  if (a.min === null) return "";
  return a.max === null || a.max === a.min ? number(a.min) : `${number(a.min)}–${number(a.max)}`;
}

// A number never leaves its unit: "45" on one line and "min" on the next misreads at the stove.
function minutes(m: number): string {
  if (m < 60) return `${number(m)}\u00a0min`;
  const h = Math.floor(m / 60);
  const rest = m - h * 60;
  return rest ? `${h}\u00a0hr ${number(rest)}\u00a0min` : `${h}\u00a0hr`;
}

/** A time Muse stated: read minutes when they parsed ("1 hr 30 min", "10–15 min"), else its text. */
export function formatMinutes(a: Amount): string | null {
  if (a.min === null) return a.text;
  if (a.max === null || a.max === a.min) return minutes(a.min);
  return a.max < 60 ? `${number(a.min)}–${number(a.max)}\u00a0min` : `${minutes(a.min)} to ${minutes(a.max)}`;
}

export function plural(n: number, one: string, many = `${one}s`): string {
  return `${n} ${n === 1 ? one : many}`;
}

/** An ingredient's amount as Muse wrote it ("1 1/2 cups", "a glug"); empty when it gave none. */
export function amountText(i: { quantity: Amount; unit: string | null }): string {
  return [i.quantity.text, i.unit].filter(Boolean).join(" ");
}

const words = (text: string) => ` ${text.toLowerCase().normalize("NFKC").replace(/[^\p{L}\p{N}]+/gu, " ").trim()} `;

/** The ingredients a step names, in list order: the whole normalized name, or its singular or
 * plural ("eggs" in "beat the egg yolks"). Longer names claim their words first, so a step about
 * "dark soy sauce" doesn't also show the plain soy sauce's amount: in front of the cook, a missed
 * match beats a wrong amount. */
export function ingredientsInStep<T extends { item_normalized: string | null }>(step: string, ingredients: T[]): T[] {
  let text = words(step);
  const found = new Set<T>();
  const claimed = new Set<string>(); // an item listed twice (for different uses) shows both times
  const byLength = [...ingredients].sort((a, b) => (b.item_normalized?.length ?? 0) - (a.item_normalized?.length ?? 0));
  for (const i of byLength) {
    const name = i.item_normalized?.trim();
    if (!name) continue;
    if (claimed.has(name)) {
      found.add(i);
      continue;
    }
    const forms = [name, name.endsWith("s") && name.length > 3 ? name.slice(0, -1) : `${name}s`];
    for (const f of forms) {
      if (text.includes(` ${f} `)) {
        found.add(i);
        claimed.add(name);
        text = text.split(` ${f} `).join(" | "); // claimed: shorter names can't match inside it
      }
    }
  }
  return ingredients.filter((i) => found.has(i));
}

const singularPlural = (w: string) => [w, w.endsWith("s") && w.length > 3 ? w.slice(0, -1) : `${w}s`];

/** The other recipes from the same reel that a step names ("brush with the gochujang glaze" names
 * "Gochujang Glaze"): by their whole title, or by its last word ("the glaze"), which is usually
 * what a reel calls its sauce or dressing. Short last words are too vague to count. */
export function recipesInStep<T extends { title: string | null }>(step: string, recipes: T[]): T[] {
  const text = words(step);
  return recipes.filter((r) => {
    const title = words(r.title ?? "").trim();
    if (!title) return false;
    if (text.includes(` ${title} `)) return true;
    const last = title.split(" ").pop()!;
    return last.length >= 4 && singularPlural(last).some((f) => text.includes(` ${f} `));
  });
}
