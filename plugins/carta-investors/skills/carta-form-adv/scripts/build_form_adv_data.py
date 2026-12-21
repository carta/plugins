# /// script
# requires-python = ">=3.9"
# dependencies = ["pypdf"]
# ///
"""Build form_adv_data.json from the saved results of Queries 1, 2, 3, 4, 6, 7 and 8 (Queries 1, 2 and 7 for an ERA).

The agent saves each result exactly as the Carta MCP returned it (never retyped) and this
script does the rest: it parses the rows, refuses a result the server cut short, joins the
pages of a paged result, and writes the file both generators read.

    build_form_adv_data.py run-dir --firm-name NAME --reporting-date YYYY-MM-DD
    build_form_adv_data.py clear --dir DIR
    build_form_adv_data.py queries --dir DIR --reporting-date YYYY-MM-DD
    build_form_adv_data.py split-batch --dir DIR --raw FILE
    build_form_adv_data.py forget-prior --dir DIR
    build_form_adv_data.py forget-query --dir DIR --query 7|8
    build_form_adv_data.py check --dir DIR [--query N ...] [--adviser-type registered|era]
    build_form_adv_data.py domicile-names --dir DIR [--adviser-type registered|era] [--prior-read FILE]
    build_form_adv_data.py funds --dir DIR [--adviser-type registered|era] [--prior-read FILE] [--form-d-read FILE]
    build_form_adv_data.py intake --dir DIR --adviser-source SOURCE [--legal-name NAME] [--crd CRD] [--details] [--adviser-type registered|era] [--prior-read FILE] [--form-d-read FILE]
    build_form_adv_data.py gross-method --dir DIR [--prior-read FILE] [--prior-filing-source sec_latest|user|none] [--crd CRD]
    build_form_adv_data.py names --dir DIR
    build_form_adv_data.py lookups --dir DIR --firm-name NAME --reporting-date YYYY-MM-DD [--sec search|reuse|skip|name] [--sec-name NAME] [--crd CRD]
    build_form_adv_data.py own-funds --dir DIR [--adviser-type registered|era]
    build_form_adv_data.py build --dir DIR --firm-name NAME --reporting-date YYYY-MM-DD [--adviser-type registered|era] [--outside-us CHOICE] [--gross-method METHOD] [--gross-method-confirmed]
                           [--feeders CHOICE] [--own-fund-lps CHOICE]
                           [--crd CRD] [--prior-filing-source sec_latest|user|none] [--prior-filing-date YYYY-MM-DD]
                           [--prior-filing-type annual|other_than_annual|other] [--prior-filing-read FILE] [--prior-read FILE] [--form-d-read FILE]

Where each fund is organized comes from records first, in the order of `schedule_d_answers.DOMICILE_PRECEDENCE` (the
user's answer, Carta's incorporation address from the optional Query 9, the Form ADV's Schedule D Q2, the Form D filing, Carta's
domicile country from the optional Query 10 when it is outside the US, then the name, currency and structure hint); `fund_domicile.py` reads them.
The Form ADV comes from `--prior-read` (an `ok` read (last year's annual or an other-than-annual amendment) or a filing dated after the reporting date (`filing_use` `current_season`); `domicile-names`, `funds`, `intake` and `build` take it) or, in `build`, `--prior-filing-read`, and the Form D filing from `--form-d-read`. A fund whose records agree is settled and never asked about.
`domicile-names` writes the funds to look up in EDGAR to DIR/form_d_names.txt (every fund no record has settled, with or without ledger data, the ones that look offshore first, then every settled fund that has ledger data), the
file `form_d_lookup.py search --funds` reads, and prints its path and count as JSON.
`funds` prints the location evidence for corrections: what the records settled (`settled_count`, `settled_outside_us`,
`settled_sources`, `adv_filing`), the funds whose sources disagree (`conflict_count`, one line each), the funds no record
settled that look organized outside the US, numbered in Query 1 order, each with why, a count of the other funds, and a
`question:` line (`exceptions`, `count_only`, `list_all` or `none`). It reads Query 1, and Queries 2 and 9 when they are saved. It also
writes every fund, numbered the way `--outside-us` reads, to DIR/fund_numbers.txt (`<number>. <name> | id <fund_uuid>`)
and prints that path as `fund_numbers_file:`: a fund the user names is mapped to its
number from that file only, so the user is never shown a line for every fund.
`--outside-us` sets a correction or keeps the defaults: `suggested` (keep suggestions), `none`, `all`, or the fund
numbers `funds` printed (`1,4,7`). A settled fund keeps its record unless its number is
listed. It sets `organized_outside_us`, `domicile_source` and `domicile_label` on each fund, and
`domicile_value` and `domicile_from` where a record gave a state or country. `suggested`, and no answer, store the suggestion
as `hint`, which both files label "Suggestion, not confirmed"; only `none`, `all` and numbers are `user` ("You confirmed").
For an `era` the suggested locations fill Q2 only. A US suggestion supplies no state.
`--us-state` takes the user's typed state for the funds in the US with no state on record; it fills only that state and never
changes how sure the split is (a guessed fund stays `hint`; a confirmed one is credited to the user, not to the record).

`own-funds` reads Queries 7 and 8 and prints the firm's own funds that would be counted twice: what is applied from
the warehouse link without a question, what rests on a name or amount match alone, what the build takes out per currency, and
`ask: yes|no`. The build always removes them (see `own_funds.py`): the value of a fund's positions in other funds of
the firm from its regulatory AUM (its cash and unfunded commitments stay), and an LP record that is one of the firm's
own funds from the investor counts and owners (its commitment still counts toward Q14, and its NAV stays in Q16 as `own_funds.Q16_RULE` says).
`--feeders` and `--own-fund-lps` are the user's answers: `suggested`, `data-only` (keep what the warehouse link shows,
drop the findings that rest on a name or amount match), `none`, or for `--feeders` the fund numbers `funds` printed, which add those funds
as funds that hold other funds of the firm. An answer drops only the findings that rest on a name or amount match (it never confirms one),
except `none`, which takes nothing out. Without an answer those findings are applied and marked unconfirmed.
For an ERA, `own-funds` and `build` read Query 7 alone: only what the warehouse link shows is taken out of a fund's
assets (and so out of Section 2.B), no LP record is removed, and nothing is asked.

`lookups` runs `names`, `sec_adviser_lookup.py search --other-advisers` (`--sec search`; `--sec reuse`
reads the saved DIR/sec_lookup.json the user confirmed; `--sec skip` leaves the search out; `--sec name --sec-name NAME` searches
once under the exact name the user gave and takes a match as confirmed by that name), `prior_filing.py read --source sec` for the matched
adviser (a settled match, a reused one, or `--crd`), `domicile-names` and `form_d_lookup.py search`, writing the same files those commands write; only the `--sec search` run of the SEC search gets a second run, after exit 1 (the `--sec name` search never does). It
prints one JSON summary (`firm_name`, `fund_names_file`, `fund_count`, `sec_lookup_file` and the `sec`, `prior` and `form_d` blocks) and exits 0 whatever a
lookup did. While the user has yet to be asked about the SEC match (`partial`, `none` or a failed search) the Form D search is `deferred`: a filing the
answer brings settles funds first, so it runs once, after the answer.

`names` writes the firm's funds from Query 1 to DIR/fund_names.json (the file `sec_adviser_lookup.py search --funds`
reads): a JSON list of `{name, formation_date, no_value}`, with the formation date per Carta (Query 1's `formation_date` column) and
`no_value` true for a fund with no NAV and no ledger data at all (`data_checks.funds_without_data`). It prints the firm name, the file
and the fund count as JSON.

`--sec-lookup` is the file the lookup's `--out` wrote (DIR/sec_lookup.json). `intake --details` states from it how many of the
funds that existed at the filing's date are in the filing, which are not, and the funds the SEC lists under another
adviser; `build` keeps that last part as `other_adviser`, which `filing_checks.py` turns into one Verify finding.

`--crd`, `--prior-filing-source`, `--prior-filing-date` and `--prior-filing-type` record `prior_filing` in the data file.
`--prior-filing-read` names the result of `prior_filing.py read` (last year's Form ADV, from the SEC or a client PDF). It
is stored as `prior_filing.read`, fills the source, CRD, date and type the flags leave out (`sec` is `sec_latest`,
`client` is `user`), and `prior_filing.comparison` sets last year's Schedule D 7.B.(1) values beside Carta's with a
status per item. A read whose status is not `ok` is refused. `build --prior-read` names a read of an `ok` read (last year's annual or an other-than-annual amendment) or a filing dated after the reporting date (`filing_use` `current_season`): it supplies fund domicile (Schedule D Q2), the Q10 fund type and the comparison checks.
A fund the read flagged `suspect` (its values repeat another fund's) gives no Q2 record.

`--gross-method` takes how the firm files each fund's Schedule D §7.B.(1) Q11 gross asset value:
`gross_plus_uncalled` (gross assets plus uncalled commitments, the default) or `gross_only`. It is
written to the data file as `gross_method`; both files headline that value and show the other beside it.
Item 5.F.(2) regulatory AUM is gross assets plus unfunded commitments whichever is chosen.
`--gross-method-confirmed` says the user chose it (written as `gross_method_confirmed`); without it, both files add
"default method, verify" to the Q11 header whenever some fund has unfunded commitments, so the two methods differ.
`gross-method` prints JSON saying which method to start with and, when a filing for this season shows one, which it recommends (see
`gross_method_plan`); it reads the result of `prior_filing.py read` even when that read is not last year's, and
`--crd` (or a prior filing source) says the firm has filed before, so a filing that could not be read still gets the default flagged for the user to verify.

The data file also carries `actions`: the one list of what to enter, verify, check and confirm before filing, which the
guide's Actions tab shows (`actions.py` holds the rules). When Query 5 is saved its rows
are kept as `funds_not_placed`, and each is an action; without it the list has no left-out funds.

The data file also carries `schedule_d_answers`: Schedule D 7.B.(1) Q1.(b) (the private fund ID, when Carta or last year's Form ADV gives one), the Form D file number and exemption (when EDGAR's Form D gives them), Q2, Q3, Q6, Q8, Q10 (when the filing's type differs), Q14, Q15, Q23 and Q26 per fund,
each Verify (a Carta value) or Manual (with the reason), and for an ERA Section 2.B private fund assets per currency.
`schedule_d_answers.py` holds the rules and the wording. Whenever Query 7 was saved (for a registered adviser, with Query 8), the data file also keeps Query 7's rows as
`pooled_positions`, which Q8(a) reads to tell funds from operating companies.

The data file also carries `checks`: the warnings both files show (a negative fund value, a NAV of about zero, asset composition
against the ledger value, funds with no data and more) and the composition reconciliation. `data_checks.py` holds the rules and
the wording.

`queries` writes the ten queries as one batch payload to DIR/batch_queries.json and prints it; `split-batch` reads the
batch reply (`--raw`) and writes each query's `qN.json`, or refuses and writes nothing when the reply does not hold
exactly the ten results (exit 2). Exit 4: a query other than 9 or 10 failed in the batch; run it alone.

`clear` empties DIR of earlier results (`qN.json`, `qN.part*.json`, `batch_queries.json`, `batch.raw`, `fund_names.json`,
`fund_numbers.txt`, `form_adv_data.json`, `prior_read.json`, `sec_lookup.json`) and
creates it if missing; run it once before Query 1 so a file from an earlier run is never read.

Files in DIR: `qN.json` for a one-page result, then `qN.part2.json`, `qN.part3.json`, ... for
each further page. `--qN FILE [FILE ...]` names the page files directly (for example the file
the harness saved a large result to).

A saved file counts only if it carries the MCP's `total_rows` summary; error text, an empty
file or JSON in a shape this script does not know is refused, never read as zero rows. The one exception is the
MCP's own `Query returned no results.`, which is a valid result of zero rows.

Pages of the queries in `FIRM_FUND_QUERIES` are refused (exit 2) when they hold a fund Query 1 did not return: the
active firm may have been switched by another chat. The reasons and the exemptions are beside that constant.

Exit codes: 0 done, 2 unusable input, 3 a result is incomplete (the message names the query
and the `offset` of the first row not yet saved). Nothing is written unless every query is complete.
"""
import argparse
import base64
import binascii
import hashlib
import json
import os
import re
import sys
import unicodedata
from typing import Any, Dict, List, Optional, Set, Tuple

