// Module service worker for the local app: compiles same-origin .jsx modules on the fly.
// Everything else (/api/*, .js, /vendor/**, cross-origin) passes through. The hosted app
// doesn't register it: its Worker serves the .jsx already compiled.

import { compileJsx, isAppJsx, COMPILE_TAG, COMPILED_JSX_HEADERS } from "./jsx-compile.js";

// activate() deletes every cache but this one, so a new COMPILE_TAG forces a clean re-compile.
const CACHE_NAME = `fm-transpile-${COMPILE_TAG}`;

// This file is imported directly (unwrapped) by vitest, and `self` only exists in a
// browser/SW context — not in vitest's default node environment. Guard the top-level
// self.addEventListener(...) registrations so the module is importable there.
const SW = typeof self !== "undefined" ? self : undefined;

if (SW) {
  SW.addEventListener("install", (e) => {
    e.waitUntil(SW.skipWaiting()); // take control on the same page load
  });

  SW.addEventListener("activate", (e) => {
    e.waitUntil(
      caches
        .keys()
        .then((names) =>
          Promise.all(
            names
              .filter((n) => n !== CACHE_NAME)
              .map((n) => caches.delete(n)),
          ),
        )
        .then(() => SW.clients.claim()),
    );
  });

  SW.addEventListener("fetch", (e) => {
    const { request } = e;
    if (request.method !== "GET") return;
    if (!request.url.startsWith(SW.location.origin)) return;

    const url = new URL(request.url);
    if (!isAppJsx(url.pathname)) return;

    e.respondWith(transpileJsx(url));
  });
}

async function transpileJsx(url) {
  const cache = await caches.open(CACHE_NAME);

  // no-store bypasses the HTTP cache so the SW hashes the on-disk source, not a
  // stale copy — edits are always visible.
  const sourceResp = await fetch(url.href, { cache: "no-store" });
  if (!sourceResp.ok) return sourceResp;

  const source = await sourceResp.text();
  const bodyHash = await hashText(source);

  // Cache API strips the fragment, so key on ?_b2=<hash> instead of #<hash>.
  const cacheUrl = new URL(url.href);
  cacheUrl.searchParams.set("_b2", bodyHash);

  const cached = await cache.match(cacheUrl.href);
  if (cached) return cached;

  const outputCode = compileJsx(source, url.pathname);

  const response = new Response(outputCode, { headers: COMPILED_JSX_HEADERS });
  await cache.put(cacheUrl.href, response.clone());
  return response;
}

async function hashText(text) {
  const buf = await crypto.subtle.digest(
    "SHA-1",
    new TextEncoder().encode(text),
  );
  return Array.from(new Uint8Array(buf))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("")
    .slice(0, 12);
}
