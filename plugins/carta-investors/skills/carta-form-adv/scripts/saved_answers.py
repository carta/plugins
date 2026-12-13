# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Saved answers: what the user typed or ticked in the guide, kept in a small JSON file and carried into the next build.

The guide keeps every edit in memory (`pageEdits` in the template), so a reload starts again from Carta's values. The
guide's Update Excel Filing Guide button writes this file; `build_form_adv_data.py build --answers FILE` reads it back, checks it,
and writes what it applied into the data file as `saved_answers`, which the guide (it starts with its store filled in) and
the Excel generator (it shows the saved answers in place of Carta's values) both read.

This module is the one home of the file's format version, its key names, the words around it, the table of card fields
(how a card key reads Carta's value and where the user's value is written) and the parsers of typed text. The guide reads
the format and the words from `spec()` (the data file's `saved_answers_spec`); a test pins its JavaScript copies of the
parsers and of the card table to this module.

A file is refused, with the message in `MESSAGES`, when it is too large, is not the right kind of JSON, has another
format version, belongs to another firm, or is for a reporting date that is neither this build's nor last year's. Funds
match by fund id, then by exact normalised name (never loosely); a key this build has no box for is ignored and counted.
Where Carta's value now differs from the one the user saw, the user's answer is not applied: both values are shown and the
row is an action to choose (`actions.py`).
"""
import copy
import hashlib
import json
import math
import re
import unicodedata
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

import fund_domicile
import prior_filing
import schedule_d_answers as answers
from prior_filing import Q11_FIGURE_KEY as Q11_CARD_KEY, to_number

FORMAT_VERSION = 1
FILE_KIND = "carta-form-adv-answers"
MAX_BYTES = 1000000
MAX_TEXT = 500
FILE_NAME = "form-adv-answers-{firm}-{date}.json"
FIRM_EDITS_ID = "__firm__"

# The file's key names. The guide reads them from `spec()`; nothing else spells them.
KEYS = {
    "kind": "kind", "format_version": "format_version", "firm_id": "firm_id", "reporting_date": "reporting_date",
    "build_id": "carta_build_id", "built_at": "carta_built_at", "funds": "funds", "firm": "firm",
    "fund_id": "fund_id", "fund_name": "fund_name", "overrides": "overrides", "reviewed": "reviewed",
    "actions_done": "actions_done", "q11_method": "q11_method", "value": "value", "carta_value": "carta_value",
}
K = KEYS

# The firm's own entries (Item 5.D other clients), kept in the guide's store under FIRM_EDITS_ID.
FIRM_KEYS = ("other_clients", "other_clients_non_us")
# Item 5.F's non-discretionary split: one amount and one account count per reporting currency, kept under FIRM_EDITS_ID as
# `<name>:<currency code>` (the code is empty for funds with no currency on file).
NON_DISCRETIONARY_AMOUNT = "non_discretionary_aum"
NON_DISCRETIONARY_ACCOUNTS = "non_discretionary_accounts"
NON_DISCRETIONARY_NAMES = (NON_DISCRETIONARY_AMOUNT, NON_DISCRETIONARY_ACCOUNTS)
CURRENCY_KEY_SEPARATOR = ":"
# The look-through's investor edits, kept under FIRM_EDITS_ID too: `lp_country:<partner_id>` holds a listed country and
# `lp_nav:<partner_id>:<currency code>` an LP NAV (never below LP_NAV_MIN); both carry Carta's value they were made over,
# so a value that changed since gets a Choose row. The guide reads the two names, the NAV floor and its refusal from `spec()`.
LP_COUNTRY = "lp_country"
LP_NAV = "lp_nav"
LP_NAV_MIN = 0
LP_NAV_NEGATIVE = "An LP NAV cannot be negative."
LP_COUNTRY_LABEL = "Country on file: {name}"
LP_NAV_LABEL = "LP NAV: {name}"
# How an investor with no country on file is shown beside Carta's value.
NO_COUNTRY_TEXT = "no country"
Q11_KEY = "Q11"
Q2_ROW = answers.Q2_ROW
Q11_LABEL = "Q11 amount to enter"

MONEY, COUNT, DATE, CODE, YESNO, CLIENT, TEXT = "money", "count", "date", "code", "yesno", "client", "text"

CLIENT_TYPE_POOLED = "Pooled Investment Vehicles (other than registered investment companies or BDCs)"
CLIENT_TYPES = [
    "Individuals (other than high net worth individuals)", "High net worth individuals", "Banking or thrift institutions",
    "Investment companies", "Business development companies", CLIENT_TYPE_POOLED,
    "Pension and profit sharing plans", "Charitable organizations", "State or municipal government entities",
    "Other investment advisers", "Insurance companies", "Sovereign wealth funds and foreign official institutions",
    "Corporations or other businesses not listed above", "Other",
]

EARLIER_LABEL = "You entered earlier"
EARLIER_LAST_YEAR_LABEL = "You entered earlier (last year's file)"
SAVE_LABEL = "Update Excel Filing Guide"
# Said in the chat acknowledgement right after the two file lines (SKILL.md Step 5 has the model repeat the line
# `generate_form_adv_artifact.py` prints).
FILL_IN_EITHER_NOTE = ("You can fill in the filing from either file: work through the interactive guide, or use the Excel "
                       "workbook (the Actions checklist is in the interactive guide only).")
# Said in the chat acknowledgement (SKILL.md Step 5 has the model repeat the line `generate_form_adv_artifact.py` prints).
GUIDE_EXCEL_NOTE = ("Edits in one file are not copied into the other. To carry guide edits into the Excel file, press {save} "
                    "and attach the file it saves in the chat (a typed Q11 amount, the firm's other clients and a client type stay in the guide only); a rebuild replaces the Excel file."
                    ).format(save=SAVE_LABEL)
# Inside the viewer the save call says whether the file was saved; a plain download link cannot say, so its status says
# the download started and the file's text is always in the box below it.
VIEWER_SAVED_STATUS = "Saved {name}. Attach it in the chat and I will update the Excel file."
SAVED_STATUS = "Download started for {name}. Attach it in the chat and I will update the Excel file. If no file appears, copy the text below and paste it in the chat."
SHOWN_STATUS = "The text below is selected: copy it and paste it in the chat, and I will update the Excel file."
SAVE_BLOCKED = "Could not save {name}. " + SHOWN_STATUS
BANNER_TEMPLATE = "Saved answers from {file}: {summary}"
# The sentence for a saved answer whose Carta value changed: the guide shows it under the value, the Choose row repeats it.
CONFLICT_TEXT = "You had {earlier}; Carta now says {now}."
# Said on the Excel file's Per-Fund Detail beside the banner.
NOTES_HEADER = "Notes"
EXCEL_MARK_NOTE = f"Cells filled green hold your saved answer; Carta's value is in the {NOTES_HEADER} column."
LAST_YEAR_BANNER = ("This file is last year's ({then}): its answers are marked and each fund has an action to confirm them "
                    "against this year's documents.")
# Said once in the Excel file's banner when a saved answer was left out because Carta's value changed: the file has no
# Choose rows, so it says where the earlier answer is.
EXCEL_CONFLICT_NOTE = "Where Carta's value changed after you saved an answer, this file shows Carta's value and your earlier answer is in the guide."
# The same sentence for the Excel file, which has no Actions list: the guide has it.
LAST_YEAR_EXCEL_NOTE = ("This file is last year's ({then}): its answers are marked; confirm them against this year's "
                        "documents on the guide's Actions tab.")

MESSAGES = {
    "unreadable": "The saved answers file could not be read: {why}.",
    "too_large": "The saved answers file is larger than {limit} bytes, which no file the guide saves comes close to.",
    "not_json": "The saved answers file is not valid JSON.",
    "not_answers": "That file is not a Form ADV saved answers file (its \"kind\" is not \"%s\")." % FILE_KIND,
    "version": "The saved answers file has format version {found}; this build reads version %d." % FORMAT_VERSION,
    "firm": "The saved answers file is for another firm (firm id {found}); this build is for firm id {expected}.",
    "no_firm": "This build has no firm id, so a saved answers file cannot be matched to it.",
    "date": ("The saved answers file is for reporting date {found}; this build is for {expected}. Only a file for the same "
             "date, or last year's, can be used."),
    "bad_date": "The saved answers file has no valid reporting date.",
    "shape": "The saved answers file is missing \"{key}\" or it has the wrong type.",
}


class SavedAnswersError(Exception):
    """A saved answers file that cannot be used; the message is shown to the user as it is."""


# ── Parsers of typed text: the same rules as the guide's parseMoney, parseCount, parseYesNo, ... ─────────────────────────
MONEY_SCALE = {"k": 1e3, "m": 1e6, "mm": 1e6, "b": 1e9, "bn": 1e9}
_MONEY = re.compile(r"^(-?)(?:[A-Z]{3})?(-?)(\d+(?:\.\d+)?|\.\d+)(k|K|mm|MM|m|M|bn|BN|b|B)?(?:[A-Z]{3})?$", re.ASCII)
_COUNT_STRIP = re.compile(r"[\s,]", re.ASCII)
_MONEY_STRIP = re.compile(r"[\s,$€£¥]")
Read = Tuple[bool, Any]


def _text(v: Any) -> str:
    return "" if v is None else str(v)


def _round2(x: float) -> float:
    return math.floor(x * 100 + 0.5) / 100


def parse_money(v: Any) -> Read:
    if isinstance(v, bool):
        return False, None
    if isinstance(v, (int, float)):
        return (True, _round2(float(v))) if math.isfinite(v) else (False, None)
    s = _text(v).strip()
    if s == "":
        return True, None
    negative = False
    bracketed = re.match(r"^\((.*)\)$", s)
    if bracketed:
        negative, s = True, bracketed.group(1)
    s = _MONEY_STRIP.sub("", re.sub("[−–]", "-", s))
    m = _MONEY.match(s)
    if not m:
        return False, None
    signs = (1 if m.group(1) else 0) + (1 if m.group(2) else 0) + (1 if negative else 0)
    if signs > 1:
        return False, None
    scale = MONEY_SCALE[m.group(4).lower()] if m.group(4) else 1
    value = _round2(float(m.group(3)) * scale)
    return True, (-value if signs and value != 0 else value)


def parse_count(v: Any) -> Read:
    if isinstance(v, bool):
        return False, None
    if isinstance(v, int):
        return (True, v) if v >= 0 else (False, None)
    if isinstance(v, float):
        return (True, int(v)) if math.isfinite(v) and v >= 0 and v == int(v) else (False, None)
    s = _COUNT_STRIP.sub("", _text(v))
    if s == "":
        return True, None
    return (True, int(s)) if re.match(r"^\d+$", s, re.ASCII) else (False, None)


# The words that read as yes and as no; the guide's parseYesNo and the Excel's domicile flag read the same ones.
YES_WORDS = ("yes", "y", "true")
NO_WORDS = ("no", "n", "false")


def parse_yes_no(v: Any) -> Read:
    if isinstance(v, bool):
        return True, v
    s = _text(v).strip().lower()
    if s == "":
        return True, None
    if s in YES_WORDS:
        return True, True
    if s in NO_WORDS:
        return True, False
    return False, None


def parse_date(v: Any) -> Read:
    s = _text(v).strip()
    if s == "":
        return True, None
    us = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})$", s, re.ASCII)
    iso = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", s, re.ASCII)
    if us:
        y, mo, d = us.group(3), us.group(1), us.group(2)
    elif iso:
        y, mo, d = iso.group(1), iso.group(2), iso.group(3)
    else:
        return False, None
    try:
        datetime(int(y), int(mo), int(d))
    except ValueError:
        return False, None
    return True, "%s-%02d-%02d" % (y, int(mo), int(d))


def parse_code(v: Any) -> Read:
    s = _text(v).strip()
    if s == "":
        return True, None
    return (True, s.upper()) if re.match(r"^[A-Za-z]{3}$", s, re.ASCII) else (False, None)


def parse_client_type(v: Any) -> Read:
    s = _text(v).strip()
    if s == "":
        return True, CLIENT_TYPE_POOLED
    for t in CLIENT_TYPES:
        if t.lower() == s.lower():
            return True, t
    return False, None


def parse_text(v: Any) -> Read:
    s = _text(v).strip()
    return (True, None if s == "" else s) if len(s) <= MAX_TEXT else (False, None)


PARSERS = {MONEY: parse_money, COUNT: parse_count, DATE: parse_date, CODE: parse_code, YESNO: parse_yes_no,
           CLIENT: parse_client_type, TEXT: parse_text}  # type: Dict[str, Callable[[Any], Read]]


def _sum_known(values: List[Any]) -> Optional[float]:
    known = [v for v in values if v is not None]
    return sum(known) if known else None


# ── The card: one entry per key a fund card shows, as the template's CARD_SPECS lists them ───────────────────────────────
class Card:
    """`read(f, d)` is Carta's value from the fund row and its investor row; `writes` are the fields (on the fund row `f`
    or the investor row `d`) the user's value goes into; `inputs` and `derive(get, f, d)` make a total that follows its
    parts until the user types over it."""

    def __init__(self, key: str, kind: str, read: Optional[Callable[[Dict[str, Any], Dict[str, Any]], Any]] = None,
                 writes: Optional[List[Tuple[str, str]]] = None, inputs: Optional[List[str]] = None,
                 derive: Optional[Callable[..., Any]] = None, read_only: bool = False) -> None:
        self.key, self.kind, self.inputs, self.derive, self.read_only = key, kind, inputs or [], derive, read_only
        self.read = read or (lambda f, d, key=key: f.get(key))
        self.writes = [("f", key)] if writes is None else writes


def _fund(key: str, kind: str, **kw: Any) -> Card:
    return Card(key, kind, **kw)


def _demo(key: str, kind: str, **kw: Any) -> Card:
    return Card(key, kind, read=lambda f, d, key=key: d.get(key), writes=[("d", key)], **kw)


def _truthy_or(first: Any, second: Any) -> Any:
    return first if first else second


def _pct_of_known(amount: Optional[float], known: Optional[float]) -> Optional[float]:
    return amount / known * 100 if amount is not None and known is not None and known > 0 else None


def _lp_nav_non_us_share(non_us: Optional[float], us: Optional[float]) -> Optional[float]:
    """The non-US share of the NAV with a country on file, from the two parts; never above 100%."""
    if non_us is None or us is None:
        return None
    pct = _pct_of_known(non_us, non_us + us)
    return None if pct is None else min(100.0, max(0.0, pct))


def _pct_non_us_investors(non_us: Optional[float], us: Optional[float]) -> Optional[float]:
    if non_us is None and us is None:
        return None
    known = (non_us or 0) + (us or 0)
    return (non_us or 0) / known * 100 if known > 0 else None


NAMED_ENTITY_KEYS = ["individual_investors", "trust_foundation_investors", "corporate_investors", "pension_plan_investors",
                     "fund_investors"]

CARD = [
    _fund("fund_type_classification", TEXT), _fund("investment_strategy_code", TEXT), _fund("legal_structure", TEXT),
    _fund("formation_date", DATE), _fund("fund_family_name", TEXT), _fund("reporting_currency", CODE),
    _fund("organized_outside_us", YESNO),
    Card("client_type", CLIENT, read=lambda f, d: CLIENT_TYPE_POOLED),
    _fund("fair_market_value", MONEY), _fund("cash", MONEY), _fund("other_assets", MONEY),
    _fund("total_gross_assets", MONEY, inputs=["fair_market_value", "cash", "other_assets"],
          derive=lambda g, f, d: _sum_known([g("fair_market_value"), g("cash"), g("other_assets")])),
    _fund("total_borrowings_outstanding", MONEY), _fund("unfunded_commitments", MONEY),
    _fund("regulatory_aum", MONEY, inputs=["total_gross_assets", "unfunded_commitments"],
          derive=lambda g, f, d: None if g("total_gross_assets") is None
          else g("total_gross_assets") + (g("unfunded_commitments") or 0)),
    Card(Q11_CARD_KEY[prior_filing.GROSS_ONLY], MONEY, read=lambda f, d: prior_filing.q11_computed(f)[prior_filing.GROSS_ONLY],
         inputs=["total_gross_assets"], derive=lambda g, f, d: g("total_gross_assets")),
    Card(Q11_CARD_KEY[prior_filing.GROSS_PLUS_UNCALLED], MONEY,
         read=lambda f, d: prior_filing.q11_computed(f)[prior_filing.GROSS_PLUS_UNCALLED],
         inputs=["total_gross_assets", "unfunded_commitments"],
         derive=lambda g, f, d: None if g("total_gross_assets") is None or g("unfunded_commitments") is None
         else g("total_gross_assets") + g("unfunded_commitments")),
    _fund("net_asset_value", MONEY, inputs=["lp_nav", "gp_nav"], derive=lambda g, f, d: _sum_known([g("lp_nav"), g("gp_nav")])),
    _fund("lp_nav", MONEY), _fund("gp_nav", MONEY),
    _fund("annual_lp_subscriptions", MONEY), _fund("annual_gp_subscriptions", MONEY),
    _fund("annual_lp_distributions", MONEY), _fund("annual_gp_distributions", MONEY),
    _fund("lp_contributions_since_inception", MONEY), _fund("lp_distributions_since_inception", MONEY),
    _fund("total_committed_capital", MONEY),
    Card("lp_investors", COUNT, read=lambda f, d: _truthy_or(d.get("lp_investors"), f.get("beneficial_owners_lp")),
         writes=[("f", "beneficial_owners_lp"), ("d", "lp_investors")]),
    Card("gp_investors", COUNT, read=lambda f, d: _truthy_or(d.get("gp_investors"), f.get("beneficial_owners_gp")),
         writes=[("f", "beneficial_owners_gp"), ("d", "gp_investors")]),
    Card("total_investors", COUNT,
         read=lambda f, d: f.get("total_beneficial_owners") if f.get("total_beneficial_owners") is not None
         else d.get("total_active_investors"),
         writes=[("f", "total_beneficial_owners"), ("d", "total_active_investors")], inputs=["lp_investors", "gp_investors"],
         derive=lambda g, f, d: _sum_known([g("lp_investors"), g("gp_investors")])),
    _demo("us_lp_investors", COUNT), _demo("non_us_lp_investors", COUNT), _demo("lp_investors_no_country_on_file", COUNT),
    _demo("pct_non_us_lp_investors", COUNT, read_only=True, inputs=["us_lp_investors", "non_us_lp_investors"],
          derive=lambda g, f, d: _pct_non_us_investors(g("non_us_lp_investors"), g("us_lp_investors"))),
    _demo("us_lp_nav", MONEY),
    _demo("non_us_lp_nav", MONEY),
    _demo("pct_non_us_lp_nav", COUNT, read_only=True, inputs=["us_lp_nav", "non_us_lp_nav"],
          derive=lambda g, f, d: _lp_nav_non_us_share(g("non_us_lp_nav"), g("us_lp_nav"))),
    _demo("individual_investors", COUNT), _demo("trust_foundation_investors", COUNT), _demo("corporate_investors", COUNT),
    _demo("pension_plan_investors", COUNT), _demo("fund_investors", COUNT),
    _demo("uncategorized_investors", COUNT, inputs=["lp_investors"] + NAMED_ENTITY_KEYS,
          derive=lambda g, f, d: None if g("lp_investors") is None
          else g("lp_investors") - (_sum_known([g(k) for k in NAMED_ENTITY_KEYS]) or 0)),
]  # type: List[Card]
CARD_BY_KEY = {c.key: c for c in CARD}
# What each card key is called in the Choose row. The guide's labels are its own; a test keeps the plain ones in step.
CARD_LABELS = {
    "fund_type_classification": "Fund type (SEC classification)", "investment_strategy_code": "Strategy code (Carta)",
    "legal_structure": "Legal structure", "formation_date": "Formation date", "fund_family_name": "Fund family",
    "reporting_currency": "Reporting currency", "organized_outside_us": "Organized outside the US? (Item 5.F.(3))",
    "client_type": "Client type (Item 5.D)", "fair_market_value": "FMV (investments)", "cash": "Cash",
    "other_assets": "Other assets", "total_gross_assets": "Total gross assets",
    "total_borrowings_outstanding": "Borrowings outstanding", "unfunded_commitments": "Unfunded commitments",
    "regulatory_aum": "Regulatory AUM", "q11_gross_only": "Q11 gross assets only",
    "q11_gross_plus_uncalled": "Q11 gross assets + uncalled (unfunded) commitments",
    "net_asset_value": "Net asset value (NAV)", "lp_nav": "LP NAV", "gp_nav": "GP NAV",
    "annual_lp_subscriptions": "LP subscriptions (annual)", "annual_gp_subscriptions": "GP subscriptions (annual)",
    "annual_lp_distributions": "LP distributions (annual)", "annual_gp_distributions": "GP distributions (annual)",
    "lp_contributions_since_inception": "LP contributions (inception to date)",
    "lp_distributions_since_inception": "LP distributions (inception to date)",
    "total_committed_capital": "Total committed", "lp_investors": answers.LP_RECORDS_LABEL,
    "gp_investors": "GP investors", "total_investors": "Total beneficial owners (Q13)",
    "us_lp_investors": "US LP investors", "non_us_lp_investors": "Non-US LP investors",
    "lp_investors_no_country_on_file": "No country on file", "pct_non_us_lp_investors": "% non-US investors",
    "us_lp_nav": "US LP NAV", "non_us_lp_nav": "Non-US LP NAV", "pct_non_us_lp_nav": "% non-US LP NAV",
    "individual_investors": "Individual / natural person", "trust_foundation_investors": "Trust / foundation / endowment",
    "corporate_investors": "Corporation / LLC", "pension_plan_investors": "Pension / retirement plan",
    "fund_investors": "Other fund (fund-of-funds, unit trusts and managed schemes)",
    "uncategorized_investors": "Uncategorized (no type or an unlisted type)",
}
# What the card does not show for an exempt reporting adviser, which files no Item 5.
ERA_HIDDEN_KEYS = ("regulatory_aum", "organized_outside_us", "client_type")


def typed_keys(era: bool) -> List[str]:
    """The card keys a user can type into (a percentage is never typed), for this adviser type."""
    return [c.key for c in CARD if not c.read_only and not (era and c.key in ERA_HIDDEN_KEYS)]


def _normalize(kind: str, v: Any) -> Any:
    if kind in (MONEY, COUNT):
        return to_number(v)
    if kind == YESNO:
        return v if isinstance(v, bool) else None
    if kind == CODE:
        ok, code = parse_code(v)
        return code if ok else None
    if kind == DATE:
        return str(v)[:10] if v else None
    return None if v is None or _text(v).strip() == "" else str(v)


def same_value(kind: str, a: Any, b: Any) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) < 0.005 if kind == MONEY else a == b


class Fund:
    """One fund's row and investor row with the user's overrides over them, read the way the guide's `cardValue` does."""

    def __init__(self, f: Dict[str, Any], d: Dict[str, Any], overrides: Dict[str, Any]) -> None:
        self.f, self.d, self.overrides = f, d, overrides

    def base(self, key: str) -> Any:
        c = CARD_BY_KEY[key]
        return _normalize(c.kind, c.read(self.f, self.d))

    def changed(self, key: str) -> bool:
        c = CARD_BY_KEY[key]
        return key in self.overrides or (c.derive is not None and any(self.changed(k) for k in c.inputs))

    def value(self, key: str) -> Any:
        c = CARD_BY_KEY[key]
        if key in self.overrides:
            return self.overrides[key]
        if c.derive is not None and any(self.changed(k) for k in c.inputs):
            return c.derive(self.value, self.f, self.d)
        return self.base(key)

    def effective(self) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """Copies of the fund row and investor row with the changed values written in, as `effectiveCard` does."""
        ef, ed = dict(self.f), dict(self.d)
        for c in CARD:
            if c.writes and self.changed(c.key):
                v = self.value(c.key)
                for target, field in c.writes:
                    (ef if target == "f" else ed)[field] = v
                if c.key == "organized_outside_us" and v is not None:
                    ef["domicile_source"] = answers.SOURCE_USER
                    ef["domicile_label"] = answers.ANSWER_LABELS["domicile_user"]
        return ef, ed


# ── Words for a value, with its currency, for the Choose row ─────────────────────────────────────────────────────────────
def show_value(kind: str, value: Any, currency: Optional[str]) -> str:
    if value is None:
        return "no value"
    if kind == MONEY:
        text = "{:,.2f}".format(value).rstrip("0").rstrip(".")
        return "%s %s" % (currency, text) if currency else "%s (no currency on file)" % text
    if kind == COUNT:
        return "{:,}".format(int(value))
    if kind == YESNO:
        return "Yes" if value else "No"
    return str(value)


# ── The file the guide saves and the build reads ────────────────────────────────────────────────────────────────────────
def spec() -> Dict[str, Any]:
    """What the guide needs of this module: the file's format, key names and words."""
    return {"kind": FILE_KIND, "format_version": FORMAT_VERSION, "keys": KEYS, "file_name": FILE_NAME,
            "firm_edits_id": FIRM_EDITS_ID, "firm_keys": list(FIRM_KEYS), "q11_key": Q11_KEY,
            "lp_country": LP_COUNTRY, "lp_nav": LP_NAV, "lp_nav_min": LP_NAV_MIN, "lp_nav_negative": LP_NAV_NEGATIVE,
            "lp_countries": {"list": fund_domicile.investor_countries(), "refusal": fund_domicile.INVESTOR_COUNTRY_REFUSAL},
            "labels": {"earlier": EARLIER_LABEL, "earlier_last_year": EARLIER_LAST_YEAR_LABEL, "save": SAVE_LABEL, "banner": BANNER_TEMPLATE, "conflict": CONFLICT_TEXT, "saved": SAVED_STATUS, "viewer_saved": VIEWER_SAVED_STATUS, "blocked": SAVE_BLOCKED,
                       "lp_country": LP_COUNTRY_LABEL, "lp_nav": LP_NAV_LABEL}}


def earlier_label(data: Dict[str, Any]) -> str:
    """What a value the saved file supplied is called: last year's file says so."""
    return EARLIER_LAST_YEAR_LABEL if (data.get("saved_answers") or {}).get("last_year") else EARLIER_LABEL


def attach_spec(data: Dict[str, Any]) -> None:
    data["saved_answers_spec"] = spec()


def firm_id_of(funds: List[Dict[str, Any]]) -> Optional[str]:
    """The one firm id Query 1 gave every fund, as text; None when it gave none or gave two."""
    ids = {str(f["firm_id"]) for f in funds if f.get("firm_id") not in (None, "")}
    return ids.pop() if len(ids) == 1 else None


def build_stamp(data: Dict[str, Any], now: Optional[datetime] = None) -> Dict[str, str]:
    """The Carta build the saved file refers to: when it was made, and a short id of the figures it holds."""
    figures = json.dumps([data.get("funds"), data.get("investor_demographics")], sort_keys=True, default=str)
    stamp = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"built_at": stamp, "build_id": hashlib.sha256(figures.encode("utf-8")).hexdigest()[:12]}


