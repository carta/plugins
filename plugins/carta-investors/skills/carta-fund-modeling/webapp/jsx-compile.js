// Turns one app .jsx module into browser JavaScript. Two callers: the hosted Worker compiles
// every /src/**/*.jsx it serves (server/compiled-jsx.js), and sw.js compiles them in the
// browser for the local app, whose server sends the source as it is.

import { transform } from "./vendor/sucrase.esm.js";

// production:true drops StrictMode's dev double-invoke so paste-back logs stay clean.
const SUCRASE_OPTS = {
  transforms: ["jsx"],
  jsxRuntime: "automatic",
  production: true,
};

// Names this compiler's version and settings. Change it with either, so caches keyed on it
// (sw.js's Cache Storage, the Worker's ETag) drop output compiled the old way.
export const COMPILE_TAG = "3.35.1-jsx-auto-prod-datasrc";

// no-cache: the browser revalidates on every load instead of running its own HTTP-cached copy,
// so an edited source file (local) or a new deploy (hosted) shows on the next reload.
export const COMPILED_JSX_HEADERS = { "Content-Type": "text/javascript; charset=utf-8", "Cache-Control": "no-cache" };

/** True for a same-origin path served as compiled JavaScript: an app .jsx module, not a vendor file. */
export function isAppJsx(pathname) {
  return pathname.endsWith(".jsx") && !pathname.includes("/vendor/");
}

/** The browser JavaScript for the .jsx `source` served at `pathname`. A syntax error compiles to
 *  a module that throws it with the file and line, which the page's error overlay shows. */
export function compileJsx(source, pathname) {
  let code;
  try {
    code = transform(source, { ...SUCRASE_OPTS, filePath: pathname }).code;
  } catch (err) {
    // Export a default so static `import X from` links resolve, then throw.
    const msg = err.message || String(err);
    return `export default null;\nthrow new SyntaxError(${JSON.stringify(pathname + ": " + msg)});`;
  }
  return rewriteJsxRuntimeSpecifier(code, appSrcPath(pathname));
}

// Point the compiled output's react/jsx-runtime import at this file's own shim instance
// (carrying its source path via ?src=) instead of the shared vendor runtime, so every rendered
// host element is stamped with the file that emitted it. Sucrase's automatic runtime emits
// `from "react/jsx-runtime"` with single or double quotes.
export function rewriteJsxRuntimeSpecifier(code, srcPath) {
  return code.replace(
    /(from\s*)(["'])react\/jsx-runtime\2/g,
    `$1"/jsx-runtime-shim.js?src=${srcPath}"`,
  );
}

// Maps a served pathname to the app-relative path pinpoint's change-target resolver expects.
// Both servers serve app/src at /src/*, so /src/views/Overview.jsx is app/src/views/Overview.jsx.
// Any other same-origin .jsx falls back to the pathname without its leading slash.
function appSrcPath(pathname) {
  return pathname.startsWith("/src/") ? `app${pathname}` : pathname.slice(1);
}
