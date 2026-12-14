# /// script
# requires-python = ">=3.9"
# dependencies = ["pypdf"]
# ///
"""Read last year's Form ADV and set its Schedule D 7.B.(1) values beside Carta's.

    prior_filing.py read --source sec --crd <crd> --reporting-date YYYY-MM-DD --out FILE
    prior_filing.py read --source client --pdf <path to a PDF the user shared> [--reporting-date YYYY-MM-DD] --out FILE [--replace-only-if-ok]
    prior_filing.py read --source client --url <https link the user pasted> [--reporting-date YYYY-MM-DD] --out FILE [--replace-only-if-ok]

`--source sec` downloads the adviser's latest public Form ADV PDF from reports.adviserinfo.sec.gov, the same
file `sec_adviser_lookup.py` reads. The SEC site shows only the latest filing, so it counts as last year's only
when its cover says it was filed on or before `--reporting-date`; a filing dated after it is this
season's filing, and nothing is read from it. `--source client` reads a PDF the user gave: a file on this machine,
or an https link the user pasted (only https, never a local or private address, and at most 5 redirects, each
checked the same way). Both write the same result, tagged `source: sec` or `source: client`.

The result is the filing's cover (type, date), the fund-level answers of Schedule D 7.B.(1) for each private fund
(Q2 state and country organized, Q10 type of fund, Q11 gross asset value, Q13 beneficial owners, Q14, Q15(a), Q16) and the private fund ID
(805-...), and goes to
`--out` and stdout. `build_form_adv_data.py build --prior-filing-read FILE` sets it against Carta's own figures.
`compare` writes the words both generators show (`STATUS_LABELS`, `SOURCE_LABELS`, `TYPE_LABELS`), so neither
generator holds its own copy.

Yes/No answers sit in checkbox form fields, which text extraction loses. No Yes/No item is read; the result's
`yes_no` says whether the PDF carries form fields at all. Question 10's boxes are images: the one that differs from
the other six is the type of fund (`page_q10_marks`).

Exit codes: 0 read (a PDF that cannot be used is a normal result with its own `status`), 1 the file or link could
not be fetched or read, 2 unusable input or missing PDF reader, 3 the server blocked the request (HTTP 403 or 429).
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import ipaddress
import json
import math
import os
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Tuple

import sec_adviser_lookup as sec

# -- statuses ------------------------------------------------------------------

READ_OK = "ok"
READ_NO_TEXT = "no_text"  # a scanned PDF: no text to read
READ_NOT_FORM_ADV = "not_form_adv"
READ_NO_FUNDS = "no_private_funds"
READ_NOT_LAST_YEAR = "not_last_year"

SAME = "same"
CHANGED = "changed"
NOT_IN_LAST_YEAR = "not_in_last_year"
CARRY_FORWARD = "carry_forward"  # Carta has no value for the item: last year's answer is shown to confirm
NOT_COMPARABLE = "not_comparable"
STATUSES = (SAME, CHANGED, NOT_IN_LAST_YEAR, CARRY_FORWARD, NOT_COMPARABLE)

# The words the guide and the Excel file show. `compare` writes them into the comparison; the generators render them.
STATUS_LABELS = {SAME: "Same", CHANGED: "Changed", NOT_IN_LAST_YEAR: "Not in last year's filing",
                 CARRY_FORWARD: "Confirm", NOT_COMPARABLE: "Cannot compare"}
SOURCE_LABELS = {"sec": "the SEC's public adviser site", "client": "a filing you shared"}
TYPE_LABELS = {"annual": "Annual Amendment", "other_than_annual": "Other-Than-Annual Amendment", "other": "filing"}
DEFAULT_SOURCE_LABEL = "a prior filing"
DEFAULT_TYPE_LABEL = TYPE_LABELS["other"]

# Schedule D 7.B.(1) Q11 is filed two ways; `gross_method` in the data file says which.
GROSS_PLUS_UNCALLED = "gross_plus_uncalled"
GROSS_ONLY = "gross_only"
# Both files add this to the Q11 header while the method is still the skill's default (`gross_method_confirmed` is
# not true in the data file) and some fund's two methods differ.
METHOD_NOT_CONFIRMED = "default method, verify"
# A filing for this season's reporting date is no comparison for last year's values; `read_funds` hands its funds to the Q11 method
# check, domicile and the filing comparison (`filing_checks.py`).
SEASON_FUNDS = "season_funds"
Q11_ITEM = "Schedule D 7.B.(1) Q11"
FILING_CURRENCY = "USD"  # Form ADV Schedule D Q11 is asked in US dollars

MATCH_ID = "fund_id"
MATCH_NAME = "name"

CLIENT_TIMEOUT = 90
MAX_REDIRECTS = 5
MIN_TEXT_CHARS = 200  # a Form ADV with fewer characters on all its pages is a scan
FUND_ID = re.compile(r"\b(805-\d{6,})\b")


class BadInput(Exception):
    pass


# -- reading the PDF -----------------------------------------------------------


def _words(text: str) -> str:
    return r"\s+".join(re.escape(w) for w in text.split())


# Question 1(a) opens each fund of 7.B.(1); other questions also say "name of the private fund", which must not split a fund.
_FUND_START = re.compile(r"\b1\.\s+\(a\)\s+" + _words("Name of the private fund:") + r"\s*\n(.+)")
# A value counts only as the whole next token after its label: when the answer is blank, the number that follows is the
# next question's own ("12." or "14."), never this one's.
_NUMBER = r"(\d[\d,]*(?:\.\d+)?)(?!\S)"
_Q11 = re.compile(r"\b11\.\s+" + _words("Current gross asset value of the private fund:") + r"\s*\$?\s*" + _NUMBER)
_Q13 = re.compile(r"\b13\.\s+Approximate\s+number\s+of\s+the\s+private\s+fund.s\s+beneficial\s+owners:\s*" + _NUMBER)
_Q14 = re.compile(r"\b14\.\s+What\s+is\s+the\s+approximate\s+percentage\s+of\s+the\s+private\s+fund\s+beneficially\s+owned\s+by\s+you\s+and\s+your\s+related\s+persons:\s*(\d+(?:\.\d+)?)\s*%")
_Q15A = re.compile(r"\b15\.\s+\(a\)\s+What\s+is\s+the\s+approximate\s+percentage\s+of\s+the\s+private\s+fund\s+beneficially\s+owned\s+\(in\s+the\s+aggregate\)\s+by\s+funds\s+of\s+funds:\s*(\d+(?:\.\d+)?)\s*%")
_Q16 = re.compile(r"\b16\.\s+What\s+is\s+the\s+approximate\s+percentage\s+of\s+the\s+private\s+fund\s+beneficially\s+owned\s+by\s+non-United\s+States\s+persons:\s*(\d+(?:\.\d+)?)\s*%")

# Question 10's seven checkboxes are drawn as images, not text: the page prints all seven labels and the checked box is the one
# image that differs from the other six. `read_pdf` finds it and writes it into the page text as a `Q10_MARK` line after the
# question, which is where `parse_funds` reads it.
Q10_TYPES = ("Hedge fund", "Liquidity fund", "Private equity fund", "Real estate fund", "Securitized asset fund",
             "Venture capital fund", "Other private fund")
Q10_QUESTION_TEXT = "What type of fund is the private fund?"
_Q10_QUESTION = re.compile(r"\b10\.\s+" + _words(Q10_QUESTION_TEXT))
_Q10_QUESTION_TAIL = re.compile(_words(Q10_QUESTION_TEXT) + r"\s*$")
_Q10_MARK_PREFIX = "[Question 10 checkbox marked:"
Q10_MARK = _Q10_MARK_PREFIX + " %s]"
_Q10_MARKED = re.compile(re.escape(_Q10_MARK_PREFIX) + r"\s*([^\]\n]+)\]")

# Question 2 prints "State:" and "Country:" labels with each answer on the line after its label: `State: Country:` then
# `Cayman Islands`, or `State:` then `Delaware` then `Country:` then `United States`. The answer counts only when it is
# followed by Question 3, so a page break that cut the answer off is never read as one.
_Q2_START = re.compile(r"\b2\.\s+" + _words("Under the laws of what state or country is the private fund organized:") + r"[ \t]*\n")
_Q2_LABELS = re.compile(r"^(State:)?\s*(Country:)?\s*(.*)$")
_Q3_START = re.compile(r"^3\.\s")


def parse_q2(block: str) -> Optional[Dict[str, Optional[str]]]:
    """The state and country Question 2 gives for one fund's block of text, or None when it holds no complete answer."""
    start = _Q2_START.search(block)
    if not start:
        return None
    state = country = pending = None  # type: Optional[str]
    for raw in block[start.end():].split("\n")[:8]:
        line = raw.strip()
        if not line:
            continue
        if _Q3_START.match(line):
            return {"state": state, "country": country} if (state or country) else None
        if line.startswith(("State:", "Country:")):
            labels = _Q2_LABELS.match(line)
            has_state, has_country, rest = bool(labels.group(1)), bool(labels.group(2)), labels.group(3).strip()
            pending = "country" if has_country else "state"
            if rest and pending == "state" and "Country:" in rest:  # both answers on one line
                left, right = rest.split("Country:", 1)
                state, country, pending = left.strip() or None, right.strip() or None, None
            elif rest:
                state, country = (state, rest) if pending == "country" else (rest, country)
                pending = None
        elif pending == "state":
            state, pending = line, None
        elif pending == "country":
            country, pending = line, None
        else:
            return None
    return None


