# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""The Actions list: everything to enter, verify or confirm before filing, in one list the guide's Actions tab shows.

`attach` writes it into the data file as `actions`; the guide's Actions tab renders
the rows as they are, so the wording lives in the module that owns each source and here only where a sentence has no
other home. Rows come from, in the order they hold the filing back:

* Enter: every answer box of `schedule_d_answers` that starts empty (a Manual row, Q2 when no record named its state or country, a Q8.(a)
  Carta cannot answer), the per-fund fields no row asks (`schedule_d_answers.PER_FUND_ENTRIES`; a fund that has an answer row for one
  of them, such as its private fund ID or Form D file number, is asked to verify that value instead of entering it) and the firm-level
  items IARD asks for (`FIRM_ENTRIES_*` below);
* Choose and Confirm saved answers, after a build that read a saved answers file (`saved_answers.py`): a saved answer whose Carta
  value changed since it was saved, and each fund carrying answers from last year's file;
* Verify: every filled answer the user has not already confirmed, and the Q11 method until the user picks it;
* Check the data: the warnings in `checks` (`data_checks.py`), one row each: negative values, a ledger gap, funds with
  no data (still counted in Item 5.D and 5.F), a crypto fund with no digital assets, LP records named like the firm;
* Confirm matches: the own-fund findings that rest on a name or amount match, or could not be settled;
* Filing: funds left out of the filing (Query 5) and what differs from last year's filing.

A row that reads the same for two or more funds is one firm-level row naming them (`_shared_rows`), so a firm's list does not grow
with its fund count; a fund with no data at all has no per-fund rows but one by-hand row, and the Check row for funds with no data
asks once whether they belong in the filing.