import actions
import batch_fetch
import data_checks
import filing_checks
import sec_adviser_lookup as sec
import form_d_lookup
import fund_domicile
import left_out_records
import own_funds
import prior_filing as prior_read
import saved_answers
import schedule_d_answers

QUERIES = (1, 2, 3, 4, 6)
# Queries 7 and 8 find the firm's own funds inside its own data. They go together and are read when saved.
OWN_FUND_QUERIES = (7, 8)
# Query 5 lists the funds Queries 1-4 leave out of the filing. It is read when saved, and each row becomes an action.
NOT_PLACED_QUERY = 5
# An ERA runs Query 7 alone: it takes assets held through another fund of the firm out of Section 2.B, and it
# removes no LP record, so Query 8 is not read.
ERA_OWN_FUND_QUERIES = (7,)
# An exempt reporting adviser (ERA) completes no Item 5, and Queries 3, 4 and 6 feed only Item 5.F.(3) and
# 5.D, so an ERA run saves Queries 1 and 2 alone. `adviser_type` is written to the data file either way.
ADVISER_TYPES = ("registered", "era")
ERA_QUERIES = (1, 2)
# Queries 9 and 10 each read one optional fund-country column of FUND_ADMIN.FUNDS (the incorporation country and the
# domicile country). Each is run once, on its own, and saved only when it succeeds: a warehouse without a column gives
# no file for it, and the other column is still read.
WAREHOUSE_INCORPORATION_QUERY = 9
WAREHOUSE_DOMICILE_QUERY = 10
WAREHOUSE_QUERIES = (WAREHOUSE_INCORPORATION_QUERY, WAREHOUSE_DOMICILE_QUERY)
# The plugin folder this script runs from: skills/<skill>/scripts/ sits three levels under it.
PLUGIN_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, os.pardir, os.pardir))


def skill_line(plugin_root: str = PLUGIN_ROOT) -> str:
    """Which plugin version, and which install folder, built this run, so a tester can say which copy ran.
    The folder tells an internal marketplace clone from a public plugin install; the manifest alone does not."""
    try:
        with open(os.path.join(plugin_root, ".claude-plugin", "plugin.json"), encoding="utf-8") as fh:
            manifest = json.load(fh)
        label = "%s %s" % (manifest.get("name") or "plugin", manifest.get("version") or "(no version)")
    except (OSError, ValueError):
        label = "plugin version not readable"
    home = os.path.expanduser("~")
    where = ("~" + plugin_root[len(home):]) if home != "~" and plugin_root.startswith(home + os.sep) else plugin_root
    return "skill: %s, installed at %s" % (label, where)


# Every query whose result is saved as pages in DIR.
SAVED_QUERIES = QUERIES + OWN_FUND_QUERIES + (NOT_PLACED_QUERY,) + WAREHOUSE_QUERIES
# The queries only a registered adviser reads (3, 4, 6 and 8). The batch runs them for an ERA too, so a failed or cut
# short slice of one is reported and never pages, re-runs or stops an ERA run.
REGISTERED_ONLY_QUERIES = tuple(n for n in SAVED_QUERIES
                                if n not in ERA_QUERIES + ERA_OWN_FUND_QUERIES + (NOT_PLACED_QUERY,) + WAREHOUSE_QUERIES)
# The one intake line that says no fund country was read (neither `q9.json` nor `q10.json`: both queries failed or were
# skipped). Either one saved, with rows or with no rows, prints nothing.
NO_FUND_COUNTRY_LINE = ("Carta's fund country could not be read, so each fund's state or country comes from "
                        "SEC filings, then fund names.")
# How a fund's Q11 gross asset value is figured; a data file without `gross_method` is the default.
GROSS_METHODS = (prior_read.GROSS_PLUS_UNCALLED, prior_read.GROSS_ONLY)
DEFAULT_GROSS_METHOD = GROSS_METHODS[0]
DEFAULT_NAME_FILE = "form_adv_data.json"
# The column of Query 1 that holds a fund's formation date (`vintage_date AS formation_date` in references/queries.md).
FORMATION_DATE_COLUMN = "formation_date"
FUND_NAMES_FILE = "fund_names.json"
BATCH_QUERIES_FILE = "batch_queries.json"  # written by `queries`: the batch payload and the query numbers it holds
BATCH_RAW_FILE = "batch.raw"  # where the batch reply is written when it came back inline
QUERIES_MD = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "references", "queries.md")
# A failed slice of these is expected (a warehouse without the column) and is skipped; any other failed slice is run alone.
OPTIONAL_BATCH_QUERIES = WAREHOUSE_QUERIES
MAX_ERROR_CHARS = 200
SEC_LOOKUP_FILE = "sec_lookup.json"  # where `lookups` has `sec_adviser_lookup.py search --out` write its result
FUND_NUMBERS_FILE = "fund_numbers.txt"  # every fund with the number `--outside-us` reads, written by `funds`
FORM_D_NAMES_FILE = "form_d_names.txt"  # the funds to look up in EDGAR (the unsettled ones first), for `form_d_lookup.py search`, written by `domicile-names` and `lookups`
FORM_D_READ_FILE = "form_d_read.json"  # where `lookups` has `form_d_lookup.py search` write its result
PRIOR_READ_FILE = "prior_read.json"  # where `lookups` (or SKILL.md, for a file the user shared) has `prior_filing.py read` write its result
CACHE_ROOT = "~/.cache/carta-form-adv"  # one folder per firm and reporting date: `<firm-slug>-<digest>-YYYY-MM-DD`, the form the Form PF skill's lookup reads
FALLBACK_SLUG = "firm"  # a firm name with no letter or digit in it
MAX_SLUG = 40
DIGEST_LEN = 8  # hex characters of the firm-name digest in a run folder's name
PRIOR_FILING_SOURCES = ("sec_latest", "user", "none")
# Where the adviser type came from, for the optional intake details: all the firm's fund names matched an SEC filing; the user
# confirmed an SEC filing (a partial match, or the status of the CRD they gave); the user said it; the user was not sure
# which they are and no CRD settled it.
ADVISER_SOURCES = ("sec_full", "sec_confirmed", "you", "unsure")
# Intake keys for the agent. Only _agent_line formats these fields.
AGENT_ONLY_LINES = ("adviser_type", "Fund count", "question", "ask", "build_flags")
PRIOR_QUESTION = "Can you share last year's Form ADV, or should I build without it?"
ADVISER_LABELS = {"registered": "a registered investment adviser", "era": "an exempt reporting adviser (ERA)"}
PRIOR_FILING_TYPES = ("annual", "other_than_annual", "other")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_CRD = re.compile(r"^\d{1,9}$")
# The skill's Error Handling keys on "run clear" in this instruction.
_RESTART = "run clear, then run every query again from Query 1"
# The `--outside-us` words, and how a fund's domicile entered the data file.
# `suggested` accepts the split `funds` showed; the user's own answer (`none`, `all`, fund numbers) is a confirmation.
_OUTSIDE_US_WORDS = ("suggested", "none", "all")
# The hints below are the last source of a fund's domicile (`schedule_d_answers.DOMICILE_PRECEDENCE` holds the order).
# Words in a fund's name that say it is probably organized outside the US. Matched as whole words after
# `_name_words` folds case, accents and full stops, so "S.a r.l." reads "sa rl" and "S.a.r.l." and "SARL" read "sarl".
# Each entry is (what the folded name holds, how the reason words it).
OFFSHORE_NAME_MARKERS = (("cayman", "Cayman"), ("offshore", "Offshore"), ("ltd", "Ltd"), ("bvi", "BVI"),
                         ("british virgin", "British Virgin"), ("scsp", "SCSp"), ("scs", "SCS"), ("sicav", "SICAV"),
                         ("sarl", "S.a r.l."), ("sa rl", "S.a r.l."))
# A name with one of these words is a US company and is never flagged by any hint.
US_NAME_SUFFIXES = ("inc", "incorporated", "corp", "corporation")
# Legal structures that exist only outside the US (Carta's legal_structure also takes lp, llc, corporation and the like;
# a US corporation uses the same value, so it is not listed).
_NON_US_STRUCTURES = frozenset({"ltd", "sarl", "sa", "scsp", "scs", "sca"})
# Most of a fund's LP NAV from investors outside the US is shown beside the fund. Investor country is not fund
# country, so it never flags a fund by itself.
MAJORITY_NON_US_LP_NAV = 50.0
# Up to this many funds with nothing flagged are listed in full; above it only the count is shown.
LIST_ALL_FUNDS_UP_TO = 8
# The domicile sources are the ones schedule_d_answers.py labels ("You confirmed", "Suggestion, not confirmed", ...).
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
# What the MCP says for a query that returns no rows. It carries no summary, and it is a valid zero-row result.
EMPTY_RESULT_TEXT = "query returned no results."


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
    if text.strip().lower() == EMPTY_RESULT_TEXT:
        return Page([], 0, 0, None, False)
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


