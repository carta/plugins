# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Find the money a firm's own funds count twice, and take it out of the firm-level figures.

A feeder's assets are its master's, and an LP record named like another of the firm's funds is the
firm's own fund, not an investor. Both inflate Item 5.F.(2), 5.F.(3), 5.D, Q13 and Q16 when every
fund and every LP record is added up. This module reads two saved results and corrects the data
file `build_form_adv_data.py` writes; it is imported by that script and runs no query.

Query 7 (positions in pooled vehicles) and Query 8 (LP records per fund) are the inputs. Signals,
strongest first:

1. `data`: a position whose `invested_fund_uuid` is another fund of the firm. The warehouse itself
   says the position is an investment in that fund.
2. `hint`: a position whose issuer, or an LP record whose name, equals the name of another of the firm's
   funds once normalised (case, punctuation and legal suffixes ignored; a name that only adds
   "co-invest" or "offshore" is a different vehicle), and a fund name with "feeder", "blocker",
   "master" or "parallel" in it. A name never identifies the fund the position or record sits in.
   Names prove less than a link, so they are marked unconfirmed until the user answers, and a name
   word alone never removes money.

`FUNDS.is_parallel_entity` marks a parallel vehicle (`data`). Carta holds no feeder or master field, so
a role is never read from one.

What is taken out, at the grain the evidence has:

* a fund whose holdings are (almost) all positions in the firm's other funds is a feeder: its whole
  regulatory AUM leaves the firm figure and stays on the fund's own row;
* a fund that holds some assets directly and some through another fund of the firm loses only that
  position's value;
* an LP record that is one of the firm's own funds leaves the investor counts, owners and look-through,
  record by record, with its NAV. The rest of the fund's investors stay.
"""
import re
from typing import Any, Dict, List, Optional, Set, Tuple

from sec_adviser_lookup import MIN_SEC_NAME_CHARS, _distinctive, normalize_fund

# A fund whose holdings are at least this share positions in the firm's other funds is a feeder.
FEEDER_SHARE = 0.95
SOURCE_DATA = "data"
SOURCE_HINT = "hint"
SOURCE_USER = "user"
ROLE_LABELS = {"stand-alone": "Stand-alone", "feeder": "Feeder", "master": "Master", "parallel": "Parallel",
               "unknown": "Unknown"}
# `suggested`: take the findings as they are (confirms the name-only ones); `data-only`: keep what the
# warehouse link shows and drop the name-only findings; `none`: take nothing out.
OVERRIDE_WORDS = ("suggested", "data-only", "none")

_FEEDER_WORD = re.compile(r"\b(feeder|blocker)\b", re.I)
_MASTER_WORD = re.compile(r"\bmaster\b", re.I)
_PARALLEL_WORD = re.compile(r"\bparallel\b", re.I)

_LP_COUNT_BY_RESIDENCY = {
    "us": "us_lp_investors", "non_us": "non_us_lp_investors", "no_country": "lp_investors_no_country_on_file"}
_BUCKET_FIELD = {
    "individual": "individual_investors", "trust_foundation": "trust_foundation_investors",
    "corporate": "corporate_investors", "pension_plan": "pension_plan_investors",
    "other_fund": "fund_investors", "uncategorized": "uncategorized_investors"}
_NAV_BY_RESIDENCY = {"us": "us_lp_nav", "non_us": "non_us_lp_nav", "no_country": "no_country_lp_nav"}


class BadOverride(Exception):
    """A user's answer that names no fund or no word this module knows."""


def _num(value: Any) -> float:
    try:
        return float(value) if value is not None else 0.0
    except (TypeError, ValueError):
        return 0.0


def _code(value: Any) -> Optional[str]:
    text = str(value or "").strip().upper()
    return text or None


