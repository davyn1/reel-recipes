import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import "@fontsource-variable/archivo/wdth.css";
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
