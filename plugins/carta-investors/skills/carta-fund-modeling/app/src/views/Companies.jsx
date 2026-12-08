import { useState, useRef, useMemo } from "react";
import { createPortal } from "react-dom";
import { tightSans, sans, inkNum, FS, MICRO, NOTICE, SMALL_1, SMALL_2 } from "../ui/theme.js";
import { fmt$, fmtM, fmtB, fmtX, fmtPct, fmtAsOf, fmtOwn, parseAmount, fmtAmountInput, roundLabel, DELTA_MONEY } from "../ui/format.js";
import { H1, Btn, Toggle, Num, ChevronDownIcon, InfoTip, FundPicker, Dropdown, Badge, Eyebrow, MenuItem, ActionMenu, useDismissable, ALL_FUNDS, MethodNote, SourceNote, fundLabel, POPOVER_SHADOW, GlobalFilter, SearchInput, DeltaCaret, Modal, EmptyState, Slider } from "../ui/components.jsx";
import { useTableSort, SortIcon, useStickyHeader, TableScroll, TableHead } from "../ui/table.jsx";
import RepriceControl from "../ui/RepriceControl.jsx";
import ConfirmDialog from "../ui/ConfirmDialog.jsx";
import { repricePosition, positionReprice, carryRateFor, companyRepriceState, exitHorizonFor,
  companyIsWaterfall, valuationModeOffered, companyHasCapTable, companyReferenceExit, companyExitValueAbs, quarterOffsetDate, quartersBetween,
  secondarySales, secondaryEvents, retainedFraction, saleRepriceConfig, repricesByValuation, hasModeledExit } from "../model/reprice.js";
import { fundExitProceeds, fundProceedsCurve, normClass } from "../model/liqpref.js";
import { scenarioDealIrr } from "../model/dealIrr.js";
import { computeFundStates, isStaleMark, daysBetween, fundIdsOf, ownFundHeldAs, fundCurrency, scopeFundIds, scopeName, isFamilyScope, scopeMixedCurrency } from "../model/funds.js";
import { zeroOutFund, resetFundToCarta, zeroOutAll, resetAllToCarta, companiesInFund, crossFundCompanies, applyReserveDilution } from "../model/slices.js";
import { FULL_RESERVE_DILUTION, companyBaseReserve, dilutionDefended, reserveForDilution, dilutionForReserve } from "../model/reserves.js";
import { useFirmData } from "../state/FirmData.jsx";
import { companyOwnership } from "../model/ownership.js";
import { trackClick } from "../analytics.js";
import { ReturnsPreviewContent } from "../ui/PerformanceSidebarV2.jsx";
import CompanyMap from "./CompanyMap.jsx";

// A position's "Mark date": prefer the last revaluation (fmvDate), fall back to
// the investment date (markDate) when it was never remarked.
const positionMarkDate = (p) => p.fmvDate || p.markDate || "";

// Rounds a fraction to the SAME decimal precision fmtOwn will display it at
// (1 decimal place as a percent when ≥1%, else 2) — so subtracting two
// ownership fractions AFTER rounding gives a delta that matches what the two
// visible endpoint labels imply, instead of a raw-difference delta that can
// round to a different figure than "displayed A" − "displayed B".
function roundToOwnDisplay(p) {
  if (p == null || !Number.isFinite(p)) return p;
  const decimals = p >= 0.01 ? 1 : 2;
  const scale = 10 ** (decimals + 2);
  return Math.round(p * scale) / scale;
}

// Derive a company's display status as a filterable key. Approximates the
// StatusChip logic in CompanyRow without the full per-position reprice model.
function companyStatus(c) {
  if (c.realized) return "realized";
  if (c.defunct) return "defunct";
  const live = c.includeInNav && !c.archived;
  if (live && (c.secondaries || []).some((s) => s && s.pct > 0)) return "partly-sold";
  if (hasModeledExit(c)) return "exited-dpi";
  const cartaFv = c.positions.reduce((s, p) => s + (p.cartaFv || 0), 0);
  if (cartaFv > 0 && (
    (c.markMultiple != null && Math.abs(c.markMultiple - 1) > 1e-6) ||
    (c.valuationB != null)
  )) return "repriced";
  return "active";
}
const STATUS_META = {
  active:       { label: "Held at Carta" },
  repriced:     { label: "Repriced" },
  "partly-sold": { label: "Partly sold" },
  "exited-dpi": { label: "Exited · in DPI" },
  defunct:      { label: "Out of business" },
  realized:     { label: "Exited · realized" },
};

// Data Collection revenue/ARR — compact, with the metric's OWN currency (never
// assume USD): "12.3M USD", "1.2B EUR". Currency omitted only when absent.
const fmtRev = (v, ccy) => {
  const a = Math.abs(v);
  const s = a >= 1e9 ? (v / 1e9).toFixed(1) + "B" : a >= 1e6 ? (v / 1e6).toFixed(1) + "M" : a >= 1e3 ? (v / 1e3).toFixed(0) + "K" : String(Math.round(v));
  return ccy ? `${s} ${ccy}` : s;
};


// cap-table money — always with the cap table's OWN currency (never hardcode USD)
const fmtMoney = (v, ccy) => (v == null ? "—" : fmtRev(v, ccy));
const fmtPrice = (v, ccy) => (v == null ? "—" : `${(+v).toFixed(2)}${ccy ? " " + ccy : ""}`);
const fmtShares = (n) => (n == null ? "—" : Math.round(n).toLocaleString("en-US"));
const intX = (m) => `${(+m).toFixed(Math.abs(m % 1) > 1e-9 ? 1 : 0)}×`;

// Liquidation-preference descriptor for a share class: "1× non-part",
// "1.5× part (cap 2×)", or "—" for common / no-preference classes.
function prefDescriptor(cl) {
  if (String(cl.kind || "").toLowerCase() !== "preferred" || cl.multiplier == null) return "—";
  const part = cl.participating ? (cl.cap ? `part · cap ${intX(cl.cap)}` : "part") : "non-part";
  return `${intX(cl.multiplier)} ${part}`;
}

// The share-class stack + fund holdings for a company's Carta cap table. Preferred
// shown senior→junior, then common/other. Amounts in the cap table's own currency.
// Plain (unsortable) columns for PrefStackTable — same col shape TableHead takes
// everywhere else in the app (label/align), just with no `get` accessor.
const CAP_TABLE_COLS = [
  { label: "Share class", align: "left" },
  { label: "Rank" },
  { label: "Liquidation preference", align: "left" },
  { label: "Invested" },
  { label: "Outstanding shares" },
  { label: "Fund holds" },
];

function PrefStackTable({ company }) {
  const entry = company.capTable;
  const ccy = entry.currency;
  const holdBy = {};
  for (const h of entry.fundHoldings || []) holdBy[normClass(h.className)] = h;
  const rank = (c) => (c.seniority != null ? c.seniority : String(c.kind || "").toLowerCase() === "preferred" ? 1 : 999);
  const classes = [...entry.classes].sort((a, b) => rank(a) - rank(b) || String(a.name).localeCompare(String(b.name)));
  const total = (pick) => {
    const vals = classes.map(pick).filter((v) => v > 0);
    return vals.length ? vals.reduce((a, v) => a + v, 0) : null;
  };
  return (
    <table className="ledger">
      <TableHead cols={CAP_TABLE_COLS} />
      <tbody>
        {classes.map((cl, i) => {
          const h = holdBy[normClass(cl.name)];
          const isPref = String(cl.kind || "").toLowerCase() === "preferred" && cl.multiplier != null;
          return (
            <tr key={i}>
              <td style={{ whiteSpace: "nowrap" }}>
                {cl.name}
                {cl.kind && <span style={{ ...sans, fontSize: FS.micro, color: MICRO, marginLeft: 6 }}>{cl.kind}</span>}
              </td>
              <td style={{ ...inkNum, textAlign: "right" }}>{cl.seniority != null ? cl.seniority : "—"}</td>
              <td style={{ color: isPref ? "var(--ink-color-global-text-default)" : "var(--ink-color-global-text-subtle)" }}>{prefDescriptor(cl)}</td>
              <td style={{ ...inkNum, textAlign: "right" }}>{fmtMoney(cl.cashRaised, ccy)}</td>
              <td style={{ ...inkNum, textAlign: "right" }}>{cl.shares > 0 ? fmtShares(cl.shares) : "—"}</td>
              <td style={{ ...inkNum, textAlign: "right", color: h ? "var(--ink-color-global-text-default)" : "var(--ink-color-global-text-subtle)" }}>{h && h.shares > 0 ? fmtShares(h.shares) : "—"}</td>
            </tr>
          );
        })}
        {classes.length > 1 && (
          <tr className="totrow">
            <td>Total</td>
            <td />
            <td />
            {/* classes can raise in different currencies, so Invested is not summed */}
            <td />
            <td style={{ ...inkNum, textAlign: "right" }}>{fmtShares(total((cl) => cl.shares))}</td>
            <td style={{ ...inkNum, textAlign: "right" }}>{fmtShares(total((cl) => holdBy[normClass(cl.name)]?.shares))}</td>
          </tr>
        )}
      </tbody>
    </table>
  );
}

// Fund-proceeds-vs-exit-value curve — shows the preference floor at low exits
// and the convergence to as-converted pro-rata at high exits, plus a dashed
// linear-ownership reference and a marker at the current scenario exit value.
// X is the company's exit valuation ($B), Y is the fund's proceeds ($B). Sized
// to fill the trailing column width (viewBox scales via width: 100%). Axis
// titles (not just tick numbers) so the two dashed lines' meaning — the
// vertical "you are here" guide vs. the diagonal linear-ownership reference —
// reads from the chart itself rather than needing the legend explained.
const WC_W = 640, WC_H = 170, WC_PL = 62, WC_PR = 12, WC_PT = 14, WC_PB = 40;
// One step below FS.micro (the app's existing floor, 10px) — chart tick labels
// are the smallest text in the app, smaller than the eyebrows/footnotes micro covers.
const WC_TICK_FS = 9;
// A run of consecutive curve points whose proceeds are flat (within `eps` of
// each other) — the regions where dragging company valuation further doesn't
// move fund proceeds at all, because the liquidation-preference stack ahead of
// this holding (or, at the top, a participation cap) absorbs the difference.
// Only worth shading if the run spans a meaningful slice of the domain — a
// couple of adjacent samples matching by chance isn't a real flat region.
function flatRegions(pts, maxExit) {
  const eps = Math.max(1, Math.max(...pts.map((p) => p.y)) * 0.001);
  const regions = [];
  let start = 0;
  for (let i = 1; i <= pts.length; i++) {
    const brokeRun = i === pts.length || Math.abs(pts[i].y - pts[start].y) > eps;
    if (brokeRun) {
      const end = i - 1;
      if (pts[end].x - pts[start].x > maxExit * 0.03) regions.push({ x0: pts[start].x, x1: pts[end].x, y: pts[start].y });
      start = i;
    }
  }
  return regions;
}

