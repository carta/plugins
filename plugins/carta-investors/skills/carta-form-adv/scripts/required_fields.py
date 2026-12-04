# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Which Actions rows and Schedule D answers the filer must fill: the one table both files read.

A marker is a plain word or phrase: `REQUIRED`, `required_if(<condition>)`, `OPTIONAL`, or `REQUIRED_UNVERIFIED` for an item
this skill's references do not give a rule for. The skill never invents a rule: an item is `REQUIRED` only where the
adviser type decides it (the firm-level IARD items, Item 5's domicile counts) or where the filer's own check is the
task (a value Carta supplied, an own-fund match); a condition appears only where the reference text states it.
`REQUIREMENTS` is keyed by Schedule D answer id (`schedule_d_answers`) or by the kind of Actions row (`actions`);
`of` reads it, and a key missing from it raises, so a new row cannot ship unmarked.
"""
from typing import Any, Dict, Iterable

REQUIRED = "Required"
OPTIONAL = "Optional"
# Said of every item whose rule the skill's references do not give. It names no rule: the filer confirms it in the form's instructions.
REQUIRED_UNVERIFIED = "Required unless the form says otherwise"


def required_if(condition: str) -> str:
    return REQUIRED + " if " + condition


IF_IN_FILING = required_if("the fund belongs in the filing")
IF_203M = required_if("you report under 203(m)")
IF_DATA_WRONG = required_if("a figure is wrong")
# The ERA firm-level item for Schedule D Section 2.B (`actions.FIRM_ENTRIES_ERA` names it from here); its marker is keyed on it below.
SECTION_2B_ITEM = "Sched D 2.B"

# The count line: {required} of the {total} open actions. A marker that starts with "Required" and has no condition counts
# as required; a conditional or optional one is in the rest.
SUMMARY_TEMPLATE = "{required} of {total} open actions are required; the rest depend on your answers or are optional"
UNCONDITIONAL = (REQUIRED, REQUIRED_UNVERIFIED)
# The tag after a row's label: TAG for a required row, TAG and the condition for a conditional one, nothing for an optional one.
# The legend opens the count line, the one place that says what the tag means.
TAG = "*"
LEGEND = TAG + " = required."
COUNT_LINE_TEMPLATE = LEGEND + " " + SUMMARY_TEMPLATE

# Schedule D answer ids: every question 7.B.(1) asks that `schedule_d_answers.fund_rows` writes.
_ANSWER_IDS = ("Q2", "Q3", "Q6", "Q8.(a)", "Q8.(b)", "Q10", "Q14", "Q15.(a)", "Q15.(b)", "Q23", "Q26.(a)", "Q26.(b)", "Q26.(c)-(f)",
               "Q26.(b)-(f)")
REQUIREMENTS = {a: REQUIRED_UNVERIFIED for a in _ANSWER_IDS}  # type: Dict[str, str]
REQUIREMENTS.update({
    # Actions rows that are not an answer box. A fund field no answer row asks (`PER_FUND_ENTRIES`), Q10 and the Q11 method follow the form.
    "field": REQUIRED_UNVERIFIED,
    "q10_type": REQUIRED_UNVERIFIED,
    "q11_method": REQUIRED_UNVERIFIED,
    # The firm-level IARD items follow the adviser type's checklist; Section 2.B is for 203(m) advisers only (SECTION_2B_NOTE).
    "firm_entry": REQUIRED,
    # Item 5.F.(2)(b), the non-discretionary part of regulatory AUM, is entered in IARD for every registered adviser.
    "non_discretionary": REQUIRED,
    "firm_entry|" + SECTION_2B_ITEM: IF_203M,
    "by_hand": IF_IN_FILING,
    # Item 5.F.(3) and 5.C.(2) are registered advisers' items, and the filer checks each fund's suggested domicile.
    "domicile": REQUIRED,
    "carried": REQUIRED,
    "choose": OPTIONAL,
    # A data check's marker follows what its warning asks. These two ask the filer to confirm something that changes the filing
    # (a fund's place in it, whether an LP record is a related person); every other warning is a figure that may be wrong.
    "check": IF_DATA_WRONG,
    # A difference from the SEC filing is a reason to look, and to correct Carta's data only when Carta's figure is the wrong one.
    "filing_check": IF_DATA_WRONG,
    "check|no_data": REQUIRED,
    "check|affiliate_lp": REQUIRED,
    "confirm": REQUIRED,
    "left_out": IF_IN_FILING,
    "prior_missing": IF_IN_FILING,
    "prior": OPTIONAL,
})


def of(*keys: str) -> str:
    """The marker for the first key the table holds (a specific key, then its kind); raises when none is there."""
    for key in keys:
        if key in REQUIREMENTS:
            return REQUIREMENTS[key]
    raise KeyError("no requirement marker for %s" % " or ".join(repr(k) for k in keys))


def counts_as_required(marker: str) -> bool:
    return marker in UNCONDITIONAL


def tag(marker: str) -> str:
    """The tag a row with this marker carries: `*`, `* if <condition>` (the marker's own condition), or nothing."""
    if counts_as_required(marker):
        return TAG
    if marker.startswith(REQUIRED + " "):
        return TAG + marker[len(REQUIRED):]
    return ""


def tagged(label: str, marker: str) -> str:
    """The label with its tag after it, as the Excel file writes a row's label."""
    t = tag(marker)
    return label + " " + t if t else label


def summary_line(items: Iterable[Dict[str, Any]], closed: Iterable[str] = ()) -> str:
    """The count line for the actions still open: `closed` names the rows a saved answers file closes."""
    shut = set(closed)
    open_items = [i for i in items if i["id"] not in shut]
    return COUNT_LINE_TEMPLATE.format(required=sum(1 for i in open_items if i["is_required"]), total=len(open_items))
