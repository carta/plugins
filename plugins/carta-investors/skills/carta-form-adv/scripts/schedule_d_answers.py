# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""The Schedule D Section 7.B.(1) questions beyond Q1, Q11, Q13 and Q16, answered where Carta holds the data. Q10 has a
row only for a fund whose Form ADV filing gives a type other than Carta's.

Registered advisers and exempt reporting advisers (ERAs) both complete 7.B.(1) for every private fund, so the
rows are the same for both. `attach` writes them into the data file as `schedule_d_answers`; the guide and the
Excel file render those rows as they are, so the wording lives here and nowhere else.

Each row has an `id` (the question, the key the guide keeps the user's edits under), a `status`: `Verify` (Carta
gives a value; check it before filing) or `Manual` (Carta has none; the `note` says why). `source` says where a
value came from: `data` (read from Carta's records), `hint` (a guess the user has not confirmed) or `user` (the
user confirmed it). The guide shows each row as an editable box: `hint` is the one line under the box (only where it
tells the user something to check or do) and `placeholder` is what an empty box says; the Excel file reads
`note`. Nothing is summed across currencies.

For an ERA the block also holds Section 2.B private fund assets, one total per fund currency.
"""
from typing import Any, Dict, List, Optional

from data_checks import is_era, looks_like_fund, money, share_pct
import required_fields
from own_funds import ROLE_HOLDS, merge_source, name_role_words
from prior_filing import (GROSS_ONLY, GROSS_PLUS_UNCALLED, Q14_NO_COMMITMENT, Q14_NO_INVESTOR,
                          currency_sort_key, format_amount, norm_currency, q10_type, q11_figures, q14_figure, to_number)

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
                 SOURCE_NONE: DASH, SOURCE_ADV: "From the Form ADV filing", SOURCE_FORMD: "From the SEC Form D filing",
                 SOURCE_WAREHOUSE_INCORPORATION: "From Carta's incorporation address",
                 SOURCE_WAREHOUSE_DOMICILE: "From Carta's fund terms"}

# The Source column of the guide's fund table: the short tag of each domicile source, one line wide. A cell keeps the full
# wording (SOURCE_LABELS) as its title; a source with no tag here is a suggestion.
DOMICILE_SOURCE_TAGS = {SOURCE_USER: "You", SOURCE_ADV: "Form ADV filing", SOURCE_FORMD: "SEC Form D",
                        SOURCE_WAREHOUSE_INCORPORATION: "Carta", SOURCE_WAREHOUSE_DOMICILE: "Carta"}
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

# A firm-wide count of investors is a count of partner records: one per investor per fund. Carta does not match an
# investor across funds, so one in several funds counts once in each. The guide's template carries a copy that a test
# keeps in step.
LP_RECORDS_LABEL = "LP records"
LP_RECORDS_NOTE = ("One record per investor per fund: an investor in several funds counts once in each fund. "
                   "Carta does not match investors across funds.")

SECTION_TITLE = "Schedule D 7.B.(1) — other questions"
# The states of an answer box in the guide. "Manual" is what an empty box shows (the status of a Manual row).
# The one tag every place that shows a value Carta read from a record wears (an unedited answer's status, section titles, legends).
ANSWER_CARTA = "Carta"
ANSWER_REVIEWED = "Reviewed"
ANSWER_ENTERED = "You entered"
APPLY_ALL_LABEL = "Apply to all funds"
APPLY_ALL_DESCRIPTION = "Fills every other fund that has no answer you typed or confirmed."
APPLY_ALL_FILLED = "Filled {count} funds"
APPLY_ALL_FILLED_ONE = "Filled 1 fund"
# "Confirm Carta-sourced data" confirms every answer that holds a value from a real source; the status next to it says what it did.
CONFIRM_ALL_LABEL = "Confirm Carta-sourced data"
CONFIRM_ALL_FIRM = "all funds"
CONFIRM_ALL_DONE = "Confirmed {count}"
CONFIRM_ALL_DONE_ONE = "Confirmed 1"
CONFIRM_ALL_LEFT = ". {left} left: {reasons}."
# In the order the status line lists them; the guide reads the keys from `confirm_reasons` in the data file.
CONFIRM_ALL_REASONS = {"suggestion": "suggestions", "empty": "empty", "carried": "last year's answers to confirm",
                       "choice": "answers waiting for your choice"}
# A suggestion is not confirmed by "Confirm Carta-sourced data"; its row has this button instead.
CONFIRM_ROW_LABEL = "Confirm"
CONFIRM_ALL_OR = " or "
# What the guide needs to word the boxes; it reads them from the data file so the words live here alone.
ANSWER_LABELS = {"reviewed": ANSWER_REVIEWED, "entered": ANSWER_ENTERED, "manual": MANUAL,
                 "domicile_user": SOURCE_LABELS[SOURCE_USER], "apply_all": APPLY_ALL_LABEL,
                 "apply_all_description": APPLY_ALL_DESCRIPTION, "apply_all_filled": APPLY_ALL_FILLED,
                 "apply_all_filled_one": APPLY_ALL_FILLED_ONE,
                 "confirm_all": CONFIRM_ALL_LABEL, "confirm_all_firm": CONFIRM_ALL_FIRM, "confirm_all_done": CONFIRM_ALL_DONE,
                 "confirm_all_done_one": CONFIRM_ALL_DONE_ONE, "confirm_all_left": CONFIRM_ALL_LEFT, "confirm_all_or": CONFIRM_ALL_OR, "confirm_row": CONFIRM_ROW_LABEL,
                 **{"confirm_all_" + k: v for k, v in CONFIRM_ALL_REASONS.items()}}

# The answers a firm gives the same for every fund: who the general partner or manager is, the auditor and the administrator.
# The guide shows "Apply to all funds" in the Action column of these rows only (`shared_answer_ids` in the data file). Every other answer is
# computed from the fund's own data or differs by fund: state or country, master or feeder, Q8, the fund type, Q14 and Q15.
# Q26.(a) is Carta's own mark of whether Carta administers this fund, so it stays a per-fund check.
SHARED_ANSWER_IDS = ("Q3", "Q23", "Q26.(b)", "Q26.(c)-(f)", "Q26.(b)-(f)")

# What an empty Manual box says, and the one line under a box that tells the user something to check or do.
def enter_from(document: str) -> str:
    return "Enter from " + document


FORMATION_DOCUMENTS = "the fund formation documents"
FUND_DOCUMENTS = "the fund documents"
SUBSCRIPTION_AGREEMENTS = "the subscription agreements"
AUDIT_LETTER = "the audit engagement letter"
ADMINISTRATION_AGREEMENT = "your administration agreement"
HINT_Q2 = "Enter the state or country from %s." % FORMATION_DOCUMENTS
# What Q2's empty box says when only whether the fund is in the US is known; the guide also says it when the user
# changes that answer, so the words live here alone (`q2_words` in the data file).
Q2_PLACEHOLDER_OUTSIDE = "Outside the US: enter the country"
Q2_PLACEHOLDER_IN_US = "In the US: enter the state"
# The words of Q2's box once the user's yes or no differs from the one the build's record gave: the record's state or
# country no longer fits, so the box starts empty (the source then reads `ANSWER_LABELS["domicile_user"]`).
# The warning on a fund whose Q2 box names a place on the other side of the US line from its "Organized outside the US?"
# answer: 5.F.(3) and 5.C.(2) follow that answer, never the text in Q2. `{place}` is what the user typed.
Q2_WARN_OUTSIDE = 'Q2 names {place}, which is outside the US, but "{field}" is No.'
Q2_WARN_IN_US = 'Q2 names {place}, which is in the US, but "{field}" is Yes.'
Q2_WARN_DETAIL = 'Item 5.F.(3) and Item 5.C.(2) follow the answer to "{field}", not the state or country in Q2. Change one of them.'
Q2_WORDS = {"outside": Q2_PLACEHOLDER_OUTSIDE, "in_us": Q2_PLACEHOLDER_IN_US, "hint": HINT_Q2,
            "warn_outside": Q2_WARN_OUTSIDE, "warn_in_us": Q2_WARN_IN_US, "warn_detail": Q2_WARN_DETAIL}
HINT_Q23 = "One answer for 23.(a) to (h)."
HINT_Q26_A = "Carta also sets this mark for investments-only access; check it against %s." % ADMINISTRATION_AGREEMENT
HINT_Q26_B = "Enter the legal name from %s." % ADMINISTRATION_AGREEMENT
HINT_Q26_REST = "Location, whether the administrator is a related person, and who sends investor account statements."
PLACEHOLDER_Q8_A = "Enter Yes or No from %s" % FUND_DOCUMENTS

NOTE_Q2_NO_VALUE = ("Only whether the fund is in the US is known, not its state or country. Enter it from the formation "
                    "documents.")
NOTE_Q2_NONE = "No filing or Carta record gives a state or country of organization for the fund."
# What each source's value rests on; {origin} is the filing or record it was read from. Every one ends the same way.
NOTE_Q2_CHECK = "Check it against the formation documents."
NOTE_Q2_BY_SOURCE = {
    SOURCE_ADV: "Read from the {origin}, so it is the answer given then; a fund formed since is not in that filing. " + NOTE_Q2_CHECK,
    SOURCE_FORMD: "Read from the {origin}, a public filing under this fund's name, with the same legal form and series letter. " + NOTE_Q2_CHECK,
    SOURCE_WAREHOUSE_INCORPORATION: "Carta's incorporation address for the fund gives this. " + NOTE_Q2_CHECK,
    SOURCE_WAREHOUSE_DOMICILE: "Carta's fund terms give this as the fund's domicile. " + NOTE_Q2_CHECK,
    SOURCE_HINT: "{origin}. " + NOTE_Q2_CHECK,
}
NOTE_Q10 = "{origin} gives this fund's type as {filing}; Carta's strategy code gives {carta}. Check it against the offering documents."
NOTE_Q10_CARTA = "\"{type}\""
NOTE_Q10_CARTA_NONE = "no type"
NOTE_Q3 = "Carta does not mark which GP partner record is the fund's general partner or manager."
NOTE_Q6 = "Carta holds no master or feeder field. Answer 6.(a) to 6.(c) from the fund documents."
# Q6 answers. A fund no link ties to another fund of the firm is neither a feeder nor a master; the first two are the
# words the form's answer starts with when a link or a name says otherwise.
Q6_FEEDER = "Feeder"
Q6_MASTER = "Master"
Q6_NO = "No"
NOTE_Q6_NONE = "No other fund of yours holds this fund or is held by it in Carta."
NOTE_Q6_NAME = "The fund's name says {words}, but no link in Carta ties it to another fund of yours. Answer from the fund documents."
Q6_NAME_QUESTION = "{role}? (name suggests it)"
NOTE_Q6_LINK = ("Carta's link between this fund and other funds of yours shows this. Carta holds no master or feeder "
                "field, so confirm 6.(a) to 6.(c) and the fund IDs from the fund documents.")
NOTE_Q8_B = "Carta does not say whether the funds this fund invests in are managed by you or a related person."
NOTE_Q8_B_LINK = "Carta shows this fund holding other funds of yours: %s. Check them against the fund documents."
NOTE_Q8_NONE = "Carta has no gross assets above zero to measure pooled holdings against."
Q8_UNCLEAR = "Verify"
NOTE_Q8_FEEDER = ("Carta finds that at least {share} of this fund's gross assets are held through other funds of yours. Check the form's "
                  "feeder treatment before you answer 8.(a).").format(share="%d%%" % round(HELD_THROUGH_OWN_FUNDS_SHARE * 100))
NOTE_Q8_NO_ISSUERS = ("Carta's asset flags put {share} of gross assets in pooled investment vehicles, but the issuers were "
                      "not checked, and a position can be flagged as a fund when the issuer is an operating company. "
                      "Check the holdings before you answer yes.")
NOTE_Q8_NOT_FUNDS = ("Carta's asset flags put {share} of gross assets in pooled investment vehicles, but only {fund_share} is "
                     "in issuers whose names read like funds{names}. The flagged holdings may be operating companies, so "
                     "the answer is not clear. Check the holdings before you answer yes or no.")
# The Excel generator's GP_SHARE_NOTE is this text; the HTML template carries a copy that a test keeps in step.
NOTE_Q14 = ("Carta shows the GP's commitments plus "
            "those of LP records that are your own funds, as a share of committed capital; other related persons are "
            "not identified, and 0% can mean the GP commitment is not recorded.")
# An exempt reporting adviser's build runs no own-fund LP check (it has no Query 8), so no LP record is identified as one of its funds.
NOTE_Q14_ERA = ("Carta shows the GP's commitments only, "
                "as a share of committed capital; LP records that are your own funds are not identified, and other related "
                "persons are not identified either. 0% can mean the GP commitment is not recorded.")
NOTE_Q14_NONE = "Carta has no committed capital for this fund's partners."
NOTE_Q14_NO_INVESTOR = ("Every investor record in this fund is one of your own funds (%d left out, %s of commitments), so "
                        "no share is given. Enter Q14 from the fund documents.")
NOTE_Q14_OWN_FUNDS = "Includes %s from your own funds (%d LP record%s). The GP's commitments are %s of %s in all."
NOTE_Q14_NO_COMMITMENT = ("The GP holds %s of NAV but has no commitment on record, so 0.0%% may be wrong. Check the "
                          "fund documents.")
NOTE_Q15_A = "An investor that is a fund but not typed as a fund of funds in Carta is not counted."
NOTE_Q15_A_NONE = "Carta has no partner NAV for this fund at the reporting date."
NOTE_Q15_B = "Carta does not record which investors are qualified clients."
NOTE_Q23 = "Carta's fund data has no auditor field. Enter 23.(a) to (h) from the audit engagement letter."
NOTE_Q26_YES = ("Carta marks this fund as administered by Carta, and investments-only access sets the same mark. "
                + HINT_Q26_B)
NOTE_Q26_NO = ("Carta does not mark this fund as administered by Carta. Answer from %s." % ADMINISTRATION_AGREEMENT)
NOTE_Q26_REST = HINT_Q26_REST[:-1] + ": from " + ADMINISTRATION_AGREEMENT + "."

# Section 2.B (ERAs that report under 203(m), Item 2.B.(2) or (3)).
SECTION_2B_TITLE = "Schedule D Section 2.B — private fund assets (203(m) advisers only)"
SECTION_2B_NOTE = ("Complete it only if you report as a private fund adviser under 203(m), Item 2.B.(2) or (3); a "
                   "venture capital adviser under 203(l), Item 2.B.(1), leaves it blank. It is each fund's gross "
                   "assets plus uncalled (unfunded) commitments at the reporting date, the basis rule 203(m)-1 "
                   "uses for private fund assets. Agree it with your compliance team.")
SECTION_2B_FEEDERS = ("Carta does not mark feeders or funds that hold other funds of the same firm, so the "
                      "figure may count some assets twice. Remove any your filing leaves out.")
# Rule 203(m)-1: a private fund adviser with private fund assets under this limit, managed from the US, is exempt.
LIMIT_203M = 150000000
LIMIT_203M_CURRENCY = "USD"
LIMIT_203M_SCOPE = ("The limit counts only assets you manage from a place of business in the US, which Carta cannot "
                    "tell. A 203(l) venture capital adviser leaves Section 2.B blank.")
SECTION_2B_FEEDERS_CHECKED = ("Assets a fund holds through another fund of yours, where Carta links the position to that "
                              "fund, are taken out so they are counted once. A fund Carta cannot link is not; remove "
                              "any your filing leaves out.")
# One wording for the build (the Excel and the data file) and the guide page, which fills the {placeholders} again when a
# fund card changes.
SECTION_2B_TAKEN_OUT = "{n} of {count} funds had assets held through another fund of yours taken out ({amount})."
SECTION_2B_UNKNOWN = "{n} of {count} funds at gross assets only. {note}"
LIMIT_LINE_AT_OR_ABOVE = "{amount} is at or above the {limit} limit for the 203(m) exemption. {scope}"
LIMIT_LINE_BELOW = "{amount} is below the {limit} limit for the 203(m) exemption. {scope}"
LIMIT_LINE_CONVERT = ("The 203(m) exemption limit is {limit} and Carta does not convert currencies. {action} yourself "
                      "before you compare it. {scope}")
LIMIT_ACTION_ADD = "Add the other currencies' totals, converted, to {amount}"
LIMIT_ACTION_CONVERT = "Convert {amount}"
SECTION_2B_CONVERT = ("Funds report in more than one currency and Carta does not convert currencies, so each "
                      "total is shown separately. Convert them yourself before entering one figure.")


# The labels of the rows Carta cannot answer.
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
# adds one row per fund and field.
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


def _row(q: str, id: str, label: str, display: str, status: str, source: str, note: str,
         hint: Optional[str] = None, placeholder: str = "", prefill: Optional[str] = None,
         percent: Optional[float] = None, origin: str = "") -> Dict[str, Any]:
    """One answer. `display` is what the Excel file prints beside the `note`. The guide shows an answer box that starts
    with `prefill` (by default `display` of a Verify row and nothing for a Manual row; a row whose `display` is not an
    answer, such as Q2's when no record named a state or country, or an unclear Q8.(a), passes an empty one: a box starts with something that can be filed) and says `placeholder` while it is empty. It prints `hint` under the box: the note by default (it says
    what to check), or the text passed, which is empty where the note only says Carta holds no value. `percent` is the
    figure in percent points (2.4 for 2.4%) when the row's value is a percentage: the Excel file stores it as a number
    with a percent format, the guide shows `display`. `required` is the row's marker from `required_fields.py` and `required_tag` the tag that goes beside its label. `origin`
    names the filing or record a Form ADV value was read from."""
    marker = required_fields.of(id)
    if hint is None:
        hint = note
    if prefill is None:
        prefill = "" if status == MANUAL else display
    return {"q": q, "id": id, "label": label, "display": display, "prefill": prefill, "status": status,
            "status_kind": "manual" if status == MANUAL else "flag", "percent": percent, "required": marker, "required_tag": required_fields.tag(marker),
            "source": source, "source_label": SOURCE_LABELS[source], "note": note, "hint": hint,
            "placeholder": placeholder, "origin": origin}


def _manual(q: str, id: str, label: str, note: str, placeholder: str, hint: str = "") -> Dict[str, Any]:
    return _row(q, id, label, DASH, MANUAL, SOURCE_NONE, note, hint, placeholder)


def domicile_confirmed(source: Any) -> bool:
    """True when a fund's domicile came from a record or the user's answer; a hint, or no source, is a suggestion."""
    return source in DOMICILE_CONFIRMED_SOURCES


def unconfirmed_domicile_funds(funds: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Funds whose domicile answer is only the suggestion."""
    return [f for f in funds if isinstance(f.get("organized_outside_us"), bool) and not domicile_confirmed(f.get("domicile_source"))]


