import { useState, useEffect, useLayoutEffect, useRef, forwardRef } from "react";
import { createPortal } from "react-dom";
import { FS, SANS, serif, tightSans, sans, inkNum, MICRO, NOTICE, NOTICE_TINT, EASE, GRAD_DARK, EYEBROW_TRACKING, SMALL_1 } from "./theme.js";

// SVG/text fontFamily attributes need a plain string (not a style object) —
// reuse theme.js's own SANS constant rather than hand-duplicating it.
const SANS_STACK = SANS;

/** Dismiss-on-outside-click + Escape for a popover/menu. Pass the open flag, the
 *  useState setter, and a ref (or array of refs) covering every element a click
 *  inside should NOT dismiss; while `open`, a mousedown outside all of them or an
 *  Escape keypress calls `setOpen(false)`. The single source for what used to be
 *  copy-pasted in FundPicker, MultiFundPicker, App's UpdateDataButton, and
 *  Companies' ResetMenu. Accepts multiple refs so a popover portaled to
 *  document.body (outside its trigger's own DOM subtree, e.g. GlobalFilter) can
 *  pass both its trigger ref and its portaled panel ref instead of hand-rolling
 *  the same listener pair inline. */
export function useDismissable(open, setOpen, refs) {
  useEffect(() => {
    if (!open) return;
    const refList = Array.isArray(refs) ? refs : [refs];
    const onDoc = (e) => { if (!refList.some((r) => r.current && r.current.contains(e.target))) setOpen(false); };
    const onEsc = (e) => { if (e.key === "Escape") setOpen(false); };
    document.addEventListener("mousedown", onDoc);
    document.addEventListener("keydown", onEsc);
    return () => { document.removeEventListener("mousedown", onDoc); document.removeEventListener("keydown", onEsc); };
  }, [open]); // eslint-disable-line react-hooks/exhaustive-deps -- setOpen/refs are stable
}

/** Hairline SF-style icons — consistent stroke, no emoji anywhere. */
export const icon = (paths) => ({ size = 14, strokeWidth = 1.8, style }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" style={{ flex: "none", display: "block", ...style }}>
    {paths.map((d, i) => <path key={i} d={d} />)}
  </svg>
);
/** Config-driven brand monogram — no shipped logo asset. Reads snapshot.branding.mark
 *  ({ text, bg, fg }); falls back to a neutral dot so the loading state still renders. */
export function Mark({ branding, size = 30, style }) {
  const m = branding?.mark || {};
  const text = (m.text ?? "·").slice(0, 3);
  const fontSize = text.length >= 3 ? 20 : text.length === 2 ? 25 : 32;
  // Monochrome by design — the Swiss shell ignores per-firm brand colors so the
  // mark reads as a sharp near-black tile (inverts cleanly in dark mode).
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" style={{ display: "block", ...style }} aria-hidden>
      <rect width="64" height="64" rx="3" style={{ fill: "var(--ink-color-global-text-default)" }} />
      <text x="32" y="43" textAnchor="middle" fontFamily={SANS_STACK}
        fontSize={fontSize} fontWeight="700" letterSpacing="-1" style={{ fill: "var(--ink-color-global-surface-background-default)" }}>{text}</text>
    </svg>
  );
}
// Carta wordmark, boxed — the app's brand mark, the same for every client. The
// single path draws the outline box and the letters, themed to the default text
// colour so it reads near-black in light and inverts cleanly in dark. The viewBox
// is cropped to the artwork's own bounds (the source SVG pads it inside a larger
// canvas), so the drawn box's edges sit flush with the element — its left edge can
// then line up with the nav icons. `size` is the height; width follows the cropped
// artwork's 301.09×131.28 aspect ratio.
const CARTA_LOGO_VB = "44.32 46.99 301.09 131.28";
const CARTA_LOGO_AR = 301.09 / 131.28;
const CARTA_LOGO_PATH = "M44.32,46.99v131.28h301.09V46.99H44.32z M337.41,170.27H52.32V54.99h285.09V170.27z M87.87,115.91c0-14.85,12.47-23.57,23.66-23.57c8.01,0,15.48,3.02,19.48,9.98l-7.48,4.36c-1.29-1.96-3.05-3.56-5.12-4.66c-2.07-1.1-4.38-1.67-6.73-1.65c-6.58,0-14.41,5.16-14.41,15.39c0,9.98,7.48,15.48,15.03,15.48c5.25,0,9.61-2.94,12.19-7.48l7.65,3.55c-4.33,7.83-12.07,12-21.05,12C99.79,139.3,87.87,130.57,87.87,115.91z M158.86,139.3c6.22,0,12.09-2.76,15.12-6.76v5.51h9.24V93.49h-9.24v5.52c-2.88-4.04-8.89-6.67-15.12-6.67c-13.61,0-23.13,9.96-23.13,23.48C135.73,129.07,145.34,139.3,158.86,139.3z M159.75,100.79c8.54,0,14.4,6.4,14.4,15.03c0,8.63-5.87,15.03-14.4,15.03c-8.72,0-14.59-6.49-14.59-15.21C145.16,107.11,151.21,100.79,159.75,100.79z M229.91,102.1h-7.11v-8.9h7.2V80.04h9.52v13.16h9.87v8.9h-9.87v35.93h-9.61V102.1z M275.73,139.3c6.23,0,12.1-2.76,15.13-6.76v5.51h9.25V93.49h-9.25v5.52c-2.88-4.04-8.89-6.67-15.13-6.67c-13.6,0-23.12,9.96-23.12,23.48C252.61,129.07,262.21,139.3,275.73,139.3z M276.63,100.79c8.53,0,14.41,6.4,14.41,15.03c0,8.63-5.88,15.03-14.41,15.03c-8.72,0-14.59-6.49-14.59-15.21C262.04,107.11,268.09,100.79,276.63,100.79z M202.36,137.99h-9.61V93.43h8.8v7.74c1.82-5.03,5.67-8.45,10.77-8.45c1.1-0.02,2.21,0.1,3.29,0.35v8.62c-7.18-0.84-13.25,4.18-13.25,15.66V137.99z";
export function CartaLogo({ size = 30, style }) {
  return (
    <svg height={size} width={size * CARTA_LOGO_AR} viewBox={CARTA_LOGO_VB}
      role="img" aria-label="Carta" style={{ display: "block", ...style }}>
      <path d={CARTA_LOGO_PATH} style={{ fill: "var(--ink-color-global-text-default)" }} />
    </svg>
  );
}
export const LockIcon = icon(["M5.5 11h13a1 1 0 011 1v8a1 1 0 01-1 1h-13a1 1 0 01-1-1v-8a1 1 0 011-1z", "M8 11V7.5a4 4 0 018 0V11"]);
/** A scenario's marker: Baseline's lock, or the scenario's colour dot (a small dot in
 *  the text colour when it has none). Callers wrap it for width, margin and colour. */
export function ScenarioMarker({ slice }) {
  return slice.locked
    ? <LockIcon size={12} strokeWidth={2} />
    : <span style={{ width: slice.color ? 8 : 5, height: slice.color ? 8 : 5, borderRadius: "50%",
        background: slice.color || "currentColor", alignSelf: "center", flex: "none" }} />;
}
export const ChevronIcon = icon(["M9 6l6 6-6 6"]);
// Ink's Dropdown.Trigger caret — a real chevron-down (not the right-chevron
// rotated 90°), static since this app's popovers always open downward. Ink
// only rotates this for an upward (top-*) placement, which fund-modeling's
// popovers never use.
export const ChevronDownIcon = icon(["M6 9l6 6 6-6"]);
export const SearchIcon = icon(["M3 11a8 8 0 1 0 16 0a8 8 0 1 0 -16 0", "M21 21l-4.35-4.35"]);
export const RefreshIcon = icon(["M21 12a9 9 0 11-2.6-6.4", "M21 3v6h-6"]);
export const CheckCircleIcon = icon(["M12 21a9 9 0 100-18 9 9 0 000 18z", "M8.5 12.5l2.5 2.5 4.5-5"]);
export const AlertCircleIcon = icon(["M12 21a9 9 0 100-18 9 9 0 000 18z", "M12 8v4.5", "M12 16h.01"]);
export const PrintIcon = icon(["M6 9V3h12v6", "M6 17H4a2 2 0 01-2-2v-4a2 2 0 012-2h16a2 2 0 012 2v4a2 2 0 01-2 2h-2", "M6 13h12v8H6z"]);
export const SunIcon = icon(["M12 17a5 5 0 100-10 5 5 0 000 10z", "M12 1v2", "M12 21v2", "M4.2 4.2l1.4 1.4", "M18.4 18.4l1.4 1.4", "M1 12h2", "M21 12h2", "M4.2 19.8l1.4-1.4", "M18.4 5.6l1.4-1.4"]);
export const MoonIcon = icon(["M21 12.8A9 9 0 1111.2 3a7 7 0 009.8 9.8z"]);
export const SignOutIcon = icon(["M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4", "M16 17l5-5-5-5", "M21 12H9"]);
export const SwitchIcon = icon(["M16 3l4 4-4 4", "M20 7H8a4 4 0 00-4 4v1", "M8 21l-4-4 4-4", "M4 17h12a4 4 0 004-4v-1"]);
// Chat rail toggle — a single-stroke speech bubble with a tail, matching the
// stroked-outline weight of the other topbar glyphs (no fill, no emoji).
export const ChatIcon = icon(["M21 11.5a8.5 8.5 0 01-8.5 8.5H8l-4 3v-4.6A8.5 8.5 0 1121 11.5z"]);

/** An icon that turns while `spin` is on (a refresh in flight). */
export function SpinningIcon({ icon: Icon, spin, size = 16, strokeWidth }) {
  return (
    <span style={spin ? { animation: "fm-spin 1s linear infinite", lineHeight: 0 } : { lineHeight: 0 }}>
      <Icon size={size} strokeWidth={strokeWidth} />
    </span>
  );
}

// Full-bleed rows matching Ink's SideNav item (8px/20px padding, 24px line, 40px tall).
// Weight and the active background/stripe come from .navitem in theme.js.
const navItemStyle = { ...sans, display: "flex", alignItems: "center", gap: 12, width: "100%", textAlign: "left",
  fontSize: FS.value, lineHeight: "24px", padding: "8px 20px", border: "none",
  cursor: "pointer", color: "var(--ink-color-global-text-default)" };

/** A sidebar row: a tab when `active` marks the open one, or an action. The icon sits
 *  in a 22px tile; `color` tints it and `spin` turns it. */
export function SideNavButton({ icon, label, active, color, spin, ...props }) {
  return (
    <button className={`navitem${active ? " active" : ""}`} style={navItemStyle} {...props}>
      <span className="navitem-icon" style={{ color }}>
        <SpinningIcon icon={icon} spin={spin} strokeWidth={1.6} />
      </span>
      {label}
    </button>
  );
}
export const CloseIcon = icon(["M18 6L6 18", "M6 6l12 12"]);
// Stop affordance in the chat composer. Filled rather than stroked like the
// icons above — at 11px an outlined square reads as an empty checkbox.
export const StopIcon = ({ size = 11, style }) => (
  <svg width={size} height={size} viewBox="0 0 12 12" aria-hidden
    style={{ flex: "none", display: "block", ...style }}>
    <rect x="1.5" y="1.5" width="9" height="9" rx="1.5" fill="currentColor" />
  </svg>
);

// Ink's real Modal width tiers — a 1280px/11-gutter grid, 68px per
// column + 32px gutters: mini = 4 cols, small = 6, medium = 8 (Ink's own default
// for the classic, non-`enableNewStyles` Modal this app's chrome matches), large = 10.
// `large` is the biggest NAMED tier Ink's real Modal ships (its `width` prop docs
// list only mini/small/medium/large) — `xlarge` continues the same +2-column/
// +200px progression to the full 12-column row width Ink's Grid caps at, via the
// Modal's own documented support for a custom pixel width beyond its presets.
export const MODAL_WIDTH = { mini: 432, small: 632, medium: 832, large: 1032, xlarge: 1232 };

/** Generic content modal, matching Ink's real Modal/Dialog/Modal.Header recipe
 *  (Ink's Modal, Dialog and Modal tokens) rather than this app's older hand-rolled
 *  ConfirmDialog/ScenarioDialog chrome — backdrop is Ink's real
 *  `surface-background-overlay` token (no blur; Ink's own Dialog has none), the card
 *  is Ink's exact container recipe (8px radius, shadow-large, 24/32/32/32 desktop
 *  padding), and the header matches Modal.Header's title (serif, 24px/36px,
 *  baseline-aligned) + offset close-icon button (-12px/-16px margin so the icon's
 *  hit target, not its optical box, sits flush with the card's padding edge).
 *  Escape or a backdrop click dismisses, same as Ink's Dialog. Portaled to
 *  document.body so a trigger living inside an overflow-clipped ancestor (a table
 *  row) can still open it full-screen.
 *  `width` is one of Ink's real named tiers ("mini"|"small"|"medium"|"large",
 *  default "medium" — Ink's own default) or a raw px number for a one-off. */
