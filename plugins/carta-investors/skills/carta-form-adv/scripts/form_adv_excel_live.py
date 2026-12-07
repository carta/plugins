# /// script
# requires-python = ">=3.9"
# ///
"""Pieces of the Form ADV workbook that make its figures live formulas over the Investor List sheet.

The Investor List holds one row per LP record. The investor counts, the LP NAV and the entity-type counts on the other
sheets are COUNTIFS / SUMIFS over its columns, so changing one row in Excel changes everything that depends on it.
This module holds what both the sheet writer (form_adv_excel_generator.py) and its tests share: the list's columns, the
ranges the formulas read, the country rule, and the same counts worked out in Python. The sheet writer writes a
formula only where that Python figure equals the number Carta gave; any other figure stays a Carta value.
"""
from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional

INVESTOR_LIST_SHEET = "Investor List"
# Rows the formulas read below the last LP record, so an investor added at the bottom is counted.
HEADROOM = 500

# The countries Form ADV counts as the United States (rule 203(m)-1 takes Regulation S's meaning, so the territories
# are in). The same names as the `NOT IN (...)` list in references/queries.md; a test compares the two.
US_COUNTRY_NAMES = (
    "US", "USA", "UNITED STATES", "UNITED STATES OF AMERICA", "U.S.", "U.S.A.", "UNITED STATES OF AMERICA (USA)",
    "PR", "PUERTO RICO", "GU", "GUAM", "AS", "AMERICAN SAMOA", "MP", "NORTHERN MARIANA ISLANDS",
    "VI", "U.S. VIRGIN ISLANDS", "US VIRGIN ISLANDS", "UNITED STATES VIRGIN ISLANDS",
    "VIRGIN ISLANDS (U.S.)", "VIRGIN ISLANDS (US)",
)
US_NAMES_HEADER = "Names counted as the United States"
# A country cell that holds one of these means no country on file.
NO_COUNTRY_MARKS = ("", "—")
# The entity buckets of Query 2 and Query 8, as the Investor type column and the Investor Demographics headers say them.
TYPE_LABELS = {
    "individual": "Individuals", "corporate": "Corporate/LLC", "trust_foundation": "Trust/Foundation",
    "pension_plan": "Pension/Retirement", "other_fund": "Fund Investors", "uncategorized": "Uncategorized",
}
# Query 2's count field for each residency key and for each entity bucket (the build's own-fund removal and the
# workbook's checks read the same names).
RESIDENCY_COUNT_FIELDS = {
    "us": "us_lp_investors", "non_us": "non_us_lp_investors", "no_country": "lp_investors_no_country_on_file"}
# Query 2's LP NAV field for each residency key.
RESIDENCY_NAV_FIELDS = {"us": "us_lp_nav", "non_us": "non_us_lp_nav", "no_country": "no_country_lp_nav"}
TYPE_FIELDS = {
    "individual": "individual_investors", "corporate": "corporate_investors", "trust_foundation": "trust_foundation_investors",
    "pension_plan": "pension_plan_investors", "other_fund": "fund_investors", "uncategorized": "uncategorized_investors"}
OWN_FUND_YES = "Yes"
OWN_FUND_NO = "No"
# The Investor List's Counted column: "No" marks an LP record left out of every count (left_out_records.py).
COUNTED_YES = "Yes"
COUNTED_NO = "No"

# (key, header, width) of the Investor List, in column order.
LIST_COLUMNS = [
    ("fund", "Fund", 34), ("currency", "Currency", 12), ("investor", "Investor", 36),
    ("country", "Country on file", 22), ("residency", "Residency", 20), ("type", "Investor type", 20),
    ("commitment", "LP commitment", 20), ("nav", "LP NAV", 20), ("own", "Own fund? (Yes/No)", 18),
    ("partner", "Carta investor ID", 18), ("counts_once", "Counts once for the firm", 18),
    ("q16", "Own fund: counts in Q16 as", 22), ("q16_basis", "Own fund: Q16 place is", 22),
    ("counted", "Counted (Yes/No)", 16), ("notes", "Notes", 48),
]
US_NAMES_COLUMN = len(LIST_COLUMNS) + 2


