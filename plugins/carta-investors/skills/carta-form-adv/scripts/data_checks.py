# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Checks on the figures in the data file, written once and shown by both the guide and the Excel file.

`attach` writes `checks` into the data file: a list of warnings (one block in each file, and a banner on the
fund card a warning belongs to) and the asset composition reconciliation. The guide and the Excel file show the
text as it is, so the wording lives here and nowhere else. Every amount is in its fund's own currency, labelled
with it, and nothing is added across currencies.

A check never changes a figure. It tells the user what to look at before filing.
"""
import math
import re
from typing import Any, Dict, List, Optional, Tuple

from form_adv_ledger_gate import LEDGER_KEYS
from prior_filing import NO_CURRENCY_LABEL, currency_sort_key, format_amount, norm_currency, to_number
from sec_adviser_lookup import distinctive_name, firm_core_name, normalize_fund

TITLE = "Data checks"
SUB = "Each amount is in its fund's own currency; Carta does not convert currencies, so nothing here is added across them."

# Asset composition: the six categories a position falls in, and the ledger value they are measured against.
ASSET_CATEGORY_KEYS = ("fmv_exchange_traded_equity", "fmv_private_equity", "fmv_pooled_investment_vehicles",
                       "fmv_digital_assets", "fmv_options_and_warrants", "fmv_other_alternatives")
# Positions that add up to less than this share of the ledger value (cost plus unrealized gain or loss) are warned about.
POSITIONS_VS_LEDGER_MIN = 0.90
# Funds named in the warning, biggest gap first.
WORST_GAP_FUNDS = 5
# The categories add up to more than the total by more than this many currency units: a position is counted twice.
OVERLAP_TOLERANCE = 1.0
# A fund's NAV within this many currency units of zero is "about zero".
NAV_ABOUT_ZERO = 1.0
CRYPTO_STRATEGY_CODE = "CRYPTO"
# Affiliate-named LP records listed in the note.
AFFILIATE_NAMES_SHOWN = 5

NEGATIVE_VALUE_NOTE = "A fund value below zero is probably a data error. Check it with your fund admin before filing."
NEGATIVE_FMV_NOTE = "It is included in the asset composition totals as it stands."
NAV_ZERO_NOTE = ("Check the fund's ledger and NAV for the reporting date with your fund admin; if the fund has been "
                 "wound down, this is expected.")
CRYPTO_NOTE = ("Carta types this fund's strategy as crypto, but no position is flagged as a digital asset, so the "
               "digital assets line shows zero. Check how the fund's tokens are recorded before you rely on it.")
OVERLAP_NOTE = ("The six categories add up to more than the total because a position is flagged in two categories. "
                "Run Query 1 again to count each position once.")
# One statement of how many funds have no NAV and how many of those have no data at all. The Data Checks warning, the
# guide's and the Excel file's Firm Overview banner all build from these pieces; the guide's script gets them in the data
# file (`no_nav_texts`) and counts with the same ledger keys, so no second copy of the words exists. The Actions row for
# the funds with no data is the warning's detail (`NO_DATA_DETAIL_*`).
NO_NAV_TEXTS = {
    "count": {"one": "{missing} of {total} funds has no NAV for the reporting date",
              "many": "{missing} of {total} funds have no NAV for the reporting date"},
    "empty": {"one": ", of which {empty} has no data at all", "many": ", of which {empty} have no data at all"},
    "tail": {"registered": {"one": "It still counts as an account in Item 5.F and a client in Item 5.D; remove any your firm does not advise.",
                            "many": "They still count as accounts in Item 5.F and clients in Item 5.D; remove any your firm does not advise."},
             "era": {"one": "It still needs a Schedule D 7.B.(1) section; remove any your firm does not advise.",
                     "many": "They still need a Schedule D 7.B.(1) section; remove any your firm does not advise."}},
    "ledger_keys": list(LEDGER_KEYS),
}
NO_DATA_DETAIL_ONE = ("Confirm this fund belongs in the filing (Carta has no data for it): {names}. It still counts in {where}. "
                      "Check that it was onboarded to Carta Fund Administration with data for this date, and remove it if "
                      "your firm does not advise it.")
NO_DATA_DETAIL_MANY = ("Confirm these {count} funds belong in the filing (Carta has no data for them): {names}. They still "
                       "count in {where}. Check that they were onboarded to Carta Fund Administration with data for this "
                       "date, and remove any your firm does not advise.")
AFFILIATE_NOTE = ("These LP records carry your firm's name. Carta does not flag related persons, so they are not "
                  "flagged as related persons here; check whether each one is, for Item 5.D and Q14.")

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


NAME_WITH_STATUS = "{name} ({status})"


def _warning(code: str, fund: Optional[Dict[str, Any]], currency: Optional[str], headline: str, detail: str) -> Dict[str, Any]:
    return {"code": code, "fund_uuid": (fund or {}).get("fund_uuid"), "fund_name": (fund or {}).get("fund_name"),
            "currency": currency, "headline": headline, "detail": detail}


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


NEGATIVE_VALUE_HEADLINE = "Negative value: {values}."
# The fund values the negative-value check reads: (label, key, shown for an exempt reporting adviser). The guide reads the
# same list to run the check on a value typed into a fund card.
NEGATIVE_VALUE_FIELDS = [("Regulatory AUM", "regulatory_aum", False), ("Total gross assets", "total_gross_assets", True),
                         ("Net asset value (NAV)", "net_asset_value", True), ("LP NAV", "lp_nav", True),
                         ("GP NAV", "gp_nav", True), ("Total active FMV", "total_active_fmv", False)]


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
        detail = NEGATIVE_VALUE_NOTE
        if any(label == "Total active FMV" for label, _ in negative):
            detail += " " + NEGATIVE_FMV_NOTE
        out.append(_warning("negative_value", fund, code, NEGATIVE_VALUE_HEADLINE.format(values=", ".join(
            "%s %s" % (label, money(code, n)) for label, n in negative)), detail))
    nav = _num(fund.get("net_asset_value"))
    investors = _num(fund.get("total_beneficial_owners")) or 0
    if nav is not None and abs(nav) <= NAV_ABOUT_ZERO and investors > 0:
        out.append(_warning("nav_about_zero", fund, code, "NAV is about zero (%s) and the fund has %d investor%s." % (
            money(code, nav), investors, "" if investors == 1 else "s"), NAV_ZERO_NOTE))
    if not era and str(fund.get("investment_strategy_code") or "").strip().upper() == CRYPTO_STRATEGY_CODE:
        if not (_num(fund.get("fmv_digital_assets")) or 0):
            out.append(_warning("crypto_no_digital_assets", fund, code, "Crypto fund with no digital assets.", CRYPTO_NOTE))
    if not era:
        total = _num(fund.get("total_active_fmv"))
        categories = sum(_num(fund.get(k)) or 0.0 for k in ASSET_CATEGORY_KEYS)
        if total is not None and categories - total > OVERLAP_TOLERANCE:
            out.append(_warning("categories_overlap", fund, code, "Asset categories add up to %s more than the total." % money(
                code, categories - total), OVERLAP_NOTE))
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
    return "%s %s" % (sentence, NO_NAV_TEXTS["tail"]["era" if era else "registered"]["one" if missing == 1 else "many"])


def _no_data_warning(funds: List[Dict[str, Any]], era: bool, listing: Dict[str, str]) -> List[Dict[str, Any]]:
    """`listing` says per fund uuid whether a filing read lists the fund (`filing_checks.LISTED`); empty without a filing."""
    empty = funds_without_data(funds)
    if not empty:
        return []
    names = ", ".join(NAME_WITH_STATUS.format(name=f.get("fund_name") or f.get("fund_uuid"), status=listing[str(f.get("fund_uuid"))])
                      if str(f.get("fund_uuid")) in listing else str(f.get("fund_name") or f.get("fund_uuid")) for f in empty)
    where = "Schedule D 7.B.(1)" if era else "Items 5.D and 5.F"
    detail = (NO_DATA_DETAIL_ONE if len(empty) == 1 else NO_DATA_DETAIL_MANY).format(names=names, where=where, count=len(empty))
    return [_warning("no_data", None, None, no_nav_count_sentence(funds), detail)]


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
    """Positions against the ledger value, for one fund or one currency's total. `share` follows the positions amount."""
    cur = row["currency"]
    return "Positions add up to %s%s; the ledger value (cost plus unrealized gain or loss) is %s; the gap is %s." % (
        money(cur, row["positions_fmv"]), share, money(cur, row["ledger_fmv"]), money(cur, row["gap"]))