function WaterfallCurve({ company }) {
  const entry = company.capTable;
  const refExitB = companyReferenceExit(company) / 1e9; // billions
  // Mirrors repriceConfig's waterfall-mode slider max EXACTLY (reprice.js) — a
  // stable, company-intrinsic domain, never the currently-dragged exit value.
  // Keeps the marker tracking the slider correctly, same principle as
  // reprice.js's `ref` computation.
  const maxExit = Math.max(1, (refExitB || 1) * 8) * 1e9;
  const curExit = companyExitValueAbs(company);
  const pts = fundProceedsCurve(entry, maxExit, 48);
  const [hoverFlatIdx, setHoverFlatIdx] = useState(null);
  if (pts.length < 2) return null;
  const maxY = Math.max(...pts.map((p) => p.y), 1);
  const x = (v) => WC_PL + (v / maxExit) * (WC_W - WC_PL - WC_PR);
  const y = (v) => WC_PT + (1 - v / maxY) * (WC_H - WC_PT - WC_PB);
  const path = pts.map((p, i) => `${i ? "L" : "M"}${x(p.x).toFixed(1)} ${y(p.y).toFixed(1)}`).join(" ");
  const cur = fundExitProceeds(entry, curExit).proceeds;
  const ticks = [0, 0.25, 0.5, 0.75, 1];
  const flats = flatRegions(pts, maxExit);
  return (
    <div style={{ position: "relative" }}>
      <svg viewBox={`0 0 ${WC_W} ${WC_H}`} style={{ width: "100%", display: "block", overflow: "visible" }}
        role="img" aria-label={`Fund proceeds vs company valuation — currently ${fmtB(curExit / 1e9)}`}>
        {/* Flat regions — no proceeds movement as valuation moves through here — get a
            light gray band so the "why isn't this changing" spans are obvious at a glance,
            not just discoverable by dragging the slider back and forth. The hover
            explanation renders as an HTML overlay below (anchored in chart-percentage
            space, not viewport space — SVG has no room for a real tooltip, and the usual
            viewport-relative tooltip math fights the fixed-size modal this chart lives in). */}
        {flats.map((f, i) => (
          <rect key={`flat${i}`} x={x(f.x0)} y={WC_PT} width={Math.max(1, x(f.x1) - x(f.x0))} height={y(0) - WC_PT}
            style={{ fill: i === hoverFlatIdx ? "var(--ink-color-global-surface-lightgray-hover)" : "var(--ink-color-global-surface-lightgray-default)" }}
            onMouseEnter={() => setHoverFlatIdx(i)} onMouseLeave={() => setHoverFlatIdx(null)} />
        ))}
        <line x1={WC_PL} x2={WC_W - WC_PR} y1={y(0)} y2={y(0)} style={{ stroke: "var(--ink-color-global-border-subtle)" }} strokeWidth="1" />
        <line x1={WC_PL} x2={WC_PL} y1={WC_PT} y2={y(0)} style={{ stroke: "var(--ink-color-global-border-subtle)" }} strokeWidth="1" />
        {/* Y-axis ticks + title ("Fund proceeds") — the vertical axis this curve rises on */}
        {ticks.map((f, i) => (
          <line key={`yt${i}`} x1={WC_PL - 4} x2={WC_PL} y1={y(maxY * f)} y2={y(maxY * f)} style={{ stroke: "var(--ink-color-global-border-subtle)" }} strokeWidth="1" />
        ))}
        {ticks.map((f, i) => (
          <text key={`y${i}`} x={WC_PL - 10} y={y(maxY * f) + 3} textAnchor="end"
            style={{ ...sans, fontSize: WC_TICK_FS, fill: MICRO }}>{fmtB((maxY * f) / 1e9)}</text>
        ))}
        <text x={10} y={(WC_PT + y(0)) / 2} textAnchor="middle"
          transform={`rotate(-90 10 ${(WC_PT + y(0)) / 2})`}
          style={{ ...sans, fontSize: FS.micro, fill: MICRO }}>Fund proceeds</text>
        {/* X-axis ticks + title ("Company valuation") — the horizontal axis you drag the slider along */}
        {ticks.map((f, i) => (
          <line key={`xt${i}`} x1={x(maxExit * f)} x2={x(maxExit * f)} y1={y(0)} y2={y(0) + 4} style={{ stroke: "var(--ink-color-global-border-subtle)" }} strokeWidth="1" />
        ))}
        {ticks.map((f, i) => (
          <text key={`x${i}`} x={x(maxExit * f)} y={WC_H - WC_PB + 14} textAnchor={i === 0 ? "start" : f === 1 ? "end" : "middle"}
            style={{ ...sans, fontSize: WC_TICK_FS, fill: MICRO }}>{fmtB((maxExit * f) / 1e9)}</text>
        ))}
        <text x={WC_PL + (WC_W - WC_PL - WC_PR) / 2} y={WC_H - 6} textAnchor="middle"
          style={{ ...sans, fontSize: FS.micro, fill: MICRO }}>Company valuation</text>
        {/* data-viz turquoise, not the link-blue — this curve isn't a clickable/interactive
            element, and blue here would visually imply otherwise. */}
        <path d={path} fill="none" style={{ stroke: "var(--ink-color-global-data-viz-turquoise-3)" }} strokeWidth="2" strokeLinejoin="round" />
        {/* current exit marker — the moving dot is enough to show where on the curve
            we're looking; a vertical guide down to the axis was redundant with it. */}
        <circle cx={x(curExit)} cy={y(cur)} r="3.2" style={{ fill: "var(--ink-color-global-data-viz-turquoise-3)" }} />
      </svg>
      {/* Anchored in chart-percentage space (not viewport space, unlike InfoTip's portal
          mode) so it tracks the SVG's responsive scaling and stays put regardless of where
          the modal sits on screen. Sits to the right of the shaded region, vertically
          centered on it, with a left-pointing caret per the design spec — not a downward
          caret over the region itself. */}
      {hoverFlatIdx != null && flats[hoverFlatIdx] && (() => { const f = flats[hoverFlatIdx]; return (
        <div role="tooltip" style={{ ...sans, position: "absolute", pointerEvents: "none", zIndex: 200,
          left: `${(x(f.x1) / WC_W) * 100}%`, top: `${((WC_PT + y(0)) / 2 / WC_H) * 100}%`,
          transform: "translate(12px, -50%)",
          width: 220, background: "var(--ink-color-global-brand-black)", color: "var(--ink-color-global-brand-white)",
          fontSize: FS.body, lineHeight: "16px", padding: "10px 14px", borderRadius: "var(--ink-size-global-radius-subtle)",
          boxShadow: "var(--shadow-hover)" }}>
          {f.y <= 0.01
            ? "Liquidation preferences ahead of this position absorb these proceeds — the fund receives nothing here."
            : "Proceeds are capped in this range — participation limits absorb any further upside."}
          <span style={{ position: "absolute", left: -6, top: "50%", transform: "translateY(-50%)",
            borderTop: "6px solid transparent", borderBottom: "6px solid transparent",
            borderRight: "6px solid var(--ink-color-global-brand-black)" }} />
        </div>
      ); })()}
    </div>
  );
}

// Seeds valuationB when switching a company into waterfall mode: reuse an
// existing positive exit value, or fall back to the company's reference exit.
// A written-off company (valuationB: 0) must NOT reuse that 0 — it would zero
// out the waterfall's exit input and collapse every position's FV instantly.
// Shared by the waterfall Toggle and ValuationModeChange's dropdown so both
// switch-to-waterfall paths seed identically, always from the latest company
// state (callers pass this straight to updateCompany's functional form).
const waterfallSeed = (c) => ({ waterfallMode: true, includeInNav: true, valuationB: c.valuationB > 0 ? c.valuationB : companyReferenceExit(c) / 1e9 });

// ── Exit-timing (realized positions): the marked value is the exit proceeds, but
// the exit DATE stays a lever — the same proceeds received later annualize to a
// lower IRR. The control drags the exit quarter to set it.
const EXIT_Q_MAX = 24; // up to 6 years of quarterly exit timing

const addQuarters = quarterOffsetDate; // shared so slider, chart, and horizon derivation agree

// A short exit-date label for quarter offset q: "Q3 '26".
function exitQLabel(navAsOf, q) {
  const iso = addQuarters(navAsOf, q);
  const [y, m] = iso.split("-").map(Number);
  return `Q${Math.floor(((m || 1) - 1) / 3) + 1} '${String(y).slice(2)}`;
}

// Dropdown for a realized company's assumed exit quarter; persists the offset as
// `company.exitTimingQ`. Until the user picks one, it defaults to the fund-wide
// exit horizon (the "Exit: +N years" master strategy), not today — `defaultExitQ`
// carries that (computed at the call site from `exitHorizonFor`).
function ExitTimingSection({ company, navAsOf, locked, updateCompany, defaultExitQ = 0, onDragStart, onDragEnd }) {
  const selectedQ = Math.round(company.exitTimingQ ?? defaultExitQ);
  // A dropdown of all 25 quarters (Q0-Q24) instead of a drag slider — the exit
  // quarter is a discrete pick, not a continuous value, so a list reads more
  // directly than dragging to the right tick.
  const options = navAsOf ? Array.from({ length: EXIT_Q_MAX + 1 }, (_, q) => ({ id: q, label: exitQLabel(navAsOf, q) })) : [];
  return (
    <div>
      <PlainLabel>Exit timing</PlainLabel>
      {navAsOf ? (
        <Dropdown options={options} value={selectedQ} ariaLabel="Exit timing" locked={locked} minWidth={0} maxWidth={220}
          onChange={(q) => {
            onDragStart?.();
            trackClick("FundModeling.Companies.SetExitQuarter");
            updateCompany(company.id, { exitTimingQ: q });
            onDragEnd?.();
          }} />
      ) : (
        <div style={{ ...sans, fontSize: FS.small, color: "var(--ink-color-global-text-subtle)" }}>
          Unavailable — this fund has no NAV-as-of date in the data pull, so exit timing can't be computed.
        </div>
      )}
    </div>
  );
}

// ── Partial sales — dated secondaries, each at its own price, taken off the
// table before the terminal exit sells whatever is left. One list, so "take
// money off the table" and "multiple exits" stay one concept.
const SALE_PCT_MAX = 95; // a single sale never claims the last of the stake by drag

const newSaleId = () => "s" + Math.random().toString(36).slice(2, 8);

/** Chips summarizing a plan, for the Scenario-inputs tab. */
function planChips(company, navAsOf, onRemove, locked) {
  return secondarySales(company).map((s) => {
    // Show the price only when the user moved it off the mark, in the company's
    // own units — same formatter as the slider that set it.
    const priced = s.valuationB != null || s.markMultiple != null;
    const cfg = priced ? saleRepriceConfig(company, s, () => {}) : null;
    return (
    <Badge key={s.id} tone="info" style={{ gap: 4, paddingRight: locked ? 8 : 4, cursor: "default" }}>
      {`${fmtPct(s.pct, 0)} @ ${navAsOf ? exitQLabel(navAsOf, s.q) : `Q+${s.q}`}`}
      {cfg ? ` · at ${cfg.fmtVal(cfg.value)}` : ""}
      {!locked && (
        <button onClick={(e) => { e.stopPropagation(); onRemove(s.id); }}
          style={{ display: "inline-flex", alignItems: "center", justifyContent: "center",
            background: "transparent", border: "none", cursor: "pointer", padding: 0,
            width: 14, height: 14, color: "inherit", borderRadius: 2, fontSize: 13, lineHeight: 1 }}
          aria-label={`Remove the sale at ${navAsOf ? exitQLabel(navAsOf, s.q) : `quarter ${s.q}`}`}>×</button>
      )}
    </Badge>
    );
  });
}

