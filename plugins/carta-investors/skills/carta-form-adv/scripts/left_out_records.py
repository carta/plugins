# /// script
# requires-python = ">=3.9"
# ///
"""LP records that are not counted: zero commitment and zero NAV.

The rule itself is SQL (`LEFT_OUT_LP_RECORD` in references/queries.md, in Queries 1 to 4, 6 and 8). This module holds
what the build, the workbook and the guide share about its result: the label of the left-out group, the intake line,
and the split of Query 6 and Query 8 rows into the counted ones and the left-out ones."""
from typing import Any, Dict, List, Tuple

GROUP_LABEL = "Left out (zero commitment and zero NAV)"
INTAKE_LINE_ONE = "1 LP record with no commitment and no NAV is not counted."
INTAKE_LINE_MANY = "{n} LP records with no commitment and no NAV are not counted."


def is_counted(row: Dict[str, Any]) -> bool:
    """False only for a row Query 6 or Query 8 marked `is_counted` false (a table may carry it as the text "false")."""
    return str(row.get("is_counted")).strip().lower() not in ("false", "0")


def split(rows: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """(counted rows, left-out rows), each in the order given."""
    counted, left_out = [], []  # type: List[Dict[str, Any]]
    for row in rows:
        (counted if is_counted(row) else left_out).append(row)
    return counted, left_out


def investors_left_out(counted: List[Dict[str, Any]], left_out: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The LP records Query 3 does not count, each `partner_id` once: the left-out Query 6 rows (one per LP per currency) grouped by
    `partner_id`, without any investor that is counted in another currency. `navs` holds one entry per currency."""
    counted_ids = {str(r.get("partner_id")) for r in counted}
    found = {}  # type: Dict[str, Dict[str, Any]]
    for row in left_out:
        key = str(row.get("partner_id"))
        if key in counted_ids:
            continue
        entry = found.setdefault(key, {"partner_id": row.get("partner_id"), "partner_name": row.get("partner_name"),
                                       "partner_country": row.get("partner_country"), "navs": []})
        entry["navs"].append({"reporting_currency": row.get("reporting_currency"), "lp_nav": row.get("lp_nav")})
    return list(found.values())


def intake_line(investors: List[Dict[str, Any]]) -> str:
    """The intake line naming how many LP records are left out of the counts; "" when there are none."""
    if not investors:
        return ""
    return INTAKE_LINE_ONE if len(investors) == 1 else INTAKE_LINE_MANY.format(n=len(investors))
