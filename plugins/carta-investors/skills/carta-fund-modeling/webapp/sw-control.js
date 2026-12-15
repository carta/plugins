/** Resolve once the service worker controls the page. `container` is navigator.serviceWorker.
 *  A browser that never fires controllerchange gets `reload` after `backstopMs`, and the promise
 *  stays pending so nothing starts on a page about to unload. */
export function waitForControl(container, reload, backstopMs = 3000) {
  if (container.controller) return Promise.resolve();
  return new Promise((resolve) => {
    const backstop = setTimeout(reload, backstopMs);
    container.addEventListener("controllerchange", () => {
      clearTimeout(backstop);
      resolve();
    }, { once: true });
  });
}

/** Import the app module `entry`. The hosted Worker serves .jsx already compiled, so there the
 *  page runs without a service worker, which some browsers block, and unregisters every registration
 *  on its origin. The local server sends .jsx as source, which sw.js compiles. */
export async function startApp({ entry, fetch, serviceWorker, reload, importModule }) {
  if (await servesCompiledJsx(fetch)) {
    if (serviceWorker) await unregisterAll(serviceWorker);
    return importModule(entry);
  }
  if (!serviceWorker) {
    throw new Error("Service workers are not supported in this browser. Please use Chrome or Safari (16.4+).");
  }
  // Absolute /sw.js + root scope: a hard refresh on a nested client route
  // (e.g. /firm/<slug>/) must still fetch the SW from / and control the page.
  await serviceWorker.register("/sw.js", { type: "module", scope: "/" });
  await serviceWorker.ready;
  await waitForControl(serviceWorker, reload);
  return importModule(entry);
}

// Only the hosted Worker answers /api/app-config with mode "hosted" (app-config.js).
async function servesCompiledJsx(fetch) {
  try {
    const res = await fetch("/api/app-config");
    return res.ok && (await res.json())?.mode === "hosted";
  } catch {
    return false;
  }
}

// A page an old worker still controls keeps it until the next navigation; its .jsx compile then
// runs on output the Worker already compiled, which leaves it unchanged. A browser that blocks
// service workers can refuse the lookup too, and the app runs either way.
async function unregisterAll(serviceWorker) {
  try {
    const registrations = await serviceWorker.getRegistrations();
    await Promise.all(registrations.map((r) => r.unregister()));
  } catch {}
}