# The id of the Schedule D Q2 row; saved_answers.py and the guide name the same row.
Q2_ROW = "Q2"
Q14_ROW = "Q14"  # the id of the Q14 row: the Excel file links the Firm Overview to its cell


def _q2(fund: Dict[str, Any]) -> Dict[str, Any]:
    """Q2: the state or country as read where a source gave it, else only whether the fund is in the US."""
    outside = fund.get("organized_outside_us")
    label = LABEL_Q2
    if not isinstance(outside, bool):
        return _manual("Q2", Q2_ROW, label, NOTE_Q2_NONE, enter_from(FORMATION_DOCUMENTS))
    source = fund.get("domicile_source")
    source = source if source in SOURCE_LABELS and source != SOURCE_DATA else SOURCE_HINT
    value = str(fund.get("domicile_value") or "").strip()
    if value:
        # A state or country a record named is a value to file: the box starts with it (the default prefill).
        origin = str(fund.get("domicile_from") or "").strip()
        note = NOTE_Q2_BY_SOURCE.get(source, NOTE_Q2_CHECK).format(origin=origin)
        return _row("Q2", Q2_ROW, label, value, VERIFY, source, note, origin=origin)
    answer = Q2_PLACEHOLDER_OUTSIDE if outside else Q2_PLACEHOLDER_IN_US
    # Only whether it is in the US is known: the box stays empty until the user enters the state or country.
    return _row("Q2", Q2_ROW, label, answer, VERIFY, SOURCE_USER if source == SOURCE_USER else SOURCE_HINT,
                NOTE_Q2_NO_VALUE, HINT_Q2, placeholder=answer, prefill="")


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
    share_text = ("; pooled investment vehicles are %s of gross assets by Carta's asset flags" % _pct(share)
                  if share is not None else "")
    if _held_mostly_through_other_funds(fund, gross):
        return _q8_unclear(label, NOTE_Q8_FEEDER)
    if code == FUND_OF_FUNDS_CODE:
        return _row("Q8", "Q8.(a)", label, "Yes", VERIFY, SOURCE_DATA,
                    "Carta's strategy code for this fund is fund of funds%s." % share_text)
    if share is None:
        return _manual("Q8", "Q8.(a)", label, NOTE_Q8_NONE, PLACEHOLDER_Q8_A)
    flagged = ("Pooled investment vehicles are %s of gross assets by Carta's asset flags; the form answers yes "
               "at %d percent or more of total assets." % (_pct(share), int(FUND_OF_FUNDS_SHARE)))
    if share < FUND_OF_FUNDS_SHARE:
        return _row("Q8", "Q8.(a)", label, "No", VERIFY, SOURCE_DATA, flagged)
    if positions is None:
        return _q8_unclear(label, NOTE_Q8_NO_ISSUERS.format(share=_pct(share)))
    fund_share, others = _issuer_check(positions, gross)
    if fund_share >= FUND_OF_FUNDS_SHARE:
        return _row("Q8", "Q8.(a)", label, "Yes", VERIFY, SOURCE_DATA,
                    flagged + " Issuers whose names read like funds are %s of gross assets." % _pct(fund_share))
    names = "; the largest other issuers are " + ", ".join(others) if others else ""
    return _q8_unclear(label, NOTE_Q8_NOT_FUNDS.format(share=_pct(share), fund_share=_pct(fund_share), names=names))


