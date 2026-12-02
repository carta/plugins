# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""The Schedule D Section 7.B.(1) questions beyond Q1, Q10, Q11, Q13 and Q16, answered where Carta holds the data.

Registered advisers and exempt reporting advisers (ERAs) both complete 7.B.(1) for every private fund, so the
rows are the same for both. `attach` writes them into the data file as `schedule_d_answers`; the guide and the
Excel file render those rows as they are, so the wording lives here and nowhere else.

Each row has a `status`: `Verify` (Carta gives a value; check it before filing) or `Manual` (Carta has none; the
`note` says why). `source` says where a value came from: `data` (read from Carta's records), `hint` (a guess
the user has not confirmed) or `user` (the user confirmed it). Nothing is summed across currencies.

For an ERA the block also holds Section 2.B private fund assets, one total per fund currency.
"""
from typing import Any, Dict, List, Optional

from prior_filing import GROSS_ONLY, GROSS_PLUS_UNCALLED, NO_CURRENCY_LABEL, currency_sort_key, norm_currency, q11_figures, to_number

VERIFY = "Verify"
MANUAL = "Manual"
SOURCE_DATA = "data"
SOURCE_HINT = "hint"
SOURCE_USER = "user"
SOURCE_NONE = "none"
SOURCE_LABELS = {SOURCE_DATA: "Carta data", SOURCE_HINT: "Suggestion", SOURCE_USER: "You confirmed",
                 SOURCE_NONE: "Not in Carta"}
DASH = "—"

# Item 8's note says a fund of funds invests 10 percent or more of its total assets in pooled vehicles.
FUND_OF_FUNDS_SHARE = 10.0
FUND_OF_FUNDS_CODE = "FUND_OF_FUNDS"

SECTION_TITLE = "Schedule D 7.B.(1) — other questions"
SECTION_SUB = ("Verify rows hold a value from Carta to check before filing; Manual rows are yours to enter, and "
               "the note says why Carta has no value.")

NOTE_Q2_DOMICILE = "Carta does not hold the fund's state or country. Enter it from the formation documents."
NOTE_Q2_NONE = "Carta holds no state or country of organization for the fund."
NOTE_Q3 = "Carta does not mark which GP partner record is the fund's general partner or manager."
NOTE_Q6 = "Carta holds no master or feeder field. Answer 6.(a) to 6.(c) from the fund documents."
NOTE_Q8_B = "Carta does not say whether the funds this fund invests in are managed by you or a related person."
NOTE_Q8_NONE = "Carta has no gross assets above zero to measure pooled holdings against."
# The Excel generator's GP_SHARE_NOTE is this text; the HTML template carries a copy that a test keeps in step.
NOTE_Q14 = ("Q14 asks for the share owned by the adviser and its related persons. Carta shows the GP's share of "
            "committed capital, which can miss related persons or read 0% when the GP commitment is not recorded.")
NOTE_Q14_NONE = "Carta has no committed capital for this fund's partners."
NOTE_Q15_A = ("Investors Carta types as a fund of funds, as a share of all partners' NAV. 0% means none is typed "
              "that way; an investor that is a fund but typed otherwise is not counted.")
NOTE_Q15_A_NONE = "Carta has no partner NAV for this fund at the reporting date."
NOTE_Q15_B = "Carta does not record which investors are qualified clients."
NOTE_Q23 = "Carta's fund data has no auditor field. Enter 23.(a) to (h) from the audit engagement letter."
NOTE_Q26_YES = ("Carta marks this fund as administered by Carta, and investments-only access sets the same mark. "
                "Enter the legal name from your administration agreement.")
NOTE_Q26_NO = ("Carta does not mark this fund as administered by Carta. Answer from your administration "
               "agreement.")
NOTE_Q26_REST = ("Location, whether the administrator is a related person, and who sends investor account "
                 "statements: from your administration agreement.")

# Section 2.B (ERAs that report under 203(m), Item 2.B.(2) or (3)).
SECTION_2B_TITLE = "Schedule D Section 2.B — private fund assets (203(m) advisers only)"
SECTION_2B_NOTE = ("Complete it only if you report as a private fund adviser under 203(m), Item 2.B.(2) or (3); a "
                   "venture capital adviser under 203(l), Item 2.B.(1), leaves it blank. It is each fund's gross "
                   "assets plus uncalled (unfunded) commitments at the reporting date, the basis rule 203(m)-1 "
                   "uses for private fund assets. Agree it with your compliance team.")
SECTION_2B_FEEDERS = ("Carta does not mark feeders or funds that hold other funds of the same firm, so the "
                      "figure may count some assets twice. Remove any your filing leaves out.")
SECTION_2B_CONVERT = ("Funds report in more than one currency and Carta does not convert currencies, so each "
                      "total is shown separately. Convert them yourself before entering one figure.")


# The labels of the rows Carta cannot answer; the Excel Manual Fields sheet lists them as MANUAL_FIELDS.
LABEL_Q2 = "State or country organized"
LABEL_Q3 = "General partner or manager"
LABEL_Q6 = "Master or feeder fund"
LABEL_Q8_B = "Invests in funds you or a related person manage? (8.(b))"
LABEL_Q15_B = "% held by qualified clients (15.(b))"
LABEL_Q23 = "Auditor"
LABEL_Q26_REST = "26.(c) to (f)"
MANUAL_FIELDS = [
    ("Q2 " + LABEL_Q2, "Fund formation documents"),
    ("Q3 " + LABEL_Q3 + " names", "Fund formation documents"),
    ("Q6 " + LABEL_Q6 + ", and the feeders", "Fund documents"),
    ("Q8 " + LABEL_Q8_B, "Fund documents"),
    ("Q15 " + LABEL_Q15_B, "Subscription agreements"),
    ("Q26 " + LABEL_Q26_REST + " Administrator location, related person, who sends statements", "Administration agreement"),
]  # type: List[Any]

# Both generators show it beside a figure that holds a fund's gross assets for want of its uncalled commitments.
UNCALLED_UNKNOWN_NOTE = "Uncalled (unfunded) commitments are unknown, so there is no gross + uncalled figure; gross assets are shown."


def _flag(value: Any) -> Optional[bool]:
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower() if value is not None else ""
    if text in ("true", "t", "1", "yes"):
        return True
    if text in ("false", "f", "0", "no"):
        return False
    return None


def _pct(value: float) -> str:
    return "%.1f%%" % value


def _row(q: str, label: str, display: str, status: str, source: str, note: str) -> Dict[str, Any]:
    return {"q": q, "label": label, "display": display, "status": status,
            "status_kind": "manual" if status == MANUAL else "flag",
            "source": source, "source_label": SOURCE_LABELS[source], "note": note}


def _manual(q: str, label: str, note: str) -> Dict[str, Any]:
    return _row(q, label, DASH, MANUAL, SOURCE_NONE, note)


def _q2(fund: Dict[str, Any]) -> Dict[str, Any]:
    outside = fund.get("organized_outside_us")
    label = LABEL_Q2
    if not isinstance(outside, bool):
        return _manual("Q2", label, NOTE_Q2_NONE)
    source = SOURCE_USER if fund.get("domicile_source") == SOURCE_USER else SOURCE_HINT
    answer = "Outside the US: enter the country" if outside else "In the US: enter the state"
    return _row("Q2", label, answer, VERIFY, source, NOTE_Q2_DOMICILE)


def _q8_a(fund: Dict[str, Any]) -> Dict[str, Any]:
    label = "Fund of funds? (8.(a))"
    code = str(fund.get("investment_strategy_code") or "").strip().upper()
    gross = to_number(fund.get("total_gross_assets"))
    # Query 1 leaves the pooled amount NULL only for a fund with no investment rows, which holds no pooled vehicles.
    pooled = to_number(fund.get("fmv_pooled_investment_vehicles")) or 0.0
    share = pooled / gross * 100 if gross is not None and gross > 0 else None
    share_text = ("; pooled investment vehicles are %s of gross assets by Carta's asset flags" % _pct(share)
                  if share is not None else "")
    if code == FUND_OF_FUNDS_CODE:
        return _row("Q8", label, "Yes", VERIFY, SOURCE_DATA,
                    "Carta's strategy code for this fund is fund of funds%s." % share_text)
    if share is None:
        return _manual("Q8", label, NOTE_Q8_NONE)
    answer = "Yes" if share >= FUND_OF_FUNDS_SHARE else "No"
    return _row("Q8", label, answer, VERIFY, SOURCE_DATA,
                "Pooled investment vehicles are %s of gross assets by Carta's asset flags; the form answers yes "
                "at %d percent or more of total assets." % (_pct(share), int(FUND_OF_FUNDS_SHARE)))


def _q26(fund: Dict[str, Any]) -> List[Dict[str, Any]]:
    label = "Administrator other than your firm? (26.(a))"
    administered = _flag(fund.get("is_administered_by_carta"))
    if administered:
        return [_row("Q26", label, "Yes", VERIFY, SOURCE_DATA, NOTE_Q26_YES),
                _row("Q26", "Name of administrator (26.(b))", "Carta", VERIFY, SOURCE_DATA, NOTE_Q26_YES),
                _manual("Q26", LABEL_Q26_REST, NOTE_Q26_REST)]
    return [_manual("Q26", label, NOTE_Q26_NO), _manual("Q26", "26.(b) to (f)", NOTE_Q26_NO)]


def fund_rows(fund: Dict[str, Any], demo: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The 7.B.(1) questions for one fund, in question order."""
    demo = demo or {}
    gp = to_number(demo.get("pct_gp_commitment"))
    fof = to_number(demo.get("pct_fund_of_funds_nav"))
    rows = [_q2(fund),
            _manual("Q3", LABEL_Q3, NOTE_Q3),
            _manual("Q6", LABEL_Q6, NOTE_Q6),
            _q8_a(fund),
            _manual("Q8", LABEL_Q8_B, NOTE_Q8_B),
            (_row("Q14", "% owned by you and your related persons", _pct(gp), VERIFY, SOURCE_DATA, NOTE_Q14)
             if gp is not None else _manual("Q14", "% owned by you and your related persons", NOTE_Q14_NONE)),
            (_row("Q15", "% owned by funds of funds (15.(a))", _pct(fof), VERIFY, SOURCE_DATA, NOTE_Q15_A)
             if fof is not None else _manual("Q15", "% owned by funds of funds (15.(a))", NOTE_Q15_A_NONE)),
            _manual("Q15", LABEL_Q15_B, NOTE_Q15_B),
            _manual("Q23", LABEL_Q23, NOTE_Q23)]
    return rows + _q26(fund)


