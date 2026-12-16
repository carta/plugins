// The page's fallback screen, for the two failures the app cannot recover from: start-up failed
// (a module didn't load or compile, or start-up threw; see webapp/index.html) and a render error
// that took down the React tree (AppErrorBoundary). Errors the app survives stay in the console.
// Plain .js, so the page can import it before any .jsx is compiled.

import { hasDashToken } from "./dash-token.js";

/** Paint the fallback screen over the page, with `message` as the details. */
export function showFailureScreen(message, doc = document) {
  const el = doc.getElementById("fm-error");
  if (!el) return;
  const title = doc.createElement("h2");
  title.textContent = "Fund Modeling stopped working";
  const hint = doc.createElement("p");
  hint.textContent = "Reload the page to try again.";
  const reload = doc.createElement("button");
  reload.type = "button";
  reload.textContent = "Reload page";
  reload.addEventListener("click", () => doc.defaultView.location.reload());
  const details = doc.createElement("pre");
  details.textContent = String(message);
  el.replaceChildren(title, hint, reload, details);
  // A local run (dashboard token) is driven from Claude, which can fix the code it reports.
  if (hasDashToken(doc.defaultView)) {
    const cta = doc.createElement("div");
    cta.className = "fm-cta";
    cta.textContent = "Copy this message and paste it back to Claude to fix it.";
    el.append(cta);
  }
  el.classList.add("visible");
}