# What the guide compares, in order: (item, label, key in a fund's read values).
ITEMS = (
    ("Q11", "Gross asset value", "q11"),
    ("Q13", "Number of beneficial owners", "q13"),
    ("Q14", "% owned by you and your related persons", "q14"),
    ("Q15(a)", "% owned by funds of funds", "q15a"),
    ("Q16", "% owned by non-US persons", "q16"),
)


def to_number(value: Any) -> Optional[float]:
    """A finite float, or None for a missing, non-numeric, nan or infinite value (a bool is not a number)."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


NO_CURRENCY_LABEL = "No currency set"


def norm_currency(code: Any) -> Optional[str]:
    """ISO-style 3-letter code, upper-cased; None when missing or not a code."""
    if isinstance(code, str) and re.fullmatch(r"[A-Za-z]{3}", code.strip()):
        return code.strip().upper()
    return None


def counted_raum(fund: Dict[str, Any]) -> float:
    """A fund's regulatory AUM after the part held through other funds of the firm left it."""
    return (fund.get("regulatory_aum") or 0) - (fund.get("raum_excluded") or 0)


def in_filing_currency(fund: Dict[str, Any]) -> bool:
    """The fund reports in the currency Form ADV asks Q11 in, so its figures compare with the filing's."""
    return norm_currency(fund.get("reporting_currency")) == FILING_CURRENCY


def format_amount(code: Optional[str], amount: float) -> str:
    """An amount in its own currency, whole units: "EUR 1,234". A fund with no currency set shows a plain number."""
    text = format(round(amount), ",")
    return "%s %s" % (code, text) if code else text


def currency_sort_key(code: Optional[str]) -> Tuple[bool, str]:
    """Sort order for anything grouped by currency: codes A-Z, the no-currency group last."""
    return (code is None, code or "")


def _number(text: str) -> Optional[float]:
    return to_number(text.replace(",", ""))


def _strip_page_header(text: str) -> str:
    """Drop the running header every page of an IARD PDF repeats (form title, firm, filing type, timestamp,
    warning), so a question's answer that falls at the top of a page still follows its question."""
    lines = (text or "").split("\n")
    if not lines or not lines[0].startswith("FORM ADV"):
        return text or ""
    for i, line in enumerate(lines[:12]):
        if line.strip().startswith("prosecution."):  # the end of the two-line warning that closes the header
            return "\n".join(lines[i + 1:])
    return text


# Question 2 follows the fund's own ID (1.(b)); a master fund's ID, in Question 6, belongs to another fund.
_Q2_LINE = re.compile(r"^\s*2\.\s", re.M)
SUSPECT = "suspect"  # on a fund of the read: its values repeat another fund's, so none of them is used, its Q2 included
SUSPECT_NOTE = "the filing repeats another fund's answers for this fund, so none of them is used"
NOT_READ_NOTE = "could not be read from the filing"
# What a repeated parse leaves behind: funds with the same non-zero Q11 and the same Q13 and Q16.
_REPEAT_KEYS = ("q11", "q13", "q16")


def _own_fund_id(block: str) -> Optional[str]:
    """The fund's own 805-... ID: the one printed before Question 2, never one later in the block (a feeder's master)."""
    head = block[:600]
    q2 = _Q2_LINE.search(head)
    found = FUND_ID.search(head[:q2.start()] if q2 else head)
    return found.group(1) if found else None