class _OwnFunds:
    """The firm's fund names, normalised once, so a position or LP name resolves to the fund it spells."""

    def __init__(self, funds: List[Dict[str, Any]]):
        self._names = [(f.get("fund_uuid"), normalize_fund(str(f.get("fund_name") or ""))) for f in funds]

    def candidates(self, name: Any) -> List[str]:
        """The fund_uuids whose normalised name equals the name. A name too short or made only of generic
        words ("Fund I") matches nothing."""
        key = normalize_fund(str(name or ""))
        if len(key) < MIN_SEC_NAME_CHARS or not _distinctive(key):
            return []
        return [u for u, k in self._names if k == key]


def _links(funds_by_uuid: Dict[str, Dict[str, Any]], positions: List[Dict[str, Any]],
           index: _OwnFunds, include_hints: bool = True) -> Tuple[Dict[str, Dict[str, Dict[str, Any]]], List[str]]:
    """`{investing fund: {fund it holds: {value, source}}}`, with a pair that hold each other dropped.
    `include_hints=False` keeps only the links the warehouse itself shows."""
    links = {}  # type: Dict[str, Dict[str, Dict[str, Any]]]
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
            dst, source = (found[0] if len(found) == 1 else None), SOURCE_HINT
        if dst is None or dst == src:
            continue
        entry = links.setdefault(src, {}).setdefault(dst, {"value": 0.0, "source": source})
        entry["value"] += value
        if source == SOURCE_HINT:
            entry["source"] = SOURCE_HINT
    mutual = [(a, b) for a in links for b in links[a] if a in links.get(b, {})]
    circular = sorted({funds_by_uuid[a].get("fund_name") or a for a, _ in mutual})
    for a, b in mutual:
        links[a].pop(b, None)
    links = {a: held for a, held in links.items() if held}
    return links, circular


def detect(funds: List[Dict[str, Any]], positions: List[Dict[str, Any]],
           lps: List[Dict[str, Any]], include_hints: bool = True) -> Dict[str, Any]:
    """What the data says, before any answer from the user: one entry per fund that holds another fund of
    the firm or carries a name or parallel hint, and one per LP record that is one of the firm's own funds.
    `include_hints=False` leaves name-only position links out of `funds`."""
    by_uuid = {f["fund_uuid"]: f for f in funds if f.get("fund_uuid")}
    index = _OwnFunds(funds)
    links, circular = _links(by_uuid, positions, index, include_hints)
    held_by = {}  # type: Dict[str, List[str]]
    detected = {}  # type: Dict[str, Dict[str, Any]]
    for src, held in links.items():
        fund = by_uuid[src]
        linked = sum(h["value"] for h in held.values())
        holdings = _num(fund.get("total_active_fmv"))
        aum = max(_num(fund.get("regulatory_aum")), 0.0)
        whole = holdings > 0 and linked >= FEEDER_SHARE * holdings
        detected[src] = {
            "basis": "whole_fund" if whole else "linked_positions",
            "excluded": aum if whole else min(linked, aum),
            "linked_share": (linked / holdings) if holdings > 0 else None,
            "source": SOURCE_HINT if any(h["source"] == SOURCE_HINT for h in held.values()) else SOURCE_DATA,
            "held": [{"fund_uuid": d, "fund_name": by_uuid[d].get("fund_name"), "position_value": h["value"],
                      "source": h["source"]} for d, h in sorted(held.items(), key=lambda kv: -kv[1]["value"])],
        }
        for dst in held:
            held_by.setdefault(dst, []).append(src)
    own_lps = []
    for row in lps:
        found = [u for u in index.candidates(row.get("partner_name")) if u != row.get("fund_uuid")]
        if not found:
            continue
        target = found[0] if len(found) == 1 else None
        corroborated = (target is not None and links.get(target, {}).get(row.get("fund_uuid"), {})
                        .get("source") == SOURCE_DATA)
        own_lps.append({**row, "matched_fund_uuid": target,
                        "matched_fund_name": by_uuid[target].get("fund_name") if target else None,
                        "source": SOURCE_DATA if corroborated else SOURCE_HINT})
    hints = {}  # type: Dict[str, List[str]]
    for uuid, fund in by_uuid.items():
        name = str(fund.get("fund_name") or "")
        words = [w for w, pat in (("feeder", _FEEDER_WORD), ("master", _MASTER_WORD), ("parallel", _PARALLEL_WORD))
                 if pat.search(name)]
        if words:
            hints[uuid] = words
    return {"funds": detected, "held_by": held_by, "lp_records": own_lps, "name_hints": hints,
            "circular": circular}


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
    """True when something the default applies rests on names alone, so the user is asked once."""
    return (any(d["source"] == SOURCE_HINT and d["excluded"] > 0 for d in found["funds"].values())
            or any(r["source"] == SOURCE_HINT for r in found["lp_records"]))


