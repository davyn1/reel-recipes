import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import "@fontsource-variable/karla";
import "@fontsource-variable/playfair-display";
import "./styles/base.css";
import "./styles/browse.css";
import "./styles/recipe.css";
import "./styles/cook.css";
import "./styles/review.css";
import App from "./App";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
