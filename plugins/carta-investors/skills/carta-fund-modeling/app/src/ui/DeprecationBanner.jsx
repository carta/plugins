// The notice that Fund Modeling is moving to a new location in Carta, across the top of every page.
// Shown only when the Worker's /api/app-config sends `deprecation` ({ shutdownDate, cartaOrigin }).
import { useLayoutEffect, useRef, useState } from "react";
import { FS, sans } from "./theme.js";
import { CloseIcon } from "./components.jsx";
import { CARTA_ID_RE } from "../route.js";

export const DISMISSED_KEY = "fm-deprecation-banner-dismissed";
// The banner's height while it shows, so the full-height app screen fits beneath it.
export const HEIGHT_VAR = "--fm-deprecation-banner-height";
export const SCREEN_HEIGHT = `calc(100vh - var(${HEIGHT_VAR}, 0px))`;

/** The shutdown date as a calendar date in the reader's locale ("January 31, 2027"), never
 *  shifted by their time zone. */
export function formatShutdownDate(isoDate, locale) {
  const [y, m, d] = isoDate.split("-").map(Number);
  return new Intl.DateTimeFormat(locale, { year: "numeric", month: "long", day: "numeric", timeZone: "UTC" })
    .format(new Date(Date.UTC(y, m - 1, d)));
}

/** The firm's Fund Modeling page in Carta for a firm Carta ID, else Carta's home. */
function cartaFundModelingUrl(cartaOrigin, cartaId) {
  return cartaId ? `${cartaOrigin}/investors/firm/${cartaId}/fund-modeling/` : `${cartaOrigin}/`;
}

// sessionStorage can throw in a sandboxed frame; the banner then just can't stay dismissed.
function readDismissed() {
  try {
    return window.sessionStorage.getItem(DISMISSED_KEY) === "1";
  } catch {
    return false;
  }
}
function writeDismissed() {
  try {
    window.sessionStorage.setItem(DISMISSED_KEY, "1");
  } catch {}
}

const CSS = `
  .fm-deprecation-link:hover { background: var(--ink-button-background-color-primary-base-hover) !important; }
  .fm-deprecation-link:focus-visible, .fm-deprecation-close:focus-visible { outline: 2px solid var(--ink-color-global-feedback-info-strong); outline-offset: 2px; }
`;

export default function DeprecationBanner({ deprecation, firm }) {
  const [dismissed, setDismissed] = useState(readDismissed);
  const ref = useRef(null);
  const shown = !!deprecation && !dismissed;

  useLayoutEffect(() => {
    const el = ref.current;
    const root = document.documentElement;
    if (!shown || !el) return undefined;
    const update = () => root.style.setProperty(HEIGHT_VAR, `${el.offsetHeight}px`);
    update();
    const observer = typeof ResizeObserver === "function" ? new ResizeObserver(update) : null;
    observer?.observe(el);
    return () => {
      observer?.disconnect();
      root.style.removeProperty(HEIGHT_VAR);
    };
  }, [shown]);

  if (!shown) return null;
  const date = formatShutdownDate(deprecation.shutdownDate, typeof navigator === "undefined" ? undefined : navigator.language);
  // The route names a firm by Carta ID or by UUID; only a Carta ID has a page in Carta to link to.
  const cartaId = CARTA_ID_RE.test(firm || "") ? firm : null;
  const href = cartaFundModelingUrl(deprecation.cartaOrigin, cartaId);
  const dismiss = () => {
    writeDismissed();
    setDismissed(true);
  };

  return (
    <div ref={ref} role="region" aria-label="Fund Modeling is moving to a new location in Carta" data-testid="deprecation-banner"
      style={{ ...sans, fontSize: FS.bodyLg, lineHeight: "20px", display: "flex", alignItems: "center", gap: 16, flexWrap: "wrap",
        padding: "10px 16px 10px 20px", boxSizing: "border-box",
        background: "var(--ink-color-global-feedback-info-subtle)", color: "var(--ink-color-global-text-default)",
        borderBottom: "1px solid var(--ink-color-global-border-default)",
        borderLeft: "4px solid var(--ink-color-global-feedback-info-strong)" }}>
      <style>{CSS}</style>
      <p style={{ margin: 0, flex: "1 1 320px" }}>
        <strong>Fund Modeling is moving to a new location in Carta.</strong>{" "}
        Your scenarios will be migrated for you, and this address will stop working on {date}.
      </p>
      {/* The banner renders in the app shell's iframe, and Carta refuses to load in a frame. */}
      <a className="fm-deprecation-link" href={href} target="_top" data-testid="deprecation-banner-link"
        style={{ ...sans, fontSize: FS.body, fontWeight: 500, display: "inline-flex", alignItems: "center", height: 32, padding: "0 12px",
          borderRadius: 4, textDecoration: "none", whiteSpace: "nowrap",
          background: "var(--ink-button-background-color-primary-base-default)", color: "var(--ink-button-font-color-primary-base)" }}>
        {cartaId ? "Open Fund Modeling in Carta" : "Open Carta"}
      </a>
      <button type="button" className="fm-deprecation-close" onClick={dismiss} aria-label="Dismiss" data-testid="deprecation-banner-dismiss"
        style={{ display: "inline-flex", alignItems: "center", justifyContent: "center", width: 32, height: 32, padding: 0,
          border: "none", borderRadius: 4, background: "none", color: "var(--ink-color-global-text-default)", cursor: "pointer" }}>
        <CloseIcon size={16} />
      </button>
    </div>
  );
}