function PartialSalesTab({ company, navAsOf, locked, updateCompany, defaultExitQ = 0, onDragStart, onDragEnd }) {
  const sales = secondarySales(company);
  const retained = retainedFraction(company);
  const exitQ = Math.round(company.exitTimingQ ?? defaultExitQ);

  if (company.realized || company.defunct) {
    return <EmptyState type="page" icon="setup"
      text={company.realized
        ? "This holding has already exited on Carta's books — its proceeds are history, not a scenario."
        : "This company is out of business, so there is nothing left to sell."} />;
  }
  if (!navAsOf) {
    return <EmptyState type="page" icon="pending"
      text="Unavailable — this fund has no NAV-as-of date in the data pull, so sale dates can't be placed." />;
  }

  // Dollar figures come from the model, never re-derived here, so the plan and
  // the fund numbers can never disagree.
  const cashById = {}, paperById = {};
  for (const p of company.positions) {
    for (const e of secondaryEvents(company, p, { navAsOf })) {
      cashById[e.id] = (cashById[e.id] || 0) + e.cash;
      paperById[e.id] = (paperById[e.id] || 0) + e.paper;
    }
  }
  const totalCash = Object.values(cashById).reduce((a, v) => a + v, 0);
  const lossOf = (id) => (paperById[id] || 0) - (cashById[id] || 0);
  const totalLoss = Object.keys(paperById).reduce((a, k) => a + lossOf(k), 0);
  const priceLabel = repricesByValuation(company) ? "Sale price · company valuation" : "Sale price · MOIC";

  const write = (next) => updateCompany(company.id, { secondaries: next, includeInNav: true });
  const patch = (id, p) => write(sales.map((s) => (s.id === id ? { ...s, ...p } : s)));
  const remove = (id) => {
    trackClick("FundModeling.Companies.ExitPlanRemoveSale");
    write(sales.filter((s) => s.id !== id));
  };
  const add = () => {
    trackClick("FundModeling.Companies.ExitPlanAddSale");
    const last = sales.length ? sales[sales.length - 1].q : null;
    const q = Math.max(0, Math.min(EXIT_Q_MAX, last != null ? last + 2 : Math.floor(exitQ / 2) || 4));
    write([...sales, { id: newSaleId(), q, pct: Math.min(0.25, retained) }]);
  };

  const quarterOpts = Array.from({ length: EXIT_Q_MAX + 1 }, (_, q) => ({ id: q, label: exitQLabel(navAsOf, q) }));

  return (
    <div>
      <div style={{ ...sans, fontSize: FS.body, color: "var(--ink-color-global-text-subtle)", lineHeight: 1.6, marginBottom: 14 }}>
        Sell part of this stake before the exit — a secondary into a later round. Each sale banks
        cash on its own date, so the same total return arrives earlier and lifts IRR. The exit
        itself sells whatever is left.
      </div>

      {sales.length === 0 && (
        <div style={{ ...sans, fontSize: FS.body, color: "var(--ink-color-global-text-subtle)", marginBottom: 14 }}>
          No partial sales modeled — the whole stake rides to the exit.
        </div>
      )}

      {sales.map((s, i) => (
        <div key={s.id} style={{ border: "1px solid var(--ink-color-global-border-subtle)", borderRadius: 6,
          padding: "12px 14px", marginBottom: 10 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12, marginBottom: 10 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <Eyebrow style={{ marginBottom: 0 }}>{`Sale ${i + 1}`}</Eyebrow>
              <Dropdown options={quarterOpts} value={s.q} triggerLabel="Date" locked={locked}
                minWidth={0} maxWidth={200}
                onChange={(q) => { onDragStart?.(); patch(s.id, { q }); onDragEnd?.(); }} />
            </div>
            {!locked && (
              <Btn kind="link" onClick={() => remove(s.id)} title="Remove this sale">Remove</Btn>
            )}
          </div>
          <Slider label="Share of the position sold" style={{ marginBottom: 14 }}
            value={Math.round(s.pct * 100)} min={1} max={SALE_PCT_MAX} step={1}
            fmt={(v) => `${v}%`} locked={locked}
            onChange={(v) => patch(s.id, { pct: v / 100 })} />
          {/* Priced in the company's OWN reprice mode and units — the same
              control, presets and Carta-mark reset as the mark slider. */}
          <PlainLabel>{priceLabel}</PlainLabel>
          <RepriceControl {...saleRepriceConfig(company, s, (p) => patch(s.id, p))}
            locked={locked} showTick resetLabel="At the mark"
            trackId="FundModeling.Companies.ExitPlanSetPrice"
            onReset={() => patch(s.id, { valuationB: null, markMultiple: null })}
            onDragStart={onDragStart} onDragEnd={onDragEnd} />
          <div style={{ ...sans, fontSize: FS.small, color: "var(--ink-color-global-text-subtle)", marginTop: 8 }}>
            <strong style={{ ...inkNum, color: "var(--ink-color-global-text-default)" }}>{fmtM(cashById[s.id] || 0)}</strong>
            {" to the fund"}
            {lossOf(s.id) > 0.5 && ` · ${fmtM(lossOf(s.id))} below the mark`}
            {lossOf(s.id) < -0.5 && ` · ${fmtM(-lossOf(s.id))} above the mark`}
          </div>
        </div>
      ))}

      <div style={{ display: "flex", alignItems: "center", gap: 12, marginTop: 4, marginBottom: 16 }}>
        <Btn kind="ghost" size="small" onClick={add} disabled={locked || retained <= 0.01}
          title={retained <= 0.01 ? "The whole stake is already sold" : undefined}>
          Add a sale
        </Btn>
        {sales.length > 0 && (
          <div style={{ ...sans, fontSize: FS.small, color: "var(--ink-color-global-text-subtle)" }}>
            <strong style={{ ...inkNum, color: "var(--ink-color-global-text-default)" }}>{fmtM(totalCash)}</strong>
            {" banked early"}
            {totalLoss > 0.5 && ` · ${fmtM(totalLoss)} realized loss`}
          </div>
        )}
      </div>

      <div style={{ borderTop: "1px solid var(--ink-color-global-border-subtle)", paddingTop: 12 }}>
        <div style={{ ...sans, fontSize: FS.body, color: "var(--ink-color-global-text-default)" }}>
          <strong style={{ ...inkNum }}>{fmtPct(retained, 0)}</strong>
          {" of the position retained · "}
          {company.exited
            ? `exits ${exitQLabel(navAsOf, exitQ)}`
            : "no exit modeled — held at the mark"}
        </div>
        <div style={{ ...sans, fontSize: FS.small, color: "var(--ink-color-global-text-subtle)", marginTop: 4 }}>
          Set the exit itself with Realize on the Scenario inputs tab.
        </div>
      </div>
    </div>
  );
}

export const companyFundIds = (c) =>
  c.positions.length ? [...new Set(c.positions.map((p) => p.fundId))] : [c.fundId];

// Compact stale marker for the positions ledger — the date is already shown in
// the cell, so this is just a small amber "stale" badge (age lives in the title),
// not the full StaleFlag that repeats the date.
const StalePill = ({ markDate, days }) => (
  <Badge tone="warning" title={`Mark dated ${markDate} — ${days} days old; likely conservative`}
    style={{ marginLeft: 6, verticalAlign: "middle" }}>
    Stale
  </Badge>
);

// Position-breakdown columns. "Basis" is a mark-basis descriptor, not an
// orderable quantity, so it stays non-sortable (no `get`).
const POS_COLS = [
  { label: "Position", align: "left", get: (r) => r.security || "Equity" },
  { label: "Cost", get: (r) => r.cost },
  { label: "Carta FV", get: (r) => r.cartaFv },
  { label: "Mark date", get: (r) => positionMarkDate(r) },
  { label: "Basis" },
  { label: "Repriced FV", get: (r) => r.repricedFv },
  { label: "Uplift", get: (r) => r.uplift },
];

function PositionsTable({ company, refDate, staleDays }) {
  const live = company.includeInNav && !company.archived;
  const rows = company.positions.map((p) => ({ ...p, ...positionReprice(company, p, { live }) }));
  const { sorted: posRows, sort: posSort, onSort: onPosSort } = useTableSort(rows, POS_COLS);
  const tot = (k) => rows.reduce((s, r) => s + (r[k] || 0), 0);
  const numCell = { ...inkNum, textAlign: "right" };
  return (
    <table className="ledger">
      <TableHead cols={POS_COLS} sort={posSort} onSort={onPosSort} />
      <tbody>
        {posRows.map((r) => {
          const md = positionMarkDate(r);
          return (
          <tr key={r.id}>
            <td style={{ whiteSpace: "nowrap" }}>{r.security || "Equity"}</td>
            <td style={numCell}>{fmt$(r.cost)}</td>
            <td style={numCell}>{fmt$(r.cartaFv)}</td>
            <td style={{ ...numCell, color: "var(--ink-color-global-text-subtle)", whiteSpace: "nowrap" }}>
              {md || "—"}
              {isStaleMark(md, refDate, staleDays) && <StalePill markDate={md} days={daysBetween(md, refDate)} />}
            </td>
            <td style={{ ...numCell, color: NOTICE }}>{r.markBasisB ? fmtB(r.markBasisB) : "—"}</td>
            <td style={{ ...numCell, fontWeight: 600 }}>{fmt$(r.repricedFv)}</td>
            <td style={{ ...numCell, color: r.uplift >= 0 ? "var(--ink-color-global-feedback-positive-strong)" : "var(--ink-color-global-feedback-negative-strong)" }}>{fmt$(r.uplift)}</td>
          </tr>
          );
        })}
        {rows.length > 1 && (
          <tr className="totrow">
            <td>Total</td>
            <td style={numCell}>{fmt$(tot("cost"))}</td>
            <td style={numCell}>{fmt$(tot("cartaFv"))}</td>
            <td colSpan={2} />
            <td style={numCell}>{fmt$(tot("repricedFv"))}</td>
            <td style={{ ...numCell, color: tot("uplift") >= 0 ? "var(--ink-color-global-feedback-positive-strong)" : "var(--ink-color-global-feedback-negative-strong)" }}>{fmt$(tot("uplift"))}</td>
          </tr>
        )}
      </tbody>
    </table>
  );
}

// A delineated block inside the company expander — a shaded, bordered panel with
// a small uppercase label — so fundamentals / scenario controls read as distinct
// sections rather than one run-on stack of margins.
// Small uppercase sub-label inside a Section (e.g. "Company valuation").
const SubLabel = ({ children, style }) => (
  <Eyebrow color={MICRO} style={{ marginBottom: 8, ...style }}>{children}</Eyebrow>
);

// Sentence-case sub-label matching the accordion stat strip's own label style
// (StatTile's "plain" tone) — for sub-labels sitting right below that strip,
// where the SubLabel eyebrow's small-caps would read as a style mismatch.
const PlainLabel = ({ children, style }) => (
  <div style={{ ...sans, fontSize: FS.body, fontWeight: 400, color: "var(--ink-color-global-text-subtle)", marginBottom: 8, ...style }}>{children}</div>
);

// Circular badge shell for a small Ink icon glyph — shared by the row-level InfoTip
// triggers below (financials/cap-table). Circle fill + icon color follow Bubble's
// info tone; `path`/`fillRule`/`clipRule` are the one thing each glyph varies.
function IconBadge({ label, path, fillRule, clipRule }) {
  return (
    <span aria-label={label} tabIndex={0} style={{ flex: "none", display: "inline-flex", alignItems: "center",
      justifyContent: "center", width: 20, height: 20, borderRadius: "50%", background: "var(--ink-color-global-feedback-info-subtle)",
      color: "var(--ink-color-global-feedback-info-strong)" }}>
      <svg width="12" height="12" viewBox="0 0 22 22" aria-hidden="true">
        <path fill="currentColor" fillRule={fillRule} clipRule={clipRule} d={path} />
      </svg>
    </span>
  );
}

// Cap-table detail body — the preference summary line, the share-class stack and
// the source caveat. Rendered inside the Cap table modal (see CompanyRow) so it
// doesn't occupy the always-open expander by default.
function CapTableDetail({ company }) {
  return (
    <TableScroll>
      {company.lastRound && (
        <div style={{ ...sans, fontSize: FS.body, color: "var(--ink-color-global-text-subtle)", marginBottom: 12 }}>
          Last priced round: <strong style={{ color: "var(--ink-color-global-text-default)" }}>{roundLabel(company.lastRound.round)}</strong>
          {company.lastRound.postMoney ? ` · ${fmtM(company.lastRound.postMoney)} post-money` : ""}
          {company.lastRound.date ? ` · ${company.lastRound.date}` : ""}
        </div>
      )}
      <PrefStackTable company={company} />
      {/* Explains why the Company-valuation dropdown doesn't show on Scenario
          inputs for this company (see companyReferenceExit) — the cap table is
          where a reader can actually see the missing data (no lastRound above,
          every class's OIP blank below), so the explanation lives here. */}
      {companyReferenceExit(company) <= 0 && (
        <SourceNote>
          No priced round or original issue price (OIP) data — you won't be able to reprice this company based on company valuation.
        </SourceNote>
      )}
    </TableScroll>
  );
}

const StatusChip = ({ variant, children }) => (
  <span className={`tag tag--${variant}`}>{children}</span>
);

// Freezes the FV column so a reprice can't reflow the row: under auto table-layout
// only FV's header ("FV") is narrower than a large value, so it alone grew a digit
// mid-drag and shoved its neighbours. 88 = widest cell the $B roll-up yields (an
// 8-char delta ~"−$999.9M" + padding). Auto layout is kept (not fixed) so Company
// compresses on resize instead of collapsing; no-op for Invested/MOIC/Deal IRR.
const NUM_COL_MIN_W = 88;
// nowrap: a wrapped value would break the fixed two-line cellStack height.
const numTd = { ...inkNum, textAlign: "right", fontSize: FS.value, whiteSpace: "nowrap", minWidth: NUM_COL_MIN_W };
// FV/MOIC/Deal IRR cells can show a second (change) line when repriced — see
// StackedValue below for how the value stays centred and the row height stays
// fixed (no mid-drag jitter).
const VAL_LINE = { lineHeight: 1.1 };
const DELTA_BASE = { ...SMALL_1, fontVariantNumeric: "tabular-nums" };
const cellStack = { position: "relative", height: 34, display: "flex", flexDirection: "column", justifyContent: "center" };
// Primary value centred in the row (so it lines up with the single-line columns);
// the optional change line is hung just below it with absolute positioning so it
// doesn't lift the value off-centre. cellStack's fixed height keeps the row from
// changing height when the change line appears/disappears mid-drag.
const StackedValue = ({ children, delta, up }) => (
  <div style={cellStack}>
    <div style={{ position: "relative" }}>
      <div style={VAL_LINE}>{children}</div>
      {delta != null && (
        <div style={{ ...DELTA_BASE, display: "inline-flex", alignItems: "center", gap: 3, color: up >= 0 ? "var(--ink-color-global-feedback-positive-strong)" : "var(--ink-color-global-feedback-negative-strong)", position: "absolute", top: "100%", right: 0, whiteSpace: "nowrap" }}>
          <DeltaCaret up={up >= 0} />{delta}
        </div>
      )}
    </div>
  </div>
);

// Fixed Status-column width sized for the widest chip ("Exited · realized").
// Pinning the last column stops the table reflowing when "Show realized" toggles.
const STATUS_COL_W = 132;

// Reported-metrics time series (Carta Data Collection) — a compact line chart with
// a metric dropdown, rendered in the company expander. Values are the company's own
// reported figures (revenue/ARR/EBITDA/…), in the metric's own currency.
const MT_W = 720, MT_H = 210, MT_PL = 10, MT_PR = 16, MT_PT = 22, MT_PB = 26;
function MetricTrend({ financials }) {
  const all = (financials?.series || []).filter((s) => s.points && s.points.length);
  const [key, setKey] = useState(all[0]?.key);
  const [hoverI, setHoverI] = useState(null); // hovered column index
  if (!all.length) return null;
  const s = all.find((x) => x.key === key) || all[0];
  const pts = s.points;
  const isMoney = s.unit === "Dollar";
  const fmtV = (v) => (isMoney ? fmtRev(v, s.currency) : Math.round(v).toLocaleString());
  const vals = pts.map((p) => p.v);
  const lo = Math.min(0, ...vals), hi = Math.max(0, ...vals), span = hi - lo || 1;
  // column geometry — one bar per period, centered in its slot
  const slotW = (MT_W - MT_PL - MT_PR) / pts.length;
  const bx = (i) => MT_PL + (i + 0.5) * slotW;
  const barW = Math.min(slotW * 0.66, 26);
  const y = (v) => MT_PT + (1 - (v - lo) / span) * (MT_H - MT_PT - MT_PB);
  const last = pts[pts.length - 1];
  const hv = hoverI != null && hoverI < pts.length ? hoverI : null; // valid hovered index (pts change with metric)
  const shown = hv != null ? pts[hv] : last; // hero tracks the hovered column, else latest
  // Per-column x labels — infer cadence from the median gap between periods, then
  // label EVERY column ("Qn 'YY" for quarterly/monthly, "YYYY" for annual) instead
  // of only tagging the first bar of each year. Thin out (keeping first + last) only
  // when a long series would otherwise overlap.
  const parseD = (d) => { const [y, m, day] = (d || "").split("-").map(Number); return Date.UTC(y || 1970, (m || 1) - 1, day || 1); };
  const gaps = pts.slice(1).map((p, i) => (parseD(p.d) - parseD(pts[i].d)) / 86400000);
  const avgGap = gaps.length ? gaps.reduce((a, b) => a + b, 0) / gaps.length : 365;
  const annual = avgGap >= 300;
  const xLabel = (d) => {
    const [y, m] = (d || "").split("-").map(Number);
    return annual ? String(y) : `Q${Math.floor(((m || 1) - 1) / 3) + 1} '${String(y).slice(2)}`;
  };
  const labelStep = Math.max(1, Math.ceil(pts.length / 9)); // ≤ 9 labels so they never collide
  const selStyle = { ...sans, fontSize: FS.body, padding: "3px 6px", background: "var(--ink-color-global-surface-background-default)", color: "var(--ink-color-global-text-default)", border: `1px solid var(--ink-color-global-border-subtle)`, borderRadius: 4 };
  return (
    <div style={{ margin: "4px 0 16px" }}>
      {/* Headline: the SELECTED metric's value AND its period date — tracks both the
          dropdown and the hovered column (falls back to the latest period). */}
      <div style={{ display: "flex", alignItems: "flex-end", gap: 14, flexWrap: "wrap", marginBottom: 8 }}>
        <div>
          <SubLabel style={{ marginBottom: 3 }}>{s.label}</SubLabel>
          <span style={{ ...tightSans, fontSize: FS.display, fontWeight: 700, color: shown.v < 0 ? "var(--ink-color-global-feedback-negative-strong)" : "var(--ink-color-global-text-default)", lineHeight: 1 }}>{fmtV(shown.v)}</span>
          <span style={{ ...sans, fontSize: FS.small, fontWeight: 600, color: "var(--ink-color-global-text-subtle)", marginLeft: 10 }}>{shown.d}</span>
        </div>
        <span style={{ flex: 1 }} />
        <select value={s.key} onChange={(e) => { setKey(e.target.value); setHoverI(null); }} style={selStyle} aria-label="Metric">
          {all.map((m) => <option key={m.key} value={m.key}>{m.label}</option>)}
        </select>
        <span style={{ ...sans, fontSize: FS.small, color: "var(--ink-color-global-text-subtle)", paddingBottom: 3 }}>
          Carta Data Collection · {pts.length} period{pts.length === 1 ? "" : "s"}
        </span>
      </div>
      {pts.length < 2 ? (
        <div style={{ ...sans, fontSize: FS.small, color: "var(--ink-color-global-text-subtle)" }}>Single reported period.</div>
      ) : (
        <svg viewBox={`0 0 ${MT_W} ${MT_H}`} style={{ width: "100%", display: "block", overflow: "visible" }} role="img" aria-label={`${s.label} over time`}
          onMouseLeave={() => setHoverI(null)}>
          <defs>
            <linearGradient id="mt-bar" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={"var(--ink-color-global-link-default)"} stopOpacity="0.95" />
              <stop offset="100%" stopColor={"var(--ink-color-global-link-default)"} stopOpacity="0.4" />
            </linearGradient>
          </defs>
          {/* baseline (dashed only when values go negative) */}
          <line x1={MT_PL} x2={MT_W - MT_PR} y1={y(0)} y2={y(0)} style={{ stroke: "var(--ink-color-global-border-subtle)" }} strokeWidth="1" strokeDasharray={lo < 0 ? "3 3" : undefined} />
          {pts.map((p, i) => ((i % labelStep === 0 || i === pts.length - 1) ? (
            <text key={"x" + i} x={bx(i)} y={MT_H - 6} textAnchor="middle" style={{ ...sans, fontSize: FS.micro, fill: hv === i ? "var(--ink-color-global-text-default)" : MICRO }}>{xLabel(p.d)}</text>
          ) : null))}
          {pts.map((p, i) => {
            const yv = y(p.v), y0 = y(0);
            const top = Math.min(yv, y0), h = Math.max(1.5, Math.abs(yv - y0));
            const isLast = i === pts.length - 1;
            // wider transparent hit area so the whole slot is hoverable, not just the bar
            return (
              <g key={i} style={{ cursor: "pointer" }} onMouseEnter={() => setHoverI(i)}>
                <rect x={bx(i) - slotW / 2} y={MT_PT} width={slotW} height={MT_H - MT_PT - MT_PB} fill="transparent" />
                <rect x={bx(i) - barW / 2} y={top} width={barW} height={h} rx="3"
                  style={{ fill: p.v < 0 ? "var(--ink-color-global-feedback-negative-strong)" : "url(#mt-bar)" }} opacity={hv == null ? (isLast ? 1 : 0.9) : (i === hv ? 1 : 0.4)} />
              </g>
            );
          })}
          {/* hovered column: value label just above the bar (below for negatives) */}
          {hv != null && (() => {
            const pv = pts[hv].v, col = pv < 0 ? "var(--ink-color-global-feedback-negative-strong)" : "var(--ink-button-background-color-primary-base-default)";
            const ly = Math.max(MT_PT - 4, Math.min(MT_H - 4, pv < 0 ? y(pv) + 15 : y(pv) - 7));
            return <text x={bx(hv)} y={ly} textAnchor="middle" style={{ ...inkNum, fontSize: FS.body, fontWeight: 700, fill: col }}>{fmtV(pv)}</text>;
          })()}
        </svg>
      )}
    </div>
  );
}

// Position-level aggregates + the current (slider-driven) fair value for one
// company. The single home for the `curFv` formula (live + repriceable → the
// marks move it, otherwise the Carta base) and the cartaFv/cost/proceeds
// reducers, so dealIrrOf, CompanyRow and the map read identical values and
// can't drift. `curFv` is the sum of `stakes`, its per-fund split: each fund's
// current value and its change vs the Carta mark.
// `repriceState` is the companyRepriceState() result (needs canReprice).
function companyFvState(company, { canReprice }) {
  const live = company.includeInNav && !company.archived;
  const totalFv = company.positions.reduce((s, p) => s + (p.cartaFv || 0), 0);
  const totalCost = company.positions.reduce((s, p) => s + (p.cost || 0), 0);
  const totalProceeds = company.positions.reduce((s, p) => s + (p.proceeds || 0), 0);
  const byFund = new Map();
  for (const p of company.positions) {
    const uplift = live && canReprice ? positionReprice(company, p, { live }).uplift : 0; // uplift already vs Carta
    const stake = byFund.get(p.fundId) || { fundId: p.fundId, value: 0, delta: 0 };
    stake.value += (p.cartaFv || 0) + uplift;
    stake.delta += uplift;
    byFund.set(p.fundId, stake);
  }
  const stakes = [...byFund.values()];
  const curFv = stakes.reduce((s, st) => s + st.value, 0);
  return { live, totalFv, totalCost, totalProceeds, curFv, stakes };
}

// What a modeled exit (the Realize toggle) pays out for this one company, as the
// fund waterfall sees it: each of its funds' LP distributions and banked carry with
// the exit on (`fundStates`, what Fund impact shows), less the same fund with it off.
// Reuses computeFundStates so the make-whole and carry split can't drift from Fund
// impact. Null when the toggle isn't in effect (`hasModeledExit`, the rule
// computeFundStates uses to count the exit).
function companyExitCash(company, snapshot, portfolio, fundStates) {
  if (!fundStates || !hasModeledExit(company)) return null;
  const fundIds = new Set(company.positions.map((p) => p.fundId));
  const on = fundStates.filter((f) => fundIds.has(f.id));
  const off = computeFundStates(snapshot, {
    ...portfolio, companies: portfolio.companies.map((x) => (x.id === company.id ? { ...company, exited: false } : x)),
  }).filter((f) => fundIds.has(f.id));
  const total = (key) => on.reduce((s, f, i) => s + f[key] - off[i][key], 0);
  return { lpDistributed: total("lpDistributed"), carryBanked: total("carryBanked") };
}

// A company on the map: companyFvState's per-fund stakes (its boxes) and their
// sum `curFv` (the value its table row shows). `delta` is null when the stake
// isn't repriced. A realized company has no current value, so no stakes to draw.
function companyFundValues(company, updateCompany) {
  if (company.realized) return { stakes: [], curFv: 0 };
  const { stakes, curFv } = companyFvState(company, companyRepriceState(company, updateCompany));
  return { stakes: stakes.map((st) => ({ ...st, delta: Math.abs(st.delta) > DELTA_MONEY.eps ? st.delta : null })), curFv };
}

// A company's scenario Deal IRR — Carta's reported IRR shifted by the reprice's
// modeled effect at the fund's exit horizon. Single source of truth so the sort
// key and the rendered cell can't drift: both the sort comparator and CompanyRow
// derive it from this + the shared companyFvState. Returns null when no IRR is defined.
function dealIrrOf(company, assumptions, snapshot, updateCompany) {
  const { totalFv, totalProceeds, curFv } = companyFvState(company, companyRepriceState(company, updateCompany));
  return scenarioDealIrr({
    positions: company.positions, exitDate: exitHorizonFor(assumptions, snapshot, company.fundId),
    cartaIrr: company.dealIrr ?? null, baseValue: totalFv,
    repricedValue: curFv * retainedFraction(company),
    interim: companySecondaryLegs(company, snapshot?.source?.navAsOf),
    proceeds: totalProceeds, realized: company.realized,
  });
}

// Company-level secondary cash, grouped by date — the Deal IRR's interim legs.
function companySecondaryLegs(company, navAsOf) {
  const byDate = {};
  for (const p of company.positions) {
    for (const e of secondaryEvents(company, p, { navAsOf })) {
      if (!e.date) continue;
      byDate[e.date] = (byDate[e.date] || 0) + e.cash;
    }
  }
  return Object.entries(byDate).map(([date, amount]) => ({ date, amount }));
}

function CompanyRow({ company, updateCompany, assumptions, snapshot, onToggle, ownership, onHoverChange }) {
  const { uplift, canReprice } = companyRepriceState(company, updateCompany);
  // FV aggregates + curFv from the shared helper so this row and dealIrrOf agree
  const { live, totalFv, totalCost, totalProceeds, curFv } = companyFvState(company, { canReprice });
  // Firm fully-diluted ownership + the forward "dilution guard" (ownership after
  // the company's modeled future dilution). ownInfo.pct is null when Carta has no
  // ownership on file (unconverted SAFEs / PERCENTAGE=0).
  const ownInfo = companyOwnership(company, ownership);
  const ownDiluted = ownInfo.pct != null && (company.futureDilution ?? 0) > 0;
  const repriced = canReprice && !company.archived && Math.abs(uplift) > DELTA_MONEY.eps;
  const markDate = company.positions.reduce((m, p) => { const d = positionMarkDate(p); return d > m ? d : m; }, "");

  const soldPct = 1 - retainedFraction(company);
  const status = company.realized
    ? <StatusChip variant="fb-info">Exited · realized</StatusChip>
    : company.defunct
    ? <StatusChip variant="flex-gray-light">Out of business</StatusChip>
    : soldPct > 0 && live
    ? <StatusChip variant="fb-info">{`Partly sold · ${fmtPct(soldPct, 0)}`}</StatusChip>
    : repriced
    ? <StatusChip variant="flex-yellow-light">Repriced</StatusChip>
    : hasModeledExit(company)
    ? <StatusChip variant="fb-info">Exited · in DPI</StatusChip>
    : <span style={{ ...inkNum, color: "var(--ink-color-global-text-subtle)" }}>—</span>;

  // ── unified FV / MOIC: the CURRENT (slider-driven) values, with the change
  //    vs the Carta mark shown as a green/red increment when the slider's moved.
  //    curFv / totalFv / totalCost come from companyFvState above.
  const cartaMoic = totalCost > 0 && totalFv > 0 ? totalFv / totalCost : null;
  const curMoic = company.realized
    ? (totalCost > 0 && totalProceeds > 0 ? totalProceeds / totalCost : null)
    : (totalCost > 0 && curFv > 0 ? curFv / totalCost : null);
  const moicDelta = (!company.realized && repriced && cartaMoic != null && curMoic != null) ? curMoic - cartaMoic : null;

  // ── Deal IRR: Carta's reported deal IRR, anchored, then shifted by the reprice's
  //    modeled effect at the fund's assumed exit horizon (gross of fund fees/carry).
  //    Ties out to Carta at rest; moves WITH MOIC when repriced (both are the same
  //    fact for a fixed hold), so a moving MOIC never sits beside a frozen IRR.
  const dealIrr = dealIrrOf(company, assumptions, snapshot, updateCompany);
  const irrDelta = (!company.realized && repriced && company.dealIrr != null && dealIrr != null)
    ? dealIrr - company.dealIrr : null;

  // repriced rows get a left-edge stripe (Ink NewTable.Stripe pattern) instead
  // of a full-row tint. Clicking the row opens the company's detail in a
  // modal (CompanyModal, rendered by Companies) rather than expanding inline.
  return (
    <tr onClick={onToggle} data-testid={`co-row-${company.slug}`}
      data-datum-id={company.id} data-datum-type="company" data-datum-label={company.name}
      onMouseEnter={() => onHoverChange?.(company.id)} onMouseLeave={() => onHoverChange?.(null)}
      style={{ cursor: "pointer", opacity: company.defunct ? 0.6 : 1 }}>
      <td style={{ position: "relative", paddingLeft: 10 }}>
        {repriced && (
          <span aria-hidden title="Repriced" style={{ position: "absolute", left: 0, top: 0, bottom: -1, width: 4, background: "var(--stripe-repriced)" }} />
        )}
        <div style={{ display: "flex", alignItems: "center", gap: 9 }}>
          <span title={`${companyFundIds(company).join(" · ")} · ${company.positions.length} pos`}
            style={{ ...sans, fontSize: FS.value, fontWeight: 400, color: "var(--ink-color-global-text-default)", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis", maxWidth: 200 }}>
            {company.name}
          </span>
          {company.financials?.series?.length > 0 && (
            <InfoTip portal placement="top" trigger={
              <IconBadge label="Has reported financials" fillRule="evenodd" clipRule="evenodd"
                path="M11.8 2.65q1.13.1 2.07.52 1.26.59 2.03 1.62t.88 2.4v.42h-1.66l-.03-.21-.02-.15a3 3 0 0 0-.62-1.62 3.4 3.4 0 0 0-1.4-1.06 5 5 0 0 0-1.25-.3v5.9l.47.1q2.5.55 3.65 1.6l.27.25-.04.02q.9 1.02.9 2.63 0 1.38-.75 2.44-.75 1.04-2.09 1.6-1.08.46-2.42.53v1.68h-1.55v-1.7a8 8 0 0 1-2.18-.5 5 5 0 0 1-1.94-1.35l-.2-.26A4.6 4.6 0 0 1 5 14.78v-.41h1.65l.03.2.02.15v.01q.11.93.67 1.6.57.69 1.54 1.08l.18.06q.54.18 1.16.24v-6.2l-.18-.04a7.5 7.5 0 0 1-3.5-1.58 3.7 3.7 0 0 1-1.15-2.83v-.02q0-1.3.74-2.31a5 5 0 0 1 2-1.57 7 7 0 0 1 2.1-.51V.97h1.54zm.01 15.1q.91-.06 1.61-.33l.23-.1a3 3 0 0 0 1.2-.95q.51-.67.51-1.56v-.01q0-1.15-.77-1.8a6.5 6.5 0 0 0-2.75-1.15h-.03zM10.27 4.26q-.75.08-1.33.3-.86.38-1.34 1v.01q-.47.6-.47 1.46 0 1.09.77 1.75.74.64 2.37 1.05z" />
            }>
              Financials available through Carta Data Collection
            </InfoTip>
          )}
          {company.capTable?.available && (
            <InfoTip portal placement="top" trigger={
              <IconBadge label={company.capTable.hasPrefTerms ? "Detailed cap table with liquidation preferences" : "Detailed cap table available"}
                fillRule="evenodd" clipRule="evenodd"
                path="M13.8 2a.7.7 0 0 0-1-.7l-10.4 2c-.4 0-.6.3-.6.7v16c0 .4.3.8.7.8H20c.4 0 .8-.4.8-.8v-9.7c0-.4-.3-.7-.7-.8l-6.4-.8V2Zm0 8.2v9h5.4V11l-5.4-.7Zm-1.6-7.3-9 1.7v14.7h2V12h1.5v7.3h2V7h1.6v12.3h2V2.9Z" />
            }>
              {company.capTable.hasPrefTerms
                ? "Cap table and liquidation preferences available"
                : "Cap table available"}
            </InfoTip>
          )}
        </div>
      </td>
      <td style={numTd}>{fmtM(totalCost)}</td>
      <td style={numTd}>
        <StackedValue up={uplift}
          delta={!company.realized && repriced ? fmtM(Math.abs(uplift)) : null}>
          {company.realized ? "—" : fmtM(curFv)}
        </StackedValue>
      </td>
      <td style={numTd}>{markDate ? fmtAsOf(markDate) : "—"}</td>
      <td style={numTd}>
        <StackedValue up={moicDelta ?? 0}
          delta={moicDelta != null && Math.abs(moicDelta) >= 0.05 ? fmtX(Math.abs(moicDelta), 1) : null}>
          {curMoic == null ? "—" : fmtX(curMoic, 1)}
        </StackedValue>
      </td>
      <td style={{ ...numTd, color: dealIrr == null ? "var(--ink-color-global-text-subtle)" : dealIrr >= 0 ? "var(--ink-color-global-feedback-positive-strong)" : "var(--ink-color-global-feedback-negative-strong)" }}
        title={COLUMN_HELP.irr}>
        <StackedValue up={irrDelta ?? 0}
          delta={irrDelta != null && Math.abs(irrDelta) >= 0.001 ? fmtPct(Math.abs(irrDelta)) : null}>
          {dealIrr == null ? "—" : fmtPct(dealIrr)}
        </StackedValue>
      </td>
      <td style={numTd}
        title={ownInfo.pct == null
          ? "No Carta ownership on file (e.g. unconverted SAFE, or ownership not yet recorded)."
          : ownDiluted
          ? `Firm fully-diluted ownership; ${fmtOwn(ownInfo.postDilution)} after ${fmtPct(company.futureDilution)} expected future dilution.`
          : "Firm fully-diluted ownership (Carta cap-table records)."}>
        <StackedValue up={ownDiluted ? -1 : 0}
          delta={ownDiluted ? fmtOwn(ownInfo.postDilution) : null}>
          {ownInfo.pct == null ? "—" : fmtOwn(ownInfo.pct)}
        </StackedValue>
      </td>
      <td style={{ textAlign: "left", width: STATUS_COL_W }}>{status}</td>
    </tr>
  );
}

// A company's detail window — opened from its table row or its box on the map,
// so both views show the same tabs, sliders and Returns preview.
// Click-to-type reserve amount: the dilution is implied from it (bare number = millions).
export function ReserveInput({ amount, max, onCommit, locked }) {
  const [edit, setEdit] = useState(null); // { text, initial } — initial is the prefill
  const style = { ...inkNum, fontSize: FS.value, fontWeight: 700, color: "var(--ink-color-global-text-default)" };
  // Leaving the field untouched leaves the company unchanged (reserve → dilution is not
  // one-to-one: a 50% dilution shows $0, which would read back as 30%).
  const commit = () => {
    if (edit && edit.text !== edit.initial) {
      const n = parseAmount(edit.text);
      if (n != null) onCommit(n);
    }
    setEdit(null);
  };
  if (edit == null) {
    const open = () => { if (locked) return; const t = fmtAmountInput(amount); setEdit({ text: t, initial: t }); };
    return (
      <button onClick={open} disabled={locked || !(max > 0)}
        title={locked ? "Locked — duplicate into a scenario to edit" : "Click to type a reserve amount — dilution is implied"}
        style={{ ...style, background: "transparent", border: "none", borderBottom: "1px dashed var(--ink-color-global-text-subtle)", padding: 0, cursor: locked ? "not-allowed" : "text" }}>
        {fmtM(amount)}
      </button>
    );
  }
  return (
    <input autoFocus aria-label="Reserve amount" className="numin" type="text" inputMode="decimal" value={edit.text}
      onFocus={(e) => e.target.select()} onChange={(e) => setEdit({ ...edit, text: e.target.value })} onBlur={commit}
      onKeyDown={(e) => { if (e.key === "Enter") commit(); if (e.key === "Escape") setEdit(null); }}
      title={`Amount in millions, or add k/m/b — up to ${fmtM(max)}`}
      style={{ ...style, width: 90, padding: "1px 6px" }} />
  );
}

function CompanyModal({ company, onClose, updateCompany, refDate, staleDays, assumptions, portfolio, snapshot, readOnly, onOpenCompany, ownership, onDragStart, onDragEnd, fundStates, firmFigs, sliceName, fundScope, onOpenFundSection }) {
  // which detail sub-modal is open — 'positions' | 'captable' | 'financials' |
  // 'partialsales' | null (null = the Scenario-inputs tab, the default)
  const [openModal, setOpenModal] = useState(null);
  // Which scenario slider (if any) is actively being dragged — "mark" | "dilution" |
  // null. Real pointer-down through pointer-up only (RepriceControl's
  // `onDraggingChange`, distinct from onDragStart/onDragEnd, which also fire on
  // instant chip/reset clicks). Drives the Returns-preview panel's fade treatment:
  // NOT by watching whether a row's value visibly moved (a slow drag can take many
  // renders to cross a rounding boundary even though it IS affecting the metric —
  // that read the fade as "unaffected" when it was really just "hasn't ticked over
  // yet"), but from a precomputed affects-map of which slider touches which row
  // (see ReturnsPreviewContent/FundCard's `dim` props in PerformanceSidebarV2.jsx).
  const [draggingSlider, setDraggingSlider] = useState(null);
  const { cfg, dilutionCfg, uplift, canReprice } = companyRepriceState(company, updateCompany);
  // What Realize sells at is priced by the engine, so its label is in the PRICING mode's units
  // (an unchosen mode is MOIC here even while the slider above shows Company valuation).
  const realizeCfg = saleRepriceConfig(company, null, () => {});
  // FV aggregates + curFv from the shared helper so this row and dealIrrOf agree
  const { live, totalFv, totalCost, totalProceeds, curFv } = companyFvState(company, { canReprice });
  // Reserve earmarked for THIS company — the same reserves.js rule as the sidebar total.
  const defended = dilutionDefended(company.futureDilution);
  const markFvGross = company.positions.reduce((s, p) => s + positionReprice(company, p, { live: true, dilution: 0 }).repricedFv, 0);
  const companyReserve = reserveForDilution(markFvGross, company.futureDilution);
  const maxReserve = reserveForDilution(markFvGross, 0);
  // Typing a reserve amount sets the dilution it implies (same lever as the slider).
  const setReserve = (amount) => {
    const dil = dilutionForReserve(markFvGross, amount);
    if (dil != null) { trackClick("FundModeling.Companies.SetReserve"); updateCompany(company.id, { futureDilution: dil, includeInNav: true }); }
  };
  // Baseline counterpart for the Company-impact delta — shares its formula
  // with reserves.js's baseReservesEarmarked via companyBaseReserve, so the
  // two never drift apart.
  const companyReserveBase = companyBaseReserve(company);
  // marginal split per fund — exact while the fund is above its LP make-whole line
  let lpSplit = 0, carrySplit = 0, baseLp = 0, baseCarry = 0;
  for (const p of company.positions) {
    const u = positionReprice(company, p, { live }).uplift;
    const c = carryRateFor(assumptions, p.fundId);
    lpSplit += u * (1 - c);
    carrySplit += u * c;
    baseLp += (p.cartaFv || 0) * (1 - c);
    baseCarry += (p.cartaFv || 0) * c;
  }
  // Company's LP NAV / carry, split from the same marginal per-fund carry rate as
  // lpSplit/carrySplit above — an approximation (ignores the fund's preferred-return
  // hurdle) that ties out to FV exactly: curLp + curCarry === curFv.
  const curLp = baseLp + lpSplit;
  const curCarry = baseCarry + carrySplit;
  // A modeled exit converts the whole holding to cash on the exit date: none of it is
  // left as NAV, and the proceeds are distributions (the same move Fund impact shows).
  const exitCash = useMemo(() => companyExitCash(company, snapshot, portfolio, fundStates), [company, snapshot, portfolio, fundStates]);
  const hasBasis = company.positions.some((p) => p.markBasisB);
  // Firm fully-diluted ownership + the forward "dilution guard" (ownership after
  // the company's modeled future dilution). ownInfo.pct is null when Carta has no
  // ownership on file (unconverted SAFEs / PERCENTAGE=0).
  const ownInfo = companyOwnership(company, ownership);
  const ownDiluted = ownInfo.pct != null && (company.futureDilution ?? 0) > 0;

  // ── Accordion summary strip: FV / LP NAV / Carry, each a current (scenario)
  //    value + its change vs the Carta mark, plus ownership when a detailed
  //    Carta cap table is on file. Ownership's headline is the post-dilution figure — the same
  //    "current scenario value" convention as the other three tiles — with the
  //    pre-dilution Carta-on-file pct as the reference delta (signed negative,
  //    since dilution only ever reduces ownership).
  // Feeds the modal's Returns-preview sidebar (Company impact section) — raw
  // numeric value + fmt fn, matching the Row component Firm/Fund impact
  // already use there, rather than the pre-formatted strings a StatBar needs.
  //
  // Company impact's own Deal IRR row (below) prioritizes THIS company's exit
  // timing over the fund-wide horizon when it's been set (Realize toggled on,
  // with its own exit-timing slider) — the table's dealIrr (further down)
  // always uses the fund-wide horizon, matching its column-wide comparability.
  // Falls back to the same fund-wide horizon dealIrrOf uses when no
  // per-company timing exists, so an un-realized company shows the same
  // figure either way.
  const companyExitDate = company.exited && company.exitTimingQ != null
    ? quarterOffsetDate(snapshot?.source?.navAsOf, company.exitTimingQ)
    : exitHorizonFor(assumptions, snapshot, company.fundId);
  const companyDealIrr = scenarioDealIrr({
    positions: company.positions, exitDate: companyExitDate,
    cartaIrr: company.dealIrr ?? null, baseValue: totalFv,
    repricedValue: curFv * retainedFraction(company),
    interim: companySecondaryLegs(company, snapshot?.source?.navAsOf),
    proceeds: totalProceeds, realized: company.realized,
  });
  const companyDealIrrDelta = company.dealIrr != null && companyDealIrr != null
    ? companyDealIrr - company.dealIrr : null;
  const exitYear = companyExitDate ? companyExitDate.slice(0, 4) : "—";
  // Realized (booked) exits show no row at all; a modeled exit shows $0 left after the
  // exit, against the Baseline holding, with the proceeds as distributions below.
  const holdRow = (key, label, cur, delta, baseVal) => (company.realized ? { key, label, value: null, delta: null, fmt: fmtM, eps: DELTA_MONEY.eps }
    : exitCash ? { key, label: `${label} · after exit ${exitYear}`, value: 0, delta: -baseVal, fmt: fmtM, eps: DELTA_MONEY.eps }
    : { key, label, value: cur, delta, fmt: fmtM, eps: DELTA_MONEY.eps });
  const companyImpactRows = [
    holdRow("fv", "Fair value", curFv, uplift, totalFv),
    holdRow("lpnav", "LP NAV", curLp, lpSplit, baseLp),
    holdRow("carry", "Carry", curCarry, carrySplit, baseCarry),
    exitCash && { key: "exitDist", label: `LP distributions · exit ${exitYear}`, value: exitCash.lpDistributed, fmt: fmtM,
      delta: exitCash.lpDistributed, eps: DELTA_MONEY.eps },
    exitCash && { key: "exitCarry", label: `Carry realized · exit ${exitYear}`, value: exitCash.carryBanked, fmt: fmtM,
      delta: exitCash.carryBanked, eps: DELTA_MONEY.eps },
    { key: "dealIrr", label: `Deal IRR · exit ${exitYear}`,
      value: companyDealIrr, fmt: fmtPct, delta: companyDealIrrDelta, eps: 0.001 },
    // The delta is computed from pct/postDilution rounded to fmtOwn's OWN display
    // precision first, not the raw difference — otherwise "3.6% → 2.5%" (each
    // independently rounded) can show a delta like "▼1.0%" instead of the "1.1%"
    // the two visible endpoints imply, since the underlying unrounded values
    // (e.g. 3.55% and 2.55%) round differently on their own than their exact
    // difference does. Rounding first keeps the displayed numbers self-consistent.
    companyHasCapTable(company) && { key: "own", label: "Fully-diluted ownership",
      value: ownInfo.pct == null ? null : ownInfo.postDilution, fmt: fmtOwn,
      delta: ownInfo.pct == null ? null : -(roundToOwnDisplay(ownInfo.pct) - roundToOwnDisplay(ownInfo.postDilution)), eps: 0.0001 },
    { key: "reserve", label: "Reserves earmarked",
      value: company.realized || company.defunct || company.archived ? null : companyReserve, fmt: fmtM,
      delta: company.realized || company.defunct || company.archived ? null : companyReserve - companyReserveBase, eps: DELTA_MONEY.eps },
  ].filter(Boolean);
  // gates the Financials button — same "usable reported-metric series" check the
  // trend chart itself applies inside the modal
  const hasFinancials = (company.financials?.series || []).some((sr) => sr.points && sr.points.length);

  return (
    <Modal title={company.name} subtitle={sliceName && `Scenario: ${sliceName}`} width="xlarge"
      onClose={onClose}>
      <div style={{ display: "flex", gap: 28 }}>
      <div style={{ flex: "1 1 auto", minWidth: 0 }}>
          {/* headline: last-round context + details link (the FV/LP NAV/Carry/
              ownership figures live in the sidebar's Company impact section) */}
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 14, flexWrap: "wrap", marginBottom: 12 }}>
            <div style={{ flex: "1 1 420px" }}>
              {/* last-round context lives in the Cap table tab (cap-table data belongs
                  there, not in the modal headline) */}
              {(company.realized || company.defunct) && (
                <div style={{ ...sans, fontSize: FS.body, color: "var(--ink-color-global-text-subtle)" }}>
                  {company.realized && <>Crystallized exit · counts in DPI, not modeled · proceeds {fmtM(totalProceeds)} · {totalCost > 0 && totalProceeds > 0 ? fmtX(totalProceeds / totalCost, 1) : "—"} realized</>}
                  {company.defunct && <>Out of business · held at Carta marks</>}
                </div>
              )}
            </div>
            {onOpenCompany && company.corpUuid && (
              <Btn kind="link" onClick={(e) => { e.stopPropagation(); trackClick("FundModeling.Companies.OpenDetailsClick"); onOpenCompany(company.corpUuid); }} title="Open company page">
                Details ↗
              </Btn>
            )}
          </div>

          {/* Tabs switch what renders below, in place, rather than opening a
              separate stacked modal — same shell, same size, just a different
              peer view of this company. Ink's standard underline Tab recipe
              (the .ink-tabs/.ink-tab rules in theme.js's GLOBAL_CSS), not a bespoke style. */}
          <nav className="ink-tabs" role="tablist" style={{ marginBottom: 16 }}>
            {[
              { id: null, label: "Scenario inputs" },
              { id: "positions", label: "Positions" },
              { id: "captable", label: "Cap table" },
              { id: "financials", label: "Financials" },
              // Last: an advanced case. Users hunting for the exit reach for
              // Realize on Scenario inputs, not a plan of secondaries.
              { id: "partialsales", label: "Partial sales" },
            ].map((t) => {
              const active = openModal === t.id;
              return (
                <button key={t.label} type="button" role="tab" aria-selected={active}
                  className={`ink-tab${active ? " is-active" : ""}`}
                  onClick={(e) => { e.stopPropagation(); setOpenModal(t.id); }}>
                  {t.label}
                </button>
              );
            })}
          </nav>

          {openModal === "captable" && (
            companyHasCapTable(company)
              ? <CapTableDetail company={company} />
              : <EmptyState type="page" icon="setup" text="No detailed cap table on file for this company." />
          )}
          {openModal === "financials" && (
            hasFinancials
              ? <MetricTrend financials={company.financials} />
              : <EmptyState type="page" icon="pending" text="No reported financials on file for this company (Carta Data Collection)." />
          )}
          {openModal === "positions" && (
            <TableScroll><PositionsTable company={company} refDate={refDate} staleDays={staleDays} /></TableScroll>
          )}
          {openModal === "partialsales" && (
            <PartialSalesTab company={company} navAsOf={snapshot?.source?.navAsOf} locked={readOnly}
              updateCompany={updateCompany}
              defaultExitQ={Math.max(0, Math.min(EXIT_Q_MAX,
                quartersBetween(snapshot?.source?.navAsOf, exitHorizonFor(assumptions, snapshot, company.fundId))))}
              onDragStart={onDragStart} onDragEnd={onDragEnd} />
          )}

          {/* ── Scenario controls: valuation, dilution, realize ── */}
          {!openModal && cfg && (
            <div>
              <div>
                <div style={{ marginBottom: 24 }}>
                  {/* MOIC and Company valuation (liquidation waterfall) share one label
                      row — a caret dropdown swaps between them instead of a separate
                      toggle switch below. hasBasis companies (a $-basis mark on file)
                      keep the old plain label; that's a different, data-driven slider
                      mode this control doesn't apply to. The dropdown itself doesn't
                      render at all (falls back to the plain label below) when there's no
                      priced round or OIP on file — switching to Company valuation would
                      otherwise seed a $0 reference exit, and a control with nothing
                      reachable behind it reads better absent than shown-but-greyed-out. */}
                  <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 8 }}>
                    {valuationModeOffered(company) ? (
                      <ValuationModeChange company={company} updateCompany={updateCompany}
                        locked={readOnly}
                        label={companyIsWaterfall(company) ? "Company valuation" : "MOIC"}
                        infoTip={companyIsWaterfall(company) && (
                          <InfoTip label="What does Company valuation mean?" width={320}>
                            Values the fund's stake through the preference stack (see Cap table) at the slider valuation — floors the downside, converges to ownership × value. Independent of Realize. A transparent pragmatic estimate from the cap table's terms — not Carta's official waterfall engine.
                          </InfoTip>
                        )} />
                    ) : (
                      <PlainLabel style={{ marginBottom: 0 }}>
                        {hasBasis ? (companyIsWaterfall(company) ? "Company valuation (liquidation waterfall)" : "Company valuation")
                          : (companyIsWaterfall(company) ? "Company valuation" : "MOIC")}
                      </PlainLabel>
                    )}
                  </div>
                  <RepriceControl {...cfg} uplift={uplift} locked={readOnly} hidePresets showTick resetLabel="Carta mark"
                    trackId="FundModeling.Reprice.SetValue"
                    onReset={() => {
                      trackClick("FundModeling.Companies.ResetRepriceClick");
                      updateCompany(company.id, (c) => {
                        // Resets the MARK back to Carta — not Realize (one of the mark chips
                        // itself, so it must behave like any other mark change: never flips
                        // Realize off), and not the valuation MODE either — flipping the mode
                        // on reset would silently switch a company back to MOIC from Company
                        // valuation mode when "Carta mark" is clicked. In dollar mode (waterfall
                        // or hasBasis) reset valuationB to
                        // cfg.resetValue — the same reference exit / cartaRef repriceConfig
                        // already computed for THIS mode — instead of the MOIC-mode-only
                        // `defaultValuationB`. Preserve `exited`, and keep includeInNav/
                        // exitTimingQ consistent with whatever that stays.
                        const inDollarMode = companyIsWaterfall(c) || hasBasis;
                        return {
                          valuationB: inDollarMode ? (cfg.resetValue ?? null) : (c.defaultValuationB ?? null),
                          markMultiple: 1,
                          includeInNav: !!c.exited, exitTimingQ: c.exited ? c.exitTimingQ : 0,
                          futureDilution: 0,
                        };
                      });
                    }}
                    onDragStart={onDragStart} onDragEnd={onDragEnd} onDraggingChange={(d) => setDraggingSlider(d ? "mark" : null)} />
                </div>
                {/* Waterfall toggle + curve run below the full-width slider */}
                {hasBasis && companyHasCapTable(company) && !company.realized && !company.defunct && (() => {
                  const hasReferenceExit = companyReferenceExit(company) > 0;
                  return (
                    <div style={{ display: "flex", alignItems: "center", gap: 6, marginTop: 10 }}>
                      <Toggle small checked={!!company.waterfallMode} disabled={!hasReferenceExit}
                        onChange={(val) => {
                          trackClick("FundModeling.Companies.ToggleWaterfall");
                          updateCompany(company.id, val ? waterfallSeed : { waterfallMode: false });
                        }}
                        labels={["Liquidation waterfall applied", "Incorporate liquidation waterfall"]} locked={readOnly}
                        title={hasReferenceExit
                          ? "Values the fund's stake through the preference stack at the slider valuation — floors the downside, converges to ownership × value. Independent of Realize."
                          : "No priced round or OIP data available for Company valuation mode"} />
                      <InfoTip label="What does the liquidation waterfall toggle do?" width={320}>
                        Values the fund's stake through the preference stack (see Cap table) at the slider valuation — floors the downside, converges to ownership × value. Independent of Realize. A transparent pragmatic estimate from the cap table's terms — not Carta's official waterfall engine.
                      </InfoTip>
                    </div>
                  );
                })()}
                {companyIsWaterfall(company) && (
                  <div style={{ marginTop: 10 }}>
                    <WaterfallCurve company={company} />
                  </div>
                )}
              </div>
              {dilutionCfg && (
                <div style={{ marginBottom: 14 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                    <PlainLabel style={{ marginBottom: 0 }}>Expected future dilution</PlainLabel>
                    <InfoTip label="What does expected future dilution mean?" width={300}>
                      Haircuts this company's value to the fund by the % you expect future rounds to dilute the stake — lowers TVPI and DPI.
                    </InfoTip>
                  </div>
                  <div style={{ marginTop: 8 }}>
                    <RepriceControl {...dilutionCfg} locked={readOnly} hidePresets hideTick
                      trackId="FundModeling.Companies.SetFutureDilution"
                      onDragStart={onDragStart} onDragEnd={onDragEnd} onDraggingChange={(d) => setDraggingSlider(d ? "dilution" : null)} />
                  </div>
                  {/* Reserve-earmarked readout now sits below the (full-width) slider
                      instead of beside it — no more trailing column to share. */}
                  <div style={{ marginTop: 8 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                      <div style={{ ...sans, fontSize: FS.value, color: "var(--ink-color-global-text-subtle)" }}>
                        <ReserveInput amount={companyReserve} max={maxReserve} onCommit={setReserve} locked={readOnly} /> reserve earmarked
                      </div>
                      <InfoTip label="What does reserve earmarked mean?" width={320}>
                        {fmtPct(defended)} of dilution defended × {fmtM(markFvGross)} marked FV
                      </InfoTip>
                    </div>
                    {ownInfo.pct != null && (
                      <div style={{ ...sans, fontSize: FS.small, color: "var(--ink-color-global-text-subtle)", marginTop: 4 }}>
                        Ownership <strong style={{ ...inkNum, color: "var(--ink-color-global-text-default)" }}>{fmtOwn(ownInfo.pct)}</strong>
                        {" → "}
                        <strong style={{ ...inkNum, color: ownDiluted ? "var(--ink-color-global-feedback-negative-strong)" : "var(--ink-color-global-text-default)" }}>{fmtOwn(ownInfo.postDilution)}</strong>
                        {ownDiluted ? ` after ${fmtPct(company.futureDilution)} expected dilution` : " — no dilution modeled"}
                      </div>
                    )}
                  </div>
                </div>
              )}
              {/* ── Exit assumptions: everything that shapes how and when this
                  holding exits — realize, its quarter, and any partial sales.
                  The heading is a PlainLabel, like "MOIC" and "Expected future
                  dilution", so the section reads as one more block of the same stack. */}
              <div style={{ borderTop: "1px solid var(--ink-color-global-border-subtle)", paddingTop: 14 }}>
                <PlainLabel style={{ marginBottom: 12 }}>Exit assumptions</PlainLabel>
                <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                    <Toggle checked={!!company.exited}
                      onChange={(val) => {
                        trackClick("FundModeling.Companies.ToggleRealize");
                        updateCompany(company.id, { exited: val, includeInNav: true });
                      }}
                      labels={Array(2).fill(`Realize at ${realizeCfg.fmtVal(realizeCfg.value)} ${repricesByValuation(company) ? "valuation" : "MOIC"}`)}
                      locked={readOnly} textColor="var(--ink-color-global-text-default)"
                      title="Crystallize this holding's marked value into LP distributions (DPI) — runs the make-whole waterfall; LP NAV drops by the realized amount." />
                    <InfoTip label="What does Realize mean?" width={320}>
                      <div>Realize crystallizes this holding's marked value into LP distributions (DPI) — runs the make-whole waterfall; LP NAV drops by the realized amount.</div>
                      {companyHasCapTable(company) && !company.realized && !company.defunct && (
                        <div style={{ marginTop: 6 }}>Independent of <strong>Waterfall</strong>, which values the stake through the preference stack at the slider valuation instead of the flat mark.</div>
                      )}
                    </InfoTip>
                  </div>
                  {/* Realize is a toggle, not a checkbox — reads as "flip this on to
                      crystallize" like the other mark-adjacent switches (e.g. Waterfall).
                      Its label names the actual lever being pulled (MOIC vs. dollar
                      valuation) rather than the generic "this mark" — GPs/CFOs talk
                      about an exit in terms of company valuation, not MOIC (a per-fund
                      derived return, not the deal itself), so waterfall/hasBasis's $
                      slider reads "valuation" and the plain multiple slider reads "MOIC". */}
                  {company.exited && !company.realized && (
                    <ExitTimingSection company={company}
                      navAsOf={snapshot?.source?.navAsOf} locked={readOnly} updateCompany={updateCompany}
                      defaultExitQ={Math.max(0, Math.min(EXIT_Q_MAX,
                        quartersBetween(snapshot?.source?.navAsOf, exitHorizonFor(assumptions, snapshot, company.fundId))))}
                      onDragStart={onDragStart} onDragEnd={onDragEnd} />
                  )}
                  {/* Partial sales live on their own tab: a plan is a list, not one
                      more knob. The chips keep the plan visible without it. */}
                  {!company.realized && !company.defunct && (() => {
                    const sales = secondarySales(company);
                    const open = () => {
                      trackClick("FundModeling.Companies.ExitPlanOpen");
                      setOpenModal("partialsales");
                    };
                    if (!sales.length) {
                      return (
                        <div>
                          <Btn kind="link" onClick={open}
                            title="Model selling part of this stake before the exit">
                            Plan partial sales
                          </Btn>
                        </div>
                      );
                    }
                    return (
                      <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                        <span style={{ ...sans, fontSize: FS.body, color: "var(--ink-color-global-text-subtle)" }}>
                          Partial sales
                        </span>
                        {planChips(company, snapshot?.source?.navAsOf,
                          (id) => {
                            trackClick("FundModeling.Companies.ExitPlanRemoveSale");
                            updateCompany(company.id, { secondaries: sales.filter((s) => s.id !== id) });
                          }, readOnly)}
                        <Btn kind="link" onClick={open}>Edit plan</Btn>
                      </div>
                    );
                  })()}
                </div>
              </div>
            </div>
          )}

          {!openModal && company.notes && <p style={{ ...sans, fontSize: FS.body, color: "var(--ink-color-global-text-subtle)", lineHeight: 1.6, marginTop: 4 }}>{company.notes}</p>}
      </div>
      {fundStates && firmFigs && (
        <div style={{ flex: "0 0 300px" }}>
          <ReturnsPreviewContent fundStates={fundStates} firmFigs={firmFigs}
            fundScope={fundScope} snapshot={snapshot} portfolio={portfolio}
            onOpenFundSection={onOpenFundSection} activeFundIds={companyFundIds(company)}
            companyImpact={companyImpactRows} draggingSlider={draggingSlider}
            distributionsAffected={!!company.exited && !company.realized} />
        </div>
      )}
      </div>
    </Modal>
  );
}

/** Caret trigger beside the Mark label — lets MOIC and Company valuation
 *  (liquidation waterfall) share one control instead of a label plus a
 *  separate toggle switch. Selecting "Company valuation" does exactly what
 *  the old waterfall Toggle's onChange did (same valuationB seeding logic);
 *  selecting "MOIC" turns waterfallMode back off. */
function ValuationModeChange({ company, updateCompany, locked, label, infoTip }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  useDismissable(open, setOpen, ref);
  const isWaterfall = companyIsWaterfall(company);
  const select = (waterfall) => {
    setOpen(false);
    if (locked || waterfall === isWaterfall) return;
    updateCompany(company.id, waterfall ? waterfallSeed : { waterfallMode: false });
  };
  const toggle = () => setOpen((o) => !o);
  const linkColor = locked ? "var(--ink-color-global-text-disabled)" : "var(--ink-color-global-link-default)";
  return (
    // Label and caret are two separate buttons (both toggle the same dropdown) so
    // `infoTip` — a hover tooltip, not a dropdown trigger — can sit visually
    // between them ("Company valuation (?) ⌄") without living inside either
    // button (a nested button would eat its own click as a toggle). The
    // popover's `left: 0` is relative to THIS span, so it aligns with the
    // label's own left edge rather than the caret's (well to the label's right).
    <span ref={ref} style={{ position: "relative", display: "inline-flex", alignItems: "center", gap: 4 }}>
      <button onClick={toggle} disabled={locked} aria-haspopup="menu" aria-expanded={open}
        title={locked ? undefined : "Change valuation mode"}
        style={{ display: "inline-flex", alignItems: "center", background: "none", border: "none", padding: 0,
          cursor: locked ? "not-allowed" : "pointer" }}>
        <span style={{ ...sans, fontSize: FS.body, fontWeight: 400, color: linkColor }}>{label}</span>
      </button>
      {infoTip}
      <button onClick={toggle} disabled={locked} aria-haspopup="menu" aria-expanded={open}
        title={locked ? undefined : "Change valuation mode"}
        style={{ display: "inline-flex", alignItems: "center", background: "none", border: "none", padding: 0,
          cursor: locked ? "not-allowed" : "pointer" }}>
        <ChevronDownIcon size={16} strokeWidth={1.5}
          style={{ color: linkColor, transition: "transform .12s ease", transform: open ? "rotate(180deg)" : "rotate(0deg)" }} />
      </button>
      {open && (
        <div role="menu" className="popin" style={{ position: "absolute", top: "calc(100% + 6px)", left: 0, background: "var(--ink-color-global-surface-background-default)",
          border: `1px solid var(--ink-color-global-border-subtle)`, borderRadius: 6, minWidth: 190, zIndex: 50,
          boxShadow: POPOVER_SHADOW }}>
          <MenuItem role="menuitem" selected={!isWaterfall} checkmark onClick={() => select(false)}>MOIC</MenuItem>
          <MenuItem role="menuitem" selected={isWaterfall} checkmark onClick={() => select(true)}>Company valuation</MenuItem>
        </div>
      )}
    </span>
  );
}

/** Combined write-off / reset control — one "Reset" menu instead of
 *  two separate buttons, so the same actions work on "All Funds" too. */
function ResetMenu({ onZeroOut, onReset }) {
  return (
    <ActionMenu
      trigger={(p) => (
        // size="toolbar" matches the filter ribbon's other triggers (Dropdown, SearchInput, Filters)
        <Btn data-testid="reset-menu" size="toolbar" {...p}>Reset<ChevronDownIcon size={16} strokeWidth={1.5} /></Btn>
      )}
      items={[
        { label: "Zero out companies", onSelect: () => { trackClick("FundModeling.Companies.ZeroOutClick"); onZeroOut(); } },
        { label: "Reset to Carta marks", onSelect: () => { trackClick("FundModeling.Companies.ResetToCartaClick"); onReset(); } },
      ]} />
  );
}

// First-click direction per column — numeric/value columns lead with the
// biggest/most-recent first (desc), text and dates lead alphabetically/oldest
// first (asc). A second click on the same header reverses it.
const SORT_DEFAULT_DIR = { value: "desc", invested: "desc", az: "asc", mark: "desc", stale: "asc", irr: "desc", own: "desc" };

// Ink sortable header for the main portfolio grid. This table keeps its own
// sort machine (string keys, an always-sorted 2-state toggle, and the
// frozenOrder freeze-during-slider-drag), which the generic useTableSort does
// not model — so it stays bespoke, but shares the canonical <SortIcon> and the
// `.ink-sort-btn` styling so the header reads identically to every other table.
function SortableTh({ id, label, align = "right", sortBy, sortDir, onSort, style, hidden, help }) {
  const active = sortBy === id;
  const ariaSort = active ? (sortDir === "asc" ? "ascending" : "descending") : "none";
  // A column with `help` explains itself in a tooltip on hover/focus of the
  // header — no help icon and no underline.
  const button = (
    // tabIndex/aria-hidden when `hidden`: the real (non-clone) header stays scrolled
    // off-screen but in the DOM while its floating clone is showing — without this,
    // the off-screen buttons would still be reachable by Tab and announced by
    // screen readers as an invisible, confusing duplicate of the clone's controls.
    <button type="button" className="ink-sort-btn" onClick={() => onSort(id)} aria-label={`Sort by ${label}`}
      tabIndex={hidden ? -1 : 0} aria-hidden={hidden || undefined}>
      {/* right-aligned (numeric) columns lead with the icon, mirroring the right-aligned data below */}
      {align === "right" ? <><SortIcon />{label}</> : <>{label}<SortIcon /></>}
    </button>
  );
  return (
    <th style={{ textAlign: align, ...style }} aria-sort={ariaSort}>
      {/* portal: the tooltip escapes the table's scroll clip and the floating clone */}
      {help ? <InfoTip portal width={320} trigger={button}>{help}</InfoTip> : button}
    </th>
  );
}

// What each column means, shown on hover of the header. FV's source depends on
// the scenario: the locked baseline shows Carta's marks, any other scenario its
// own repricing.
const COLUMN_HELP = {
  value: {
    base: "Fair value for all holdings across your entire portfolio, pulled from Carta.",
    scenario: "Fair value for all holdings across your entire portfolio, pulled from your scenario repricing.",
  },
  stale: "Date of the latest valuation mark held in Carta",
  irr: "Estimated deal IRR for your scenario at the investment's assumed exit timing. Gross of fund fees and carry.",
};

// The header row, factored out so the exact same markup renders both in the
// table's own <thead> and in the floating clone below — no duplicated JSX to
// drift out of sync. `colWidths` (from useStickyHeader) pins each cell to the
// real column's measured width so the clone's columns line up with the body
// beneath it (the clone table has no body rows of its own to size against).
// `hidden` is only ever passed to the REAL (in-flow) instance, and only while
// its floating clone is standing in for it — see SortableTh above.
function CompaniesHeaderRow({ sortBy, sortDir, onSort, colWidths, hidden, locked }) {
  const w = (i) => (colWidths ? { width: colWidths[i] } : undefined);
  return (
    <tr>
      {/* paddingLeft 10 matches the row's own td paddingLeft, so "Company" lines
          up with the name text, not the repriced-stripe at the cell edge */}
      <SortableTh id="az" label="Company" align="left" sortBy={sortBy} sortDir={sortDir} onSort={onSort} style={{ paddingLeft: 10, ...w(0) }} hidden={hidden} />
      <SortableTh id="invested" label="Invested" sortBy={sortBy} sortDir={sortDir} onSort={onSort} style={w(1)} hidden={hidden} />
      <SortableTh id="value" label="FV" help={locked ? COLUMN_HELP.value.base : COLUMN_HELP.value.scenario} sortBy={sortBy} sortDir={sortDir} onSort={onSort} style={w(2)} hidden={hidden} />
      <SortableTh id="stale" label="Valuation date" help={COLUMN_HELP.stale} sortBy={sortBy} sortDir={sortDir} onSort={onSort} style={w(3)} hidden={hidden} />
      <SortableTh id="mark" label="MOIC" sortBy={sortBy} sortDir={sortDir} onSort={onSort} style={w(4)} hidden={hidden} />
      <SortableTh id="irr" label="Deal IRR" help={COLUMN_HELP.irr} sortBy={sortBy} sortDir={sortDir} onSort={onSort} style={w(5)} hidden={hidden} />
      <SortableTh id="own" label="Own %" sortBy={sortBy} sortDir={sortDir} onSort={onSort} style={w(6)} hidden={hidden} />
      <th style={{ ...sans, textAlign: "left", width: colWidths ? colWidths[7] : STATUS_COL_W }}>Status</th>
    </tr>
  );
}

export default function Companies({ portfolio, snapshot, exitHorizonOverrides, updateCompany, updateSlice, setAssumption, readOnly, onOpenCompany, reload, flush, holdingsPulled, fundScope, setFundScope, fundStates, firmFigs, sliceName, onOpenFundSection }) {
  // fund filter is the GLOBAL scope (driven by the header picker): null ⇔ ALL_FUNDS, else the ids
  // of the one fund, or the funds of the one family, in scope
  const scopeIds = fundScope === ALL_FUNDS ? null : scopeFundIds(snapshot.funds, fundScope);
  const inScope = (fundId) => !scopeIds || scopeIds.includes(fundId);
  // the map sizes boxes by value, so it can't span funds in more than one currency
  const mapMixedCurrency = scopeMixedCurrency(snapshot.funds, fundStates, fundScope, fundScope === ALL_FUNDS && !!snapshot.source?.mixedCurrency);
  const scopeLabel = isFamilyScope(fundScope) ? scopeName(snapshot.funds, fundScope)
    : fundLabel(snapshot.funds.find((f) => f.id === fundScope)?.name || fundScope);
  const [confirm, setConfirm] = useState(null); // {title, message, confirmLabel, danger, onConfirm} or null
  const [query, setQuery] = useState("");
  const [expandedId, setExpandedId] = useState(null); // which company's detail modal is open, if any
  const [hoverId, setHoverId] = useState(null); // which row the pointer is over
  const [sortBy, setSortBy] = useState("value");
  const [sortDir, setSortDir] = useState("desc");
  const [view, setView] = useState("list"); // "list" (the table) | "map" (the treemap)
  const tableRef = useRef(null);
  const sticky = useStickyHeader(tableRef, view === "list");
  // While a reprice slider is being dragged, freeze the row order so the table
  // doesn't jump. The frozen order is an array of company IDs in the last-committed
  // sort; we re-sort once when the pointer is released.
  const [frozenOrder, setFrozenOrder] = useState(null);
  // click the active column's header to reverse it; click a different column
  // to switch to it at that column's sensible first-click direction
  const onSortClick = (key) => {
    setFrozenOrder(null); // re-sort now with current scenario values
    if (key === sortBy) setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    else { setSortBy(key); setSortDir(SORT_DEFAULT_DIR[key]); }
  };
  const [globalFilters, setGlobalFilters] = useState({ showRealized: false, statuses: [] });
  const refDate = snapshot.source.marksPulledAt;
  const staleDays = portfolio.assumptions.staleDays ?? 90;
  const FUND_IDS = fundIdsOf(snapshot);
  const { ownership } = useFirmData();

  // ── Exit horizon — the single terminal date the fund(s) are modeled to realize
  //    at current marks; drives the Deal IRR column (same assumption used on LP
  //    Returns). Quick-picks off the NAV year, matching LpReturns' horizonOpts.
  const navYr = +snapshot.source.navAsOf.slice(0, 4);
  const horizonOpts = [
    { d: `${navYr}-12-31`, label: "Exit now" },
    { d: `${navYr + 3}-12-31`, label: "+3 years" },
    { d: `${navYr + 5}-12-31`, label: "+5 years" },
    { d: `${navYr + 7}-12-31`, label: "+7 years" },
  ];
  // Highlighted value: the shared horizon when every fund in scope agrees (the one fund's
  // own), else null (mixed → nothing highlighted).
  const scopedHorizon = (() => {
    const ds = (scopeIds ?? FUND_IDS).map((id) => exitHorizonFor(portfolio.assumptions, snapshot, id));
    return ds.length && ds.every((d) => d === ds[0]) ? ds[0] : null;
  })();
  // Persist: a specific fund sets only that fund; All Funds, or a family, applies to every fund
  // in scope so the whole grid's Deal IRR reprices to one terminal.
  const setExitHorizon = (d) => {
    // Merge onto the RAW overrides (not the effective map) so pinning one fund
    // can't freeze other funds' derived horizons as explicit picks.
    const map = { ...(exitHorizonOverrides || {}) };
    (scopeIds ?? FUND_IDS).forEach((id) => { map[id] = d; });
    setAssumption("exitHorizon", map);
  };

  // ── Reserve strategy — a one-click follow-on posture applied across the scope.
  //    Reserving to follow-on pro-rata DEFENDS ownership, so it's modeled as
  //    expected future dilution (aggressive => ~0, conservative => full). Reuses
  //    the futureDilution lever, so the value effect already flows to NAV / TVPI
  //    — no separate reserve return math. Per-company dilution slider fine-tunes.
  const RESERVE_STRATEGIES = [
    { id: "none", label: "No reserve", dilution: FULL_RESERVE_DILUTION },  // no follow-on → full dilution
    { id: "partial", label: "Partial", dilution: FULL_RESERVE_DILUTION / 2 }, // defend ~half
    { id: "full", label: "Full", dilution: 0 },                           // pro-rata defense → no dilution
  ];
  const reserveTargets = (scopeIds
    ? companiesInFund(portfolio, scopeIds)
    : portfolio.companies.filter((c) => !c.archived)
  ).filter((c) => !c.realized && !c.defunct);
  // highlight a strategy only when every scoped target is live at that dilution
  const scopedStrategy = (() => {
    if (!reserveTargets.length || !reserveTargets.every((c) => c.includeInNav)) return null;
    const match = (d) => reserveTargets.every((c) => Math.abs((c.futureDilution ?? 0) - d) < 0.001);
    return RESERVE_STRATEGIES.find((s) => match(s.dilution))?.id ?? null;
  })();
  const setReserveStrategy = (id) => {
    const s = RESERVE_STRATEGIES.find((x) => x.id === id);
    if (s) updateSlice((body) => applyReserveDilution(body, scopeIds ?? "all", s.dilution));
  };

  const fvOf = (c) => c.positions.reduce((s, p) => s + (p.cartaFv || 0), 0);
  const costOf = (c) => c.positions.reduce((s, p) => s + (p.cost || 0), 0);
  // a company's uplift vs Carta in the active scenario (drives the amber row +
  // the conditional "Current value" column)
  const upliftOf = (c) => {
    if (c.realized || c.defunct) return 0;
    const liveC = c.includeInNav && !c.archived;
    return c.positions.reduce((s, p) => s + positionReprice(c, p, { live: liveC }).uplift, 0);
  };
  const markDateOf = (c) => c.positions.reduce((m, p) => { const d = positionMarkDate(p); return d > m ? d : m; }, "");
  // current (scenario) FV = Carta FV + the active reprice uplift, so FV / MOIC
  // sorts reflect the slider-driven values now shown in those columns
  const curFvOf = (c) => (c.realized ? 0 : fvOf(c) + upliftOf(c));
  // Deal IRR sort — lazy per-render cache so each company's XIRR is computed at
  // most once per sort (not once per comparison). Recreated each render, so it
  // never goes stale against a reprice. Missing IRR stays null; the comparator
  // sinks it below any real value.
  const irrCache = new Map();
  const irrOf = (c) => {
    if (!irrCache.has(c.id)) irrCache.set(c.id, dealIrrOf(c, portfolio.assumptions, snapshot, updateCompany));
    return irrCache.get(c.id);
  };
  // firm fully-diluted ownership for the Own% sort — null when Carta has none on file
  const ownOf = (c) => (ownership || {})[c.id]?.pct ?? null;
  // ascending base comparators — sortDir flips the sign, so each one only has
  // to answer "which of a, b comes first going up", not bake in a direction
  const SORTS = {
    value: (a, b) => curFvOf(a) - curFvOf(b),
    invested: (a, b) => costOf(a) - costOf(b),
    az: (a, b) => a.name.localeCompare(b.name),
    mark: (a, b) => (costOf(a) > 0 ? curFvOf(a) / costOf(a) : -1) - (costOf(b) > 0 ? curFvOf(b) / costOf(b) : -1),
    stale: (a, b) => markDateOf(a).localeCompare(markDateOf(b)),
    // null-safe: a missing IRR sorts below any real value (both null → equal),
    // avoiding a NaN comparator from arithmetic on sentinels
    irr: (a, b) => {
      const x = irrOf(a), y = irrOf(b);
      if (x == null && y == null) return 0;
      if (x == null) return -1;
      if (y == null) return 1;
      return x - y;
    },
    // null-safe like `irr`: companies with no Carta ownership sink below any real %
    own: (a, b) => {
      const x = ownOf(a), y = ownOf(b);
      if (x == null && y == null) return 0;
      if (x == null) return -1;
      if (y == null) return 1;
      return x - y;
    },
  };

  // Pre-status: fund + archived only — used for status option counts
  const preScopeFiltered = portfolio.companies
    .filter((c) => !scopeIds || companyFundIds(c).some(inScope))
    .filter((c) => !c.archived);
  const statusCountMap = {};
  preScopeFiltered.forEach((c) => {
    const s = companyStatus(c);
    statusCountMap[s] = (statusCountMap[s] || 0) + 1;
  });
  const statusOptions = ["active", "repriced", "exited-dpi", "defunct", "realized"]
    .map((v) => ({ value: v, label: STATUS_META[v].label, count: statusCountMap[v] || 0 }));

  const filtered = preScopeFiltered
    // Explicit "realized" status bypasses the Show-realized gate (else: count but no rows).
    .filter((c) => globalFilters.showRealized || globalFilters.statuses.includes("realized") || !c.realized)
    .filter((c) => globalFilters.statuses.length === 0 || globalFilters.statuses.includes(companyStatus(c)))
    .filter((c) => !query || c.name.toLowerCase().includes(query.toLowerCase()));

  const bySort = (a, b) => SORTS[sortBy](a, b) * (sortDir === "asc" ? 1 : -1);
  // A freeze pins the order of the rows it captured and nothing more: a company
  // it never saw (a different fund scope, a search since cleared) still sorts in
  // normally. Letting the freeze pick the rows instead would blank the table
  // whenever the scope moved to a fund sharing none of the frozen companies.
  const companies = (() => {
    if (!frozenOrder) return [...filtered].sort(bySort);
    const rank = new Map(frozenOrder.map((id, i) => [id, i]));
    return [...filtered].sort((a, b) => {
      const ra = rank.get(a.id);
      const rb = rank.get(b.id);
      if (ra != null && rb != null) return ra - rb;
      if (ra != null) return -1;
      if (rb != null) return 1;
      return bySort(a, b);
    });
  })();

  const onSliderDragStart = () => {
    if (frozenOrder) return; // already frozen
    setFrozenOrder([...filtered].sort(bySort).map((c) => c.id));
  };
  const onSliderDragEnd = () => {}; // order stays frozen until the user clicks a column header

  // a table row or a map box opens the company's detail modal (null closes it)
  const openCompany = (id) => {
    if (id) trackClick("FundModeling.Companies.ExpandCompany");
    setExpandedId(id);
  };
  const expandedCompany = expandedId && portfolio.companies.find((c) => c.id === expandedId);

  // ── Map: a company's boxes are its in-scope stakes. The map draws operating
  //    companies only: a holding in one of the firm's own funds never gets a box,
  //    since its value is the companies that fund holds.
  const mapStakesOf = (c) => companyFundValues(c, updateCompany).stakes.filter((st) => inScope(st.fundId));
  // A company's value across every fund holding it, for the map's tooltip — only
  // when more than one fund holds it, and never summed across currencies.
  const mapTotalOf = (c) => {
    const { stakes, curFv } = companyFundValues(c, updateCompany);
    if (stakes.length < 2 || new Set(stakes.map((st) => fundCurrency(snapshot.funds, st.fundId))).size > 1) return null;
    return curFv;
  };

  // the Reset menu's zero-out/reset actions — scoped to the selected fund, or to every fund of
  // the selected family, or firm-wide across every non-archived company when "All Funds" is selected.
  const onZeroOut = () => {
    if (!scopeIds) {
      const total = portfolio.companies.filter((c) => !c.archived).length;
      setConfirm({
        title: "Write off all companies",
        message: `Write off all ${total} portfolio companies to $0?\n\nThen write up only the ones you believe in — dragging a company's tape revives it. “Reset to Carta marks” undoes everything.`,
        confirmLabel: "Write off all",
        danger: true,
        onConfirm: () => { updateSlice((s) => zeroOutAll(s)); setConfirm(null); },
      });
      return;
    }
    const fundName = scopeLabel;
    const targets = companiesInFund(portfolio, scopeIds);
    const spans = crossFundCompanies(portfolio, scopeIds);
    const warning = spans.length
      ? `\n\nNote: ${spans.map((c) => c.name).join(", ")} also hold${spans.length === 1 ? "s" : ""} positions in other funds — zeroing affects those positions too.`
      : "";
    setConfirm({
      title: `Write off ${fundName} companies`,
      message: `Write off all ${targets.length} companies in ${fundName} to $0?\n\nThen write up only the ones you believe in — dragging a company's tape revives it. “Reset ${fundName} to Carta” undoes everything.${warning}`,
      confirmLabel: "Write off",
      danger: true,
      onConfirm: () => { updateSlice((s) => zeroOutFund(s, scopeIds)); setConfirm(null); },
    });
  };
  const onResetToCarta = () => {
    updateSlice((s) => (scopeIds ? resetFundToCarta(s, scopeIds) : resetAllToCarta(s)));
  };

  return (
    <div>
      <H1 actions={
        <FundPicker funds={snapshot.funds} value={fundScope} onChange={(v) => {
          setFundScope(v);
          setFrozenOrder(null); // a new scope is a new set of rows — sort them fresh
          setGlobalFilters((f) => f.statuses.length ? { ...f, statuses: [] } : f);
        }} />
      }>Companies</H1>
      <MethodNote>
        Every portfolio company at this scenario's marks. Click a row to open its tape, positions and fund impact.
      </MethodNote>
      {/* filter ribbon: search · view · reserve strategy · exit horizon · global filter · reset */}
      <div style={{ display: "flex", gap: 16, marginTop: 8, marginBottom: 24, flexWrap: "wrap", alignItems: "center" }}>
        <SearchInput
          placeholder="Search companies…" value={query}
          onChange={(e) => setQuery(e.target.value)} aria-label="Search companies"
          style={{ minWidth: 150, flex: "1 1 150px", maxWidth: 263 }}
        />
        <Dropdown
          triggerLabel="View"
          options={[{ id: "list", label: "List" }, { id: "map", label: "Map" }]}
          value={view}
          onChange={(v) => { trackClick(v === "map" ? "FundModeling.Companies.ViewMap" : "FundModeling.Companies.ViewList"); setView(v); }}
          testId="companies-view"
          minWidth={120} /* fits "View: List" and "View: Map" so the trigger doesn't jump */
        />
        <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
          <Dropdown
            triggerLabel="Reserves"
            options={RESERVE_STRATEGIES.map((s) => ({ id: s.id, label: s.label }))}
            value={scopedStrategy}
            onChange={setReserveStrategy}
            locked={readOnly}
            nullLabel="Mixed"
            minWidth={190} /* fits "Reserves: No reserve" — the widest of the 3 labels + Mixed — so the
                               trigger's width doesn't jump around as the selected reserve strategy changes */
          />
          <InfoTip label="What does Partial mean?" width={300}>
            <div>Reserve strategy sets how much dry powder the fund holds back to defend ownership in follow-on rounds:</div>
            <ul style={{ margin: "6px 0 0", paddingLeft: 16 }}>
              <li><strong>Full</strong> — fund fully defends its stake: 0% assumed dilution</li>
              <li><strong>Partial</strong> — fund defends about half its stake: 15% assumed dilution</li>
              <li><strong>No reserve</strong> — fund skips follow-on entirely: 30% assumed dilution</li>
            </ul>
          </InfoTip>
        </div>
        <Dropdown
          triggerLabel="Exit"
          options={horizonOpts.map((o) => ({ id: o.d, label: o.label }))}
          value={scopedHorizon}
          onChange={setExitHorizon}
          locked={readOnly}
          nullLabel="Mixed"
          minWidth={140} /* fits "Exit: +3/5/7 years" — the widest of horizonOpts' labels —
                             so this trigger doesn't reflow when the exit horizon changes,
                             same guard as the Reserves dropdown above */
        />
        <GlobalFilter
          filters={globalFilters}
          onChange={(f) => { setGlobalFilters(f); setFrozenOrder(null); }}
          statusOptions={statusOptions}
          rightBoundarySelector='[data-testid="performance-sidebar"]'
        />
        {!readOnly && <div style={{ flex: 1, display: "flex", justifyContent: "flex-end", alignItems: "flex-end" }}><ResetMenu onZeroOut={onZeroOut} onReset={onResetToCarta} /></div>}
      </div>
      {/* scrolls in place via .table-scroll (theme.js) instead of pushing the whole
          page into horizontal scroll — see that rule's comment for why
          overflow-y:hidden keeps useStickyHeader's ancestor walk unaffected.
          tableRef stays on the <table> itself — .closest("table") resolves the
          same regardless of which element the ref points at. */}
      {view === "list" && (
      <TableScroll>
        <table className="ledger" ref={tableRef}>
          <thead>
            <CompaniesHeaderRow sortBy={sortBy} sortDir={sortDir} onSort={onSortClick} hidden={sticky.floating} locked={readOnly} />
          </thead>
          <tbody>
            {companies.map((c) => (
              <CompanyRow key={c.id} company={c} ownership={ownership}
                updateCompany={updateCompany} assumptions={portfolio.assumptions} snapshot={snapshot}
                onToggle={() => openCompany(expandedId === c.id ? null : c.id)}
                onHoverChange={setHoverId} />
            ))}
            {companies.length === 0 && (
              <tr><td colSpan={8} style={{ ...sans, color: "var(--ink-color-global-text-subtle)", padding: "16px 12px" }}>No companies match.</td></tr>
            )}
          </tbody>
        </table>
      </TableScroll>
      )}
      {view === "map" && (mapMixedCurrency ? (
        <div style={{ ...sans, fontSize: FS.body, color: "var(--ink-color-global-text-subtle)", padding: "16px 12px" }}>
          These funds report in more than one currency, so their values can't be compared by size. Pick one fund above to see its map.
        </div>
      ) : (
        <CompanyMap funds={snapshot.funds} onOpen={openCompany}
          entries={companies.filter((c) => !ownFundHeldAs(snapshot.funds, c)).map((c) => ({ company: c, funds: mapStakesOf(c), total: mapTotalOf(c) }))} />
      ))}
      {/* the app's font-family is set inline on the root app div, not via a global
          body/html rule — since this clone is portaled to document.body (outside
          that div), it needs its own `sans` or it falls back to the browser's
          default serif font once it floats. */}
      {/* clipped fixed-position slot + a translateX offset by the live scrollLeft —
          keeps the clone's columns aligned with the real body scrolling underneath
          it once Companies' table scrolls in place; see useStickyHeader's hEl/
          scrollLeft tracking in ui/table.jsx. */}
      {view === "list" && createPortal(
        <div className="sticky-clone-slot" style={{ top: sticky.top, left: sticky.left, width: sticky.width, display: sticky.floating ? "block" : "none" }}>
          <table className="ledger sticky-clone" style={{ ...sans, width: sticky.colWidths?.reduce((a, w) => a + w, 0), transform: `translateX(${-(sticky.scrollLeft || 0)}px)` }}>
            <thead>
              <CompaniesHeaderRow sortBy={sortBy} sortDir={sortDir} onSort={onSortClick} colWidths={sticky.colWidths} locked={readOnly} />
            </thead>
          </table>
        </div>,
        document.body
      )}

      {expandedCompany && (
        <CompanyModal key={expandedCompany.id} company={expandedCompany} onClose={() => setExpandedId(null)} ownership={ownership}
          updateCompany={updateCompany} refDate={refDate} staleDays={staleDays}
          assumptions={portfolio.assumptions} portfolio={portfolio} snapshot={snapshot} readOnly={readOnly} onOpenCompany={onOpenCompany}
          onDragStart={onSliderDragStart} onDragEnd={onSliderDragEnd}
          fundStates={fundStates} firmFigs={firmFigs}
          sliceName={sliceName} fundScope={fundScope} onOpenFundSection={onOpenFundSection} />
      )}

      {confirm && <ConfirmDialog {...confirm} onCancel={() => setConfirm(null)} />}
    </div>
  );
}