def _page_names(directory: str, n: int) -> List[Tuple[Optional[int], str]]:
    """Every page of query `n` in `directory` as (part, file name): `qN.json` has part None, `qN.partK.json` part K."""
    pattern = re.compile(r"^q%d(?:\.part(\d+))?\.json$" % n)
    pages = []  # type: List[Tuple[Optional[int], str]]
    for name in os.listdir(directory):
        match = pattern.match(name)
        if match:
            pages.append((int(match.group(1)) if match.group(1) else None, name))
    return pages


def _page_files(directory: str, n: int) -> List[str]:
    pages = _page_names(directory, n)
    parts = sorted((part, name) for part, name in pages if part is not None)
    whole = [name for part, name in pages if part is None]
    if whole and parts and parts[0][0] == 1:
        raise Unusable("both q%d.json and q%d.part1.json exist; keep one of them" % (n, n))
    return [os.path.join(directory, name) for name in whole + [name for _, name in parts]]


# Queries whose rows carry a `fund_uuid` and select funds by Query 1's own test (Fund/SPV, not onboarding, formed on
# or before the reporting date). Not checked: Query 5, which lists exactly the funds Query 1 omits; Query 7's
# `invested_fund_uuid`, a link target and not one of its funds; Queries 3, 4 and 6, whose rows carry no fund id; and any
# row with a blank `fund_uuid` (an aggregate row).
FIRM_FUND_QUERIES = (2, 7, 8, 9, 10)
# The one message for a page that holds another firm's funds. %s is the page, %d the rows.
OTHER_FIRM_MESSAGE = ("%s holds %d row(s) for funds that are not among Query 1's funds, so another chat may have "
                      "switched the active firm: confirm the firm with list_contexts, set it back, then run the whole "
                      "batch again (never edit the saved pages)")


def _fund_id(value: Any) -> str:
    """A fund id as the build keeps it: trimmed and lower case; blank when it is not text."""
    return value.strip().lower() if isinstance(value, str) else ""


def _row_fund_id(row: Any) -> str:
    return _fund_id(row.get("fund_uuid")) if isinstance(row, dict) else ""


def foreign_fund_rows(rows: List[Dict[str, Any]], firm_funds: Set[str]) -> int:
    """How many rows carry a fund id that is not one of Query 1's funds. A blank id (an aggregate row) never counts."""
    return sum(1 for row in rows if _row_fund_id(row) and _row_fund_id(row) not in firm_funds)


def load_query(n: int, files: List[str], firm_funds: Optional[Set[str]] = None) -> List[Dict[str, Any]]:
    """All rows of Query n from its page files, in order. Raises if any page is missing, or when `firm_funds`
    (Query 1's fund ids) is given and a page of Query n holds rows for other funds."""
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
        foreign = foreign_fund_rows(page.rows, firm_funds) if firm_funds is not None else 0
        if foreign:
            raise Unusable(OTHER_FIRM_MESSAGE % (label, foreign))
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


# Fund ids in the saved rows. Both generators lowercase every key of the data file, so an id kept in upper case
# would stop matching the id-keyed maps (investor_demographics, q14_by_fund); the build writes them in lower case.
FUND_ID_KEYS = ("fund_uuid", "invested_fund_uuid")