export function Modal({ title, subtitle, onClose, width = "medium", maxWidth, children }) {
  const resolvedWidth = maxWidth ?? MODAL_WIDTH[width] ?? MODAL_WIDTH.medium;
  useEffect(() => {
    const onKey = (e) => { if (e.key === "Escape") onClose(); };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);
  return createPortal(
    // `sans` explicitly set: portaled to document.body, outside the app root div
    // that otherwise carries the app's font-family — without it, this (and every
    // descendant, e.g. a `.ledger` table's rows) falls back to the browser's
    // default serif. Same fix table.jsx's sticky-clone header needs for the same
    // reason. Title still opts into `serif` explicitly below (that one IS supposed
    // to be serif — Ink's real Modal.Header spec).
    <div role="dialog" aria-modal="true" aria-label={title} onMouseDown={onClose}
      style={{ ...sans, position: "fixed", inset: 0, zIndex: 100, background: "var(--ink-color-global-surface-background-overlay)",
        overflowY: "auto", display: "flex", justifyContent: "center", padding: "64px 20px" }}>
      <div onMouseDown={(e) => e.stopPropagation()}
        style={{ width: `min(${resolvedWidth}px, 100%)`, height: "fit-content", boxSizing: "border-box",
          background: "var(--ink-color-global-surface-background-default)", border: `1px solid var(--ink-color-global-border-subtle)`, borderRadius: "var(--ink-size-global-radius-default)",
          boxShadow: "var(--ink-elevation-global-shadow-large)", padding: "24px 32px 32px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: subtitle ? "flex-start" : "baseline", gap: 12, marginBottom: 20 }}>
          <div>
            <h2 style={{ ...serif, fontSize: 24, fontWeight: 400, lineHeight: "36px", position: "relative", top: -2, margin: 0, color: "var(--ink-color-global-text-default)" }}>{title}</h2>
            {subtitle && <div style={{ ...sans, fontSize: FS.small, color: "var(--ink-color-global-text-subtle)", marginTop: 2 }}>{subtitle}</div>}
          </div>
          <button onClick={onClose} aria-label="Close" style={{ display: "inline-flex", flex: "none", marginTop: -12, marginRight: -16, background: "none", border: "none", cursor: "pointer", padding: 10, color: "var(--ink-color-global-text-subtle)" }}>
            <CloseIcon size={20} strokeWidth={1.6} />
          </button>
        </div>
        {children}
      </div>
    </div>, document.body);
}
// Solid delta-direction triangle — the plain Unicode glyph, matching the
// design spec's delta caret exactly, same as Overview.jsx's fund-table delta
// carets. Centralized so every vs-baseline/vs-prior delta (sidebar, company
// map, Companies rows) shares one glyph instead of drifting into separate
// one-off shapes.
export const DeltaCaret = ({ up }) => (
  <span aria-hidden="true" style={{ fontSize: FS.micro, lineHeight: 1 }}>{up ? "▲" : "▼"}</span>
);
/** A firm metric's move vs Baseline — caret + amount, green up / red down.
 *  Renders nothing when the move is within `eps`. `{fmt, eps}` comes from
 *  DELTA_MONEY / DELTA_MULTIPLE (format.js). */
export function VsBaseline({ delta, fmt, eps, suffix, style }) {
  if (delta == null || !(Math.abs(delta) > eps)) return null;
  const up = delta >= 0;
  return (
    <span style={{ ...SMALL_1, display: "inline-flex", alignItems: "center", gap: 4, fontVariantNumeric: "tabular-nums",
      color: up ? "var(--ink-color-global-feedback-positive-strong)" : "var(--ink-color-global-feedback-negative-strong)", ...style }}>
      <DeltaCaret up={up} />{fmt(Math.abs(delta))}{suffix}
    </span>
  );
}
// Info/help glyph — needs a circle + dot the shared `icon()` factory (paths-only)
// can't express, so it's hand-rolled like `Mark` above rather than forced through it.
export const HelpCircleIcon = ({ size = 14, strokeWidth = 1.8, style }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" style={{ flex: "none", display: "block", ...style }}>
    <circle cx="12" cy="12" r="9" />
    <path d="M9.5 9a2.5 2.5 0 0 1 4.9.8c0 1.7-2.4 2.2-2.4 3.7" />
    <path d="M12 17.5h.01" />
  </svg>
);

export const Eyebrow = ({ children, color = "var(--ink-color-global-text-subtle)", style }) => (
  <div style={{ ...sans, fontSize: FS.micro, letterSpacing: EYEBROW_TRACKING, textTransform: "uppercase", color, fontWeight: 600, ...style }}>
    {children}
  </div>
);

/** Real top-of-page title — one per view (Firm Overview, Companies, GP Economics,
 *  etc.), matching Ink's actual `heading-1` convention: confirmed against Ink's
 *  `Page.Header`/`Heading variant="heading-1"` component, Carta's own app
 *  (`heading-1` for page titles, `heading-2` reserved for in-page sub-sections),
 *  and this marketplace's own `carta-home-build` welcome
 *  artifact's `.page-title` (SangBleu, 28px/48px, weight 400). Renders the real
 *  `serif` stack (theme.js) — SangBleu Versailles, falling back to Georgia since
 *  this app never loads the webfont — not the tight-tracked-sans `tightSans`
 *  used elsewhere for brand wordmarks/hero numbers. `fontWeight: 400` matches
 *  Ink exactly — Georgia only has two real weights (400/700; there's no native
 *  500/600 face, so a request for anything between just falls back to 400
 *  anyway), so 400 costs nothing and removes a divergence. `lineHeight: 1.1`
 *  matches this app's other `FS.display` uses (hero numbers) instead of Ink's
 *  literal 48px leading, which reads as excessive whitespace at this app's
 *  density. */
const HEADING1_STYLE = { ...serif, fontSize: FS.display, fontWeight: 400, lineHeight: 1.1, color: "var(--ink-color-global-text-default)" };

export const H1 = ({ children, right, actions, id }) => (
  <div id={id} style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 12, gap: 12, flexWrap: "wrap", scrollMarginTop: 20 }}>
    <h1 style={{ ...HEADING1_STYLE, margin: 0 }}>{children}</h1>
    <span style={{ display: "flex", gap: 10, alignItems: "baseline" }}>
      {right && <span style={{ ...sans, fontSize: FS.small, color: "var(--ink-color-global-text-subtle)" }}>{right}</span>}
      {actions}
    </span>
  </div>
);

/** Ink's real Heading 2 — 20px/36/500, sans, sentence case, text-default — per
 *  tokens.css's `heading-2-desktop` spec. Both `Heading2` (plain block) and `H2`
 *  (in-page section header with a `right`/`actions` slot, e.g. "GP returns"
 *  inside the GP Economics page) render this exact style; they differ only in
 *  layout, not typography, so a correction to one spec updates both. `H2` is
 *  ONE LEVEL BELOW the real page title — see `H1` above — matching Carta's
 *  own app, which uses heading-2 for in-page/sub-flow headings rather than
 *  top-of-route titles. */
const HEADING2_STYLE = { ...sans, fontSize: FS.h2, lineHeight: "36px", fontWeight: 500, color: "var(--ink-color-global-text-default)" };

export const Heading2 = ({ children, style }) => (
  <div style={{ ...HEADING2_STYLE, ...style }}>
    {children}
  </div>
);

export const H2 = ({ children, right, actions, id }) => (
  <div id={id} style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 12, gap: 12, flexWrap: "wrap", scrollMarginTop: 20 }}>
    <h2 style={{ ...HEADING2_STYLE, margin: 0 }}>{children}</h2>
    <span style={{ display: "flex", gap: 10, alignItems: "baseline" }}>
      {right && <span style={{ ...sans, fontSize: FS.small, color: "var(--ink-color-global-text-subtle)" }}>{right}</span>}
      {actions}
    </span>
  </div>
);

/** Card/section title, one tier below `H2` — matches Ink's real Heading 3 exactly:
 *  16px/28px leading/weight 500, sans (`--ink-font-global-family-base`), same as
 *  `H2`'s exact-match treatment. Was copy-pasted identically at ~17 call sites
 *  across every view; centralizing means a future spec correction is a one-file
 *  fix instead of a repeat grep-and-replace sweep — same reasoning that produced
 *  `H2`/`Eyebrow`/`MethodNote`/`SourceNote` below. `as` picks the wrapper tag
 *  (default `span`, pass `as="div"` for a title that needs its own block/margin). */
export const H3 = ({ children, style, as = "span" }) => {
  const Tag = as;
  return <Tag style={{ ...sans, fontSize: FS.h3, lineHeight: "28px", fontWeight: 500, color: "var(--ink-color-global-text-default)", ...style }}>{children}</Tag>;
};

/** Methodology line — sits at the TOP of a block, directly under the H2 title.
 *  Summarizes how the figures below are computed. Pair with <SourceNote> at the
 *  bottom for "source + as of". Standard across every view. */
export const MethodNote = ({ children, style }) => (
  <p style={{ ...sans, fontSize: FS.body, color: "var(--ink-color-global-text-subtle)", lineHeight: 1.55, margin: "-4px 0 16px", maxWidth: 920, ...style }}>
    {children}
  </p>
);

/** Source / footnote line — sits at the BOTTOM of a chart or table. Pass the
 *  data source + any methodology caveats as children. The `asOf` prop is accepted
 *  but no longer rendered: the data date is always shown in the sidebar's
 *  DataStatus, so repeating it on every card is redundant. */
export const SourceNote = ({ children, style }) => (
  <p style={{ ...sans, fontSize: FS.micro, color: "var(--ink-color-global-text-subtle)", lineHeight: 1.6, margin: "10px 0 0", maxWidth: 920, ...style }}>
    {children}
  </p>
);

/** Why a firm-wide figure is missing for a mixed-currency firm, for any card to show in its place. */
export const MixedCurrencyText = () => (
  <div style={{ ...sans, fontSize: FS.body, color: "var(--ink-color-global-text-subtle)" }}>
    Not shown — this firm's funds report in multiple currencies, which can't be summed into a firm-wide total.
  </div>
);

// Firm-wide aggregations can't be summed across currencies — a mixed-currency
// firm gets this notice instead of a meaningless combined total.
export const MixedCurrencyNote = ({ title }) => (
  <div className="card" style={{ padding: "18px 22px", marginTop: 18 }}>
    <H3 as="div" style={{ marginBottom: 6 }}>{title}</H3>
    <MixedCurrencyText />
  </div>
);

/** Which of `sections` (`[id, label]` pairs) is in view, plus `go(id)` to scroll to
 *  one. Each id names a target block (`<section id="…">`); a jump lands that block's
 *  scroll-margin below the pane's top. JumpLinks sets that margin on click; a page
 *  using SectionChips sets it on each section. Drives both in-page navs below. */
function useSectionNav(sections) {
  const [active, setActive] = useState(sections[0]?.[0]);
  const ids = sections.map((s) => s[0]).join(",");
  useEffect(() => {
    const els = sections.map(([id]) => document.getElementById(id)).filter(Boolean);
    if (typeof IntersectionObserver === "undefined" || !els.length) return;
    const obs = new IntersectionObserver((entries) => {
      const vis = entries.filter((e) => e.isIntersecting).sort((a, b) => b.intersectionRatio - a.intersectionRatio);
      if (vis[0]) setActive(vis[0].target.id);
    }, { rootMargin: "-45% 0px -50% 0px", threshold: [0, 0.1, 0.5, 1] });
    els.forEach((el) => obs.observe(el));
    return () => obs.disconnect();
  }, [ids]); // eslint-disable-line react-hooks/exhaustive-deps
  const go = (id) => { const el = document.getElementById(id); if (el) el.scrollIntoView({ behavior: "smooth", block: "start" }); };
  return { active, go };
}

/** Sticky in-page section nav — chips that scroll to each section and highlight
 *  the one in view. `sections` is an array of `[id, label]`. Shared across every
 *  multi-section tab. */
export function SectionChips({ sections }) {
  const { active, go } = useSectionNav(sections);
  return (
    <div style={{ position: "sticky", top: 0, zIndex: 5, background: "var(--ink-color-global-surface-background-default)", padding: "2px 0 0", marginBottom: 18,
      display: "flex", gap: 22, flexWrap: "wrap", borderBottom: `1px solid var(--ink-color-global-border-subtle)` }}>
      {sections.map(([id, label]) => {
        const on = active === id;
        return (
          <button key={id} onClick={() => go(id)}
            style={{ ...sans, fontSize: FS.bodyLg, fontWeight: on ? 650 : 500, padding: "8px 2px 10px", marginBottom: -1,
              border: "none", borderBottom: `2px solid ${on ? "var(--ink-color-global-text-default)" : "transparent"}`, borderRadius: 0, cursor: "pointer",
              background: "transparent", color: on ? "var(--ink-color-global-text-default)" : "var(--ink-color-global-text-subtle)", whiteSpace: "nowrap" }}>
            {label}
          </button>
        );
      })}
    </div>
  );
}

const ArrowDownIcon = icon(["M12 5v14", "m19 12-7 7-7-7"]);

export const APP_TOPBAR = '[data-testid="app-topbar"]';

/** Summed live height of the pinned bars named by `selectors` (the app's sticky top
 *  bar by default), so a bar that pins inside the content pane can pin just below
 *  them rather than under them. */