def normalise_name(name: Any) -> str:
    return " ".join(unicodedata.normalize("NFKC", _text(name)).casefold().split())


def _year(date: str) -> int:
    return int(date[:4])


def load(path: str) -> Dict[str, Any]:
    """Read a saved answers file: its size, JSON and shape. Raises SavedAnswersError."""
    try:
        with open(path, "rb") as fh:
            raw = fh.read(MAX_BYTES + 1)
    except OSError as exc:
        raise SavedAnswersError(MESSAGES["unreadable"].format(why=exc.strerror or "the file is missing"))
    if len(raw) > MAX_BYTES:
        raise SavedAnswersError(MESSAGES["too_large"].format(limit=MAX_BYTES))
    try:
        saved = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise SavedAnswersError(MESSAGES["not_json"])
    if not isinstance(saved, dict) or saved.get(K["kind"]) != FILE_KIND:
        raise SavedAnswersError(MESSAGES["not_answers"])
    return saved


def _shape(saved: Dict[str, Any], key: str, kind: type) -> Any:
    v = saved.get(K[key])
    if not isinstance(v, kind) or isinstance(v, bool):
        raise SavedAnswersError(MESSAGES["shape"].format(key=K[key]))
    return v


def check_header(saved: Dict[str, Any], firm_id: Optional[str], reporting_date: str) -> bool:
    """Refuse a file that is not this firm's or for a date other than this build's or last year's. True for last year's."""
    version = saved.get(K["format_version"])
    if version != FORMAT_VERSION or isinstance(version, bool):
        raise SavedAnswersError(MESSAGES["version"].format(found=version))
    if firm_id is None:
        raise SavedAnswersError(MESSAGES["no_firm"])
    found = saved.get(K["firm_id"])
    if not isinstance(found, str) or found != firm_id:
        raise SavedAnswersError(MESSAGES["firm"].format(found=found, expected=firm_id))
    then = saved.get(K["reporting_date"])
    if not isinstance(then, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", then, re.ASCII):
        raise SavedAnswersError(MESSAGES["bad_date"])
    if then == reporting_date:
        return False
    if _year(then) == _year(reporting_date) - 1:
        return True
    raise SavedAnswersError(MESSAGES["date"].format(found=then, expected=reporting_date))


def _match_funds(saved_funds: List[Any], funds: List[Dict[str, Any]]) -> Dict[int, Dict[str, Any]]:
    """{index in `funds`: the saved fund's entry}: by fund id, then by exact normalised name when only one fund of this
    build and one entry of the file carry that name. An entry or fund is used once."""
    by_id = {str(f.get("fund_uuid")): i for i, f in enumerate(funds) if f.get("fund_uuid")}
    names = {}  # type: Dict[str, List[int]]
    for i, f in enumerate(funds):
        names.setdefault(normalise_name(f.get("fund_name")), []).append(i)
    entries = [e for e in saved_funds if isinstance(e, dict)]
    name_counts = {}  # type: Dict[str, int]
    for e in entries:
        name_counts[normalise_name(e.get(K["fund_name"]))] = name_counts.get(normalise_name(e.get(K["fund_name"])), 0) + 1
    matched = {}  # type: Dict[int, Dict[str, Any]]
    left = []  # type: List[Dict[str, Any]]
    for e in entries:
        i = by_id.get(str(e.get(K["fund_id"])))
        if i is not None and i not in matched:
            matched[i] = e
        else:
            left.append(e)
    for e in left:
        n = normalise_name(e.get(K["fund_name"]))
        hits = [i for i in names.get(n, []) if i not in matched]
        if n and len(hits) == 1 and len(names.get(n, [])) == 1 and name_counts.get(n) == 1:
            matched[hits[0]] = e
    return matched


def _strings(v: Any) -> List[str]:
    return [a for a in v if isinstance(a, str)] if isinstance(v, list) else []


def _remap(action_id: str, old: Any, new: str) -> str:
    """An action id names its fund by id in its second part; a fund matched by name carries this build's id instead."""
    parts = action_id.split("|")
    if len(parts) > 1 and parts[1] == _text(old):
        parts[1] = new
    return "|".join(parts)


def _entry(v: Any) -> Optional[Tuple[Any, Any]]:
    """(value, carta_value) of an override entry, None when it is not one."""
    if not isinstance(v, dict) or K["value"] not in v or K["carta_value"] not in v:
        return None
    return v[K["value"]], v[K["carta_value"]]


class _Counts:
    def __init__(self) -> None:
        self.applied = self.reviewed = self.actions = self.conflicts = self.ignored = 0
        self.same_as_carta = self.stale_ticks = self.unmatched_funds = 0


def _read_card(key: str, value: Any) -> Tuple[bool, Any]:
    c = CARD_BY_KEY[key]
    ok, v = PARSERS[c.kind](value)
    return ok, v


def _apply_fund(fund: Dict[str, Any], d: Dict[str, Any], entry: Dict[str, Any], rows: List[Dict[str, Any]], era: bool,
                last_year: bool, counts: _Counts, method: str, out: Dict[str, Any]) -> None:
    uuid = fund["fund_uuid"]
    saved = entry.get(K["overrides"])
    saved = saved if isinstance(saved, dict) else {}
    typed = set(typed_keys(era))
    row_text = {r["id"]: _text(r.get("prefill")) for r in rows if r.get("id") is not None and r.get("prefill") is not None}
    row_label = {r["id"]: "%s %s" % (r.get("q"), r.get("label")) for r in rows if r.get("id") is not None}
    card, text_keys = {}, {}  # type: Dict[str, Tuple[Any, Any]], Dict[str, Tuple[Any, Any]]
    for key, raw in saved.items():
        pair = _entry(raw)
        if pair is None:
            counts.ignored += 1
        elif key in typed:
            ok, value = _read_card(key, pair[0])
            ok_then, then = _read_card(key, pair[1])
            if ok and ok_then:
                card[key] = (value, then)
            else:
                counts.ignored += 1
        elif key in row_text or key == Q11_KEY:
            if isinstance(pair[0], str) and len(pair[0]) <= MAX_TEXT and (pair[1] is None or isinstance(pair[1], str)):
                text_keys[key] = (pair[0], _text(pair[1]))
            else:
                counts.ignored += 1
        else:
            counts.ignored += 1
    # Card values first: Q11's default text follows them.
    accepted = {}  # type: Dict[str, Any]
    for key, (value, then) in card.items():
        c = CARD_BY_KEY[key]
        now = Fund(fund, d, {}).base(key)
        if same_value(c.kind, value, now):
            counts.same_as_carta += 1
        elif not same_value(c.kind, then, now):
            counts.conflicts += 1
            out["conflicts"].append({"fund_uuid": uuid, "key": key, "label": CARD_LABELS[key], "value": value,
                                     "carta_then": then, "carta_now": now, "text": show_value(c.kind, value, fund.get("reporting_currency")),
                                     "carta_text": show_value(c.kind, now, fund.get("reporting_currency"))})
        else:
            accepted[key] = value
            counts.applied += 1
            out["applied"].append({"fund_uuid": uuid, "key": key, "value": value, "carta_value": now})
    ef, ed = Fund(fund, d, accepted).effective()
    for key, (value, then) in text_keys.items():
        if key == Q11_KEY:
            figure = prior_filing.q11_figures(ef)[method]
            ok_then, then_amount = parse_money(then)
            ok_value, _ = parse_money(value)
            if not ok_value or not ok_then:
                counts.ignored += 1
            elif value.strip() == "":
                counts.ignored += 1
            elif not same_value(MONEY, then_amount, figure):
                counts.conflicts += 1
                out["conflicts"].append({"fund_uuid": uuid, "key": key, "label": Q11_LABEL, "value": value,
                                         "carta_then": then, "carta_now": figure, "text": value.strip(), "carta_text": show_value(MONEY, figure, fund.get("reporting_currency"))})
            else:
                counts.applied += 1
                out["applied"].append({"fund_uuid": uuid, "key": key, "value": value, "carta_value": then})
            continue
        now = row_text[key]
        if value.strip() == now.strip():
            counts.same_as_carta += 1
        elif then.strip() != now.strip():
            counts.conflicts += 1
            out["conflicts"].append({"fund_uuid": uuid, "key": key, "label": row_label[key], "value": value,
                                     "carta_then": then, "carta_now": now, "text": value.strip() or "no value", "carta_text": now.strip() or "no value"})
        else:
            counts.applied += 1
            out["applied"].append({"fund_uuid": uuid, "key": key, "value": value, "carta_value": now})
    reviewed = entry.get(K["reviewed"])
    reviewed = reviewed if isinstance(reviewed, dict) else {}
    if last_year:
        counts.stale_ticks += len(reviewed)
        return
    for row_id, raw in reviewed.items():
        pair = raw.get(K["carta_value"]) if isinstance(raw, dict) else None
        if row_id not in row_text or not isinstance(pair, str):
            counts.ignored += 1
        elif pair.strip() != row_text[row_id].strip() or any(a["fund_uuid"] == uuid and a["key"] == row_id for a in out["applied"]):
            counts.stale_ticks += 1
        else:
            counts.reviewed += 1
            out["reviewed"].append({"fund_uuid": uuid, "row_id": row_id})


def non_discretionary_key(name: str, currency: Optional[str]) -> str:
    return name + CURRENCY_KEY_SEPARATOR + (currency or "")


def non_discretionary_in_range(typed: Any, total: float) -> bool:
    """Whether a typed figure lies between 0 and the total. A total is a sum of floats and a saved figure is kept to
    cents, so the total counts to the cent."""
    return isinstance(typed, (int, float)) and 0 <= typed and _round2(typed) <= _round2(total)


def usable_non_discretionary(typed: Any, total: float) -> float:
    """The non-discretionary figure Item 5.F uses: what was typed when it is between 0 and the total, else 0."""
    return min(typed, total) if non_discretionary_in_range(typed, total) else 0


def non_discretionary_typed(data: Dict[str, Any], currency: Optional[str]) -> Tuple[float, int]:
    """The amount and account count saved for a currency's Item 5.F, as typed; 0 and 0 when the file has none."""
    saved = overrides_of(data, FIRM_EDITS_ID)
    return (saved.get(non_discretionary_key(NON_DISCRETIONARY_AMOUNT, currency), 0),
            saved.get(non_discretionary_key(NON_DISCRETIONARY_ACCOUNTS, currency), 0))


def _firm_reader(key: str, currencies: set, era: bool) -> Optional[Callable[[Any], Read]]:
    """How a firm key's text is read, or None when this build has no box for it."""
    if key in FIRM_KEYS:
        return parse_count
    name, _, currency = key.partition(CURRENCY_KEY_SEPARATOR)
    if era or name not in NON_DISCRETIONARY_NAMES or (currency or None) not in currencies:
        return None
    return parse_money if name == NON_DISCRETIONARY_AMOUNT else parse_count


def lp_country_key(partner_id: Any) -> str:
    return LP_COUNTRY + CURRENCY_KEY_SEPARATOR + str(partner_id)


def lp_nav_key(partner_id: Any, currency: Optional[str]) -> str:
    return LP_NAV + CURRENCY_KEY_SEPARATOR + str(partner_id) + CURRENCY_KEY_SEPARATOR + (currency or "")


def parse_lp_nav(v: Any) -> Read:
    """A typed LP NAV: an amount of at least LP_NAV_MIN; blank is no value."""
    ok, value = parse_money(v)
    return (ok and (value is None or value >= LP_NAV_MIN)), value


def _lp_index(data: Dict[str, Any]) -> Dict[Any, Any]:
    """Carta's value now for each investor edit key the build has a box for: {key: (name, country or amount, currency)}."""
    index = {}  # type: Dict[Any, Any]
    for row in data.get("lp_detail") or []:
        name, currency = str(row.get("partner_name") or "").strip(), prior_filing.norm_currency(row.get("reporting_currency"))
        index.setdefault(lp_country_key(row.get("partner_id")), (name, row.get("firm_partner_country") or None, None))
        ok, nav = parse_money(row.get("lp_nav"))
        index[lp_nav_key(row.get("partner_id"), currency)] = (name, nav if ok else None, currency)
    return index


def _apply_investor(key: str, raw: Any, lp: Dict[Any, Any], counts: _Counts, out: Dict[str, Any]) -> None:
    """One investor edit of a saved file: applied, equal to Carta's value now, a Choose row (Carta's value changed since),
    or ignored (an investor this build has no box for, or text that cannot be read)."""
    pair, built = _entry(raw), lp.get(key)
    country = key.startswith(LP_COUNTRY + CURRENCY_KEY_SEPARATOR)
    if pair is None or built is None:
        counts.ignored += 1
        return
    name, now, currency = built
    if country:
        # Carta's country is hand-entered text ("USA"), so it is compared as text, never as a listed country.
        value, then = fund_domicile.investor_country(pair[0]), _text(pair[1]).strip() or None
        ok, same = value is not None, (lambda a, b: _text(a).strip().casefold() == _text(b).strip().casefold())
        label, shown = LP_COUNTRY_LABEL.format(name=name), lambda x: x or NO_COUNTRY_TEXT
    else:
        (ok_value, value), (ok_then, then) = parse_lp_nav(pair[0]), parse_money(pair[1])
        ok, same = ok_value and ok_then and value is not None, (lambda a, b: same_value(MONEY, a, b))
        label, shown = LP_NAV_LABEL.format(name=name), (lambda x: show_value(MONEY, x, currency))
    if not ok:
        counts.ignored += 1
    elif same(value, now):
        counts.same_as_carta += 1
    elif not same(then, now):
        counts.conflicts += 1
        out["conflicts"].append({"fund_uuid": FIRM_EDITS_ID, "key": key, "label": label, "value": value, "carta_then": then,
                                 "carta_now": now, "text": shown(value), "carta_text": shown(now)})
    else:
        counts.applied += 1
        out["applied"].append({"fund_uuid": FIRM_EDITS_ID, "key": key, "value": value, "carta_value": now})


def _firm_overrides(saved: Dict[str, Any], counts: _Counts, out: Dict[str, Any], last_year: bool,
                    currencies: set, era: bool, lp: Optional[Dict[Any, Any]] = None) -> None:
    firm = saved.get(K["firm"])
    firm = firm if isinstance(firm, dict) else {}
    overrides = firm.get(K["overrides"])
    for key, raw in (overrides.items() if isinstance(overrides, dict) else []):
        if key.partition(CURRENCY_KEY_SEPARATOR)[0] in (LP_COUNTRY, LP_NAV) and not era:
            _apply_investor(key, raw, lp or {}, counts, out)
            continue
        pair = _entry(raw)
        read = _firm_reader(key, currencies, era)
        ok, value = read(pair[0]) if pair and read else (False, None)
        if read and ok and value is not None:
            counts.applied += 1
            out["applied"].append({"fund_uuid": FIRM_EDITS_ID, "key": key, "value": value, "carta_value": None})
        else:
            counts.ignored += 1
    method = firm.get(K["q11_method"])
    pair = _entry(method)
    if pair and pair[0] in (prior_filing.GROSS_ONLY, prior_filing.GROSS_PLUS_UNCALLED):
        out["q11_method"] = pair[0]
        counts.applied += 1
    elif method is not None:
        counts.ignored += 1


def apply(data: Dict[str, Any], saved: Dict[str, Any], file_name: str, q11_flag_given: bool = False) -> None:
    """Check `saved` against the built `data` and write the result into `data["saved_answers"]`. Run it after
    `schedule_d_answers.attach` and before `actions.attach`. Raises SavedAnswersError."""
    funds = data.get("funds") or []
    firm_id = data.get("firm_id")
    reporting_date = str(data.get("reporting_date") or "")
    last_year = check_header(saved, firm_id, reporting_date)
    saved_funds = _shape(saved, "funds", list)
    counts = _Counts()
    out = {"file_name": file_name, "reporting_date_then": saved[K["reporting_date"]], "last_year": last_year,
           "applied": [], "reviewed": [], "conflicts": [], "actions_done": [], "q11_method": None,
           "carried": []}  # type: Dict[str, Any]
    era = data.get("adviser_type") == "era"
    method = data.get("gross_method") or prior_filing.GROSS_PLUS_UNCALLED
    _firm_overrides(saved, counts, out, last_year, {prior_filing.norm_currency(f.get("reporting_currency")) for f in funds}, era,
                    _lp_index(data))
    if out["q11_method"] and q11_flag_given:
        out["q11_method"] = None
        counts.applied -= 1
        counts.ignored += 1
    method = out["q11_method"] or method
    matched = _match_funds(saved_funds, funds)
    counts.unmatched_funds = len([e for e in saved_funds if isinstance(e, dict)]) - len(matched)
    demos = data.get("investor_demographics") or {}
    by_fund = (data.get("schedule_d_answers") or {}).get("by_fund") or {}
    ticks = []  # type: List[str]
    for i, entry in matched.items():
        fund = funds[i]
        _apply_fund(fund, demos.get(fund["fund_uuid"]) or {}, entry, by_fund.get(fund["fund_uuid"]) or [], era, last_year,
                    counts, method, out)
        ticks += [_remap(a, entry.get(K["fund_id"]), fund["fund_uuid"]) for a in _strings(entry.get(K["actions_done"]))]
        if last_year and any(a["fund_uuid"] == fund["fund_uuid"] for a in out["applied"]):
            out["carried"].append(fund["fund_uuid"])
    firm = saved.get(K["firm"])
    ticks += _strings(firm.get(K["actions_done"]) if isinstance(firm, dict) else None)
    if last_year and (out["q11_method"] or any(a["fund_uuid"] == FIRM_EDITS_ID for a in out["applied"])):
        out["carried"].append(FIRM_EDITS_ID)
    out["pending_ticks"] = [] if last_year else ticks
    if last_year:
        counts.stale_ticks += len(ticks)
    out["counts"] = {k: v for k, v in vars(counts).items()}
    out["summary"] = summary_text(out)
    data["saved_answers"] = out


def summary_text(block: Dict[str, Any], actions: bool = True) -> str:
    """The counts sentence. `actions=False` (the Excel file) has no Actions list and no Confirm button, so it leaves out the
    counts that exist only there: ticked actions, answers to choose because Carta's value changed, and ticks not carried. It keeps
    applied, confirmed as reviewed (the Per-Fund Detail sheet marks those rows Reviewed), now match Carta, ignored and funds not
    in this build. When some answers are to choose it adds EXCEL_CONFLICT_NOTE, and for a last-year file it ends with the
    sentence that points at the guide's Actions tab."""
    c = block["counts"]
    parts = ["%d answer%s applied" % (c["applied"], "" if c["applied"] == 1 else "s")]
    if c["reviewed"]:
        parts.append("%d confirmed as reviewed" % c["reviewed"])
    if actions and c["actions"]:
        parts.append("%d action%s ticked" % (c["actions"], "" if c["actions"] == 1 else "s"))
    if actions and c["conflicts"]:
        parts.append("%d to choose because Carta's value changed" % c["conflicts"])
    if c["same_as_carta"]:
        parts.append("%d now match Carta" % c["same_as_carta"])
    if actions and c["stale_ticks"]:
        parts.append("%d tick%s not carried" % (c["stale_ticks"], "" if c["stale_ticks"] == 1 else "s"))
    if c["ignored"]:
        parts.append("%d unknown or unreadable entr%s ignored" % (c["ignored"], "y" if c["ignored"] == 1 else "ies"))
    if c["unmatched_funds"]:
        parts.append("%d fund%s in the file not in this build" % (c["unmatched_funds"], "" if c["unmatched_funds"] == 1 else "s"))
    text = ", ".join(parts) + "."
    if not actions and c["conflicts"]:
        text += " " + EXCEL_CONFLICT_NOTE
    if not block["last_year"]:
        return text
    return text + " " + (LAST_YEAR_BANNER if actions else LAST_YEAR_EXCEL_NOTE).format(then=block["reporting_date_then"])


def attach_action_ticks(data: Dict[str, Any]) -> None:
    """Keep the saved ticks that name an action in this build's list (run after `actions.attach`). An id carries the
    fund id of the build it was made in; a fund matched by name gets its own."""
    block = data.get("saved_answers")
    if not isinstance(block, dict):
        return
    items = (data.get("actions") or {}).get("items") or []
    ids = {i["id"] for i in items}
    pending = block.pop("pending_ticks", [])
    keep = []
    # A row shared by several funds is closed by a tick saved on its own id, or by ticks saved on every per-fund id it replaces.
    for i in items:
        replaced = i.get("replaces")
        if replaced and i["id"] not in pending and all(r in pending for r in replaced):
            keep.append(i["id"])
    covered = {r for i in items if i.get("replaces") and i["id"] in keep for r in i["replaces"]}
    for a in pending:
        if a in covered:
            continue
        if a in ids and a not in keep:
            keep.append(a)
        elif a not in ids:
            block["counts"]["ignored"] += 1
    block["actions_done"] = keep
    block["counts"]["actions"] = len(keep)
    block["summary"] = summary_text(block)


def marks(data: Dict[str, Any]) -> Dict[Tuple[str, str], Any]:
    """{(fund id, key): Carta's value now} for every answer the build applied, for the Excel notes."""
    block = data.get("saved_answers") or {}
    return {(a["fund_uuid"], a["key"]): a["carta_value"] for a in block.get("applied") or []}


def investor_edits(data: Dict[str, Any]) -> Tuple[Dict[str, Tuple[str, Any]], Dict[Tuple[str, str], Tuple[float, Any]]]:
    """The investor edits the build applied, for the Excel Investor List: ({partner id: (country, Carta's country)},
    {(partner id, currency code): (LP NAV, Carta's LP NAV)}). The code is empty for a fund with no currency on file."""
    countries, navs = {}, {}  # type: Dict[str, Tuple[str, Any]], Dict[Tuple[str, str], Tuple[float, Any]]
    for a in (data.get("saved_answers") or {}).get("applied") or []:
        if a.get("fund_uuid") != FIRM_EDITS_ID:
            continue
        kind, _, rest = str(a["key"]).partition(CURRENCY_KEY_SEPARATOR)
        if kind == LP_COUNTRY:
            countries[rest] = (a["value"], a["carta_value"])
        elif kind == LP_NAV:
            partner, _, currency = rest.rpartition(CURRENCY_KEY_SEPARATOR)
            navs[(partner, currency)] = (a["value"], a["carta_value"])
    return countries, navs


def overrides_of(data: Dict[str, Any], fund_uuid: str) -> Dict[str, Any]:
    block = data.get("saved_answers") or {}
    return {a["key"]: a["value"] for a in block.get("applied") or [] if a["fund_uuid"] == fund_uuid}


def effective(data: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    """The funds and investor rows with the saved answers written in, for the Excel file. The data is not changed."""
    funds, demos = [], {}  # type: List[Dict[str, Any]], Dict[str, Dict[str, Any]]
    source_demos = data.get("investor_demographics") or {}
    for f in data.get("funds") or []:
        uuid = f.get("fund_uuid")
        d = source_demos.get(uuid) or {} if uuid else {}
        over = {k: v for k, v in overrides_of(data, uuid).items() if k in CARD_BY_KEY} if uuid else {}
        ef, ed = Fund(f, d, over).effective() if over else (copy.copy(f), copy.copy(d))
        for total, parts in SUMMED_TOTALS.items():
            if any(p in over for p in parts):
                ef[total] = moved_total(f, ef, total, parts, over)
        funds.append(ef)
        if uuid:
            demos[uuid] = ed
    return funds, demos


# The Excel file's Per-Fund Detail shows a total column beside the LP and GP parts the card edits. Carta's total may hold
# more than its listed parts (Query 1 has no GP inception-to-date distributions), so a total moves by exactly the amount
# its edited parts moved and is never rebuilt as their sum.
SUMMED_TOTALS = {"annual_subscriptions": ("annual_lp_subscriptions", "annual_gp_subscriptions"),
                 "annual_distributions": ("annual_lp_distributions", "annual_gp_distributions"),
                 "contributions_since_inception": ("lp_contributions_since_inception", "gp_contributions_since_inception"),
                 "distributions_since_inception": ("lp_distributions_since_inception",)}


def moved_total(f: Dict[str, Any], ef: Dict[str, Any], total: str, parts: Tuple[str, ...], edited: Dict[str, Any]) -> Optional[float]:
    """The total after its edited parts moved: Carta's total plus what each edited part changed by (a missing part is 0);
    with no Carta total, the sum of the parts as they are now."""
    carta = to_number(f.get(total))
    if carta is None:
        return _sum_known([to_number(ef.get(p)) for p in parts])
    return carta + sum((to_number(ef.get(p)) or 0) - (to_number(f.get(p)) or 0) for p in parts if p in edited)


def flipped_q2(fund: Dict[str, Any]) -> Dict[str, Any]:
    """Q2's row for a fund whose organized-outside-the-US answer the user changed: the record's state or country no longer
    fits, so the box starts empty with the words for the new answer, as the guide's `answerRows` writes it. `fund` is the
    fund with the user's answer written in (`Fund.effective`)."""
    return answers._q2(dict(fund, domicile_value=""))


def reviewed_rows(data: Dict[str, Any]) -> set:
    """{(fund id, row id)} of the answers the user confirmed as reviewed in the saved file."""
    return {(r["fund_uuid"], r["row_id"]) for r in (data.get("saved_answers") or {}).get("reviewed") or []}


def done_action_ids(data: Dict[str, Any]) -> set:
    """The ids of the actions the saved answers close: ticked ones, the rows whose answer the user entered or reviewed,
    and the Q11 method row once a same-year file saved a method (last year's pick never confirms this year's). The build's
    open count leaves them out and the guide shows them Done."""
    block = data.get("saved_answers") or {}
    ids = set(block.get("actions_done") or [])
    answered = {(a["fund_uuid"], a["key"]) for a in block.get("applied") or []} | reviewed_rows(data)
    for i in (data.get("actions") or {}).get("items") or []:
        funds = i.get("answer_funds") or [i.get("fund_uuid")]  # a row shared by several funds closes once each has its answer
        if i.get("closes_with") == "answer" and all((u, i.get("answer_id")) in answered for u in funds):
            ids.add(i["id"])
        elif i.get("closes_with") == "q11_method" and block.get("q11_method") and not block.get("last_year"):
            ids.add(i["id"])
    return ids
