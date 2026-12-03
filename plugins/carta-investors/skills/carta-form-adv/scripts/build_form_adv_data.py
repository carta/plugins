# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Build form_adv_data.json from the saved results of Queries 1, 2, 3, 4, 6, 7 and 8 (Queries 1, 2 and 7 for an ERA).

The agent saves each result exactly as the Carta MCP returned it (never retyped) and this
script does the rest: it parses the rows, refuses a result the server cut short, joins the
pages of a paged result, and writes the file both generators read.

    build_form_adv_data.py clear --dir DIR
    build_form_adv_data.py check --dir DIR [--query N ...] [--adviser-type registered|era]
    build_form_adv_data.py funds --dir DIR
    build_form_adv_data.py names --dir DIR
    build_form_adv_data.py own-funds --dir DIR [--adviser-type registered|era]
    build_form_adv_data.py build --dir DIR --firm-name NAME --reporting-date YYYY-MM-DD [--adviser-type registered|era] [--outside-us CHOICE] [--gross-method METHOD]
                           [--feeders CHOICE] [--own-fund-lps CHOICE]
                           [--crd CRD] [--prior-filing-source sec_latest|user|none] [--prior-filing-date YYYY-MM-DD]
                           [--prior-filing-type annual|other_than_annual|other] [--prior-filing-read FILE]

`funds` lists the funds in Query 1 with a number each and a suggestion for which are organized
outside the US (Carta holds fund domicile, but the data role Query 1 runs as cannot read it, so the user confirms it).
`--outside-us` takes the user's answer: `suggested`, `none`, `all`, or the fund numbers `funds` printed
(`1,4,7`). It sets `organized_outside_us` and `domicile_source` on every fund; without it every fund
carries the suggestion and `domicile_source` is `hint`, which both files label as unconfirmed.

`own-funds` reads Queries 7 and 8 and prints the firm's own funds that would be counted twice: what is applied from
the warehouse link without a question, what rests on a name or amount match alone, what the build takes out per currency, and
`ask: yes|no`. The build always removes them (see `own_funds.py`): the value of a fund's positions in other funds of
the firm from its regulatory AUM (its cash and unfunded commitments stay), and an LP record that is one of the firm's
own funds from the counts, owners and look-through (its commitment still counts toward Q14).
`--feeders` and `--own-fund-lps` are the user's answers: `suggested`, `data-only` (keep what the warehouse link shows,
drop the findings that rest on a name or amount match), `none`, or for `--feeders` the fund numbers `funds` printed, which add those funds
as funds that hold other funds of the firm. An answer drops or confirms only the findings that rest on a name or amount match,
except `none`, which takes nothing out. Without an answer those findings are applied and marked unconfirmed.
For an ERA, `own-funds` and `build` read Query 7 alone: only what the warehouse link shows is taken out of a fund's
assets (and so out of Section 2.B), no LP record is removed, and nothing is asked.

`names` writes the firm's fund names from Query 1, one per line, to DIR/fund_names.txt (the file
`sec_adviser_lookup.py search --funds` reads) and prints the firm name, the file and the fund count as JSON.

