# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""The Schedule D Section 7.B.(1) questions beyond Q11, Q13, Q16 and the rest of Q1, answered where Carta holds the data. Q10 has a
row only for a fund whose Form ADV filing gives a type other than Carta's. Q1.(b) has a row only for a fund with a private
fund ID to check. A fund has a Form D file number row and an exemption row only for a value EDGAR's Form D gave clearly.

Registered advisers and exempt reporting advisers (ERAs) both complete 7.B.(1) for every private fund, so the
rows are the same for both. `attach` writes them into the data file as `schedule_d_answers`; the guide and the
Excel file render those rows as they are, so the wording lives here and nowhere else.

Each row has an `id` (the question, the key the guide keeps the user's edits under), a `status`: `Verify` (Carta
gives a value; check it before filing) or `Manual` (Carta has none). `source` says where a value came from: `data`
(read from Carta's records), `hint` (a guess the user has not confirmed) or `user` (the user confirmed it). The guide
shows each row as an editable box: `hint` is the line under the box and `placeholder` is what an empty box says; the
Excel file prints `note`, the same text. Only the rows in `ROWS_WITH_NOTES` carry one. Nothing is summed across currencies.

For an ERA the block also holds Section 2.B private fund assets, one total per fund currency.
"""
import json
import re
from typing import Any, Dict, List, Optional

from data_checks import is_era, looks_like_fund, money, share_pct
import required_fields
from own_funds import ROLE_HOLDS, merge_source, name_role_words
from form_d_lookup import EXEMPTIONS
from prior_filing import (FUND_ID, GROSS_ONLY, GROSS_PLUS_UNCALLED, Q14_NO_COMMITMENT, Q14_NO_INVESTOR,
                          currency_sort_key, format_amount, norm_currency, q10_type, q11_figures, q14_figure, to_number)

# The data file's block of these answers. Its keys come from data (the full client types, fund ids), so a load keeps them as written.
ANSWERS_KEY = "schedule_d_answers"


def _lowercase_keys(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k.lower(): _lowercase_keys(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_lowercase_keys(item) for item in obj]
    return obj


def load_data_file(text: str) -> Dict[str, Any]:
    """The data file's JSON with every key lowercased, except those under `schedule_d_answers`, which keep their case.
    The guide and the Excel file both load the file here."""
    raw = json.loads(text)
    data = _lowercase_keys(raw)
    if isinstance(raw, dict) and ANSWERS_KEY in raw:
        data[ANSWERS_KEY] = raw[ANSWERS_KEY]
    return data


VERIFY = "Verify"
MANUAL = "Manual"
SOURCE_DATA = "data"
SOURCE_HINT = "hint"
SOURCE_USER = "user"
SOURCE_NONE = "none"
# Where a fund's state or country of organization can come from, besides the user's answer and the hint. The one home
# of these tags, their words and their order (`DOMICILE_PRECEDENCE`, first wins); `fund_domicile.py` reads them.
SOURCE_ADV = "adv"
SOURCE_FORMD = "formd"
SOURCE_WAREHOUSE_INCORPORATION = "warehouse_incorporation"
SOURCE_WAREHOUSE_DOMICILE = "warehouse_domicile"
DOMICILE_PRECEDENCE = (SOURCE_USER, SOURCE_WAREHOUSE_INCORPORATION, SOURCE_ADV, SOURCE_FORMD, SOURCE_WAREHOUSE_DOMICILE,
                       SOURCE_HINT)
# Every domicile source except the hint is a record or the user's answer; the hint is a guess nobody has confirmed.
DOMICILE_CONFIRMED_SOURCES = tuple(s for s in DOMICILE_PRECEDENCE if s != SOURCE_HINT)
# A fund's domicile the user accepted as suggested is a SOURCE_HINT, and every place that shows it says this.
SUGGESTION_LABEL = "Suggestion, not confirmed"
# The dash is also what the Excel answers table's Carta column shows when Carta has no value, so the Source column matches it.
DASH = "—"
SOURCE_LABELS = {SOURCE_DATA: "Carta data", SOURCE_HINT: SUGGESTION_LABEL, SOURCE_USER: "You confirmed",
                 SOURCE_NONE: DASH, SOURCE_ADV: "Form ADV", SOURCE_FORMD: "SEC Form D",
                 SOURCE_WAREHOUSE_INCORPORATION: "Carta incorporation address",
                 SOURCE_WAREHOUSE_DOMICILE: "Carta fund terms"}

# The client type select shows the short label, one line wide; the full type stays the option's value and the select's name.
# Every type of the guide's CLIENT_TYPES has one.
CLIENT_TYPE_SHORT_LABELS = {
    "Individuals (other than high net worth individuals)": "Individuals", "High net worth individuals": "High net worth",
    "Banking or thrift institutions": "Banks or thrifts", "Investment companies": "Investment cos.",
    "Business development companies": "BDCs",
    "Pooled Investment Vehicles (other than registered investment companies or BDCs)": "Pooled vehicles",
    "Pension and profit sharing plans": "Pension plans", "Charitable organizations": "Charities",
    "State or municipal government entities": "Government", "Other investment advisers": "Advisers",
    "Insurance companies": "Insurers", "Sovereign wealth funds and foreign official institutions": "Sovereign wealth",
    "Corporations or other businesses not listed above": "Corporations", "Other": "Other"}
# The firm totals under the fund table, top to bottom: the all-funds line, then the funds outside the US. The clients line
# (Item 5.C.(2)) is always last. The guide and the workbook both read this order.
FIRM_TOTALS_ORDER = ("all_funds", "non_us")

# Item 8's note says a fund of funds invests 10 percent or more of its total assets in pooled vehicles.
FUND_OF_FUNDS_SHARE = 10.0
# A fund that holds this share of its gross assets through other funds of the firm is read as a feeder for Q8.(a).
HELD_THROUGH_OWN_FUNDS_SHARE = 0.90
FUND_OF_FUNDS_CODE = "FUND_OF_FUNDS"
# Other issuers named in the Q8(a) note when the pooled holdings do not read like funds.
Q8_NAMES_SHOWN = 3

# Said at the top of the guide's and the workbook's Firm Overview (BEFORE_YOU_FILE) and at the foot of the guide and of
# every workbook sheet (CLIENT_RESPONSIBILITY). The guide reads them from the data file `generate_form_adv_artifact.py`
# writes into it, the workbook imports them, and SKILL.md has the model say CLIENT_RESPONSIBILITY word for word.
CLIENT_RESPONSIBILITY = ("You are responsible for verifying all data before filing. "
                         "Carta provides this guide and workbook as a convenience from data in Carta; it is not legal, compliance "
                         "or filing advice, and you are responsible for the accuracy of your filing.")
BEFORE_YOU_FILE = ("Check every figure against your own records and the Form ADV instructions before you submit. "
                   "Carta fills what it can from your data and marks what to verify.")

# A firm-wide count of investors is a count of partner records: one per investor per fund, so an investor in several
# funds counts once in each. The guide's template carries a copy that a test keeps in step.
LP_RECORDS_LABEL = "LP records"
LP_RECORDS_NOTE = "One record per investor per fund: an investor in several funds counts once in each fund."

SECTION_TITLE = "Schedule D 7.B.(1) — other questions"
# The states of an answer box in the guide. "Manual" is what an empty box shows (the status of a Manual row).
# The one tag every place that shows a value Carta read from a record wears (an unedited answer's status, section titles).
ANSWER_CARTA = "Carta"
ANSWER_REVIEWED = "Reviewed"
ANSWER_ENTERED = "You entered"
APPLY_ALL_LABEL = "Apply to all funds"
APPLY_ALL_DESCRIPTION = "Fills every other fund that has no answer you typed or confirmed, no different answer from Carta and no Carta note to check."
APPLY_ALL_FILLED = "Filled {count} funds"
APPLY_ALL_FILLED_ONE = "Filled 1 fund"
# "Confirm fund data" confirms every answer that holds a value from a real source; the status next to it says what it did.
CONFIRM_ALL_LABEL = "Confirm fund data"
CONFIRM_ALL_DONE = "Confirmed {count}"
CONFIRM_ALL_DONE_ONE = "Confirmed 1"
CONFIRM_ALL_LEFT = ". {left} left: {reasons}."
# In the order the status line lists them; the guide reads the keys from `confirm_reasons` in the data file.
CONFIRM_ALL_REASONS = {"suggestion": "suggestions", "empty": "empty", "carried": "last year's answers to confirm",
                       "choice": "answers waiting for your choice"}
# A suggestion is not confirmed by "Confirm fund data"; its row has this button instead.
CONFIRM_ROW_LABEL = "Confirm"
CONFIRM_ALL_OR = " or "
# What the guide needs to word the boxes; it reads them from the data file so the words live here alone.
ANSWER_LABELS = {"reviewed": ANSWER_REVIEWED, "entered": ANSWER_ENTERED, "manual": MANUAL,
                 "domicile_user": SOURCE_LABELS[SOURCE_USER], "apply_all": APPLY_ALL_LABEL,
                 "apply_all_description": APPLY_ALL_DESCRIPTION, "apply_all_filled": APPLY_ALL_FILLED,
                 "apply_all_filled_one": APPLY_ALL_FILLED_ONE,
                 "confirm_all": CONFIRM_ALL_LABEL, "confirm_all_done": CONFIRM_ALL_DONE,
                 "confirm_all_done_one": CONFIRM_ALL_DONE_ONE, "confirm_all_left": CONFIRM_ALL_LEFT, "confirm_all_or": CONFIRM_ALL_OR, "confirm_row": CONFIRM_ROW_LABEL,
                 **{"confirm_all_" + k: v for k, v in CONFIRM_ALL_REASONS.items()}}

# Rows eligible for "Apply to all funds" (shared_answer_ids in the guide data).
# See references/filing-guide.md for which answers the guide can copy.
SHARED_ANSWER_IDS = ("Q3", "Q6", "Q8.(a)", "Q8.(b)", "Q23", "Q26.(a)", "Q26.(b)", "Q26.(c)-(f)", "Q26.(b)-(f)")

# What an empty Manual box says. The only line under a box is the note of a row in ROWS_WITH_NOTES: a warning that keeps
# a wrong answer out of the filing, or the action a linked Q6 needs.
def enter_from(document: str) -> str:
    return "Enter from " + document


FORMATION_DOCUMENTS = "the fund formation documents"
FUND_DOCUMENTS = "the fund documents"
SUBSCRIPTION_AGREEMENTS = "the subscription agreements"
AUDIT_LETTER = "the audit engagement letter"
ADMINISTRATION_AGREEMENT = "your administration agreement"
# What Q2's empty box says when only whether the fund is in the US is known; the guide also says it when the user
# changes that answer, so the words live here alone (`q2_words` in the data file).
Q2_PLACEHOLDER_OUTSIDE = "Outside the US: enter the country"
Q2_PLACEHOLDER_IN_US = "In the US: enter the state"
# The warning on a fund whose Q2 box names a place on the other side of the US line from its "Organized outside the US?"
# answer: 5.F.(3) and 5.C.(2) follow that answer, never the text in Q2. `{place}` is what the user typed.
Q2_WARN_OUTSIDE = 'Q2 names {place}, which is outside the US, but "{field}" is No.'
Q2_WARN_IN_US = 'Q2 names {place}, which is in the US, but "{field}" is Yes.'
Q2_WARN_DETAIL = 'Item 5.F.(3) and Item 5.C.(2) follow the answer to "{field}", not the state or country in Q2. Change one of them.'
Q2_WORDS = {"outside": Q2_PLACEHOLDER_OUTSIDE, "in_us": Q2_PLACEHOLDER_IN_US,
            "warn_outside": Q2_WARN_OUTSIDE, "warn_in_us": Q2_WARN_IN_US, "warn_detail": Q2_WARN_DETAIL}
PLACEHOLDER_Q8_A = "Enter Yes or No from %s" % FUND_DOCUMENTS

NOTE_Q10 = "{origin} says {filing}; Carta says {carta}. Choose one."
NOTE_Q10_CARTA = "\"{type}\""
NOTE_Q10_CARTA_NONE = "no type"
# Q6 answers. A fund no link ties to another fund of the firm is neither a feeder nor a master; the first two are the
# words the form's answer starts with when a link or a name says otherwise.
Q6_FEEDER = "Feeder"
Q6_MASTER = "Master"
# After "Master": the funds of the firm that hold it, so the answer reads as "this fund is held by those", never "those are its master".
Q6_MASTER_HELD_BY = "{master} (held by {holders})"
Q6_NO = "No"
Q6_NAME_QUESTION = "{role}? (name suggests it)"
# The action under a linked Q6 row: Carta has the link, not the form's 6.(a) to 6.(c) or the other fund's private fund ID.
NOTE_Q6_LINK = "Enter 6.(a) to 6.(c) and the fund IDs from the fund documents."
Q8_UNCLEAR = "Verify"
NOTE_Q8_FEEDER = ("At least {share} of gross assets are held through your other funds. Check feeder treatment before you "
                  "answer.").format(share="%d%%" % round(HELD_THROUGH_OWN_FUNDS_SHARE * 100))
NOTE_Q8_NO_ISSUERS = "{share} of gross assets are flagged as funds; the issuers are not checked. Check before you answer yes."
NOTE_Q8_NOT_FUNDS = ("{share} of gross assets are flagged as funds, but only {fund_share} is in issuers named like funds{names}. "
                     "Check before you answer.")
NOTE_Q14_NO_COMMITMENT = "The GP holds %s of NAV but has no commitment on record, so 0.0%% may be wrong."
# Section 2.B (ERAs that report under 203(m), Item 2.B.(2) or (3)).
SECTION_2B_TITLE = "Schedule D Section 2.B — private fund assets (203(m) advisers only)"
SECTION_2B_NOTE = ("Only for a 203(m) private fund adviser (Item 2.B.(2) or (3)); a 203(l) venture capital adviser "
                   "leaves it blank.")
SECTION_2B_FEEDERS = ("Carta does not mark feeders or funds that hold other funds of the same firm, so the "
                      "figure may count some assets twice. Remove any your filing leaves out.")
# Rule 203(m)-1: a private fund adviser with private fund assets under this limit, managed from the US, is exempt.
LIMIT_203M = 150000000
LIMIT_203M_CURRENCY = "USD"
SECTION_2B_FEEDERS_CHECKED = ("A fund Carta cannot link to another fund of yours may be counted twice. Remove any your "
                              "filing leaves out.")
# One wording for the build (the Excel and the data file) and the guide page, which fills the {placeholders} again when a
# fund card changes.
SECTION_2B_TAKEN_OUT = "{n} of {count} funds had assets held through another fund of yours taken out ({amount})."
SECTION_2B_UNKNOWN = "{n} of {count} funds at gross assets only. {note}"
LIMIT_LINE_AT_OR_ABOVE = "{amount} is at or above the {limit} 203(m) limit, which counts only assets managed from the US."
LIMIT_LINE_BELOW = "{amount} is below the {limit} 203(m) limit, which counts only assets managed from the US."
LIMIT_LINE_CONVERT = "{action} yourself before you compare it with the {limit} limit for the 203(m) exemption."
LIMIT_ACTION_ADD = "Add the other currencies' totals, converted, to {amount}"
LIMIT_ACTION_CONVERT = "Convert {amount}"
SECTION_2B_CONVERT = "Each currency's total is shown separately. Convert them yourself before entering one figure."


# The labels of the rows Carta cannot answer.
LABEL_FUND_ID = "Private fund ID number (1.(b))"
LABEL_FORM_D = "file number (021-)"
LABEL_EXEMPTION = "exemption, 3(c)(1) or 3(c)(7)"
LABEL_Q2 = "State or country organized"
LABEL_Q3 = "General partner or manager"
LABEL_Q10 = "Type of private fund (Q10)"
LABEL_Q6 = "Master or feeder fund"
LABEL_Q8_B = "Invests in funds you or a related person manage? (8.(b))"
LABEL_Q14 = "% owned by you and your related persons"
LABEL_Q15_B = "% held by qualified clients (15.(b))"
LABEL_Q23 = "Auditor"
LABEL_Q26_REST = "26.(c) to (f)"
# The Schedule D 7.B.(1) fields Carta holds nothing for and no answer row asks. Both files name them from here: the Excel
# Identification block shows them as manual cells and the Actions list has one row per fund and field.
FIELD_FUND_ID = "Private Fund ID Number"
FIELD_LEGAL_NAME = "Legal fund name (verify vs. Carta display name)"
FIELD_OTHER_ADVISERS = "Other advisers / sub-advisers"
FIELD_FISCAL_YEAR_END = "Fiscal year end month"
FIELD_OPEN_TO_NEW = "Currently open to new investors? (Y/N)"
FIELD_MIN_INVESTMENT = "Minimum investment amount"
FIELD_EXEMPTION = "Fund exemption: 3(c)(1) or 3(c)(7)?"
FIELD_FORM_D = "Form D file number (021- from SEC EDGAR)"
# Every field a fund still needs typed into IARD that no answer row asks: (the field, where to find it). The Actions list
# adds one row per fund and field, except a field the fund has an answer row for (`ROW_FIELDS`).
PER_FUND_ENTRIES = [
    (FIELD_FUND_ID, "Generate in IARD portal"),
    (FIELD_LEGAL_NAME, "Fund formation documents"),
    (FIELD_OTHER_ADVISERS, "Fund documents"),
    (FIELD_FISCAL_YEAR_END, "Fund documents"),
    (FIELD_OPEN_TO_NEW, "Internal"),
    (FIELD_MIN_INVESTMENT, "Subscription agreements"),
    (FIELD_EXEMPTION, "Fund formation documents"),
    (FIELD_FORM_D, "SEC EDGAR"),
    ("Custodian name and address", "Custody agreement"),
    ("Is custodian a related person? (Y/N)", "Custody agreement"),
    ("Frequency of asset valuation", "Fund documents / valuation policy"),
    ("Who performs valuation (internal / third-party)?", "Valuation policy"),
    ("Side pocket arrangement? (Y/N)", "Fund documents"),
    ("Gate on investor redemptions? (Y/N)", "Fund documents"),
    ("Primary adviser for this fund? (Y/N)", "Advisory agreement"),
]  # type: List[Any]

# Both generators show it beside a figure that holds a fund's gross assets for want of its uncalled commitments.
UNCALLED_UNKNOWN_NOTE = "Uncalled commitments are unknown, so this is gross assets only."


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


def _row(q: str, id: str, label: str, display: str, status: str, source: str, note: str,
         placeholder: str = "", prefill: Optional[str] = None,
         percent: Optional[float] = None, origin: str = "") -> Dict[str, Any]:
    """One answer. `display` is what the Excel file prints beside the `note`. The guide shows an answer box that starts
    with `prefill` (by default `display` of a Verify row and nothing for a Manual row; a row whose `display` is not an
    answer, such as Q2's when no record named a state or country, or an unclear Q8.(a), passes an empty one: a box
    starts with something that can be filed) and says `placeholder` while it is empty. It prints `note` under the box as
    `hint`. `percent` is the
    figure in percent points (2.4 for 2.4%) when the row's value is a percentage: the Excel file stores it as a number
    with a percent format, the guide shows `display`. `required` is the row's marker from `required_fields.py` and `required_tag` the tag that goes beside its label. `origin`
    names the filing or record a Form ADV value was read from."""
    marker = required_fields.of(id)
    if prefill is None:
        prefill = "" if status == MANUAL else display
    return {"q": q, "id": id, "label": label, "display": display, "prefill": prefill, "status": status,
            "status_kind": "manual" if status == MANUAL else "flag", "percent": percent, "required": marker, "required_tag": required_fields.tag(marker),
            "source": source, "source_label": SOURCE_LABELS[source], "note": note, "hint": note,
            "placeholder": placeholder, "origin": origin}


def _manual(q: str, id: str, label: str, note: str, placeholder: str) -> Dict[str, Any]:
    return _row(q, id, label, DASH, MANUAL, SOURCE_NONE, note, placeholder=placeholder)


def domicile_confirmed(source: Any) -> bool:
    """True when a fund's domicile came from a record or the user's answer; a hint, or no source, is a suggestion."""
    return source in DOMICILE_CONFIRMED_SOURCES


def unconfirmed_domicile_funds(funds: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Funds whose domicile answer is only the suggestion."""
    return [f for f in funds if isinstance(f.get("organized_outside_us"), bool) and not domicile_confirmed(f.get("domicile_source"))]


# The id of the Schedule D Q2 row; saved_answers.py and the guide name the same row.
Q2_ROW = "Q2"
Q14_ROW = "Q14"  # the id of the Q14 row: the Excel file links the Firm Overview to its cell
# The id of the private fund ID row (Schedule D 7.B.(1) Q1.(b)). A fund has one when it has an ID to check: Carta's own
# (`private_fund_id`), else one a source suggested (`fund_id_suggestion`). A fund with neither has an Enter task for
# `FIELD_FUND_ID` in the Actions list.
FUND_ID_ROW = "Q1.(b)"
# The answer rows that may carry a `note` (the line under the box and in the Excel notes column); every other row's
# is empty.
ROWS_WITH_NOTES = ("Q6", "Q10", "Q8.(a)", Q14_ROW, FUND_ID_ROW)

# The rows of the Form D facts (`fund["form_d_suggestion"]`, key by `FORM_D_KEYS`). A fund has one when EDGAR's Form D
# for the fund gives a clear value; a fund without it has an Enter task for the field in the Actions list.
FORM_D_FILE_NUMBER = re.compile(r"021-\d{5,6}")  # an SEC file number for a Form D issuer
FORM_D_ROW = "Form D file number"
EXEMPTION_ROW = "Exemption"
FORM_D_KEYS = (("file_number", FORM_D_ROW, LABEL_FORM_D), ("exemption", EXEMPTION_ROW, LABEL_EXEMPTION))
# The per-fund field in `PER_FUND_ENTRIES` that a fund's answer row takes the place of: the Actions list asks to verify the
# row's value instead of entering the field.
ROW_FIELDS = {FUND_ID_ROW: FIELD_FUND_ID, FORM_D_ROW: FIELD_FORM_D, EXEMPTION_ROW: FIELD_EXEMPTION}

NOTE_FUND_ID_BY_NAME = "Matched by name, not by fund ID; check it is the same fund."
NOTE_FUND_ID_MASTER_TWIN = ("The ID of a master fund that has no data in Carta. An ID belongs to one fund only: check it is this "
                           "fund's, and do not file the master with it too.")


def source_suggestion(value: str, source: str, origin: str, name: str, by_name: bool) -> Dict[str, Any]:
    """What a source says one fact about a fund is (its private fund ID in `fund["fund_id_suggestion"]`, its Form D file
    number and exemption in `fund["form_d_suggestion"]`): `source` is one of the
    `SOURCE_*` tags (`SOURCE_ADV` for last year's Form ADV), `origin` names the filing or record it was read from, `name` is
    the fund's name in that source and `by_name` is True when the source's fund was matched by name, not by the fund's own ID."""
    return {"value": value, "source": source, "from": origin, "name": name, "by_name": by_name}


def _fund_id(fund: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The private fund ID row: Carta's own ID when the fund row holds one, else the fund's `fund_id_suggestion` (its row
    also carries `source_name`, the fund's name in that source, and for a master's ID suggested to the fund that holds its
    data, `master_twin` and `source_gross_assets`); None when neither is a well-formed ID."""
    own = str(fund.get("private_fund_id") or "").strip()
    if FUND_ID.fullmatch(own):
        return _row("Q1", FUND_ID_ROW, LABEL_FUND_ID, own, VERIFY, SOURCE_DATA, "")
    found = fund.get("fund_id_suggestion")
    value = str(found.get("value") or "").strip() if isinstance(found, dict) else ""
    if not FUND_ID.fullmatch(value):
        return None
    source = found.get("source")
    twin = bool(found.get("master_twin"))
    note = NOTE_FUND_ID_MASTER_TWIN if twin else NOTE_FUND_ID_BY_NAME if found.get("by_name") else ""
    row = _row("Q1", FUND_ID_ROW, LABEL_FUND_ID, value, VERIFY, source if source in SOURCE_LABELS else SOURCE_HINT,
               note, origin=str(found.get("from") or "").strip())
    row["source_name"] = str(found.get("name") or "").strip()  # the fund's name in the source, for the Actions row
    if twin:  # the ID is the empty master's, suggested for the fund that holds the master's data
        row["master_twin"] = True
        row["source_gross_assets"] = found.get("gross_assets")
    return row


def _form_d_rows(fund: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The Form D file number and exemption rows for the values the fund's `form_d_suggestion` holds that are well formed
    (a 021- file number, 3(c)(1) or 3(c)(7)); each is a Verify row from the fund's own Form D."""
    found = fund.get("form_d_suggestion")
    out = []  # type: List[Dict[str, Any]]
    for key, row_id, label in FORM_D_KEYS:
        item = found.get(key) if isinstance(found, dict) else None
        value = str(item.get("value") or "").strip() if isinstance(item, dict) else ""
        if value and (FORM_D_FILE_NUMBER.fullmatch(value) if key == "file_number" else value in EXEMPTIONS.values()):
            row = _row("Form D", row_id, label, value, VERIFY, SOURCE_FORMD, "", origin=str(item.get("from") or "").strip())
            row["source_name"] = str(item.get("name") or "").strip()  # the fund's name in EDGAR, for the Actions row
            out.append(row)
    return out


def _q2(fund: Dict[str, Any]) -> Dict[str, Any]:
    """Q2: the state or country as read where a source gave it, else only whether the fund is in the US."""
    outside = fund.get("organized_outside_us")
    label = LABEL_Q2
    if not isinstance(outside, bool):
        return _manual("Q2", Q2_ROW, label, "", enter_from(FORMATION_DOCUMENTS))
    source = fund.get("domicile_source")
    source = source if source in SOURCE_LABELS and source != SOURCE_DATA else SOURCE_HINT
    value = str(fund.get("domicile_value") or "").strip()
    if value:
        # A state or country a record named is a value to file: the box starts with it (the default prefill).
        origin = str(fund.get("domicile_from") or "").strip()
        return _row("Q2", Q2_ROW, label, value, VERIFY, source, "", origin=origin)
    answer = Q2_PLACEHOLDER_OUTSIDE if outside else Q2_PLACEHOLDER_IN_US
    # Only whether it is in the US is known: the box stays empty until the user enters the state or country.
    return _row("Q2", Q2_ROW, label, answer, VERIFY, SOURCE_USER if source == SOURCE_USER else SOURCE_HINT,
                "", placeholder=answer, prefill="")


def _issuer_check(positions: List[Dict[str, Any]], gross: float):
    """`(share of gross assets in positions that are funds, the largest other issuers)` for a fund's pooled positions.
    A position is a fund when the warehouse links it to another fund of the firm or its issuer's name reads like one.
    Query 7 returns one row per asset, so each issuer is ranked once, by the total of its positions."""
    fund_value = 0.0
    others = {}  # type: Dict[str, float]
    for p in positions:
        value = to_number(p.get("position_value")) or 0.0
        if p.get("fund_link") or looks_like_fund(p.get("issuer_name")):
            fund_value += value
        elif p.get("issuer_name"):
            name = str(p["issuer_name"])
            others[name] = others.get(name, 0.0) + value
    ranked = sorted(others, key=lambda n: -others[n])
    return share_pct(fund_value, gross), ranked[:Q8_NAMES_SHOWN]


def _held_mostly_through_other_funds(fund: Dict[str, Any], gross: Optional[float]) -> bool:
    """True when the own-fund check took out at least `HELD_THROUGH_OWN_FUNDS_SHARE` of the fund's gross assets as held
    through other funds of the firm (the rest is typically cash, so a feeder is not required to hold none)."""
    held = to_number(fund.get("raum_excluded")) or 0.0
    return (str(fund.get("role") or "").strip().lower() in ("holds", "both") and gross is not None and gross > 0
            and held >= HELD_THROUGH_OWN_FUNDS_SHARE * gross)


def _q10(fund: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Q10 when the fund's Form ADV filing gives a type other than Carta's: the filing's type is the suggestion and Carta's
    is in the note. None when the filing gives none, or the two agree."""
    filing = q10_type(fund.get("fund_type_filing"))
    carta = q10_type(fund.get("fund_type_classification"))
    if filing is None or filing == carta:
        return None
    given = str(fund.get("fund_type_classification") or "").strip()
    origin = str(fund.get("fund_type_filing_from") or "").strip()
    note = NOTE_Q10.format(origin=origin, filing=filing.lower(),
                           carta=NOTE_Q10_CARTA.format(type=given) if given else NOTE_Q10_CARTA_NONE)
    return _row("Q10", "Q10", LABEL_Q10, filing, VERIFY, SOURCE_ADV, note, origin=origin)


def _q8_unclear(label: str, note: str) -> Dict[str, Any]:
    """Q8.(a) when Carta cannot say yes or no: the Excel file shows `Q8_UNCLEAR` and the guide's box starts empty."""
    return _row("Q8", "Q8.(a)", label, Q8_UNCLEAR, VERIFY, SOURCE_DATA, note, prefill="", placeholder=PLACEHOLDER_Q8_A)


def _q8_a(fund: Dict[str, Any], positions: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """`positions` are the fund's pooled positions from Query 7, or None when that query was not saved."""
    label = "Fund of funds? (8.(a))"
    code = str(fund.get("investment_strategy_code") or "").strip().upper()
    gross = to_number(fund.get("total_gross_assets"))
    # Query 1 leaves the pooled amount NULL only for a fund with no investment rows, which holds no pooled vehicles.
    pooled = to_number(fund.get("fmv_pooled_investment_vehicles")) or 0.0
    share = share_pct(pooled, gross) if gross is not None and gross > 0 else None
    if _held_mostly_through_other_funds(fund, gross):
        return _q8_unclear(label, NOTE_Q8_FEEDER)
    if code == FUND_OF_FUNDS_CODE:
        return _row("Q8", "Q8.(a)", label, "Yes", VERIFY, SOURCE_DATA, "")
    if share is None:
        return _manual("Q8", "Q8.(a)", label, "", PLACEHOLDER_Q8_A)
    if share < FUND_OF_FUNDS_SHARE:
        return _row("Q8", "Q8.(a)", label, "No", VERIFY, SOURCE_DATA, "")
    if positions is None:
        return _q8_unclear(label, NOTE_Q8_NO_ISSUERS.format(share=_pct(share)))
    fund_share, others = _issuer_check(positions, gross)
    if fund_share >= FUND_OF_FUNDS_SHARE:
        return _row("Q8", "Q8.(a)", label, "Yes", VERIFY, SOURCE_DATA, "")
    names = "; the largest other issuers are " + ", ".join(others) if others else ""
    return _q8_unclear(label, NOTE_Q8_NOT_FUNDS.format(share=_pct(share), fund_share=_pct(fund_share), names=names))


def _q26(fund: Dict[str, Any]) -> List[Dict[str, Any]]:
    label = "Administrator other than your firm? (26.(a))"
    administered = _flag(fund.get("is_administered_by_carta"))
    if administered:
        return [_row("Q26", "Q26.(a)", label, "Yes", VERIFY, SOURCE_DATA, ""),
                _row("Q26", "Q26.(b)", "Name of administrator (26.(b))", "Carta", VERIFY, SOURCE_DATA, ""),
                _manual("Q26", "Q26.(c)-(f)", LABEL_Q26_REST, "", enter_from(ADMINISTRATION_AGREEMENT))]
    placeholder = enter_from(ADMINISTRATION_AGREEMENT)
    return [_manual("Q26", "Q26.(a)", label, "", placeholder),
            _manual("Q26", "Q26.(b)-(f)", "26.(b) to (f)", "", placeholder)]


def q14_answer(fund: Dict[str, Any], demo: Dict[str, Any], era: bool = False) -> Dict[str, Any]:
    """Q14 as both files show it: `display`, the `note` to print beside it and under the box (the warning on a 0% the GP's
    missing commitment may make wrong, else empty), `status`, `source` and `value`. `prior_filing.q14_figure` holds the
    arithmetic."""
    q = q14_figure(fund, demo)
    code = norm_currency(fund.get("reporting_currency"))
    answer = {"value": q["value"], "display": DASH, "status": VERIFY, "source": SOURCE_DATA,
              "note": ""}  # type: Dict[str, Any]
    if q["state"] == Q14_NO_INVESTOR:
        answer.update(status=MANUAL, source=SOURCE_NONE, value=None)
    elif q["value"] is None:
        answer.update(status=MANUAL, source=SOURCE_NONE)
    else:
        answer["display"] = _pct(q["value"])
        if q["state"] == Q14_NO_COMMITMENT:
            answer.update(source=SOURCE_HINT, note=NOTE_Q14_NO_COMMITMENT % _pct(q["gp_nav_share"]))
        elif q["own_fund_committed"] and q["own_fund_source"] == SOURCE_HINT:
            answer["source"] = SOURCE_HINT
    return answer


def _q6(fund: Dict[str, Any], demo: Dict[str, Any], link_checked: bool) -> Dict[str, Any]:
    """Q6 from the firm's own-fund check, the link between this fund and its other funds, in this order:

    1. a link: a fund that holds at least `HELD_THROUGH_OWN_FUNDS_SHARE` of its gross assets through another fund is a
       "Feeder" (`_held_mostly_through_other_funds`), one that holds less is shown as holding other funds, and a fund
       another fund holds is a "Master (held by <those funds>)", and one whose LP records alone include one of the firm's
       funds is a plain "Master". A link found by name or amount only is a suggestion;
    2. a name that says feeder, blocker or master with no link: a suggestion, never an answer, whether or not the queries ran;
    3. "No" only when the check ran for this fund and `detect` found no link of any kind for it, applied or not.
       `link_checked` is false without Query 7 and for an exempt reporting adviser (no LP records are read);
       `own_fund_unsettled` marks a fund the check ties to another fund without applying it (a mutual pair, a link that
       removes nothing, a name match, an ambiguous finding, the fund an own-fund LP record names), and a parallel fund
       is not known to be free of links either;
    4. otherwise Manual: with no link data there is no guess."""
    holds, held_by = fund.get("own_fund_holds") or [], fund.get("own_fund_held_by") or []
    parts, sources = [], []  # type: List[str], List[Optional[str]]
    if holds:
        word = Q6_FEEDER if _held_mostly_through_other_funds(fund, to_number(fund.get("total_gross_assets"))) else ROLE_HOLDS
        parts.append("%s: %s" % (word, ", ".join(str(h["fund_name"]) for h in holds)))
        sources += [h.get("source") for h in holds]
    lp_master = (to_number(fund.get("own_fund_lp_removed")) or 0) > 0
    if held_by or lp_master:
        parts.append(Q6_MASTER_HELD_BY.format(master=Q6_MASTER, holders=", ".join(str(h["fund_name"]) for h in held_by))
                     if held_by else Q6_MASTER)
        sources += [h.get("source") for h in held_by]
        if lp_master:
            sources.append(SOURCE_DATA if demo.get("own_fund_source") == SOURCE_DATA else SOURCE_HINT)
    if parts:
        return _row("Q6", "Q6", LABEL_Q6, "; ".join(parts), VERIFY, merge_source(sources) or SOURCE_DATA, NOTE_Q6_LINK)
    words = [w for w in name_role_words(fund.get("fund_name")) if w != "parallel"]
    if words:
        role = " or ".join(w.capitalize() for w in words)
        return _row("Q6", "Q6", LABEL_Q6, Q6_NAME_QUESTION.format(role=role), VERIFY, SOURCE_HINT,
                    "", prefill="", placeholder="%s? %s" % (role, enter_from(FUND_DOCUMENTS)))
    if link_checked and not fund.get("own_fund_unsettled") and fund.get("role") != "parallel":
        return _row("Q6", "Q6", LABEL_Q6, Q6_NO, VERIFY, SOURCE_DATA, "")
    return _manual("Q6", "Q6", LABEL_Q6, "", enter_from(FUND_DOCUMENTS))


def _q8_b(fund: Dict[str, Any]) -> Dict[str, Any]:
    """Q8.(b), Yes when the own-fund check shows this fund holding other funds of the firm, else Manual."""
    holds = fund.get("own_fund_holds") or []
    if not holds:
        return _manual("Q8", "Q8.(b)", LABEL_Q8_B, "", enter_from(FUND_DOCUMENTS))
    return _row("Q8", "Q8.(b)", LABEL_Q8_B, "Yes", VERIFY, merge_source([x.get("source") for x in holds]) or SOURCE_DATA, "")


def fund_rows(fund: Dict[str, Any], demo: Dict[str, Any],
              positions: Optional[List[Dict[str, Any]]] = None, era: bool = False) -> List[Dict[str, Any]]:
    """The 7.B.(1) questions for one fund, in question order. `positions` are the fund's pooled positions (Query 7)."""
    demo = demo or {}
    q14 = q14_answer(fund, demo, era)
    link_checked = positions is not None and not era
    q6, q8b = _q6(fund, demo, link_checked), _q8_b(fund)
    q10 = _q10(fund)
    fof = to_number(demo.get("pct_fund_of_funds_nav"))
    label_q15_a = "% owned by funds of funds (15.(a))"
    fund_id = _fund_id(fund)
    rows = [*([fund_id] if fund_id else []),
            _q2(fund),
            _manual("Q3", "Q3", LABEL_Q3, "", enter_from(FORMATION_DOCUMENTS)),
            q6,
            _q8_a(fund, positions),
            q8b,
            *([q10] if q10 else []),
            *_form_d_rows(fund),
            _row("Q14", Q14_ROW, LABEL_Q14, q14["display"], q14["status"], q14["source"], q14["note"],
                 placeholder=enter_from(FUND_DOCUMENTS), percent=q14["value"]),
            (_row("Q15", "Q15.(a)", label_q15_a, _pct(fof), VERIFY, SOURCE_DATA, "", percent=fof)
             if fof is not None else _manual("Q15", "Q15.(a)", label_q15_a, "",
                                             enter_from(SUBSCRIPTION_AGREEMENTS))),
            _manual("Q15", "Q15.(b)", LABEL_Q15_B, "", enter_from(SUBSCRIPTION_AGREEMENTS)),
            _manual("Q23", "Q23", LABEL_Q23, "", enter_from(AUDIT_LETTER))]
    return rows + _q26(fund)


def limit_line(currency: Optional[str], total: float, mixed: bool) -> str:
    """One total against the 203(m) limit. The limit is in USD and Carta converts nothing. A USD total is compared only
    when it is the firm's only currency: another currency's total adds to it once converted, so a USD total under the
    limit proves nothing for a firm with funds in other currencies. "At or above" holds either way, because the other
    currencies only add."""
    limit = "%s %s" % (LIMIT_203M_CURRENCY, format(LIMIT_203M, ","))
    amount = money(currency, total)
    fill = {"amount": amount, "limit": limit}
    if currency == LIMIT_203M_CURRENCY and total >= LIMIT_203M:
        return LIMIT_LINE_AT_OR_ABOVE.format(**fill)
    if currency == LIMIT_203M_CURRENCY and not mixed:
        return LIMIT_LINE_BELOW.format(**fill)
    action = (LIMIT_ACTION_ADD if currency == LIMIT_203M_CURRENCY else LIMIT_ACTION_CONVERT).format(amount=amount)
    return LIMIT_LINE_CONVERT.format(action=action, **fill)


def private_fund_assets(funds: List[Dict[str, Any]], own_funds_checked: bool = False) -> Dict[str, Any]:
    """Section 2.B: each fund's gross assets plus uncalled commitments, added within one currency, never across
    currencies. A fund whose uncalled commitments are unknown adds its gross assets alone and is counted in the
    row's `uncalled_unknown`, so the total is never passed off as gross plus uncalled. Assets a fund holds through
    another fund of the firm (`raum_excluded`, from the own-fund check) are taken out, and the row counts the funds."""
    totals = {}  # type: Dict[Optional[str], List[float]]
    for fund in funds:
        figures = q11_figures(fund)
        amount = figures[GROSS_PLUS_UNCALLED]
        unknown = amount is None
        if unknown:
            amount = figures[GROSS_ONLY]
        if amount is None:
            continue
        held = to_number(fund.get("raum_excluded")) or 0.0
        entry = totals.setdefault(norm_currency(fund.get("reporting_currency")), [0.0, 0, 0, 0, 0.0])
        entry[0] += amount - held
        entry[1] += 1
        entry[2] += 1 if unknown else 0
        entry[3] += 1 if held else 0
        entry[4] += held
    rows = []
    for c in sorted(totals, key=currency_sort_key):
        total, count, unknown, taken_out, held = totals[c]
        flags = []
        if unknown:
            flags.append(SECTION_2B_UNKNOWN.format(n=unknown, count=count, note=UNCALLED_UNKNOWN_NOTE))
        if taken_out:
            flags.append(SECTION_2B_TAKEN_OUT.format(n=taken_out, count=count, amount=format_amount(c, held)))
        rows.append({"currency": c, "fund_count": count, "uncalled_unknown": unknown, "funds_taken_out": taken_out,
                     "flag": " ".join(flags), "limit_line": limit_line(c, total, len(totals) > 1),
                     "display": money(c, total)})
    return {"title": SECTION_2B_TITLE, "note": SECTION_2B_NOTE,
            "feeders_note": SECTION_2B_FEEDERS_CHECKED if own_funds_checked else SECTION_2B_FEEDERS,
            "convert_note": SECTION_2B_CONVERT if len(rows) > 1 else "",
            # What the guide page needs to say each row again from the cards as the user has them.
            "texts": {"limit": LIMIT_203M, "limit_currency": LIMIT_203M_CURRENCY,
                      "unknown": SECTION_2B_UNKNOWN, "unknown_note": UNCALLED_UNKNOWN_NOTE,
                      "taken_out": SECTION_2B_TAKEN_OUT,
                      "at_or_above": LIMIT_LINE_AT_OR_ABOVE, "below": LIMIT_LINE_BELOW, "convert": LIMIT_LINE_CONVERT,
                      "action_add": LIMIT_ACTION_ADD, "action_convert": LIMIT_ACTION_CONVERT,
                      "convert_note": SECTION_2B_CONVERT},
            "status": VERIFY, "status_kind": "flag",
            "source": SOURCE_DATA, "source_label": SOURCE_LABELS[SOURCE_DATA], "rows": rows}


def _pooled_positions(data: Dict[str, Any]) -> Optional[Dict[str, List[Dict[str, Any]]]]:
    """Query 7's pooled positions per fund, or None when the data file has none (the query was not saved)."""
    rows = data.get("pooled_positions")
    if not isinstance(rows, list):
        return None
    by_fund = {}  # type: Dict[str, List[Dict[str, Any]]]
    for row in rows:
        by_fund.setdefault(row.get("fund_uuid"), []).append(row)
    return by_fund


def attach(data: Dict[str, Any]) -> None:
    """Write `schedule_d_answers` into the data file: rows per fund, and Section 2.B for an ERA."""
    from fund_domicile import q2_place_keys  # fund_domicile imports this module, so the import waits for the call
    funds = data.get("funds") or []
    demos = data.get("investor_demographics") or {}
    positions = _pooled_positions(data)
    by_fund = {}  # type: Dict[str, List[Dict[str, Any]]]
    for fund in funds:
        uuid = fund.get("fund_uuid")
        if uuid:
            by_fund[uuid] = fund_rows(fund, demos.get(uuid) or {}, None if positions is None else positions.get(uuid, []),
                                    is_era(data))
    # Q14 once per fund, for the per-fund row, the ERA table and the comparison with last year.
    q14 = {f["fund_uuid"]: q14_answer(f, demos.get(f["fund_uuid"]) or {}, is_era(data)) for f in funds if f.get("fund_uuid")}
    block = {"title": SECTION_TITLE, "answer_labels": ANSWER_LABELS,
             "client_type_short_labels": CLIENT_TYPE_SHORT_LABELS,
             "firm_totals_order": list(FIRM_TOTALS_ORDER),
             "shared_answer_ids": list(SHARED_ANSWER_IDS), "suggestion_source": SOURCE_HINT, "confirm_reasons": list(CONFIRM_ALL_REASONS), "q2_words": Q2_WORDS, "q2_places": q2_place_keys(), "by_fund": by_fund, "q14_by_fund": q14}  # type: Dict[str, Any]
    if is_era(data):
        block["private_fund_assets"] = private_fund_assets(funds, isinstance(data.get("own_funds"), dict))
    data[ANSWERS_KEY] = block
