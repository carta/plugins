# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Checks on the figures in the data file, written once and shown by both the guide and the Excel file.

`attach` writes `checks` into the data file: a list of warnings (one table in each file, and a banner on the
fund card a warning belongs to) and the asset composition reconciliation. The guide and the Excel file show the
text as it is, so the wording lives here and nowhere else. Every amount is in its fund's own currency, labelled
with it, and nothing is added across currencies.

A check never changes a figure. It tells the user what to look at before filing.
"""
import math
import re
from typing import Any, Dict, List, Optional, Tuple

from form_adv_ledger_gate import LEDGER_KEYS
from prior_filing import (GROSS_ONLY, GROSS_PLUS_UNCALLED, NO_CURRENCY_LABEL, Q11_FIGURE_KEY, currency_sort_key, format_amount, norm_currency, to_number)
from sec_adviser_lookup import distinctive_name, firm_core_name, normalize_fund

TITLE = "Data checks"
# The columns of the Data checks table in the guide and the Excel file.
TABLE_HEAD = ["Fund", "Issue", "Detail"]
ALL_FUNDS = "All funds"

# Asset composition: the six categories a position falls in, and the ledger value they are measured against.
ASSET_CATEGORY_KEYS = ("fmv_exchange_traded_equity", "fmv_private_equity", "fmv_pooled_investment_vehicles",
                       "fmv_digital_assets", "fmv_options_and_warrants", "fmv_other_alternatives")
# Positions that add up to less than this share of the ledger value (cost plus unrealized gain or loss) are warned about.
POSITIONS_VS_LEDGER_MIN = 0.90
# Funds named in the warning, biggest gap first; the Excel file lists every fund's positions against its ledger value.
WORST_GAP_FUNDS = 3
# The categories add up to more than the total by more than this many currency units: a position is counted twice.
OVERLAP_TOLERANCE = 1.0
# A fund's NAV within this many currency units of zero is "about zero".
NAV_ABOUT_ZERO = 1.0
CRYPTO_STRATEGY_CODE = "CRYPTO"
# LP records named like the firm, listed in the warning.
AFFILIATE_NAMES_SHOWN = 5

# The Issue cell of each check, one label per check code. The comparison with a filing (`filing_checks.CODES`) is labelled
# here too, so every row of the table reads the same way.
CHECK_LABELS = {
    "negative_value": "Negative value",
    "nav_about_zero": "NAV about zero",
    "crypto_no_digital_assets": "Crypto, no digital assets",
    "categories_overlap": "Categories overlap",
    "no_data": "No data",
    "composition_gap": "Positions below %d%% of ledger" % round(POSITIONS_VS_LEDGER_MIN * 100),
    "affiliate_lp": "LP named like the firm",
    "filing_no_value": "No value, filing has one",
    "filing_firm_gap": "Q11 total vs filing",
    "filing_fund_gap": "Gross assets vs filing",
    "filing_own_funds": "Q13 vs filing",
    "filing_q14": "Q14 vs filing",
    "filing_item5": "Item 5 vs filing",
    "filing_other_adviser": "Funds under another adviser",
}
VALUES_SEP = "; "
NEGATIVE_FMV_NOTE = "counted in the asset composition as it stands"
CRYPTO_DETAIL = "Strategy is crypto, digital assets are zero; check how the fund's tokens are recorded"
OVERLAP_DETAIL = "Categories exceed the total by {amount}: a position is flagged twice; run Query 1 again"
GAP_DETAIL = "Positions {positions} vs ledger {ledger} (gap {gap}). Biggest gaps, share of ledger: {funds}"
GAP_FUND = "{name} {share} (gap {gap})"
# One statement of how many funds have no NAV and how many of those have no data at all. The guide's and the Excel file's
# Firm Overview banner both build from these pieces; the guide's script gets them in the data file (`no_nav_texts`) and
# counts with the same ledger keys, so no second copy of the words exists. The Data checks row for the funds with no data
# names them (`NO_DATA_DETAIL`).
# Where a fund with no NAV or no data still counts, for a registered adviser and for an exempt reporting adviser.
COUNTS_IN = {"registered": "Items 5.D and 5.F", "era": "Schedule D 7.B.(1)"}
NO_NAV_TEXTS = {
    "count": {"one": "{missing} of {total} funds has no NAV", "many": "{missing} of {total} funds have no NAV"},
    "empty": {"one": " ({empty} has no data at all)", "many": " ({empty} have no data at all)"},
    "tail": {"registered": {"one": "It still counts in {where}.",
                            "many": "They still count in {where}."},
             "era": {"one": "It still needs a {where} section.",
                     "many": "They still need a {where} section."}},
    "where": COUNTS_IN,
    "ledger_keys": list(LEDGER_KEYS),
}
NO_DATA_DETAIL = "{names}. Counts in {where}"
AFFILIATE_CHECK = "check related persons: Item 5.D, Q14"
AFFILIATE_DETAIL = "{names}; " + AFFILIATE_CHECK

# Words that make an issuer's name read like a fund and not an operating company. Q8(a) answers yes only when
# the pooled holdings' issuers look like funds; this is the one list.
_FUND_NAME = re.compile(
    r"\bl\.?\s?p\.?(?=\s|$|[,)])|\bl\.?\s?l\.?\s?p\.?(?=\s|$|[,)])"          # LP, L.P., LLP
    r"|\bllc\s*[-–—,]\s*series\b|\bseries\s+[\w.-]+\s*,?\s*(?:l\.?\s?l\.?\s?c\.?|llc)\b|\ba series of\b"
    r"|\bfunds?\b|\bpartners\b|\bpartnership\b|\bspv\b|\bsyndicate\b|\bfeeder\b|\bblocker\b|\bco-?invest\w*\b"
    r"|\b(?:master|opportunity|opportunities)\s+fund\b|\bventures\s+fund\b",
    re.I)


def looks_like_fund(name: Any) -> bool:
    """Does an issuer's name read like a fund: L.P., an LLC series, Fund, Partners, SPV and the like."""
    return bool(_FUND_NAME.search(str(name or "")))


