"""Build steps for a live page: the connector meta tag, the inlined core script and the command line.

A page sandbox forbids external references, so every shared script is inlined into the page text.
"""
from __future__ import annotations

import argparse
import html
from pathlib import Path
from typing import Callable, List, Optional

SHARED = Path(__file__).resolve().parent
DEFAULT_CONNECTOR = "Carta"


def core_script() -> str:
    """The shared loader core as an inline script block, to sit before the page loader."""
    return "<script>\n" + (SHARED / "loader-core.js").read_text(encoding="utf-8") + "\n</script>\n"


def set_title(page: str, title_slot: str, connector: str, title: str) -> str:
    """Replace the skeleton title with the connector meta tag and the page title."""
    meta = f'<meta name="carta-connector" content="{html.escape(connector, quote=True)}">\n'
    return page.replace(title_slot, meta + f"<title>{html.escape(title)}</title>")


def run(doc: str, render: Callable[[str, str], str], argv: Optional[List[str]] = None) -> int:
    """Parse the shared flags, write the rendered page and print its path."""
    parser = argparse.ArgumentParser(description=doc)
    parser.add_argument("--connector", default=DEFAULT_CONNECTOR, help="the display name of the Carta connector the page reads through")
    parser.add_argument("--organization", default="", help="the organization the title names")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render(args.connector.strip() or DEFAULT_CONNECTOR, args.organization.strip()), encoding="utf-8")
    print(f"wrote {args.out}")
    return 0
