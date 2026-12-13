import { useEffect } from "react";

const APP = "Reel Recipes";

/** The browser tab's title for this page: what's on it, then the app's name ("Shaking Beef –
    Reel Recipes"), so tabs, history and screen readers can tell pages apart. Null: just the app. */
export function useTitle(title: string | null) {
  useEffect(() => {
    document.title = title ? `${title} – ${APP}` : APP;
  }, [title]);
}
