# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Checks that set what a Form ADV filing says beside Carta's figures, written once for the guide, the Excel file and the build.

`attach` writes `filing_checks` into the data file whenever the build was given a filing read (`prior_filing.read_funds`).
Two things in it do not depend on which filing it is: `listing` (whether the filing lists each fund, which the no-data check
quotes) and the finding for funds the SEC lists under another adviser (`OTHER_ADVISER`).

The comparison is a tab of its own (the "Filing comparison" tab of the guide and sheet of the Excel file) and exists only when
the read is the Annual Amendment for the same reporting period as the run (`prior_filing.same_period_annual`), whoever supplied it.
`build` writes `comparison` and the six findings below only then; otherwise nothing about the comparison is written, so no tab,
no Verify row and no Data check appear.

Only the funds Carta serves are compared; a finding is raised when a fund's gap is over both `FUND_GAP_PCT` and `FUND_GAP_MIN`. `pair_funds` matches each filing fund to a Carta fund in two passes (`prior_filing.match_prior_funds`, the ID first in each):
the same normalised name, then the loose rule (a vehicle word may differ) among the funds the first pass left unclaimed. Every
fund then falls in one bucket:

* compared: in Carta with data and matched to one filing fund (a row of the fund table);
* in Carta with no value: Carta shows no NAV, or gross assets missing or zero (`has_no_value`); never summed into a match;
* in Carta without an onboarding status, or otherwise left out of the build (`left_out_funds`, the Query 5 rows the Actions list
  names too): paired against the filing before any filing fund counts as unknown to Carta, each reason with its own line, never
  in a total, percentage or gap, and a note on the firm-level Item 5 rows instead of a gap;
