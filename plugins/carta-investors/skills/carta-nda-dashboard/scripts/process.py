# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Assemble the NDA dashboard JSON from the one query result that holds all seven datasets."""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

_NULL_STRS = {"", "null", "NULL", "Null", "—", "-", "None"}

# Each dataset's columns, in the order the query's final SELECT joins them into a `|` line
# (references/queries.md).
FIELDS = {
    "kpi": ["TOTAL_NDAS", "WITH_START_DATE", "DISTINCT_COUNTERPARTIES", "RESTRICTED_COMPANIES",
            "EXPIRING_NEXT_2_YEARS", "EXPIRED_STILL_CONFIDENTIAL"],
    "provisions": ["PROVISION", "N"],
    "jurisdictions": ["JURISDICTION", "NDA_COUNT"],
    "expiring": ["COUNTERPARTY", "FIRM_ENTITY", "DEAL_NAME", "PURPOSE", "START_DATE", "TERM_TEXT",
                 "TERM_MONTHS", "EXPIRY"],
    "expired": ["COUNTERPARTY", "FIRM_ENTITY", "DEAL_NAME", "PURPOSE", "EXPIRY", "SURVIVAL_TEXT",
                "CONFIDENTIAL_UNTIL", "BOUND"],
    "restrictions": ["COUNTERPARTY", "RESTRICTIONS", "BINDING_UNTIL", "ESTIMATED", "DEALS", "NDA_COUNT"],
    "counterparties": ["COUNTERPARTY", "NDA_COUNT", "GOV_LAW", "DEALS"],
}


def unwrap_envelope(text: str) -> str:
    """Unwrap a {"result": "<text>"} envelope (large responses spilled to disk)."""
    stripped = text.lstrip()
    if not stripped.startswith("{"):
        return text
    try:
        outer = json.loads(stripped)
    except json.JSONDecodeError:
        return text
    if isinstance(outer, dict) and isinstance(outer.get("result"), str):
        return outer["result"]
    return text


def fail(message: str) -> None:
    print("ERROR: " + message, file=sys.stderr)
    sys.exit(2)


def load(path: str) -> Dict[str, List[Dict[str, str]]]:
    """Split the saved result into its datasets, refusing one that was cut short or reshaped.

    A partial result would publish a dashboard that undercounts without saying so.
    """
    text = unwrap_envelope(Path(path).read_text(encoding="utf-8"))
    header = text.lstrip().split("\n", 1)[0]
    if "truncated: true" in header:
        fail("the query result was cut short; it is not the whole result")
    datasets: Dict[str, List[Dict[str, str]]] = {name: [] for name in FIELDS}
    # Split on "\n" alone: splitlines() also breaks on U+2028 and U+0085, which the query's
    # free-text cleanup leaves in place.
    for line in text.split("\n"):
        values = line.rstrip("\r").split("|")
        name = values[0].strip()
        if name not in FIELDS:
            continue
        if len(values) != len(FIELDS[name]) + 1:
            fail("a %s line has %d columns, not %d: %s" % (name, len(values) - 1, len(FIELDS[name]), line[:200]))
        datasets[name].append(dict(zip(FIELDS[name], values[1:])))
    # The header writes the count with thousands separators: `total_rows: 1,215`.
    total = re.match(r"total_rows:\s*([\d,]+)", header)
    found = sum(len(rows) for rows in datasets.values())
    expected = int(total.group(1).replace(",", "")) if total else None
    if expected is not None and found != expected:
        fail("the saved result holds %d of the query's %d rows" % (found, expected))
    if len(datasets["kpi"]) != 1:
        fail("the saved result has no kpi line")
    return datasets


def _int(v: Any) -> int:
    if v is None:
        return 0
    s = str(v).strip().replace(",", "")
    if s in _NULL_STRS:
        return 0
    try:
        return int(float(s))
    except (TypeError, ValueError):
        return 0