def _num(value: Any) -> Optional[float]:
    return to_number(value)


def money(code: Optional[str], amount: float) -> str:
    """An amount with its currency: "EUR 1,234", "EUR -1,234"; with no currency set, "1,234 (no currency set)"."""
    text = format_amount(code, amount)
    return text if code else "%s (%s)" % (text, NO_CURRENCY_LABEL.lower())


def share_pct(part: float, whole: float) -> float:
    """The share in percent points, rounded down to one decimal: the floor of the exact share. A share under a threshold
    never shows at it, and a share at a threshold never shows under it. The quotient is rounded to six places first, because
    with cent amounts it can land a hair under the exact figure (990192.43 of 9901924.3 is 10%) and the floor would drop a tenth."""
    return math.floor(round(part * 1000 / whole, 6)) / 10


def _share_text(share: float) -> str:
    return "%.1f%%" % share


def _pct(part: float, whole: float) -> str:
    return _share_text(share_pct(part, whole))


def named(names: List[str], limit: int) -> str:
    """The first `limit` names, then "and N more"."""
    return ", ".join(names[:limit]) + (" and %d more" % (len(names) - limit) if len(names) > limit else "")


# Whether a filing read lists a fund (`filing_checks.pair_funds` decides). The words are said once for a list of funds, not
# beside each name.
IN_FILING = " in the filing"
LISTED, NOT_LISTED = "listed" + IN_FILING, "not listed" + IN_FILING
NOT_COMPARED = "Not compared with the filing"
NAMES_MAX = 8  # more funds than this are counted, not named


def names_by_listing(entries: List[Any], limit: int) -> str:
    """Fund names grouped by whether the filing lists them, the status said once per group: "Not listed in the filing: a, b.
    Listed: c, d". `entries` are (name, status) pairs. A fund with no status (no filing read, or a fund the filing was not
    compared with) is a plain list when no fund has one, otherwise it sits under "Not compared with the filing: e", so every
    name has a heading once any is shown. Each group stops after `limit` names with "and N more"."""
    groups = [(status, [n for n, st in entries if st == status]) for status in (NOT_LISTED, LISTED)]
    groups = [(status, names) for status, names in groups if names]
    plain = [n for n, st in entries if st not in (LISTED, NOT_LISTED)]
    if not groups:
        return named(plain, limit)
    parts = []
    for i, (status, names) in enumerate(groups):
        head = status.capitalize() if i == 0 else status[:-len(IN_FILING)].capitalize()
        parts.append("%s: %s" % (head, named(names, limit)))
    if plain:
        parts.append("%s: %s" % (NOT_COMPARED, named(plain, limit)))
    return ". ".join(parts)


def plural(count: int) -> str:
    """The "s" of a count: none for one."""
    return "" if count == 1 else "s"


def funds_count(n: int) -> str:
    return "%d fund%s" % (n, plural(n))