export function usePinnedHeight(selectors = [APP_TOPBAR]) {
  const [h, setH] = useState(0);
  const key = selectors.join("|");
  useEffect(() => {
    const els = selectors.map((q) => document.querySelector(q)).filter(Boolean);
    const measure = () => setH(els.reduce((sum, el) => sum + el.getBoundingClientRect().height, 0));
    measure();
    if (typeof ResizeObserver === "undefined") return undefined;
    const ro = new ResizeObserver(measure);
    els.forEach((el) => ro.observe(el));
    return () => ro.disconnect();
  }, [key]); // eslint-disable-line react-hooks/exhaustive-deps -- `key` stands in for `selectors`
  return h;
}

// gap left between the pinned jump links and a section's heading after a jump
export const JUMP_GAP = 16;
export const JUMP_NAV_LABEL = "Jump to section";
export const JUMP_NAV = `nav[aria-label="${JUMP_NAV_LABEL}"]`;
const PINNED_BARS = `${APP_TOPBAR}, ${JUMP_NAV}`;

/** Sets `el`'s scroll margin so a scroll to it lands just below the app's top bar and the page's jump links. */
export function landBelowPinnedBars(el) {
  const pinned = [...document.querySelectorAll(PINNED_BARS)].reduce((h, bar) => h + bar.getBoundingClientRect().height, 0);
  el.style.scrollMarginTop = `${pinned + JUMP_GAP}px`;
}

/** Sticky "Jump to:" links for a long page of themed sections — grey pills with a
 *  down arrow (so they read as scrolling the page, not as tabs that swap it), the
 *  section in view shown solid. Same `sections` and scroll tracking as SectionChips;
 *  `onJump(id)` is called on a click. It pins below the app's top bar, and on a click
 *  lands the target section below both bars with landBelowPinnedBars, so its heading
 *  sits just below them even when either bar wraps.
 *  `actions` (a page-wide control, e.g. a fund picker) sits at the bar's right end. */