Every row says whether the filer must fill it (`requirement`, from `required_fields.py`, the one table; `required_tag` is the tag beside the row's item), and
the tab shows the legend for that tag beside the progress text.

Within a group the rows that name the whole firm (`fund_uuid` is None, the shared rows included) come first, then the per-fund rows
in the order of the sources above (`_order_key`); the guide reads the list in that order.

Every row is Open when built. The guide marks a row Done when the user ticks it, or answers the row it points at (the
`answer_id`), or picks the Q11 method (`closes_with`); a Choose row is Done while the user's earlier answer is the one in use, or (for a Schedule D answer) once the user confirms Carta's new value. A row names a fund and a Form ADV item, never an investor.
"""
import hashlib
from typing import Any, Dict, Iterable, List, Optional, Tuple

from data_checks import funds_without_data, is_era, warning_text
import filing_checks
import own_funds
import prior_filing
import required_fields
import saved_answers
import schedule_d_answers as answers

GROUP_CHOOSE, GROUP_CARRIED = "choose", "carried"
GROUP_ENTER, GROUP_VERIFY, GROUP_CHECK, GROUP_CONFIRM, GROUP_FILING = "enter", "verify", "check", "confirm", "filing"
GROUPS = [(GROUP_ENTER, "Enter"), (GROUP_CHOOSE, "Choose"), (GROUP_CARRIED, "Confirm saved answers"), (GROUP_VERIFY, "Verify"), (GROUP_CHECK, "Check the data"),
          (GROUP_CONFIRM, "Confirm matches"), (GROUP_FILING, "Filing")]
GROUP_LABELS = dict(GROUPS)
GROUP_ORDER = {g: n for n, (g, _) in enumerate(GROUPS)}
GROUP_HELP = {
    GROUP_CHOOSE: "Tick a row to use your earlier answer instead of Carta's new value.",
    GROUP_CARRIED: "Tick a row to keep last year's answer in the file you save.",
}
STATUS_OPEN, STATUS_DONE = "Open", "Done"
TITLE = "Actions"
PROGRESS_TEMPLATE = "{done} of {total} actions completed"
NONE_TEXT = "Nothing to do: no action is open."
# The button above the tables: its label names what a press does.
COMPLETED_TOGGLE = {"hide": "Hide completed", "show": "Show completed"}
WHOLE_FIRM = "Whole firm"

# Where a row's place is; the guide's tab carries these words.
TAB_FIRM, TAB_FUNDS, TAB_IARD, TAB_PRIOR, TAB_FILING = "firm", "funds", "iard", "prior", "filing"
WHERE = {TAB_FIRM: "Firm Overview", TAB_FUNDS: "Per-Fund Detail", TAB_IARD: "IARD Checklist (guide)",
         TAB_PRIOR: "Last Year's Filing", TAB_FILING: filing_checks.TITLE}
WHERE_OWN_FUNDS = "Firm Overview, Your own funds, counted once (Own Funds sheet in Excel)"

ENTER_TEXT = "{label}. {placeholder}."
ENTER_SUGGESTION_TEXT = "{label}. {placeholder} ({suggestion})."
ENTER_FIELD_TEXT = "{field}. Enter it in IARD; find it in: {source}."
VERIFY_TEXT = "Check {label}: {shows} {display}."
VERIFY_SUGGESTION_TEXT = "Check {label}: {display} ({suggestion})."
# The wording of a Verify row for a value a source suggested for the fund (`schedule_d_answers.source_suggestion`), by row id;
# {name} is the fund's name in that source.
SUGGESTION_VERIFY_TEXT = {
    answers.FUND_ID_ROW: "Check the private fund ID: {shows} {display} for {name}.",
    answers.FORM_D_ROW: "Check the Form D file number: EDGAR lists {display} for {name}.",
    answers.EXEMPTION_ROW: "Check the exemption: EDGAR's Form D names {display}.",
}
# The Verify row for the private fund ID of a master that has no data in Carta, suggested to the fund that holds its data:
# {name} is the master's name in the filing, {assets} is empty or ", gross assets USD 1,234" (empty when the filing's Q11 is
# zero or missing), {fund} is this fund's name. The ID belongs to one fund, so the row says not to file the master with it too.
MASTER_TWIN_TEXT = ("Check the private fund ID: your last Form ADV lists {name} ({display}{assets}) as the master; in Carta that "
                    "master has no data and {fund} holds the assets. If they are the same fund in IARD, use {display} for it "
                    "and do not file {name} as a separate fund with the same ID.")
# Who the value in a Verify row came from, said as the subject of "... shows <value>". A Form ADV value names its filing's
# type and date instead (the row's `origin`).
SHOWS_BY_SOURCE = {s: "%s %s" % (answers.SOURCE_LABELS[s], "show" if s == answers.SOURCE_WAREHOUSE_DOMICILE else "shows")
                   for s in (answers.SOURCE_ADV, answers.SOURCE_FORMD, answers.SOURCE_WAREHOUSE_INCORPORATION,
                             answers.SOURCE_WAREHOUSE_DOMICILE)}
SHOWS_DEFAULT = "Carta shows"
# Q2's suggestion is only a guess at in or outside the US, so its rows ask for a confirmation instead of presenting it as Carta's value.
Q2_CONFIRM_TEXT = "{label}: confirm; suggested {suggested}."
DOMICILE_FIRM_ITEM = "Items 5.F.(3) and 5.C.(2)"
DOMICILE_FIRM_TEXT = ("{count} of {total} funds have a suggested domicile, not a confirmed one: no record gave their state or country. "
                      "Items 5.F.(3) and 5.C.(2) count each fund where it is suggested, so a fund organized outside the US "
                      "may be counted as a US fund. Confirm each one under Schedule D Q2.")
NON_DISCRETIONARY_ITEM = "Item 5.F.(2)(b)"
NON_DISCRETIONARY_TEXT = ("Enter the non-discretionary part of your regulatory AUM and its number of accounts in the Item 5.F table, "
                          "one pair per currency; both start at 0.")
Q11_METHOD_TEXT = ("Pick the Q11 gross asset value method your firm used last year; the files show it as "
                   "\"" + prior_filing.METHOD_NOT_CONFIRMED + "\".")
Q11_METHOD_ITEM = prior_filing.Q11_ITEM
CONFIRM_ROLE_TEXT = "Confirm this fund's own-fund role, {role} ({basis}), against the fund documents."
CONFIRM_RECORDS_TEXT = ("Confirm {count} LP record{s} left out of the counts as your own funds ({basis}) against the "
                        "fund documents.")
LEFT_OUT_ITEM = "Funds in the filing"
LEFT_OUT_AFTER_DATE = ("Left out of the filing: formed {vintage_date}, after {reporting_date}. If it was formed on or "
                       "before {reporting_date}, correct its vintage date in Carta, then run the filing again.")
LEFT_OUT_NO_STATUS = ("Left out of the filing: no onboarding status in Carta. If your firm advises it, confirm its status "
                      "in Carta, then run the filing again.")
LEFT_OUT_OTHER = "Left out of the filing ({reason}). Check whether your firm advises it."
PRIOR_REVIEW_TEXT = "Review {count} item{s} that differ from last year's filing ({items}); the Last Year's Filing tab lists them."
PRIOR_MISSING_TEXT = ("This fund is in last year's filing but not among Carta's funds for this date: check whether it "
                      "belongs in this filing.")
PRIOR_ITEM = "Compared with last year"
CHOOSE_TEXT = "{label}: {conflict} Carta's new value is shown; tick this row to use your earlier answer."
CARRIED_TEXT = "Confirm the {count} answer{s} carried over from last year's saved file (marked \"{marker}\")."
CARRIED_ITEM = "Saved answers"

# A row that says the same thing for several funds is one firm-level row naming them; a row nobody else shares stays the fund's own.
SHARED_FUND_LABEL = "{count} funds"
SHARED_ALL_FUNDS = "Applies to all {count} funds."
SHARED_ALL_WITH_DATA = "Applies to all {count} funds that have data."
SHARED_SOME_FUNDS = "Applies to {count} funds: {names}."
NO_DATA_BY_HAND_TEXT = ("Carta has no data for this fund. If it stays in the filing, enter its Schedule D 7.B.(1) items "
                        "by hand in IARD.")
NO_DATA_BY_HAND_ITEM = "Schedule D 7.B.(1)"
Q10_TYPE_ITEM = "Schedule D 7.B.(1) Q10"
Q10_TYPE_TEXT = ("Carta tags {funds} as \"{fund_type}\" from the strategy code, which is only a hint. "
                 "Confirm Q10 against the offering documents.")
Q10_FUNDS_ALL = "all {count} funds that have data"
Q10_FUND_UNSETTLED = "{name}, which has data and no type in the Form ADV filing,"
Q10_FUNDS_UNSETTLED = "{count} funds that have data and no type in the Form ADV filing ({names})"
# Q10 is asked about once only for a firm with more funds than this.
Q10_TYPE_MIN_FUNDS = 3

# Firm-level items IARD asks for that Carta cannot answer: (Form ADV item, the field, where to find it). The guide's
# IARD Checklist tab lists the same items for an exempt reporting adviser; a test keeps the two in step.
FIRM_ENTRIES_ERA = [
    ("Item 1",    "Identifying information about the adviser (names, addresses, contacts, websites, books and records)", "IARD / internal"),
    ("Item 2.B",  "Basis for reporting as an exempt reporting adviser (venture capital or private fund adviser)",        "Internal legal"),
    ("Item 2.C",  "State securities authority notice filings",                                                            "Internal legal"),
    ("Item 3",    "Form of organization, fiscal year end, state or country of organization",                            "Formation documents"),
    (required_fields.SECTION_2B_ITEM, "Schedule D Section 2.B private fund assets for 203(m) advisers",                                    "Carta's figure is on the Firm Overview sheet"),
    ("Item 6",    "Other business activities",                                                                           "Internal"),
    ("Item 7.A",  "Affiliated advisers and broker-dealers",                                                              "Internal legal"),
    ("Item 7.B",  "Private funds the adviser or a related person advises (Schedule D 7.B.(1) per fund)",               "Fund list from Carta"),
    ("Item 10",   "Control persons",                                                                                     "Ownership records"),
    ("Item 11",   "Disclosure information (regulatory / criminal history)",                                              "Compliance / legal"),
    ("Sched A/B/C", "Direct owners, executive officers and indirect owners of the adviser",                             "Cap table / ownership records"),
]  # type: List[Any]
FIRM_ENTRIES_REGISTERED = [
    ("5.A",      "Total number of employees (full-time + part-time)",        "Internal HR records"),
    ("5.B",      "Employees performing investment advisory functions",         "Internal HR records"),
    ("5.C",      "Types of compensation arrangements (checkboxes)",           "Advisory agreements / fund docs"),
    ("5.E",      "% of regulatory AUM using performance-based fees",          "Advisory agreements"),
    ("5.G",      "Types of advisory services provided (checkboxes)",          "Advisory agreements"),
    ("5.J",      "Sponsor wrap fee programs? (Y/N)",                          "Internal"),
    ("Item 6",   "Other business activities",                                 "Internal"),
    ("Item 7.A", "Affiliated advisers and broker-dealers",                    "Internal legal"),
    ("Item 8",   "Participation or interest in client transactions",          "Compliance records"),
    ("Item 9",   "Custodian name, address, sweep arrangements",               "Custody agreement"),
    ("Item 10",  "Control persons",                                            "Ownership records"),
    ("Item 11",  "Disclosure information (regulatory / criminal history)",    "Compliance / legal"),
    ("Sched A/B","Direct and indirect ownership of the adviser",              "Cap table / ownership records"),
]  # type: List[Any]

def _target(tab: str, fund_uuid: Optional[str] = None) -> Dict[str, Any]:
    return {"tab": tab, "fund_uuid": fund_uuid}


def _row(id: str, group: str, fund: Optional[Dict[str, Any]], item: str, text: str, where: str,
         target: Optional[Dict[str, Any]], answer_id: Optional[str] = None,
         closes_with: Optional[str] = None, *, requirement: str) -> Dict[str, Any]:
    name = str((fund or {}).get("fund_name") or "").strip() if fund else ""
    return {"id": id, "group": group, "group_label": GROUP_LABELS[group], "fund_uuid": (fund or {}).get("fund_uuid"),
            "fund": name or (WHOLE_FIRM if fund is None else "—"), "item": item, "text": text, "where": where,
            "target": target, "answer_id": answer_id, "closes_with": closes_with, "status": STATUS_OPEN,
            "requirement": requirement, "required_tag": required_fields.tag(requirement)}


def _fund_where(fund: Dict[str, Any]) -> str:
    return "%s, %s" % (WHERE[TAB_FUNDS], str(fund.get("fund_name") or "").strip() or "—")


def _shows(row: Dict[str, Any]) -> str:
    """The subject of "... shows <value>" for a Verify row's source; a Form ADV value names the filing it was read from."""
    origin = str(row.get("origin") or "").strip()
    if row["source"] == answers.SOURCE_ADV and origin:
        return origin + " shows"
    return SHOWS_BY_SOURCE.get(row["source"], SHOWS_DEFAULT)


def enter_row_text(r: Dict[str, Any]) -> str:
    """The Actions sentence for an answer box that starts empty: the one place the Enter wording is chosen.

    The guide words a Q2 row again after the user flips the fund's yes or no; that box then has a user source and no
    suggestion, so it takes `ENTER_TEXT`, which the build ships as `enter_text`.
    """
    if r["id"] == answers.Q2_ROW and r["source"] == answers.SOURCE_HINT:
        return Q2_CONFIRM_TEXT.format(label=r["label"], suggested=r["placeholder"][:1].lower() + r["placeholder"][1:])
    template = ENTER_SUGGESTION_TEXT if r["source"] == answers.SOURCE_HINT else ENTER_TEXT
    return template.format(label=r["label"], placeholder=r["placeholder"], suggestion=answers.SUGGESTION_LABEL.lower())


def _answer_rows(fund: Dict[str, Any], rows: List[Dict[str, Any]]) -> List[Tuple[str, Dict[str, Any]]]:
    """(the question's id, the row) for every Enter and Verify row of one fund's Schedule D answers."""
    out = []  # type: List[Tuple[str, Dict[str, Any]]]
    uuid = fund.get("fund_uuid")
    for r in rows:
        item = "Schedule D 7.B.(1) %s" % r["id"]
        # A box that starts empty is typed into, whatever the row's status: Manual, Q2 when no record named its state or country, an unclear Q8.(a).
        if not r["prefill"]:
            text = enter_row_text(r)
            out.append((r["id"], _row("enter|%s|%s" % (uuid, r["id"]), GROUP_ENTER, fund, item, text,
                                      _fund_where(fund), _target(TAB_FUNDS, uuid), r["id"], "answer",
                                      requirement=r["required"])))
        elif r["status"] == answers.VERIFY and r["source"] != answers.SOURCE_USER:
            template = VERIFY_SUGGESTION_TEXT if r["source"] == answers.SOURCE_HINT else VERIFY_TEXT
            text = template.format(label=r["label"], display=r["display"], suggestion=answers.SUGGESTION_LABEL.lower(),
                                   shows=_shows(r))
            if r.get("master_twin"):
                gross = r.get("source_gross_assets")
                text = MASTER_TWIN_TEXT.format(
                    name=r["source_name"], display=r["display"], fund=fund.get("fund_name"),
                    assets=", gross assets " + prior_filing.format_amount(prior_filing.FILING_CURRENCY, gross) if gross else "")
            elif r.get("source_name"):
                text = SUGGESTION_VERIFY_TEXT[r["id"]].format(shows=_shows(r), display=r["display"], name=r["source_name"])
                if r["note"]:
                    text += " " + r["note"]
            out.append((r["id"], _row("verify|%s|%s" % (uuid, r["id"]), GROUP_VERIFY, fund, item, text,
                                      _fund_where(fund), _target(TAB_FUNDS, uuid), r["id"], "answer",
                                      requirement=r["required"])))
    return out


def _shared_rows(keyed: List[Tuple[str, Dict[str, Any]]], rows_for: int, others: int) -> List[Dict[str, Any]]:
    """Rows whose group, question and text are the same for two or more funds become one firm-level row that names them
    (the filer does not decide or enter anything differently per fund); a row no other fund shares stays the fund's own.
    The merged id holds the question and a digest of the text and of the funds the row covers, so a saved tick closes
    the row only while it says the same words about the same funds (a fund added, or one that gains data, makes a new id
    and the row starts Open), and `replaces` lists the per-fund ids it stands for so a tick saved against them still
    closes it. `rows_for` is how many funds
    have rows; `others` how many more the filing holds (funds with no data, which have no rows)."""
    groups = {}  # type: Dict[Tuple[str, str, str], List[Dict[str, Any]]]
    for key, row in keyed:
        groups.setdefault((row["group"], key, row["text"]), []).append(row)
    out = []  # type: List[Dict[str, Any]]
    for (group, key, text), rows in groups.items():
        # Q2 names each fund's own state or country, and the guide rewords its row when the user flips the fund's yes or no.
        if len(rows) == 1 or key == answers.Q2_ROW:
            out.extend(rows)
            continue
        count = len(rows)
        names = ", ".join(r["fund"] for r in rows)
        if count == rows_for:
            applies = (SHARED_ALL_WITH_DATA if others else SHARED_ALL_FUNDS).format(count=count)
        else:
            applies = SHARED_SOME_FUNDS.format(count=count, names=names)
        first = rows[0]
        covered = ",".join(sorted(str(r["fund_uuid"]) for r in rows))
        digest = hashlib.sha1(("%s\n%s" % (text, covered)).encode("utf-8")).hexdigest()[:8]
        row = _row("%s|all|%s|%s" % (group, key, digest), group, None, first["item"], "%s %s" % (text, applies),
                   WHERE[TAB_FUNDS], _target(TAB_FUNDS), first["answer_id"], first["closes_with"],
                   requirement=first["requirement"])
        row["fund"] = SHARED_FUND_LABEL.format(count=count)
        row["replaces"] = [r["id"] for r in rows]
        if first["closes_with"] == "answer":
            row["answer_funds"] = [r["fund_uuid"] for r in rows]
        out.append(row)
    return out


def _fund_type_row(data: Dict[str, Any], with_data: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """One Verify row when every fund that has data and no Q10 type in the Form ADV filing (`fund_type_filing`) carries the
    same Carta type, at least 2 funds have data and the firm has more than a few funds. A fund the filing gives a type for is
    left out: one whose type differs from Carta's is asked about in its own Q10 row, and one whose type agrees needs no question."""
    unsettled = [f for f in with_data if not f.get("fund_type_filing")]
    types = {str(f.get("fund_type_classification") or "").strip() for f in unsettled}
    if (not unsettled or len(with_data) < 2 or len(data.get("funds") or []) <= Q10_TYPE_MIN_FUNDS or len(types) != 1
            or "" in types):
        return None
    names = [str(f.get("fund_name") or "").strip() for f in unsettled]
    if len(unsettled) == len(with_data):
        funds = Q10_FUNDS_ALL.format(count=len(unsettled))
    elif len(unsettled) == 1:
        funds = Q10_FUND_UNSETTLED.format(name=names[0])
    else:
        funds = Q10_FUNDS_UNSETTLED.format(count=len(unsettled), names=", ".join(names))
    return _row("verify|firm|q10_type", GROUP_VERIFY, None, Q10_TYPE_ITEM,
                Q10_TYPE_TEXT.format(funds=funds, fund_type=types.pop()), WHERE[TAB_FUNDS], _target(TAB_FUNDS),
                requirement=required_fields.of("q10_type"))


def _enter_and_verify(data: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    funds = data.get("funds") or []
    by_fund = (data.get("schedule_d_answers") or {}).get("by_fund") or {}
    no_data = {f.get("fund_uuid") for f in funds_without_data(funds)}
    with_data = [f for f in funds if f.get("fund_uuid") and f.get("fund_uuid") not in no_data]
    keyed_enter, keyed_verify = [], []  # type: List[Tuple[str, Dict[str, Any]]], List[Tuple[str, Dict[str, Any]]]
    by_hand = []  # type: List[Dict[str, Any]]
    for fund in with_data:
        uuid = fund.get("fund_uuid")
        for key, row in _answer_rows(fund, by_fund.get(uuid) or []):
            (keyed_enter if row["group"] == GROUP_ENTER else keyed_verify).append((key, row))
        asked = {answers.ROW_FIELDS[r["id"]] for r in by_fund.get(uuid) or [] if r["id"] in answers.ROW_FIELDS}
        for n, (field, source) in enumerate(answers.PER_FUND_ENTRIES):
            if field in asked:  # the fund has an answer row for it: a Verify row, not an Enter row
                continue
            keyed_enter.append(("field%d" % n, _row("enter|%s|field%d" % (uuid, n), GROUP_ENTER, fund, "Schedule D 7.B.(1)",
                                                    ENTER_FIELD_TEXT.format(field=field, source=source), _fund_where(fund),
                                                    _target(TAB_FUNDS, uuid), requirement=required_fields.of("field"))))
    for fund in funds:
        if fund.get("fund_uuid") in no_data:
            by_hand.append(_row("enter|%s|by_hand" % fund["fund_uuid"], GROUP_ENTER, fund, NO_DATA_BY_HAND_ITEM,
                                NO_DATA_BY_HAND_TEXT, _fund_where(fund), _target(TAB_FUNDS, fund["fund_uuid"]),
                                requirement=required_fields.of("by_hand")))
    enter = _shared_rows(keyed_enter, len(with_data), len(no_data)) + by_hand
    verify = _shared_rows(keyed_verify, len(with_data), len(no_data))
    for n, (item, field, source) in enumerate(FIRM_ENTRIES_ERA if is_era(data) else FIRM_ENTRIES_REGISTERED):
        enter.append(_row("enter|firm|%d" % n, GROUP_ENTER, None, item,
                          ENTER_FIELD_TEXT.format(field=field, source=source), WHERE[TAB_IARD], _target(TAB_IARD),
                          requirement=required_fields.of("firm_entry|" + item, "firm_entry")))
    if prior_filing.method_not_confirmed(data):
        verify.insert(0, _row("verify|firm|q11_method", GROUP_VERIFY, None, Q11_METHOD_ITEM, Q11_METHOD_TEXT,
                              WHERE[TAB_FIRM], _target(TAB_FIRM), None, "q11_method",
                              requirement=required_fields.of("q11_method")))
    if not is_era(data):
        verify.append(_row("verify|firm|non_discretionary", GROUP_VERIFY, None, NON_DISCRETIONARY_ITEM, NON_DISCRETIONARY_TEXT,
                           WHERE[TAB_FIRM], _target(TAB_FIRM), requirement=required_fields.of("non_discretionary")))
    guessed = answers.unconfirmed_domicile_funds(funds)
    if guessed and not is_era(data):  # an ERA files no Item 5.F.(3) or 5.C.(2)
        verify.append(_row("verify|firm|domicile", GROUP_VERIFY, None, DOMICILE_FIRM_ITEM,
                           DOMICILE_FIRM_TEXT.format(count=len(guessed), total=len(funds)), WHERE[TAB_FIRM],
                           _target(TAB_FIRM), requirement=required_fields.of("domicile")))
    q10 = _fund_type_row(data, with_data)
    if q10:
        verify.append(q10)
    return {GROUP_ENTER: enter, GROUP_VERIFY: verify}


def _fund_lookup(data: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {f["fund_uuid"]: f for f in data.get("funds") or [] if f.get("fund_uuid")}


def _checks(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    funds = _fund_lookup(data)
    block = data.get("checks")
    out = []  # type: List[Dict[str, Any]]
    for n, w in enumerate((block.get("warnings") if isinstance(block, dict) else None) or []):
        if w.get("code") in filing_checks.CODES:  # these are Verify rows (`_filing_checks`), the same sentence
            continue
        fund = funds.get(w.get("fund_uuid"))
        out.append(_row("check|%s|%s|%d" % (w.get("fund_uuid") or "firm", w.get("code"), n), GROUP_CHECK,
                        fund, "Data check", warning_text(w),
                        _fund_where(fund) if fund else WHERE[TAB_FIRM], _target(TAB_FUNDS if fund else TAB_FIRM,
                                                                                  w.get("fund_uuid") if fund else None),
                        requirement=required_fields.of("check|%s" % w.get("code"), "check")))
    return out


def _confirms(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    block = data.get("own_funds")
    if not isinstance(block, dict):
        return []
    funds = _fund_lookup(data)
    era = is_era(data)
    out = []  # type: List[Dict[str, Any]]
    target = _target(TAB_FIRM)
    for r in block.get("funds") or []:
        if r.get("role_confirmed", True):
            continue
        out.append(_row("confirm|%s|role" % r.get("fund_uuid"), GROUP_CONFIRM, funds.get(r.get("fund_uuid")),
                        "Section 2.B" if era else "Item 5.F.(2)",
                        CONFIRM_ROLE_TEXT.format(role=str(r.get("role_label") or "").lower(),
                                                 basis=r.get("basis_label") or ""), WHERE_OWN_FUNDS, target,
                        requirement=required_fields.of("confirm")))
    counts = {}  # type: Dict[Any, int]
    for r in block.get("lp_records") or []:
        if not r.get("confirmed", True):
            key = (r.get("fund_uuid"), r.get("basis_label"))
            counts[key] = counts.get(key, 0) + 1
    for (uuid, basis), n in sorted(counts.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1]))):
        out.append(_row("confirm|%s|lp|%s" % (uuid, basis), GROUP_CONFIRM, funds.get(uuid), "Item 5.D, Q13, Q16",
                        CONFIRM_RECORDS_TEXT.format(count=n, s="" if n == 1 else "s", basis=(basis or "").lower()),
                        WHERE_OWN_FUNDS, target, requirement=required_fields.of("confirm")))
    for n, f in enumerate(block.get("finding_items") or []):
        text = own_funds.FINDING_ACTIONS.get(f.get("kind"))
        if text:
            out.append(_row("confirm|%s|finding%d" % (f.get("fund_uuid"), n), GROUP_CONFIRM,
                            funds.get(f.get("fund_uuid")), "Section 2.B" if era else "Item 5.F.(2), Q13", text,
                            WHERE_OWN_FUNDS, target, requirement=required_fields.of("confirm")))
    return out


def _left_out(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    out = []  # type: List[Dict[str, Any]]
    for n, r in enumerate(filing_checks.left_out_funds(data)):
        reason = r.get("reason")
        if reason == filing_checks.REASON_AFTER_DATE:
            text = LEFT_OUT_AFTER_DATE.format(vintage_date=str(r.get("vintage_date") or "—")[:10],
                                              reporting_date=data.get("reporting_date"))
        elif reason == filing_checks.REASON_NO_STATUS:
            text = LEFT_OUT_NO_STATUS
        else:
            text = LEFT_OUT_OTHER.format(reason=reason)
        out.append(_row("filing|%s|left_out|%d" % (r.get("fund_uuid"), n), GROUP_FILING,
                        {"fund_uuid": r.get("fund_uuid"), "fund_name": r.get("fund_name")}, LEFT_OUT_ITEM, text,
                        "Not in the files: left out of the filing", None, requirement=required_fields.of("left_out")))
    return out


def _prior(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    comparison = (data.get("prior_filing") or {}).get("comparison")
    if not isinstance(comparison, dict):
        return []
    by_name = {}  # type: Dict[Any, List[Dict[str, Any]]]
    for f in data.get("funds") or []:
        by_name.setdefault(f.get("fund_name"), []).append(f)
    out = []  # type: List[Dict[str, Any]]
    for r in comparison.get("funds") or []:
        differs = [it for it in r.get("items") or [] if it.get("status") != prior_filing.SAME]
        if not differs:
            continue
        fund = (by_name.get(r.get("fund_name")) or [None])[0] or {"fund_name": r.get("fund_name")}
        out.append(_row("filing|%s|prior" % (fund.get("fund_uuid") or r.get("fund_name")), GROUP_FILING, fund,
                        PRIOR_ITEM, PRIOR_REVIEW_TEXT.format(
                            count=len(differs), s="" if len(differs) == 1 else "s",
                            items=", ".join(str(it.get("item")) for it in differs)),
                        WHERE[TAB_PRIOR], _target(TAB_PRIOR), requirement=required_fields.of("prior")))
    for n, f in enumerate(comparison.get("not_in_carta") or []):
        out.append(_row("filing|prior_missing|%d" % n, GROUP_FILING, {"fund_uuid": None, "fund_name": f.get("name")},
                        PRIOR_ITEM, PRIOR_MISSING_TEXT, WHERE[TAB_PRIOR], _target(TAB_PRIOR),
                        requirement=required_fields.of("prior_missing")))
    return out


def _filing_checks(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """One Verify row per finding of `filing_checks`: the sentence the Data checks show. A fund's finding is the fund's own row,
    a firm-level finding names its funds in the sentence and points at the Filing comparison tab, which holds its figures; the
    other-adviser finding is not in that tab and points at the Firm Overview."""
    funds = _fund_lookup(data)
    out = []  # type: List[Dict[str, Any]]
    for n, f in enumerate((data.get("filing_checks") or {}).get("findings") or []):
        fund = funds.get(f.get("fund_uuid"))
        firm_tab = TAB_FIRM if f["code"] == filing_checks.OTHER_ADVISER else TAB_FILING
        out.append(_row("verify|%s|%s|%d" % (f.get("fund_uuid") or "firm", f["code"], n), GROUP_VERIFY, fund, f["item"],
                        f["text"], _fund_where(fund) if fund else WHERE[firm_tab],
                        _target(TAB_FUNDS if fund else firm_tab, f.get("fund_uuid") if fund else None),
                        requirement=required_fields.of("filing_check")))
    return out


def _saved(data: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    """One Choose row per saved answer whose Carta value changed, and one Confirm row per fund (or the firm) that carries
    answers from last year's file. A row names a fund and an item, never an investor."""
    block = data.get("saved_answers")
    out = {GROUP_CHOOSE: [], GROUP_CARRIED: []}  # type: Dict[str, List[Dict[str, Any]]]
    if not isinstance(block, dict):
        return out
    funds = _fund_lookup(data)
    for c in block.get("conflicts") or []:
        fund = funds.get(c["fund_uuid"])
        text = CHOOSE_TEXT.format(label=c["label"], conflict=saved_answers.CONFLICT_TEXT.format(earlier=c["text"], now=c["carta_text"]))
        out[GROUP_CHOOSE].append(_row("choose|%s|%s" % (c["fund_uuid"], c["key"]), GROUP_CHOOSE, fund, c["label"], text,
                                      _fund_where(fund) if fund else WHERE[TAB_FIRM],
                                      _target(TAB_FUNDS, c["fund_uuid"]) if fund else _target(TAB_FIRM), c["key"], "saved_choice",
                                      requirement=required_fields.of("choose")))
    for uuid in block.get("carried") or []:
        n = sum(1 for a in block.get("applied") or [] if a["fund_uuid"] == uuid)
        n += 1 if uuid == saved_answers.FIRM_EDITS_ID and block.get("q11_method") else 0
        fund = funds.get(uuid)
        out[GROUP_CARRIED].append(_row(
            "carried|%s" % uuid, GROUP_CARRIED, fund, CARRIED_ITEM,
            CARRIED_TEXT.format(count=n, s="" if n == 1 else "s", marker=saved_answers.EARLIER_LAST_YEAR_LABEL),
            _fund_where(fund) if fund else WHERE[TAB_FIRM],
            _target(TAB_FUNDS, uuid) if fund else _target(TAB_FIRM), None, "saved_carried",
            requirement=required_fields.of("carried")))
    return out


def _order_key(item: Dict[str, Any]) -> Tuple[int, bool]:
    """The group's place, then the whole-firm rows before the per-fund rows."""
    return GROUP_ORDER[item["group"]], item["fund_uuid"] is not None


def build(data: Dict[str, Any]) -> Dict[str, Any]:
    got = _enter_and_verify(data)
    saved = _saved(data)
    items = sorted(got[GROUP_ENTER] + saved[GROUP_CHOOSE] + saved[GROUP_CARRIED] + got[GROUP_VERIFY] + _filing_checks(data) + _checks(data) + _confirms(data) + _left_out(data)
                   + _prior(data), key=_order_key)
    counts = {g: sum(1 for i in items if i["group"] == g) for g, _ in GROUPS}
    return {"title": TITLE, "status_open": STATUS_OPEN, "status_done": STATUS_DONE,
            "progress": PROGRESS_TEMPLATE, "none_text": NONE_TEXT,
            "groups": [{"key": g, "label": label, "help": GROUP_HELP.get(g, ""), "count": counts[g]} for g, label in GROUPS],
            "where": WHERE, "total": len(items), "items": items,
            "legend": required_fields.LEGEND, "toggle_completed": COMPLETED_TOGGLE,
            # The guide words a Q2 row again from this template when the user changes the fund's yes or no.
            "enter_text": ENTER_TEXT}


def attach(data: Dict[str, Any]) -> None:
    """Write `actions` into the data file. Run it last: it reads the answers, the own-fund block and the comparison."""
    data["actions"] = build(data)


def ensure(data: Dict[str, Any]) -> None:
    """The guide generator calls this: a data file written before the list existed gets it from its own contents."""
    if not isinstance(data.get("actions"), dict):
        attach(data)


def summary(block: Dict[str, Any], done: Iterable[str] = ()) -> str:
    """The one line the build prints and SKILL.md's closing message quotes: how many actions are open, by group. `done`
    names the actions a saved answers file closes, which are not open (the guide shows them Done)."""
    closed = set(done)
    counts = {g["key"]: g["count"] - sum(1 for i in block["items"] if i["group"] == g["key"] and i["id"] in closed)
              for g in block["groups"]}
    total = sum(counts.values())
    parts = ["%d %s" % (counts[g["key"]], g["label"].lower()) for g in block["groups"] if counts[g["key"]]]
    return "actions: %d open (%s)" % (total, ", ".join(parts)) if parts else "actions: 0 open"