def _warning(code: str, fund: Optional[Dict[str, Any]], currency: Optional[str], headline: str, detail: str,
             who: Optional[str] = None) -> Dict[str, Any]:
    """One row of the Data checks table. `who` is the Fund cell: the fund's name, else `who`, else "All funds"; `label` is the
    Issue cell (`CHECK_LABELS`) and `cell` the Detail cell, the headline and the detail in one line. A comparison with a
    filing opens with a headline sentence; the other checks have none and give their figures as the detail."""
    fund = fund or {}
    return {"code": code, "fund_uuid": fund.get("fund_uuid"), "fund_name": fund.get("fund_name"), "currency": currency,
            "who": fund.get("fund_name") or who or ALL_FUNDS, "label": CHECK_LABELS[code], "headline": headline,
            "detail": detail, "cell": " ".join(t for t in (headline, detail) if t)}


def warning_text(warning: Dict[str, Any]) -> str:
    """A warning on one line, for the guide's Actions tab. A row names a fund and an item, never an investor, so the related-name
    LP warning gives its instruction without the LP names."""
    return "%s: %s" % (warning["label"], AFFILIATE_CHECK if warning["code"] == "affiliate_lp" else warning["cell"])


def held_through_own_funds(row: Dict[str, Any]) -> float:
    """What one fund holds in other funds of the firm: the sum of the position values the own-fund check found. It is the
    same measure as the fund's positions FMV; a fund with no linked position holds none."""
    return sum(_num(h.get("position_value")) or 0.0 for h in row.get("holds") or [])


def _held_by_fund(data: Dict[str, Any]) -> Dict[str, float]:
    block = data.get("own_funds")
    rows = block.get("funds") if isinstance(block, dict) else None
    out = {}  # type: Dict[str, float]
    for row in rows or []:
        amount = held_through_own_funds(row)
        if amount > 0 and row.get("fund_uuid"):
            out[row["fund_uuid"]] = amount
    return out


def is_era(data: Dict[str, Any]) -> bool:
    """An exempt reporting adviser's data file: `adviser_type` is "era"; absent or anything else is a registered adviser."""
    return str(data.get("adviser_type") or "").strip().lower() == "era"


# The fund values the negative-value check reads: (label, key, shown for an exempt reporting adviser). The guide reads the
# same list to run the check on a value typed into a fund card.
NEGATIVE_VALUE_FIELDS = [("Regulatory AUM", "regulatory_aum", False), ("Total gross assets", "total_gross_assets", True),
                         ("NAV", "net_asset_value", True), ("LP NAV", "lp_nav", True),
                         ("GP NAV", "gp_nav", True), ("Total active FMV", "total_active_fmv", False),
                         ("Q11 gross assets only", Q11_FIGURE_KEY[GROSS_ONLY], True),
                         ("Q11 gross assets + uncalled (unfunded) commitments", Q11_FIGURE_KEY[GROSS_PLUS_UNCALLED], True)]


def _negative_values(fund: Dict[str, Any], era: bool) -> List[List[Any]]:
    """[label, amount] for each fund value below zero. Regulatory AUM and asset composition are not shown for an ERA.
    Other assets is not listed: it holds contra-asset accounts (queries.md), so a negative balance there is normal; a
    negative total is caught by Total gross assets."""
    found = []
    for label, key, for_era in NEGATIVE_VALUE_FIELDS:
        n = _num(fund.get(key))
        if (for_era or not era) and n is not None and n < 0:
            found.append([label, n])
    return found


def _fund_warnings(fund: Dict[str, Any], era: bool) -> List[Dict[str, Any]]:
    code = norm_currency(fund.get("reporting_currency"))
    out = []  # type: List[Dict[str, Any]]
    negative = _negative_values(fund, era)
    if negative:
        detail = VALUES_SEP.join("%s %s" % (label, money(code, n)) for label, n in negative)
        if any(label == "Total active FMV" for label, _ in negative):
            detail += VALUES_SEP + NEGATIVE_FMV_NOTE
        out.append(_warning("negative_value", fund, code, "", detail))
    nav = _num(fund.get("net_asset_value"))
    investors = _num(fund.get("total_beneficial_owners")) or 0
    if nav is not None and abs(nav) <= NAV_ABOUT_ZERO and investors > 0:
        out.append(_warning("nav_about_zero", fund, code, "", "%s; %d investor%s" % (
            money(code, nav), investors, plural(investors))))
    if not era and str(fund.get("investment_strategy_code") or "").strip().upper() == CRYPTO_STRATEGY_CODE:
        if not (_num(fund.get("fmv_digital_assets")) or 0):
            out.append(_warning("crypto_no_digital_assets", fund, code, "", CRYPTO_DETAIL))
    if not era:
        total = _num(fund.get("total_active_fmv"))
        categories = sum(_num(fund.get(k)) or 0.0 for k in ASSET_CATEGORY_KEYS)
        if total is not None and categories - total > OVERLAP_TOLERANCE:
            out.append(_warning("categories_overlap", fund, code, "", OVERLAP_DETAIL.format(
                amount=money(code, categories - total))))
    return out