def _resolve_funds(funds, found, feeders, positions, lps):
    """Per fund_uuid: `{basis, excluded, source, held, linked_share}` that is actually applied.
    An answer drops or confirms only the name-only findings, except `none`, which takes nothing out. What the
    warehouse link shows is applied at its own grain, and a fund number only adds a whole-fund feeder on top."""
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
        chosen[uuid] = {"basis": "whole_fund", "excluded": max(_num(by_uuid[uuid].get("regulatory_aum")), 0.0),
                        "source": SOURCE_USER, "held": own.get("held", []), "linked_share": own.get("linked_share")}
    return chosen


def _excluded_outside_us(fund: Dict[str, Any], applied: Dict[str, Any], excluded: float,
                         by_uuid: Dict[str, Dict[str, Any]]) -> float:
    """The part of `excluded` that also leaves the Item 5.F.(3) figure: an amount leaves it only when the fund it
    leaves and the fund that counts it now are both organized outside the US. A whole-fund feeder's amount is
    split by each held position's share of what it holds in the firm's funds."""
    if fund.get("organized_outside_us") is not True:
        return 0.0
    held = applied["held"]
    total = sum(h["position_value"] for h in held)
    if total <= 0:
        return 0.0
    outside = sum(h["position_value"] for h in held
                  if by_uuid.get(h["fund_uuid"], {}).get("organized_outside_us") is True)
    return round(min(excluded * outside / total, excluded), 2)


def _subtract(row: Dict[str, Any], key: str, amount: float, digits: Optional[int] = None) -> None:
    """Take `amount` off `row[key]`: a count never goes below zero, an amount can (a fund's NAV may be negative)."""
    if row.get(key) is None:
        return
    value = _num(row[key]) - amount
    row[key] = round(value, digits) if digits is not None else max(int(round(value)), 0)


def _basis_label(source: Optional[str], confirmed: bool) -> Optional[str]:
    """How a finding is known, in the words both files print."""
    if source is None:
        return None
    return {SOURCE_DATA: "Carta link", SOURCE_USER: "Your answer"}.get(
        source, "Name match" if confirmed else "Name match, unconfirmed")


def _percent(part: float, whole: float) -> Optional[float]:
    return round(part * 100.0 / whole, 1) if whole > 0 else None


def _fund_reason(applied: Dict[str, Any], role: str) -> str:
    names = ", ".join(str(h["fund_name"]) for h in applied["held"]) or "another fund of the firm"
    if applied["source"] == SOURCE_USER:
        return "You said this fund is a feeder, so all of its assets are counted in the fund it invests in."
    share = applied.get("linked_share")
    pct = "" if share is None else " (%d%% of its holdings)" % round(share * 100)
    how = ("the warehouse links the position to the fund" if applied["source"] == SOURCE_DATA
           else "the position's issuer is named like the fund")
    if role == "feeder":
        return "Its holdings are positions in %s%s; %s. Its assets are counted there." % (names, pct, how)
    return "It holds part of its assets through %s%s; %s. That position is counted there." % (names, pct, how)