def mark_repeated_funds(funds: List[Dict[str, Any]]) -> List[str]:
    """Flag (`SUSPECT`) every fund that shares its Q11, Q13 and Q16 with another fund of the read, Q11 being above zero:
    two or more funds do not hold the same figures to the dollar, but a parse that repeats one fund's section does.
    Returns the names of the funds flagged."""
    groups = {}  # type: Dict[Tuple[Any, ...], List[Dict[str, Any]]]
    for fund in funds:
        if (fund.get("q11") or 0) > 0:
            groups.setdefault(tuple(fund.get(k) for k in _REPEAT_KEYS), []).append(fund)
    flagged = [f for group in groups.values() if len(group) > 1 for f in group]
    for fund in flagged:
        fund[SUSPECT] = True
    return [f["name"] for f in flagged]


def q10_type(text: Any) -> Optional[str]:
    """The Q10 type a text names, in `Q10_TYPES` spelling: "Venture Capital Fund" and "Other Private Fund (Fund of Funds)"
    are Carta's words for two of them. None for any other text."""
    key = " ".join(re.sub(r"\([^)]*\)", " ", str(text or "")).lower().split())
    return next((t for t in Q10_TYPES if t.lower() == key), None)


def _xobject_digests(resources: Any, found: Dict[str, str], depth: int = 0) -> None:
    """Fill `found` with a digest of each XObject reachable from `resources`, by name (the names a form's content uses
    included): an image's data, and a form's own content with the digests of the images it draws, so two forms that wrap
    different images differ."""
    xobjects = (resources or {}).get("/XObject") if resources else None
    if not xobjects or depth > 4:
        return
    for name, ref in xobjects.items():
        obj = ref.get_object()
        kind = obj.get("/Subtype")
        if kind == "/Image":
            found[str(name)] = hashlib.sha1(obj.get_data()).hexdigest()
        elif kind == "/Form":
            inner = {}  # type: Dict[str, str]
            _xobject_digests(obj.get("/Resources"), inner, depth + 1)
            found.update(inner)  # a form's content draws its own images by their names in its resources
            found[str(name)] = hashlib.sha1(obj.get_data() + "".join(inner[k] for k in sorted(inner)).encode()).hexdigest()


def _content_streams(obj: Any, depth: int = 0) -> List[str]:
    """The decoded content of a page or form and of the forms it draws, outermost first."""
    streams = []  # type: List[str]
    contents = obj.get_contents() if hasattr(obj, "get_contents") else obj
    if contents is not None:
        streams.append(contents.get_data().decode("latin-1"))
    xobjects = (obj.get("/Resources") or {}).get("/XObject") if depth < 4 else None
    for ref in (xobjects or {}).values():
        child = ref.get_object()
        if child.get("/Subtype") == "/Form":
            streams += _content_streams(child, depth + 1)
    return streams


_STREAM_EVENT = re.compile(r"\(((?:\\.|[^)\\])*)\)\s*Tj|(/\S+)\s+Do\b")


def page_q10_marks(page: Any) -> List[Optional[str]]:
    """Per Question 10 on a page, in order, the type whose checkbox image differs from the other six; None when the
    seven boxes are not all found, or none or more than one differs. Never a guess from the labels."""
    digests = {}  # type: Dict[str, str]
    _xobject_digests(page.get("/Resources"), digests)
    marks = []  # type: List[Optional[str]]
    for stream in _content_streams(page):
        events = [("text", m.group(1)) if m.group(1) is not None else ("box", digests.get(m.group(2), ""))
                  for m in _STREAM_EVENT.finditer(stream)]
        window = lambda i: "".join(v for k, v in events[max(0, i - 5):i + 1] if k == "text")  # noqa: E731
        starts = [i for i, (kind, _) in enumerate(events)
                  if kind == "text" and _Q10_QUESTION_TAIL.search(window(i)) and not (i and _Q10_QUESTION_TAIL.search(window(i - 1)))]
        # A question's boxes are those between it and the next Question 10, so a fund short of boxes takes none of the next fund's.
        for i, end in zip(starts, starts[1:] + [len(events)]):
            boxes = [v for k, v in events[i + 1:end] if k == "box"]
            odd = [n for n, h in enumerate(boxes) if h and boxes.count(h) == 1]
            marks.append(Q10_TYPES[odd[0]] if len(boxes) == len(Q10_TYPES) and len(odd) == 1 else None)
    return marks


def with_q10_marks(page: Any, text: str) -> str:
    """`text` of a page with a `Q10_MARK` line after each Question 10 whose checked type `page_q10_marks` found. A page
    whose boxes cannot be read keeps its text as it is."""
    questions = list(_Q10_QUESTION.finditer(text))
    if not questions:
        return text
    try:
        marks = page_q10_marks(page)
    except Exception:  # an image or content stream pypdf cannot read leaves Q10 unread, never the whole filing
        return text
    if len(marks) != len(questions):  # the boxes and the text do not line up: read none
        return text
    for match, mark in reversed(list(zip(questions, marks))):
        if mark:
            text = text[:match.end()] + "\n" + Q10_MARK % mark + text[match.end():]
    return text


def parse_funds(page_texts: List[str]) -> List[Dict[str, Any]]:
    """The private funds of Schedule D 7.B.(1) with their fund ID, Q2 (`parse_q2`), Q10 (the type `read_pdf` marked, in
    `Q10_TYPES` spelling) and Q11, Q13, Q14, Q15(a) and Q16.

    A value the filing does not hold, or whose section does not parse, is None; it is never another fund's value. A fund
    counts when the filing holds any of its Q11 to Q16 answers. Funds that repeat each other's values are flagged
    (`mark_repeated_funds`)."""
    text = "\n".join(_strip_page_header(p) for p in page_texts)
    starts = list(_FUND_START.finditer(text))
    funds = []  # type: List[Dict[str, Any]]
    for i, match in enumerate(starts):
        name = match.group(1).strip()
        if not name or name.startswith("("):
            continue
        end = starts[i + 1].start() if i + 1 < len(starts) else len(text)
        block = text[match.end():end]
        fund_id = _own_fund_id(block)
        # A fund's section can open again on a later page, so its answers are spread over several blocks. Only the same
        # name (and the same ID, when both blocks print one) is the same fund.
        row = next((f for f in funds if f["name"] == name and (not fund_id or not f["fund_id"] or f["fund_id"] == fund_id)), None)
        if row is None:
            row = {"name": name, "fund_id": fund_id, "q2": None, "q10": None, "q11": None, "q13": None, "q14": None, "q15a": None,
                   "q16": None}
            funds.append(row)
        row["fund_id"] = row["fund_id"] or fund_id
        if row["q2"] is None:
            row["q2"] = parse_q2(block)
        marked = _Q10_MARKED.search(block)
        if marked and row["q10"] is None:
            row["q10"] = q10_type(marked.group(1))
        for key, pattern in (("q11", _Q11), ("q13", _Q13), ("q14", _Q14), ("q15a", _Q15A), ("q16", _Q16)):
            found = pattern.search(block)
            if found and row[key] is None:
                row[key] = _number(found.group(1))
    # A fund of Section 7.B.(2), which another adviser reports, has no answers of its own.
    kept = [f for f in funds if any(f[k] is not None for k in ("q11", "q13", "q14", "q15a", "q16"))]
    mark_repeated_funds(kept)
    return kept