def fund_line(row: Dict[str, Any]) -> str:
    """The reconciliation line shown under a fund's asset composition."""
    share = "" if row["ratio"] is None else " (%s of the ledger value)" % _pct(row["positions_fmv"], row["ledger_fmv"])
    cur = row["currency"]
    text = _positions_sentence(row, share)
    if row["held_through_own_funds"] > 0:
        text += " " + held_line(cur, row["held_through_own_funds"])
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
                    "below_threshold": bool(low), "below_count": len(low), "biggest_gaps": [
                        {"fund_name": r["fund_name"], "gap": r["gap"], "ratio": r["ratio"], "share": r["share"]} for r in low[:WORST_GAP_FUNDS]]})
    return out


def _gap_warning(row: Dict[str, Any]) -> Dict[str, Any]:
    cur = row["currency"]
    gaps = row["biggest_gaps"]
    worst = "; ".join("%s (%s of its ledger value, gap %s)" % (g["fund_name"], _share_text(g["share"]), money(cur, g["gap"]))
                      for g in gaps)
    n = row["below_count"]
    where = " (%s)" % cur if cur else ""
    return _warning(
        "composition_gap", None, cur,
        "Asset composition is below the ledger value%s: positions %s, ledger %s, gap %s." % (
            where, money(cur, row["positions_fmv"]), money(cur, row["ledger_fmv"]), money(cur, row["gap"])),
        "The positions Carta lists are under %d%% of the ledger value (cost plus unrealized gain or loss) for %d fund%s. "
        "\"Not in a category\" stays at zero and does not show this. %s with the biggest gap%s: %s. Ask your fund admin "
        "which positions are missing before relying on the asset categories." % (
            round(POSITIONS_VS_LEDGER_MIN * 100), n, "" if n == 1 else "s", "Fund" if n == 1 else "Funds",
            "" if n == 1 else "s", worst))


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
    shown = named(found, AFFILIATE_NAMES_SHOWN)
    return [_warning("affiliate_lp", None, None, "%d LP record%s named like your firm: %s." % (
        len(found), "" if len(found) == 1 else "s", shown), AFFILIATE_NOTE)]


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
    return {"title": TITLE, "sub": SUB, "warnings": warnings, "composition": composition,
            # The negative-value rule, for the guide to run on a value typed into a fund card.
            "negative_rule": {"headline": NEGATIVE_VALUE_HEADLINE, "note": NEGATIVE_VALUE_NOTE,
                              "fields": [{"label": l, "key": k, "era": e} for l, k, e in NEGATIVE_VALUE_FIELDS]}}


def attach(data: Dict[str, Any]) -> None:
    """Write `checks` into the data file."""
    data["checks"] = build(data)
