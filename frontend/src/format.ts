import type { Amount } from "./api";

const number = (n: number) => (Number.isInteger(n) ? String(n) : String(Math.round(n * 100) / 100));

/** min/max as a number or a range: "2", "1–2", "0.5". Empty when not read. */
export function formatRange(a: Amount): string {
  if (a.min === null) return "";
  return a.max === null || a.max === a.min ? number(a.min) : `${number(a.min)}–${number(a.max)}`;
}

function minutes(m: number): string {
  if (m < 60) return `${number(m)} min`;
  const h = Math.floor(m / 60);
  const rest = m - h * 60;
  return rest ? `${h} hr ${number(rest)} min` : `${h} hr`;
}

/** A time Muse stated: read minutes when they parsed ("1 hr 30 min", "10–15 min"), else its text. */
export function formatMinutes(a: Amount): string | null {
  if (a.min === null) return a.text;
  if (a.max === null || a.max === a.min) return minutes(a.min);
  return a.max < 60 ? `${number(a.min)}–${number(a.max)} min` : `${minutes(a.min)} to ${minutes(a.max)}`;
}

export function plural(n: number, one: string, many = `${one}s`): string {
  return `${n} ${n === 1 ? one : many}`;
}

/** An ingredient's amount as Muse wrote it ("1 1/2 cups", "a glug"); empty when it gave none. */
export function amountText(i: { quantity: Amount; unit: string | null }): string {
  return [i.quantity.text, i.unit].filter(Boolean).join(" ");
}
