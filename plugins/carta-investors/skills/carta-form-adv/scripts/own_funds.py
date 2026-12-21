# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Find the money a firm's own funds count twice, and take it out of the firm-level figures.

A position a fund holds in another of the firm's funds is counted in that fund, and an LP record named
like another of the firm's funds is the firm's own fund, not an investor. Both inflate Item 5.F.(2), 5.F.(3),
5.D, Q13 and Q16 when every fund and every LP record is added up. This module reads Query 7 (positions that
may be investments in the firm's other funds), and Query 8 (LP records per fund) for a registered adviser, and
corrects the data file `build_form_adv_data.py` writes; it is imported by that script and runs no query.

Signals, strongest first:

1. `data`: a position whose `invested_fund_uuid` is another fund of the firm. The warehouse itself
   says the position is an investment in that fund.
2. `hint`: a position whose issuer, or an LP record whose name, equals the name of another of the firm's
   funds once normalised (case, punctuation and legal suffixes ignored; a name that only adds
   "co-invest" or "offshore" is a different vehicle), and a fund name with "feeder", "blocker",
   "master" or "parallel" in it. A name never identifies the fund the position or record sits in.
   An LP record found only by the amount of a linked position is a `hint` too, and so is an LP record whose NAV
   is within `UNLINKED_AMOUNT_TOLERANCE` of a holding of another of the firm's funds, in the funds' shared reporting
   currency, when no warehouse link ties the two (a name tie limits the search to that fund; see
   `match_unlinked_by_amount`). Names and amounts prove less than a link, so they are marked unconfirmed until the
   user answers, and a name word alone never removes money.

`FUNDS.is_parallel_entity` marks a parallel vehicle (`data`). Carta holds no feeder or master field, so
a role is never read from one.

What is taken out, at the grain the evidence has:

* a fund that holds positions in the firm's other funds loses only the value of those positions, never more
  than its gross assets. Its cash and unfunded commitments stay in regulatory AUM, and it stays in the filing
  and the counts. A fund whose holdings are (almost) all such positions is labelled the same way;
* a fund the user names as holding other funds, with no link or name found, loses its investments (not its
  cash or unfunded commitments);
* an LP record that is one of the firm's own funds leaves the investor counts and owners, record by record. Its
  NAV stays in Q16 as `Q16_RULE` says. The rest of the fund's investors stay. The name is compared exactly first;
  a name that matches no fund is compared again with a trailing class, series or unit label (see `_CLASS_SUFFIX`)
  dropped. When the warehouse links the position but no LP record carries the fund's name, the one record whose
  NAV equals the position (within 1%) is taken as a hint. A holding no warehouse link ties to a fund (a name tie
  limits the search to that fund) is matched to the one LP record in another fund of the firm whose NAV is within
  `UNLINKED_AMOUNT_TOLERANCE` of it, from `UNLINKED_MIN_AMOUNT` up, when that record is the only one that fits and no
  other holding fits it;
* a name that could be either of two funds is never silently dropped: it is listed in `findings`, and so is a
  linked position whose investor record was not identified.

An exempt reporting adviser runs the position check alone (`apply_era`): only warehouse links count, no LP
record is removed.
"""
import re
from typing import Any, Dict, List, Optional, Set, Tuple

from form_adv_excel_live import RESIDENCY_COUNT_FIELDS, RESIDENCY_NAV_FIELDS, TYPE_FIELDS
from prior_filing import format_amount, to_number
from sec_adviser_lookup import LEGAL_FORMS, NON_US_LEGAL_FORMS, distinctive_name, normalize_fund

# The share of a position the NAV of the matching LP record may differ by, when Carta links the position to the fund.
AMOUNT_TOLERANCE = 0.01
# When no Carta link shows a holding is in the other fund, the NAV of the matching LP record may differ from the
# holding by at most this much, in units of the currency both funds report in.
UNLINKED_AMOUNT_TOLERANCE = 1.0
# Below this amount, in units of the shared reporting currency, no unlinked holding and record are matched by amount: a small round figure fits too many records.
UNLINKED_MIN_AMOUNT = 1000.0
SOURCE_DATA = "data"
SOURCE_HINT = "hint"
SOURCE_USER = "user"
# The heading `summary` prints over the findings that rest on a name or amount match; SKILL.md's question points at it.
NAME_OR_AMOUNT_HEADING = "Own funds found by name or amount only"
# Heads the money that rests on a name or amount match alone, in `summary` and in `intake_lines`.
NAME_ONLY_EFFECT_HEADING = "Of that, matched by name or amount only (suggestion, not confirmed):"
# The role words every file shows (the guide, the Own Funds sheet and the questions the skill asks).
ROLE_HOLDS = "Holds other funds of yours"
ROLE_HELD = "Is held by another fund of yours"
ROLE_LABELS = {"stand-alone": "Stand-alone", "holds": ROLE_HOLDS, "held": ROLE_HELD,
               "both": "%s; %s" % (ROLE_HOLDS, ROLE_HELD[0].lower() + ROLE_HELD[1:]), "parallel": "Parallel",
               "unknown": "Unknown"}
# `suggested`: take the findings as they are (a match by name or amount stays a suggestion, not confirmed);
# `data-only`: keep what the warehouse link shows and drop the findings that rest on a name or amount match; `none`: take nothing out.
OVERRIDE_WORDS = ("suggested", "data-only", "none")

_FEEDER_WORD = re.compile(r"\b(feeder|blocker)\b", re.I)
_MASTER_WORD = re.compile(r"\bmaster\b", re.I)
_PARALLEL_WORD = re.compile(r"\bparallel\b", re.I)


def name_role_words(name: Any) -> List[str]:
    """The role words (`feeder`, `master`, `parallel`, in that order) a fund's name carries; a blocker reads as a feeder."""
    text = str(name or "")
    return [w for w, pat in (("feeder", _FEEDER_WORD), ("master", _MASTER_WORD), ("parallel", _PARALLEL_WORD))
            if pat.search(text)]

# The one rule for an own-fund LP record's NAV in Q16 (the non-US share of LP NAV), which `q16_residency` applies and
# `Q16_RULE` states in words for anyone reading the code; no file prints it.
# The record leaves the investor counts and Q13; its commitment stays in Q14. The holding fund
# is the place its NAV is domiciled (its `organized_outside_us`, as settled before the build, `domicile_source` included):
# a fund organized outside the US puts the NAV in the non-US share, one in the US puts it in the US share, and a fund with
# no domicile answer (or a record that fits two funds) leaves the NAV out of both. The denominator is the NAV with a
# country on file plus the NAV placed this way.
# Printed in the guide and the Excel file when some record's NAV is placed by a domicile that is only a guess.
Q16_SUGGESTED_NOTE = ("{n} of these count in Q16 under a domicile that is only a suggestion; confirm the holding fund's "
                      "domicile, then rebuild.")
Q16_RULE = ("An own-fund LP record leaves the investor counts and Q13, but its NAV stays in Q16 as the place the "
            "holding fund is domiciled: non-US when that fund is organized outside the US, US when it is organized in the "
            "US. A suggested domicile places it as a suggestion. When the holding fund has no domicile answer, or the "
            "record fits two funds, its NAV is left out of Q16. Its commitment still counts toward Q14.")



class BadOverride(Exception):
    """A user's answer that names no fund or no word this module knows."""


def _num(value: Any) -> float:
    return to_number(value) or 0.0


def _code(value: Any) -> Optional[str]:
    text = str(value or "").strip().upper()
    return text or None


# The one list of the class, series and unit labels a fund's LP record or position adds to the fund's name:
# "<Fund> - Class A", "<Fund>, Class A", "<Fund> Class A", "<Fund> (Class A)" and the same with Series, each with an
# optional Interests, Shares or Units after it, and "<Fund> Units", "<Fund> Interests", "<Fund> Shares". The text before the label is compared as the fund's name, so two different funds
# never read as one: a name that fits two funds stays a finding.
_HOLDING_WORD = r"(?:units?|interests?|shares?)"
_CLASS_LABEL = r"(?:class|series)\s+[\w.]+(?:-[\w.]+)*"
_CLASS_SUFFIX = re.compile(
    r"(?:\s*[-\u2013\u2014,]\s*|\s+)(?:%s(?:\s+%s)?|%s)$|\s*\(\s*%s(?:\s+%s)?\s*\)$"
    % (_CLASS_LABEL, _HOLDING_WORD, _HOLDING_WORD, _CLASS_LABEL, _HOLDING_WORD), re.I)
_UNIT_SUFFIX = re.compile(r"\s+(?:class\s+[\w.-]+\s+)?%s$" % _HOLDING_WORD, re.I)


def strip_class_suffix(name: Any) -> str:
    """The name without a trailing class, series or unit label (see `_CLASS_SUFFIX`), so "<Fund> - Class A" compares as "<Fund>"."""
    text = str(name or "").strip()
    for pattern in (_CLASS_SUFFIX, _UNIT_SUFFIX):
        text = pattern.sub("", text).strip()
    return text


class _OwnFunds:
    """The firm's fund names, normalised once, so a position or LP name resolves to the fund it spells."""

    def __init__(self, funds: List[Dict[str, Any]]):
        self._names = [(f.get("fund_uuid"), normalize_fund(str(f.get("fund_name") or ""))) for f in funds]

    @staticmethod
    def _has_non_us_form(key: str) -> bool:
        return any(t in NON_US_LEGAL_FORMS for t in key.split())

    def _lookalikes(self, text: str, key: str, exact: List[str]) -> List[str]:
        """Funds that differ from the name only by a legal form that exists outside the US (SCSp, SCS, SARL, SICAV),
        when the text being matched carries no legal form at all: "X Fund" fits "X Fund LP" and "X Fund SCSp" alike,
        while "X Fund LP" names the LP fund. They are never matched (the loose key keeps those forms apart); they are
        added to the candidates so the name is reported as one that fits two funds."""
        if any(t in LEGAL_FORMS for t in normalize_fund(text, strict=True).split()):
            return []
        return [u for u, k in self._names if u not in exact and self._has_non_us_form(k)
                and " ".join(t for t in k.split() if t not in NON_US_LEGAL_FORMS) == key]

    def candidates(self, name: Any) -> List[str]:
        """The fund_uuids whose normalised name equals the name. The name as spelled is tried first; only when it
        matches no fund is it tried again with a trailing class or unit label dropped, so a fund that is itself named
        "<Fund> - Series 7" is found by its exact name. A name too short or made only of generic words ("Fund I")
        matches nothing. Loose variants (Blocker, Feeder, Parallel) match only when they normalise to the same
        name, never by substring. A fund that differs only by a non-US legal form is a second candidate."""
        for text in (str(name or ""), strip_class_suffix(name)):
            key = normalize_fund(text)
            if not distinctive_name(key):
                continue
            found = [u for u, k in self._names if k == key]
            if found:
                return found + self._lookalikes(text, key, found)
        return []


def _fund_name(by_uuid: Dict[str, Dict[str, Any]], uuid: Any) -> str:
    return str((by_uuid.get(uuid) or {}).get("fund_name") or uuid or "(no name)")


def _links(funds_by_uuid: Dict[str, Dict[str, Any]], positions: List[Dict[str, Any]],
           index: _OwnFunds, include_hints: bool = True):
    """`({investing fund: {fund it holds: {value, source}}}, circular fund names, ambiguous findings, circular fund
    uuids)`, with a pair that hold each other dropped. `include_hints=False` keeps only the links the warehouse itself shows. An issuer
    name that fits two of the firm's funds is never guessed: it is returned in the ambiguous findings."""
    links = {}  # type: Dict[str, Dict[str, Dict[str, Any]]]
    ambiguous = {}  # type: Dict[Tuple[str, str], Dict[str, Any]]
    for row in positions:
        src, value = row.get("fund_uuid"), _num(row.get("position_value"))
        if src not in funds_by_uuid or value <= 0:
            continue
        dst, source = row.get("invested_fund_uuid"), SOURCE_DATA
        if dst not in funds_by_uuid:
            if not include_hints:
                continue
            # A name never identifies the fund the position sits in.
            found = [u for u in index.candidates(row.get("issuer_name")) if u != src]
            if len(found) > 1:
                key = (src, str(row.get("issuer_name")))
                ambiguous.setdefault(key, {"kind": "position", "fund_uuid": src, "name": row.get("issuer_name"),
                                           "candidates": found, "position_value": 0.0})
                ambiguous[key]["position_value"] += value
            dst, source = (found[0] if len(found) == 1 else None), SOURCE_HINT
        if dst is None or dst == src:
            continue
        entry = links.setdefault(src, {}).setdefault(dst, {"value": 0.0, "source": source})
        entry["value"] += value
        if source == SOURCE_HINT:
            entry["source"] = SOURCE_HINT
    mutual = [(a, b) for a in links for b in links[a] if a in links.get(b, {})]
    circular = sorted({funds_by_uuid[a].get("fund_name") or a for a, _ in mutual})
    circular_funds = sorted({u for pair in mutual for u in pair})
    for a, b in mutual:
        links[a].pop(b, None)
    links = {a: held for a, held in links.items() if held}
    return links, circular, list(ambiguous.values()), circular_funds


def _amount_fits(amount: float, value: float, allowed: float) -> bool:
    """True when `amount` is within `allowed` of `value`; the difference is rounded so an exact gap is not lost to float error."""
    return round(abs(amount - value), 6) <= allowed


def _amount_match(records: List[Dict[str, Any]], value: float, allowed: float) -> Tuple[List[Dict[str, Any]], bool]:
    """The one LP record whose NAV is within `allowed` (an amount, not a share) of `value`. The second value is True when
    more than one record fits, so the answer is ambiguous and nothing is picked. Several records are never added together."""
    fits = [r for r in records if _amount_fits(_num(r.get("lp_nav")), value, allowed)]
    return (fits, False) if len(fits) == 1 else ([], len(fits) > 1)


def match_unlinked_by_amount(funds: List[Dict[str, Any]], positions: List[Dict[str, Any]], lps: List[Dict[str, Any]],
                             only_in: Optional[Dict[int, str]] = None):
    """`(pairs, ambiguous)` for holdings that no Carta link ties to another fund of the firm: a holding of one fund
    and the LP record of a different fund whose NAV is within `UNLINKED_AMOUNT_TOLERANCE` of it, in the currency both
    funds report in. A pair needs both funds to report in the same currency, an amount of at least
    `UNLINKED_MIN_AMOUNT`, and a record whose partner is not an individual. A holding fits the records of every other
    fund, or of the one fund `only_in` names for it, and a record fits the holdings whose own records include it. A
    pair is returned only when the record is the one record that fits the holding and the holding is the one holding
    that fits the record. `pairs` is `[(position row, LP record)]`; `ambiguous` is `[(position row, "records" |
    "positions")]` for a holding that fits more than one record, or whose one record fits more than one holding.
    `only_in` maps a holding's index in `positions` to that fund. Reads its arguments only."""
    code = {f.get("fund_uuid"): _code(f.get("reporting_currency")) for f in funds}
    only_in = only_in or {}

    def fits_here(row: Dict[str, Any], value_key: str) -> bool:
        return (row.get("fund_uuid") in code and code[row.get("fund_uuid")] is not None
                and _num(row.get(value_key)) >= UNLINKED_MIN_AMOUNT)

    records = [r for r in lps if fits_here(r, "lp_nav") and r.get("entity_bucket") != "individual"]
    fitting = {}  # type: Dict[int, List[int]]
    for i, p in enumerate(positions):
        if not fits_here(p, "position_value"):
            continue
        src = p.get("fund_uuid")
        fitting[i] = [j for j, r in enumerate(records)
                      if r.get("fund_uuid") != src and code[r["fund_uuid"]] == code[src]
                      and only_in.get(i, r.get("fund_uuid")) == r.get("fund_uuid")
                      and _amount_fits(_num(r.get("lp_nav")), _num(p.get("position_value")), UNLINKED_AMOUNT_TOLERANCE)]
    pairs = []  # type: List[Tuple[Dict[str, Any], Dict[str, Any]]]
    ambiguous = []  # type: List[Tuple[Dict[str, Any], str]]
    for i, fits in fitting.items():
        if len(fits) > 1:
            ambiguous.append((positions[i], "records"))
        elif fits:
            if sum(fits[0] in other for other in fitting.values()) > 1:
                ambiguous.append((positions[i], "positions"))
            else:
                pairs.append((positions[i], records[fits[0]]))
    return pairs, ambiguous


def detect(funds: List[Dict[str, Any]], positions: List[Dict[str, Any]],
           lps: List[Dict[str, Any]], include_hints: bool = True) -> Dict[str, Any]:
    """What the data says, before any answer from the user: one entry per fund that holds another fund of the firm
    or carries a name or parallel hint, and one per LP record that is one of the firm's own funds.
    `include_hints=False` leaves name-only position links and amount matches out. `findings` lists what could not be
    settled: a name that fits two funds, a linked position whose investor record was not found, and a holding that
    fits more than one investor record by amount."""
    by_uuid = {f["fund_uuid"]: f for f in funds if f.get("fund_uuid")}
    index = _OwnFunds(funds)
    links, circular, ambiguous, circular_funds = _links(by_uuid, positions, index, include_hints)
    held_by = {}  # type: Dict[str, List[str]]
    detected = {}  # type: Dict[str, Dict[str, Any]]
    for src, held in links.items():
        fund = by_uuid[src]
        linked = sum(h["value"] for h in held.values())
        holdings = _num(fund.get("total_active_fmv"))
        detected[src] = {
            "basis": "linked_positions",
            "excluded": _removable(fund, linked),
            "linked_share": (linked / holdings) if holdings > 0 else None,
            "source": SOURCE_HINT if any(h["source"] == SOURCE_HINT for h in held.values()) else SOURCE_DATA,
            "held": [{"fund_uuid": d, "fund_name": by_uuid[d].get("fund_name"), "position_value": h["value"],
                      "source": h["source"]} for d, h in sorted(held.items(), key=lambda kv: -kv[1]["value"])],
        }
        for dst in held:
            held_by.setdefault(dst, []).append(src)
    findings = [dict(a, text=_ambiguous_text(by_uuid, a)) for a in ambiguous]
    own_lps = []
    for row in lps:
        found = [u for u in index.candidates(row.get("partner_name")) if u != row.get("fund_uuid")]
        if not found:
            continue
        if len(found) > 1:
            # The warehouse link settles it: of the funds the name fits, the one that holds this record's fund.
            linked = [u for u in found if links.get(u, {}).get(row.get("fund_uuid"), {}).get("source") == SOURCE_DATA]
            if len(linked) == 1:
                found = linked
            else:
                a = {"kind": "lp_record", "fund_uuid": row.get("fund_uuid"), "name": row.get("partner_name"),
                     "candidates": found}
                findings.append(dict(a, text=_ambiguous_text(by_uuid, a)))
        target = found[0] if len(found) == 1 else None
        corroborated = (target is not None and links.get(target, {}).get(row.get("fund_uuid"), {})
                        .get("source") == SOURCE_DATA)
        if target is not None and not corroborated:
            here, there = (_code(by_uuid[u].get("reporting_currency")) for u in (row.get("fund_uuid"), target))
            if here != there:
                a = {"kind": "lp_record_currency", "fund_uuid": row.get("fund_uuid"), "name": row.get("partner_name"),
                     "candidates": [target], "currencies": (here, there)}
                findings.append(dict(a, text=_currency_text(by_uuid, a)))
        own_lps.append({**row, "matched_fund_uuid": target,
                        "matched_fund_name": by_uuid[target].get("fund_name") if target else None,
                        "match": "name", "source": SOURCE_DATA if corroborated else SOURCE_HINT})
    taken = {(r.get("fund_uuid"), r.get("partner_id")) for r in own_lps}
    covered = {(r["fund_uuid"], r["matched_fund_uuid"]) for r in own_lps}
    # Without LP records (an ERA runs no Query 8) there is nothing to identify a linked position with.
    for src, held in sorted(links.items() if lps else []):
        for dst, entry in sorted(held.items()):
            if entry["source"] != SOURCE_DATA or (dst, src) in covered:
                continue
            matched, text = _identify_record(by_uuid, src, dst, entry["value"], [
                r for r in lps if r.get("fund_uuid") == dst and (dst, r.get("partner_id")) not in taken])
            for r in matched:
                taken.add((dst, r.get("partner_id")))
                own_lps.append({**r, "matched_fund_uuid": src, "matched_fund_name": by_uuid[src].get("fund_name"),
                                "match": "amount", "source": SOURCE_HINT})
            if text:
                findings.append({"kind": "linked_position", "fund_uuid": src, "held_fund_uuid": dst,
                                 "position_value": entry["value"], "text": text})
    if include_hints:
        _identify_unlinked(by_uuid, index, positions, [r for r in lps if (r.get("fund_uuid"), r.get("partner_id")) not in taken],
                           covered, own_lps, findings)
    hints = {}  # type: Dict[str, List[str]]
    for uuid, fund in by_uuid.items():
        words = name_role_words(fund.get("fund_name"))
        if words:
            hints[uuid] = words
    return {"funds": detected, "held_by": held_by, "lp_records": own_lps, "name_hints": hints,
            "circular": circular, "circular_funds": circular_funds, "findings": findings}


def _identify_unlinked(by_uuid, index, positions, records, covered, own_lps, findings):
    """Adds to `own_lps` the LP records `match_unlinked_by_amount` pairs with a holding no warehouse link ties to one
    of the firm's funds, and to `findings` the holdings it could not settle. A holding is a fund's Query 7 rows added up
    (Query 7 has one row per asset): per fund the issuer name ties to when it ties to one, so two spellings of one
    fund's name are one holding, otherwise per issuer name. A holding a name ties to one fund looks for its record in
    that fund alone; a holding whose name fits two funds is already a finding and is left out."""
    totals, order, only_in_key = {}, [], {}  # type: Dict[Tuple[Any, Any], Dict[str, Any]], List[Tuple[Any, Any]], Dict[Tuple[Any, Any], str]
    for row in positions:
        src = row.get("fund_uuid")
        if src not in by_uuid or _num(row.get("position_value")) <= 0 or row.get("invested_fund_uuid") in by_uuid:
            continue
        named = [u for u in index.candidates(row.get("issuer_name")) if u != src]
        if len(named) > 1 or (named and (named[0], src) in covered):
            continue
        key = (src, ("fund", named[0]) if named else ("issuer", row.get("issuer_name")))
        if key not in totals:
            totals[key] = dict(row, position_value=0.0)
            order.append(key)
            if named:
                only_in_key[key] = named[0]
        totals[key]["position_value"] += _num(row.get("position_value"))
    rows = [totals[key] for key in order]
    only_in = {i: only_in_key[key] for i, key in enumerate(order) if key in only_in_key}
    pairs, ambiguous = match_unlinked_by_amount(list(by_uuid.values()), rows, records, only_in)
    for position, record in pairs:
        src = position["fund_uuid"]
        own_lps.append({**record, "matched_fund_uuid": src, "matched_fund_name": by_uuid[src].get("fund_name"),
                        "match": "amount", "source": SOURCE_HINT})
    seen = set()
    for position, why in ambiguous:
        key = (position["fund_uuid"], position.get("issuer_name"), position.get("position_value"), why)
        if key not in seen:
            seen.add(key)
            findings.append({"kind": "unlinked_position", "fund_uuid": position["fund_uuid"],
                             "position_value": _num(position.get("position_value")), "why": why,
                             "text": _unlinked_text(by_uuid, position, why)})


def unsettled_funds(found: Dict[str, Any]) -> Set[str]:
    """Every fund `detect` ties to another fund of the firm in either direction, applied or not: a link that removes
    nothing (zero or negative regulatory AUM), a name match, a mutual pair, a finding that settles no fund, and a fund
    an own-fund LP record names or sits in. None of them is known to have no link, so no answer may rest on there
    being none."""
    out = set(found.get("circular_funds") or [])
    for src, d in found["funds"].items():
        out.add(src)
        out.update(h["fund_uuid"] for h in d["held"])
    for f in found["findings"]:
        out.update(u for u in [f.get("fund_uuid"), f.get("held_fund_uuid"), *(f.get("candidates") or [])] if u)
    for r in found["lp_records"]:
        out.update(u for u in (r.get("fund_uuid"), r.get("matched_fund_uuid")) if u)
    return out


def _removable(fund: Dict[str, Any], linked: float) -> float:
    """What leaves a holding fund's regulatory AUM: the positions it holds in the firm's other funds, never more than
    its gross assets (or its regulatory AUM when gross assets are unknown). Its cash and unfunded commitments stay."""
    aum = max(_num(fund.get("regulatory_aum")), 0.0)
    gross = fund.get("total_gross_assets")
    cap = min(aum, max(_num(gross), 0.0)) if gross is not None else aum
    return round(min(linked, cap), 2)


# What the user does about each kind of finding, one sentence per kind and with no investor or issuer name, for the
# Actions list; the finding's own text (the line above it in the guide) says what was found.
FINDING_ACTIONS = {
    "position": "A position this fund holds fits two of your funds: settle which fund it is from the fund documents.",
    "lp_record": "An LP record in this fund fits two of your funds: settle which fund it is from the fund documents.",
    "lp_record_currency": ("An LP record in this fund is named like one of your funds that reports in another currency, and no "
                           "Carta link shows it: check from the fund documents that it is that fund."),
    "unlinked_position": ("An investor record in another of your funds has the same amount as a position this fund holds, "
                          "but the match is not unique (several records, or several positions): settle from the fund "
                          "documents which record is this position."),
    "linked_position": ("Carta links this fund's position to another of your funds, but no investor record there was "
                        "identified: find the record in the fund documents."),
}


def _ambiguous_text(by_uuid: Dict[str, Dict[str, Any]], finding: Dict[str, Any]) -> str:
    names = " and ".join(_fund_name(by_uuid, u) for u in finding["candidates"])
    where = _fund_name(by_uuid, finding["fund_uuid"])
    if finding["kind"] == "position":
        return ("%s holds a position named %r that fits both %s. Could not tell which of these two funds it is, so "
                "nothing was removed for it." % (where, finding["name"], names))
    return ("In %s the LP record %r fits both %s. Could not tell which of these two funds it is; it was left out as "
            "one of your own funds either way." % (where, finding["name"], names))


def _unlinked_text(by_uuid: Dict[str, Dict[str, Any]], position: Dict[str, Any], why: str) -> str:
    holder = by_uuid[position["fund_uuid"]]
    what = "%s holds a position of %s (%r)" % (holder.get("fund_name") or "(no name)",
                                              format_amount(_code(holder.get("reporting_currency")),
                                                            _num(position.get("position_value"))), position.get("issuer_name"))
    if why == "positions":
        return ("%s, and the one investor record in your other funds with that amount fits more than one position, so "
                "no record was matched to it." % what)
    return ("%s: more than one investor record fits its amount in your other funds, so no record was matched to it." % what)


def _currency_text(by_uuid: Dict[str, Dict[str, Any]], finding: Dict[str, Any]) -> str:
    here, there = finding["currencies"]
    return ("In %s (%s) the LP record %r is named like %s (%s) and no Carta link shows it is that fund, so it rests on "
            "the name alone. It was left out as one of your own funds; check it against the fund documents."
            % (_fund_name(by_uuid, finding["fund_uuid"]), here or "no currency", finding["name"],
               _fund_name(by_uuid, finding["candidates"][0]), there or "no currency"))


def _identify_record(by_uuid, src, dst, value, records):
    """The LP record(s) in `dst` that are `src`'s holding, found by amount, and the finding text when none could be."""
    holder, master = _fund_name(by_uuid, src), _fund_name(by_uuid, dst)
    code = _code(by_uuid[src].get("reporting_currency"))
    base = "%s holds %s of %s (Carta link), but no investor record in %s was identified: linked position, " \
           "investor record not identified" % (holder, format_amount(code, value), master, master)
    if code != _code(by_uuid[dst].get("reporting_currency")):
        return [], base + " (the two funds report in different currencies)."
    matched, ambiguous = _amount_match(records, value, value * AMOUNT_TOLERANCE)
    if matched:
        return matched, ""
    return [], base + (" (more than one investor record fits its amount)." if ambiguous else ".")


def parse_override(spec: Optional[str], funds: List[Dict[str, Any]], flag: str, allow_numbers: bool):
    """`None` (no answer), `suggested`, `none`, or the set of fund_uuids the numbers name."""
    if spec is None:
        return None
    word = spec.strip().lower()
    if word in OVERRIDE_WORDS:
        return word
    if not allow_numbers:
        raise BadOverride("%s %r: use %s" % (flag, spec, " or ".join(OVERRIDE_WORDS)))
    chosen = set()  # type: Set[str]
    for part in spec.split(","):
        part = part.strip()
        if not part.isdigit() or not 1 <= int(part) <= len(funds):
            raise BadOverride("%s %r: use %s, or fund numbers from 1 to %d such as 1,4"
                              % (flag, spec, ", ".join(OVERRIDE_WORDS), len(funds)))
        chosen.add(funds[int(part) - 1]["fund_uuid"])
    return chosen


def needs_confirmation(found: Dict[str, Any]) -> bool:
    """True when the build marks an exclusion unconfirmed because it rests on a name or amount match alone."""
    return (any(d["source"] == SOURCE_HINT and d["excluded"] > 0 for d in found["funds"].values())
            or any(r["source"] == SOURCE_HINT for r in found["lp_records"]))


def _resolve_funds(funds, found, feeders, positions, lps):
    """Per fund_uuid: `{basis, excluded, source, held, linked_share}` that is actually applied.
    An answer drops only the findings that rest on a name or amount match (the fund numbers a user gives are their own answer and confirm those funds), except `none`, which takes nothing out. What the
    warehouse link shows is applied at its own grain, and a fund number only adds a fund that holds other funds:
    what it holds in the firm's funds when a position is found, else its investments."""
    by_uuid = {f["fund_uuid"]: f for f in funds}
    if feeders is None or feeders == "suggested":
        return {u: d for u, d in found["funds"].items() if d["excluded"] > 0}
    if feeders == "none":
        return {}
    linked = {u: d for u, d in detect(funds, positions, lps, include_hints=False)["funds"].items() if d["excluded"] > 0}
    if feeders == "data-only":
        return linked
    chosen = dict(linked)
    for uuid in feeders:
        own = found["funds"].get(uuid, {})
        held = own.get("held", [])
        excluded = own.get("excluded", 0.0) if held else _removable(by_uuid[uuid], _num(by_uuid[uuid].get("total_active_fmv")))
        chosen[uuid] = {"basis": "linked_positions" if held else "fund_holdings", "excluded": excluded,
                        "source": SOURCE_USER, "held": held, "linked_share": own.get("linked_share")}
    return chosen


def _subtract(row: Dict[str, Any], key: str, amount: float, digits: Optional[int] = None) -> None:
    """Take `amount` off `row[key]`: a count never goes below zero, an amount can (a fund's NAV may be negative)."""
    if row.get(key) is None:
        return
    value = _num(row[key]) - amount
    row[key] = round(value, digits) if digits is not None else max(int(round(value)), 0)


def _basis_label(source: Optional[str], confirmed: bool, match: str = "name") -> Optional[str]:
    """How a finding is known, in the words both files print. `match` is how an LP record was found: by `name` or
    by the `amount` of a position in the fund."""
    if source is None:
        return None
    word = "Amount match" if match == "amount" else "Name match"
    return {SOURCE_DATA: "Carta link", SOURCE_USER: "Your answer"}.get(
        source, word if confirmed else word + ", unconfirmed")


def _percent(part: float, whole: float) -> Optional[float]:
    return round(part * 100.0 / whole, 1) if whole > 0 else None


def merge_source(sources: List[Optional[str]]) -> Optional[str]:
    """The weakest evidence wins, except that the user's answer settles it."""
    found = [x for x in sources if x]
    if SOURCE_USER in found:
        return SOURCE_USER
    return SOURCE_HINT if SOURCE_HINT in found else (SOURCE_DATA if found else None)


def _fund_reason(applied: Dict[str, Any]) -> str:
    names = ", ".join(str(h["fund_name"]) for h in applied["held"]) or "another fund of the firm"
    keep = "Its cash and unfunded commitments stay in the firm figure."
    if applied["source"] == SOURCE_USER and not applied["held"]:
        return "You said this fund holds other funds of yours, so its investments are counted in the fund it invests in. " + keep
    share = applied.get("linked_share")
    pct = "" if share is None else " (%d%% of its holdings)" % round(share * 100)
    how = ("the warehouse links the position to the fund" if all(h["source"] == SOURCE_DATA for h in applied["held"])
           else "the position's issuer is named like the fund")
    return "It holds positions in %s%s; %s. Only that amount is counted there. %s" % (names, pct, how, keep)


def apply(data: Dict[str, Any], positions: List[Dict[str, Any]], lps: List[Dict[str, Any]],
          feeders: Optional[str] = None, own_fund_lps: Optional[str] = None,
          include_hints: bool = True) -> Dict[str, Any]:
    """Correct `data` in place and return the `own_funds` block both files show.

    `feeders` and `own_fund_lps` are the user's answers (see `parse_override`); `None` applies what the data
    says and leaves the findings that rest on a name or amount match marked unconfirmed. `include_hints=False` uses the warehouse link alone."""
    funds = data["funds"]
    found = detect(funds, positions, lps, include_hints)
    lp_answer = parse_override(own_fund_lps, funds, "--own-fund-lps", False)
    fund_answer = parse_override(feeders, funds, "--feeders", True)
    answered = fund_answer is not None or lp_answer is not None
    applied = _resolve_funds(funds, found, fund_answer, positions, lps)
    by_uuid = {f["fund_uuid"]: f for f in funds}
    # Unclipped, so a fund with negative regulatory AUM counts here exactly as the firm figure counts it.
    before = {u: _num(f.get("regulatory_aum")) for u, f in by_uuid.items()}

    unsettled = unsettled_funds(found)
    masters = {}  # type: Dict[str, List[str]]
    for src, ap in applied.items():
        for h in ap["held"]:
            masters.setdefault(h["fund_uuid"], []).append(src)
    rows = []
    for fund in funds:
        uuid = fund["fund_uuid"]
        ap = applied.get(uuid)
        words = found["name_hints"].get(uuid, [])
        held_source = merge_source([applied[s]["source"] for s in masters.get(uuid, [])])
        if ap and uuid in masters:
            role, source = "both", merge_source([ap["source"], held_source])
        elif ap:
            role, source = "holds", ap["source"]
        elif uuid in masters:
            role, source = "held", held_source
        elif fund.get("is_parallel_entity") in (True, "true", "True", 1):
            role, source = "parallel", SOURCE_DATA
        elif "parallel" in words:
            role, source = "parallel", SOURCE_HINT
        elif "feeder" in words or "master" in words:
            role, source = "unknown", SOURCE_HINT
        else:
            role, source = "stand-alone", None
        if fund_answer not in (None, "suggested") and not ap and uuid in found["funds"]:
            role, source = "stand-alone", SOURCE_USER
        if uuid in unsettled:
            fund["own_fund_unsettled"] = True
        excluded = round(ap["excluded"], 2) if ap else 0.0
        confirmed = source in (None, SOURCE_DATA, SOURCE_USER)
        interesting = bool(ap or uuid in masters or role != "stand-alone" or words or source == SOURCE_USER)
        if not interesting:
            continue
        fund["role"], fund["role_source"] = role, source
        fund["own_fund_holds"] = [{"fund_name": h["fund_name"], "source": h["source"]} for h in (ap["held"] if ap else [])]
        fund["own_fund_held_by"] = [{"fund_name": by_uuid[s].get("fund_name"), "source": applied[s]["source"]}
                                    for s in masters.get(uuid, [])]
        if excluded:
            fund["raum_excluded"], fund["raum_exclusion_basis"] = excluded, ap["basis"]
        row = {"fund_uuid": uuid, "fund_name": fund.get("fund_name"), "currency": _code(fund.get("reporting_currency")),
               "role": role, "role_label": ROLE_LABELS[role], "role_source": source,
               "role_confirmed": bool(confirmed), "basis_label": _basis_label(source, bool(confirmed)),
               "regulatory_aum": fund.get("regulatory_aum"), "raum_excluded": excluded,
               "raum_counted": round(before[uuid] - excluded, 2) if fund.get("regulatory_aum") is not None else None,
               "exclusion_basis": ap["basis"] if excluded else None, "name_hints": words,
               "holds": [{"fund_name": h["fund_name"], "position_value": round(h["position_value"], 2),
                          "source": h["source"]} for h in (ap["held"] if ap else [])],
               "held_by": [by_uuid[s].get("fund_name") for s in masters.get(uuid, [])]}
        if ap and excluded:
            row["reason"] = _fund_reason(ap)
        elif role == "held":
            row["reason"] = "Other funds of the firm hold positions in it; their assets are counted here."
        elif role == "parallel":
            row["reason"] = ("Carta marks it as a parallel entity." if source == SOURCE_DATA
                             else "Its name says parallel.") + " It invests beside the main fund, so nothing is removed."
        elif role == "unknown":
            row["reason"] = ("Its name says %s, but no position links it to another fund of the firm, so nothing is "
                             "removed. If it holds other funds of yours, give its number." % " / ".join(words))
        elif source == SOURCE_USER:
            row["reason"] = "You said this fund does not hold other funds of yours, so nothing is removed."
        rows.append(row)
    duplicates = _apply_lp_records(data, found, lps, lp_answer)
    return _block(data, rows, duplicates, found, answered, fund_answer, lp_answer, before)


def tag_lp_records(lps: List[Dict[str, Any]], block: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Query 8's records, each with `own_fund` true when `apply` took it out of the counts (`block` is its return
    value). The workbook's Investor List shows all of them, so the filer can see and flip that mark."""
    removed = {(r.get("fund_uuid"), str(r.get("partner_id"))): r for r in block.get("lp_records") or []}
    out = []
    for row in lps:
        own = removed.get((row.get("fund_uuid"), str(row.get("partner_id")))) or {}
        out.append({**row, "own_fund": bool(own), "q16_residency": own.get("q16_residency"),
                    "q16_source": own.get("q16_source"), "q16_suggested": own.get("q16_suggested")})
    return out


def apply_era(data: Dict[str, Any], positions: List[Dict[str, Any]]) -> Dict[str, Any]:
    """The position check alone, for an exempt reporting adviser: only what the warehouse link shows is taken out of
    a fund's assets, and no LP record is removed (a feeder's owners still count for Q16). Name-only findings are
    not used, so nothing is asked."""
    return apply(data, positions, [], feeders="data-only", own_fund_lps="none", include_hints=False)


def q16_residency(fund: Optional[Dict[str, Any]]) -> Optional[str]:
    """Where an own-fund LP record's NAV counts in Q16 (`Q16_RULE`): `non_us` or `us` by the holding fund's own domicile,
    `None` when that fund is not known or not set."""
    outside = (fund or {}).get("organized_outside_us")
    return "non_us" if outside is True else ("us" if outside is False else None)


def _apply_lp_records(data, found, lps, lp_answer):
    """Take the firm's own funds out of Query 2, 3, 4, 6 and the per-fund owner counts; return what left.
    Each fund's Q14 inputs are kept: what its own-fund records committed and the commitments before they left.
    The NAV of each record stays in Q16 under the holding fund's domicile (`Q16_RULE`)."""
    if lp_answer == "none" or not found["lp_records"]:
        return []
    records = found["lp_records"]
    if lp_answer == "data-only":
        records = [r for r in records if r["source"] == SOURCE_DATA]
        if not records:
            return []
    funds_by_uuid = {f["fund_uuid"]: f for f in data["funds"]}
    excluded_funds = {r["fund_uuid"] for r in records}
    # NAV of investors with a country on file, per fund, before and after: the share's denominator.
    known = {}  # type: Dict[str, float]
    for row in lps:
        if row.get("fund_uuid") in excluded_funds and row.get("residency") in ("us", "non_us"):
            known[row["fund_uuid"]] = known.get(row["fund_uuid"], 0.0) + _num(row.get("lp_nav"))
    removed = {}  # type: Dict[str, int]
    placed_by_partner = {}  # type: Dict[Any, Optional[str]]
    for r in records:
        holder = funds_by_uuid.get(r.get("matched_fund_uuid"))
        r["q16_residency"] = q16_residency(holder)
        r["q16_source"] = (holder or {}).get("domicile_source") if r["q16_residency"] else None
        r["q16_suggested"] = r["q16_source"] == SOURCE_HINT
        key = str(r.get("partner_id"))
        placed_by_partner[key] = r["q16_residency"] if placed_by_partner.get(key, r["q16_residency"]) == r["q16_residency"] else None
    for r in records:
        fund, demo = funds_by_uuid[r["fund_uuid"]], data["investor_demographics"].get(r["fund_uuid"])
        for key in ("beneficial_owners_lp", "total_beneficial_owners"):
            _subtract(fund, key, 1)
        removed[r["fund_uuid"]] = removed.get(r["fund_uuid"], 0) + 1
        if r.get("residency") in ("us", "non_us"):
            known[r["fund_uuid"]] -= _num(r.get("lp_nav"))
        if r["q16_residency"]:
            known[r["fund_uuid"]] = known.get(r["fund_uuid"], 0.0) + _num(r.get("lp_nav"))
        if demo is None:
            continue
        # Q14 counts these records as the adviser's related persons, over the commitments before they left.
        demo.setdefault("committed_before_removal", demo.get("total_committed_all_partners"))
        committed = _num(r.get("lp_committed"))
        demo["own_fund_committed"] = round(_num(demo.get("own_fund_committed")) + committed, 2)
        demo["own_fund_records"] = int(_num(demo.get("own_fund_records"))) + 1
        confirmed = r["source"] == SOURCE_DATA
        demo["own_fund_source"] = (SOURCE_DATA if confirmed and demo.get("own_fund_source") in (None, SOURCE_DATA)
                                   else SOURCE_HINT)
        for key in ("lp_investors", "total_active_investors"):
            _subtract(demo, key, 1)
        _subtract(demo, RESIDENCY_COUNT_FIELDS.get(r.get("residency"), ""), 1)
        _subtract(demo, TYPE_FIELDS.get(r.get("entity_bucket"), ""), 1)
        nav = _num(r.get("lp_nav"))
        _subtract(demo, RESIDENCY_NAV_FIELDS.get(r.get("residency"), ""), nav, 2)
        if r["q16_residency"]:
            # The NAV moves to the holding fund's place and stays in the fund's total LP NAV.
            _subtract(demo, RESIDENCY_NAV_FIELDS[r["q16_residency"]], -nav, 2)
        else:
            _subtract(demo, "total_lp_nav", nav, 2)
        for key in ("total_lp_committed", "total_committed_all_partners"):
            _subtract(demo, key, committed, 2)
    for uuid in excluded_funds:
        fund = funds_by_uuid[uuid]
        fund["own_fund_lp_removed"] = removed[uuid]
        fund["q13_note"] = _q13_note(removed[uuid], _num(fund.get("total_beneficial_owners")))
        demo = data["investor_demographics"].get(uuid)
        if demo is None:
            continue
        counted = _num(demo.get("lp_investors")) - _num(demo.get("lp_investors_no_country_on_file"))
        demo["pct_non_us_lp_investors"] = _percent(_num(demo.get("non_us_lp_investors")), counted)
        demo["pct_non_us_lp_nav"] = _percent(_num(demo.get("non_us_lp_nav")), known.get(uuid, 0.0))
    firm_ids = {str(r["partner_id"]) for r in records if r.get("partner_id") is not None}
    kept, dropped = [], []
    for row in data.get("lp_detail") or []:
        (dropped if str(row.get("partner_id")) in firm_ids else kept).append(row)
    if "lp_detail" in data:
        data["lp_detail"] = kept
    _firm_counts(data, dropped)
    _currency_nav(data, dropped, placed_by_partner)
    return records


def _q13_note(removed: int, left: float) -> str:
    """Q13 is the count after the own-fund records leave; the note says how many left and what remains."""
    note = ("%d LP record%s that %s your own funds left out of Q13. Q13 is the count after they were removed (%d)."
            % (removed, "" if removed == 1 else "s", "is one of" if removed == 1 else "are", left))
    if left <= 0:
        note += " Every investor record in this fund was one of your own funds."
    return note


def _firm_counts(data, dropped):
    agg = data.get("firm_aggregates")
    if not agg or not dropped:
        return
    seen = {}  # type: Dict[Any, str]
    for row in dropped:
        seen.setdefault(row["partner_id"], row.get("firm_residency"))
    for residency in seen.values():
        _subtract(agg, "total_lp_investors", 1)
        _subtract(agg, RESIDENCY_COUNT_FIELDS.get(residency, ""), 1)
    counted = _num(agg.get("total_lp_investors")) - _num(agg.get("lp_investors_no_country_on_file"))
    agg["pct_non_us_lp_investors"] = _percent(_num(agg.get("non_us_lp_investors")), counted)


def _currency_nav(data, dropped, placed_by_partner):
    by_currency = {_code(r.get("reporting_currency")): r for r in data.get("lp_nav_by_currency") or []}
    touched = set()  # type: Set[Optional[str]]
    for row in dropped:
        code = _code(row.get("reporting_currency"))
        target = by_currency.get(code)
        if target is None:
            continue
        nav = _num(row.get("lp_nav"))
        placed = placed_by_partner.get(str(row.get("partner_id")))
        _subtract(target, RESIDENCY_NAV_FIELDS.get(row.get("residency"), ""), nav, 2)
        if placed:
            _subtract(target, RESIDENCY_NAV_FIELDS[placed], -nav, 2)
        else:
            _subtract(target, "total_lp_nav", nav, 2)
        touched.add(code)
    for code in touched:
        target = by_currency[code]
        counted = _num(target.get("us_lp_nav")) + _num(target.get("non_us_lp_nav"))
        target["pct_non_us_lp_nav"] = _percent(_num(target.get("non_us_lp_nav")), counted)


def _block(data, rows, records, found, answered, fund_answer, lp_answer, before):
    by_currency = {}  # type: Dict[Optional[str], Dict[str, Any]]
    for fund in data["funds"]:
        code = _code(fund.get("reporting_currency"))
        entry = by_currency.setdefault(code, {"currency": code, "before": 0.0, "excluded": 0.0, "after": 0.0,
                                              "funds_excluded": 0})
        entry["before"] += before[fund["fund_uuid"]]
        entry["excluded"] += _num(fund.get("raum_excluded"))
        entry["funds_excluded"] += 1 if _num(fund.get("raum_excluded")) else 0
    for entry in by_currency.values():
        entry["after"] = entry["before"] - entry["excluded"]
        for key in ("before", "excluded", "after"):
            entry[key] = round(entry[key], 2)
    currency_of = {f["fund_uuid"]: _code(f.get("reporting_currency")) for f in data["funds"]}
    lp_rows, per_currency = [], {}  # type: List[Dict[str, Any]], Dict[Optional[str], Dict[str, Any]]
    for r in records:
        source = r["source"]
        lp_rows.append({
            "fund_uuid": r["fund_uuid"], "fund_name": next(
                (f.get("fund_name") for f in data["funds"] if f["fund_uuid"] == r["fund_uuid"]), None),
            "partner_id": r.get("partner_id"), "partner_name": r.get("partner_name"), "match": r.get("match", "name"),
            "matched_fund_name": r.get("matched_fund_name"), "currency": currency_of.get(r["fund_uuid"]),
            "lp_nav": r.get("lp_nav"), "source": source, "confirmed": source == SOURCE_DATA,
            "q16_residency": r.get("q16_residency"), "q16_source": r.get("q16_source"),
            "q16_suggested": bool(r.get("q16_suggested")),
            "basis_label": _basis_label(source, source == SOURCE_DATA, r.get("match", "name"))})
        entry = per_currency.setdefault(currency_of.get(r["fund_uuid"]), {"currency": currency_of.get(r["fund_uuid"]),
                                                                          "records": 0, "nav": 0.0})
        entry["records"] += 1
        entry["nav"] = round(entry["nav"] + _num(r.get("lp_nav")), 2)
    suggested = sum(1 for r in lp_rows if r["q16_suggested"])
    detected = any(r["raum_excluded"] for r in rows) or bool(records)
    unconfirmed_funds = [r["fund_name"] for r in rows if r["raum_excluded"] and not r["role_confirmed"]]
    return {
        "status": "checked",
        "detected": detected,
        "signals": {
            "position_link": "invested_fund_uuid on AGGREGATE_INVESTMENTS_HISTORY",
            "position_name": "issuer name spelled like one of the firm's funds",
            "lp_name": "LP name spelled like one of the firm's funds",
            "parallel_flag": "FUNDS.is_parallel_entity",
            "name_words": "feeder, blocker, master, parallel in the fund name",
        },
        "unavailable": ["a feeder or master field (Carta holds none)",
                        "the fund-of-funds parent link (DBT_SNAPSHOTS, outside this role)"],
        "answered": answered,
        "q16_suggested_records": suggested,
        "q16_suggested_note": Q16_SUGGESTED_NOTE.format(n=suggested) if suggested else "",
        "feeders_answer": fund_answer if isinstance(fund_answer, str) or fund_answer is None else "numbers",
        "own_fund_lps_answer": lp_answer,
        "needs_confirmation": needs_confirmation(found),
        "unconfirmed_funds": unconfirmed_funds,
        "unconfirmed_lp_records": sum(1 for r in lp_rows if not r["confirmed"]),
        "circular": found["circular"],
        "findings": [f["text"] for f in found["findings"]],
        "finding_items": [{"kind": f["kind"], "fund_uuid": f["fund_uuid"]} for f in found["findings"]],
        "funds": rows,
        "raum_by_currency": [by_currency[k] for k in sorted(by_currency, key=lambda c: (c is None, c or ""))],
        "lp_records": lp_rows,
        "lp_excluded_by_currency": [per_currency[k] for k in sorted(per_currency, key=lambda c: (c is None, c or ""))],
    }


def _effect_lines(funds: List[Dict[str, Any]], found: Dict[str, Any],
                  linked: Optional[Dict[str, Dict[str, Any]]] = None) -> List[str]:
    """The money the findings take out, per currency, in plain words: regulatory AUM and the LP records that leave.
    With `linked` (the funds the warehouse link alone takes out) only what "Keep them in" would not remove is counted:
    a fund's name-only part, and the records that rest on a name or amount match. Cash and unfunded commitments stay in,
    so the line says so."""
    code = {f["fund_uuid"]: _code(f.get("reporting_currency")) for f in funds}
    raum = {}  # type: Dict[Optional[str], float]
    for uuid, d in found["funds"].items():
        part = d["excluded"] - (linked.get(uuid, {}).get("excluded", 0.0) if linked is not None else 0.0)
        if part > 0:
            raum[code[uuid]] = raum.get(code[uuid], 0.0) + part
    records = {}  # type: Dict[Optional[str], List[float]]
    for r in found["lp_records"]:
        if linked is None or r["source"] == SOURCE_HINT:
            entry = records.setdefault(code[r["fund_uuid"]], [0, 0.0])
            entry[0] += 1
            entry[1] += _num(r.get("lp_nav"))
    out = []
    for c in sorted(set(raum) | set(records), key=lambda x: (x is None, x or "")):
        parts = []
        if raum.get(c):
            parts.append("%s comes out of regulatory AUM (the assets held through other funds of yours; each fund's "
                         "cash and unfunded commitments stay in)" % format_amount(c, raum[c]))
        if records.get(c):
            n, nav = records[c]
            parts.append("%d LP record%s (%s of NAV) leave%s the investor counts and owners; %s NAV stays in Q16"
                         % (n, "" if n == 1 else "s", format_amount(c, nav), "s" if n == 1 else "",
                               "its" if n == 1 else "their"))
        out.append("%s: %s" % (c or "No currency set", "; ".join(parts)))
    return out


def _name_only_effect(funds: List[Dict[str, Any]], positions: List[Dict[str, Any]], found: Dict[str, Any]) -> List[str]:
    """What the build takes out that rests on a name or amount match alone: the effect minus what the warehouse link
    alone would take out."""
    return _effect_lines(funds, found, detect(funds, positions, [], include_hints=False)["funds"])


def summary(funds: List[Dict[str, Any]], positions: List[Dict[str, Any]], lps: List[Dict[str, Any]],
            era: bool = False) -> List[str]:
    """Plain lines for the skill to read before it builds: what is applied without a question, what rests on
    a name or amount match, what it takes out, and whether an exclusion needs review. Fund numbers are the ones `funds` prints. An exempt reporting
    adviser uses the warehouse link alone, so nothing rests on a name or amount match and nothing is asked."""
    found = detect(funds, positions, [] if era else lps, include_hints=not era)
    number = {f["fund_uuid"]: i for i, f in enumerate(funds, 1)}
    name = {f["fund_uuid"]: f.get("fund_name") or "(no name)" for f in funds}
    data_lines, hint_lines = [], []
    for uuid, d in found["funds"].items():
        if d["excluded"] <= 0:
            continue
        kind = "holds other funds of yours (%d%% of its holdings)" % round(d["linked_share"] * 100) \
            if d["linked_share"] is not None else "holds other funds of yours"
        targets = ", ".join(str(h["fund_name"]) for h in d["held"])
        (data_lines if d["source"] == SOURCE_DATA else hint_lines).append(
            "%d. %s: %s, through %s" % (number[uuid], name[uuid], kind, targets))
    for r in found["lp_records"]:
        how = "has the amount of a position one of your funds holds" if r.get("match") == "amount" else "is one of your own funds"
        line = "%d. %s: LP record %r %s" % (number[r["fund_uuid"]], name[r["fund_uuid"]], r.get("partner_name"), how)
        (data_lines if r["source"] == SOURCE_DATA else hint_lines).append(line)
    out = ["Own funds counted twice, applied from the warehouse link (no question):"]
    out += data_lines or ["none"]
    if not era:
        out.append(NAME_OR_AMOUNT_HEADING + " (default: removed, marked unconfirmed):")
        out += hint_lines or ["none"]
    named = [("%d. %s" % (number[u], name[u])) for u in found["name_hints"]
             if u not in found["funds"] and any(w in ("feeder", "master") for w in found["name_hints"][u])]
    if named and not era:
        out.append("Name says feeder or master, no link found (nothing removed unless you give its number):")
        out += named
    if found["findings"]:
        out.append("Could not settle (the user settles these from the fund documents):")
        out += [f["text"] for f in found["findings"]]
    effect = _effect_lines(funds, found)
    out.append("What the build takes out, per currency:")
    out += effect or ["nothing"]
    if not era:
        out.append(NAME_ONLY_EFFECT_HEADING)
        out += _name_only_effect(funds, positions, found) or ["nothing"]
    out.append("ask: %s" % ("yes" if not era and needs_confirmation(found) else "no"))
    return out


def intake_lines(funds: List[Dict[str, Any]], positions: List[Dict[str, Any]], lps: List[Dict[str, Any]],
                 era: bool = False) -> Tuple[List[str], bool]:
    """Detailed evidence and whether intake should set the suggested exclusion flags. Show what the
    build takes out, per currency, and how much of it rests on a name or amount match alone. The same `detect` and
    `_effect_lines` as `summary`, so this text and the build agree."""
    found = detect(funds, positions, [] if era else lps, include_hints=not era)
    effect = _effect_lines(funds, found)
    out = []  # type: List[str]
    if not effect:
        out.append("Own funds: none of your funds holds another of your funds, so nothing is taken out.")
    else:
        out.append("Own funds taken out so they are not counted twice:")
        out += effect
        if not era:
            name_only = _name_only_effect(funds, positions, found)
            if name_only:
                out.append(NAME_ONLY_EFFECT_HEADING)
                out += name_only
    if found["findings"]:
        out.append("Could not settle:")
        out += [f["text"] for f in found["findings"]]
    return out, (not era and needs_confirmation(found))