def apply(data: Dict[str, Any], positions: List[Dict[str, Any]], lps: List[Dict[str, Any]],
          feeders: Optional[str] = None, own_fund_lps: Optional[str] = None) -> Dict[str, Any]:
    """Correct `data` in place and return the `own_funds` block both files show.

    `feeders` and `own_fund_lps` are the user's answers (see `parse_override`); `None` applies what the data
    says and leaves names-only findings marked unconfirmed."""
    funds = data["funds"]
    found = detect(funds, positions, lps)
    lp_answer = parse_override(own_fund_lps, funds, "--own-fund-lps", False)
    fund_answer = parse_override(feeders, funds, "--feeders", True)
    answered = fund_answer is not None or lp_answer is not None
    applied = _resolve_funds(funds, found, fund_answer, positions, lps)
    by_uuid = {f["fund_uuid"]: f for f in funds}
    before = {u: max(_num(f.get("regulatory_aum")), 0.0) for u, f in by_uuid.items()}

    masters = {}  # type: Dict[str, List[str]]
    for src, ap in applied.items():
        for h in ap["held"]:
            masters.setdefault(h["fund_uuid"], []).append(src)
    rows = []
    for fund in funds:
        uuid = fund["fund_uuid"]
        ap = applied.get(uuid)
        words = found["name_hints"].get(uuid, [])
        if ap and ap["basis"] == "whole_fund":
            role, source = "feeder", ap["source"]
        elif uuid in masters:
            role = "master"
            source = SOURCE_HINT if any(applied[s]["source"] == SOURCE_HINT for s in masters[uuid]) else SOURCE_DATA
            if any(applied[s]["source"] == SOURCE_USER for s in masters[uuid]):
                source = SOURCE_USER
        elif fund.get("is_parallel_entity") in (True, "true", "True", 1):
            role, source = "parallel", SOURCE_DATA
        elif "parallel" in words:
            role, source = "parallel", SOURCE_HINT
        elif "feeder" in words or "master" in words:
            role, source = "unknown", SOURCE_HINT
        elif ap:
            role, source = "stand-alone", ap["source"]
        else:
            role, source = "stand-alone", None
        if fund_answer not in (None, "suggested") and not ap and uuid in found["funds"]:
            role, source = "stand-alone", SOURCE_USER
        excluded = round(ap["excluded"], 2) if ap else 0.0
        confirmed = source in (None, SOURCE_DATA) or source == SOURCE_USER or (source == SOURCE_HINT and answered)
        interesting = bool(ap or uuid in masters or role != "stand-alone" or words or source == SOURCE_USER)
        if not interesting:
            continue
        fund["role"], fund["role_source"] = role, source
        if excluded:
            fund["raum_excluded"], fund["raum_exclusion_basis"] = excluded, ap["basis"]
            fund["raum_excluded_outside_us"] = _excluded_outside_us(fund, ap, excluded, by_uuid)
        row = {"fund_uuid": uuid, "fund_name": fund.get("fund_name"), "currency": _code(fund.get("reporting_currency")),
               "role": role, "role_label": ROLE_LABELS[role], "role_source": source,
               "role_confirmed": bool(confirmed), "basis_label": _basis_label(source, bool(confirmed)),
               "regulatory_aum": fund.get("regulatory_aum"), "raum_excluded": excluded,
               "raum_excluded_outside_us": fund.get("raum_excluded_outside_us", 0.0),
               "raum_counted": round(before[uuid] - excluded, 2) if fund.get("regulatory_aum") is not None else None,
               "exclusion_basis": ap["basis"] if excluded else None, "name_hints": words,
               "holds": [{"fund_name": h["fund_name"], "position_value": round(h["position_value"], 2),
                          "source": h["source"]} for h in (ap["held"] if ap else [])],
               "held_by": [by_uuid[s].get("fund_name") for s in masters.get(uuid, [])]}
        if ap and excluded:
            row["reason"] = _fund_reason(ap, role)
        elif role == "master":
            row["reason"] = "Other funds of the firm hold positions in it; their assets are counted here."
        elif role == "parallel":
            row["reason"] = ("Carta marks it as a parallel entity." if source == SOURCE_DATA
                             else "Its name says parallel.") + " It invests beside the main fund, so nothing is removed."
        elif role == "unknown":
            row["reason"] = ("Its name says %s, but no position links it to another fund of the firm, so nothing is "
                             "removed. If it is a feeder, give its number." % " / ".join(words))
        elif source == SOURCE_USER:
            row["reason"] = "You said this fund is not a feeder, so nothing is removed."
        rows.append(row)
    duplicates = _apply_lp_records(data, found, lps, lp_answer)
    return _block(data, rows, duplicates, found, answered, fund_answer, lp_answer, before)


