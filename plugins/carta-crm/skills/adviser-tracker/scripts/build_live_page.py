#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Write the live Adviser Tracker page: the same page as the skeleton, loading its data from Carta when it opens."""
from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"

TITLE_SLOT = "<title>Adviser Tracker</title>"
# One title for every tracker artifact, so a republish finds its artifact and replaces it.
PAGE_TITLE = "M&A Adviser Tracker"
DEFAULT_CONNECTOR = "Carta"

_DATA_TAG = re.compile(r'(<script type="application/json" id="tracker-data">)(.*?)(</script>)', re.S)
# The page script reads its data once at the top and ends with one render call. The live page hands it the data later.
_SCRIPT_HEAD = "(function () {\n  var all = JSON.parse(document.getElementById('tracker-data').textContent);"
_SCRIPT_TAIL = "  render();\n})();\n</script>"

_STATUS_STYLE = """<style>
#live-status { position: fixed; inset: 0; z-index: 100; display: flex; align-items: center; justify-content: center; padding: var(--ink-spacing-global-vertical-large) var(--ink-spacing-global-horizontal-large); background: var(--bg); font: var(--ink-font-global-size-body-1)/var(--ink-font-global-leading-body-1) var(--sans); color: var(--ink); text-align: center; }
#live-status[hidden], #live-refresh[hidden] { display: none; }
#live-status .box { width: 100%; max-width: 440px; padding: var(--ink-spacing-global-vertical-xlarge) var(--ink-spacing-global-horizontal-xlarge); background: var(--card); border: 1px solid var(--line); border-radius: var(--ink-size-global-radius-flat); }
#live-status h1 { font: var(--ink-font-global-weight-heading-1) var(--ink-font-global-size-display-1)/var(--ink-font-global-leading-display-1) var(--serif); margin: 0 0 var(--ink-spacing-global-vertical-xsmall); }
#live-status p { margin: 0 0 var(--ink-spacing-global-vertical-normal); color: var(--muted); }
#live-status p:last-child { margin-bottom: 0; }
#live-status button, #live-refresh button { font: 500 var(--ink-font-global-size-body-1)/var(--ink-font-global-leading-body-1) var(--sans); padding: var(--ink-spacing-global-vertical-xxsmall) var(--ink-spacing-global-horizontal-normal); border: 1px solid var(--ink-color-global-border-default); border-radius: var(--ink-size-global-radius-subtle); background: var(--card); color: var(--ink); cursor: pointer; }
#live-status button:hover, #live-refresh button:hover { background: var(--ink-color-global-surface-lightgray-hover); }
#live-status .bars { display: grid; gap: var(--ink-spacing-global-vertical-small); width: 100%; max-width: 720px; }
#live-status .bars span { display: block; height: var(--ink-font-global-leading-small-1); border-radius: var(--ink-size-global-radius-subtle); background: var(--ink-color-global-surface-lightgray-hover); animation: live-pulse 1.4s ease-in-out infinite; }
#live-status .bars span:nth-child(1) { width: 40%; height: var(--ink-spacing-global-vertical-xlarge); }
#live-status .bars span:nth-child(3) { width: 85%; }
#live-status .bars span:nth-child(4) { width: 70%; }
@keyframes live-pulse { 50% { opacity: .45; } }
#live-refresh { position: fixed; right: var(--ink-spacing-global-horizontal-normal); bottom: var(--ink-spacing-global-vertical-normal); z-index: 50; padding: var(--ink-spacing-global-vertical-xxsmall) var(--ink-spacing-global-horizontal-xsmall) var(--ink-spacing-global-vertical-xxsmall) var(--ink-spacing-global-horizontal-small); border-radius: var(--ink-size-global-radius-subtle); background: var(--card); border: 1px solid var(--line); box-shadow: var(--ink-shadow-popover); font: var(--ink-font-global-size-small-1)/var(--ink-font-global-leading-small-1) var(--sans); color: var(--muted); }
#live-refresh button { padding: 0 var(--ink-spacing-global-horizontal-small); margin-left: var(--ink-spacing-global-horizontal-xsmall); }
</style>
<div id="live-status" role="status" aria-label="Loading"><div class="bars" aria-hidden="true"><span></span><span></span><span></span><span></span></div></div>
<div id="live-refresh" hidden></div>
"""


def fail(code: str, message: str) -> "SystemExit":
    return SystemExit(f"{code}: {message}")


def render(connector: str, organization: str) -> str:
    skeleton = (ASSETS / "skeleton.html").read_text(encoding="utf-8")
    if len(_DATA_TAG.findall(skeleton)) != 1 or TITLE_SLOT not in skeleton or skeleton.count(_SCRIPT_HEAD) != 1 or skeleton.count(_SCRIPT_TAIL) != 1:
        raise fail("template_invalid", "the skeleton lacks its data element, its title or the page script frame")
    page_data = (ASSETS / "page-data.js").read_text(encoding="utf-8")
    loader = (ASSETS / "live-loader.js").read_text(encoding="utf-8")

    page = _DATA_TAG.sub(lambda m: m.group(1) + "{}" + m.group(3), skeleton)
    page = page.replace(_SCRIPT_HEAD, "window.__startTracker = function (all) {")
    page = page.replace(_SCRIPT_TAIL, "  render();\n};\n</script>\n<script>\n" + page_data + "\n</script>\n<script>\n" + loader + "\n</script>")
    title = f"{PAGE_TITLE} - {organization}" if organization else PAGE_TITLE
    meta = f'<meta name="carta-connector" content="{html.escape(connector, quote=True)}">\n'
    page = page.replace(TITLE_SLOT, meta + f"<title>{html.escape(title)}</title>")
    return page.replace("<body>", "<body>\n" + _STATUS_STYLE, 1)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--connector", default=DEFAULT_CONNECTOR, help="the display name of the Carta connector the page reads through")
    parser.add_argument("--organization", default="", help="the organization the title names")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render(args.connector.strip() or DEFAULT_CONNECTOR, args.organization.strip()), encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