def _letter(index: int) -> str:
    from openpyxl.utils import get_column_letter  # not at the top: own_funds.py imports this module without openpyxl

    return get_column_letter(index)


def list_index(key: str) -> int:
    """The 1-based column of a list column on the Investor List."""
    return 1 + [k for k, _, _ in LIST_COLUMNS].index(key)


def list_column(key: str) -> str:
    return _letter(list_index(key))


def quote(text: str) -> str:
    """A string literal inside a formula."""
    return '"' + str(text).replace('"', '""') + '"'


def sheet_ref(sheet: str, address: str) -> str:
    return "'" + sheet.replace("'", "''") + "'!" + address


class ListRanges:
    """The Investor List ranges the formulas read, running past the last record by HEADROOM rows."""

    def __init__(self, records: int):
        self.last = records + 1 + HEADROOM

    def col(self, key: str) -> str:
        letter = list_column(key)
        return sheet_ref(INVESTOR_LIST_SHEET, f"${letter}$2:${letter}${self.last}")

    def us_names(self) -> str:
        letter = _letter(US_NAMES_COLUMN)
        return sheet_ref(INVESTOR_LIST_SHEET, f"${letter}$2:${letter}${1 + len(US_COUNTRY_NAMES)}")


def residency_key(country: Optional[str]) -> str:
    """us / non_us / no_country for a country cell: the rule the Residency column's formula follows."""
    text = str(country if country is not None else "").strip()
    if text in NO_COUNTRY_MARKS:
        return "no_country"
    return "us" if text.upper() in US_COUNTRY_NAMES else "non_us"


def key_is_usable(name: Any, names: List[str]) -> bool:
    """A fund name can match its Investor List rows by COUNTIFS when it has no wildcard character and no other fund
    shares it (COUNTIFS ignores case)."""
    text = str(name or "")
    return bool(text) and not any(ch in text for ch in "*?~") and sum(n.casefold() == text.casefold() for n in names) == 1


class Tally:
    """The counts the formulas return, worked out in Python from the same rows.

    `rows` are the list's records as dicts with fund, currency, residency (a key), type (a bucket key), nav, own (bool),
    partner and counted (bool; a record that is not counted adds to nothing)."""

    def __init__(self, rows: List[Dict[str, Any]]):
        self.fund_count = defaultdict(Counter)    # fund -> residency key -> LP records
        self.fund_nav = defaultdict(Counter)      # fund -> residency key -> NAV
        self.fund_types = defaultdict(Counter)    # fund -> bucket -> LP records
        self.fund_all_nav = Counter()             # fund -> NAV of every record, own funds too
        self.currency_nav = defaultdict(Counter)  # currency -> residency key -> NAV
        self.firm_count = Counter()               # residency key -> distinct investors
        seen = set()
        for r in rows:
            if not r.get("counted", True):
                continue
            nav = r["nav"] or 0
            self.fund_all_nav[r["fund"]] += nav
            if r["own"]:
                # An own fund's NAV counts in Q16 under the holding fund's domicile (own_funds.Q16_RULE).
                if r.get("q16"):
                    self.fund_nav[r["fund"]][r["q16"]] += nav
                    self.currency_nav[r["currency"]][r["q16"]] += nav
                continue
            self.fund_count[r["fund"]][r["residency"]] += 1
            self.fund_nav[r["fund"]][r["residency"]] += nav
            self.fund_types[r["fund"]][r["type"]] += 1
            self.currency_nav[r["currency"]][r["residency"]] += nav
            once = r["partner"] in (None, "") or r["partner"] not in seen
            seen.add(r["partner"])
            if once:
                self.firm_count[r["residency"]] += 1

    @staticmethod
    def share(part: float, other: float) -> Optional[float]:
        """Percent points: part over part + other, None when both are 0 (the formula shows a dash)."""
        whole = part + other
        return part / whole * 100 if whole else None