def _bool(v: Any) -> bool:
    return str(v).strip().lower() in ("true", "1", "yes")


def _str(v: Any) -> str:
    if v is None:
        return ""
    s = str(v).strip()
    return "" if s in _NULL_STRS else s


def _date10(v: Any) -> str:
    s = _str(v)
    return s[:10] if s else ""


def _pct(n: int, total: int) -> float:
    return round(100.0 * n / total, 1) if total else 0.0


_UNKNOWN_JURIS = {"not captured", "unclear", "unknown", "n/a", "none", ""}


_PURPOSE_LEAD = re.compile(
    r"^(?:for the purpose of\s+|the purpose of\s+)?(?:evaluating|considering|assessing|exploring|discussing|"
    r"negotiating|pursuing)\s+(?:(?:a|an|the)\s+)?(?:(?:possible|potential|proposed|prospective)\s+)?",
    re.IGNORECASE)

# A trailing defined-term label: '... portfolio (the "Purpose")'.
_DEFINED_TERM = re.compile(r'\s*\((?:the\s+)?["\u201c][^)]*["\u201d]\)\s*$', re.IGNORECASE)


def _short_purpose(text: str) -> str:
    """'evaluating a potential minority equity investment in X' -> 'Minority equity investment in X'."""
    s = _DEFINED_TERM.sub("", _PURPOSE_LEAD.sub("", _str(text))).rstrip(" .;")
    return s[:1].upper() + s[1:]


def _canonical_term(months: int) -> str:
    """1 year / 2 years / 18 months — normalize 12 months → "1 year"."""
    if not months:
        return ""
    m = int(months)
    if m % 12 == 0:
        y = m // 12
        return "%d year" % y if y == 1 else "%d years" % y
    return "%d month" % m if m == 1 else "%d months" % m


