import { useCallback, useEffect, useState } from "react";

import { getReviewQueue } from "./api";
import SearchField from "./components/SearchField";
import { ROUTE_CHANGED, browseHref, parseRoute, reviewHref, type Route } from "./routes";
import BrowsePage from "./pages/BrowsePage";
import CookPage from "./pages/CookPage";
import RecipePage from "./pages/RecipePage";
import ReviewPage from "./pages/ReviewPage";
import { useTitle } from "./useTitle";

function useRoute(): Route {
  const [route, setRoute] = useState(() => parseRoute(window.location.hash));
  useEffect(() => {
    const update = () => setRoute(parseRoute(window.location.hash));
    window.addEventListener("hashchange", update);
    window.addEventListener(ROUTE_CHANGED, update);
    return () => {
      window.removeEventListener("hashchange", update);
      window.removeEventListener(ROUTE_CHANGED, update);
    };
  }, []);
  return route;
}

const SOURCE_URL = "https://github.com/davyn1/reel-recipes";

function NoPage() {
  useTitle("No page here");
  return (
    <div className="notice">
      <h1>No page here</h1>
      <p>
        <a href={browseHref("")}>Go to your recipes</a>
      </p>
    </div>
  );
}

/** The public demo's one line of context: invented recipes, safe to try, where the code is. */
function DemoNote() {
  return (
    <p className="demo-note">
      A demo with invented recipes. Try anything: it resets every day. <a href={SOURCE_URL}>Source on GitHub</a>
    </p>
  );
}

export default function App() {
  const route = useRoute();
  const [waiting, setWaiting] = useState<number | null>(null);

  const refreshWaiting = useCallback(() => {
    getReviewQueue("pending")
      .then((q) => setWaiting(q.total))
      .catch(() => setWaiting(null)); // the page itself reports a server problem
  }, []);
  useEffect(() => {
    refreshWaiting();
  }, [refreshWaiting]);

  // A new page starts at the top. Block body: an effect may only return a cleanup function.
  const pageKey = route.name === "recipe" || route.name === "cook" ? `${route.name}/${route.id}` : route.name;
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pageKey]);

  // Cook mode owns the whole screen: no band, nothing to tap by accident.
  if (route.name === "cook") return <CookPage id={route.id} step={route.step} />;

  return (
    <>
      {/* Not href="#main": the hash holds the route, so focus the content directly. */}
      <a
        className="skip-link"
        href="#main"
        onClick={(e) => {
          e.preventDefault();
          document.getElementById("main")?.focus();
        }}
      >
        Skip to content
      </a>
      {import.meta.env.VITE_DEMO === "true" && <DemoNote />}
      <header className="band">
        <div className="band-inner">
          <div className="band-top">
            <a className="brand" href={browseHref("")}>
              Reel Recipes
            </a>
            <nav aria-label="Main">
              <a href={browseHref("")} aria-current={route.name === "browse" ? "page" : undefined}>
                Recipes
              </a>
              <a href={reviewHref()} aria-current={route.name === "review" ? "page" : undefined}>
                Review
                {waiting ? (
                  <>
                    {/* The badge is for eyes; screen readers get the words, read as part of the link */}
                    <span className="count" aria-hidden="true">
                      {waiting}
                    </span>
                    <span className="visually-hidden"> ({waiting} waiting)</span>
                  </>
                ) : null}
              </a>
            </nav>
          </div>
          {route.name === "browse" && <SearchField q={route.q} />}
        </div>
      </header>
      <main id="main" tabIndex={-1}>
        {route.name === "browse" && <BrowsePage q={route.q} page={route.page} />}
        {route.name === "recipe" && <RecipePage id={route.id} />}
        {route.name === "review" && <ReviewPage status={route.status} onDecided={refreshWaiting} />}
        {route.name === "missing" && <NoPage />}
      </main>
    </>
  );
}