export function JumpLinks({ sections, onJump, actions }) {
  const { active, go } = useSectionNav(sections);
  const top = usePinnedHeight();
  const jump = (id) => {
    onJump?.(id);
    const el = document.getElementById(id);
    if (el) landBelowPinnedBars(el);
    go(id);
  };
  return (
    <nav aria-label={JUMP_NAV_LABEL} data-pinned-bar style={{ position: "sticky", top, zIndex: 5, background: "var(--ink-color-global-surface-background-default)",
      display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", padding: "10px 0", marginBottom: 22, borderBottom: `1px solid var(--ink-color-global-border-subtle)` }}>
      <span style={{ ...sans, fontSize: FS.body, fontWeight: 600, color: "var(--ink-color-global-text-subtle)", marginRight: 2 }}>Jump to:</span>
      {sections.map(([id, label]) => (
        <button key={id} className={`jumpchip${active === id ? " active" : ""}`} aria-current={active === id ? "location" : undefined}
          onClick={() => jump(id)} style={{ ...sans, fontSize: FS.body, fontWeight: 500, lineHeight: "20px" }}>
          <ArrowDownIcon size={14} strokeWidth={1.8} />{label}
        </button>
      ))}
      {actions && <div style={{ marginLeft: "auto" }}>{actions}</div>}
    </nav>
  );
}

// Animated number — eases toward target; respects reduced motion
export function useAnimated(target) {
  const [val, setVal] = useState(target);
  const raf = useRef(null);
  const reduced = useRef(
    typeof window !== "undefined" && window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches
  );
  useEffect(() => {
    if (target == null || !isFinite(target)) { setVal(target); return; }
    if (reduced.current || (typeof document !== "undefined" && document.hidden)) { setVal(target); return; }
    cancelAnimationFrame(raf.current);
    const start = performance.now(), from = isFinite(val) ? val : target, dur = 320;
    const tick = (t) => {
      const k = Math.min(1, (t - start) / dur);
      const e = 1 - Math.pow(1 - k, 3);
      setVal(from + (target - from) * e);
      if (k < 1) raf.current = requestAnimationFrame(tick);
    };
    raf.current = requestAnimationFrame(tick);
    // rAF stalls when the window is occluded — guarantee we land on target
    const settle = setTimeout(() => { cancelAnimationFrame(raf.current); setVal(target); }, dur + 140);
    return () => { clearTimeout(settle); cancelAnimationFrame(raf.current); };
  }, [target]); // eslint-disable-line
  return val;
}

export const Num = ({ value, fmt, style }) => {
  const v = useAnimated(value);
  return <span style={{ fontVariantNumeric: "tabular-nums", ...style }}>{fmt(v)}</span>;
};

const CHECKBOX_MARK = (
  <svg viewBox="0 0 12 12" fill="none"><path d="M2 6.2l2.6 2.6L10 3.4" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" /></svg>
);

/** Ink's real NewCheckbox (see the `.ink-chk` rules in theme.js's GLOBAL_CSS for
 *  the exact recipe: 20px/4px-radius box, white in both themes, Gray-90 check
 *  glyph, 8px gap to the label). `locked` mirrors Toggle's convention — the
 *  control stays interactive so the parent's setter can no-op + warn, rather
 *  than going truly inert like `disabled`. */
export function Checkbox({ checked, onChange, label, disabled, locked, title }) {
  const muted = disabled || locked;
  return (
    <label className="ink-chk" title={muted ? "Locked — duplicate into a scenario to edit" : title}
      style={{ opacity: muted ? 0.45 : 1, cursor: locked ? "not-allowed" : disabled ? "default" : "pointer" }}
      onClick={(e) => e.stopPropagation()}>
      <input type="checkbox" checked={checked} disabled={disabled}
        onChange={() => { if (!disabled) onChange(!checked); }} />
      <span className="box">{CHECKBOX_MARK}</span>
      {label}
    </label>
  );
}

/** A radio drawn as Carta's shadcn RadioGroupItem (see `.radio-item` in theme.js's
 *  GLOBAL_CSS), for one choice of a set whose whole row or card is the button: no
 *  input of its own, so `checked` drives the fill and dot. */
export function RadioGlyph({ checked, style }) {
  return <span className={`radio-item${checked ? " is-checked" : ""}`} aria-hidden style={style} />;
}

/** iOS-style switch. `disabled` is truly inert; `locked` keeps the control
 *  interactive-but-muted so the click still fires onChange — the parent's setter
 *  then no-ops and surfaces a "read-only" warning (used on the Baseline scenario). */
export function Toggle({ checked, onChange, labels = ["On", "Off"], disabled, locked, small, title, textColor }) {
  const muted = disabled || locked;
  // `small` = a denser switch for tight control clusters (fund-modeling scenario toggles)
  const tw = small ? 30 : 38, th = small ? 18 : 22, kn = small ? 14 : 18;
  return (
    <button
      onClick={(e) => { e.stopPropagation(); if (!disabled) onChange(!checked); }}
      role="switch"
      aria-checked={checked}
      disabled={disabled}
      title={locked ? "Locked — duplicate into a scenario to edit" : title}
      style={{ ...sans, display: "inline-flex", alignItems: "center", gap: small ? 6 : 8, fontSize: small ? FS.small : FS.body, fontWeight: 500,
        border: "none", background: "transparent", color: textColor ?? (checked ? "var(--ink-color-global-text-default)" : "var(--ink-color-global-text-subtle)"),
        cursor: locked ? "not-allowed" : disabled ? "default" : "pointer", opacity: muted ? 0.45 : 1, padding: 0, whiteSpace: "nowrap" }}
    >
      <span style={{ position: "relative", width: tw, height: th, borderRadius: th / 2, flex: "none",
        background: checked ? "var(--ink-button-background-color-primary-base-default)" : "var(--track)", transition: `background .1s ${EASE}` }}>
        <span style={{ position: "absolute", top: 2, left: checked ? tw - kn - 2 : 2, width: kn, height: kn, borderRadius: kn / 2,
          background: "var(--ink-color-global-surface-background-default)", transition: `left .1s ${EASE}` }} />
      </span>
      {checked ? labels[0] : labels[1]}
    </button>
  );
}

// `disabled` is truly inert; `locked` keeps the button clickable-but-muted so its
// onClick still fires (the parent setter no-ops + warns on a read-only scenario).
// `kind="link"` is chromeless inline text (no border/bg/fixed height) — the
// single source for the app's ~8 hand-rolled "See positions ▾"/"Edit Waterfall"/
// "Select all"-style buttons. Its fontSize/color still come through the trailing
// `style` spread, so callers keep their own size (bodyLg/small/body) and can mute
// the color (e.g. "Revert to Carta configuration") same as before.
/** The Companies filter ribbon's shared 36px/12px/14px chrome — Dropdown's trigger,
 *  SearchInput, and Btn's `size="toolbar"` variant below all read from this ONE
 *  object, so a new ribbon control can't quietly drift on height/padding/font the
 *  way the Filters/Reset buttons once did (they were hand-tuned per call site
 *  before landing here — height and font-size got copied, padding didn't). */
const TOOLBAR_CONTROL_STYLE = { height: 36, padding: "0 12px", fontSize: 14, lineHeight: "20px" };
export const Btn = forwardRef(({ children, onClick, kind = "ghost", size = "small", style, disabled, locked, title, className, ...rest }, ref) => {
  const isLink = kind === "link";
  // `title`/`className` are destructured out (not left in `rest`) so a caller
  // that passes either can never silently clobber the locked-state tooltip or
  // the kind-based chrome via JSX's later-attribute-wins spread order — the
  // computed and caller-supplied values are merged explicitly instead.
  const kindClassName = kind === "primary" ? "btn-primary" : isLink ? undefined : "btn-ghost";
  // `size="small"` (default) is Ink's real small-button recipe (32px, 0 7px).
  // `size="comfortable"` restores this app's
  // pre-Ink-match auto-height/8px-16px look for contexts a 32px pill reads as
  // cramped in (modal dialogs) — was hand-rolled as an identical inline style
  // override at ConfirmDialog's and ScenarioDialog's 4 Btn call sites; use the
  // prop instead of re-deriving the override at a new call site. `size="toolbar"`
  // is for a Btn sitting in the Companies filter ribbon alongside Dropdown/
  // SearchInput controls — see TOOLBAR_CONTROL_STYLE above.
  const nonLinkBase = { borderRadius: 4, border: "none", display: "inline-flex", alignItems: "center", justifyContent: "center", gap: 8,
    background: kind === "primary" ? GRAD_DARK : "var(--ink-color-global-surface-background-default)" };
  return (
    <button
      ref={ref}
      onClick={disabled ? undefined : onClick}
      disabled={disabled}
      className={className ? [kindClassName, className].filter(Boolean).join(" ") : kindClassName}
      title={locked ? "Locked — duplicate into a scenario to edit" : title}
      {...rest}
      style={{
        ...sans, fontSize: FS.body, fontWeight: isLink ? 600 : 500,
        cursor: locked ? "not-allowed" : disabled ? "default" : "pointer",
        boxShadow: "none",
        // Ghost/secondary disabled now gets Ink's real muted-token look (see
        // `.btn-ghost:disabled` in theme.js) instead of opacity-dimming on top
        // of it; every other kind/`locked` keeps the existing opacity treatment.
        opacity: locked || (disabled && kind !== "ghost") ? 0.45 : 1,
        whiteSpace: "nowrap",
        ...(isLink
          ? { height: "auto", padding: 0, borderRadius: 0, border: "none", background: "none" }
          : size === "comfortable"
          ? { ...nonLinkBase, height: "auto", padding: "8px 16px" }
          : size === "toolbar"
          ? { ...nonLinkBase, ...TOOLBAR_CONTROL_STYLE }
          : { ...nonLinkBase, height: 32, padding: "0 7px" }),
        color: isLink ? "var(--ink-color-global-link-default)"
          : kind === "primary" ? "var(--grad-dark-text)"
          : kind === "danger" ? "var(--ink-color-global-feedback-negative-strong)"
          : "var(--ink-color-global-text-default)",
        ...style,
      }}
    >
      {children}
    </button>
  );
});

/** Segmented control — Ink's ButtonGroup recipe: a bordered container, segments
 *  share 1px hairline dividers, selected segment
 *  is a primary-button fill (black/white text, inverting in dark mode). CSS
 *  lives in theme.js (.seg-group/.seg-btn) — the per-segment hover/selected
 *  border-overlap and divider suppression need real :hover/:has(), not
 *  achievable with inline styles alone.
 *  `disabled` is truly inert (real HTML disabled, Ink's disabled-group
 *  colors); `locked` keeps it clickable-but-muted (dimmed, not-allowed
 *  cursor) so the click still fires onChange — the parent setter then
 *  no-ops + warns (used on the read-only Baseline scenario). */
export function Segmented({ options, value, onChange, small, disabled, locked }) {
  const muted = disabled || locked;
  return (
    <div className={`seg-group${small ? " is-sm" : ""}${disabled ? " is-disabled" : ""}`} role="group"
      style={{ opacity: muted ? 0.5 : 1 }}>
      {options.map((o) => {
        const opt = typeof o === "string" ? { id: o, label: o } : o;
        const on = value === opt.id;
        const off = disabled || opt.disabled;
        return (
          <button
            key={opt.id}
            type="button"
            data-testid={opt.testId}
            className={`seg-btn${on ? " is-selected" : ""}`}
            onClick={() => { if (!off) onChange(opt.id); }}
            disabled={off}
            aria-pressed={on}
            title={muted ? "Locked — duplicate into a scenario to edit" : opt.title}
            style={{ ...sans, cursor: locked || opt.disabled ? "not-allowed" : disabled ? "default" : "pointer", opacity: opt.disabled && !disabled ? 0.5 : undefined }}
          >
            {opt.label}
          </button>
        );
      })}
    </div>
  );
}

/** Fund scope dropdown — "All funds", one entry per Fund Admin family, then one entry per fund
 *  (names, not ids). Replaces the overflowing per-view segmented strips. `value` is a fund scope
 *  (see model/funds.js): ALL_FUNDS, a family scope or a fund id; options come from snapshot.funds. Custom menu (not native select)
 *  so 18 long fund names render cleanly and theme in dark mode. */
import { ALL_FUNDS, familyScope, fundFamilies } from "../model/funds.js";
export { ALL_FUNDS };

import { fundLabel, fundNameOnly } from "./format.js";
export { fundLabel, fundNameOnly };

/** A single row inside a dropdown/menu popover — Ink's Dropdown.Button /
 *  Dropdown.Checkbox recipe (single-select: 14px/20px Inter, 8px/12px padding;
 *  multi-select checkbox rows: 14px/24px Inter, 6px/12px padding — see `dense`).
 *  The shared recipe behind FundPicker's/MultiFundPicker's option rows and
 *  Companies' ResetMenu items. Hover highlight is CSS-driven (`.menu-item:hover`)
 *  so every menu gets the same feedback without each caller wiring its own
 *  onMouseEnter/onMouseLeave.
 *  Text is always weight 400 / full `text-default`, regardless of hover,
 *  selected, or checked state — confirmed against Ink's real Dropdown.Item
 *  component: every state variant (Default/Hover/Keyboard-focus/Disabled for
 *  Checkbox/Radio/Text) renders Regular weight; only the transient mouse-down
 *  state bumps to Medium/500, unrelated to selection. Ink conveys checked/
 *  selected state entirely via the checkbox/radio glyph — never bold, never a
 *  dimmed label.
 *  `dense` switches to the multi-select checkbox-row metrics (6px vertical
 *  padding, 24px line-height, no fixed min-height) instead of the
 *  single-select default (8px padding, 20px line-height, 36px min-height).
 *  `selected` only affects the checkmark and the optional row tint — not
 *  weight. `tint` (defaults to `selected`) washes the row background with
 *  the same lightgray-hover tint hover uses (Ink: selected and hover share
 *  one tint) — set `tint={false}` for a checkbox-style list where checked
 *  state is conveyed by the leading checkbox, not a row tint
 *  (MultiFundPicker). `checkmark` renders Ink's trailing check glyph when
 *  the row is the current single-select value (a composition on top of
 *  the real Ink primitives — Ink's raw Text-type Dropdown.Item has no
 *  built-in "this is the selected one" state of its own).
 *  `leading` renders before the label (a checkbox/color swatch). */
export function MenuItem({ children, onClick, selected, tint = selected, checkmark, dense, leading, style, role = "option", disabled, testId }) {
  return (
    <button type="button" role={role} aria-selected={role === "option" ? selected : undefined} onClick={onClick} className="menu-item"
      disabled={disabled} data-testid={testId}
      style={{ ...sans, display: "flex", alignItems: "center", gap: 10, width: "100%", textAlign: "left", whiteSpace: "nowrap",
        padding: dense ? "6px 12px" : "8px 12px", minHeight: dense ? undefined : 36, border: "none", borderRadius: 4, cursor: "pointer",
        boxSizing: "border-box", fontSize: 14, lineHeight: dense ? "24px" : "20px", fontWeight: 400,
        color: disabled ? "var(--ink-color-global-text-disabled)" : "var(--ink-color-global-text-default)",
        background: tint ? "var(--ink-color-global-surface-lightgray-hover)" : "transparent",
        ...(disabled ? { cursor: "default" } : null),
        ...style }}>
      {leading}
      <span style={{ flex: 1, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis" }}>{children}</span>
      {checkmark && selected && (
        <svg width="14" height="14" viewBox="0 0 14 14" fill="none" aria-hidden style={{ flex: "none", color: "var(--ink-color-global-text-default)" }}>
          <path d="M2.5 7.5l3 3 6-7" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      )}
    </button>
  );
}

/** A trigger that opens a small menu of actions — the one home for every
 *  "click, pick an action" menu's popover chrome and behaviour. `trigger`
 *  renders the opener from the props it is handed (spread them onto a button).
 *  `items` are `{ label, onSelect, danger, disabled, testId }`: choosing one
 *  closes the menu, then runs `onSelect`; a disabled one does nothing. `style`
 *  places the wrapper (it anchors the popover, which opens below it, aligned right). */
export function ActionMenu({ trigger, items, minWidth = 190, style }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  useDismissable(open, setOpen, ref);
  return (
    <span ref={ref} style={{ position: "relative", display: "inline-block", ...style }}>
      {trigger({ onClick: () => setOpen((o) => !o), "aria-haspopup": "menu", "aria-expanded": open })}
      {open && (
        <div role="menu" className="popin" style={{ position: "absolute", top: "calc(100% + 4px)", right: 0, zIndex: 50, minWidth, padding: "4px 0",
          background: "var(--ink-color-global-surface-background-default)", border: "1px solid var(--ink-color-global-border-subtle)",
          borderRadius: 6, boxShadow: POPOVER_SHADOW, transformOrigin: "top right" }}>
          {items.map((it) => (
            <MenuItem key={it.label} role="menuitem" tint={false} testId={it.testId} disabled={it.disabled}
              onClick={() => { setOpen(false); it.onSelect(); }}
              style={it.danger ? { color: "var(--ink-color-global-feedback-negative-strong)" } : undefined}>
              {it.label}
            </MenuItem>
          ))}
        </div>
      )}
    </span>
  );
}

/** Shared Ink Dropdown.Trigger chrome (36px, border-default, hover/open-focus
 *  glow via the `.dd-trigger` class) — single source for both the generic
 *  single-select `Dropdown` and `MultiFundPicker` below, so the two triggers
 *  can't drift out of sync (they're both Ink Dropdown variants and should
 *  look identical at rest). Reads TOOLBAR_CONTROL_STYLE (defined above, next
 *  to Btn) for height/padding/font — the same object Btn's `size="toolbar"`
 *  reads, so a Dropdown and a Btn sitting in the same ribbon can't drift.
 *  `extra` merges in per-caller sizing (e.g. Dropdown's minWidth/maxWidth). */
export const ddTriggerStyle = (extra) => ({
  ...sans, display: "inline-flex", alignItems: "center", justifyContent: "space-between", gap: 8,
  ...TOOLBAR_CONTROL_STYLE, boxSizing: "border-box", border: `1px solid var(--ink-color-global-border-default)`,
  borderRadius: 4, background: "var(--ink-color-global-surface-background-default)",
  color: "var(--ink-color-global-text-default)", cursor: "pointer", fontWeight: 500,
  ...extra,
});

/** Ink's real dropdown/menu popover elevation (two-layer shadow, 6px radius) —
 *  single source for Dropdown's popover below and ResetMenu's (Companies.jsx),
 *  so every "click a trigger, see a small menu" popover in the app stays
 *  visually identical instead of hand-rolling a close-but-not-quite shadow. */
export const POPOVER_SHADOW = "0 8px 24px rgba(20,24,24,.12), 0 2px 6px rgba(20,24,24,.08)";

/** Ink's Dropdown compound component (Trigger + Box + Button), single-select.
 *  Generic: knows nothing
 *  about funds. `options` is `[{id, label, separatorBefore?}]`; a
 *  `separatorBefore: true` option gets a hairline divider above it (e.g. an
 *  "All ___" option separated from the real list below it — see FundPicker).
 *  `value`/`onChange` behave like a native select. `minWidth`/`maxWidth` size
 *  the trigger (and the popover, which matches the trigger's width).
 *  `triggerLabel` prefixes the trigger text as "{triggerLabel}: {value}" (a
 *  self-labeling trigger, per Carta's dropdown convention, instead of a
 *  separate uppercase label row above the control) — the popover's own
 *  option rows are unaffected. When a visible label row sits above the
 *  control instead, pass `ariaLabel` so the trigger's accessible name is
 *  still "{ariaLabel}: {value}" without changing its visible text.
 *  `nullLabel` renders in place of an option label when `value` is
 *  `null`/doesn't match any option (a "Mixed" state across a
 *  scope with no single current value) instead of silently
 *  falling back to the first option. `locked` matches the app's other
 *  controls (Segmented, Btn): clickable-but-dimmed with a "duplicate into a
 *  scenario to edit" tooltip — it's a visual cue only, since the actual
 *  write-guard lives in the `onChange` callback's own `updateSlice`. */
export function Dropdown({ options, value, onChange, minWidth = 260, maxWidth = 460, testId, triggerLabel, ariaLabel, nullLabel, locked }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  const listRef = useRef(null);
  useDismissable(open, setOpen, ref);
  // The menu opens rightward from the trigger's left edge. When that would run
  // past the right edge of whatever clips it (the scrolling page column, else
  // the window) and opening leftward from the trigger's right edge fits inside
  // it, it opens leftward instead. A menu that fits neither way keeps the
  // rightward default, whose overflow can still be scrolled to. Measured before paint.
  const [opensLeft, setOpensLeft] = useState(false);
  useLayoutEffect(() => {
    if (!open || !listRef.current) { setOpensLeft(false); return; }
    let clip = { left: 0, right: window.innerWidth };
    for (let el = ref.current?.parentElement; el && el !== document.body; el = el.parentElement) {
      if (["auto", "scroll", "hidden", "clip"].includes(getComputedStyle(el).overflowX)) { clip = el.getBoundingClientRect(); break; }
    }
    const menu = listRef.current.getBoundingClientRect();
    setOpensLeft(menu.right > clip.right && ref.current.getBoundingClientRect().right - menu.width >= clip.left);
  }, [open]);

  const current = value != null ? options.find((o) => o.id === value) : undefined;
  const label = current ? current.label : (nullLabel ?? options[0]?.label);

  return (
    <div ref={ref} style={{ position: "relative", display: "inline-block", opacity: locked ? 0.45 : 1 }}>
      <button onClick={() => setOpen((o) => !o)} aria-haspopup="listbox" aria-expanded={open} data-testid={testId}
        aria-label={ariaLabel ? `${ariaLabel}: ${label}` : undefined}
        className={`dd-trigger${open ? " is-open" : ""}`}
        title={locked ? "Locked — duplicate into a scenario to edit" : undefined}
        style={{ ...ddTriggerStyle({ minWidth, maxWidth }), cursor: locked ? "not-allowed" : "pointer" }}>
        <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{triggerLabel ? `${triggerLabel}: ${label}` : label}</span>
        <ChevronDownIcon size={16} strokeWidth={1.5} style={{ flex: "none" }} />
      </button>
      {open && (
        <div ref={listRef} className="popin" role="listbox" style={{ position: "absolute", top: "calc(100% + 4px)", ...(opensLeft ? { right: 0 } : { left: 0 }), minWidth: "100%",
          maxHeight: 340, overflowY: "auto", background: "var(--ink-color-global-surface-background-default)", border: `1px solid var(--ink-color-global-border-subtle)`, borderRadius: 6,
          boxShadow: POPOVER_SHADOW, zIndex: 50, padding: "4px 0", transformOrigin: opensLeft ? "top right" : "top left" }}>
          {options.map((o) => {
            const on = o.id === value;
            return (
              <MenuItem key={o.id} onClick={() => { onChange(o.id); setOpen(false); }} selected={on} checkmark
                style={{ borderTop: o.separatorBefore ? `1px solid var(--ink-color-global-border-subtle)` : "none",
                  marginTop: o.separatorBefore ? 4 : 0, paddingTop: o.separatorBefore ? 10 : 8 }}>
                {o.label}
              </MenuItem>
            );
          })}
        </div>
      )}
    </div>
  );
}

/** Fund-scope single-select — "All funds" plus one entry per fund (names, not
 *  ids). A thin fund-domain wrapper around the generic `Dropdown` above:
 *  builds the option list (with the "All funds" divider) and hands it off.
 *  `triggerLabel` passes through, for a self-labeling "Fund: …" trigger. */
export function FundPicker({ funds, value, onChange, includeAll = true, triggerLabel }) {
  // A family Fund Admin records is a scope of its own, listed between "All funds" and the funds;
  // only a scope picker offers it, since a picker without "All funds" selects one fund.
  const families = includeAll ? fundFamilies(funds) : [];
  const opts = [
    ...(includeAll ? [{ id: ALL_FUNDS, label: "All funds" }] : []),
    ...families.map((fam, i) => ({ id: familyScope(fam.id), label: fam.name, separatorBefore: i === 0 })),
    ...funds.map((f, i) => ({ id: f.id, label: fundLabel(f.name || f.id), separatorBefore: includeAll && i === 0 })),
  ];
  return <Dropdown options={opts} value={value} onChange={onChange} testId="fund-picker" triggerLabel={triggerLabel} />;
}

/** Multi-select fund dropdown — a checkbox list with a select-all/clear row, used
 *  to filter which funds/entities a chart shows. `selected` is a Set (or array) of
 *  fund ids; `onChange` receives a new Set. Pass `colorOf` (id→hex) to show the
 *  chart's series swatches beside each option. Trigger reads "All funds" /
 *  "N of M funds". */
/** Ink's real 22×22 checkbox glyph for Dropdown.Checkbox rows: a white box
 *  that never fills, border-default border, 4px radius; checked/indeterminate
 *  draw a glyph on top. Ink's real `NewCheckbox` React component isn't
 *  importable here (micro-apps can't pull in Ink's component library), so this
 *  reproduces its visual spec directly. */
function MultiCheckbox({ checked, indeterminate }) {
  return (
    <span aria-hidden style={{ flex: "none", width: 22, height: 22, borderRadius: 4, boxSizing: "border-box",
      border: `1px solid var(--ink-color-global-border-default)`, background: "var(--ink-color-global-surface-background-default)",
      display: "inline-flex", alignItems: "center", justifyContent: "center" }}>
      {checked && (
        <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
          <path d="M3 8.3l3.4 3.4L13 5" stroke="var(--ink-color-global-text-default)" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      )}
      {indeterminate && !checked && (
        <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
          <path d="M3.5 8h9" stroke="var(--ink-color-global-text-default)" strokeWidth="1.75" strokeLinecap="round" />
        </svg>
      )}
    </span>
  );
}

/** Multi-select fund dropdown — Ink's Dropdown.Checkbox recipe: 22×22 checkboxes,
 *  14px/24px-line-height rows (6/12 padding — see MenuItem's `dense`), 4px popover
 *  radius, Ink's "elevation/small" single-layer shadow (`0 4px 12px rgba(0,0,0,.08)`)
 *  — a lighter box shadow than the single-select Dropdown's. The trigger is a plain
 *  small `Btn` (Ink's `<Button type="default" size="small">`) rather than the
 *  single-select's boxed field-style trigger.
 *  "Select all" is modeled as Ink's real master-checkbox pattern (a row using
 *  the same 22×22 checkbox, indeterminate when some-but-not-all are checked)
 *  rather than an invented footer link — `NewCheckbox` has a real
 *  `indeterminate` prop for exactly this. `selected` is a Set (or array) of
 *  fund ids; `onChange` receives a new Set. Pass `colorOf` (id→hex) to show
 *  the chart's series swatches beside each option. Trigger reads "All funds" /
 *  "N of M funds". */
export function MultiFundPicker({ funds, selected, onChange, colorOf, label = "funds", align = "right" }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  useDismissable(open, setOpen, ref);

  const sel = selected instanceof Set ? selected : new Set(selected || []);
  const ids = funds.map((f) => f.id);
  const nOn = ids.filter((id) => sel.has(id)).length;
  const allOn = nOn === ids.length && ids.length > 0;
  const someOn = nOn > 0 && !allOn;
  const triggerLabel = allOn ? `All ${label}` : nOn === 0 ? `No ${label}` : `${nOn} of ${ids.length} ${label}`;
  const toggle = (id) => { const n = new Set(sel); n.has(id) ? n.delete(id) : n.add(id); onChange(n); };
  const setAll = (on) => onChange(new Set(on ? ids : []));

  return (
    <div ref={ref} style={{ position: "relative", display: "inline-block" }}>
      {/* Shares `ddTriggerStyle`/`.dd-trigger` with the single-select Dropdown
          above — multi- and single-select are both Ink Dropdown variants and
          must look identical at rest. */}
      <button onClick={() => setOpen((o) => !o)} aria-haspopup="listbox" aria-expanded={open} data-testid="multi-fund-picker"
        className={`dd-trigger${open ? " is-open" : ""}`}
        style={ddTriggerStyle({ whiteSpace: "nowrap" })}>
        {triggerLabel}
        <ChevronDownIcon size={16} strokeWidth={1.5} style={{ flex: "none" }} />
      </button>
      {open && (
        <div className="popin" role="listbox" aria-multiselectable="true"
          style={{ position: "absolute", top: "calc(100% + 4px)", [align]: 0, minWidth: 240, maxHeight: 320,
            overflowY: "auto", background: "var(--ink-color-global-surface-background-default)", border: `1px solid var(--ink-color-global-border-subtle)`, borderRadius: 4,
            boxShadow: "0 4px 12px rgba(0,0,0,.08)", zIndex: 50, padding: "6px 0" }}>
          <MenuItem onClick={() => setAll(!allOn)} dense tint={false} selected={allOn}
            style={{ borderBottom: `1px solid var(--ink-color-global-border-subtle)`, borderRadius: 0, marginBottom: 4, paddingBottom: 10, fontWeight: 650 }}
            leading={<MultiCheckbox checked={allOn} indeterminate={someOn} />}>
            {allOn ? "Clear all" : "Select all"}
          </MenuItem>
          {funds.map((f) => {
            const on = sel.has(f.id);
            return (
              <MenuItem key={f.id} onClick={() => toggle(f.id)} selected={on} dense tint={false}
                leading={<><MultiCheckbox checked={on} />{colorOf && colorOf[f.id] && <span style={{ flex: "none", width: 9, height: 9, borderRadius: 2, background: colorOf[f.id] }} />}</>}>
                <span style={{ overflow: "hidden", textOverflow: "ellipsis" }}>{fundLabel(f.name || f.id)}</span>
              </MenuItem>
            );
          })}
        </div>
      )}
    </div>
  );
}

export const StaleFlag = ({ markDate, days }) => (
  <span
    title={`Mark dated ${markDate} — ${days} days old; likely conservative`}
    style={{ ...sans, fontSize: FS.small, color: NOTICE, background: NOTICE_TINT,
      border: `1px solid ${NOTICE}`, padding: "2px 8px", borderRadius: 4, fontWeight: 600, whiteSpace: "nowrap" }}
  >
    stale {markDate}
  </span>
);

/** Labelled `.tape` range slider — the single source for the app's planning
 *  "knobs" (fee load, follow-on split, average check, glidepath pacing, waterfall
 *  terms, return-the-fund target). Replaces Reserves' MiniKnob, Glidepath's Knob,
 *  GpEconomics' WaterfallKnob, and PowerLaw's inline range. A header row (label +
 *  formatted value) sits over the track. `.tape` styling lives in theme.js.
 *
 *  Props: label, value, min, max, step, onChange(number), fmt(value)=>string.
 *  Optional — accent (tape fill + default value color; e.g. an AllocBar segment
 *  color), valueColor (override the value-text color), valueSize (default small),
 *  labelKind "subtle" (default) | "strong" (600-weight, default-text label),
 *  fill (0..1 override when the caller drives the fill directly), disabled (inert),
 *  locked (interactive-but-muted — click still fires onChange; parent no-ops+warns),
 *  title, and style (the wrapper — carries per-call flex sizing). */
export function Slider({ label, value, min, max, step, onChange, fmt, accent, valueColor, valueSize = FS.small,
  labelKind = "subtle", fill, disabled, locked, title, style }) {
  const muted = disabled || locked;
  const pct = fill != null
    ? Math.max(0, Math.min(1, fill)) * 100
    : (max > min ? ((value - min) / (max - min)) * 100 : 0);
  const lockedTitle = "Locked — create a scenario to edit";
  return (
    <div style={{ opacity: muted ? 0.6 : 1, ...style }}>
      <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between", marginBottom: 4 }}>
        <span style={{ ...sans, fontSize: FS.small, fontWeight: labelKind === "strong" ? 600 : 400,
          color: labelKind === "strong" ? "var(--ink-color-global-text-default)" : "var(--ink-color-global-text-subtle)" }}>{label}</span>
        <span style={{ ...inkNum, fontSize: valueSize, fontWeight: 700, color: valueColor ?? accent ?? "var(--ink-color-global-text-default)" }}>{fmt(value)}</span>
      </div>
      <input className="tape" type="range" min={min} max={max} step={step} value={value} disabled={disabled}
        aria-label={label} title={locked ? lockedTitle : title}
        onChange={(e) => onChange(parseFloat(e.target.value))}
        style={{ "--fill": pct + "%", "--tape-accent": accent ?? "var(--ink-color-global-link-default)",
          cursor: locked ? "not-allowed" : disabled ? "default" : "pointer" }} />
    </div>
  );
}

/** Big-figure stat tile — a label, a large value, and an optional sub/delta line.
 *  The single source for the app's stat tiles (Overview's widget stats, GpEconomics'
 *  figures, CohortStanding's stat strip, and every StatBar). Chrome-less
 *  by design — the caller supplies the surrounding card/divider layout; this owns
 *  only the label+value+sub block so the type ramp lives in one place.
 *
 *  Props: label, value (node or string — pass <Num> for an animated figure), sub
 *  (node rendered below, e.g. a vs-baseline delta). Optional — color (value color),
 *  labelPos "top" (label above value — the eyebrow scorecard look) | "bottom"
 *  (value above label — the display-figure look), size "display" (default) | "h3"
 *  (compact), serif (tight-tracked sans display look instead of tabular-nums —
 *  see `tightSans` in theme.js; NOT the real serif, which is `H1`-only), labelTone
 *  "eyebrow" (uppercase micro, default for top) | "strong" (600-weight default-text)
 *  | "muted" (micro subtle) | "plain" (12px/400 sentence-case, Ink's real Tile
 *  label style — text-subtle, which is Ink's gray-80 in this app's palette),
 *  align, weight (value font weight; 700 by default), style. */
export function StatTile({ label, value, sub, color = "var(--ink-color-global-text-default)",
  labelPos = "top", size = "display", serif: useSerif, labelTone, align = "left", weight = 700, style }) {
  const tone = labelTone ?? (labelPos === "top" ? "eyebrow" : "strong");
  const valStyle = useSerif
    ? { ...tightSans, fontSize: FS[size] ?? FS.display, fontWeight: weight, color, letterSpacing: "0", lineHeight: 1.1, fontVariantNumeric: "tabular-nums" }
    : { ...inkNum, fontSize: FS[size] ?? FS.display, fontWeight: weight, color, letterSpacing: "0", lineHeight: 1.05 };
  const labelEl = tone === "eyebrow"
    ? <Eyebrow color={MICRO} style={{ whiteSpace: "nowrap" }}>{label}</Eyebrow>
    : <div style={tone === "muted"
        ? { ...sans, fontSize: FS.micro, color: "var(--ink-color-global-text-subtle)" }
        : tone === "plain"
        ? { ...sans, fontSize: FS.body, fontWeight: 400, color: "var(--ink-color-global-text-subtle)" }
        : { ...sans, fontSize: FS.small, fontWeight: 600, color: "var(--ink-color-global-text-default)" }}>{label}</div>;
  const valueEl = <div style={{ ...valStyle, marginTop: labelPos === "top" ? 6 : 0 }}>{value}</div>;
  const subEl = sub != null && (
    <div style={{ ...sans, fontSize: FS.small, color: "var(--ink-color-global-text-subtle)", marginTop: labelPos === "top" ? 5 : 2 }}>{sub}</div>
  );
  return (
    <div style={{ textAlign: align, ...style }}>
      {labelPos === "top" ? <>{labelEl}{valueEl}{subEl}</> : <>{valueEl}<div style={{ marginTop: 5 }}>{labelEl}{subEl}</div></>}
    </div>
  );
}

/** Bordered "Summary" stat row — the single source for the app's headline stat
 *  bars (Reserves' rv-summary, LpReturns' lp-scorecard, Glidepath's
 *  current-multiples row, GpEconomics' waterfall preset row, Fund Construction's
 *  allocations and results steps), matching Ink's real Tile/Summary pattern (ink.carta.com/
 *  components/Tile): one bordered card, equal-width key-value pairs on a
 *  plain gap (no divider hairlines between them — the design spec has none),
 *  each a big value over its label.
 *
 *  `title` renders as Ink's real Tile header — 20px/500, sentence case,
 *  `text-default` — matching the design spec's "Summary" tile exactly, not the
 *  uppercase eyebrow look used for stat labels below it. `bare` skips the
 *  card border/padding entirely (just
 *  the divided stat row) for callers that already sit inside their own card
 *  (GpEconomics' waterfall config box).
 *
 *  Ink's real order is label-above-value (confirmed in the design spec —
 *  the label sits above its value); StatBar defaults to
 *  `labelPos="top"` to match. `labelTone` defaults to `"plain"` — Ink's real
 *  label is 12px/regular-weight sentence case, NOT the uppercase small-caps
 *  eyebrow look StatTile otherwise defaults to for top-positioned labels.
 *  No card in this bar should render small caps; if a future call site
 *  really wants the eyebrow look it must opt in explicitly.
 *
 *  Ink's Tile has no hover elevation (unlike this app's other `.card`s, which
 *  lift on hover) — the card wrapper below adds `stat-bar` to suppress it
 *  (`.card.stat-bar:hover` in theme.js).
 *
 *  Props: stats (array of StatTile prop objects — label, value, sub, color;
 *  a `key` falls back to `label`), title, bare, style (card/row wrapper),
 *  itemStyle (per-stat override), labelPos/labelTone/serif/size (forwarded
 *  to every StatTile, default "top"/"plain"/true/"display" — a per-stat value
 *  of the same name overrides), basis (each item's flex-basis + min-width in
 *  px, default 150 — tune per call site to match its stat count/label length),
 *  gap (real CSS gap on the row, default 0 — every call site spaces stats via
 *  each StatTile's own padding instead; set `gap` explicitly if a caller
 *  zeroes that padding, e.g. GpEconomics' `bare` waterfall row, so removing
 *  padding doesn't leave stats with no separation at all), footer (optional
 *  node rendered below the stat row, inside the card — e.g. Companies.jsx's
 *  "Last priced round" line; no divider rule above it, per the no-decorative-
 *  dividers convention — spacing alone separates it from the stats). */
export function StatBar({ stats, title, bare, style, itemStyle, labelPos = "top", labelTone = "plain", serif = true, size, basis = 150, gap = 0, footer }) {
  const row = (
    <div style={{ display: "flex", flexWrap: "wrap", gap, ...(bare ? style : undefined) }}>
      {stats.map((s, i) => (
        <StatTile key={s.key ?? s.label ?? i} label={s.label} value={s.value} sub={s.sub} color={s.color}
          labelPos={s.labelPos ?? labelPos} serif={s.serif ?? serif} labelTone={s.labelTone ?? labelTone} size={s.size ?? size}
          style={{ flex: `1 1 ${basis}px`, minWidth: basis, padding: "0 20px", ...itemStyle }} />
      ))}
    </div>
  );
  const footerEl = footer && <div style={{ marginTop: 14 }}>{footer}</div>;
  if (bare) return <>{row}{footerEl}</>;
  return (
    <div className="card stat-bar" style={{ padding: "18px 8px", ...style }}>
      {title && <Heading2 style={{ margin: "2px 12px 16px" }}>{title}</Heading2>}
      {row}
      {footerEl}
    </div>
  );
}

// Tone → { fg, border, bg } for Badge's default chrome. Modeled on Ink's REAL
// Tag component: border = tone-strong, background = tone-subtle tint, per Ink's
// semantic Tag variants. `warning` uses Ink's real "feedback-notice" semantic
// Tag variant ("Requires Action") — brand-yellow-80/-20, not a custom color;
// see NOTICE/NOTICE_TINT in theme.js for the full derivation.
const BADGE_TONE = {
  neutral:  { fg: "var(--ink-color-global-text-subtle)", border: "var(--ink-color-global-border-subtle)", bg: "var(--ink-color-global-surface-lightgray-default)" },
  info:     { fg: "var(--ink-color-global-link-default)", border: "var(--ink-color-global-link-default)", bg: "var(--accent-soft)" },
  positive: { fg: "var(--ink-color-global-feedback-positive-strong)", border: "var(--ink-color-global-feedback-positive-strong)", bg: "var(--ink-color-global-feedback-positive-subtle)" },
  negative: { fg: "var(--ink-color-global-feedback-negative-strong)", border: "var(--ink-color-global-feedback-negative-strong)", bg: "var(--ink-color-global-feedback-negative-subtle)" },
  warning:  { fg: NOTICE, border: NOTICE, bg: NOTICE_TINT },
  strong:   { fg: "var(--ink-color-global-text-default)", border: "var(--ink-color-global-text-default)", bg: "var(--ink-color-global-surface-lightgray-default)" },
  // `neutral`'s fg (text-subtle) is the raw Ink token — near-invisible on dark
  // surfaces (see MICRO's own doc comment in theme.js). `muted` uses the app's
  // corrected MICRO override instead, for annotation badges that want a quiet
  // gray without falling back to the broken raw token.
  muted:    { fg: MICRO, border: "var(--ink-color-global-border-subtle)", bg: "var(--ink-color-global-surface-lightgray-default)" },
};

// Ink dark hover tooltip. Pass `trigger` + `portal` when the trigger sits inside an
// overflow-clipped ancestor such as a table row, which would cut an in-flow tooltip off.
// A portal tooltip points at the trigger's edge, or at its centre with
// `anchor="center"` (for a large trigger, whose edge can sit far away or off screen).
// Near a window edge the bubble slides to stay on screen while its caret stays on
// the point it marks, and it flips to the other side when there's no room above
// (or below) that point.
// `style` adds to the wrapper, e.g. to position it absolutely around its trigger.
// The look of a text label that opens an InfoTip on hover or focus.
export const TIP_TRIGGER_STYLE = { borderBottom: "1px dotted currentColor", cursor: "help" };

export function InfoTip({ label, children, width = 300, trigger, portal = false, placement = "bottom", anchor = "edge", style }) {
  const [open, setOpen] = useState(false);
  const [mounted, setMounted] = useState(false); // stays true after first show so opacity can transition back to 0 on hide
  const [pos, setPos] = useState(null);
  const [flipped, setFlipped] = useState(false); // portal only: no room on `placement`'s side
  const triggerRef = useRef(null);
  const tipRef = useRef(null);
  const show = () => {
    setMounted(true);
    setOpen(true);
    if (portal) {
      const r = triggerRef.current?.getBoundingClientRect();
      if (r) {
        const w = Math.min(width, window.innerWidth - 24);
        const x = r.left + r.width / 2; // the point the caret marks
        const left = Math.max(w / 2 + 12, Math.min(x, window.innerWidth - w / 2 - 12));
        // the y each side points at: above the trigger, and below it
        const ys = anchor === "center"
          ? { top: r.top + r.height / 2 - 8, bottom: r.top + r.height / 2 + 8 }
          : { top: r.top - 8, bottom: r.bottom + 8 };
        // caret offset from the bubble's middle, kept clear of its rounded corners
        const caretX = Math.max(-(w / 2 - 14), Math.min(x - left, w / 2 - 14));
        setFlipped(false);
        setPos({ left, ys, width: w, caretX });
      }
    }
  };
  const hide = () => setOpen(false);
  // the side the bubble opens on: `placement`, unless measuring showed it runs
  // off the window there
  const side = flipped ? (placement === "top" ? "bottom" : "top") : placement;
  useLayoutEffect(() => {
    if (!portal || !pos || flipped || !tipRef.current) return;
    const t = tipRef.current.getBoundingClientRect();
    if (placement === "top" ? t.top < 8 : t.bottom > window.innerHeight - 8) setFlipped(true);
  }, [portal, pos, flipped, placement]);

  const triggerEl = trigger ?? (
    <button type="button" aria-label={label} style={{ display: "flex", background: "none", border: "none", padding: 0, cursor: "default", color: "var(--ink-color-global-feedback-info-strong)" }}>
      <HelpCircleIcon size={16} strokeWidth={1.6} />
    </button>
  );

  const caret = (
    <span style={{ position: "absolute", left: portal && pos ? `calc(50% + ${pos.caretX}px)` : "50%", transform: "translateX(-50%)",
      ...(side === "top"
        ? { top: "100%", borderLeft: "6px solid transparent", borderRight: "6px solid transparent", borderTop: "6px solid var(--ink-color-global-brand-black)" }
        : { bottom: "100%", borderLeft: "6px solid transparent", borderRight: "6px solid transparent", borderBottom: "6px solid var(--ink-color-global-brand-black)" }) }} />
  );

  // Line height and corner radius are Ink's Tooltip values, not the body-text defaults.
  const tooltipBody = (
    <div role="tooltip" ref={tipRef}
      style={{ ...sans, background: "var(--ink-color-global-brand-black)", color: "var(--ink-color-global-brand-white)",
        fontSize: FS.body, lineHeight: "16px", padding: "10px 14px", borderRadius: "var(--ink-size-global-radius-subtle)",
        boxShadow: "var(--shadow-hover)", zIndex: portal ? 200 : 60, textAlign: "left",
        opacity: open ? 1 : 0, transition: "opacity 0.1s", pointerEvents: "none",
        ...(portal
          ? { position: "fixed", left: pos?.left, top: pos?.ys[side], width: pos?.width, transform: `translate(-50%, ${side === "top" ? "-100%" : "0"})` }
          : { position: "absolute", [placement === "top" ? "bottom" : "top"]: "calc(100% + 8px)", left: "50%", transform: "translateX(-50%)", width }) }}>
      {children}
      {caret}
    </div>
  );

  return (
    <span ref={triggerRef} style={{ position: portal ? undefined : "relative", display: "inline-flex", alignItems: "center", ...style }}
      onMouseEnter={show} onMouseLeave={hide} onFocus={show} onBlur={hide}>
      {triggerEl}
      {mounted && (portal ? (pos && createPortal(tooltipBody, document.body)) : tooltipBody)}
    </span>
  );
}

/** Small semantic pill — the single source for the app's status/annotation tags
 *  (SPV, PROJ, RESERVE-LIGHT, EXITED, MANAGING, "scenario mark", activity lanes,
 *  etc.), built as Ink's real Tag component at `size="mini"`: 20px height,
 *  0 8px padding, 11px/500/line-height 20, border-radius 4px, no forced uppercase.
 *  `variant="text"` is NOT an Ink Tag — it's a bare chromeless inline
 *  annotation (MANAGING, EXITED) for when even a mini tag reads as too heavy.
 *  Props: children, tone (neutral|info|positive|negative|warning|strong),
 *  variant ("text" | undefined), title, style. */
export function Badge({ children, tone = "neutral", variant, title, style }) {
  const t = BADGE_TONE[tone] || BADGE_TONE.neutral;
  if (variant === "text")
    return (
      <span title={title} style={{ ...sans, display: "inline-flex", alignItems: "center", fontSize: FS.micro,
        fontWeight: 700, letterSpacing: "0.04em", textTransform: "uppercase", whiteSpace: "nowrap", color: t.fg, ...style }}>
        {children}
      </span>
    );
  return (
    <span title={title} style={{ ...sans, display: "inline-flex", alignItems: "center", height: 20, padding: "0 8px",
      fontSize: 11, fontWeight: 500, lineHeight: "20px", letterSpacing: 0, whiteSpace: "nowrap", boxSizing: "border-box",
      borderRadius: 4, color: t.fg, background: t.bg, border: `1px solid ${t.border}`, ...style }}>
      {children}
    </span>
  );
}

// variant → { fg, border, bg } for Bubble, per Ink's real Bubble component
// (feedback-* intent variants only — the equity-* variants and non-semantic
// `type` color keys aren't used anywhere in this app, so they're omitted).
// `notice`/`pending` share NOTICE/NOTICE_TINT (brand-yellow-80/-20) since this
// app's pinned tokens.css has no --ink-color-global-highlight-* tokens.
const BUBBLE_TONE = {
  positive: { fg: "var(--ink-color-global-feedback-positive-strong)", border: "var(--ink-color-global-feedback-positive-strong)", bg: "var(--ink-color-global-feedback-positive-subtle)" },
  negative: { fg: "var(--ink-color-global-feedback-negative-strong)", border: "var(--ink-color-global-feedback-negative-strong)", bg: "var(--ink-color-global-feedback-negative-subtle)" },
  info:     { fg: "var(--ink-color-global-feedback-info-strong)", border: "var(--ink-color-global-feedback-info-strong)", bg: "var(--ink-color-global-feedback-info-subtle)" },
  neutral:  { fg: "var(--ink-color-global-feedback-neutral-strong)", border: "var(--ink-color-global-feedback-neutral-strong)", bg: "var(--ink-color-global-feedback-neutral-subtle)" },
  notice:   { fg: NOTICE, border: NOTICE, bg: NOTICE_TINT },
  pending:  { fg: NOTICE, border: NOTICE, bg: NOTICE_TINT },
};

/** Ink's real Bubble — "highlights one or two words for more visibility."
 *  inline-flex, 18px tall, 0 8px padding, 12px/500/line-height 1, fully
 *  rounded (radii/max), 1px border, sized to its text content (no height
 *  override). Not interactive — no hover/click; for interactive chips/filters
 *  use Badge/Segmented instead. Docs: https://ink.carta.com/components/Bubble/usage
 *  Props: children, variant (positive|negative|info|neutral|notice|pending), style. */
export function Bubble({ children, variant = "positive", style }) {
  const t = BUBBLE_TONE[variant] || BUBBLE_TONE.positive;
  return (
    <span style={{ ...sans, display: "inline-flex", alignItems: "center", height: 18, padding: "0 8px",
      fontSize: 12, fontWeight: 500, lineHeight: 1, letterSpacing: "0.01em", whiteSpace: "nowrap", boxSizing: "border-box",
      borderRadius: 999, color: t.fg, background: t.bg, border: `1px solid ${t.border}`, ...style }}>
      {children}
    </span>
  );
}

/** Ink's real Avatar — "Shows thumbnails for people and company logos."
 *  Mirrors Ink's Avatar exactly, not just visually: in particular,
 *  `variant="company"` is NOT a circular crop — it's a fixed
 *  80px-wide, border-radius:0 rectangle sized to the real company-logo artwork's
 *  native aspect ratio (Ink's own default company glyph is an 80x38 viewBox).
 *  Cropping a company logo into a circle (this app's first attempt) looks wrong
 *  for exactly that reason; the person/initials circle is a separate, deliberately
 *  different shape (`size`, round). `imageUrl` renders as a real `<img>` (not a
 *  CSS background-image, so a broken/corrupt logo can be caught with a plain
 *  `onError` and degrade to `initials` right here, instead of every caller
 *  re-implementing its own preload-and-check) with `object-fit: contain` — a
 *  departure from Ink's own `cover` — because portfolio-company logos are often
 *  wide wordmarks (5:1+ aspect ratios); `cover` zooms in to fill the circle and
 *  crops most of the mark off, leaving only an unrecognizable sliver. `contain`
 *  letterboxes the whole logo inside the circle instead.
 *  Docs: https://ink.carta.com/components/Avatar/usage
 *
 *  `initialsColor` is a deliberate departure from Ink's own `initialsVariant`
 *  (primary|secondary|tertiary, a fixed 3-color enum baked into the component):
 *  Ink's own docs don't prescribe an algorithm for picking one of the three, and
 *  "primary" is a brand purple that doesn't appear anywhere in this app's own
 *  categorical data-viz palette (the same hues the fund charts use) — so callers
 *  here pass a raw color already drawn from that palette instead of reaching for
 *  a fixed enum that doesn't line up with the rest of the dashboard.
 *
 *  Props: imageUrl, initials, initialsColor (CSS color for the initials
 *  background — any hex/var, not Ink's 3-value enum), variant ("company" for the
 *  wide logo box; omit for the round person/initials circle), size (px, default
 *  38 — Ink's --ink-avatar-size-base), style. */
export function Avatar({ imageUrl, initials, initialsColor, variant, size = 38, style }) {
  const company = variant === "company";
  const [broken, setBroken] = useState(false);
  useEffect(() => { setBroken(false); }, [imageUrl]);
  const showImage = imageUrl && !broken;
  const hasInitials = !showImage && !!initials;
  return (
    <div
      style={{
        display: "flex", alignItems: "center", justifyContent: "center", position: "relative", overflow: "hidden",
        flex: "none", boxSizing: "content-box",
        height: size, width: company ? 80 : size, minWidth: company ? 80 : size,
        borderRadius: company ? 0 : "var(--ink-avatar-border-radius)",
        border: company ? "var(--ink-avatar-border-width) solid transparent" : "none",
        background: hasInitials
          ? (initialsColor || "var(--ink-avatar-background-color-initials-default)")
          : "var(--ink-avatar-background-color-base)",
        color: hasInitials
          ? (initialsColor ? "var(--ink-avatar-font-color-white)" : "var(--ink-avatar-font-color-initials-default)")
          : "var(--ink-avatar-font-color-default)",
        fontWeight: "var(--ink-avatar-font-weight)", fontSize: 14, lineHeight: 1,
        ...style,
      }}
    >
      {showImage && (
        <img src={imageUrl} alt="" onError={() => setBroken(true)}
          style={{ width: "100%", height: "100%", objectFit: "contain" }} />
      )}
      {hasInitials && initials}
    </div>
  );
}

const GLOBAL_FILTER_PANEL_WIDTH = 500;

/** Global filter — trigger button + removable tags inline; the panel (left
 *  side-nav + right checkbox pane) portals to `document.body` and is
 *  positioned in fixed viewport coordinates computed from the trigger's own
 *  rect. A plain `position: absolute` popover here would be clipped: the
 *  Companies toolbar sits inside the app's scrollable middle column (between
 *  the left nav and a right-side performance panel), and that column's own
 *  `overflow: auto` clips ANY child that spills past its box regardless of
 *  which side it opens toward (the sticky table header clone in
 *  Companies.jsx escapes the same containment issue via `createPortal` for
 *  the same reason). The portal alone fixes the clipping; opening direction
 *  is auto-flipped on top of that: it opens rightward (the natural direction
 *  for a dropdown) and only flips to open leftward when the trigger sits
 *  close enough to the effective right boundary that opening rightward would
 *  run past it. `rightBoundarySelector` (optional) names a CSS selector for
 *  an element whose left edge is that boundary — e.g. a right-side panel
 *  GlobalFilter shouldn't cover — falling back to the browser window's right
 *  edge when omitted or not found, so this stays a generic component with no
 *  built-in knowledge of any specific page's layout; the caller passes the
 *  selector for whatever it needs GlobalFilter to stop short of. Generic
 *  over its filter shape: `filters` is `{ showRealized, statuses }`;
 *  `statusOptions` is `[{value, label, count}]`. */
export function GlobalFilter({ filters, onChange, statusOptions, rightBoundarySelector }) {
  const [open, setOpen] = useState(false);
  const [activePane, setActivePane] = useState("status");
  const [draft, setDraft] = useState(filters);
  const [pos, setPos] = useState(null);
  const ref = useRef(null);
  const triggerRef = useRef(null);
  const panelRef = useRef(null);

  useEffect(() => {
    if (!open) { setPos(null); return; }
    // Resolved once per open, not on every reposition — the boundary element's
    // identity doesn't change while the popover is open, only its position does.
    const boundaryEl = rightBoundarySelector ? document.querySelector(rightBoundarySelector) : null;
    const reposition = () => {
      const rect = triggerRef.current?.getBoundingClientRect();
      if (!rect) return;
      const rightBound = boundaryEl ? boundaryEl.getBoundingClientRect().left : window.innerWidth;
      const opensLeft = rect.left + GLOBAL_FILTER_PANEL_WIDTH + 8 > rightBound;
      const desiredLeft = opensLeft ? rect.right - GLOBAL_FILTER_PANEL_WIDTH : rect.left;
      const left = Math.min(Math.max(desiredLeft, 8), rightBound - GLOBAL_FILTER_PANEL_WIDTH - 8);
      setPos({ top: rect.bottom + 6, left });
    };
    reposition();
    window.addEventListener("resize", reposition);
    window.addEventListener("scroll", reposition, true);
    return () => {
      window.removeEventListener("resize", reposition);
      window.removeEventListener("scroll", reposition, true);
    };
  }, [open, rightBoundarySelector]);

  useDismissable(open, setOpen, [ref, panelRef]);

  useEffect(() => { if (!open) setDraft(filters); }, [open, filters]);

  const apply = () => { onChange(draft); setOpen(false); };
  const resetDraft = () => setDraft({ showRealized: false, statuses: [] });
  const activeCount = filters.statuses.length + (filters.showRealized ? 1 : 0);

  const removeStatus = (v) => onChange({ ...filters, statuses: filters.statuses.filter((x) => x !== v) });
  const removeRealized = () => onChange({ ...filters, showRealized: false });
  const toggleDraftStatus = (v) => {
    const s = draft.statuses.includes(v) ? draft.statuses.filter((x) => x !== v) : [...draft.statuses, v];
    setDraft({ ...draft, statuses: s });
  };

  const tag = (label, onRemove, key) => (
    <Badge key={key} tone="info" style={{ gap: 4, paddingRight: 4, cursor: "default" }}>
      {label}
      <button onClick={onRemove}
        style={{ display: "inline-flex", alignItems: "center", justifyContent: "center",
          background: "transparent", border: "none", cursor: "pointer", padding: 0,
          width: 14, height: 14, color: "inherit", borderRadius: 2, fontSize: 13, lineHeight: 1 }}
        aria-label={`Remove ${label} filter`}>×</button>
    </Badge>
  );

  const navItems = [
    { key: "status", label: "Status", count: draft.statuses.length },
    { key: "realized", label: "Realized", count: draft.showRealized ? 1 : 0 },
  ];

  return (
    <div ref={ref} style={{ position: "relative", display: "inline-flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
      {/* size="toolbar" matches this row's other triggers (Dropdown, SearchInput) —
          Ink's own small Button is 32px/7px padding; the ribbon needs the shared
          TOOLBAR_CONTROL_STYLE chrome instead. */}
      <Btn ref={triggerRef} size="toolbar" onClick={() => setOpen((o) => !o)} aria-haspopup="dialog" aria-expanded={open}>
        Filters
        {activeCount > 0 && <Badge tone="info">{activeCount}</Badge>}
        {/* size=16 matches Ink's real Dropdown carat — same size every other ribbon trigger's chevron uses. */}
        <ChevronDownIcon size={16} strokeWidth={1.5} style={{ transition: `transform ${EASE}`, transform: open ? "rotate(180deg)" : "rotate(0deg)" }} />
      </Btn>

      {filters.statuses.map((v) => {
        const label = statusOptions.find((o) => o.value === v)?.label ?? v;
        return tag(label, () => removeStatus(v), v);
      })}
      {filters.showRealized && tag("Show realized", removeRealized, "realized")}

      {open && pos && createPortal(
        <div ref={panelRef} className="popin" style={{ position: "fixed", top: pos.top, left: pos.left,
          zIndex: 150, width: GLOBAL_FILTER_PANEL_WIDTH, background: "var(--ink-color-global-surface-background-default)",
          border: `1px solid var(--ink-color-global-border-subtle)`, borderRadius: 8, boxShadow: POPOVER_SHADOW,
          display: "flex", flexDirection: "column", overflow: "hidden" }}>
          <div style={{ display: "flex" }}>
            {/* Side nav */}
            <div style={{ width: 156, borderRight: `1px solid var(--ink-color-global-border-subtle)`, padding: "8px 4px",
              display: "flex", flexDirection: "column", gap: 2 }}>
              {navItems.map(({ key, label, count }) => (
                <MenuItem key={key} onClick={() => setActivePane(key)} selected={activePane === key} tint={activePane === key}>
                  <span style={{ display: "flex", alignItems: "center", justifyContent: "space-between", width: "100%" }}>
                    {label}
                    {count > 0 && <Badge tone="info">{count}</Badge>}
                  </span>
                </MenuItem>
              ))}
            </div>

            {/* Right pane */}
            <div style={{ flex: 1, padding: "12px 16px", overflowY: "auto", maxHeight: 300 }}>
              {activePane === "status" && (
                <>
                  <p style={{ ...sans, fontSize: FS.small, color: "var(--ink-color-global-text-subtle)", margin: "0 0 8px", fontWeight: 500 }}>Filter by status</p>
                  {statusOptions.length === 0 && (
                    <p style={{ ...sans, fontSize: FS.body, color: "var(--ink-color-global-text-subtle)", margin: 0 }}>No status data available.</p>
                  )}
                  {statusOptions.map(({ value, label, count }) => (
                    <label key={value} style={{ ...sans, display: "flex", alignItems: "center", gap: 10,
                      padding: "7px 0", cursor: "pointer", fontSize: FS.bodyLg, color: "var(--ink-color-global-text-default)" }}>
                      <input type="checkbox" checked={draft.statuses.includes(value)}
                        onChange={() => toggleDraftStatus(value)}
                        style={{ accentColor: "var(--ink-button-background-color-primary-base-default)", width: 14, height: 14, cursor: "pointer" }} />
                      <span style={{ flex: 1 }}>{label}</span>
                      <span style={{ ...sans, fontSize: FS.small, color: "var(--ink-color-global-text-subtle)" }}>{count}</span>
                    </label>
                  ))}
                </>
              )}
              {activePane === "realized" && (
                <>
                  <p style={{ ...sans, fontSize: FS.small, color: "var(--ink-color-global-text-subtle)", margin: "0 0 8px", fontWeight: 500 }}>Realized companies</p>
                  <label style={{ ...sans, display: "flex", alignItems: "center", gap: 10,
                    padding: "7px 0", cursor: "pointer", fontSize: FS.bodyLg, color: "var(--ink-color-global-text-default)" }}>
                    <input type="checkbox" checked={draft.showRealized}
                      onChange={(e) => setDraft({ ...draft, showRealized: e.target.checked })}
                      style={{ accentColor: "var(--ink-button-background-color-primary-base-default)", width: 14, height: 14, cursor: "pointer" }} />
                    <span>Include realized companies</span>
                  </label>
                </>
              )}
            </div>
          </div>

          {/* Footer */}
          <div style={{ display: "flex", justifyContent: "flex-end", gap: 8,
            padding: "10px 16px", borderTop: `1px solid var(--ink-color-global-border-subtle)` }}>
            <Btn onClick={resetDraft}>Reset</Btn>
            <Btn kind="primary" onClick={apply}>Apply</Btn>
          </div>
        </div>,
        document.body
      )}
    </div>
  );
}

/** Ink's real Input/TextInput field: 36px height, 4px radius, 10px L/R padding,
 *  14px/20px Inter, border-default at rest, border-active on hover,
 *  border-focus-default + a 4px border-focus-light ring on focus — via the
 *  `.ink-input` class in theme.js. The shared primitive behind `SearchInput`
 *  below; use directly for any other plain text field that needs to match Ink
 *  exactly. Accepts layout props (flex, minWidth, etc.) and style overrides via
 *  `style`; forwards a ref to the underlying `<input>`. */
export const TextInput = forwardRef(({ style, className, ...props }, ref) => (
  <input
    ref={ref}
    className={className ? `ink-input ${className}` : "ink-input"}
    style={{ ...sans, ...TOOLBAR_CONTROL_STYLE, padding: "0 10px" /* Ink's real Input padding — narrower
      than TOOLBAR_CONTROL_STYLE's 12px (a Dropdown-trigger measurement); height/fontSize/lineHeight
      still come from the shared constant so this can't drift from the ribbon's other controls */,
      background: "var(--ink-color-global-surface-background-default)", color: "var(--ink-color-global-text-default)",
      boxSizing: "border-box", ...style }}
    {...props}
  />
));

/** A multi-line text field in the `TextInput` style that grows with its text, up to `maxRows`. */
export function TextArea({ value, onChange, minRows = 4, maxRows = 24, style, ...props }) {
  const ref = useRef(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const line = parseFloat(getComputedStyle(el).lineHeight) || 20;
    el.style.height = "auto";
    el.style.height = `${Math.min(Math.max(el.scrollHeight, line * minRows + 16), line * maxRows + 16)}px`;
  }, [value, minRows, maxRows]);
  return (
    <textarea ref={ref} className="ink-input" value={value} onChange={onChange} rows={minRows}
      style={{ ...sans, fontSize: 14, lineHeight: "20px", padding: "8px 10px", width: "100%", boxSizing: "border-box", resize: "vertical",
        background: "var(--ink-color-global-surface-background-default)", color: "var(--ink-color-global-text-default)", ...style }} {...props} />
  );
}

/** Search field — `TextInput` with a leading magnifying-glass icon, matching
 *  Ink's own GlobalFilter search field (same 36px input, icon inset at 10px,
 *  text padded to clear it) rather than a bare placeholder with no icon. Native
 *  `type="search"` still supplies the browser's own clear-x affordance; only
 *  its default magnifying-glass-less chrome and 12px padding were non-canonical
 *  before. Accepts layout props (flex, minWidth, etc.) via `style`. */
export function SearchInput({ placeholder, value, onChange, style, ...props }) {
  // `-webkit-appearance:none` (needed so our own border-radius renders instead of
  // the browser's native rounded search pill — see theme.js .ink-input) also drops
  // the native clear-x as an unfixable side effect, so this renders its own instead
  // of relying on browser chrome that can't coexist with a custom border-radius.
  const clear = () => onChange({ target: { value: "" } });
  return (
    <div style={{ position: "relative", display: "inline-flex", ...style }}>
      <SearchIcon size={14} strokeWidth={1.8}
        style={{ position: "absolute", left: 10, top: "50%", transform: "translateY(-50%)",
          color: "var(--ink-color-global-text-subtle)", pointerEvents: "none" }} />
      <TextInput
        type="search"
        placeholder={placeholder}
        value={value}
        onChange={onChange}
        style={{ paddingLeft: 32, paddingRight: value ? 28 : undefined, width: "100%" }}
        {...props}
      />
      {value && (
        <button type="button" onClick={clear} aria-label="Clear search"
          style={{ position: "absolute", right: 8, top: "50%", transform: "translateY(-50%)",
            display: "inline-flex", alignItems: "center", justifyContent: "center",
            width: 16, height: 16, padding: 0, border: "none", borderRadius: 2,
            background: "transparent", color: "var(--ink-color-global-text-subtle)",
            cursor: "pointer", fontSize: 14, lineHeight: 1 }}>×</button>
      )}
    </div>
  );
}

// Ink's real Vignette/EmptyState components aren't importable here (micro-apps
// can't pull in Ink's component library) — this reproduces the two illustrations this app
// actually uses ("setup", "pending") from Ink's own SVG source, at the "md" (80px) size IconWithText
// maps EmptyState's "block" type to. Only those two — add more paths here if a
// future empty state needs a different vignette. Colors follow Ink's own
// light/dark token split (vignette.json5 / vignette.dark.json5): fill and stroke
// swap with the theme, the orange accent stays constant.
const VIGNETTE_PATHS = {
  setup: (
    <g>
      <path strokeLinejoin="bevel" d="M0 0h44.89v44.89H0z" transform="matrix(.866 .5 -.866 .5 39.88 29.84)" />
      <path strokeLinejoin="bevel" d="M0 0h44.89v3.27H0z" transform="matrix(.866 .5 0 1 1 52.29)" />
      <path strokeLinejoin="bevel" d="M0 0h44.89v3.27H0z" transform="matrix(.866 -.5 0 1 39.88 74.73)" />
      <path d="M0 0h4.22v28.11H0z" transform="matrix(0 -1 .866 .5 15.52 52.87)" />
      <path d="M0 0h4.22v28.11H0z" transform="matrix(0 -1 .866 -.5 39.87 66.93)" />
      <path d="M0 0h28.11v28.11H0z" transform="matrix(-.866 -.5 .866 -.5 39.87 62.71)" />
      <path d="M21.88 53.05h35.99v4.28H21.88zm.54-13.87h34.9l.55 13.87h-36z" />
      <path d="M0 0h4.22v28.11H0z" transform="matrix(0 -1 .866 .5 15.52 35.3)" />
      <path d="M0 0h4.22v28.11H0z" transform="matrix(0 -1 .866 -.5 39.87 49.36)" />
      <path d="M0 0h28.11v28.11H0z" transform="matrix(-.866 -.5 .866 -.5 39.87 45.14)" />
      <mask id="ink-vignette-setup" width="27" height="16" x="27" y="23" maskUnits="userSpaceOnUse" style={{ maskType: "alpha" }}>
        <path d="M0 0h14.51v14.51H0z" transform="matrix(-.866 -.5 .866 -.5 40.23 38.12)" />
      </mask>
      <g mask="url(#ink-vignette-setup)">
        <path d="M0 0h5.42v14.51H0z" transform="matrix(0 -1 .866 -.5 27.67 36.28)" />
        <path className="accent-fill-color" d="M0 0h14.51v5.42H0z" transform="matrix(-.866 -.5 0 -1 52.8 36.3)" />
        <path d="M0 0h14.51v14.51H0z" transform="matrix(-.866 -.5 .866 -.5 40.23 52.63)" />
      </g>
      <path fill="none" d="M0 0h14.51v14.51H0z" transform="matrix(.866 .5 .866 -.5 27.67 30.87)" />
    </g>
  ),
  pending: (
    <g>
      <path strokeLinejoin="bevel" d="M0 0h44.9v44.9H0z" transform="matrix(.866 .5 -.866 .5 39.88 29.77)" />
      <path strokeLinejoin="bevel" d="M0 0h44.9v3.27H0z" transform="matrix(.866 .5 0 1 1 52.22)" />
      <path strokeLinejoin="bevel" d="M0 0h44.9v3.27H0z" transform="matrix(.866 -.5 0 1 39.88 74.67)" />
      <path strokeLinejoin="bevel" d="M0 0h29.3v2.93H0z" transform="matrix(-.866 .5 .866 .5 45.42 11)" />
      <path strokeLinejoin="bevel" d="M0 0h29.3v29.3H0z" transform="matrix(-.866 .5 0 1 47.95 12.47)" />
      <mask id="ink-vignette-pending-a" width="12" height="19" x="29" y="25" maskUnits="userSpaceOnUse" style={{ maskType: "alpha" }}>
        <path d="M0 0h11.69v11.69H0z" transform="matrix(.866 -.5 0 1 30.21 31.5)" />
      </mask>
      <g mask="url(#ink-vignette-pending-a)">
        <path d="M0 0h11.69v11.69H0z" transform="matrix(.866 .5 0 1 30.21 19.81)" />
        <path d="M0 0h11.69v11.69H0z" transform="matrix(.866 -.5 .866 .5 20.1 37.34)" />
        <path d="M0 0h11.69v11.69H0z" transform="matrix(.866 -.5 0 1 20.1 25.66)" />
      </g>
      <path fill="none" strokeLinejoin="bevel" d="M0 0h11.72v11.72H0z" transform="matrix(-.866 .5 0 1 40.34 25.66)" />
      <path className="accent-fill-color" strokeLinejoin="bevel" d="M0 0h2.93v29.3H0z" transform="matrix(-.866 -.5 0 1 22.58 27.12)" />
      <mask id="ink-vignette-pending-b" width="11" height="19" x="42" y="32" maskUnits="userSpaceOnUse" style={{ maskType: "alpha" }}>
        <path d="M0 0h11.69v11.69H0z" transform="matrix(.866 -.5 0 1 42.52 38.53)" />
      </mask>
      <g mask="url(#ink-vignette-pending-b)">
        <path d="M0 0h11.69v11.69H0z" transform="matrix(.866 .5 0 1 42.52 26.84)" />
        <path d="M0 0h11.69v11.69H0z" transform="matrix(.866 -.5 .866 .5 32.4 44.38)" />
        <path d="M0 0h11.69v11.69H0z" transform="matrix(.866 -.5 0 1 32.4 32.69)" />
      </g>
      <path fill="none" strokeLinejoin="bevel" d="M0 0h11.72v11.72H0z" transform="matrix(-.866 .5 0 1 52.65 32.7)" />
      <path strokeLinejoin="bevel" d="M0 0h29.3v2.93H0z" transform="matrix(-.866 .5 .866 .5 51.57 14.52)" />
      <path strokeLinejoin="bevel" d="M0 0h29.3v29.3H0z" transform="matrix(-.866 .5 0 1 54.1 15.98)" />
      <mask id="ink-vignette-pending-c" width="11" height="20" x="36" y="28" maskUnits="userSpaceOnUse" style={{ maskType: "alpha" }}>
        <path d="M0 0h11.69v11.69H0z" transform="matrix(.866 -.5 0 1 36.37 35.02)" />
      </mask>
      <g mask="url(#ink-vignette-pending-c)">
        <path d="M0 0h11.69v11.69H0z" transform="matrix(.866 .5 0 1 36.37 23.33)" />
        <path d="M0 0h11.69v11.69H0z" transform="matrix(.866 -.5 .866 .5 26.25 40.86)" />
        <path d="M0 0h11.69v11.69H0z" transform="matrix(.866 -.5 0 1 26.25 29.17)" />
      </g>
      <path fill="none" strokeLinejoin="bevel" d="M0 0h11.72v11.72H0z" transform="matrix(-.866 .5 0 1 46.5 29.17)" />
      <path strokeLinejoin="bevel" d="M0 0h2.93v29.3H0z" transform="matrix(-.866 -.5 0 1 28.73 30.63)" />
      <path strokeDasharray="2.5 2.5" strokeLinejoin="bevel" d="M0 0h29.3v2.93H0z" transform="matrix(-.866 .5 .866 .5 57.72 18.03)" />
      <path strokeDasharray="2.5 2.5" strokeLinejoin="bevel" d="M0 0h29.3v29.3H0z" transform="matrix(-.866 .5 0 1 60.26 19.5)" />
      <mask id="ink-vignette-pending-d" width="11" height="19" x="42" y="32" maskUnits="userSpaceOnUse" style={{ maskType: "alpha" }}>
        <path d="M0 0h11.69v11.69H0z" transform="matrix(.866 -.5 0 1 42.52 38.53)" />
      </mask>
      <g strokeDasharray="2.5 2.5" mask="url(#ink-vignette-pending-d)">
        <path d="M0 0h3.59v11.69H0z" transform="matrix(.866 .5 0 1 49.54 30.9)" />
        <path d="M0 0h11.69v3.5H0z" transform="matrix(.866 -.5 .866 .5 39.49 48.47)" />
        <path d="M0 0h11.69v11.69H0z" transform="matrix(.866 -.5 0 1 32.4 32.69)" />
      </g>
      <path fill="none" strokeDasharray="2.5 2.5" strokeLinejoin="bevel" d="M0 0h11.72v11.72H0z" transform="matrix(-.866 .5 0 1 52.65 32.7)" />
      <path strokeDasharray="2.5 2.5" strokeLinejoin="bevel" d="M0 0h2.93v29.3H0z" transform="matrix(-.866 -.5 0 1 34.88 34.15)" />
    </g>
  ),
};

/** Ink's EmptyState (see the comment on VIGNETTE_PATHS above for why this is a
 *  reproduction, not an import). `type` follows Ink's own size scale — "page"
 *  (lg, a whole-page empty state), "block" (md, the default — a panel/tab body),
 *  "mini" (sm, a single list row) — and `icon` picks the illustration
 *  ("setup" | "pending"; extend VIGNETTE_PATHS to add more). `children` is an
 *  optional Btn/Dropdown call-to-action, per Ink's guidance ("highly
 *  recommended" when the user actually has an action available — omit it when
 *  they don't, e.g. waiting on a Carta data pipeline they can't kick off themselves). */
/** A page whose data didn't load: says what is missing and offers to load it again. */
export function LoadFailedScreen({ title, detail, onRetry }) {
  return (
    <EmptyState type="page" text={title}>
      <div style={{ ...sans, fontSize: FS.body, color: "var(--ink-color-global-text-subtle)", maxWidth: 460, margin: "0 auto 16px" }}>
        {detail}
      </div>
      <Btn kind="primary" size="comfortable" onClick={() => onRetry()} data-testid="retry-load">Try again</Btn>
    </EmptyState>
  );
}

export function EmptyState({ type = "block", icon = "pending", text, children }) {
  const px = type === "page" ? 150 : type === "mini" ? 48 : 80;
  const pad = type === "page" ? 110 : type === "mini" ? 14 : 55;
  const headingSize = type === "mini" ? FS.small : FS.value;
  const headingLeading = type === "mini" ? "20px" : "28px";
  return (
    <div style={{ textAlign: "center", padding: `${pad}px 0` }}>
      <svg viewBox="0 0 80 80" width={px} height={px} aria-hidden="true"
        style={{ display: "block", margin: "0 auto 12px",
          fill: "light-dark(var(--ink-color-global-brand-white), var(--ink-color-global-surface-background-default))",
          stroke: "light-dark(var(--ink-color-global-brand-black), var(--ink-color-global-text-default))", strokeWidth: 0.5 }}>
        <style>{".accent-fill-color { fill: var(--ink-color-global-brand-orange-60); }"}</style>
        {VIGNETTE_PATHS[icon] || VIGNETTE_PATHS.pending}
      </svg>
      <div style={{ ...sans, fontSize: headingSize, lineHeight: headingLeading, fontWeight: type === "mini" ? 400 : 500,
        color: "var(--ink-color-global-text-default)" }}>
        {text}
      </div>
      {children && <div style={{ marginTop: 16 }}>{children}</div>}
    </div>
  );
}
