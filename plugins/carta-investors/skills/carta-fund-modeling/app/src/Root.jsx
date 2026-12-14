// Top-level shell: pick a firm (FundChooser), then mount the console for it.
// The selected firm lives in the URL PATH (/firm/<slug>/…, see route.js) plus
// localStorage, so a reload or shared link reopens the same firm. Firm "extras"
// (pacing + company ownership) are fetched here and handed to the views via
// FirmDataContext.
import { useCallback, useEffect, useState, useSyncExternalStore } from "react";
import App from "./App.jsx";
import FundChooser from "./FundChooser.jsx";
import { FirmDataContext } from "./state/FirmData.jsx";
import { FS, sans } from "./ui/theme.js";
import LoadingScreen from "./ui/LoadingScreen.jsx";
import { parseRoute, navigate, subscribeNav, isFirmId, firmQuery } from "./route.js";
import { postToOuter } from "./bridge-client.js";
import { FirmAccess } from "./firm-access.js";
import { runFirmLoad, stepProgress, CONNECTING_STEP } from "./state/firmLoad.js";
import { asksToSignInAgain, signInAgain } from "./sign-out.js";
import DeprecationBanner, { SCREEN_HEIGHT } from "./ui/DeprecationBanner.jsx";

// The shutdown banner sits above every screen Root shows: the chooser, loading, errors and the app.
export default function Root({ features }) {
  // The URL path is the source of truth for the selected firm.
  const firm = useSyncExternalStore(subscribeNav, () => parseRoute().firm, () => null);
  return (
    <>
      <DeprecationBanner deprecation={features.deprecation} firm={firm} />
      <RootScreen features={features} firm={firm} />
    </>
  );
}

