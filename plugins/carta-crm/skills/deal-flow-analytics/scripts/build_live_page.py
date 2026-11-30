#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Write the live Deal Flow Analytics page: the skeleton with its loader, reading its data from Carta when it opens."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "shared"))
import live_page  # noqa: E402

ASSETS = Path(__file__).resolve().parent.parent / "assets"

TITLE_SLOT = "<title>Deal Flow Analytics</title>"
# One title for every analytics artifact of an organization, so a republish finds its artifact and replaces it.
PAGE_TITLE = "Deal Flow Analytics"
SCRIPT_SLOT = "</body>"


def render(connector: str, organization: str) -> str:
    skeleton = (ASSETS / "skeleton.html").read_text(encoding="utf-8")
    if skeleton.count(TITLE_SLOT) != 1 or skeleton.count(SCRIPT_SLOT) != 1:
        raise SystemExit("template_invalid: the skeleton lacks its title or its closing body tag")
    loader = (ASSETS / "live-loader.js").read_text(encoding="utf-8")
    title = f"{PAGE_TITLE} - {organization}" if organization else PAGE_TITLE
    page = live_page.set_title(skeleton, TITLE_SLOT, connector, title)
    return page.replace(SCRIPT_SLOT, live_page.core_script() + "<script>\n" + loader + "\n</script>\n" + SCRIPT_SLOT)


def main(argv: list[str] | None = None) -> int:
    return live_page.run(__doc__, render, argv)


if __name__ == "__main__":
    sys.exit(main())