`--crd`, `--prior-filing-source`, `--prior-filing-date` and `--prior-filing-type` record `prior_filing` in the data file.
`--prior-filing-read` names the result of `prior_filing.py read` (last year's Form ADV, from the SEC or a client PDF). It
is stored as `prior_filing.read`, fills the source, CRD, date and type the flags leave out (`sec` is `sec_latest`,
`client` is `user`), and `prior_filing.comparison` sets last year's Schedule D 7.B.(1) values beside Carta's with a
status per item. A read whose status is not `ok` is refused.

`--gross-method` takes how the firm files each fund's Schedule D §7.B.(1) Q11 gross asset value:
`gross_plus_uncalled` (gross assets plus uncalled commitments, the default) or `gross_only`. It is
written to the data file as `gross_method`; both files headline that value and show the other beside it.
Item 5.F.(2) regulatory AUM is gross assets plus unfunded commitments whichever is chosen.

The data file also carries `schedule_d_answers`: Schedule D 7.B.(1) Q2, Q3, Q6, Q8, Q14, Q15, Q23 and Q26 per fund,
each Verify (a Carta value) or Manual (with the reason), and for an ERA Section 2.B private fund assets per currency.
`schedule_d_answers.py` holds the rules and the wording.

`clear` empties DIR of earlier results (`qN.json`, `qN.part*.json`, `fund_names.txt`, `form_adv_data.json`,
`prior_read.json`) and
creates it if missing; run it once before Query 1 so a file from an earlier run is never read.

Files in DIR: `qN.json` for a one-page result, then `qN.part2.json`, `qN.part3.json`, ... for
each further page. `--qN FILE [FILE ...]` names the page files directly (for example the file
the harness saved a large result to).

A saved file counts only if it carries the MCP's `total_rows` summary; error text, an empty
file or JSON in a shape this script does not know is refused, never read as zero rows.

Exit codes: 0 done, 2 unusable input, 3 a result is incomplete (the message names the query
and the `offset` of the first row not yet saved). Nothing is written unless every query is complete.
"""
import argparse
import base64
import binascii
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

import own_funds
import prior_filing as prior_read
import schedule_d_answers

QUERIES = (1, 2, 3, 4, 6)
# Queries 7 and 8 find the firm's own funds inside its own data. They go together and are read when saved.
OWN_FUND_QUERIES = (7, 8)
# An ERA runs Query 7 alone: it takes assets held through another fund of the firm out of Section 2.B, and it
# removes no LP record, so Query 8 is not read.
ERA_OWN_FUND_QUERIES = (7,)
# An exempt reporting adviser (ERA) completes no Item 5, and Queries 3, 4 and 6 feed only Item 5.F.(3) and
# 5.D, so an ERA run saves Queries 1 and 2 alone. `adviser_type` is written to the data file either way.
ADVISER_TYPES = ("registered", "era")
ERA_QUERIES = (1, 2)
# How a fund's Q11 gross asset value is figured; a data file without `gross_method` is the default.
GROSS_METHODS = (prior_read.GROSS_PLUS_UNCALLED, prior_read.GROSS_ONLY)
DEFAULT_GROSS_METHOD = GROSS_METHODS[0]
DEFAULT_NAME_FILE = "form_adv_data.json"
FUND_NAMES_FILE = "fund_names.txt"
PRIOR_READ_FILE = "prior_read.json"  # where SKILL.md has `prior_filing.py read` write its result
PRIOR_FILING_SOURCES = ("sec_latest", "user", "none")
PRIOR_FILING_TYPES = ("annual", "other_than_annual", "other")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_CRD = re.compile(r"^\d{1,9}$")
# The skill's Error Handling keys on "run clear" in this instruction.
_RESTART = "run clear, then run every query again from Query 1"
# The `--outside-us` words, and how a fund's domicile entered the data file.
_OUTSIDE_US_WORDS = ("suggested", "none", "all")
# Legal structures that exist only outside the US (Carta's legal_structure also takes lp, llc and the like).
_NON_US_STRUCTURES = frozenset({"corporation", "ltd", "sarl", "sa", "scsp", "scs", "sca"})
# The domicile sources are the ones schedule_d_answers.py labels "You confirmed" and "Suggestion".
DOMICILE_USER = schedule_d_answers.SOURCE_USER
DOMICILE_HINT = schedule_d_answers.SOURCE_HINT

# The MCP puts a summary ahead of the rows: `total_rows: N | offset: 0 | limit: L | next_offset: K`
# as text, or the same keys as a JSON object.
_SUMMARY_KEYS = {"total_rows", "row_count", "offset", "limit", "format", "bytes", "next_offset", "has_next"}
_NEXT_OFFSET = re.compile(r"next_offset\"?\s*[:=]\s*\"?(\d[\d,]*)", re.I)
_OFFSET = re.compile(r"(?<![\w])offset\"?\s*[:=]\s*\"?(\d[\d,]*)", re.I)
_TOTAL_ROWS = re.compile(r"total_rows\"?\s*[:=]\s*\"?(\d[\d,]*)", re.I)
_TRUNCATED = re.compile(r"truncat\w*(?:\"?\s*[:=]\s*\"?(\w+))?", re.I)
_SEPARATOR = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
_NUMBER = re.compile(r"^-?(0|[1-9]\d*)(\.\d+)?$")


class Unusable(Exception):
    """The input cannot be turned into rows."""


class Incomplete(Exception):
    """The result is cut short; `next_offset` is the page still to fetch."""

    def __init__(self, message: str, next_offset: Optional[int]):
        super().__init__(message)
        self.next_offset = next_offset


class Page:
    def __init__(self, rows, total_rows, offset, next_offset, truncated):
        self.rows = rows
        self.total_rows = total_rows
        self.offset = offset
        self.next_offset = next_offset
        self.truncated = truncated


def _int(text: str) -> int:
    return int(text.replace(",", ""))


def _meta(text: str) -> Dict[str, Any]:
    found = {}  # type: Dict[str, Any]
    for key, pattern in (("next_offset", _NEXT_OFFSET), ("offset", _OFFSET), ("total_rows", _TOTAL_ROWS)):
        m = pattern.search(text)
        if m:
            found[key] = _int(m.group(1))
    for m in _TRUNCATED.finditer(text):
        if (m.group(1) or "").lower() not in ("false", "0", "no", "null", "none"):
            found["truncated"] = True
    return found


def _is_summary(obj: Any) -> bool:
    """The MCP's own summary object: it carries `total_rows`, or is a `row_count` summary of known keys.

    A `row_count` summary without `total_rows` is recognised so it is never read as a row; the
    page is then refused, because without `total_rows` a cut-short page cannot be told apart.
    """
    return isinstance(obj, dict) and ("total_rows" in obj or (
        bool(obj) and set(obj) <= _SUMMARY_KEYS and "row_count" in obj))


def _is_blocks(items: Any) -> bool:
    return isinstance(items, list) and bool(items) and all(
        isinstance(b, dict) and b.get("type") in ("text", "resource") for b in items)


def _falsy(value: Any) -> bool:
    return str(value).strip().lower() in ("", "false", "0", "no", "null", "none")


def _split_cells(line: str) -> List[str]:
    line = line.strip().replace("\\|", "\x00")
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [c.strip().replace("\x00", "|") for c in line.split("|")]


def _coerce(header: str, cell: str) -> Any:
    # A table has lost its types. Names and ids stay text; "null" and empty cells become null.
    if cell == "" or cell.lower() == "null":
        return None
    if "name" in header or header.endswith("_id") or header.endswith("uuid"):
        return cell
    if _NUMBER.match(cell):
        return float(cell) if "." in cell else int(cell)
    return cell


def _table_rows(lines: List[str], sep: int) -> Tuple[List[Dict[str, Any]], List[str]]:
    """Rows of the markdown table whose separator line is `lines[sep]`, plus every other line."""
    header = [h.strip().lower() for h in _split_cells(lines[sep - 1])]
    other = lines[: sep - 1]
    rows = []  # type: List[Dict[str, Any]]
    i = sep + 1
    while i < len(lines) and lines[i].strip() and "|" in lines[i]:
        cells = _split_cells(lines[i])
        extra = len(cells) - len(header)
        if extra < 0:
            raise Unusable("table row %d has %d cells, the header has %d" % (len(rows) + 1, len(cells), len(header)))
        if extra:
            # A ' | ' inside a name made extra cells: fold them back into the one name column.
            named = [k for k, h in enumerate(header) if "name" in h]
            if len(named) != 1:
                raise Unusable(
                    "a table row has a '|' inside a cell and the table has %d name columns; "
                    "run the query again with \"format\": \"ndjson\"" % len(named))
            k = named[0]
            cells[k:k + extra + 1] = [" | ".join(cells[k:k + extra + 1])]
        rows.append({h: _coerce(h, c) for h, c in zip(header, cells)})
        i += 1
    return rows, other + lines[i:]


def _blocks_text(blocks: List[Any]) -> str:
    parts = []
    for b in blocks:
        if b.get("type") == "text":
            parts.append(str(b.get("text", "")))
        elif b.get("type") == "resource":
            blob = (b.get("resource") or {}).get("blob")
            if blob:
                try:
                    parts.append(base64.b64decode(blob).decode("utf-8"))
                except (binascii.Error, ValueError):
                    raise Unusable("a resource block holds a blob that is not base64 text")
    return "\n".join(parts)


def parse_result(text: str) -> Page:
    """Rows and paging facts from one saved result.

    A page counts only when it carries the MCP summary (`total_rows`), as a text header or a
    JSON object. Error text, an empty file and any JSON the parser does not recognise are
    Unusable, never a result with no rows.
    """
    text = text.lstrip("\ufeff")
    summary = {}  # type: Dict[str, Any]
    other = []  # type: List[str]
    rows = []  # type: List[Dict[str, Any]]
    try:
        whole = json.loads(text)
    except ValueError:
        whole = None
    if isinstance(whole, dict):
        wrapped = next((whole[k] for k in ("result", "content", "data", "text")
                        if isinstance(whole.get(k), (str, list))), None)
        if isinstance(wrapped, str):
            return parse_result(wrapped)
        if wrapped is not None:
            if not _is_blocks(wrapped):
                raise Unusable("a wrapper holds a list that is not content blocks")
            return parse_result(_blocks_text(wrapped))
        if isinstance(whole.get("rows"), list):
            summary, rows = whole, whole["rows"]
        elif _is_summary(whole):
            summary = whole
        else:
            raise Unusable("a JSON object that is neither the result summary nor a wrapper around one")
    elif isinstance(whole, list):
        if _is_blocks(whole):
            return parse_result(_blocks_text(whole))
        rows = [r for r in whole if not _is_summary(r)]
        summary = next((r for r in whole if _is_summary(r)), {})
    elif whole is not None:
        raise Unusable("the result is a bare JSON value, not rows")
    else:
        lines = text.splitlines()
        sep = next((i for i, ln in enumerate(lines) if i > 0 and _SEPARATOR.match(ln)
                    and not ln.lstrip().startswith("{")), None)
        if sep is not None:
            rows, other = _table_rows(lines, sep)
        else:
            for n, line in enumerate(lines, 1):
                s = line.strip()
                if s.startswith("{"):
                    try:
                        obj = json.loads(s)
                    except ValueError:
                        raise Unusable("line %d is not complete JSON; the result was cut off mid-row" % n)
                    if _is_summary(obj):
                        summary.update(obj)
                    elif isinstance(obj, dict):
                        rows.append(obj)
                    else:
                        raise Unusable("line %d is JSON but not a row" % n)
                elif s:
                    other.append(s)
    if any(not isinstance(r, dict) for r in rows):
        raise Unusable("the result holds something other than rows")
    rows = [{str(k).lower(): v for k, v in r.items()} for r in rows]
    meta = _meta("\n".join(other))
    for key in ("offset", "total_rows"):
        if summary.get(key) is not None:
            meta.setdefault(key, _int(str(summary[key])))
    if "truncated" in summary and not _falsy(summary["truncated"]):
        meta["truncated"] = True
    if meta.get("total_rows") is None:
        raise Unusable("it has no total_rows summary, so it is not a Carta query result "
                       "(error text, an empty file, or a reply cut off before its header)")
    offset = meta.get("offset", 0)
    truncated = (summary.get("next_offset") is not None or "next_offset" in meta
                 or bool(meta.get("truncated")) or offset + len(rows) < meta["total_rows"])
    # The server's next_offset counts rows up to the page limit; a page cut at 200 KiB holds
    # fewer, so the page to fetch next starts at the first row not saved.
    return Page(rows, meta["total_rows"], offset, offset + len(rows) if truncated else None, truncated)


def _page_files(directory: str, n: int) -> List[str]:
    one = os.path.join(directory, "q%d.json" % n)
    parts = []
    pattern = re.compile(r"^q%d\.part(\d+)\.json$" % n)
    for name in os.listdir(directory):
        m = pattern.match(name)
        if m:
            parts.append((int(m.group(1)), os.path.join(directory, name)))
    parts.sort()
    if os.path.exists(one) and parts and parts[0][0] == 1:
        raise Unusable("both q%d.json and q%d.part1.json exist; keep one of them" % (n, n))
    return ([one] if os.path.exists(one) else []) + [p for _, p in parts]


def load_query(n: int, files: List[str]) -> List[Dict[str, Any]]:
    """All rows of Query n from its page files, in order. Raises if any page is missing."""
    if not files:
        raise Unusable("q%d: no result saved (expected q%d.json)" % (n, n))
    rows = []  # type: List[Dict[str, Any]]
    for i, path in enumerate(files):
        label = "q%d (%s)" % (n, os.path.basename(path))
        try:
            with open(path, encoding="utf-8") as fh:
                page = parse_result(fh.read())
        except OSError as exc:
            raise Unusable("%s: cannot read: %s" % (label, exc))
        except Unusable as exc:
            raise Unusable("%s: %s" % (label, exc))
        if page.offset != len(rows):
            raise Unusable("%s starts at offset %d but the rows before it end at %d; "
                           "a file is missing or left over from an earlier run (%s)"
                           % (label, page.offset, len(rows), _RESTART))
        rows.extend(page.rows)
        if page.truncated and not page.rows:
            raise Unusable("%s is cut short but holds no rows, so paging cannot make progress" % label)
        last = i == len(files) - 1
        if page.truncated and last:
            nxt = len(rows)
            raise Incomplete(
                "q%d is INCOMPLETE: %d rows saved%s. Run Query %d again with \"offset\": %d and save the "
                "result as q%d.part%d.json."
                % (n, len(rows), "" if page.total_rows is None else " of %d" % page.total_rows,
                   n, nxt, n, len(files) + 1), nxt)
        if not page.truncated and not last:
            raise Unusable("%s is already complete but more files follow it; "
                           "the later ones are left over from an earlier run (%s)"
                            % (label, _RESTART))
    return rows


def _files_for(args: argparse.Namespace, n: int) -> List[str]:
    explicit = getattr(args, "q%d" % n)
    return list(explicit) if explicit else _page_files(args.dir, n)


def _load_all(args: argparse.Namespace, wanted) -> Dict[int, List[Dict[str, Any]]]:
    loaded = {}  # type: Dict[int, List[Dict[str, Any]]]
    problems = []  # type: List[str]
    incomplete = []  # type: List[str]
    for n in wanted:
        try:
            loaded[n] = load_query(n, _files_for(args, n))
        except Incomplete as exc:
            incomplete.append(str(exc))
        except Unusable as exc:
            problems.append(str(exc))
    # Query 1 is the fund list: no rows means no data for this date. Queries 2, 3, 4 and 6 hold investor
    # data and may be empty (a firm with no investors, or no LP with NAV): an empty block is a result.
    if 1 in loaded and not loaded[1]:
        problems.append("q1 has no rows: no data found for this reporting date")
    if 3 in loaded and len(loaded[3]) > 1:
        problems.append("q3 must return at most one row, it has %d" % len(loaded[3]))
    if problems:
        raise Unusable("\n".join(problems + incomplete))
    if incomplete:
        raise Incomplete("\n".join(incomplete), None)
    return loaded


def domicile_hint(fund: Dict[str, Any]) -> bool:
    """A guess at whether the fund is organized outside the US: it reports in a currency other
    than USD, or its legal structure is one of `_NON_US_STRUCTURES`. Only a starting point for the
    user to confirm; an offshore fund that reports in USD with a US-style structure is missed. This
    reads the currency to guess a domicile, it never labels an amount."""
    code = str(fund.get("reporting_currency") or "").strip().upper()
    structure = str(fund.get("legal_structure") or "").strip().lower()
    return (bool(code) and code != "USD") or structure in _NON_US_STRUCTURES


def _outside_us_choice(spec: str, funds: List[Dict[str, Any]]) -> List[bool]:
    """Per fund, in Query 1 order: is it organized outside the US, as the user answered."""
    word = spec.strip().lower()
    if word == "suggested":
        return [domicile_hint(f) for f in funds]
    if word == "none":
        return [False] * len(funds)
    if word == "all":
        return [True] * len(funds)
    chosen = set()
    for part in spec.split(","):
        part = part.strip()
        if not part.isdigit() or not 1 <= int(part) <= len(funds):
            raise Unusable(
                "--outside-us %r: use %s, or fund numbers from 1 to %d such as 1,4,7"
                % (spec, ", ".join(_OUTSIDE_US_WORDS), len(funds)))
        chosen.add(int(part))
    return [i in chosen for i in range(1, len(funds) + 1)]


def apply_domicile(funds: List[Dict[str, Any]], outside_us: Optional[str]) -> None:
    """Set `organized_outside_us` and `domicile_source` on every fund row."""
    if outside_us is None:
        flags, source = [domicile_hint(f) for f in funds], DOMICILE_HINT
    else:
        flags, source = _outside_us_choice(outside_us, funds), DOMICILE_USER
    for fund, flag in zip(funds, flags):
        fund["organized_outside_us"] = flag
        fund["domicile_source"] = source


def list_funds(args: argparse.Namespace) -> int:
    funds = _load_all(args, (1,))[1]
    print("Funds in Query 1 order, with a suggestion for each (a guess from currency and legal structure):")
    for i, f in enumerate(funds, 1):
        print("%d. %s | %s | suggested: %s" % (
            i, f.get("fund_name") or "(no name)", f.get("reporting_currency") or "no currency set",
            "outside the US" if domicile_hint(f) else "US"))
    return 0


def write_fund_names(args: argparse.Namespace) -> int:
    funds = _load_all(args, (1,))[1]
    names = []  # type: List[str]
    for f in funds:
        name = str(f.get("fund_name") or "").strip()
        if name and name not in names:
            names.append(name)
    firm = next((str(f["firm_name"]).strip() for f in funds if str(f.get("firm_name") or "").strip()), "")
    path = os.path.abspath(os.path.join(args.dir, FUND_NAMES_FILE))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(names) + "\n")
    print(json.dumps({"firm_name": firm, "fund_names_file": path, "fund_count": len(names)}))
    return 0


_READ_SOURCES = {"sec": "sec_latest", "client": "user"}


def _load_read(path: str) -> Dict[str, Any]:
    try:
        with open(os.path.expanduser(path), encoding="utf-8") as fh:
            read = json.load(fh)
    except (OSError, ValueError) as exc:
        raise Unusable("--prior-filing-read: cannot read %s: %s" % (path, exc))
    if not isinstance(read, dict) or read.get("source") not in _READ_SOURCES:
        raise Unusable("--prior-filing-read: %s is not a result of prior_filing.py read" % path)
    if read.get("status") != prior_read.READ_OK:
        raise Unusable("--prior-filing-read: the read has status %s, so there is nothing to compare; do not pass it" % read.get("status"))
    return read


def prior_filing(args: argparse.Namespace, existing_path: str) -> Optional[Dict[str, Any]]:
    """The `prior_filing` block: from the flags and the read, else the one already in the data file, else none."""
    crd, date, source, kind = args.crd, args.prior_filing_date, args.prior_filing_source, args.prior_filing_type
    read = _load_read(args.prior_filing_read) if args.prior_filing_read else None
    if read is None and crd is None and date is None and source is None and kind is None:
        try:
            with open(existing_path, encoding="utf-8") as fh:
                kept = json.load(fh).get("prior_filing")
        except (OSError, ValueError, AttributeError):
            return None
        return kept if isinstance(kept, dict) else None
    if read is not None:
        if source is not None and source != _READ_SOURCES[read["source"]]:
            raise Unusable("--prior-filing-source %s does not match the read, which came from source %s" % (source, read["source"]))
        source = _READ_SOURCES[read["source"]]
        crd = crd if crd is not None else read.get("crd")
        date = date if date is not None else read.get("filing_date")
        kind = kind if kind is not None else read.get("filing_type")
    source = source or "none"
    if crd is not None and not _CRD.match(str(crd).strip()):
        raise Unusable("--crd must be the numeric CRD number, got %r" % crd)
    if date is not None and not _DATE.match(date):
        raise Unusable("--prior-filing-date must be YYYY-MM-DD, got %r" % date)
    if source == "none" and (date is not None or kind is not None):
        raise Unusable("--prior-filing-date and --prior-filing-type need --prior-filing-source sec_latest or user")
    block = {"source": source, "crd": str(crd).strip() if crd is not None else None, "date": date, "type": kind}  # type: Dict[str, Any]
    if read is not None:
        block["read"] = read
    return block


def _own_fund_inputs(args: argparse.Namespace, era: bool = False) -> Optional[Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]]:
    """Queries 7 and 8 as rows, or None when neither is saved. For an ERA, Query 7 alone (no LP records)."""
    if era:
        if not _files_for(args, 7):
            return None
        return _load_all(args, ERA_OWN_FUND_QUERIES)[7], []
    saved = [bool(_files_for(args, n)) for n in OWN_FUND_QUERIES]
    if not any(saved):
        return None
    if not all(saved):
        missing, present = (8, 7) if saved[0] else (7, 8)
        raise Unusable("q7 and q8 go together: save q%d, or delete q%d.json to build without the own-fund check"
                       % (missing, present))
    loaded = _load_all(args, OWN_FUND_QUERIES)
    return loaded[7], loaded[8]


def list_own_funds(args: argparse.Namespace) -> int:
    era = args.adviser_type == "era"
    funds = _load_all(args, (1,))[1]
    rows = _own_fund_inputs(args, era)
    if rows is None:
        print("Own-fund check not run: %s not saved, so %s not removed." % (
            ("Query 7 is", "assets held through other funds of yours are") if era
            else ("Queries 7 and 8 are", "assets held through other funds of yours and own-fund LP records are")))
        return 0
    print("\n".join(own_funds.summary(funds, rows[0], rows[1], era=era)))
    return 0


def build(args: argparse.Namespace) -> int:
    era = args.adviser_type == "era"
    loaded = _load_all(args, ERA_QUERIES if era else QUERIES)
    funds = loaded[1]
    if not era:  # an ERA files no Item 5.F.(3), the only user of domicile
        apply_domicile(funds, args.outside_us)
    demographics = {}  # type: Dict[str, Dict[str, Any]]
    for row in loaded[2]:
        uuid = row.get("fund_uuid")
        if not uuid:
            raise Unusable("q2 has a row without a fund_uuid")
        if uuid in demographics:
            raise Unusable("q2 has two rows for fund_uuid %s" % uuid)
        demographics[uuid] = row
    data = {
        "firm_name": args.firm_name,
        "reporting_date": args.reporting_date,
        "funds": funds,
        "investor_demographics": demographics,
    }  # type: Dict[str, Any]
    if not era:
        data["firm_aggregates"] = loaded[3][0] if loaded[3] else {}
        data["lp_nav_by_currency"] = loaded[4]
        data["lp_detail"] = loaded[6]
        extra = _own_fund_inputs(args)
        if extra is None:
            print("own-fund check not run: no q7 or q8 saved; assets held through other funds of yours and own-fund LP records are counted")
        else:
            try:
                data["own_funds"] = own_funds.apply(data, extra[0], extra[1], feeders=args.feeders,
                                                    own_fund_lps=args.own_fund_lps)
            except own_funds.BadOverride as exc:
                raise Unusable(str(exc))
    if era:
        extra = _own_fund_inputs(args, era=True)
        if extra is None:
            print("own-fund check not run: no q7 saved; assets held through other funds of yours are counted")
        else:
            data["own_funds"] = own_funds.apply_era(data, extra[0])
    data["adviser_type"] = args.adviser_type
    data["gross_method"] = args.gross_method
    schedule_d_answers.attach(data)
    out = args.out or os.path.join(args.dir, DEFAULT_NAME_FILE)
    out = os.path.abspath(os.path.expanduser(out))
    prior = prior_filing(args, out)
    if prior is not None:
        data["prior_filing"] = prior
        # The comparison is rebuilt from the read each time, so it always matches this run's figures.
        prior.pop("comparison", None)
        comparison = prior_read.compare(data)
        if comparison is not None:
            prior["comparison"] = comparison
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    print("Saved: %s" % out)
    block = data.get("own_funds")
    if block:
        print("own_funds: detected=%s funds_with_raum_excluded=%d lp_records_excluded=%d unconfirmed=%d" % (
            block["detected"], sum(1 for f in block["funds"] if f["raum_excluded"]), len(block["lp_records"]),
            len(block["unconfirmed_funds"]) + block["unconfirmed_lp_records"]))
    if era:
        print("adviser_type=era funds=%d investor_demographics=%d" % (len(funds), len(demographics)))
    else:
        print("funds=%d investor_demographics=%d lp_nav_by_currency=%d lp_detail=%d"
              % (len(funds), len(demographics), len(loaded[4]), len(loaded[6])))
    return 0


_OWN_FILE = re.compile(r"^(q\d+(\.part\d+)?\.json|%s|%s|%s)$" % (re.escape(DEFAULT_NAME_FILE), re.escape(FUND_NAMES_FILE), re.escape(PRIOR_READ_FILE)))


def clear(args: argparse.Namespace) -> int:
    os.makedirs(args.dir, exist_ok=True)
    removed = [n for n in sorted(os.listdir(args.dir)) if _OWN_FILE.match(n)]
    for name in removed:
        os.remove(os.path.join(args.dir, name))
    print("cleared %d file(s) in %s" % (len(removed), os.path.abspath(args.dir)))
    return 0


def check(args: argparse.Namespace) -> int:
    wanted = args.query or (ERA_QUERIES if args.adviser_type == "era" else QUERIES)
    loaded = _load_all(args, wanted)
    for n in wanted:
        print("q%d: complete, %d rows" % (n, len(loaded[n])))
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name, fn in (("clear", clear), ("check", check), ("funds", list_funds), ("names", write_fund_names), ("own-funds", list_own_funds), ("build", build)):
        p = sub.add_parser(name)
        p.set_defaults(fn=fn)
        p.add_argument("--dir", required=True, help="folder holding the saved query results")
        if name == "clear":
            continue
        for n in QUERIES + OWN_FUND_QUERIES:
            p.add_argument("--q%d" % n, nargs="+", metavar="FILE", help="page files of Query %d, in order" % n)
        if name in ("funds", "names"):
            continue
        p.add_argument("--adviser-type", choices=ADVISER_TYPES, default="registered",
                       help="era: an exempt reporting adviser, whose run needs only Queries 1, 2 and 7")
        if name == "own-funds":
            continue
        if name == "check":
            p.add_argument("--query", type=int, action="append", choices=QUERIES + OWN_FUND_QUERIES)
        else:
            p.add_argument("--firm-name", required=True)
            p.add_argument("--reporting-date", required=True)
            p.add_argument("--out", help="default: DIR/%s" % DEFAULT_NAME_FILE)
            p.add_argument("--crd", help="the adviser's CRD number, when known")
            p.add_argument("--prior-filing-source", choices=PRIOR_FILING_SOURCES,
                           help="where last year's Form ADV came from: sec_latest, user or none")
            p.add_argument("--prior-filing-date", help="date of last year's Form ADV filing, YYYY-MM-DD")
            p.add_argument("--prior-filing-type", choices=PRIOR_FILING_TYPES, help="cover type of that filing")
            p.add_argument("--prior-filing-read", metavar="FILE", help="the result of prior_filing.py read, to compare with Carta's figures")
            p.add_argument("--gross-method", choices=GROSS_METHODS, default=DEFAULT_GROSS_METHOD,
                           help="how the firm files Q11 gross asset value; default: %s" % DEFAULT_GROSS_METHOD)
            p.add_argument("--feeders", help="the user's answer: %s, or the numbers of funds that hold other funds of yours such as 1,4"
                           % ", ".join(own_funds.OVERRIDE_WORDS))
            p.add_argument("--own-fund-lps", help="the user's answer about LP records that are the firm's own funds: %s"
                           % ", ".join(own_funds.OVERRIDE_WORDS))
            p.add_argument("--outside-us", help="the user's answer: %s, or fund numbers such as 1,4,7" % ", ".join(_OUTSIDE_US_WORDS))
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = _parser().parse_args(argv)
    args.dir = os.path.expanduser(args.dir)
    for n in QUERIES + OWN_FUND_QUERIES:
        files = getattr(args, "q%d" % n, None)
        if files:
            setattr(args, "q%d" % n, [os.path.expanduser(f) for f in files])
    try:
        if args.command != "clear" and not os.path.isdir(args.dir):
            raise Unusable("folder not found: %s" % args.dir)
        return args.fn(args)
    except Incomplete as exc:
        print(str(exc), file=sys.stderr)
        return 3
    except Unusable as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
