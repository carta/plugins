// The /api token arrives once in the launch URL (?t=). Move it to localStorage
// and strip it from the URL so it never reaches the referrer header or analytics;
// localStorage (not sessionStorage) lets other tabs reuse it.
export const DASH_TOKEN_KEY = "fm_dash_token";

function scrubToken(params) {
  params.delete("t");
  const qs = params.toString();
  const clean = window.location.pathname + (qs ? "?" + qs : "") + window.location.hash;
  window.history.replaceState(null, "", clean);
}

/** True when this page runs with a dashboard token (a local run driven from Claude): one in the
 *  launch URL, or one stored by an earlier launch. */
export function hasDashToken(win = window) {
  try {
    return new URLSearchParams(win.location.search).has("t") || !!win.localStorage.getItem(DASH_TOKEN_KEY);
  } catch {
    return false; // no localStorage (private mode)
  }
}

// A network error means offline, not a wrong token — treat it as usable.
async function accepted(token) {
  try {
    const res = await fetch("/api/heartbeat", { headers: { "X-Dash-Token": token } });
    return res.status !== 401;
  } catch {
    return true;
  }
}

export async function resolveDashToken() {
  if (typeof window === "undefined") return "";
  const params = new URLSearchParams(window.location.search);
  const fromUrl = params.get("t");
  let stored = "";
  try {
    stored = localStorage.getItem(DASH_TOKEN_KEY) || "";
  } catch {
    // no localStorage (private mode)
  }

  // fall back from the URL token to the stored one, so a wrong ?t= can't evict it
  for (const token of [fromUrl, stored]) {
    if (!token || !(await accepted(token))) continue;
    try {
      localStorage.setItem(DASH_TOKEN_KEY, token);
      if (fromUrl) scrubToken(params); // strip ?t= once a token is trusted
    } catch {
      if (token === fromUrl) return fromUrl; // no localStorage — keep it in the URL
    }
    return token;
  }

  // OAuth mode: no dash token needed — the session cookie handles auth.
  // If heartbeat passes with just cookies, skip the token gate.
  try {
    const res = await fetch("/api/heartbeat");
    if (res.ok) return "__cookie_auth__";
  } catch {}

  try {
    localStorage.removeItem(DASH_TOKEN_KEY); // no valid token — drop any stale stored one
  } catch {
    // ignore
  }
  return ""; // any wrong ?t= stays in the URL, visible
}

// Patch fetch so the existing bare /api calls carry the token, unchanged.
export function installApiAuth(token) {
  if (!token || token === "__cookie_auth__") return;
  const orig = window.fetch.bind(window);
  window.fetch = (input, init = {}) => {
    const url = typeof input === "string" ? input : (input && input.url) || "";
    if (url.startsWith("/api")) {
      init = { ...init, headers: { ...(init.headers || {}), "X-Dash-Token": token } };
    }
    return orig(input, init);
  };
}
