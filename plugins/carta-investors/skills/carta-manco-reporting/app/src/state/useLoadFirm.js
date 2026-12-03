import { useCallback, useEffect, useRef, useState } from "react";
import { deepLinkFirmSlug, deepLinkFirmUuid, setFirmParam } from "./firmParam.js";
import { fetchFirmAccess, pinnedFirm } from "./firmAccess.js";

// Status shown while waiting for the first real step; App.jsx uses it as the fallback
// for the same wait.
export const LOAD_FIRM_LABEL = "Loading firm data…";

// handleLoadFirm's own code (server/worker.js) for its one typed SSE error: the firm has no
// ManCo entity. App.jsx renders NoMancoEntity for it instead of the generic error line.
export const NO_MANCO_ENTITY = "no_manco_entity";

// handleLoadFirm's code for its one typed SSE pause (not an error — see the `msg.code` branch
// below): the firm lists more than one ManCo entity and resolveMancoEntity couldn't pick one
// on its own. App.jsx renders MancoEntityChooser for it via `mancoChoice`.
export const MULTIPLE_MANCO_ENTITIES = "multiple_manco_entities";

// Drives /api/load-firm's SSE progress stream when the hosted app has no cached snapshot
// for this firm yet. Mirrors carta-portfolio-analytics-app's useKpi.js: the effect's own
// load runs on an AbortController tied to the trigger/unmount (so switching away mid-load
// doesn't leave the Worker running every DWH query for a page nobody is watching), and
// explicit detection of a Worker CPU-limit kill — the stream's body just ends, with no
// terminal `done`/`error` frame — instead of leaving the caller stuck on its last step
// label forever.
//
// Which firm to load, and who sees `chooser` instead: DEPLOY.md's "Which firm opens".
export default function useLoadFirm(trigger, onDone) {
  const [loadStatus, setLoadStatus] = useState(null);
  const [loadError, setLoadError] = useState(null);
  // handleLoadFirm's own `code` on its SSE error frame (NO_MANCO_ENTITY) — null for every
  // other error (a thrown fetch, a non-2xx response, the stream ending early), which
  // App.jsx renders as the generic error line.
  const [errorCode, setErrorCode] = useState(null);
  const [chooser, setChooser] = useState(null);
  // handleLoadFirm's "multiple_manco_entities" frame: { slug, entities }, read by App.jsx to
  // show MancoEntityChooser instead of either the generic error or the firm chooser. Unlike
  // `chooser` (which firm to load), this is a mid-load fork of the one load already running,
  // so it carries the slug the pick needs to resume — see chooseMancoEntity below.
  const [mancoChoice, setMancoChoice] = useState(null);
  // handleLoadFirm's "ambiguous_firm" response: { slug, firms }, read by App.jsx to show
  // FirmDisambiguator when a name match (search pick or a deep-linked/shared ?firm=) resolves
  // to more than one Carta firm. Unlike `mancoChoice` this isn't a mid-stream pause — the
  // server answers it before the SSE stream even opens, since nothing about a firm can start
  // until the client says which one it means — but it resumes the same way, carrying the slug
  // the pick needs to retry with a firmUuid.
  const [firmChoice, setFirmChoice] = useState(null);
  // onDone is re-created every render in App.jsx (it closes over fetchData/reportsApi);
  // a ref lets the effect read the latest one without re-running on every render.
  const onDoneRef = useRef(onDone);
  onDoneRef.current = onDone;
  // liveRef: "this hook still cares about a response" — shared by the effect, `choose` and
  // `reopenChooser` alike, so a result that lands after the user navigated away is dropped
  // everywhere. controllerRef: the one load currently allowed to report anything — shared
  // by the effect and `choose` only (`reopenChooser` fetches the chooser's own data on no
  // controller at all, see below — it checks controllerRef hasn't changed instead). The
  // effect aborts whatever controllerRef holds — its own last run's, or one `choose` created
  // while the trigger was off — before replacing it; `choose` replaces a missing or already-
  // aborted one with a fresh one before loading. See `choose`'s own comment for why a stored
  // controller can already be aborted.
  const controllerRef = useRef(null);
  const liveRef = useRef(false);

  const runLoad = useCallback(async (slug, controller, entityId, firmUuid) => {
    setLoadStatus(LOAD_FIRM_LABEL);
    setErrorCode(null);
    setMancoChoice(null);
    setFirmChoice(null);
    try {
      const resp = await fetch("/api/load-firm", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ slug, ...(entityId ? { entityId } : {}), ...(firmUuid ? { firmUuid } : {}) }),
        signal: controller.signal,
      });
      if (resp.status === 300) {
        // handleLoadFirm's "ambiguous_firm" answer: not a refusal, a pause the same shape as
        // multiple_manco_entities below but sent before the stream opens — see firmChoice's
        // own comment.
        let body = null;
        try { body = await resp.json(); } catch { /* no JSON body */ }
        if (body?.error === "ambiguous_firm") {
          setLoadStatus(null);
          setFirmChoice({ slug, firms: body.firms || [] });
          return;
        }
      }
      if (!resp.ok) {
        // handleLoadFirm answers a refusal (403 forbiddenFirm, 400, 401) with a JSON body
        // naming why, same as every other route — show that, not a bare status code, when
        // the response actually carries one.
        let message = `HTTP ${resp.status}`;
        try {
          const body = await resp.json();
          if (body?.message) message = body.message;
        } catch { /* no JSON body */ }
        throw new Error(message);
      }
      const reader = resp.body?.getReader();
      if (!reader) return;

      const decoder = new TextDecoder();
      let buf = "";
      let finished = false;
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        if (!liveRef.current || controller.signal.aborted) return;
        buf += decoder.decode(value, { stream: true });
        const lines = buf.split("\n");
        buf = lines.pop() || "";
        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          try {
            const msg = JSON.parse(line.slice(6));
            setLoadStatus(msg.step || "Loading…");
            if (msg.done) {
              finished = true;
              setLoadStatus(null);
              onDoneRef.current?.();
              return;
            }
            if (msg.error) {
              finished = true;
              setLoadStatus(null);
              setLoadError(msg.error);
              setErrorCode(msg.code || null);
              return;
            }
            if (msg.code === MULTIPLE_MANCO_ENTITIES) {
              // Not an error and not done: the load is paused mid-stream on a real choice.
              // chooseMancoEntity resumes it with the pick; nothing else in this hook does.
              // firmUuid is this call's own pin (possibly none), the same one the resumed
              // load must reuse, not one re-derived from anything on screen.
              finished = true;
              setLoadStatus(null);
              setMancoChoice({ slug, firmUuid, entities: msg.entities || [] });
              return;
            }
          } catch { /* skip */ }
        }
      }
      if (liveRef.current && !controller.signal.aborted && !finished) {
        setLoadStatus(null);
        setLoadError("The firm load stopped before it finished. Reload the page to try again.");
      }
    } catch (e) {
      if (liveRef.current && !controller.signal.aborted) setLoadError(e?.message || String(e));
    }
  }, []);

  useEffect(() => {
    if (!trigger) return undefined;
    liveRef.current = true;
    const controller = new AbortController();
    // Aborts whatever controllerRef still holds before replacing it: a chooser pick
    // (choose, below) from the no-ManCo screen runs while this effect's own trigger is
    // still 0, so its load is still in flight when a resurface refetch reads not_ready
    // again and starts a new run of this same effect — without this, that earlier load
    // would keep running and could still set status or call onDone alongside this one.
    controllerRef.current?.abort();
    controllerRef.current = controller;
    setLoadError(null);
    setErrorCode(null);
    setChooser(null);
    setMancoChoice(null);
    setFirmChoice(null);

    (async () => {
      try {
        const cfg = await fetch("/api/app-config", { signal: controller.signal }).then((r) => r.json());
        let slug = cfg?.defaultFirm || deepLinkFirmSlug();
        if (!slug) {
          const resolved = await fetchFirmAccess(controller.signal);
          slug = pinnedFirm(resolved.isStaff, resolved.firms);
          if (!slug) {
            if (liveRef.current && !controller.signal.aborted) setChooser(resolved);
            return;
          }
        }
        if (!slug || !liveRef.current || controller.signal.aborted) return;
        await runLoad(slug, controller, null, deepLinkFirmUuid());
      } catch (e) {
        if (liveRef.current && !controller.signal.aborted) setLoadError(e?.message || String(e));
      }
    })();

    return () => { liveRef.current = false; controller.abort(); };
  }, [trigger, runLoad]);

  // Every chooser's onPick resumes a load on controllerRef's controller, replacing it first if
  // it is missing or already aborted: the resolution effect's own cleanup aborts that
  // controller the moment an error (e.g. no ManCo entity) drops `notReady`, which tears down
  // the effect well before the user has had a chance to pick from the chooser this very error
  // put on screen — reusing that aborted controller would fail every such pick with an
  // AbortError. If a resurface refetch does restart the effect before this load finishes, that
  // run's own `controllerRef.current?.abort()` supersedes it, so only one load is ever allowed
  // to report anything.
  const resumeLoad = useCallback((slug, entityId, firmUuid) => {
    liveRef.current = true;
    if (!controllerRef.current || controllerRef.current.signal.aborted) controllerRef.current = new AbortController();
    runLoad(slug, controllerRef.current, entityId, firmUuid);
  }, [runLoad]);

  // The chooser's onPick (from the auto-select path's own chooser, or from the one
  // reopenChooser shows after an error): writes the pick into ?firm= first, so a page
  // reload resolves straight back to it instead of showing the chooser again. firmUuid pins a
  // specific pick when the firm-chooser's own search result already names one of several
  // Carta firms sharing a slug (FirmChooser.jsx shows each candidate's Carta ID for exactly
  // this reason) — passing it here means the load resolves straight to that firm instead of
  // bouncing back through FirmDisambiguator.
  const choose = useCallback((slug, firmUuid) => {
    setFirmParam(slug, firmUuid);
    setChooser(null);
    resumeLoad(slug, null, firmUuid);
  }, [resumeLoad]);

  // The way back from an error (e.g. the loaded firm has no ManCo entity): drops the error
  // and fetches a fresh chooser, the same data the resolution effect would have fetched had
  // it needed one. Always re-fetches rather than reusing an earlier resolution — a deep
  // link or an auto-selected single firm never populated `chooser` in the first place. Never
  // creates or aborts a controller — choose() is the one place that starts a load, and it
  // replaces a stale controller itself before doing so. Records controllerRef's current
  // owner before fetching and drops the result if it has changed by the time the fetch
  // resolves: a resurface refetch can restart the resolution effect (a new owner) while
  // this fetch is still in flight, and that effect's own chooser (or its load) must win,
  // not a now-stale result from before it started.
  const reopenChooser = useCallback(async () => {
    liveRef.current = true;
    setLoadError(null);
    setErrorCode(null);
    const owner = controllerRef.current;
    try {
      const resolved = await fetchFirmAccess();
      if (liveRef.current && controllerRef.current === owner) setChooser(resolved);
    } catch (e) {
      if (liveRef.current && controllerRef.current === owner) setLoadError(e?.message || String(e));
    }
  }, []);

  // Closes a chooser reopenChooser (or the "Switch firm" link that calls it) put on screen,
  // with no pick and no load started — the user already has a loaded firm to go back to.
  // Starts no controller of its own: there is nothing to abort or replace, since reopening
  // the chooser never touched controllerRef in the first place.
  const closeChooser = useCallback(() => setChooser(null), []);

  // The "Switch entity" link's own route to MancoEntityChooser, for a firm whose ManCo pick
  // is already made (cached or auto-picked) and whose snapshot already carries every
  // candidate (server/worker.js's own `mancoEntities` field) — unlike reopenChooser, this
  // needs no round trip: the entities are already on screen. Takes the whole `{slug,
  // firmUuid, entities}` frame from the caller (App.jsx builds it from the snapshot's own
  // `mancoSwitch` field, handleLoadFirm's own stamp of the load that built it) rather than
  // tracking the last load in this hook: a dashboard served straight from the server's
  // cached snapshot (no /api/load-firm call this session ever made) has no load of its own
  // to remember, and the snapshot's display name can drop a suffix (LLC, LP, Inc …) the
  // server's slug still carries. Closing it (closeMancoChoice) starts no controller either,
  // the same as closeChooser.
  const switchMancoEntity = useCallback((frame) => setMancoChoice(frame), []);
  const closeMancoChoice = useCallback(() => setMancoChoice(null), []);

  // MancoEntityChooser's onPick: resumes the load mancoChoice paused, on the same slug and
  // firmUuid, now naming which ManCo entity to use. The paused load itself already finished
  // the stream (see the `msg.entities` branch in runLoad) well before this pick happens,
  // which is why resumeLoad's controller-replacement matters here too.
  const chooseMancoEntity = useCallback((entityId) => {
    if (!mancoChoice) return;
    const { slug, firmUuid } = mancoChoice;
    setMancoChoice(null);
    resumeLoad(slug, entityId, firmUuid);
  }, [resumeLoad, mancoChoice]);

  // FirmDisambiguator's onPick: resumes the load firmChoice paused, on the same slug, now
  // naming which of the same-named firms to use — and, like choose() above, writes the pin
  // into ?firmUuid= so a reload resolves straight back to it instead of showing the chooser
  // again.
  const chooseFirm = useCallback((firmUuid) => {
    if (!firmChoice) return;
    const { slug } = firmChoice;
    setFirmChoice(null);
    setFirmParam(slug, firmUuid);
    resumeLoad(slug, null, firmUuid);
  }, [resumeLoad, firmChoice]);

  return {
    loadStatus, loadError, errorCode, chooser, choose, closeChooser, reopenChooser,
    mancoChoice, chooseMancoEntity, switchMancoEntity, closeMancoChoice, firmChoice, chooseFirm,
  };
}