# Item 5.F.(2)(c) (regulatory AUM, with its account count), Item 5.F.(3) (the part attributable to non-US clients) and the
# private fund count Item 7.B.(1) states. Each is the whole next number after its label, else None.
FIRM_KEYS = ("raum", "raum_accounts", "non_us_raum", "private_fund_count")
_F2_START = re.compile(r"\(2\)[^\n]*[Rr]egulatory\s+[Aa]ssets\s+[Uu]nder\s+[Mm]anagement")
_F3_START = re.compile(r"\(3\)\s+What\s+is\s+the\s+approximate\s+amount\s+of\s+your\s+total\s+regulatory\s+assets\s+under\s+management"
                       r"[^?]*non-United\s+States\s+persons\s*\?\s*\$?\s*" + _NUMBER, re.I)
_F2_TOTAL = re.compile(r"Total:?\s*(?:\([a-z]\)\s*)?\$?\s*" + r"(\d[\d,]*)\s+(?:\([a-z]\)\s*)?(\d[\d,]*)(?!\S)")
_FUND_COUNT = re.compile(r"[Nn]umber\s+of\s+private\s+funds[^:\n]*:\s*" + _NUMBER)


def parse_firm_items(page_texts: List[str]) -> Dict[str, Any]:
    """The filing's firm-level Item 5 and Item 7.B.(1) figures, from the cover and Items section (not Schedule D): `raum`
    and `raum_accounts` (5.F.(2)(c) Total), `non_us_raum` (5.F.(3)) and `private_fund_count`. A figure the text does not
    hold is None, never a guess. `suspect` is true when 5.F.(3) is more than 5.F.(2)(c): the two cannot both be read
    right, so neither is used."""
    text = "\n".join(_strip_page_header(p) for p in page_texts)
    out = {k: None for k in FIRM_KEYS}  # type: Dict[str, Any]
    start = _F2_START.search(text)
    if start:
        window = text[start.end():start.end() + 1500]
        end = re.search(r"\(3\)\s+What", window)
        totals = _F2_TOTAL.findall(window[:end.start()] if end else window)
        if totals:
            out["raum"], out["raum_accounts"] = _number(totals[-1][0]), _number(totals[-1][1])
    f3 = _F3_START.search(text)
    if f3:
        out["non_us_raum"] = _number(f3.group(1))
    count = _FUND_COUNT.search(text)
    if count:
        out["private_fund_count"] = _number(count.group(1))
    out[SUSPECT] = out["raum"] is not None and out["non_us_raum"] is not None and out["non_us_raum"] > out["raum"]
    return out


def form_field_summary(reader: Any) -> Dict[str, Any]:
    """Whether the PDF carries form fields (where a filled Yes/No box is kept), and how many."""
    try:
        fields = reader.get_fields() or {}
    except Exception:  # a damaged form tree is the same as no form
        fields = {}
    if not fields:
        return {"status": "no_form_fields",
                "message": "This PDF has no form fields, so the Yes/No items cannot be read from it. Enter them from last year's filing."}
    return {"status": "not_read", "form_fields": len(fields),
            "message": "This PDF has %d form fields, but Yes/No items are not read. Enter them from last year's filing." % len(fields)}


def read_pdf(body: bytes) -> Tuple[List[str], Dict[str, Any]]:
    """(page texts, yes/no summary) of a PDF in memory. Raises sec.LookupFailed when it cannot be opened or read."""
    reader = sec.open_pdf(body)
    texts = sec.reader_page_texts(reader)
    return [with_q10_marks(page, text) for page, text in zip(reader.pages, texts)], form_field_summary(reader)


def last_year_usable(use: Optional[str], filed: Optional[str], reporting_date: Optional[str]) -> Tuple[bool, str]:
    """(usable, note) for `use`, the answer of `sec.filing_use`, which holds the rule. The note says why a filing is
    not last year's, or what to keep in mind when it is. Without a reporting date nothing is held back."""
    if use is None or use == "last_year":
        return True, ""
    if use == "other_than_annual":
        return True, "an Other-Than-Annual Amendment %s" % OTA_CAVEAT
    if use == "current_season":
        return False, "the filing was filed %s, after %s, so it is this season's filing, not last year's" % (filed, reporting_date)
    return False, "the filing's type or date could not be read from its cover"


def repeat_notes(funds: List[Dict[str, Any]]) -> List[str]:
    """The note for a read whose funds repeat each other's values (`mark_repeated_funds`), else none. One home of the words."""
    names = [f["name"] for f in funds if f.get(SUSPECT)]
    if not names:
        return []
    return ["%d funds (%s) carry the same Q11, Q13 and Q16 answers in the filing, which is how a misread filing looks; "
            "their values are not used: last year's items show %s, and their state or country comes from another record "
            "or is asked" % (len(names), "; ".join(names), STATUS_LABELS[NOT_COMPARABLE])]


OTA_CAVEAT = "may not have refreshed Item 5 or Schedule D"  # the one wording: the intake's last-year line says it in chat, and the read's notes carry it to the guide and the Excel file
OFFER_UNREAD = "unread"  # `last_year_offer` when the filing could not be read, so the SEC's own statement is not known


