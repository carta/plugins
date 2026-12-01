// Snowplow UI-event tracking for the ManCo reporting dashboard via @carta/mcp-ui-tracker
// (vendored at webapp/vendor/mcp-ui-tracker.global.js, copied verbatim from
// carta-fund-modeling's webapp/vendor/ — same generic bundle, no fund-modeling-specific
// code baked in). Mirrors carta-fund-modeling's app/src/analytics.js: same tracker, same
// firm-context contract, same no-op-when-untracked guards.
//
// GET /api/telemetry-context (scripts/serve.py) returns `{firmId, environment, userId}` —
// `userId` is the launching user's integer Carta id, written via serve.py's `--user-id`
// flag (mirrors carta-fund-modeling's --user-id plumbing). Only an explicit "nonprod"
// counts; anything else — missing, garbled, or an unreachable endpoint — defaults to
// "production", same rationale carta-fund-modeling uses for its own unclassified case.
//
// Ids are literals at the call site; a lookup map lives beside its use, as in
// carta-fund-modeling. Never interpolate customer data into one — see references/analytics.md.

// Lets telemetry join on the real Carta id instead of slugifying the firm name.
const FIRM_CONTEXT_SCHEMA = "iglu:com.carta/firm/jsonschema/1-1-0";

// Stays null when the id didn't resolve — a wrong or placeholder id pollutes the firm dimension.
let firmContexts = null;

// Integers only — serve.py sends a JSON number or null; anything else is an upstream bug.
export function toFirmContexts(firmId) {
  if (!Number.isInteger(firmId) || firmId <= 0) return null;
  return [{ schema: FIRM_CONTEXT_SCHEMA, data: { firmId } }];
}

// Replaces initMancoTracker's boot-time firm context once the app's snapshot loads.
// /api/telemetry-context only answers once per page load, and a firm switch (hosted or
// local) is a full navigation to a new page, so a value it gave this page can go stale the
// moment a different firm's snapshot replaces it — the loaded snapshot is the one thing
// this page re-resolves itself, on every change (including to a different firm's), with
// its cartaIds.firm. Call it only once a snapshot exists: calling it before then with
// undefined would clear the real context /api/telemetry-context already gave the page
// (locally, a real firm id; on the hosted app, none) for the window before the snapshot
// arrives, overwriting it with nothing to no purpose.
export function setTrackedFirm(firmId) {
  firmContexts = toFirmContexts(firmId);
}

async function telemetryContext() {
  try {
    const r = await fetch("/api/telemetry-context");
    return r.ok ? await r.json() : {};
  } catch {
    return {}; // a blip costs us the firm envelope, not the mount
  }
}

// Snowplow's user_id is a string column; the server sends the integer.
function toTrackerUserId(userId) {
  return Number.isInteger(userId) && userId > 0 ? String(userId) : undefined;
}

// The one field that tells local skill traffic apart from the hosted Worker's in every
// Snowplow event this app emits — same "-hosted" suffix convention server/reportShare.js's
// SOURCE_CLIENT uses for a shared budget_report's source.client. Each server's own
// /api/telemetry-context answers its own literal ("local" from scripts/serve.py, "hosted"
// from server/worker.js). Anything but an explicit "hosted" — absent, or a failed or
// unauthorized probe on either surface — reads as local, so a hosted load with no valid
// session, or a network blip on either surface, is counted as local rather than dropped.
function interfaceIdFor(surface) {
  return surface === "hosted" ? "carta-manco-reporting-hosted" : "carta-manco-reporting";
}

export async function initMancoTracker() {
  if (typeof window === "undefined" || !window.mcpUiTracker) return;
  const { environment, firmId, userId, surface } = await telemetryContext();
  firmContexts = toFirmContexts(firmId);
  window.mcpUiTracker.initTracker({
    interface: { interfaceType: "micro_app", interfaceId: interfaceIdFor(surface) },
    environment: environment === "nonprod" ? "nonprod" : "production",
    userId: toTrackerUserId(userId),
  });
}

// The guard below stays non-throwing, so a dead transport is otherwise invisible — which
// is how this app once shipped with no telemetry and a green test suite.
let warnedNoTransport = false;
function warnOnce() {
  if (warnedNoTransport) return;
  warnedNoTransport = true;
  console.warn("[manco-reporting] no Snowplow transport — UI events are being dropped");
}

function track(action, elementId) {
  if (typeof window === "undefined" || !window.mcpUiTracker || !window.mcpUiTracker.getTransport()) {
    return warnOnce();
  }
  window.mcpUiTracker.trackUiEvent(action, elementId, firmContexts ? { contexts: firmContexts } : {});
}

export const trackClick = (elementId) => track("click", elementId);
export const trackRender = (elementId) => track("render", elementId);