function RootScreen({ features, firm }) {
  const [extras, setExtras] = useState(null); // { slug, pacing, ownership, lpBase, gpBase, feeHistory, expenseHistory, opsBenchmarks } for `firm`
  const [error, setError] = useState(null);
  const [signInNeeded, setSignInNeeded] = useState(false);
  const [loadingStep, setLoadingStep] = useState(null); // SSE step from /api/load-firm
  const [autoOpen, setAutoOpen] = useState(true); // false once the user leaves a firm, so the chooser doesn't reopen it
  const [canSwitchFirm, setCanSwitchFirm] = useState(false);
  const [shownFirm, setShownFirm] = useState(firm);

  // Reset during render, not in the load effect: one render with the new firm and the old extras
  // mounts App, whose portfolio load would start a second firm load beside Root's.
  if (firm !== shownFirm) {
    setShownFirm(firm);
    setExtras(null);
    setError(null);
    setSignInNeeded(false);
    setLoadingStep(null);
  }

  // If the access check fails, offer Switch firm: the chooser still lists what the user can open.
  useEffect(() => {
    if (!features.switchFirm) return;
    FirmAccess.load().then((access) => setCanSwitchFirm(!access.pinnedFirm)).catch(() => setCanSwitchFirm(true));
  }, [features]);

  // Pick / clear the firm by navigating the path; also remember it for next launch.
  const choose = useCallback((slug) => {
    if (slug) localStorage.setItem("firm", slug);
    else {
      localStorage.removeItem("firm");
      setAutoOpen(false);
    }
    navigate({ firm: slug, tab: slug ? "overview" : null }, { replace: true });
  }, []);

  // No firm in the URL: reopen the last-used firm from storage, else show the chooser.
  // A firm is never picked for the user from /api/firms: for Carta staff that list holds
  // only their active context, so auto-selecting it would open the same firm every time.
  useEffect(() => {
    if (firm) return;
    const stored = localStorage.getItem("firm");
    // A remembered name slug names no hosted firm, so opening it would only answer 403.
    if (stored && features.firmsById && !isFirmId(stored)) localStorage.removeItem("firm");
    else if (stored) navigate({ firm: stored, tab: "overview" }, { replace: true });
  }, [firm, features]);

  // Load the firm's extras whenever the firm changes. If snapshot data isn't
  // ready yet (fresh OAuth session), trigger /api/load-firm to fetch from MCP.
  useEffect(() => {
    if (!firm) return;
    let live = true;
    const q = firmQuery(firm);

    async function loadExtras() {
      // Check if snapshot data exists for this session
      const snapRes = await fetch(`/api/snapshot${q}`);
      const snap = await snapRes.json();
      if (asksToSignInAgain(snapRes.status, snap)) {
        if (live) setSignInNeeded(true);
        return;
      }
      if (snap?.error === "not_ready") {
        // No data yet — fetch from MCP via SSE stream
        setLoadingStep(CONNECTING_STEP);
        try {
          await runFirmLoad(firm, (step) => { if (live) setLoadingStep(step); });
        } catch (e) {
          if (live) {
            setLoadingStep(null);
            if (e.signInAgain) setSignInNeeded(true);
            else setError(e.message);
          }
          return;
        }
        if (!live) return;
        setLoadingStep(null);
      }

      // Now load extras (snapshot is ready)
      // A report the build didn't write comes back as an error body, not a 404.
      const report = (name, missing = null) => fetch(`/api/report/${name}.json${q}`)
        .then((r) => r.json()).then((d) => (d && !d.error ? d : missing)).catch(() => missing);
      const [pacing, own, lp, gp, fees, expenses, ops] = await Promise.all([
        fetch(`/api/pacing${q}`).then((r) => r.json()),
        report("company-ownership", {}), report("lp-base"), report("gp-base"),
        report("fee-history"), report("expense-history"), report("ops-benchmarks"),
      ]);
      if (live) setExtras({ slug: firm, pacing, ownership: own, lpBase: lp, gpBase: gp, feeHistory: fees, expenseHistory: expenses, opsBenchmarks: ops });
    }

    loadExtras().catch((e) => { if (live) setError(String(e)); });
    return () => { live = false; };
  }, [firm]);

  // On the chooser, clear the firm from the outer shell's browser bar and tab title too, so a
  // reload stays on the chooser.
  useEffect(() => {
    if (firm) return;
    document.title = "Carta Fund Modeling";
    postToOuter("route", {});
    postToOuter("title", {});
  }, [firm]);

  if (!firm) return <FundChooser onPick={choose} autoOpen={autoOpen} />;

  const messageScreen = { ...sans, minHeight: SCREEN_HEIGHT, background: "var(--ink-color-global-surface-background-default)", color: "var(--ink-color-global-text-subtle)", display: "grid", placeItems: "center" };
  // A button, never a redirect: a lookup that keeps failing would otherwise loop through sign-in.
  if (signInNeeded && !error) {
    return (
      <div style={messageScreen}>
        <div style={{ textAlign: "center" }}>
          <div style={{ fontSize: FS.bodyLg }}>Sign in again to keep working.</div>
          <button onClick={() => signInAgain().catch((e) => setError(e.message))} style={{ ...sans, marginTop: 12, cursor: "pointer" }}>Sign in again</button>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div style={messageScreen}>
        <div style={{ textAlign: "center" }}>
          <div style={{ fontSize: FS.bodyLg }}>Couldn’t load “{firm}”: {error}</div>
          <button onClick={() => choose(null)} style={{ ...sans, marginTop: 12, cursor: "pointer" }}>← Back to firms</button>
        </div>
      </div>
    );
  }

  if (!extras) {
    return <LoadingScreen label={loadingStep || `Loading ${firm}…`} progress={stepProgress(loadingStep)} />;
  }

  return (
    <FirmDataContext.Provider value={extras}>
      <App key={firm} firm={firm} features={features} canSwitchFirm={canSwitchFirm} onChooseFirm={() => choose(null)} />
    </FirmDataContext.Provider>
  );
}