def last_year_offer(read: Optional[Dict[str, Any]]) -> Optional[str]:
    """Whether the filer is offered the chance to share last year's Form ADV, given the `read` result. The one home
    of that rule. None when last year's annual filing is in hand (a filing the filer shared that read ok, or an
    annual amendment filed on or before the reporting date that read ok) or there is no read to judge. Otherwise
    what the SEC had, as a clause: the SEC's latest filing is an interim amendment, this season's filing, or has a
    cover that could not be read. `OFFER_UNREAD` when the file could not be read at all.

    A read that is ok from the SEC but is an Other-Than-Annual Amendment still feeds the guide; the offer lets the
    filer replace it with the annual filing."""
    if not isinstance(read, dict):
        return None
    ok = read.get("status") == READ_OK
    if read.get("source") != "sec":
        return None if ok else OFFER_UNREAD
    use, filed = read.get("filing_use"), read.get("filing_date")
    if use == "other_than_annual" and ok:
        return "the SEC shows only an Other-Than-Annual Amendment filed %s" % filed
    if use == "current_season":
        return "the SEC's latest filing is this season's, filed %s; last year's annual filing is not on the SEC" % filed
    if use == "unknown":
        return "the SEC's latest filing's type or date could not be read"
    return None if ok else OFFER_UNREAD


def interpret(pages: List[str], yes_no: Dict[str, Any], source: str, reporting_date: Optional[str], crd: Optional[str] = None) -> Dict[str, Any]:
    """The `read` result for one PDF's page texts."""
    cover = sec.parse_cover(pages[0] if pages else "")
    use = sec.filing_use(cover["type"], cover["date"], reporting_date)
    out = {"source": source, "crd": crd, "filing_type": cover["type"], "filing_date": cover["date"],
           "filing_use": use, "funds": [], "yes_no": yes_no, "notes": []}  # type: Dict[str, Any]
    full = "\n".join(pages)
    if len(full.strip()) < MIN_TEXT_CHARS:
        out["status"] = READ_NO_TEXT
        return out
    if "FORM ADV" not in full.upper():
        out["status"] = READ_NOT_FORM_ADV
        return out
    usable, reason = last_year_usable(use, cover["date"], reporting_date)
    if not usable:
        out["status"] = READ_NOT_LAST_YEAR
        out["notes"].append(reason)
        if use == "current_season":
            # Never last year's values; see SEASON_FUNDS for who reads them.
            out[SEASON_FUNDS] = parse_funds(pages)
            out["firm"] = parse_firm_items(pages)
            out["notes"] += repeat_notes(out[SEASON_FUNDS])
        return out
    if reason:
        out["notes"].append(reason)
    out["funds"] = parse_funds(pages)
    out["firm"] = parse_firm_items(pages)
    out["notes"] += repeat_notes(out["funds"])
    out["status"] = READ_OK if out["funds"] else READ_NO_FUNDS
    return out


def read_funds(read: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Every fund of a read a filing's values may be compared with: the funds of an `ok` read (last year's annual or an
    other-than-annual amendment), or the `season_funds` of a filing dated after the reporting date (`filing_use`
    `current_season`). Funds the read flagged `suspect` are kept, so a caller can name them. Any other read gives none."""
    if not isinstance(read, dict):
        return []
    if read.get("status") == READ_OK:
        return list(read.get("funds") or [])
    if read.get("status") == READ_NOT_LAST_YEAR and read.get("filing_use") == "current_season":
        return list(read.get(SEASON_FUNDS) or [])
    return []


SAME_PERIOD_DAYS = 270  # the annual amendment for a fiscal year end is due within 120 days; a later one is another year's


def same_period_annual(read: Optional[Dict[str, Any]], reporting_date: Optional[str]) -> bool:
    """Whether `read` is the Annual Amendment that reports the fiscal year end `reporting_date`, whoever supplied it: an annual
    filing dated after the reporting date and at most `SAME_PERIOD_DAYS` days after it. The one rule behind the Filing comparison
    tab and the findings it holds. An other-than-annual amendment, a filing dated on or before the reporting date and a
    filing dated later than that window never qualify."""
    if not isinstance(read, dict) or read.get("filing_type") != "annual" or not reporting_date:
        return False
    try:
        end = datetime.date.fromisoformat(str(reporting_date))
        filed = datetime.date.fromisoformat(str(read.get("filing_date")))
    except ValueError:
        return False
    return 0 < (filed - end).days <= SAME_PERIOD_DAYS


def domicile_funds(read: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The funds of a read whose Schedule D Q2 may settle a fund's domicile (`read_funds`). Where a fund is organized does
    not depend on which year's filing says it. A fund the read flagged `suspect` gives none: its Q2 sits in the same
    misread block as the values that were thrown out, so it gives no domicile record and no look-alike either."""
    return [f for f in read_funds(read) if not f.get(SUSPECT)]


def filing_label(read: Dict[str, Any]) -> str:
    """A filing read, in words: "Annual Amendment filed 2025-03-26, from the SEC's public adviser site"."""
    kind = TYPE_LABELS.get(read.get("filing_type"), DEFAULT_TYPE_LABEL)
    when = " filed %s" % read["filing_date"] if read.get("filing_date") else ""
    return "%s%s, from %s" % (kind, when, SOURCE_LABELS.get(read.get("source"), DEFAULT_SOURCE_LABEL))


# -- fetching ------------------------------------------------------------------