def main() -> None:
    ap = argparse.ArgumentParser(description="Assemble the NDA dashboard JSON.")
    ap.add_argument("--data", required=True, help="the query result, saved as returned")
    ap.add_argument("--firm-name", required=True)
    ap.add_argument("--firm-carta-id", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    datasets = load(args.data)
    kpi = datasets["kpi"][0]
    total = _int(kpi.get("TOTAL_NDAS"))
    with_date = _int(kpi.get("WITH_START_DATE"))

    # Provision frequency (independent shares of all NDAs)
    provisions = []
    for r in datasets["provisions"]:
        n = _int(r.get("N"))
        provisions.append({"provision": _str(r.get("PROVISION")), "count": n,
                           "pct": _pct(n, total)})
    # The query's lines arrive in no set order, so every sort breaks ties by name.
    provisions.sort(key=lambda x: (-x["count"], x["provision"]))

    # Governing law — drop null/blank and unknown buckets
    jurisdictions = []
    for r in datasets["jurisdictions"]:
        name = _str(r.get("JURISDICTION"))
        if name.lower() in _UNKNOWN_JURIS:
            continue
        n = _int(r.get("NDA_COUNT"))
        jurisdictions.append({"jurisdiction": name, "count": n, "pct": _pct(n, total)})
    jurisdictions.sort(key=lambda x: (-x["count"], x["jurisdiction"]))
    top_gov_law = jurisdictions[0]["jurisdiction"] if jurisdictions else "—"

    # Expiring (next 2 years) — normalize the term label + keep months for sorting
    expiring = []
    for r in datasets["expiring"]:
        months = _int(r.get("TERM_MONTHS"))
        expiring.append({
            "counterparty": _str(r.get("COUNTERPARTY")),
            "firmEntity": _str(r.get("FIRM_ENTITY")),
            "deal": _str(r.get("DEAL_NAME")),
            "purpose": _short_purpose(r.get("PURPOSE")),
            "start": _date10(r.get("START_DATE")),
            "term": _canonical_term(months) or _str(r.get("TERM_TEXT")),
            "termMonths": months,
            "expiry": _date10(r.get("EXPIRY")),
        })
    expiring.sort(key=lambda x: (x["expiry"], x["counterparty"]))

    # Expired NDAs whose confidentiality duty still runs
    expired = []
    for r in datasets["expired"]:
        expired.append({
            "counterparty": _str(r.get("COUNTERPARTY")),
            "firmEntity": _str(r.get("FIRM_ENTITY")),
            "deal": _str(r.get("DEAL_NAME")),
            "purpose": _short_purpose(r.get("PURPOSE")),
            "expiry": _date10(r.get("EXPIRY")),
            "survival": _str(r.get("SURVIVAL_TEXT")),
            "bound": _str(r.get("BOUND")),
            "confidentialUntil": _date10(r.get("CONFIDENTIAL_UNTIL")),
        })
    expired.sort(key=lambda x: (x["confidentialUntil"] == "", x["confidentialUntil"], x["counterparty"]))

    # Restrictions (active, per counterparty)
    restrictions = []
    for r in datasets["restrictions"]:
        restrictions.append({
            "counterparty": _str(r.get("COUNTERPARTY")),
            "restrictions": _str(r.get("RESTRICTIONS")),
            "bindingUntil": _date10(r.get("BINDING_UNTIL")),
            "estimated": _bool(r.get("ESTIMATED")),
            "deals": _str(r.get("DEALS")),
            "ndaCount": _int(r.get("NDA_COUNT")),
        })
    restrictions.sort(key=lambda x: (x["bindingUntil"] == "", x["bindingUntil"], x["counterparty"]))

    # Counterparties
    counterparties = []
    for r in datasets["counterparties"]:
        counterparties.append({
            "counterparty": _str(r.get("COUNTERPARTY")),
            "ndaCount": _int(r.get("NDA_COUNT")),
            "govLaw": _str(r.get("GOV_LAW")),
            "deals": _str(r.get("DEALS")),
        })
    counterparties.sort(key=lambda x: (-x["ndaCount"], x["counterparty"]))

    has_workflow = any(e["deal"] for e in expiring) or any(e["deal"] for e in expired) or any(c["deals"] for c in counterparties)

    now = datetime.now().astimezone()
    generated_at = "%s %d, %d" % (now.strftime("%b"), now.day, now.year)

    kpis = {
        "totalNdas": total,
        "counterparties": _int(kpi.get("DISTINCT_COUNTERPARTIES")),
        "restrictedCompanies": _int(kpi.get("RESTRICTED_COMPANIES")),
        "expiringNext2Years": _int(kpi.get("EXPIRING_NEXT_2_YEARS")),
        "expiredStillConfidential": _int(kpi.get("EXPIRED_STILL_CONFIDENTIAL")),
        "topGovLaw": top_gov_law,
        "withStartDate": with_date,
    }

    data = {
        # render_artifact.py writes this into the page <title>; the Artifact tool finds the
        # page to refresh by that title.
        "artifact_title": "%s — NDA insights" % args.firm_name,
        "meta": {
            "firmName": args.firm_name,
            "firmCartaId": args.firm_carta_id,
            "generatedAt": generated_at,
            "hasWorkflow": has_workflow,
        },
        "kpis": kpis,
        "provisionFrequency": provisions,
        "jurisdictions": jurisdictions,
        "expiring": expiring,
        "expiredConfidential": expired,
        "restrictions": restrictions,
        "counterparties": counterparties,
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
    size_kb = out_path.stat().st_size / 1024
    print("Done — %s (%.1f KB); %d NDAs, %d counterparties, %d restricted, %d expiring, %d expired but confidential"
          % (out_path, size_kb, total, kpis["counterparties"], kpis["restrictedCompanies"],
             kpis["expiringNext2Years"], kpis["expiredStillConfidential"]),
          flush=True)


if __name__ == "__main__":
    main()