def _q26(fund: Dict[str, Any]) -> List[Dict[str, Any]]:
    label = "Administrator other than your firm? (26.(a))"
    administered = _flag(fund.get("is_administered_by_carta"))
    if administered:
        return [_row("Q26", "Q26.(a)", label, "Yes", VERIFY, SOURCE_DATA, NOTE_Q26_YES, HINT_Q26_A),
                _row("Q26", "Q26.(b)", "Name of administrator (26.(b))", "Carta", VERIFY, SOURCE_DATA, NOTE_Q26_YES,
                     HINT_Q26_B),
                _manual("Q26", "Q26.(c)-(f)", LABEL_Q26_REST, NOTE_Q26_REST, enter_from(ADMINISTRATION_AGREEMENT),
                        HINT_Q26_REST)]
    placeholder = enter_from(ADMINISTRATION_AGREEMENT)
    return [_manual("Q26", "Q26.(a)", label, NOTE_Q26_NO, placeholder),
            _manual("Q26", "Q26.(b)-(f)", "26.(b) to (f)", NOTE_Q26_NO, placeholder)]


def q14_answer(fund: Dict[str, Any], demo: Dict[str, Any], era: bool = False) -> Dict[str, Any]:
    """Q14 as both files show it: `display`, the `note` to print beside it, `hint` (what the guide prints under the box:
    the note of a figure, or what is specific to a fund with no figure), `extra_note` (what is specific to the fund,
    empty for a plain figure), `status`, `source` and `value`. `prior_filing.q14_figure` holds the arithmetic."""
    q = q14_figure(fund, demo)
    code = norm_currency(fund.get("reporting_currency"))
    base_note = NOTE_Q14_ERA if era else NOTE_Q14
    answer = {"value": q["value"], "display": DASH, "status": VERIFY, "source": SOURCE_DATA, "extra_note": "",
              "note": base_note}  # type: Dict[str, Any]
    if q["state"] == Q14_NO_INVESTOR:
        answer.update(status=MANUAL, source=SOURCE_NONE, value=None,
                      extra_note=NOTE_Q14_NO_INVESTOR % (q["own_fund_records"], format_amount(code, q["own_fund_committed"])))
    elif q["value"] is None:
        answer.update(status=MANUAL, source=SOURCE_NONE, extra_note=NOTE_Q14_NONE)
    else:
        answer["display"] = _pct(q["value"])
        if q["state"] == Q14_NO_COMMITMENT:
            answer.update(source=SOURCE_HINT, extra_note=NOTE_Q14_NO_COMMITMENT % _pct(q["gp_nav_share"]))
        elif q["own_fund_committed"]:
            n = q["own_fund_records"]
            answer["extra_note"] = NOTE_Q14_OWN_FUNDS % (
                format_amount(code, q["own_fund_committed"]), n, "" if n == 1 else "s",
                format_amount(code, q["gp_committed"] or 0.0), format_amount(code, q["total_committed"] or 0.0))
            if q["own_fund_source"] == SOURCE_HINT:
                answer["source"] = SOURCE_HINT
    answer["note"] = " ".join(t for t in (base_note, answer["extra_note"]) if t) if answer["status"] == VERIFY \
        else answer["extra_note"]
    # A fund with no figure keeps only the sentence that says what to do: "no committed capital" is the empty box.
    answer["hint"] = answer["note"] if answer["status"] == VERIFY or q["state"] == Q14_NO_INVESTOR else ""
    return answer