def _lowercase_fund_ids(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [{k: (_fund_id(v) if k in FUND_ID_KEYS and isinstance(v, str) else v) for k, v in row.items()}
            if isinstance(row, dict) else row for row in rows]


def _firm_funds(args: argparse.Namespace, loaded: Dict[int, List[Dict[str, Any]]]) -> Optional[Set[str]]:
    """Query 1's fund ids, from this load or from its saved pages; None when Query 1 is not saved or not usable
    (the commands that need it say so themselves)."""
    try:
        rows = loaded[1] if 1 in loaded else load_query(1, _files_for(args, 1))
    except (Unusable, Incomplete):
        return None
    return {_row_fund_id(row) for row in rows if _row_fund_id(row)}


def _load_all(args: argparse.Namespace, wanted) -> Dict[int, List[Dict[str, Any]]]:
    loaded = {}  # type: Dict[int, List[Dict[str, Any]]]
    problems = []  # type: List[str]
    incomplete = []  # type: List[str]
    for n in wanted:
        try:
            firm_funds = _firm_funds(args, loaded) if n in FIRM_FUND_QUERIES else None
            loaded[n] = _lowercase_fund_ids(load_query(n, _files_for(args, n), firm_funds))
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


def _name_words(name: Any) -> str:
    """The name as ` word word ` in lower case, accents and full stops folded, so a marker matches whole words."""
    text = str(name or "").lower().replace("\u00e0", "a").replace(".", "")
    return " %s " % re.sub(r"[^a-z0-9]+", " ", text).strip()


def domicile_reasons(fund: Dict[str, Any]) -> List[str]:
    """Why the fund is probably organized outside the US, in plain words; empty when nothing says so.

    The one place a guess about domicile is made. A name with a US company suffix (Inc, Corp) is never flagged.
    Otherwise the reasons are: a marker in the name, a reporting currency other than USD, and a legal structure that
    exists only outside the US. A feeder, blocker or master is domiciled where its own records say, so that role is
    never a reason. It reads the currency to guess a domicile, it never labels an amount. Only a starting point for
    the user."""
    words = _name_words(fund.get("fund_name"))
    if any(" %s " % w in words for w in US_NAME_SUFFIXES):
        return []
    reasons = ["its name says %s" % shown for marker, shown in OFFSHORE_NAME_MARKERS if " %s " % marker in words][:1]
    code = str(fund.get("reporting_currency") or "").strip().upper()
    if code and code != "USD":
        reasons.append("it reports in %s" % code)
    structure = str(fund.get("legal_structure") or "").strip().lower()
    if structure in _NON_US_STRUCTURES:
        reasons.append("its legal structure is %s" % structure)
    return reasons


def domicile_hint(fund: Dict[str, Any]) -> bool:
    return bool(domicile_reasons(fund))


def _user_choice(spec: str, count: int) -> List[bool]:
    """Per fund, in Query 1 order: is it outside the US, as the user answered `none`, `all` or fund numbers."""
    word = spec.strip().lower()
    if word == "none":
        return [False] * count
    if word == "all":
        return [True] * count
    chosen = set()
    for part in spec.split(","):
        part = part.strip()
        if not part.isdigit() or not 1 <= int(part) <= count:
            raise Unusable(
                "--outside-us %r: use %s, or fund numbers from 1 to %d such as 1,4,7"
                % (spec, ", ".join(_OUTSIDE_US_WORDS), count))
        chosen.add(int(part))
    return [i in chosen for i in range(1, count + 1)]


def domicile_plan(funds: List[Dict[str, Any]], prior: Optional[Dict[str, Any]] = None,
                  form_d: Optional[Dict[str, Any]] = None,
                  warehouse: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
    """Per fund, in Query 1 order, what every source says and the state it leaves the fund in (`fund_domicile.decide`).
    `prior` is the `prior_filing.py read` result (used when its status is ok), `form_d` the `form_d_lookup.py search`
    result, `warehouse` the rows of Queries 9 and 10. With none of them every fund is `hint` or `unmatched`."""
    reasons = [domicile_reasons(f) for f in funds]
    return [fund_domicile.decide(r) for r in fund_domicile.collect(funds, reasons, prior, form_d, warehouse)]


def apply_fund_types(funds: List[Dict[str, Any]], read: Optional[Dict[str, Any]]) -> None:
    """Set `fund_type_filing` and `fund_type_filing_from` on each fund whose own fund in the Form ADV read gives a Q10 type;
    `schedule_d_answers` turns one that differs from Carta's type into the fund's Q10 row."""
    for fund, found in zip(funds, fund_domicile.adv_fund_types(funds, read)):
        if found:
            fund.update(fund_type_filing=found["type"], fund_type_filing_from=found["from"])


def apply_fund_ids(funds: List[Dict[str, Any]], read: Optional[Dict[str, Any]]) -> None:
    """Set `fund_id_suggestion` on each fund whose own fund in the Form ADV read gives a private fund ID;
    `schedule_d_answers` turns it into the fund's Q1.(b) row."""
    for fund, found in zip(funds, fund_domicile.adv_fund_ids(funds, read)):
        if found:
            fund["fund_id_suggestion"] = found


def apply_form_d_facts(funds: List[Dict[str, Any]], form_d: Optional[Dict[str, Any]]) -> None:
    """Set `form_d_suggestion` on each fund whose own Form D entity gives a clear file number or exemption
    (`fund_domicile.formd_facts`); `schedule_d_answers` turns it into the fund's Form D rows."""
    for fund, found in zip(funds, fund_domicile.formd_facts(funds, form_d)):
        if found:
            fund["form_d_suggestion"] = found


def _hint_fields(decision: Dict[str, Any]) -> Dict[str, Any]:
    """A fund nobody settled, as the suggestion: the hint's own answer, or for a conflict the first record's, never
    confirmed. A conflict whose records name no place the skill knows suggests outside the US. A conflict made only of
    look-alike records (another entity's answer) suggests what the name, currency and structure hint says."""
    status, winner = decision["status"], decision["winner"]
    if status == fund_domicile.CONFLICT:
        if not fund_domicile.has_own_record(decision):
            outside = any(r["source"] == fund_domicile.SOURCE_HINT for r in decision["records"])
        else:
            outside = True if winner is None or winner["in_us"] is None else not winner["in_us"]
        return {"organized_outside_us": outside, "domicile_source": DOMICILE_HINT,
                "domicile_value": winner["value"] if winner else None, "domicile_from": fund_domicile.conflict_text(decision)}
    return {"organized_outside_us": status == fund_domicile.HINT_ONLY, "domicile_source": DOMICILE_HINT}


def apply_domicile(funds: List[Dict[str, Any]], outside_us: Optional[str], plan: List[Dict[str, Any]],
                   era: bool = False) -> None:
    """Set `organized_outside_us`, `domicile_source`, its `domicile_label` and, where a record gave one, `domicile_value`
    and `domicile_from`.

    A fund the sources settled takes its answer without being asked. The user's answer (`none`, `all` or fund numbers)
    is "You confirmed" for funds covered by the correction. A number also overrides a settled fund.
    Accepting the suggestion (`suggested`, or no answer) stores the other funds as hints, never as a confirmation.
    For an exempt reporting adviser only Q2 reads these fields. Explicit answers for flagged funds must not
    turn an unflagged US default into a user confirmation."""
    word = None if outside_us is None else outside_us.strip().lower()
    if era and word == "suggested":
        raise Unusable("--outside-us suggested is for a registered adviser; an exempt reporting adviser answers "
                       "all, none or the fund numbers")
    answered = word not in (None, "suggested")
    chosen = _user_choice(outside_us, len(funds)) if answered else []
    numbered = answered and word not in ("none", "all")
    for i, (fund, decision) in enumerate(zip(funds, plan)):
        status = decision["status"]
        fields = fund_domicile.fund_fields(decision)
        covered = status in (fund_domicile.CONFLICT, fund_domicile.HINT_ONLY) or (status == fund_domicile.UNMATCHED and not era)
        if numbered and chosen[i]:
            fields, covered = None, True  # the user listed this fund as outside the US: their own answer wins
        if fields is None and covered and answered:
            fields = {"organized_outside_us": chosen[i], "domicile_source": DOMICILE_USER}
        elif fields is None:
            fields = _hint_fields(decision)
        if fields is not None:
            fund.update(fields, domicile_label=schedule_d_answers.SOURCE_LABELS[fields["domicile_source"]])


US_STATE_FROM = "your state for the funds in the US with no state on record"


def apply_us_state(funds: List[Dict[str, Any]], state: Optional[str]) -> int:
    """Fill the state of every fund in the US that no record gave one: a fund taken as in the US (a guess, a record or the
    user's own answer) with no `domicile_value`, or one a record settled only as "United States". A state a record named
    stays. How sure the US/offshore split is never changes: a guessed fund keeps `hint` and stays a suggestion in Q2, the
    Actions and both files. A fund whose US status a record or the user confirmed takes `user` as its source, because the
    state comes from the user and no record named it (a record's label would credit Carta or a filing with a state it
    never gave); `user` is a confirmed source, so the suggested-domicile count does not change. Returns how many funds it
    set."""
    if state is None:
        return 0
    named = fund_domicile.normalize_state(state)
    if not named:
        raise Unusable("--us-state: %r is not a US state, district or territory" % state)
    count = 0
    for fund in funds:
        value = str(fund.get("domicile_value") or "").strip()
        if fund.get("organized_outside_us") is False and value in ("", fund_domicile.UNITED_STATES):
            fund.update(domicile_value=named, domicile_from=US_STATE_FROM)
            if schedule_d_answers.domicile_confirmed(fund.get("domicile_source")):
                fund.update(domicile_source=DOMICILE_USER, domicile_label=schedule_d_answers.SOURCE_LABELS[DOMICILE_USER])
            count += 1
    return count


def _non_us_nav_pct(demographics: Dict[str, Dict[str, Any]], uuid: Any) -> Optional[float]:
    value = (demographics.get(uuid) or {}).get("pct_non_us_lp_nav")
    return prior_read.to_number(value) if isinstance(value, (int, float)) else None


def _read_json(path: str, flag: str) -> Dict[str, Any]:
    """A result file another script wrote, whatever its status (its readers decide whether it is usable)."""
    try:
        with open(os.path.expanduser(path), encoding="utf-8") as fh:
            value = json.load(fh)
    except (OSError, ValueError) as exc:
        raise Unusable("%s: cannot read %s: %s" % (flag, path, exc))
    if not isinstance(value, dict):
        raise Unusable("%s: %s is not a result file" % (flag, path))
    return value


def _warehouse_rows(args: argparse.Namespace) -> Optional[List[Dict[str, Any]]]:
    """The rows of the saved country queries (9 and 10), or None when neither is saved (the warehouse had no such
    column, or they were not run). `fund_domicile.warehouse_evidence` joins the two by fund."""
    saved = tuple(n for n in WAREHOUSE_QUERIES if _files_for(args, n))
    if not saved:
        return None
    loaded = _load_all(args, saved)
    return [row for n in saved for row in loaded[n]]


def _domicile_inputs(args: argparse.Namespace, funds: List[Dict[str, Any]], prior: Optional[Dict[str, Any]],
                     form_d: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The plan `list_funds`, `domicile-names` and `build` all use: hints and every record read."""
    return domicile_plan(funds, prior, form_d, _warehouse_rows(args))


def _plan_inputs(args: argparse.Namespace) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """(Query 1 funds, domicile plan) for the commands that read `--prior-read` and `--form-d-read` files."""
    funds = _load_all(args, (1,))[1]
    prior = _read_json(args.prior_read, "--prior-read") if getattr(args, "prior_read", None) else None
    form_d = _read_json(args.form_d_read, "--form-d-read") if getattr(args, "form_d_read", None) else None
    return funds, _domicile_inputs(args, funds, prior, form_d)


class _Domicile:
    """Where each fund is organized, grouped by evidence: `conflicts` and `flagged` (one
    `(fund index, text)` per fund; the text is "number. name | currency | why"), the `unmatched` fund indexes, and
    the `labels` ("<number>. <name>") the numbered lists use. `list_funds` and `intake` both read it, so the detailed evidence matches the build."""

    def __init__(self, args: argparse.Namespace):
        self.era = args.adviser_type == "era"
        self.funds, self.plan = _plan_inputs(args)
        self.country_unread = not any(_files_for(args, n) for n in WAREHOUSE_QUERIES)
        demographics = {}  # type: Dict[str, Dict[str, Any]]
        if _files_for(args, 2):
            demographics = {r.get("fund_uuid"): r for r in _load_all(args, (2,))[2]}
        self.labels = ["%d. %s" % (i, f.get("fund_name") or "(no name)") for i, f in enumerate(self.funds, 1)]
        self.conflicts = []  # type: List[Tuple[int, str]]
        self.flagged = []  # type: List[Tuple[int, str]]
        self.unmatched = []  # type: List[int]
        self.settled_lines = []  # type: List[Tuple[int, str]]
        for i, (f, d) in enumerate(zip(self.funds, self.plan)):
            currency = f.get("reporting_currency") or prior_read.NO_CURRENCY_LABEL.lower()
            if d["status"] == fund_domicile.CONFLICT:
                self.conflicts.append((i, "%s | %s | %s" % (self.labels[i], currency, fund_domicile.conflict_text(d))))
            elif d["status"] == fund_domicile.HINT_ONLY:
                pct = _non_us_nav_pct(demographics, f.get("fund_uuid"))
                note = d["winner"]["from"]
                if pct is not None and pct > MAJORITY_NON_US_LP_NAV:
                    note += "; most LP NAV is from investors outside the US (%.0f%%), which alone does not make a fund offshore" % pct
                self.flagged.append((i, "%s | %s | %s" % (self.labels[i], currency, note)))
            elif d["status"] == fund_domicile.UNMATCHED:
                self.unmatched.append(i)
            elif d["status"] == fund_domicile.SETTLED:
                self.settled_lines.append((i, "%s | %s | %s" % (self.labels[i], currency, fund_domicile.says(d["winner"]))))
        self.settled = [d for d in self.plan if d["status"] == fund_domicile.SETTLED]

    @property
    def lists_every_settled(self) -> bool:
        """True when every settled fund is shown by name; above LIST_ALL_FUNDS_UP_TO only those outside the US are."""
        return len(self.settled_lines) <= LIST_ALL_FUNDS_UP_TO

    def settled_to_show(self) -> List[str]:
        """The settled funds shown by name, so the user can catch a wrong one: see `lists_every_settled`."""
        return [text for i, text in self.settled_lines if self.lists_every_settled or not self.plan[i]["winner"]["in_us"]]

    @property
    def question(self) -> str:
        """`none`, `exceptions`, `count_only` or `list_all`: which rows the correction list shows."""
        if self.conflicts or self.flagged:
            return "exceptions"
        if self.era or not self.unmatched:
            return "none"
        return "count_only" if len(self.unmatched) > LIST_ALL_FUNDS_UP_TO else "list_all"

    @property
    def settled_outside_us(self) -> int:
        return sum(1 for d in self.settled if not d["winner"]["in_us"])

    @property
    def adv_filing(self) -> Optional[str]:
        return next((d["winner"]["from"] for d in self.settled if d["winner"]["source"] == schedule_d_answers.SOURCE_ADV), None)


def list_funds(args: argparse.Namespace) -> int:
    """Location evidence for corrections: the funds whose sources disagree, the funds likely organized outside the US
    that no record settled (numbered as `--outside-us` reads them) and a count of the rest. Reads Query 1, and Queries 2 and 9,
    `--prior-read` and `--form-d-read` when given. Settled locations are counted separately."""
    dom = _Domicile(args)
    labels, unmatched = dom.labels, dom.unmatched
    path = _write_fund_numbers(args, dom)
    print("fund_count: %d" % len(dom.funds))
    print("fund_numbers_file: %s" % path)
    if dom.settled:
        print("settled_count: %d" % len(dom.settled))
        print("settled_outside_us: %d" % dom.settled_outside_us)
        print("settled_sources: %s" % fund_domicile.source_counts_text(dom.plan))
        if dom.adv_filing:
            print("adv_filing: %s; its answers are from then, and a fund formed since is not in it" % dom.adv_filing)
    if dom.conflicts:
        print("conflict_count: %d" % len(dom.conflicts))
        print("Sources disagree (number, name, currency, what each says):")
        print("\n".join(text for _, text in dom.conflicts))
    print("flagged_count: %d" % len(dom.flagged))
    if dom.flagged:
        print("Likely organized outside the US (number, name, currency, why):")
        print("\n".join(text for _, text in dom.flagged))
    question = dom.question
    if question == "exceptions" or question == "count_only":
        print("other_funds_assumed_us: %d" % len(unmatched))
    elif question == "list_all":
        print("Funds (number, name, currency); none looks organized outside the US:")
        for i in unmatched:
            print("%s | %s" % (labels[i], dom.funds[i].get("reporting_currency") or prior_read.NO_CURRENCY_LABEL.lower()))
    print("question: %s" % question)
    return 0


def _write_fund_numbers(args: argparse.Namespace, dom: "_Domicile") -> str:
    """Every fund with the number `--outside-us` reads, one line each; returns the file's path."""
    path = os.path.abspath(os.path.join(args.dir, FUND_NUMBERS_FILE))
    with open(path, "w", encoding="utf-8") as fh:
        for i, f in enumerate(dom.funds, 1):
            fh.write("%s | id %s\n" % (dom.labels[i - 1], f.get("fund_uuid") or "none"))
    return path


def _write_form_d_names(args: argparse.Namespace) -> Dict[str, Any]:
    """Write the fund names to look up in EDGAR to DIR/form_d_names.txt, the file `form_d_lookup.py search --funds` reads;
    return its path and count. Every fund no record has settled is sent, with or without ledger data, the ones that look offshore
    first, so the request cap and the time budget reach them first; every settled fund that has ledger data follows, because
    its Form D file number and exemption are filled from the same search (a settled fund with no ledger data is not sent)."""
    funds, plan = _plan_inputs(args)
    unsettled = sorted((d["status"] != fund_domicile.HINT_ONLY, i) for i, d in enumerate(plan) if fund_domicile.needs_form_d(d))
    rest = [i for i, f in enumerate(funds)
            if any(f.get(k) not in (None, "") for k in data_checks.LEDGER_KEYS) and not fund_domicile.needs_form_d(plan[i])]
    names = []  # type: List[str]
    for i in [i for _, i in unsettled] + rest:
        name = str(funds[i].get("fund_name") or "").strip()
        if name and name not in names:
            names.append(name)
    path = os.path.abspath(os.path.join(args.dir, FORM_D_NAMES_FILE))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(names) + ("\n" if names else ""))
    return {"form_d_names_file": path, "count": len(names)}


def domicile_names(args: argparse.Namespace) -> int:
    print(json.dumps(_write_form_d_names(args)))
    return 0


# What `lookups --sec` does with the SEC adviser search: run it under the Carta firm name (`search`), run it once under the
# exact name the user gave (`name`), reuse the result file an earlier `lookups` wrote (`reuse`: the user confirmed that match),
# or leave it out (`skip`: the user already said the adviser type, or rejected the match).
SEC_MODES = ("search", "reuse", "skip", "name")
_SEC_REGISTERED = ("registered", "era")


def _sec_summary(result: Dict[str, Any]) -> Dict[str, Any]:
    """The SEC lookup's result as the fields SKILL.md reads. `match` is `confirmed` (settled, no question), `partial`
    (an SEC-registered adviser or ERA whose filing holds too few of the firm's funds: the user is asked), or `none`
    (nothing confirmed, or a state-only or unknown adviser)."""
    out = {"match": "none", "unconfirmed_candidates": [c.get("name") for c in result.get("unconfirmed_candidates") or []][:3]}  # type: Dict[str, Any]
    if not result.get("confirmed"):
        return out
    status = result.get("status")
    if status not in _SEC_REGISTERED:
        out["sec_status"] = status  # a state-only or unknown adviser: the skill says so and sets nothing from it
        return out
    out.update(sec_status=status, crd=result.get("crd"), legal_name=result.get("legal_name"), adviser_type=status,
               latest_filing_date=result.get("latest_filing_date"), latest_filing_type=result.get("latest_filing_type"),
               filing_use=result.get("filing_use"), matched_carta_funds=(result.get("evidence") or {}).get("matched_carta_funds"),
               funds_at_filing=result.get("funds_at_filing"), other_advisers=result.get("other_advisers") or [])
    out["match"] = "confirmed" if result.get("settled_without_asking") else "partial"
    return out


def _lookup_exit(code: int, message: str) -> Dict[str, Any]:
    """How a lookup failed: its exit code and failure line, and whether the line carries the `[sec-unreachable]` marker."""
    return {"exit": code, "message": message.strip(), "unreachable": sec.UNREACHABLE_MARKER in message}


def lookups(args: argparse.Namespace) -> int:
    """The fund names, the SEC adviser search, the read of the matched filing, the list of funds to look up (the
    funds no record settled, then the settled funds with ledger data) and their Form D search, in one command. Each step is one attempt through the same `run` its own script uses, so every cap,
    exit code and file is that script's; only the `--sec search` run of the SEC search gets one more run, after exit 1 and never after
    2 or 3 (the `--sec name` search is never run twice).
    It prints one JSON summary and exits 0 whatever a lookup did: a failed lookup is a field of the summary.

    Without an accepted SEC match the chain stops before the Form D search when the user has yet to be asked
    (`partial`, `none`, or a failed search): the answer may bring a filing the funds are settled from, and Form D runs once.
    `--sec reuse` (the user said yes to a partial match), `--sec name` (the user named the firm the SEC lists it under) and
    `--sec skip` (any other answer, or the adviser type known up front) run the rest."""
    names = _write_fund_names(args)
    firm_name = names["firm_name"] or args.firm_name
    sec_path = os.path.join(args.dir, SEC_LOOKUP_FILE)
    prior_path = os.path.join(args.dir, PRIOR_READ_FILE)
    form_d_path = os.path.join(args.dir, FORM_D_READ_FILE)
    summary = {"firm_name": firm_name, "fund_names_file": names["fund_names_file"],
               "fund_count": names["fund_count"]}  # type: Dict[str, Any]
    match = None  # type: Optional[Dict[str, Any]]
    if args.sec in ("search", "name"):
        if args.sec == "name" and not (args.sec_name or "").strip():
            raise Unusable("--sec name needs --sec-name, the exact name the user gave")
        searched = firm_name if args.sec == "search" else args.sec_name.strip()
        search_argv = ["search", "--name", searched, "--funds", names["fund_names_file"],
                       "--reporting-date", args.reporting_date, "--out", sec_path, "--other-advisers"]
        code, result, message = sec.run(search_argv)
        # Only `search` retries: exit 1 (unreachable, a timeout) gets one more run; 2 (unusable input) and 3 (refused) never do.
        retried = args.sec == "search" and code == 1
        if retried:
            code, result, message = sec.run(search_argv)
        summary["sec"] = _sec_summary(result) if result is not None else dict(_lookup_exit(code, message), match="failed")
        if args.sec == "search":
            summary["sec"]["retried"] = retried  # a field of every block a `search` run produced
        match = summary["sec"]
    elif args.sec == "reuse":
        result = _read_json(sec_path, SEC_LOOKUP_FILE)
        summary["sec"] = dict(_sec_summary(result), reused=True)
        match = summary["sec"]
        if match["match"] == "none":
            raise Unusable("--sec reuse: %s holds no SEC-registered or exempt reporting adviser match" % SEC_LOOKUP_FILE)
    else:
        summary["sec"] = {"match": "skipped"}
    summary["sec_lookup_file"] = sec_path if os.path.exists(sec_path) and args.sec != "skip" else None
    # The matched filing is read when the match is accepted: settled, confirmed by the user (`reuse`), found under the name the
    # user gave (`name`), or for a CRD the user gave.
    accepted = bool(match) and (match["match"] == "confirmed"
                                or (args.sec in ("reuse", "name") and match["match"] in ("confirmed", "partial")))
    crd = args.crd or (match["crd"] if accepted else None)
    # A read of a Form ADV the user shared (`source` client) that read `ok` is never replaced by the SEC's latest filing; a
    # shared file that did not read ok is replaced only when the SEC's read succeeds (`prior_filing.run` writes --out only then),
    # so a failed SEC read leaves the shared read in the folder for the domicile names and the later steps.
    existing = _read_json(prior_path, PRIOR_READ_FILE) if os.path.exists(prior_path) else None
    if crd and not (existing and existing.get("source") == "client" and existing.get("status") == prior_read.READ_OK):
        if existing is not None and existing.get("source") != "client":
            os.remove(prior_path)
        code, result, message = prior_read.run(["read", "--source", "sec", "--crd", crd, "--reporting-date", args.reporting_date,
                                                "--out", prior_path])
        summary["prior"] = (dict(status=result["status"], exit=0, source="sec", filing_use=result.get("filing_use"), file=prior_path)
                            if result is not None else dict(_lookup_exit(code, message), status="failed"))
    elif existing is not None:
        summary["prior"] = {"status": existing.get("status"), "source": "existing", "filing_use": existing.get("filing_use"),
                            "file": prior_path}
    else:
        summary["prior"] = {"status": "none"}
    asked_first = args.sec == "search" and not accepted and not args.crd
    if asked_first:
        summary["form_d"] = {"status": "deferred", "read_written": False}
        print(json.dumps(summary))
        return 0
    args.prior_read = prior_path if os.path.exists(prior_path) else None
    names_out = _write_form_d_names(args)
    if os.path.exists(form_d_path):
        os.remove(form_d_path)
    form_d = {"form_d_names_file": names_out["form_d_names_file"], "count": names_out["count"],
              "read_written": False}  # type: Dict[str, Any]
    if names_out["count"] == 0:
        form_d["status"] = "no_funds"
    else:
        code, result, message = form_d_lookup.run(["search", "--funds", names_out["form_d_names_file"], "--out", form_d_path])
        form_d.update(dict(_lookup_exit(code, message), status="failed") if result is None else {"status": "done", "exit": 0})
        form_d["read_written"] = result is not None
        if result is not None:
            form_d["file"] = form_d_path
    summary["form_d"] = form_d
    print(json.dumps(summary))
    return 0


def _carta_firm_name(funds: List[Dict[str, Any]]) -> str:
    """The firm's name as Carta has it: the first non-empty `firm_name` in Query 1's rows."""
    return next((str(f["firm_name"]).strip() for f in funds if str(f.get("firm_name") or "").strip()), "")


def _write_fund_names(args: argparse.Namespace) -> Dict[str, Any]:
    """Write the firm's funds from Query 1 to DIR/fund_names.json (the file `sec_adviser_lookup.py search --funds`
    reads); return the firm's name, that path and the fund count."""
    funds = _load_all(args, (1,))[1]
    empty = {f.get("fund_uuid") for f in data_checks.funds_without_data(funds)}
    records = sec.fund_records([{"name": f.get("fund_name"), "formation_date": f.get(FORMATION_DATE_COLUMN),
                                 "no_value": f.get("fund_uuid") in empty} for f in funds])
    firm = _carta_firm_name(funds)
    path = os.path.abspath(os.path.join(args.dir, FUND_NAMES_FILE))
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(records, fh, indent=1)
    return {"firm_name": firm, "fund_names_file": path, "fund_count": len(records)}


def write_fund_names(args: argparse.Namespace) -> int:
    print(json.dumps(_write_fund_names(args)))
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


def _filing_read(args: argparse.Namespace, prior: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """The Form ADV read the build takes from a filing. Three things use it: domicile (Schedule D Q2), the Q10 fund type
    (`apply_fund_types`) and `filing_checks.py` (the no-data annotation, the other-adviser finding and, for the Annual Amendment of the run's period, the Filing comparison tab), so a change to which read this returns changes all three:
    `--prior-read` when it holds funds (`prior_read.read_funds`: an `ok` read or a filing dated after the reporting date), else the
    `--prior-filing-read` kept in `prior`."""
    read = _read_json(args.prior_read, "--prior-read") if args.prior_read else None
    return read if prior_read.read_funds(read) else (prior or {}).get("read")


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


def _pooled_positions(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Query 7's rows kept in the data file for the Q8(a) check: whose pooled position it is, the issuer, the
    value, and whether the warehouse links it to another fund of the firm."""
    return [{"fund_uuid": r.get("fund_uuid"), "issuer_name": r.get("issuer_name"),
             "position_value": r.get("position_value"), "fund_link": bool(r.get("invested_fund_uuid"))} for r in rows]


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


def gross_method_plan(funds: List[Dict[str, Any]], read: Optional[Dict[str, Any]], has_prior_filing: bool) -> Dict[str, Any]:
    """Which Q11 method to start with, and whether the user must be told it is an assumption (`ask`).

    `ask` is false when no fund has unfunded commitments above zero (both methods give the same figure: gross assets
    only, said in the chat), and when the firm has no Form ADV before this one (`has_prior_filing` is false: no CRD,
    no read and no source from the SEC or the user), even if that filing could not be read. Otherwise `ask` is true and
    `recommended` is the method a filing for this reporting date shows (`infer_gross_method`), else the default. The
    skill never puts the question to the user up front; it builds with `recommended` and flags it as a default."""
    if not prior_read.has_unfunded_commitments(funds):
        return {"ask": False, "method": prior_read.GROSS_ONLY, "reason": "no_unfunded_commitments"}
    inferred = None
    if isinstance(read, dict) and read.get(prior_read.SEASON_FUNDS):
        inferred = prior_read.infer_gross_method(funds, read[prior_read.SEASON_FUNDS])
    if inferred:
        return {"ask": True, "recommended": inferred, "recommended_from": prior_read.filing_label(read)}
    if not has_prior_filing and not isinstance(read, dict):
        return {"ask": False, "method": DEFAULT_GROSS_METHOD, "reason": "no_prior_filing"}
    return {"ask": True, "recommended": DEFAULT_GROSS_METHOD, "recommended_from": None}


def list_gross_method(args: argparse.Namespace) -> int:
    funds = _load_all(args, (1,))[1]
    read = None
    if args.prior_read:
        try:
            with open(os.path.expanduser(args.prior_read), encoding="utf-8") as fh:
                read = json.load(fh)
        except (OSError, ValueError) as exc:
            raise Unusable("--prior-read: cannot read %s: %s" % (args.prior_read, exc))
    has_prior = bool(args.crd) or args.prior_filing_source in ("sec_latest", "user")
    print(json.dumps(gross_method_plan(funds, read, has_prior)))
    return 0


def apply_saved_answers(args: argparse.Namespace, data: Dict[str, Any]) -> None:
    """Read the file `--answers` names and apply it to `data` (`saved_answers.py` holds the rules). A saved Q11 method
    stands in for `--gross-method` unless the user confirmed one in this run."""
    path = os.path.abspath(os.path.expanduser(args.answers))
    try:
        saved = saved_answers.load(path)
        saved_answers.apply(data, saved, os.path.basename(path), q11_flag_given=bool(args.gross_method_confirmed))
    except saved_answers.SavedAnswersError as exc:
        raise Unusable(str(exc))
    method = data["saved_answers"]["q11_method"]
    if method:
        # Last year's pick may start this year's method but never confirms it.
        data["gross_method"] = method
        data["gross_method_confirmed"] = not data["saved_answers"]["last_year"]


def intake(args: argparse.Namespace) -> int:
    """Only a missing usable prior filing needs input. Keep the report out of the question context."""
    era = args.adviser_type == "era"
    dom = _Domicile(args)
    _write_fund_numbers(args, dom)
    funds = dom.funds
    lines = [_agent_line("adviser_type", args.adviser_type), _adviser_line(args, _carta_firm_name(funds))]
    if args.adviser_source == "unsure" and not era:
        lines.append("Item 5 applies only to registered advisers, so check last year's Form ADV cover page; "
                     "if you are an exempt reporting adviser, tell me and I will run it again.")
    lines.append(_agent_line("Fund count", len(funds)))
    lines += _fund_name_lines([str(f.get("fund_name") or "") for f in funds])
    lines += _domicile_lines(dom)
    if not era and _files_for(args, 6):
        left_out_line = left_out_records.intake_line(left_out_records.investors_left_out(
            *left_out_records.split(_load_all(args, (6,))[6])))
        if left_out_line:
            lines.append(left_out_line)
    suggest_exclusions = False
    own_inputs = _own_fund_inputs(args, era)
    if own_inputs is None:
        lines.append("Own funds: not checked, because %s not saved." % ("Query 7 was" if era else "Queries 7 and 8 were"))
    else:
        own_lines, suggest_exclusions = own_funds.intake_lines(funds, own_inputs[0], left_out_records.split(own_inputs[1])[0], era=era)
        lines += own_lines
    prior_line, offer_last_year = _prior_line(args)
    lines.extend(_sec_match_lines(args))
    lines.append(prior_line)
    if not args.details:
        lines = []

    flags = []  # type: List[str]
    if not era:
        if dom.question != "none":
            flags.append("--outside-us suggested")
        if suggest_exclusions:
            flags.append("--feeders suggested --own-fund-lps suggested")
    if offer_last_year:
        lines.append(_agent_line("question", PRIOR_QUESTION))
    lines.append(_agent_line("ask", "confirm" if offer_last_year else "none"))
    lines.append(_agent_line("build_flags", " ".join(flags) or "none"))
    print("\n".join(lines))
    return 0


def _agent_line(key: str, value: Any) -> str:
    """An `intake` line for the agent, not the user; see `AGENT_ONLY_LINES`."""
    assert key in AGENT_ONLY_LINES, key
    return "%s: %s" % (key, value)


def _adviser_line(args: argparse.Namespace, carta_firm_name: str = "") -> str:
    """The adviser type and where it came from. For an SEC match whose legal name is a different firm name from Carta's
    (compared by `sec.firm_core_name`, so "LLC" or "Capital Management" alone is no difference), it also names both.
    A `sec_full` match takes its legal name and CRD from `--sec-lookup` when `--legal-name` and `--crd` are not given."""
    kind = ADVISER_LABELS[args.adviser_type]
    legal_name, crd = args.legal_name, args.crd
    found = _sec_lookup(args) if args.adviser_source == "sec_full" else {}
    legal_name, crd = legal_name or found.get("legal_name"), crd or found.get("crd")
    who = "%s (CRD %s)" % (legal_name, crd) if legal_name and crd else (legal_name or "your firm")
    if args.adviser_source == "sec_full":
        why = "from the SEC's records: %s, %s" % (who, found["matched_text"])
    elif args.adviser_source == "sec_confirmed":
        why = "from the SEC's records: you confirmed %s is your firm" % who
    elif args.adviser_source == "you":
        why = "from your answer"
    else:
        why = "set to registered because you were not sure which you are"
    line = "Adviser type: %s, %s." % (kind, why)
    if (args.adviser_source in ("sec_full", "sec_confirmed") and legal_name and crd and carta_firm_name
            and sec.firm_core_name(legal_name) != sec.firm_core_name(carta_firm_name)):
        line += " The SEC lists your firm as %s (CRD %s); Carta has %s." % (legal_name, crd, carta_firm_name)
    return line


def _sec_lookup(args: argparse.Namespace) -> Dict[str, Any]:
    """The lookup result `--sec-lookup` names, with `matched_text`: how many of the funds that existed at the filing's date
    are in the filing. Required with `--adviser-source sec_full`, which is only used for a match the filer was not asked about."""
    if not args.sec_lookup:
        raise Unusable("--adviser-source sec_full needs --sec-lookup, the result of sec_adviser_lookup.py search --out")
    found = _read_json(args.sec_lookup, "--sec-lookup")
    if not found.get("confirmed"):
        raise Unusable("--sec-lookup: %s holds no confirmed adviser" % args.sec_lookup)
    matched, total = found["evidence"]["matched_carta_funds"], found["funds_at_filing"]
    found["matched_text"] = "%d of %d of your fund names are in its Form ADV filing%s" % (
        matched, total, "" if matched == total else "; the others are not found in it")
    return found


def _fund_with_date(fund: Dict[str, Any]) -> str:
    return "%s (formed %s per Carta)" % (fund["name"], fund["formation_date"]) if fund.get("formation_date") else fund["name"]


def _sec_match_lines(args: argparse.Namespace) -> List[str]:
    """What the SEC match leaves out, from `--sec-lookup`: the funds not in the filing, the funds formed after it, and the funds
    the SEC lists under another adviser."""
    if not args.sec_lookup:
        return []
    found = _sec_lookup(args)
    out = []  # type: List[str]
    missing = [_fund_with_date(f) for f in found["funds_not_found"]]
    if missing:
        out.append("Not found in the Form ADV filing (%d): %s." % (len(missing), filing_checks.named_funds(missing)))
    later = [_fund_with_date(f) for f in found["funds_formed_after_filing"]]
    if later:
        out.append("Formed after the filing date (%s), so not counted as missing (%d): %s."
                   % (found["latest_filing_date"], len(later), filing_checks.named_funds(later)))
    no_data = found.get("funds_without_data") or []
    if no_data:
        out.append(filing_checks.NO_DATA_NOT_IN_FILING.format(count=len(no_data), names=filing_checks.named_funds(no_data)))
    info = filing_checks.other_adviser_from_lookup(found)
    if info:
        out.append(filing_checks.other_adviser_text(info))
    return out


def _fund_name_lines(names: List[str]) -> List[str]:
    """One line when fund names carry something `sec.drop_company_tag` leaves out of every name match, and the guide keeps
    Carta's full name."""
    tagged = sec.count_company_tags(names)
    if not tagged:
        return []
    return ["Fund names: %d of %d carry a company tag, a former name, \"and Subsidiary\" or \"a series of ...\"; it is left out when matching them to the "
            "Form ADV filing, the SEC's records and Form D, and your guide keeps the full name." % (tagged, len(names))]


def _domicile_lines(dom: "_Domicile") -> List[str]:
    """Detailed location evidence for a requested explanation, including unconfirmed defaults."""
    total = len(dom.funds)
    out = []  # type: List[str]
    if dom.country_unread and total:
        out.append(NO_FUND_COUNTRY_LINE)
    if dom.settled:
        outside = dom.settled_outside_us
        out.append("Where funds are organized: %d of %d settled from your records (%s); %d of those %s outside the US."
                   % (len(dom.settled), total, fund_domicile.source_counts_text(dom.plan), outside, "is" if outside == 1 else "are"))
        shown = dom.settled_to_show()
        if shown:
            out.append("Settled from a record%s (number, name, currency, what the record says):"
                       % ("" if dom.lists_every_settled else ", outside the US"))
            out.extend(shown)
        if dom.adv_filing:
            out.append("The Form ADV answers are from %s, so a fund formed since is not in it." % dom.adv_filing)
    groups = (("Records disagree on these funds (number, name, currency, what each says), each taken as shown, "
               "not confirmed:", dom.conflicts),
              ("Taken as organized outside the US from the name, currency or structure, not confirmed "
               "(number, name, currency, why):", dom.flagged))
    for heading, items in groups:
        if items:
            out.append(heading)
            for i, text in items:
                is_conflict = dom.plan[i]["status"] == fund_domicile.CONFLICT
                suffix = ""
                if is_conflict:
                    suffix = "; taken as %s" % ("outside the US" if _hint_fields(dom.plan[i])["organized_outside_us"] else "in the US")
                out.append(text + suffix)
    if dom.unmatched:
        out.append("%d other fund%s: no filing or record names a place, and none looks offshore, so %s taken as "
                   "organized in the US, not confirmed. None has a state on record: to file them all in one state, type "
                   "`US funds in <state>` in chat." % (len(dom.unmatched), "" if len(dom.unmatched) == 1 else "s",
                                             "it is" if len(dom.unmatched) == 1 else "they are"))
    if not out:
        out.append("Where funds are organized: no fund to place.")
    return out


_SHARE_ANNUAL = "Share last year's Form ADV as a link or a PDF and I will %s."


def _prior_line(args: argparse.Namespace) -> Tuple[str, bool]:
    """Diagnostic note and whether the run lacks a usable prior filing."""
    read = _read_json(args.prior_read, "--prior-read") if args.prior_read else None
    reason = prior_read.last_year_offer(read)
    if reason is None:
        line = "Last year's filing: read (%s), so the guide shows it beside Carta's values" % prior_read.filing_label(read)
        if read.get("filing_use") == "other_than_annual":
            line += "; it %s" % prior_read.OTA_CAVEAT
        return line + ".", False
    if reason != prior_read.OFFER_UNREAD:
        return ("Last year's filing: %s, so last year's values are not carried forward. %s"
                % (reason, _SHARE_ANNUAL % "add it")), True
    return ("Last year's filing: not found, so last year's values are not carried forward. " + _SHARE_ANNUAL % "add it"), True


def build(args: argparse.Namespace) -> int:
    era = args.adviser_type == "era"
    loaded = _load_all(args, ERA_QUERIES if era else QUERIES)
    funds = loaded[1]
    extra = None if era else _own_fund_inputs(args)
    out = args.out or os.path.join(args.dir, DEFAULT_NAME_FILE)
    out = os.path.abspath(os.path.expanduser(out))
    prior = prior_filing(args, out)
    form_d = _read_json(args.form_d_read, "--form-d-read") if args.form_d_read else None
    filing_read = _filing_read(args, prior)
    plan = _domicile_inputs(args, funds, filing_read, form_d)
    apply_domicile(funds, args.outside_us, plan, era=era)
    us_state_funds = apply_us_state(funds, args.us_state)
    apply_fund_types(funds, filing_read)
    apply_fund_ids(funds, filing_read)
    apply_form_d_facts(funds, form_d)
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
        data["lp_detail"], data["lp_detail_left_out"] = left_out_records.split(loaded[6])
        data["lp_left_out_investors"] = left_out_records.investors_left_out(data["lp_detail"], data["lp_detail_left_out"])
        if extra is None:
            print("own-fund check not run: no q7 or q8 saved; assets held through other funds of yours and own-fund LP records are counted")
        else:
            lp_records, data["lp_records_left_out"] = left_out_records.split(extra[1])
            try:
                data["own_funds"] = own_funds.apply(data, extra[0], lp_records, feeders=args.feeders,
                                                    own_fund_lps=args.own_fund_lps)
            except own_funds.BadOverride as exc:
                raise Unusable(str(exc))
            data["pooled_positions"] = _pooled_positions(extra[0])
            data["lp_records"] = own_funds.tag_lp_records(lp_records, data["own_funds"])
    if era:
        extra = _own_fund_inputs(args, era=True)
        if extra is None:
            print("own-fund check not run: no q7 saved; assets held through other funds of yours are counted")
        else:
            data["own_funds"] = own_funds.apply_era(data, extra[0])
            data["pooled_positions"] = _pooled_positions(extra[0])
    data["adviser_type"] = args.adviser_type
    data["gross_method"] = args.gross_method
    data["gross_method_confirmed"] = bool(args.gross_method_confirmed)
    data["firm_id"] = saved_answers.firm_id_of(funds)
    data["build"] = saved_answers.build_stamp(data)
    schedule_d_answers.attach(data)
    if args.answers:
        apply_saved_answers(args, data)
    if getattr(args, "sec_lookup", None):
        data["other_adviser"] = filing_checks.other_adviser_from_lookup(_read_json(args.sec_lookup, "--sec-lookup"))
    if _files_for(args, NOT_PLACED_QUERY):
        data["funds_not_placed"] = _load_all(args, (NOT_PLACED_QUERY,))[NOT_PLACED_QUERY]
    filing_checks.attach(data, filing_read)
    data_checks.attach(data)
    if prior is not None:
        data["prior_filing"] = prior
        # The comparison is rebuilt from the read each time, so it always matches this run's figures.
        prior.pop("comparison", None)
        comparison = prior_read.compare(data)
        if comparison is not None:
            prior["comparison"] = comparison
    actions.attach(data)
    if args.answers:
        saved_answers.attach_action_ticks(data)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    print("Saved: %s" % out)
    print(skill_line())
    print(actions.summary(data["actions"], saved_answers.done_action_ids(data)))
    line = filing_checks.summary(data["filing_checks"]) if data.get("filing_checks") else None
    if line:
        print(line)
    if args.answers:
        print("saved answers: %s" % data["saved_answers"]["summary"])
    if args.us_state:
        print("us_state: %d fund%s in the US with no state on record set to %s"
              % (us_state_funds, "" if us_state_funds == 1 else "s", fund_domicile.normalize_state(args.us_state)))
    if fund_domicile.source_counts_text(plan):
        print("domicile: %s; without an agreed record: %d" % (
            fund_domicile.source_counts_text(plan), sum(1 for d in plan if d["status"] != fund_domicile.SETTLED)))
    block = data.get("own_funds")
    if block:
        print("own_funds: detected=%s funds_with_raum_excluded=%d lp_records_excluded=%d unconfirmed=%d" % (
            block["detected"], sum(1 for f in block["funds"] if f["raum_excluded"]), len(block["lp_records"]),
            len(block["unconfirmed_funds"]) + block["unconfirmed_lp_records"]))
    if era:
        print("adviser_type=era funds=%d investor_demographics=%d" % (len(funds), len(demographics)))
    else:
        print("funds=%d investor_demographics=%d lp_nav_by_currency=%d lp_detail=%d"
              % (len(funds), len(demographics), len(loaded[4]), len(data["lp_detail"])))
    return 0


_OWN_FILE = re.compile(r"^(q\d+(\.part\d+)?\.json|%s)$" % "|".join(
    re.escape(n) for n in (DEFAULT_NAME_FILE, BATCH_QUERIES_FILE, BATCH_RAW_FILE, FUND_NAMES_FILE, FUND_NUMBERS_FILE, PRIOR_READ_FILE, FORM_D_NAMES_FILE,
                           FORM_D_READ_FILE, SEC_LOOKUP_FILE)))


def run_slug(firm_name: str, reporting_date: str) -> str:
    """The name of one run's folder, `<firm-slug>-<digest>-YYYY-MM-DD`: distinct firm names give distinct folders, one name always the same
    one. The slug is the firm name in lowercase ASCII letters and digits with single hyphens (an accented letter keeps its base letter),
    at most MAX_SLUG characters, and FALLBACK_SLUG when nothing is left; it is for the reader. The digest, DIGEST_LEN hex characters of the
    exact name, is what keeps names that slugify alike (non-Latin names, a shared 40-character prefix, punctuation) apart."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", reporting_date or ""):
        raise Unusable("The reporting date must be written YYYY-MM-DD.")
    ascii_name = unicodedata.normalize("NFKD", firm_name or "").encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_name).strip("-")[:MAX_SLUG].strip("-")
    digest = hashlib.sha256((firm_name or "").encode("utf-8")).hexdigest()[:DIGEST_LEN]
    return "%s-%s-%s" % (slug or FALLBACK_SLUG, digest, reporting_date)


def run_dir(args: argparse.Namespace) -> int:
    """Print the folder that holds this run's saved results (`clear` creates it)."""
    print(os.path.join(os.path.expanduser(CACHE_ROOT), run_slug(args.firm_name, args.reporting_date)))
    return 0


def clear(args: argparse.Namespace) -> int:
    os.makedirs(args.dir, exist_ok=True)
    removed = [n for n in sorted(os.listdir(args.dir)) if _OWN_FILE.match(n)]
    for name in removed:
        os.remove(os.path.join(args.dir, name))
    print("cleared %d file(s) in %s" % (len(removed), os.path.abspath(args.dir)))
    return 0


def batch_queries(args: argparse.Namespace) -> int:
    """Write the batch payload (the ten queries, comments out, date in) to DIR/batch_queries.json and print it."""
    if not _DATE.match(args.reporting_date or ""):
        raise Unusable("The reporting date must be written YYYY-MM-DD.")
    try:
        with open(QUERIES_MD, encoding="utf-8") as fh:
            payload = batch_fetch.queries_payload(fh.read(), args.reporting_date, sorted(SAVED_QUERIES))
    except (OSError, ValueError) as exc:
        raise Unusable("cannot build the batch: %s" % exc)
    text = json.dumps(payload, separators=(",", ":"))
    with open(os.path.join(args.dir, BATCH_QUERIES_FILE), "w", encoding="utf-8") as fh:
        fh.write(text)
    print(text)
    return 0


def _batch_numbers(directory: str) -> List[int]:
    try:
        with open(os.path.join(directory, BATCH_QUERIES_FILE), encoding="utf-8") as fh:
            return [int(n) for n in json.load(fh)["numbers"]]
    except (OSError, ValueError, KeyError, TypeError):
        raise Unusable("%s is missing or unreadable: run `queries` first and send that batch" % BATCH_QUERIES_FILE)


def _is_ndjson_rows(text: str) -> bool:
    """True when every non-blank line of `text` is a JSON object (a body of rows, with no summary line)."""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    for line in lines:
        try:
            if not isinstance(json.loads(line), dict):
                return False
        except ValueError:
            return False
    return bool(lines)


def _slice_text(item: Dict[str, Any]) -> str:
    """The query result text of one batch slice; Unusable for a failed query or a slice with no result."""
    result = item.get("result")
    if isinstance(result, list) and _is_blocks(result):
        result = _blocks_text(result)
    if isinstance(result, str):
        if not result.strip() and item.get("total_rows") == 0:
            return EMPTY_RESULT_TEXT.capitalize()
        if isinstance(item.get("total_rows"), int) and "total_rows" not in result and _is_ndjson_rows(result):
            # The slice reports the count beside the body, not inside it: put it where a saved file carries it.
            header = "total_rows: %d | offset: 0" % item["total_rows"]
            if isinstance(item.get("next_offset"), int):
                header += " | next_offset: %d" % item["next_offset"]
            return header + "\n" + result
        return result
    error = item.get("error")
    detail = " ".join(str(error if error is not None else "the slice has no result").split())
    raise Unusable(detail[:MAX_ERROR_CHARS])


def _clear_pages(directory: str, n: int) -> List[str]:
    """Remove every saved page of query `n`; the names removed."""
    names = [name for _, name in _page_names(directory, n)]
    for name in names:
        os.remove(os.path.join(directory, name))
    return names


def split_batch(args: argparse.Namespace) -> int:
    """Write each query's result from the batch reply as `qN.json`, the same text a single query's reply holds.
    Pages already saved for a query in the batch are replaced. Nothing is written unless the reply holds exactly one
    result per query."""
    numbers = _batch_numbers(args.dir)
    try:
        with open(os.path.expanduser(args.raw), encoding="utf-8") as fh:
            reply = fh.read()
    except (OSError, ValueError) as exc:
        raise Unusable("cannot read %s: %s" % (args.raw, exc))
    items = batch_fetch.find_results(reply, len(numbers))
    if items is None:
        raise Unusable("%s does not hold exactly %d query results, so nothing was saved: run the queries one at a time"
                       % (args.raw, len(numbers)))
    lines, failed, flagged = [], [], []  # type: List[str], List[int], List[int]
    for n, item in zip(numbers, items):
        _clear_pages(args.dir, n)
        registered_only = n in REGISTERED_ONLY_QUERIES
        label = "q%d: registered advisers only, " % n if registered_only else "q%d: " % n
        try:
            text = _slice_text(item)
            page = parse_result(text)
        except Unusable as exc:
            if n in OPTIONAL_BATCH_QUERIES:
                lines.append("q%d: skipped, the query failed (%s); nothing saved" % (n, exc))
            elif registered_only:
                lines.append("%sFAILED (%s); nothing saved" % (label, exc))
            else:
                failed.append(n)
                lines.append("q%d: FAILED (%s); run Query %d again once on its own and save it as q%d.json" % (n, exc, n, n))
            continue
        with open(os.path.join(args.dir, "q%d.json" % n), "w", encoding="utf-8") as fh:
            fh.write(text)
        if page.truncated:
            if registered_only:
                lines.append("%scut short, %d of %d rows saved" % (label, len(page.rows), page.total_rows))
                continue
            lines.append("q%d: cut short, %d of %d rows saved; run Query %d again with \"offset\": %d and save it as q%d.part2.json"
                         % (n, len(page.rows), page.total_rows, n, len(page.rows), n))
        else:
            lines.append("q%d: %d rows" % (n, len(page.rows)))
        flagged.append(n)
    print("\n".join(lines))
    print("check_flags: %s" % " ".join("--query %d" % n for n in flagged))
    return 4 if failed else 0


def forget_prior(args: argparse.Namespace) -> int:
    """Remove the saved read of last year's Form ADV (`prior_read.json`) so no later step, in this skill or another that
    reads the folder, uses a filing the user rejected. Other files are left alone."""
    path = os.path.join(args.dir, PRIOR_READ_FILE)
    existed = os.path.exists(path)
    if existed:
        os.remove(path)
    print("forgot %s" % PRIOR_READ_FILE if existed else "no %s to forget" % PRIOR_READ_FILE)
    return 0


def forget_query(args: argparse.Namespace) -> int:
    """Remove the saved pages of one query, so a build without it does not read them from the folder, or so the query
    can be run again and saved from its first page."""
    removed = _clear_pages(args.dir, args.query)
    print("forgot %d page file(s) of q%d" % (len(removed), args.query))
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
    p = sub.add_parser("run-dir")
    p.set_defaults(fn=run_dir)
    p.add_argument("--firm-name", required=True, help="the firm's name, from list_contexts")
    p.add_argument("--reporting-date", required=True, metavar="YYYY-MM-DD")
    p = sub.add_parser("queries")
    p.set_defaults(fn=batch_queries)
    p.add_argument("--dir", required=True, help="folder for this run's saved results")
    p.add_argument("--reporting-date", required=True, metavar="YYYY-MM-DD")
    p = sub.add_parser("split-batch")
    p.set_defaults(fn=split_batch)
    p.add_argument("--dir", required=True, help="folder for this run's saved results")
    p.add_argument("--raw", required=True, metavar="FILE", help="the file the batch reply was saved to")
    for name, fn in (("clear", clear), ("forget-prior", forget_prior), ("forget-query", forget_query), ("check", check), ("domicile-names", domicile_names), ("funds", list_funds), ("gross-method", list_gross_method), ("intake", intake), ("lookups", lookups), ("names", write_fund_names), ("own-funds", list_own_funds), ("build", build)):
        p = sub.add_parser(name)
        p.set_defaults(fn=fn)
        p.add_argument("--dir", required=True, help="folder holding the saved query results")
        if name in ("clear", "forget-prior"):
            continue
        if name == "forget-query":
            p.add_argument("--query", type=int, required=True, choices=SAVED_QUERIES, help="the query whose saved pages to remove")
            continue
        for n in SAVED_QUERIES:
            p.add_argument("--q%d" % n, nargs="+", metavar="FILE", help="page files of Query %d, in order" % n)
        if name == "names":
            continue
        if name == "lookups":
            p.add_argument("--firm-name", required=True, help="the name list_contexts gave for the firm; used when Query 1 has none")
            p.add_argument("--reporting-date", required=True, metavar="YYYY-MM-DD")
            p.add_argument("--sec", choices=SEC_MODES, default="search",
                           help="search: ask the SEC; reuse: the user confirmed the match in DIR/%s; name: search once under --sec-name; skip: no SEC search" % SEC_LOOKUP_FILE)
            p.add_argument("--sec-name", help="with --sec name: the exact name the user says the SEC lists the firm under")
            p.add_argument("--crd", help="read the SEC's latest filing for this CRD, which the user gave and `status` confirmed")
            continue
        p.add_argument("--adviser-type", choices=ADVISER_TYPES, default="registered",
                       help="era: an exempt reporting adviser, whose run needs only Queries 1, 2 and 7")
        if name in ("funds", "domicile-names", "intake"):
            p.add_argument("--prior-read", metavar="FILE", help="the result of prior_filing.py read; a Form ADV that was read (an ok read, or a filing dated after the reporting date) settles the funds it lists")
        if name in ("funds", "intake"):
            p.add_argument("--form-d-read", metavar="FILE", help="the result of form_d_lookup.py search")
        if name == "intake":
            p.add_argument("--adviser-source", required=True, choices=ADVISER_SOURCES,
                           help="where the adviser type came from")
            p.add_argument("--legal-name", help="the adviser's legal name from the SEC match")
            p.add_argument("--sec-lookup", metavar="FILE", help="the result file of sec_adviser_lookup.py search --out; required with sec_full")
            p.add_argument("--crd", help="the adviser's CRD number from the SEC match")
            p.add_argument("--details", action="store_true", help="include the evidence when the filer asks for an explanation")
            continue
        if name in ("funds", "own-funds", "domicile-names"):
            continue
        if name == "gross-method":
            p.add_argument("--prior-read", metavar="FILE", help="the result of prior_filing.py read, whatever its status")
            p.add_argument("--prior-filing-source", choices=PRIOR_FILING_SOURCES, help="where the prior filing came from, when there is one")
            p.add_argument("--crd", help="the adviser's CRD number when the SEC confirmed the firm: a firm with a CRD has filed before")
            continue
        if name == "check":
            p.add_argument("--query", type=int, action="append",
                           choices=SAVED_QUERIES)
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
            p.add_argument("--prior-read", metavar="FILE", help="the result of prior_filing.py read (an ok read, or a filing dated after the reporting date): it supplies fund domicile (Q2), the Q10 fund type and the comparison checks")
            p.add_argument("--form-d-read", metavar="FILE", help="the result of form_d_lookup.py search, which settles the funds no other record did")
            p.add_argument("--sec-lookup", metavar="FILE", help="the result file of sec_adviser_lookup.py search --out: the funds the SEC lists under another adviser leave the filing comparison")
            p.add_argument("--gross-method", choices=GROSS_METHODS, default=DEFAULT_GROSS_METHOD,
                           help="how the firm files Q11 gross asset value; default: %s" % DEFAULT_GROSS_METHOD)
            p.add_argument("--gross-method-confirmed", action="store_true",
                           help="the user chose the Q11 method; without it both files say the method is not confirmed")
            p.add_argument("--feeders", help="the user's answer: %s, or the numbers of funds that hold other funds of yours such as 1,4"
                           % ", ".join(own_funds.OVERRIDE_WORDS))
            p.add_argument("--own-fund-lps", help="the user's answer about LP records that are the firm's own funds: %s"
                           % ", ".join(own_funds.OVERRIDE_WORDS))
            p.add_argument("--answers", metavar="FILE", help="the saved answers file the guide's Update Excel Filing Guide button wrote in an earlier run; "
                           "refused with the reason when it is not this firm's or this date's")
            p.add_argument("--outside-us", help="the user's answer: %s, or fund numbers such as 1,4,7" % ", ".join(_OUTSIDE_US_WORDS))
            p.add_argument("--us-state", help="the user's answer for the funds in the US with no state on record: a US state, district "
                           "or territory, such as Delaware")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = _parser().parse_args(argv)
    if args.command != "run-dir":
        args.dir = os.path.expanduser(args.dir)
    for n in SAVED_QUERIES:
        files = getattr(args, "q%d" % n, None)
        if files:
            setattr(args, "q%d" % n, [os.path.expanduser(f) for f in files])
    try:
        if args.command not in ("clear", "run-dir") and not os.path.isdir(args.dir):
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