* in the filing, not in Carta: listed once and left out of every total, percentage and gap;
* cannot compare: the read flagged the filing fund `suspect` (its answers repeat another fund's);
* no single matching fund in the filing for a Carta fund that has data: no filing fund fits, or the match is ambiguous (a Carta fund fits
  more than one filing fund, or more than one Carta fund fits the same filing fund); these funds stay in the Item 5 totals.

The findings (`findings`) are written as Data check warnings (`warnings`, which `data_checks.build` appends) and as Verify
rows of the Actions list (`actions.py`); both carry the same sentence, and the tab lists them. The Q11 findings are always one
firm-level line (names stop after `NAMES_MAX`); a Q13 or Q14 finding that would repeat for more than `FIRM_LEVEL_MIN` funds is
one firm-level finding naming them. The firm-level Item 5 and Item 7.B.(1) figures the filing states sit beside Carta's in
`comparison["table"]`; a figure the filing did not give has no row, and a figure it gave that the read
could not trust (`suspect`) keeps its row with a dash and a note, and no gap. A filing amount is in US dollars (Form ADV asks for it
so), a Carta amount in its fund's own currency, and nothing is added across currencies.
"""
import re
from typing import Any, Dict, List, Optional, Tuple

import prior_filing as pf
import data_checks as dc
from data_checks import LISTED, NAMES_MAX, NOT_LISTED, _share_text, _warning, is_era, named, names_by_listing, plural
from sec_adviser_lookup import normalize_fund

TITLE = "Filing comparison"
FUND_GAP_PCT = 2         # a fund's gross assets differ from the filing's by more than this share ...
FUND_GAP_MIN = 1000000   # ... and by more than this amount, in the filing's currency
FIRM_GAP_PCT = 20        # the firm total differs by more than this share
# The intake line for funds the filing does not list that have no NAV and no data in Carta; states the observation, never a cause.
NO_DATA_NOT_IN_FILING = ("In Carta with no NAV and no data, and not in the filing ({count}): {names}. "
                         "They stay in the no-data check for you to confirm.")
FIRM_LEVEL_MIN = 5       # more funds than this make one firm-level finding
Q13_CHANGE = 3           # a removal that moves Q13 by more than this many owners
Q14_GAP_POINTS = 10

NO_VALUE = "filing_no_value"
FIRM_GAP = "filing_firm_gap"
FUND_GAP = "filing_fund_gap"
OWN_FUNDS = "filing_own_funds"
Q14 = "filing_q14"
ITEM5 = "filing_item5"
OTHER_ADVISER = "filing_other_adviser"
CODES = (NO_VALUE, FIRM_GAP, FUND_GAP, OWN_FUNDS, Q14, ITEM5, OTHER_ADVISER)

BASIS_ID = "same private fund ID"
BASIS_NAME = "same name"
BASIS_LOOSE = "same name apart from legal form or numeral"
BASIS_VEHICLE = "same name plus a vehicle word"

SOURCE = "Source: {line}."
METHOD_WORDS = {pf.GROSS_PLUS_UNCALLED: "gross assets plus uncalled commitments", pf.GROSS_ONLY: "gross assets only"}
BASIS_NOTE = "Carta's figure is {method}; the filing's basis may differ when uncalled commitments are non-zero."

NO_VALUE_TEXT = ("Carta's gross assets for {count} fund{s} are zero or have no NAV, but the filing lists {amounts} for "
                 "{them}; the firm total here is probably understated.{names}")
FIRM_GAP_TEXT = ("Carta's Q11 total for the funds it knows, {carta}, is {share} below the filing's {filing} for the same "
                 "funds.")
FUND_GAP_TEXT = ("For {count} fund{s} with data, Carta's gross assets differ from the filing's by more than {pct}% and {floor}: "
                 "{names}.")
OWN_FUNDS_TEXT = ("Taking out {count} {basis} LP record{s} moves Q13 from {before} to {after}; the filing says "
                  "{filing}.")
OWN_FUNDS_FIRM_TEXT = ("Taking out name- or amount-matched LP records moves Q13 away from the filing for {count} funds: "
                       "{names}.")
Q14_TEXT = "Q14: Carta {carta}, filing {filing}."
Q14_FIRM_TEXT = "Q14 differs from the filing by more than {points} points for {count} funds: {names}."
ITEM5_TEXT = ("Item 5 differs from the filing by more than {pct}% for {rows}.")
OTHER_ADVISER_TEXT = ("{count} fund{s} {is_are} not in {matched}'s filing; the SEC lists {them} under {others}: confirm whether "
                      "{they} {is_are} filed there (for example a sub-adviser or an affiliated adviser) before filing.")
ITEM5_NOTE_NOT_SERVED = "the filing's firm total includes funds Carta does not serve"
ITEM5_NOTE_LEFT_OUT = "the filing's firm total includes funds Carta holds but leaves out of the build"
ITEM5_NOTE_CURRENCY = "the filing is in US dollars and Carta's funds report in more than US dollars"
ITEM5_NOTE_SUSPECT = "the filing's Item 5 figures could not be read consistently"

LIST_NO_VALUE = "No NAV or zero gross assets in Carta ({count}): {names}."
LIST_NOT_IN_FILING = "In Carta, with no single matching fund in the filing ({count}): {names}."
LIST_NOT_IN_CARTA = "In the filing, not in Carta ({count}): {names}."
# The funds Carta holds but leaves out of the build (Query 5 rows) that the filing lists, one line per reason.
REASON_AFTER_DATE = "formed_after_reporting_date"   # the `reason` values Query 5 returns (references/queries.md)
REASON_NO_STATUS = "onboarding_status_unknown"
LIST_LEFT_OUT = {REASON_NO_STATUS: "In Carta without an onboarding status ({count}): {names}.",
                 REASON_AFTER_DATE: "In Carta, formed after the reporting date ({count}): {names}."}
LIST_LEFT_OUT_OTHER = "In Carta, left out of the build ({count}): {names}."
SUMMARY = "filing comparison: {compared} compared, {cannot} cannot compare, {count} finding{s}"
SUMMARY_MOST = "; most funds cannot be compared"
LIST_ELSEWHERE = "In another adviser's filing ({count}): {names}."
LIST_CANNOT = "Cannot compare ({count}): {names}."
TABLE_HEAD = ["Item", "Carta", "Filing", "Note"]
FUND_TABLE_HEAD = ["Fund", "Carta Q11", "Filing Q11", "Gap", "Matched by"]
ITEM_LABELS = {"raum": "Item 5.F.(2)(c) Regulatory AUM", "accounts": "Item 5.F.(2)(c) Number of accounts",
               "non_us_raum": "Item 5.F.(3) Regulatory AUM, non-US clients", "funds": "Item 7.B.(1) Private funds"}
# The Actions rows of a finding
VERIFY_ITEMS = {NO_VALUE: pf.Q11_ITEM, FIRM_GAP: pf.Q11_ITEM, FUND_GAP: pf.Q11_ITEM,
                OWN_FUNDS: "Item 5.D, Q13", Q14: "Schedule D 7.B.(1) Q14", ITEM5: "Item 5.F",
                OTHER_ADVISER: "Schedule D 7.B.(1)"}


def other_adviser_from_lookup(lookup: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """What the SEC lookup found under other advisers (`sec_adviser_lookup.search`'s `listed_elsewhere`), in the form the data
    file keeps as `other_adviser`; None when it found none."""
    listed = [a for a in lookup.get("listed_elsewhere") or [] if a.get("funds")]
    if not lookup.get("confirmed") or not listed:
        return None
    return {"matched": {"crd": lookup.get("crd"), "legal_name": lookup.get("legal_name")}, "listed": listed}


def other_adviser_funds(info: Optional[Dict[str, Any]]) -> List[str]:
    return [n for a in (info or {}).get("listed") or [] for n in a["funds"]]


def other_adviser_text(info: Dict[str, Any]) -> str:
    """The one sentence about funds the SEC lists under another adviser: the Verify row and the intake line."""
    names = other_adviser_funds(info)
    many = len(names) != 1
    others = " and ".join("%s (CRD %s)" % (a["legal_name"], a["crd"]) for a in info["listed"])
    return OTHER_ADVISER_TEXT.format(count=len(names), s=plural(len(names)), is_are="are" if many else "is",
                                     matched=info["matched"]["legal_name"], them="them" if many else "it", others=others,
                                     they="they" if many else "it")


def left_out_funds(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The funds Carta holds but leaves out of the build (Query 5 rows): the one list the Actions rows and the comparison read."""
    return list(data.get("funds_not_placed") or [])


def named_funds(names: List[str]) -> str:
    return named(names, NAMES_MAX)


def has_no_value(fund: Dict[str, Any]) -> bool:
    """Carta shows no NAV for the fund or its gross assets are missing or zero."""
    gross = pf.to_number(fund.get("total_gross_assets"))
    return fund.get("net_asset_value") in (None, "") or gross is None or gross == 0


def _spelled(name: str) -> str:
    """The name's words as written, with no legal form or numeral rewritten."""
    return " ".join(re.findall(r"[a-z0-9]+", name.lower()))


def match_basis(carta_name: str, filing_name: str, how: Optional[str]) -> str:
    """How a fund was paired, in words."""
    if how == pf.MATCH_ID:
        return BASIS_ID
    if _spelled(carta_name) == _spelled(filing_name):
        return BASIS_NAME
    if normalize_fund(carta_name) == normalize_fund(filing_name):
        return BASIS_LOOSE
    return BASIS_VEHICLE


def pair_funds(carta_funds: List[Dict[str, Any]], filing_funds: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Per Carta fund, in order: {"fund", "filing" (the filing fund or None), "basis"}. A filing fund pairs with at most one
    Carta fund and the reverse. The first pass pairs equal normalised names (so "X Fund I LP" and "X Fund I Feeder LP" each pair
    with their own); the second pairs the loose rule among the funds that pass left unclaimed. An ambiguous pair stays unpaired."""
    matches = list(pf.match_prior_funds(carta_funds, filing_funds, same_name=lambda a, b: a == b))
    claimed = {index for index, _ in matches if index is not None}
    open_carta = [n for n, (index, _) in enumerate(matches) if index is None]
    open_filing = [i for i in range(len(filing_funds)) if i not in claimed]
    loose = pf.match_prior_funds([carta_funds[n] for n in open_carta], [filing_funds[i] for i in open_filing])
    for n, (index, how) in zip(open_carta, loose):
        if index is not None:
            matches[n] = (open_filing[index], how)
    out = []  # type: List[Dict[str, Any]]
    for fund, (index, how) in zip(carta_funds, matches):
        filing = filing_funds[index] if index is not None else None
        out.append({"fund": fund, "filing": filing,
                    "basis": match_basis(str(fund.get("fund_name") or ""), str(filing.get("name") or ""), how) if filing else None})
    return out


def _finding(code: str, fund: Optional[Dict[str, Any]], text: str, detail: str) -> Dict[str, Any]:
    return {"code": code, "fund_uuid": (fund or {}).get("fund_uuid"), "fund_name": (fund or {}).get("fund_name"),
            "item": VERIFY_ITEMS[code], "text": text, "detail": detail}


def _carta_q11(fund: Dict[str, Any], method: str) -> float:
    return pf.q11_figures(fund)[method] or 0.0


def _currency_totals(amounts: List[Tuple[Optional[str], float]]) -> str:
    totals = {}  # type: Dict[Optional[str], float]
    for code, amount in amounts:
        totals[code] = totals.get(code, 0.0) + amount
    return "; ".join(pf.format_amount(c, totals[c]) for c in sorted(totals, key=pf.currency_sort_key))


def _gap_share(carta: float, filing: float) -> Optional[float]:
    """How far Carta is from the filing, in percent of the filing; None when the filing's figure is zero or less."""
    return abs(carta - filing) * 100.0 / filing if filing > 0 else None


def _differs(carta: float, filing: float, pct: float) -> bool:
    """Carta is more than `pct` percent of the filing's figure away from it; against a filing figure of zero, any Carta amount differs."""
    share = _gap_share(carta, filing)
    return share > pct if share is not None else carta > 0


def _fund_gap(carta: float, filing: float) -> bool:
    """Carta is over `FUND_GAP_PCT` percent and over `FUND_GAP_MIN` away from the filing's figure (both in the filing's currency)."""
    return abs(carta - filing) > FUND_GAP_MIN and _differs(carta, filing, FUND_GAP_PCT)


def _q11_findings(pairs: List[Dict[str, Any]], method: str, detail: str, funds: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The Q11 findings. Funds with no value in Carta are one finding, which stands in for the firm-total gap (the total is
    understated because of them); the gap of each fund with data is always checked."""
    usable = [p for p in pairs if p["filing"] and not p["filing"].get(pf.SUSPECT) and pf.to_number(p["filing"].get("q11")) is not None]
    note = BASIS_NOTE.format(method=METHOD_WORDS[method]) if pf.has_unfunded_commitments(funds) else ""
    detail = (detail + " " + note).strip()
    empty = [p for p in usable if has_no_value(p["fund"]) and p["filing"]["q11"] > 0]
    out = []  # type: List[Dict[str, Any]]
    if empty:
        names = [str(p["fund"].get("fund_name")) for p in empty]
        text = NO_VALUE_TEXT.format(
            count=len(empty), s=plural(len(empty)), them="it" if len(empty) == 1 else "them",
            amounts=_currency_totals([(pf.FILING_CURRENCY, p["filing"]["q11"]) for p in empty]),
            names=" Funds: %s." % ", ".join(names) if len(names) <= NAMES_MAX else "")
        out.append(_finding(NO_VALUE, None, text, detail))
    else:
        carta_total = sum(_carta_q11(p["fund"], method) for p in usable)
        filing_total = sum(p["filing"]["q11"] for p in usable)
        share = _gap_share(carta_total, filing_total) if usable and all(pf.in_filing_currency(p["fund"]) for p in usable) else None
        if share is not None and share > FIRM_GAP_PCT and carta_total < filing_total:
            out.append(_finding(FIRM_GAP, None, FIRM_GAP_TEXT.format(
                carta=pf.format_amount(pf.FILING_CURRENCY, carta_total), filing=pf.format_amount(pf.FILING_CURRENCY, filing_total),
                share=_share_text(share)), detail))
    off = ["%s (Carta %s, filing %s)" % (p["fund"].get("fund_name"), pf.format_amount(pf.FILING_CURRENCY, _carta_q11(p["fund"], method)),
                                         pf.format_amount(pf.FILING_CURRENCY, p["filing"]["q11"])) for p in usable
           if not has_no_value(p["fund"]) and pf.in_filing_currency(p["fund"])
           and _fund_gap(_carta_q11(p["fund"], method), p["filing"]["q11"])]
    if off:
        out.append(_finding(FUND_GAP, None, FUND_GAP_TEXT.format(
            count=len(off), s=plural(len(off)), pct=FUND_GAP_PCT, floor=pf.format_amount(pf.FILING_CURRENCY, FUND_GAP_MIN),
            names=named_funds(off)), detail))
    return out


def _own_fund_findings(data: Dict[str, Any], pairs: List[Dict[str, Any]], method: str, detail: str) -> List[Dict[str, Any]]:
    block = data.get("own_funds")
    if not isinstance(block, dict):
        return []
    demos = data.get("investor_demographics") or {}
    records = {}  # type: Dict[Any, List[Dict[str, Any]]]
    for r in block.get("lp_records") or []:
        if not r.get("confirmed", True):
            records.setdefault(r.get("fund_uuid"), []).append(r)
    rows = []  # type: List[Dict[str, Any]]
    for p in pairs:
        fund, filing = p["fund"], p["filing"]
        removed = records.get(fund.get("fund_uuid"))
        if not removed or not filing or filing.get(pf.SUSPECT):
            continue
        said = pf.to_number(filing.get("q13"))
        after = pf.carta_values(fund, demos.get(fund.get("fund_uuid")) or {}, method)["q13"]
        if said is None or after is None:
            continue
        n = len(removed)
        before = after + n
        if abs(said - before) < abs(said - after) or (n > Q13_CHANGE and said != after):
            matches = {r.get("match") or "name" for r in removed}
            basis = "name-matched" if matches == {"name"} else "amount-matched" if matches == {"amount"} else "name- or amount-matched"
            rows.append({"fund": fund, "count": n, "basis": basis, "before": before, "after": after, "filing": said})
    def num(value: float) -> str:
        return "%d" % round(value)
    if len(rows) > FIRM_LEVEL_MIN:
        names = ["%s (Carta %s, without the removal %s, filing %s)" % (r["fund"].get("fund_name"), num(r["after"]), num(r["before"]),
                                                                   num(r["filing"])) for r in rows]
        return [_finding(OWN_FUNDS, None, OWN_FUNDS_FIRM_TEXT.format(count=len(rows), names=named_funds(names)), detail)]
    return [_finding(OWN_FUNDS, r["fund"], OWN_FUNDS_TEXT.format(
        count=r["count"], basis=r["basis"], s=plural(r["count"]), before=num(r["before"]), after=num(r["after"]),
        filing=num(r["filing"])), detail) for r in rows]


def _q14_findings(data: Dict[str, Any], pairs: List[Dict[str, Any]], detail: str) -> List[Dict[str, Any]]:
    demos = data.get("investor_demographics") or {}
    rows = []  # type: List[Tuple[Dict[str, Any], float, float]]
    for p in pairs:
        fund, filing = p["fund"], p["filing"]
        if not filing or filing.get(pf.SUSPECT):
            continue
        said = pf.to_number(filing.get("q14"))
        figure = pf.q14_figure(fund, demos.get(fund.get("fund_uuid")) or {})
        if said is None or figure["state"] != pf.Q14_OK or figure["value"] is None:
            continue
        if abs(figure["value"] - said) > Q14_GAP_POINTS:
            rows.append((fund, figure["value"], said))
    if len(rows) > FIRM_LEVEL_MIN:
        names = ["%s (Carta %s, filing %s)" % (f.get("fund_name"), _share_text(c), _share_text(s)) for f, c, s in rows]
        return [_finding(Q14, None, Q14_FIRM_TEXT.format(points=Q14_GAP_POINTS, count=len(rows), names=named_funds(names)), detail)]
    return [_finding(Q14, f, Q14_TEXT.format(carta=_share_text(c), filing=_share_text(s)), detail) for f, c, s in rows]


def _carta_by_currency(funds: List[Dict[str, Any]], amount) -> str:
    return _currency_totals([(pf.norm_currency(f.get("reporting_currency")), amount(f)) for f in funds])


def _firm_table(funds: List[Dict[str, Any]], data: Dict[str, Any], read: Dict[str, Any], not_in_carta: List[str], left_out: List[str], detail: str) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]]]:
    """(the comparison's firm table, the findings) for the filing's firm-level Item 5 and 7.B.(1) figures; no table for an
    exempt reporting adviser (no Item 5) or a filing none of whose figures was read."""
    firm = read.get("firm")
    if is_era(data) or not isinstance(firm, dict) or all(firm.get(k) is None for k in pf.FIRM_KEYS):
        return None, []
    suspect = bool(firm.get(pf.SUSPECT))
    values = {k: None if suspect and k != "private_fund_count" else firm.get(k) for k in pf.FIRM_KEYS}
    in_usd = all(pf.in_filing_currency(f) for f in funds)
    outside = [f for f in funds if f.get("organized_outside_us") is True]
    domicile_known = all(isinstance(f.get("organized_outside_us"), bool) for f in funds)
    carta = {"raum": _carta_by_currency(funds, pf.counted_raum), "accounts": str(len(funds)),
             "non_us_raum": _carta_by_currency(funds, lambda f: pf.counted_raum(f) if f in outside else 0.0) if domicile_known else "—",
             "funds": str(len(funds))}
    comparable = in_usd and not not_in_carta and not left_out and not suspect
    sums = {"raum": sum(pf.counted_raum(f) for f in funds), "non_us_raum": sum(pf.counted_raum(f) for f in outside)}
    rows, off = [], []  # type: List[List[str]], List[str]
    for key, filing_key in (("raum", "raum"), ("accounts", "raum_accounts"), ("non_us_raum", "non_us_raum"), ("funds", "private_fund_count")):
        said = values[filing_key]
        if firm.get(filing_key) is None:
            continue
        text = "—" if said is None else (pf.format_amount(pf.FILING_CURRENCY, said) if key in sums else "%d" % round(said))
        note = ""
        if suspect and key != "funds":
            note = ITEM5_NOTE_SUSPECT
        elif not_in_carta or left_out:
            note = "; ".join(n for n, names in ((ITEM5_NOTE_NOT_SERVED, not_in_carta), (ITEM5_NOTE_LEFT_OUT, left_out)) if names)
        elif key in sums and not in_usd:
            note = ITEM5_NOTE_CURRENCY
        elif key in sums and comparable and (domicile_known or key == "raum") and _differs(sums[key], said, FIRM_GAP_PCT):
            note = "Carta differs by more than %d%%" % FIRM_GAP_PCT
            off.append(ITEM_LABELS[key])
        rows.append([ITEM_LABELS[key], carta[key], text, note])
    findings = [_finding(ITEM5, None, ITEM5_TEXT.format(pct=FIRM_GAP_PCT, rows=", ".join(off)), detail)] if off else []
    return ({"head": list(TABLE_HEAD), "rows": rows} if rows else None), findings


def _fund_table(pairs: List[Dict[str, Any]], method: str) -> Optional[Dict[str, Any]]:
    """The compared funds: Carta's Q11 in the fund's own currency, the filing's in US dollars, and the gap in percent of the filing's
    figure when both are in US dollars."""
    rows = []  # type: List[List[str]]
    for p in pairs:
        fund, filing = p["fund"], p["filing"]
        if not filing or filing.get(pf.SUSPECT) or has_no_value(fund):
            continue
        carta = _carta_q11(fund, method)
        said = pf.to_number(filing.get("q11"))
        gap = "%+.1f%%" % ((carta - said) * 100.0 / said) if said and said > 0 and pf.in_filing_currency(fund) else "—"
        rows.append([str(fund.get("fund_name")), pf.format_amount(pf.norm_currency(fund.get("reporting_currency")), carta),
                     "—" if said is None else pf.format_amount(pf.FILING_CURRENCY, said), gap, p["basis"]])
    return {"head": list(FUND_TABLE_HEAD), "rows": rows} if rows else None


def _reasons(pairs: List[Dict[str, Any]]) -> List[Any]:
    """The reasons Query 5 gave for the paired left-out funds, once each, in order."""
    out = []  # type: List[Any]
    for p in pairs:
        if p["fund"].get("reason") not in out:
            out.append(p["fund"].get("reason"))
    return out


def build(data: Dict[str, Any], read: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """The `filing_checks` block for the data file's funds against a filing read, or None when there is no filing to compare."""
    filing_funds = pf.read_funds(read)
    elsewhere = other_adviser_funds(data.get("other_adviser"))
    # Funds the SEC lists under another adviser are not in this filing: out of every comparison and total.
    funds = [f for f in data.get("funds") or [] if f.get("fund_name") not in elsewhere]
    if not filing_funds or not funds:
        return None
    method = pf.gross_method(data)
    line = pf.filing_label(read)
    detail = SOURCE.format(line=line)
    pairs = pair_funds(funds, filing_funds)
    paired = {id(p["filing"]) for p in pairs if p["filing"]}
    # A fund Carta holds but leaves out of the build pairs against the filing before a filing fund counts as unknown to Carta.
    left_out = left_out_funds(data)
    left_out_pairs = [p for p in pair_funds(left_out, [f for f in filing_funds if id(f) not in paired]) if p["filing"]]
    paired |= {id(p["filing"]) for p in left_out_pairs}
    not_in_carta = [str(f.get("name")) for f in filing_funds if id(f) not in paired]
    no_value = [p for p in pairs if has_no_value(p["fund"]) and not (p["filing"] or {}).get(pf.SUSPECT)]
    cannot = [p for p in pairs if (p["filing"] or {}).get(pf.SUSPECT)]
    unpaired = [p for p in pairs if not p["filing"] and not has_no_value(p["fund"])]
    listing = {str(p["fund"].get("fund_uuid")): LISTED if p["filing"] else NOT_LISTED for p in pairs}
    findings = []  # type: List[Dict[str, Any]]
    comparison = None
    if pf.same_period_annual(read, data.get("reporting_date")):
        findings = (_q11_findings(pairs, method, detail, funds) + _own_fund_findings(data, pairs, method, detail)
                    + _q14_findings(data, pairs, detail))
        table, firm_findings = _firm_table(funds, data, read, not_in_carta, [str(p["fund"].get("fund_name")) for p in left_out_pairs], detail)
        findings += firm_findings
        no_value_names = names_by_listing([(str(p["fund"].get("fund_name")), listing[str(p["fund"].get("fund_uuid"))]) for p in no_value], NAMES_MAX)
        lines = [template.format(count=count, names=text) for template, count, text in [(LIST_NO_VALUE, len(no_value), no_value_names)] + [
            (template, len(names), named_funds(names)) for template, names in (
                (LIST_NOT_IN_FILING, [str(p["fund"].get("fund_name")) for p in unpaired]),
                (LIST_NOT_IN_CARTA, not_in_carta),
                *[(LIST_LEFT_OUT.get(reason, LIST_LEFT_OUT_OTHER), [str(p["fund"].get("fund_name")) for p in left_out_pairs
                                                                    if p["fund"].get("reason") == reason])
                  for reason in _reasons(left_out_pairs)],
                (LIST_ELSEWHERE, elsewhere),
                (LIST_CANNOT, [str(p["fund"].get("fund_name")) for p in cannot]))] if count]
        comparison = {
            "title": TITLE, "source": line, "findings": [f["text"] for f in findings], "table": table,
            "funds": _fund_table(pairs, method), "lines": lines,
            "buckets": {"compared": sum(1 for p in pairs if p["filing"] and not has_no_value(p["fund"]) and not p["filing"].get(pf.SUSPECT)),
                        "no_value": len(no_value), "not_in_carta": len(not_in_carta), "cannot_compare": len(cannot),
                        "unpaired": len(unpaired), "left_out": len(left_out_pairs),
                        "not_compared": len(no_value) + len(unpaired) + len(cannot)}}
    if elsewhere:
        findings.append(_finding(OTHER_ADVISER, None, other_adviser_text(data["other_adviser"]), detail))
    return {"listing": listing, "findings": findings,
            "warnings": [_warning(f["code"], f, None, f["text"], f["detail"]) for f in findings], "comparison": comparison}


def attach(data: Dict[str, Any], read: Optional[Dict[str, Any]]) -> None:
    """Write `filing_checks` into the data file. Run it before `data_checks.attach`, which appends its warnings."""
    block = build(data, read)
    if block is not None:
        data["filing_checks"] = block


def summary(block: Dict[str, Any]) -> Optional[str]:
    """The build's one line about the comparison tab: how many funds were compared, how many cannot be (no value, no single match
    in the filing, or the filing's figures flagged), how many findings were raised, and a warning when most cannot be compared;
    None when the run has no comparison."""
    comparison = block.get("comparison")
    if not comparison:
        return None
    b = comparison["buckets"]
    count = len(comparison["findings"])
    line = SUMMARY.format(compared=b["compared"], cannot=b["not_compared"], count=count, s=plural(count))
    return line + SUMMARY_MOST if b["not_compared"] > b["compared"] else line