def _q6(fund: Dict[str, Any], demo: Dict[str, Any], link_checked: bool) -> Dict[str, Any]:
    """Q6 from the firm's own-fund check, the link between this fund and its other funds, in this order:

    1. a link: a fund that holds at least `HELD_THROUGH_OWN_FUNDS_SHARE` of its gross assets through another fund is a
       "Feeder" (`_held_mostly_through_other_funds`), one that holds less is shown as holding other funds, and a fund
       another fund holds, or whose LP records include one of the firm's funds, is a "Master". A link found by name or
       amount only is a suggestion;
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
        parts.append(Q6_MASTER + (": " + ", ".join(str(h["fund_name"]) for h in held_by) if held_by else ""))
        sources += [h.get("source") for h in held_by]
        if lp_master:
            sources.append(SOURCE_DATA if demo.get("own_fund_source") == SOURCE_DATA else SOURCE_HINT)
    if parts:
        return _row("Q6", "Q6", LABEL_Q6, "; ".join(parts), VERIFY, merge_source(sources) or SOURCE_DATA, NOTE_Q6_LINK)
    words = [w for w in name_role_words(fund.get("fund_name")) if w != "parallel"]
    if words:
        role = " or ".join(w.capitalize() for w in words)
        return _row("Q6", "Q6", LABEL_Q6, Q6_NAME_QUESTION.format(role=role), VERIFY, SOURCE_HINT,
                    NOTE_Q6_NAME.format(words=" and ".join(words)), prefill="",
                    placeholder="%s? %s" % (role, enter_from(FUND_DOCUMENTS)))
    if link_checked and not fund.get("own_fund_unsettled") and fund.get("role") != "parallel":
        return _row("Q6", "Q6", LABEL_Q6, Q6_NO, VERIFY, SOURCE_DATA, NOTE_Q6_NONE, hint="")
    return _manual("Q6", "Q6", LABEL_Q6, NOTE_Q6, enter_from(FUND_DOCUMENTS))


def _q8_b(fund: Dict[str, Any]) -> Dict[str, Any]:
    """Q8.(b), Yes when the own-fund check shows this fund holding other funds of the firm, else Manual."""
    holds = fund.get("own_fund_holds") or []
    if not holds:
        return _manual("Q8", "Q8.(b)", LABEL_Q8_B, NOTE_Q8_B, enter_from(FUND_DOCUMENTS))
    return _row("Q8", "Q8.(b)", LABEL_Q8_B, "Yes", VERIFY, merge_source([x.get("source") for x in holds]) or SOURCE_DATA,
                NOTE_Q8_B_LINK % ", ".join(str(h["fund_name"]) for h in holds))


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
    rows = [_q2(fund),
            _manual("Q3", "Q3", LABEL_Q3, NOTE_Q3, enter_from(FORMATION_DOCUMENTS)),
            q6,
            _q8_a(fund, positions),
            q8b,
            *([q10] if q10 else []),
            _row("Q14", Q14_ROW, LABEL_Q14, q14["display"], q14["status"], q14["source"], q14["note"],
                 q14["hint"], enter_from(FUND_DOCUMENTS), percent=q14["value"]),
            (_row("Q15", "Q15.(a)", label_q15_a, _pct(fof), VERIFY, SOURCE_DATA, NOTE_Q15_A, percent=fof)
             if fof is not None else _manual("Q15", "Q15.(a)", label_q15_a, NOTE_Q15_A_NONE,
                                             enter_from(SUBSCRIPTION_AGREEMENTS))),
            _manual("Q15", "Q15.(b)", LABEL_Q15_B, NOTE_Q15_B, enter_from(SUBSCRIPTION_AGREEMENTS)),
            _manual("Q23", "Q23", LABEL_Q23, NOTE_Q23, enter_from(AUDIT_LETTER), HINT_Q23)]
    return rows + _q26(fund)


def limit_line(currency: Optional[str], total: float, mixed: bool) -> str:
    """One total against the 203(m) limit. The limit is in USD and Carta converts nothing. A USD total is compared only
    when it is the firm's only currency: another currency's total adds to it once converted, so a USD total under the
    limit proves nothing for a firm with funds in other currencies. "At or above" holds either way, because the other
    currencies only add."""
    limit = "%s %s" % (LIMIT_203M_CURRENCY, format(LIMIT_203M, ","))
    amount = money(currency, total)
    fill = {"amount": amount, "limit": limit, "scope": LIMIT_203M_SCOPE}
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
            "texts": {"limit": LIMIT_203M, "limit_currency": LIMIT_203M_CURRENCY, "scope": LIMIT_203M_SCOPE,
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
             "domicile_source_tags": DOMICILE_SOURCE_TAGS, "client_type_short_labels": CLIENT_TYPE_SHORT_LABELS,
             "firm_totals_order": list(FIRM_TOTALS_ORDER),
             "shared_answer_ids": list(SHARED_ANSWER_IDS), "suggestion_source": SOURCE_HINT, "confirm_reasons": list(CONFIRM_ALL_REASONS), "q2_words": Q2_WORDS, "q2_places": q2_place_keys(), "by_fund": by_fund, "q14_by_fund": q14}  # type: Dict[str, Any]
    if is_era(data):
        block["private_fund_assets"] = private_fund_assets(funds, isinstance(data.get("own_funds"), dict))
    data["schedule_d_answers"] = block
