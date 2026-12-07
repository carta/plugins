#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.9"
# dependencies = ["reportlab>=4,<5"]
# ///
"""Write pasted financial text, read from stdin, to an uploadable PDF."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import unicodedata
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from reportlab.lib.pagesizes import letter
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

# Courier because a paste that *did* keep its column spacing keeps it here too.
# A proportional face would collapse the alignment the source had.
FONT_NAME = "Courier"
FONT_SIZE = 9
LEADING = 11.5
MARGIN = 54  # 0.75in

# Continuation lines are indented so a wrapped amount cannot be misread as its
# own line item.
WRAP_INDENT = "    "

MONTHS = (
    "jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec|january|february|"
    "march|april|june|july|august|september|october|november|december"
)
# Digit-bounded rather than word-bounded, so "FY2026" counts and no run of digits
# inside an amount does.
YEAR_RE = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")
PERIOD_WORD_RE = re.compile(
    r"\b(?:q[1-4]|fy|cy|h[12]|ytd|qtd|mtd|ended|ending|as of|period|month|quarter|year|"
    + MONTHS
    + r")\b",
    re.IGNORECASE,
)
# A tag that carries its own year: FY2026, Q2 2026, FY-26. The year here has no word
# boundary before it, so YEAR_RE alone would miss it.
PERIOD_TAG_RE = re.compile(r"\b(?:fy|cy|q[1-4]|h[12])\s*-?'?\d{2,4}\b", re.IGNORECASE)
# Two digits or more: a lone "1" is a footnote marker, not an amount.
AMOUNT_RE = re.compile(r"\d[\d,.]*\d")

MIN_LINES = 3
MIN_AMOUNT_LINES = 2


def normalize(raw: str) -> List[str]:
    """Split pasted text into the lines that go on the page.

    Interior blanks stay: they separate sections, and that grouping is signal
    for the extractor. Leading and trailing blanks are paste artifacts. A
    character Unicode treats as a line break (vertical tab, form feed, NEL, line
    and paragraph separators) starts a new line; any other control or format
    character (zero-width spaces, byte-order marks, NUL, escape) is dropped,
    because the PDF font cannot draw it.
    """
    lines: List[str] = []
    # splitlines() ends a line at every character Unicode treats as a line break
    # (\r\n, \r, \x0b, \x0c, \x1c-\x1e, \x85, U+2028, U+2029), so a Shift+Enter
    # between two figures never fuses them. Cf: invisible format characters; Cc:
    # the remaining control characters, but not tab.
    for line in raw.splitlines():
        line = "".join(
            char for char in line
            if char == "\t" or unicodedata.category(char) not in ("Cc", "Cf")
        )
        # The PDF font has no true minus; a statement's negative reads the same as a hyphen.
        lines.append(line.replace("\u2212", "-").expandtabs(4).rstrip())
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def looks_like_financial_data(lines: List[str]) -> Tuple[bool, Optional[str]]:
    """Check the paste is statement-shaped, so prose never becomes a PDF."""
    filled = [line for line in lines if line.strip()]
    if len(filled) < MIN_LINES:
        return False, (
            "the pasted text is only {n} line(s) — too little to read as a "
            "financial statement".format(n=len(filled))
        )
    with_amounts = [line for line in filled if AMOUNT_RE.search(line)]
    if len(with_amounts) < MIN_AMOUNT_LINES:
        return False, (
            "the pasted text has almost no numbers in it, so it does not look "
            "like a financial statement"
        )
    return True, None


def has_period_labels(lines: List[str]) -> bool:
    """True when some line names the period(s) the columns belong to.

    A multi-column header repeats the year ("Q2 2026  Q2 2025"). A
    single-period statement names one year beside a period word.
    """
    for line in lines:
        if PERIOD_TAG_RE.search(line):
            return True
        years = YEAR_RE.findall(line)
        if len(years) >= 2:
            return True
        if years and PERIOD_WORD_RE.search(line):
            return True
    return False


def wrap(line: str, width: float) -> List[str]:
    """Break one line to the printable width, preferring word boundaries."""
    if not line:
        return [""]
    if stringWidth(line, FONT_NAME, FONT_SIZE) <= width:
        return [line]

    out: List[str] = []
    remaining = line
    indent = ""
    while remaining:
        budget = width - stringWidth(indent, FONT_NAME, FONT_SIZE)
        # Longest prefix that fits, then retreat to the last space in it. Width
        # grows with length: double an upper bound until it overshoots, then bisect,
        # so each row costs its own length rather than the whole line's.
        high = 64
        while high < len(remaining) and stringWidth(remaining[:high], FONT_NAME, FONT_SIZE) <= budget:
            high *= 2
        low, high = (high // 2 if high > 64 else 1), min(high, len(remaining))
        while low < high:
            mid = (low + high + 1) // 2
            if stringWidth(remaining[:mid], FONT_NAME, FONT_SIZE) > budget:
                high = mid - 1
            else:
                low = mid
        cut = low
        chunk = remaining[:cut]
        if cut < len(remaining):
            space = chunk.rfind(" ")
            if space > 0:
                chunk = chunk[:space]
        out.append(indent + chunk)
        remaining = remaining[len(chunk):].lstrip(" ")
        indent = WRAP_INDENT
    return out


# The built-in Courier face draws only what Windows-1252 encodes; anything else
# comes out as a black box while the PDF still looks fine.
FONT_ENCODING = "cp1252"


def unsupported_characters(lines: List[str]) -> List[str]:
    """Distinct characters the PDF font cannot draw, in order of first appearance."""
    seen: Dict[str, None] = {}
    for line in lines:
        for char in line:
            if char not in seen:
                try:
                    char.encode(FONT_ENCODING)
                except UnicodeEncodeError:
                    seen[char] = None
    return list(seen)


def unique_path(out_dir: Path, stem: str) -> Path:
    """A path that does not exist yet, so a second paste cannot overwrite the first."""
    candidate = out_dir / "{stem}.pdf".format(stem=stem)
    n = 2
    while candidate.exists():
        candidate = out_dir / "{stem}-{n}.pdf".format(stem=stem, n=n)
        n += 1
    return candidate


def render(lines: List[str], out_path: Path) -> None:
    """Draw one pasted line per text line, paging as needed."""
    page_width, page_height = letter
    printable = page_width - 2 * MARGIN
    pdf = canvas.Canvas(str(out_path), pagesize=letter)
    pdf.setTitle(out_path.stem)
    pdf.setFont(FONT_NAME, FONT_SIZE)

    y = page_height - MARGIN
    for line in lines:
        for piece in wrap(line, printable):
            if y < MARGIN:
                pdf.showPage()
                pdf.setFont(FONT_NAME, FONT_SIZE)
                y = page_height - MARGIN
            pdf.drawString(MARGIN, y, piece)
            y -= LEADING
    pdf.save()


def build(raw: str, out_dir: Optional[Path] = None, today: Optional[date] = None) -> Dict:
    """Materialize the paste, or refuse it. `period_labels` is reported, not repaired."""
    lines = normalize(raw)
    ok, why = looks_like_financial_data(lines)
    if not ok:
        return {"ok": False, "error": why, "line_count": len(lines)}

    bad = unsupported_characters(lines)
    if bad:
        shown = ", ".join(repr(char) for char in bad[:5])
        return {
            "ok": False,
            "error": "the pasted text has characters the PDF font cannot draw ({shown}), "
            "so they would print as black boxes.".format(shown=shown),
            "line_count": len(lines),
        }

    # Pasted financials are private: the default folder is owner-only, and so is
    # every file written, wherever the folder is.
    if out_dir is None:
        target_dir = Path(tempfile.gettempdir()) / "carta-pasted-financials"
    else:
        target_dir = out_dir
    stamp = (today or date.today()).isoformat()
    out_path = None
    try:
        target_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        if out_dir is None:
            os.chmod(str(target_dir), 0o700)
        out_path = unique_path(target_dir, "pasted-financials-{stamp}".format(stamp=stamp))
        render(lines, out_path)
        os.chmod(str(out_path), 0o600)
    except Exception as exc:  # OSError, or whatever reportlab raises on bad input
        if out_path is not None and out_path.exists():
            out_path.unlink()
        return {
            "ok": False,
            "error": "could not write the PDF: {exc}".format(exc=exc),
            "line_count": len(lines),
        }

    return {
        "ok": True,
        "path": str(out_path),
        "filename": out_path.name,
        "line_count": len([line for line in lines if line.strip()]),
        "bytes": out_path.stat().st_size,
        "period_labels": has_period_labels(lines),
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Write pasted financial text (stdin) to an uploadable PDF."
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Directory for the PDF. Defaults to a carta-pasted-financials dir "
        "under the system temp dir. The filename is generated.",
    )
    args = parser.parse_args(argv)

    # stdin, not argv: shell quoting mangles a paste full of $ and parens, and
    # the mangled text still yields a valid PDF with wrong numbers in it.
    # Decoded as UTF-8 explicitly: the console's default on Windows is cp1252.
    try:
        raw = sys.stdin.buffer.read().decode("utf-8")
    except UnicodeDecodeError as exc:
        result = {"ok": False, "error": "the pasted text is not valid UTF-8: " + str(exc)}
    else:
        result = build(raw, out_dir=args.out_dir)
    json.dump(result, sys.stdout)
    sys.stdout.write("\n")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