def _apply_lp_records(data, found, lps, lp_answer):
    """Take the firm's own funds out of Query 2, 3, 4, 6 and the per-fund owner counts; return what left."""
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
    for r in records:
        fund, demo = funds_by_uuid[r["fund_uuid"]], data["investor_demographics"].get(r["fund_uuid"])
        for key in ("beneficial_owners_lp", "total_beneficial_owners"):
            _subtract(fund, key, 1)
        if r.get("residency") in ("us", "non_us"):
            known[r["fund_uuid"]] -= _num(r.get("lp_nav"))
        if demo is None:
            continue
        for key in ("lp_investors", "total_active_investors"):
            _subtract(demo, key, 1)
        _subtract(demo, _LP_COUNT_BY_RESIDENCY.get(r.get("residency"), ""), 1)
        _subtract(demo, _BUCKET_FIELD.get(r.get("entity_bucket"), ""), 1)
        nav, committed = _num(r.get("lp_nav")), _num(r.get("lp_committed"))
        _subtract(demo, "total_lp_nav", nav, 2)
        if r.get("residency") == "non_us":
            _subtract(demo, "non_us_lp_nav", nav, 2)
        for key in ("total_lp_committed", "total_committed_all_partners"):
            _subtract(demo, key, committed, 2)
    for uuid in excluded_funds:
        demo = data["investor_demographics"].get(uuid)
        if demo is None:
            continue
        counted = _num(demo.get("lp_investors")) - _num(demo.get("lp_investors_no_country_on_file"))
        demo["pct_non_us_lp_investors"] = _percent(_num(demo.get("non_us_lp_investors")), counted)
        demo["pct_non_us_lp_nav"] = _percent(_num(demo.get("non_us_lp_nav")), known.get(uuid, 0.0))
        if _num(demo.get("total_committed_all_partners")) > 0:
            demo["pct_gp_commitment"] = _percent(_num(demo.get("total_gp_committed")),
                                                 _num(demo["total_committed_all_partners"]))
    firm_ids = {str(r["partner_id"]) for r in records if r.get("partner_id") is not None}
    kept, dropped = [], []
    for row in data.get("lp_detail") or []:
        (dropped if str(row.get("partner_id")) in firm_ids else kept).append(row)
    if "lp_detail" in data:
        data["lp_detail"] = kept
    _firm_counts(data, dropped)
    _currency_nav(data, dropped)
    return records


def _firm_counts(data, dropped):
    agg = data.get("firm_aggregates")
    if not agg or not dropped:
        return
    seen = {}  # type: Dict[Any, str]
    for row in dropped:
        seen.setdefault(row["partner_id"], row.get("firm_residency"))
    for residency in seen.values():
        _subtract(agg, "total_lp_investors", 1)
        _subtract(agg, _LP_COUNT_BY_RESIDENCY.get(residency, ""), 1)
    counted = _num(agg.get("total_lp_investors")) - _num(agg.get("lp_investors_no_country_on_file"))
    agg["pct_non_us_lp_investors"] = _percent(_num(agg.get("non_us_lp_investors")), counted)