def private_fund_assets(funds: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Section 2.B: each fund's gross assets plus uncalled commitments, added within one currency, never across
    currencies. A fund whose uncalled commitments are unknown adds its gross assets alone and is counted in the
    row's `uncalled_unknown`, so the total is never passed off as gross plus uncalled."""
    totals = {}  # type: Dict[Optional[str], List[float]]
    for fund in funds:
        figures = q11_figures(fund)
        amount = figures[GROSS_PLUS_UNCALLED]
        unknown = amount is None
        if unknown:
            amount = figures[GROSS_ONLY]
        if amount is None:
            continue
        entry = totals.setdefault(norm_currency(fund.get("reporting_currency")), [0.0, 0, 0])
        entry[0] += amount
        entry[1] += 1
        entry[2] += 1 if unknown else 0
    rows = []
    for c in sorted(totals, key=currency_sort_key):
        total, count, unknown = totals[c]
        amount = format(round(total), ",")
        flag = "%d of %d funds at gross assets only. %s" % (unknown, count, UNCALLED_UNKNOWN_NOTE) if unknown else ""
        rows.append({"currency": c, "fund_count": count, "uncalled_unknown": unknown, "flag": flag,
                     "display": "%s %s" % (c, amount) if c else "%s (%s)" % (amount, NO_CURRENCY_LABEL.lower())})
    return {"title": SECTION_2B_TITLE, "note": SECTION_2B_NOTE, "feeders_note": SECTION_2B_FEEDERS,
            "convert_note": SECTION_2B_CONVERT if len(rows) > 1 else "", "status": VERIFY, "status_kind": "flag",
            "source": SOURCE_DATA, "source_label": SOURCE_LABELS[SOURCE_DATA], "rows": rows}


def attach(data: Dict[str, Any]) -> None:
    """Write `schedule_d_answers` into the data file: rows per fund, and Section 2.B for an ERA."""
    funds = data.get("funds") or []
    demos = data.get("investor_demographics") or {}
    by_fund = {}  # type: Dict[str, List[Dict[str, Any]]]
    for fund in funds:
        uuid = fund.get("fund_uuid")
        if uuid:
            by_fund[uuid] = fund_rows(fund, demos.get(uuid) or {})
    block = {"title": SECTION_TITLE, "sub": SECTION_SUB, "by_fund": by_fund}  # type: Dict[str, Any]
    if str(data.get("adviser_type") or "").strip().lower() == "era":
        block["private_fund_assets"] = private_fund_assets(funds)
    data["schedule_d_answers"] = block