class _HttpsOnly(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only to another public https address."""

    max_redirections = MAX_REDIRECTS

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        problem = check_client_url(newurl)
        if problem:
            raise urllib.error.URLError("a redirect was refused: " + problem)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _not_global(address: str) -> bool:
    """True when an address (as getaddrinfo gives it) is not a public one."""
    try:
        ip = ipaddress.ip_address(address.split("%", 1)[0])  # drop an IPv6 scope id
    except ValueError:
        return True
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return not ip.is_global


def check_client_url(url: str) -> Optional[str]:
    """None when the link may be fetched; otherwise why not. Only https, and never an address that is not public.

    The host is resolved here, so a name that points at a private address, or a number written in a form such as
    `2130706433`, is refused like `10.0.0.5`. A redirect passes through the same check. A name that changes its
    answer between this check and the fetch is not caught."""
    try:
        parts = urllib.parse.urlsplit(url.strip())
        port = parts.port or 443
    except ValueError:
        return "the link is not a valid address"
    if parts.scheme != "https":
        return "only https links are fetched"
    host = (parts.hostname or "").lower()
    if not host or host == "localhost" or host.endswith((".local", ".internal", ".localhost")):
        return "the link points at a local address"
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        return "the link's address could not be looked up"
    addresses = [str(info[4][0]) for info in infos]
    if not addresses:
        return "the link's address could not be looked up"
    if any(_not_global(a) for a in addresses):
        return "the link points at a private address"
    return None


def client_opener():
    opener = urllib.request.build_opener(_HttpsOnly)
    return lambda request, timeout: opener.open(request, timeout=timeout)


def fetch_client_pdf(url: str, client: Optional[sec.SecClient] = None) -> bytes:
    problem = check_client_url(url)
    if problem:
        raise BadInput("cannot fetch %s: %s. Ask the user to attach the PDF instead." % ("the link", problem))
    client = client or sec.SecClient(opener=client_opener(), label="the site")
    body = client.get(url.strip(), CLIENT_TIMEOUT, limit=sec.MAX_PDF_BYTES)
    if body is None:
        raise sec.LookupFailed("the link returned HTTP 404")
    if not body.startswith(b"%PDF"):
        raise sec.LookupFailed("the link did not return a PDF (it may need a sign-in)")
    return body


def read_local_pdf(path: str) -> bytes:
    try:
        with open(path, "rb") as fh:
            body = fh.read(sec.MAX_PDF_BYTES + 1)
    except OSError as exc:
        raise BadInput("cannot read the PDF %s: %s" % (path, exc))
    if len(body) > sec.MAX_PDF_BYTES:
        raise BadInput("the PDF is larger than %d MB" % (sec.MAX_PDF_BYTES // (1024 * 1024)))
    if not body.startswith(b"%PDF"):
        raise BadInput("%s is not a PDF" % path)
    return body


def read_sec(client: sec.SecClient, crd: str, reporting_date: Optional[str]) -> Dict[str, Any]:
    body = sec.latest_pdf(client, crd)
    if body is None:
        raise sec.LookupFailed("the SEC holds no Form ADV PDF for CRD %s" % crd)
    pages, yes_no = read_pdf(body)
    return interpret(pages, yes_no, "sec", reporting_date, crd)


# -- setting last year's values beside Carta's ----------------------------------

def gross_method(data: Optional[Dict[str, Any]]) -> str:
    """`gross_only` when the data file says so; every other value, or none, is gross plus uncalled."""
    value = str((data or {}).get("gross_method") or "").strip().lower()
    return GROSS_ONLY if value == GROSS_ONLY else GROSS_PLUS_UNCALLED


# The fund-row keys that hold a user's own Q11 figure for a method (the saved answers write them; the guide's fund card
# calls them the same).
Q11_FIGURE_KEY = {GROSS_ONLY: "q11_gross_only", GROSS_PLUS_UNCALLED: "q11_gross_plus_uncalled"}


def q11_computed(fund: Dict[str, Any]) -> Dict[str, Optional[float]]:
    """One fund's two Q11 candidates worked out from its gross assets and uncalled commitments: `gross_only`, and
    `gross_plus_uncalled`, which is None (shown as a dash) when either is unknown. A real 0 is a figure."""
    gross = to_number(fund.get("total_gross_assets"))
    uncalled = to_number(fund.get("unfunded_commitments"))
    both = gross is not None and uncalled is not None
    return {GROSS_ONLY: gross, GROSS_PLUS_UNCALLED: gross + uncalled if both else None}


def q11_figures(fund: Dict[str, Any]) -> Dict[str, Optional[float]]:
    """One fund's two Q11 candidates in its own currency: the figure the user typed for a method (`Q11_FIGURE_KEY`,
    None when they emptied it), else the one `q11_computed` works out."""
    figures = q11_computed(fund)
    return {m: to_number(fund[Q11_FIGURE_KEY[m]]) if Q11_FIGURE_KEY[m] in fund else v for m, v in figures.items()}


def has_unfunded_commitments(funds: Optional[List[Dict[str, Any]]]) -> bool:
    """Some fund has unfunded commitments above zero, so the two Q11 methods differ. The one home of this rule:
    whether the Q11 method is flagged as a default and whether a header says "default method, verify" both follow
    it (the guide template's `METHOD_UNCONFIRMED` is its JavaScript copy)."""
    return any((to_number(f.get("unfunded_commitments")) or 0) > 0 for f in funds or [])


def method_not_confirmed(data: Optional[Dict[str, Any]]) -> bool:
    """True when the Q11 method was not confirmed and it matters (`has_unfunded_commitments`)."""
    data = data or {}
    return data.get("gross_method_confirmed") is not True and has_unfunded_commitments(data.get("funds"))


def infer_gross_method(carta_funds: List[Dict[str, Any]], filed_funds: List[Dict[str, Any]]) -> Optional[str]:
    """The Q11 method a filing for this reporting date used, read from its funds' Q11 against Carta's two figures
    for the matched US dollar funds, equal to the whole dollar. None unless every fund that tells the methods apart
    points the same way."""
    shown = set()
    for fund, (index, _) in zip(carta_funds, match_prior_funds(carta_funds, filed_funds)):
        if index is None or not in_filing_currency(fund):
            continue
        if filed_funds[index].get(SUSPECT):
            continue
        filed = to_number(filed_funds[index].get("q11"))
        figures = q11_figures(fund)
        gross, both = figures[GROSS_ONLY], figures[GROSS_PLUS_UNCALLED]
        if filed is None or gross is None or both is None:
            continue
        # Equal as filed (whole dollars), the rule `compare` calls "same"; a fund where both or neither agree says nothing.
        is_gross, is_both = _status(gross, filed) == SAME, _status(both, filed) == SAME
        if is_gross != is_both:
            shown.add(GROSS_ONLY if is_gross else GROSS_PLUS_UNCALLED)
    return shown.pop() if len(shown) == 1 else None


Q14_OK = "ok"
Q14_NONE = "none"                    # Carta has no committed capital for the fund's partners
Q14_NO_INVESTOR = "no_investor"      # every investor record was one of the firm's own funds
Q14_NO_COMMITMENT = "no_commitment"  # the GP holds NAV but no commitment is on record


def gp_nav_share(fund: Dict[str, Any]) -> Optional[float]:
    """The GP's share of the fund's NAV, in percent: GP NAV over the partners' NAV, else over the fund's NAV."""
    gp, lp = to_number(fund.get("gp_nav")), to_number(fund.get("lp_nav"))
    whole = gp + lp if gp is not None and lp is not None else to_number(fund.get("net_asset_value"))
    return round(gp * 100.0 / whole, 1) if gp is not None and whole is not None and whole > 0 else None


def q14_figure(fund: Dict[str, Any], demo: Dict[str, Any]) -> Dict[str, Any]:
    """Q14, the share owned by the adviser and its related persons: the one definition every file shows.

    It is the GP's commitments plus the commitments of the LP records that are the firm's own funds (the build
    removes those records from the counts and keeps their commitments in `own_fund_committed`), over the fund's total
    commitments before any record was removed (`committed_before_removal`, else `total_committed_all_partners`).
    `state` says how far to trust `value`: `ok`; `none` (no commitments); `no_investor` (every investor record was one
    of the firm's own funds, so no share is given); `no_commitment` (the GP holds NAV but no commitment is on record,
    so 0% is not a reading). Without the commitment totals the value is Query 2's own `pct_gp_commitment`."""
    demo = demo or {}
    gp = to_number(demo.get("total_gp_committed"))
    total = to_number(demo.get("committed_before_removal"))
    if total is None:
        total = to_number(demo.get("total_committed_all_partners"))
    own = to_number(demo.get("own_fund_committed")) or 0.0
    records = int(to_number(demo.get("own_fund_records")) or 0)
    out = {"state": Q14_OK, "value": None, "gp_committed": gp, "own_fund_committed": own, "own_fund_records": records,
           "total_committed": total, "gp_nav_share": gp_nav_share(fund),
           "own_fund_source": demo.get("own_fund_source")}  # type: Dict[str, Any]
    if gp is None or total is None:
        out["value"] = to_number(demo.get("pct_gp_commitment"))
        out["state"] = Q14_OK if out["value"] is not None else Q14_NONE
        return out
    if total <= 0:
        out["state"] = Q14_NONE
        return out
    left = to_number(demo.get("total_active_investors"))
    if records and left is not None and left <= 0:
        out["state"] = Q14_NO_INVESTOR
        return out
    out["value"] = round((gp + own) * 100.0 / total, 1)
    if gp + own <= 0 and (out["gp_nav_share"] or 0) > 0:
        out["state"] = Q14_NO_COMMITMENT
    return out


def carta_values(fund: Dict[str, Any], demo: Dict[str, Any], method: str) -> Dict[str, Optional[float]]:
    owners = to_number(fund.get("total_beneficial_owners"))
    if owners is None:
        owners = to_number((demo or {}).get("total_active_investors"))
    return {"q11": q11_figures(fund)[method], "q13": owners,
            "q14": q14_figure(fund, demo or {})["value"],
            "q15a": to_number((demo or {}).get("pct_fund_of_funds_nav")),
            "q16": to_number((demo or {}).get("pct_non_us_lp_nav"))}


def _status(carta_value: float, prior_value: float) -> str:
    """same or changed, comparing the figures as filed: whole dollars, whole owners, whole percents."""
    return SAME if round(carta_value) == round(prior_value) else CHANGED


def _item_rows(fund: Dict[str, Any], carta: Dict[str, Optional[float]], prior: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    currency = str(fund.get("reporting_currency") or "").strip().upper()
    rows = []  # type: List[Dict[str, Any]]
    suspect = prior is not None and prior.get(SUSPECT) is True
    for item, label, key in ITEMS:
        prior_value = None if prior is None or suspect else prior.get(key)
        carta_value = carta[key]
        # `currency` is the one Carta's amount is in; Form ADV asks Q11 in US dollars, so last year's is USD.
        row = {"item": item, "label": label, "carta": carta_value, "prior": prior_value,
               "currency": (currency or None) if key == "q11" else None, "prior_currency": FILING_CURRENCY if key == "q11" else None,
               "status": NOT_IN_LAST_YEAR, "note": ""}  # type: Dict[str, Any]
        if suspect:
            row["status"] = NOT_COMPARABLE
            row["note"] = SUSPECT_NOTE
        elif prior is None or prior_value is None:
            row["note"] = "this fund is not in last year's filing" if prior is None else NOT_READ_NOTE
        elif key == "q15a" and carta_value is None:
            row["status"] = CARRY_FORWARD
            row["note"] = "Carta has no figure for it; confirm last year's answer still holds"
        elif carta_value is None:
            row["status"] = NOT_COMPARABLE
            row["note"] = "Carta has no figure for this fund"
        elif key == "q11" and not in_filing_currency(fund):
            row["status"] = NOT_COMPARABLE
            row["note"] = ("last year's figure is in US dollars and this fund reports in %s" % currency
                           if currency else "last year's figure is in US dollars and this fund has no reporting currency set")
        else:
            row["status"] = _status(carta_value, prior_value)
        row["status_label"] = STATUS_LABELS[row["status"]]
        rows.append(row)
    return rows


def _pair_once(carta_funds: List[Dict[str, Any]], prior_funds: List[Dict[str, Any]],
               same_name: Callable[[str, str], bool], strict: bool) -> List[Tuple[Optional[int], Optional[str]]]:
    """One matching rule over two fund lists: the private fund ID (805-...) first, when the Carta row holds one
    (`private_fund_id`), else `same_name` on the names as `sec.normalize_fund` spells them (with `strict` as given). A fund
    that matches more than one fund of the other list, or that two funds of the other list match, is left unmatched."""
    prior_ids = [(f.get("fund_id") or "").strip().lower() for f in prior_funds]
    prior_names = [sec.normalize_fund(f.get("name") or "", strict) for f in prior_funds]
    candidates = []  # type: List[Tuple[List[int], str]]
    for fund in carta_funds:
        ident = str(fund.get("private_fund_id") or "").strip().lower()
        by_id = [i for i, p in enumerate(prior_ids) if ident and FUND_ID.match(ident) and p == ident]
        if by_id:
            candidates.append((by_id, MATCH_ID))
            continue
        name = sec.normalize_fund(str(fund.get("fund_name") or ""), strict)
        by_name = [i for i, p in enumerate(prior_names) if len(name) >= sec.MIN_SEC_NAME_CHARS and len(p) >= sec.MIN_SEC_NAME_CHARS and same_name(name, p)]
        candidates.append((by_name, MATCH_NAME))
    claimed = {}  # type: Dict[int, int]
    for hits, _ in candidates:
        for i in hits:
            claimed[i] = claimed.get(i, 0) + 1
    out = []  # type: List[Tuple[Optional[int], Optional[str]]]
    for hits, how in candidates:
        if len(hits) == 1 and claimed[hits[0]] == 1:
            out.append((hits[0], how))
        else:
            out.append((None, None))
    return out


def _same_loose_name(a: str, b: str) -> bool:
    return a == b


def match_prior_funds(carta_funds: List[Dict[str, Any]], prior_funds: List[Dict[str, Any]],
                      same_name: Optional[Callable[[str, str], bool]] = None,
                      strict: bool = False) -> List[Tuple[Optional[int], Optional[str]]]:
    """Per Carta fund, in order: (index of the matching fund in the other filing list, how it matched).

    By default four rules run in turn, each over the funds the one before left unpaired: the private fund ID, then the
    strict name (`sec.same_fund_strict` on `sec.normalize_fund(strict=True)`, which keeps the legal form and the series
    letter, so "Fund IV" and "Fund IV-A" each find their own), then the exact loose name (`sec.normalize_fund` names that are
    equal, so "Fund I, L.P." pairs "Fund I, Ltd." and a feeder pairs its own feeder), then the vehicle-word rule
    (`sec._same_fund`: a feeder's name is its main fund's plus a vehicle word). Each of the last two pairs a fund only when it
    is the one fund of its side that fits one fund of the other side, so a series letter they cannot see never decides
    between two funds.

    A caller that must not match across a legal form or series letter passes `same_name` (and `strict`) to run that one rule
    after the private fund ID instead. A fund that matches more than one fund in the other list, or that two funds of the
    other list match, is left unmatched rather than guessed."""
    if same_name is not None:
        return _pair_once(carta_funds, prior_funds, same_name, strict)
    out = _pair_once(carta_funds, prior_funds, sec.same_fund_strict, True)
    for rule in (_same_loose_name, sec._same_fund):
        open_carta = [n for n, (index, _) in enumerate(out) if index is None]
        claimed = {index for index, _ in out if index is not None}
        open_prior = [i for i in range(len(prior_funds)) if i not in claimed]
        rest = _pair_once([carta_funds[n] for n in open_carta], [prior_funds[i] for i in open_prior], rule, False)
        for n, (index, how) in zip(open_carta, rest):
            if index is not None:
                out[n] = (open_prior[index], how)
    return out


def compare(data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Per fund and item, Carta's value beside last year's with a status. None when the data file holds no
    usable read of a prior filing."""
    block = data.get("prior_filing")
    read = block.get("read") if isinstance(block, dict) else None
    if not isinstance(read, dict) or read.get("status") != READ_OK:
        return None
    funds = data.get("funds") or []
    demos = data.get("investor_demographics") or {}
    method = gross_method(data)
    prior_funds = read.get("funds") or []
    matches = match_prior_funds(funds, prior_funds)
    used = set()
    rows = []  # type: List[Dict[str, Any]]
    counts = {s: 0 for s in STATUSES}
    for fund, (index, how) in zip(funds, matches):
        prior = prior_funds[index] if index is not None else None
        if index is not None:
            used.add(index)
        items = _item_rows(fund, carta_values(fund, demos.get(fund.get("fund_uuid")) or {}, method), prior)
        for it in items:
            counts[it["status"]] += 1
        rows.append({"fund_name": fund.get("fund_name"), "matched_by": how,
                     "prior_name": prior.get("name") if prior else None,
                     "prior_fund_id": prior.get("fund_id") if prior else None, "items": items})
    filing_type, filing_date = read.get("filing_type"), read.get("filing_date")
    type_label = TYPE_LABELS.get(filing_type, DEFAULT_TYPE_LABEL)
    return {
        "source": read.get("source"), "crd": read.get("crd"), "filing_type": filing_type,
        "filing_date": filing_date, "notes": list(read.get("notes") or []),
        "funds": rows,
        "not_in_carta": [{"name": f.get("name"), "fund_id": f.get("fund_id")} for i, f in enumerate(prior_funds) if i not in used],
        "yes_no": read.get("yes_no") or {}, "counts": counts,
        "source_label": SOURCE_LABELS.get(read.get("source"), DEFAULT_SOURCE_LABEL),
        "filing_label": "%s filed %s" % (type_label, filing_date) if filing_date else type_label,
        "review_labels": [STATUS_LABELS[s] for s in STATUSES if s != SAME],
    }


# -- command line -----------------------------------------------------------------

def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    r = sub.add_parser("read", help="read the fund-level answers of a Form ADV PDF")
    r.add_argument("--source", required=True, choices=("sec", "client"))
    r.add_argument("--crd", help="--source sec: the adviser's CRD number")
    r.add_argument("--pdf", help="--source client: a PDF on this machine")
    r.add_argument("--url", help="--source client: an https link the user pasted")
    r.add_argument("--reporting-date", help="YYYY-MM-DD; a filing dated after it is this season's, not last year's")
    r.add_argument("--out", required=True, help="where to write the JSON result")
    r.add_argument("--replace-only-if-ok", action="store_true",
                   help="leave an existing --out file as it is unless this read's status is ok, so a file the user "
                        "shares cannot replace the SEC's read with one that could not be used")
    return parser


def run(argv: Optional[List[str]] = None, client: Optional[sec.SecClient] = None) -> Tuple[int, Optional[Dict[str, Any]], str]:
    """(exit code, result or None, message for stderr)."""
    args = _parser().parse_args(argv)
    try:
        if args.reporting_date and not sec._DATE.match(args.reporting_date):
            raise BadInput("--reporting-date must be YYYY-MM-DD, got %r" % args.reporting_date)
        if args.source == "sec":
            crd = (args.crd or "").strip()
            if not sec._CRD.match(crd) or args.pdf or args.url:
                raise BadInput("--source sec takes --crd, the numeric CRD number, and no --pdf or --url")
            result = read_sec(client or sec.SecClient(), crd, args.reporting_date)
        else:
            if bool(args.pdf) == bool(args.url) or args.crd:
                raise BadInput("--source client takes exactly one of --pdf and --url, and no --crd")
            body = read_local_pdf(args.pdf) if args.pdf else fetch_client_pdf(args.url, client)
            pages, yes_no = read_pdf(body)
            result = interpret(pages, yes_no, "client", args.reporting_date)
    except (BadInput, sec.PdfReaderUnavailable) as exc:
        return 2, None, str(exc)
    except sec.LookupFailed as exc:
        return (3 if exc.blocked else 1), None, "Reading last year's filing failed: %s" % exc
    except sec.CapReached:
        return 1, None, "Reading last year's filing failed: stopped at the request limit"
    if args.replace_only_if_ok and result["status"] != READ_OK and os.path.exists(args.out):
        return 0, result, ""
    try:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=1)
    except OSError as exc:
        return 2, None, "cannot write %s: %s" % (args.out, exc)
    return 0, result, ""


def main(argv: Optional[List[str]] = None) -> int:
    code, result, message = run(argv)
    if message:
        print(message, file=sys.stderr)
    if result is not None:
        print(json.dumps(result, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(main())