def _currency_nav(data, dropped):
    by_currency = {_code(r.get("reporting_currency")): r for r in data.get("lp_nav_by_currency") or []}
    touched = set()  # type: Set[Optional[str]]
    for row in dropped:
        code = _code(row.get("reporting_currency"))
        target = by_currency.get(code)
        if target is None:
            continue
        nav = _num(row.get("lp_nav"))
        _subtract(target, "total_lp_nav", nav, 2)
        _subtract(target, _NAV_BY_RESIDENCY.get(row.get("residency"), ""), nav, 2)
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
            "partner_id": r.get("partner_id"), "partner_name": r.get("partner_name"),
            "matched_fund_name": r.get("matched_fund_name"), "currency": currency_of.get(r["fund_uuid"]),
            "lp_nav": r.get("lp_nav"), "source": source, "confirmed": source == SOURCE_DATA or answered,
            "basis_label": _basis_label(source, source == SOURCE_DATA or answered)})
        entry = per_currency.setdefault(currency_of.get(r["fund_uuid"]), {"currency": currency_of.get(r["fund_uuid"]),
                                                                          "records": 0, "nav": 0.0})
        entry["records"] += 1
        entry["nav"] = round(entry["nav"] + _num(r.get("lp_nav")), 2)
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
        "feeders_answer": fund_answer if isinstance(fund_answer, str) or fund_answer is None else "numbers",
        "own_fund_lps_answer": lp_answer,
        "needs_confirmation": needs_confirmation(found),
        "unconfirmed_funds": unconfirmed_funds,
        "unconfirmed_lp_records": sum(1 for r in lp_rows if not r["confirmed"]),
        "feeder_share": FEEDER_SHARE,
        "circular": found["circular"],
        "funds": rows,
        "raum_by_currency": [by_currency[k] for k in sorted(by_currency, key=lambda c: (c is None, c or ""))],
        "lp_records": lp_rows,
        "lp_excluded_by_currency": [per_currency[k] for k in sorted(per_currency, key=lambda c: (c is None, c or ""))],
    }


def summary(funds: List[Dict[str, Any]], positions: List[Dict[str, Any]], lps: List[Dict[str, Any]]) -> List[str]:
    """Plain lines for the skill to read before it builds: what is applied without a question, what rests on
    names, and whether to ask. Fund numbers are the ones `funds` prints."""
    found = detect(funds, positions, lps)
    number = {f["fund_uuid"]: i for i, f in enumerate(funds, 1)}
    name = {f["fund_uuid"]: f.get("fund_name") or "(no name)" for f in funds}
    data_lines, hint_lines = [], []
    for uuid, d in found["funds"].items():
        if d["excluded"] <= 0:
            continue
        kind = "feeder (all its holdings)" if d["basis"] == "whole_fund" else "part of its assets"
        targets = ", ".join(str(h["fund_name"]) for h in d["held"])
        (data_lines if d["source"] == SOURCE_DATA else hint_lines).append(
            "%d. %s: %s held through %s" % (number[uuid], name[uuid], kind, targets))
    for r in found["lp_records"]:
        line = "%d. %s: LP record %r is one of your own funds" % (number[r["fund_uuid"]], name[r["fund_uuid"]],
                                                                  r.get("partner_name"))
        (data_lines if r["source"] == SOURCE_DATA else hint_lines).append(line)
    out = ["Own funds counted twice, applied from the warehouse link (no question):"]
    out += data_lines or ["none"]
    out.append("Own funds found by name only (default: removed, marked unconfirmed):")
    out += hint_lines or ["none"]
    named = [("%d. %s" % (number[u], name[u])) for u in found["name_hints"]
             if u not in found["funds"] and any(w in ("feeder", "master") for w in found["name_hints"][u])]
    if named:
        out.append("Name says feeder or master, no link found (nothing removed unless you give its number):")
        out += named
    out.append("ask: %s" % ("yes" if needs_confirmation(found) else "no"))
    return out
