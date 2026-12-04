import { Search } from "lucide-react";
import { useEffect, useState } from "react";

import { browseHref, replaceRoute } from "../routes";

const TYPING_PAUSE_MS = 250;

/** The search box on the band. The query lives in the URL, so a search can be reloaded or shared. */
export default function SearchField({ q }: { q: string }) {
  const [text, setText] = useState(q);

  // Keep the box in step when the route changes from outside (back button, a link).
  useEffect(() => {
    setText(q);
  }, [q]);

  // Search once typing pauses, not on every keystroke.
  useEffect(() => {
    if (text.trim() === q) return;
    const timer = window.setTimeout(() => replaceRoute(browseHref(text.trim())), TYPING_PAUSE_MS);
    return () => window.clearTimeout(timer);
  }, [text, q]);

  return (
    <form
      className="search"
      role="search"
      onSubmit={(e) => {
        e.preventDefault();
        replaceRoute(browseHref(text.trim()));
      }}
    >
      <label htmlFor="search" className="visually-hidden">
        Find a recipe
      </label>
      <div className="search-field">
        <Search size={22} strokeWidth={2.25} aria-hidden="true" />
        <input
          id="search"
          type="search"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="A dish or an ingredient"
          autoComplete="off"
          enterKeyHint="search"
          maxLength={200}
        />
      </div>
    </form>
  );
}