def funds_without_data(funds: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The funds with no ledger value at all (no NAV row, no journal entries). Empty when no fund has one: that is the
    ledger gate's stop, not a fund to single out."""
    empty = [f for f in funds if all(f.get(k) in (None, "") for k in LEDGER_KEYS)]
    return [] if len(empty) == len(funds) else empty


def _no_nav_parts(funds: List[Dict[str, Any]]) -> Tuple[int, int]:
    missing = sum(1 for f in funds if f.get("net_asset_value") in (None, ""))
    return missing, len(funds_without_data(funds))


def no_nav_count_sentence(funds: List[Dict[str, Any]]) -> Optional[str]:
    """How many funds have no NAV, and of those how many have no data at all; None when every fund has a NAV."""
    missing, empty = _no_nav_parts(funds)
    if not missing:
        return None
    text = NO_NAV_TEXTS["count"]["one" if missing == 1 else "many"].format(missing=missing, total=len(funds))
    if empty:
        text += NO_NAV_TEXTS["empty"]["one" if empty == 1 else "many"].format(empty=empty)
    return text + "."


def no_nav_note(funds: List[Dict[str, Any]], era: bool = False) -> Optional[str]:
    """The Firm Overview banner in both files: the count sentence, then what the funds still mean for the filing."""
    sentence = no_nav_count_sentence(funds)
    if not sentence:
        return None
    missing, _ = _no_nav_parts(funds)
    kind = "era" if era else "registered"
    return "%s %s" % (sentence, NO_NAV_TEXTS["tail"][kind]["one" if missing == 1 else "many"].format(where=COUNTS_IN[kind]))


def _no_data_warning(funds: List[Dict[str, Any]], era: bool, listing: Dict[str, str]) -> List[Dict[str, Any]]:
    """`listing` says per fund uuid whether a filing read lists the fund (`filing_checks.LISTED`); empty without a filing."""
    empty = funds_without_data(funds)
    if not empty:
        return []
    names = names_by_listing([(str(f.get("fund_name") or f.get("fund_uuid")), listing.get(str(f.get("fund_uuid")))) for f in empty],
                            limit=len(empty))
    where = COUNTS_IN["era" if era else "registered"]
    return [_warning("no_data", None, None, "", NO_DATA_DETAIL.format(names=names, where=where), who=funds_count(len(empty)))]


def _composition_funds(funds: List[Dict[str, Any]], held: Dict[str, float]) -> List[Dict[str, Any]]:
    """Each fund's positions against its ledger value. A fund with no ledger value is left out; a fund with a ledger
    value and no positions at all compares as zero positions."""
    rows = []  # type: List[Dict[str, Any]]
    for fund in funds:
        ledger = _num(fund.get("fair_market_value"))
        if ledger is None:
            continue
        positions = _num(fund.get("total_active_fmv")) or 0.0
        ratio = positions / ledger if ledger > 0 else None
        rows.append({"fund_uuid": fund.get("fund_uuid"), "fund_name": fund.get("fund_name"),
                     "currency": norm_currency(fund.get("reporting_currency")), "positions_fmv": positions,
                     "ledger_fmv": ledger, "gap": ledger - positions, "ratio": ratio,
                     "share": None if ratio is None else share_pct(positions, ledger),
                     "below_threshold": ratio is not None and share_pct(positions, ledger) < POSITIONS_VS_LEDGER_MIN * 100,
                     "held_through_own_funds": held.get(fund.get("fund_uuid"), 0.0)})
    return rows


def _positions_sentence(row: Dict[str, Any], share: str = "") -> str:
    """Positions against the ledger value, for one fund or one currency's total, only when the positions fall below the
    threshold: an agreeing total needs no line. `share` follows the positions amount."""
    if not row["below_threshold"]:
        return ""
    cur = row["currency"]
    return "Positions add up to %s%s; the ledger value (cost plus unrealized gain or loss) is %s; the gap is %s." % (
        money(cur, row["positions_fmv"]), share, money(cur, row["ledger_fmv"]), money(cur, row["gap"]))


def fund_line(row: Dict[str, Any]) -> str:
    """The line shown under a fund's asset composition: the gap when positions fall short, then what is held through own
    funds. Empty when positions agree with the ledger value and nothing is held through own funds."""
    share = "" if row["ratio"] is None else " (%s of the ledger value)" % _pct(row["positions_fmv"], row["ledger_fmv"])
    cur = row["currency"]
    text = _positions_sentence(row, share)
    if row["held_through_own_funds"] > 0:
        text = (text + " " + held_line(cur, row["held_through_own_funds"])).strip()
    return text


def held_line(currency: Optional[str], amount: float) -> str:
    return "Includes %s held through your own funds, which the funds that hold them count again." % money(currency, amount)


def _currency_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    by = {}  # type: Dict[Optional[str], List[Dict[str, Any]]]
    for row in rows:
        by.setdefault(row["currency"], []).append(row)
    out = []
    for cur in sorted(by, key=currency_sort_key):
        group = by[cur]
        positions = sum(r["positions_fmv"] for r in group)
        ledger = sum(r["ledger_fmv"] for r in group)
        low = sorted((r for r in group if r["below_threshold"]), key=lambda r: -r["gap"])
        out.append({"currency": cur, "fund_count": len(group), "positions_fmv": positions, "ledger_fmv": ledger,
                    "gap": ledger - positions, "ratio": positions / ledger if ledger > 0 else None,
                    "held_through_own_funds": sum(r["held_through_own_funds"] for r in group),
                    "below_threshold": bool(low), "below_count": len(low), "below_funds": [
                        {"fund_name": r["fund_name"], "gap": r["gap"], "ratio": r["ratio"], "share": r["share"]} for r in low]})
    return out


def _gap_warning(row: Dict[str, Any]) -> Dict[str, Any]:
    cur = row["currency"]
    funds = [GAP_FUND.format(name=g["fund_name"], share=_share_text(g["share"]), gap=money(cur, g["gap"]))
             for g in row["below_funds"]]
    return _warning("composition_gap", None, cur, "", GAP_DETAIL.format(
        positions=money(cur, row["positions_fmv"]), ledger=money(cur, row["ledger_fmv"]), gap=money(cur, row["gap"]),
        funds=named(funds, WORST_GAP_FUNDS)), who=funds_count(row["below_count"]))


def _affiliate_warning(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """LP records that carry the firm's own name (an aggregator or affiliate LLC): not flagged as related persons."""
    core = firm_core_name(str(data.get("firm_name") or ""))
    if not distinctive_name(core):
        return []
    own = {normalize_fund(str(f.get("fund_name") or "")) for f in data.get("funds") or []}
    found = []  # type: List[str]
    for row in data.get("lp_detail") or []:
        name = str(row.get("partner_name") or "").strip()
        key = normalize_fund(name)
        if name and key not in own and (" " + core + " ") in (" " + key + " ") and name not in found:
            found.append(name)
    if not found:
        return []
    return [_warning("affiliate_lp", None, None, "", AFFILIATE_DETAIL.format(names=named(found, AFFILIATE_NAMES_SHOWN)))]


def build(data: Dict[str, Any]) -> Dict[str, Any]:
    funds = data.get("funds") or []
    era = is_era(data)
    warnings = []  # type: List[Dict[str, Any]]
    for fund in funds:
        warnings.extend(_fund_warnings(fund, era))
    filing = data.get("filing_checks") or {}
    warnings.extend(_no_data_warning(funds, era, filing.get("listing") or {}))
    composition = {"threshold": POSITIONS_VS_LEDGER_MIN, "funds": {}, "by_currency": []}  # type: Dict[str, Any]
    if not era:
        rows = _composition_funds(funds, _held_by_fund(data))
        composition["funds"] = {r["fund_uuid"]: dict(r, line=fund_line(r)) for r in rows if r["fund_uuid"]}
        composition["by_currency"] = _currency_rows(rows)
        for row in composition["by_currency"]:
            row["line"] = _positions_sentence(row)
            if row["held_through_own_funds"] > 0:
                row["held_line"] = held_line(row["currency"], row["held_through_own_funds"])
            if row["below_threshold"]:
                warnings.append(_gap_warning(row))
        warnings.extend(_affiliate_warning(data))
    warnings.extend(filing.get("warnings") or [])  # written by `filing_checks.attach`, which runs first
    return {"title": TITLE, "head": TABLE_HEAD, "warnings": warnings, "composition": composition,
            # The negative-value rule, for the guide to run on a value typed into a fund card.
            "negative_rule": {"label": CHECK_LABELS["negative_value"], "separator": VALUES_SEP,
                              "fields": [{"label": l, "key": k, "era": e} for l, k, e in NEGATIVE_VALUE_FIELDS]}}


def attach(data: Dict[str, Any]) -> None:
    """Write `checks` into the data file."""
    data["checks"] = build(data)
