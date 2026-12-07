# /// script
# requires-python = ">=3.12"
# dependencies = ["openpyxl>=3.1"]
# ///
"""
Form ADV Part 1A — Excel Filing Reference Generator
Reads form_adv_data.json, writes a multi-sheet .xlsx workbook.

Blue text   = a value from Carta. Change it and every figure calculated from it follows.
Black text  = calculated by a formula over the blue values; do not type over it.
Orange cells = Must be entered manually in the IARD web portal.
"""

import json, argparse, re, sys, textwrap
from datetime import datetime
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.cell.cell import MergedCell
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from form_adv_excel_live import (
    COUNTED_NO, COUNTED_YES, INVESTOR_LIST_SHEET, LIST_COLUMNS, NO_COUNTRY_MARKS, OWN_FUND_NO, OWN_FUND_YES,
    RESIDENCY_COUNT_FIELDS, RESIDENCY_NAV_FIELDS, TYPE_FIELDS, TYPE_LABELS, US_COUNTRY_NAMES, US_NAMES_COLUMN, US_NAMES_HEADER, ListRanges, Tally, key_is_usable,
    list_column, list_index, quote, residency_key, sheet_ref,
)
import actions
import required_fields
from form_adv_excel_stored_values import store_formula_values
import saved_answers
from form_adv_ledger_gate import no_ledger_data_message
from build_form_adv_data import DOMICILE_USER
from data_checks import is_era, no_nav_note
from schedule_d_answers import (BEFORE_YOU_FILE, CLIENT_RESPONSIBILITY, FIELD_EXEMPTION, FIELD_FISCAL_YEAR_END, FIELD_FORM_D,
                                FIELD_FUND_ID, FIELD_LEGAL_NAME, FIELD_MIN_INVESTMENT, FIELD_OPEN_TO_NEW,
                                FIELD_OTHER_ADVISERS, LP_RECORDS_LABEL, LP_RECORDS_NOTE, Q14_ROW, SUGGESTION_LABEL,
                                UNCALLED_UNKNOWN_NOTE, domicile_confirmed, unconfirmed_domicile_funds)
from schedule_d_answers import ANSWER_REVIEWED as answers_reviewed_label, FIRM_TOTALS_ORDER
from schedule_d_answers import ANSWER_CARTA as answers_carta_label
from prior_filing import (
    GROSS_ONLY, GROSS_PLUS_UNCALLED, METHOD_NOT_CONFIRMED, NO_CURRENCY_LABEL, counted_raum, currency_sort_key, gross_method,
    method_not_confirmed, norm_currency, q11_computed, q11_figures, to_number,
)

# ── Colour palette ───────────────────────────────────────────────────────────
MANUAL_FILL  = PatternFill("solid", fgColor="FED7AA")   # light orange — manual IARD entry
HDR_FILL     = PatternFill("solid", fgColor="F1F5F9")   # pale grey   — column headers
SECT_FILL    = PatternFill("solid", fgColor="E2E8F0")   # light grey  — section dividers
FUND_FILL    = PatternFill("solid", fgColor="1E40AF")   # dark blue   — fund name banner
WARN_FILL    = PatternFill("solid", fgColor="FEF3C7")   # light amber — warning banner
INFO_FILL    = PatternFill("solid", fgColor="EAF0F8")   # light blue  — info box: Before you file and the no-NAV banners (the guide's --info-subtle)
SAVED_FILL   = PatternFill("solid", fgColor="DCFCE7")   # light green — an answer you saved in an earlier run

# The spreadsheet convention: blue for a typed-in value, black for a formula.
CARTA_FONT   = Font(color="0000FF")
CALC_FONT    = Font(color="000000")
CALC_BOLD    = Font(color="000000", bold=True)
CALC_ITALIC  = Font(color="000000", italic=True)
MANUAL_FONT  = Font(color="7C2D12", italic=True)
HDR_FONT     = Font(color="1E293B", bold=True)
WARN_FONT    = Font(bold=True, color="78350F")
INFO_FONT    = Font(bold=True, color="1A1A1A")                     # the guide's --text-default
BOLD         = Font(bold=True)
ITALIC       = Font(italic=True, color="6B7280")
# Every table cell, in every block of every sheet, carries this one border.
_EDGE        = Side(style="thin", color="CBD5E1")
THIN         = Border(left=_EDGE, right=_EDGE, top=_EDGE, bottom=_EDGE)
RIGHT        = Alignment(horizontal="right")
LEFT         = Alignment(horizontal="left")

# Number formats: cells hold numbers and these set how they read.
COUNT_FORMAT    = "#,##0"
FUND_COUNT_FORMAT = '0" private fund(s)"'
PCT_FORMAT      = "0.0%"
DATE_FORMAT     = "yyyy-mm-dd"

# Zoom each sheet opens at. The investor table is eleven columns wide, so a larger zoom
# would push it past a laptop screen.
DEFAULT_ZOOM = 125
SHEET_ZOOM = {"Investor Demographics": 100}


# ── Helpers ──────────────────────────────────────────────────────────────────

MIXED_CURRENCY_ACTION = "Convert them yourself before entering a single figure in IARD."
MIXED_CURRENCY_NOTE = (
    "Funds report in more than one currency. Carta does not convert currencies, so amounts are "
    "shown per currency. " + MIXED_CURRENCY_ACTION
)
NO_COUNTRY_LABEL = "No country on file"
# The LP residency groups, named the same on Firm Overview, Investor List and in the HTML guide
# (its RESIDENCY map). NO_COUNTRY_LABEL is the group of LPs whose partner_country is empty.
RESIDENCY_LABELS = {"us": "US", "non_us": "Non-US", "no_country": NO_COUNTRY_LABEL}
RESIDENCY_ORDER = {key: i for i, key in enumerate(RESIDENCY_LABELS)}
# Item 5.F.(3) starts from the regulatory AUM of the funds organized outside the US: for a private fund adviser the
# clients are the funds, and most filers report this figure. The HTML template carries the same wording.
NON_US_RAUM_LABEL = "RAUM of funds organized outside the US"
NON_US_RAUM_TITLE = "Item 5.F.(3) — " + NON_US_RAUM_LABEL
ITEM_5C2_TITLE = "Item 5.C.(2) — Funds organized outside the US (% of clients)"
LOOK_THROUGH_TITLE = "Item 5.F.(3) — Investor look-through (Q16-style estimate)"
# Shown only when the own-fund check (Queries 7 and 8) did not run; when it ran, the "Your own funds, counted once"
# section says what was taken out.
DOUBLE_COUNT_NOTE = (
    "Carta does not mark feeders or funds that hold other funds of the same firm, so the figure may count some "
    "assets twice. Remove any your filing leaves out.")
OWN_FUNDS_MUTUAL_PAIRS = "These funds hold each other, so neither is taken out and assets may be counted twice: {names}."
FUNDS_OUTSIDE_US_LABEL = "Funds organized outside the US"
ALL_FUNDS_RAUM_LABEL = "Regulatory AUM, all funds"


def all_funds_raum_label(code):
    """The all-funds line names its currency: "all CHF funds". A group with no currency set keeps "all funds"."""
    return ALL_FUNDS_RAUM_LABEL.replace("all funds", f"all {code} funds") if code else ALL_FUNDS_RAUM_LABEL
EACH_FUND_IS_ONE_CLIENT = "each fund is one client"
DOMICILE_FIELD_LABEL = "Organized outside the US? (Item 5.F.(3))"
DOMICILE_SUGGESTED_MARK = f" ({SUGGESTION_LABEL})"
DOMICILE_MISSING_WARNING = (
    "Fund domicile is not in the data file, so the figure is not shown. Run the filing again and "
    "confirm which funds are organized outside the US.")
# Item 5.F's non-discretionary amount and accounts are boxes that start at 0 and carry this label; the HTML template carries
# the same wording.
VERIFY_LABEL = "Verify"
NON_DISCRETIONARY_LABEL = "Non-discretionary regulatory AUM"
NON_DISCRETIONARY_OVER_NOTE = "A non-discretionary figure must be between 0 and the total; one outside it is not used."

# An exempt reporting adviser (ERA) does not complete Item 5, so the ERA files carry no regulatory AUM, 5.D, 5.F,
# 5.F.(3) or asset composition. The data file's `adviser_type` is "era" for one; absent or anything else is a
# registered adviser.
ERA_TITLE = "Schedule D 7.B.(1) per fund"


# Schedule D §7.B.(1) Q11 gross asset value. Firms file it two ways: gross assets plus uncalled commitments (the
# default, the SEC's reading of private fund value for RAUM) or gross assets only. The data file's `gross_method`
# is one of the two method names; absent or anything else is the default. The method names, `gross_method` and
# `q11_figures` live in prior_filing.py, which compares the same figure; the HTML template repeats the names and
# the wording below, and a test keeps both in step.
Q11_LABELS = {GROSS_PLUS_UNCALLED: "Gross assets + uncalled (unfunded) commitments", GROSS_ONLY: "Gross assets only"}
Q11_TITLE = "Q11 Gross asset value"
# Under the "Q11 Gross asset value per fund" title, a column header needs only the method. The HTML guide builds
# the same dict from its Q11_LABELS, and a test keeps both in step.
Q11_COLUMN_LABELS = {**Q11_LABELS, GROSS_PLUS_UNCALLED: "Gross assets + unfunded commitments"}
# The total rows at the top of the per-fund Q11 table: one per currency, "Total" when the funds share one. A column
# with a fund that has no figure shows a dash. The last cell of a total row is the currency's code. The HTML guide
# repeats the label and a test keeps them in step.
Q11_TOTAL_LABEL = "Total"
NON_US_FUND_AMOUNT_LABEL = "Counts toward Item 5.F.(3)"
NON_US_FUND_FLAG_LABEL = "Organized outside the US (1 = yes)"


def q11_columns(method):
    """(headline method, other method): the chosen one first, the alternative beside it."""
    other = GROSS_ONLY if method == GROSS_PLUS_UNCALLED else GROSS_PLUS_UNCALLED
    return method, other


def _q11_suffixed(label, alternative, unconfirmed):
    """A Q11 label with its suffix: the alternative says so; the chosen method says so when the user did not confirm it."""
    if alternative:
        return f"{label} (alternative)"
    return label + (f" ({METHOD_NOT_CONFIRMED})" if unconfirmed else "")


def q11_header(method, alternative=False, unconfirmed=False):
    """The Q11 column or row label, for places with no section title above it."""
    return _q11_suffixed(f"{Q11_TITLE}: {Q11_LABELS[method]}", alternative, unconfirmed)


def q11_column_header(method, alternative=False, unconfirmed=False):
    """A column header of the Q11 per-fund table, whose title already says Q11 gross asset value."""
    return _q11_suffixed(Q11_COLUMN_LABELS[method], alternative, unconfirmed)


def q11_note(fund):
    """The caveat for a fund whose gross + uncalled figure is unknown but whose gross assets are known."""
    figures = q11_figures(fund)
    if figures[GROSS_PLUS_UNCALLED] is None and figures[GROSS_ONLY] is not None:
        return UNCALLED_UNKNOWN_NOTE
    return ""


def q11_currency_groups(funds):
    """[(currency code, [indices of its funds])], codes A-Z with the no-currency group last."""
    groups = {}
    for i, f in enumerate(funds):
        groups.setdefault(norm_currency(f.get("reporting_currency")), []).append(i)
    return sorted(groups.items(), key=lambda group: currency_sort_key(group[0]))


def q11_total_label(code, mixed):
    """"Total", with its currency named when the funds span several currencies or have none set."""
    return Q11_TOTAL_LABEL + currency_suffix(code, mixed or not code)


def q11_total(figures):
    """The sum of a currency's funds' figures, None (a dash) when any fund has none: an unknown figure is not a zero."""
    return None if any(v is None for v in figures) else sum(figures)


# Amounts that sum across funds, rolled up within one currency.
ROLLUP_KEYS = [
    "regulatory_aum", "total_active_fmv",
    "fair_market_value", "cash", "other_assets", "total_gross_assets", "unfunded_commitments",
    "total_borrowings_outstanding", "other_liabilities", "net_asset_value",
    "fmv_exchange_traded_equity", "fmv_private_equity",
    "fmv_pooled_investment_vehicles", "fmv_options_and_warrants",
    "fmv_digital_assets", "fmv_other_alternatives",
]


# The Firm Overview balance sheet, from gross assets down to NAV: (label, amount, note). The note names the ledger
# accounts a line sums; the guide shows the labels and no notes.
# `amount` is a rollup key, or "net_assets" / "difference" for the two computed lines.
BALANCE_SHEET_ROWS = [
    ("Fair Market Value (FMV)",          "fair_market_value",            "Accounts 1100+1101"),
    ("Cash & cash equivalents",          "cash",                         "Accounts 1000–1099"),
    ("Other assets",                     "other_assets",                 "Accounts 1102–1899"),
    ("Total Gross Assets",               "total_gross_assets",           ""),
    ("+ Unfunded commitments",           "unfunded_commitments",         ""),
    ("= Regulatory AUM",                 "regulatory_aum",               ""),
    ("− Borrowings (LOC outstanding)",   "total_borrowings_outstanding", "Accounts 2000–2099 (negated)"),
    ("− Other liabilities",              "other_liabilities",            "Accounts 2100–2999 (negated)"),
    ("= Net assets per balance sheet",   "net_assets",                   ""),
    ("Total NAV",                        "net_asset_value",              ""),
    ("Difference",                       "difference",                   ""),
]


# Between "+ Unfunded commitments" and "= Regulatory AUM" when the own-fund check took assets out of the firm figure.
HELD_THROUGH_OTHER_FUNDS_NOTE = "Positions held through another of your funds, counted there"
HELD_THROUGH_OTHER_FUNDS_ROW = ("− Held through your other funds", "raum_excluded",
                                HELD_THROUGH_OTHER_FUNDS_NOTE)


def balance_sheet_rows(rollup):
    """BALANCE_SHEET_ROWS, with the own-funds line added when the rollup has assets held through other funds."""
    rows = list(BALANCE_SHEET_ROWS)
    if rollup.get("raum_excluded"):
        at = next(i for i, row in enumerate(rows) if row[1] == "regulatory_aum")
        rows.insert(at, HELD_THROUGH_OTHER_FUNDS_ROW)
    return rows


def balance_sheet_amounts(rollup):
    """The rollup plus its two computed lines: net assets per balance sheet, and its difference from NAV."""
    net_assets = (rollup["total_gross_assets"] - rollup["total_borrowings_outstanding"]
                  - rollup["other_liabilities"])
    return {**rollup, "net_assets": net_assets, "difference": net_assets - rollup["net_asset_value"]}


def parse_iso_date(v):
    """A datetime for a yyyy-mm-dd string (a time part is ignored), else None."""
    if isinstance(v, str) and re.match(r"\d{4}-\d{2}-\d{2}", v.strip()):
        try:
            return datetime.strptime(v.strip()[:10], "%Y-%m-%d")
        except ValueError:
            return None
    return None


def currency_label(code):
    return code or NO_CURRENCY_LABEL


def currency_suffix(code, show):
    """Label appended to a figure when the firm's figures span more than one currency."""
    return f" ({currency_label(code)})" if show else ""


def sort_funds_by_amount(funds, amount_key):
    """Largest `amount_key` first within each currency (codes A-Z, no-currency last), funds with
    no amount after those, ties by name, ignoring case. Amounts in different currencies are never ranked
    against each other."""
    def key(f):
        aum = f.get(amount_key)
        return (currency_sort_key(norm_currency(f.get("reporting_currency"))),
                aum is None, -(aum or 0), (f.get("fund_name") or "").casefold())
    return sorted(funds, key=key)


def money_format(currency=None):
    """Excel number format for a whole-unit amount: the ISO code, a space, then the grouped
    amount (EUR 1,234,567; negatives in parentheses). Without a valid currency the amount is
    a plain number — never a default."""
    code = norm_currency(currency)
    positive = f'"{code} "#,##0' if code else "#,##0"
    return f"{positive};({positive})"

# Item 5.D's amount line, one per currency, beside the client count (the guide's table header says the same).
CLIENT_RAUM_LABEL = "Regulatory AUM"

def non_us_flag_formula(domicile_ref):
    """1 when the first word of the domicile answer is yes, 0 when it is no, a dash otherwise (empty included). The
    words are `saved_answers.YES_WORDS` and `NO_WORDS`; Excel compares text without regard to case. The first word is
    the text before the first comma, space or parenthesis, so the built answers "Yes", "No, Delaware" and
    "No (From Form D)" read correctly while "Not sure" and "N/A" do not."""
    t = f'SUBSTITUTE(SUBSTITUTE(TRIM({domicile_ref}),","," "),"("," ")'
    w = f'LEFT({t},FIND(" ",{t}&" ")-1)'
    def any_of(words):
        return "OR(" + ",".join(f'{w}="{x}"' for x in words) + ")"
    return f'=IF({any_of(saved_answers.YES_WORDS)},1,IF({any_of(saved_answers.NO_WORDS)},0,"—"))'


def rollup_by_currency(funds):
    """One roll-up per fund reporting currency, in a stable order (codes A-Z, no-currency last).
    Amounts are only ever added within a currency."""
    groups = {}
    for f in funds:
        groups.setdefault(norm_currency(f.get("reporting_currency")), []).append(f)
    if not groups:
        groups[None] = []
    rollups = []
    for code in sorted(groups, key=currency_sort_key):
        r = {k: sum(f.get(k) or 0 for f in groups[code]) for k in ROLLUP_KEYS}
        # The firm's own funds are counted once: a position held through another fund of the
        # firm leaves the firm figure (`raum_excluded`) and stays on the fund's own row.
        r["raum_before_exclusion"] = r["regulatory_aum"]
        r["raum_excluded"] = sum(f.get("raum_excluded") or 0 for f in groups[code])
        r["regulatory_aum"] -= r["raum_excluded"]
        # Unfunded stays missing (shown as —) until a fund in the currency has a figure; a real 0 is a figure.
        if all(f.get("unfunded_commitments") in (None, "") for f in groups[code]):
            r["unfunded_commitments"] = None
        r["currency"] = code
        r["fund_count"] = len(groups[code])
        # Funds organized outside the US, added within this currency only.
        outside = [f for f in groups[code] if f.get("organized_outside_us") is True]
        r["non_us_fund_count"] = len(outside)
        # Each fund counts under its own domicile: a fund outside the US adds its regulatory AUM after what it holds
        # through other funds of the firm left it (that part is counted in the fund that holds the asset).
        r["non_us_regulatory_aum"] = sum(counted_raum(f) for f in outside)
        rollups.append(r)
    return rollups


def domicile_summary(funds):
    """Where every fund is organized, for Item 5.F.(3) and 5.C.(2). `complete` is False when any fund has no
    organized_outside_us flag (a data file built without the domicile answer): the figures then show a dash.
    `unconfirmed` counts funds whose answer is the suggestion, not the user's."""
    flagged = [f for f in funds if isinstance(f.get("organized_outside_us"), bool)]
    complete = bool(funds) and len(flagged) == len(funds)
    non_us = sum(1 for f in flagged if f["organized_outside_us"])
    return {
        "complete": complete,
        "total": len(funds),
        "non_us": non_us,
        "unconfirmed": len(unconfirmed_domicile_funds(funds)),
        "pct": non_us / len(funds) * 100 if complete else None,
    }


def domicile_basis_note(dom):
    """The sentence under the 5.F.(3) figure when no fund's domicile is in the data file, or None."""
    return None if dom["complete"] else DOMICILE_MISSING_WARNING


def fmt_pct(v, decimals=1):
    if v is None: return "—"
    try: return f"{float(v):.{decimals}f}%"
    except: return "—"

def fmt_val(v):
    return "—" if (v is None or v == "") else str(v)

def carta(ws, row, col, value, number_format=None):
    c = ws.cell(row=row, column=col, value=value)
    c.font = CARTA_FONT
    c.border = THIN
    if number_format:
        c.number_format = number_format
    return c

def carta_number(ws, row, col, v, number_format, scale=1, digits=None):
    """A Carta-sourced cell holding a real number (so it sums and sorts in Excel), shown
    with `number_format`. A missing value is the text "—". `scale` converts the stored figure
    into the cell's unit (a percent to a fraction); `digits` rounds it (whole currency units)."""
    n = to_number(v)
    if n is None:
        value = "—"
    else:
        n = n / scale
        value = round(n, digits) if digits is not None else n
        if digits == 0: value = int(value)
    c = carta(ws, row, col, value, number_format if n is not None else None)
    c.alignment = RIGHT
    return c

def carta_money(ws, row, col, v, currency=None):
    # Cents are kept (the cell shows whole units) so a formula adding these cells gives Carta's own total.
    return carta_number(ws, row, col, v, money_format(currency), digits=2)

def carta_pct(ws, row, col, v):
    """`v` is in percent points (24.3 for 24.3%); the cell stores the fraction."""
    return carta_number(ws, row, col, v, PCT_FORMAT, scale=100, digits=6)

def carta_count(ws, row, col, v, number_format=COUNT_FORMAT):
    return carta_number(ws, row, col, v, number_format, digits=0)

# ── Live formulas ────────────────────────────────────────────────────────────

# How far a formula may differ from the figure Carta gave and still replace it: a cent on an amount (cells keep cents
# but show whole units, so a larger gap could change the figure shown), a rounding step on a percent.
AMOUNT_TOLERANCE = 0.01
PERCENT_TOLERANCE = 0.051


def calc(ws, row, col, formula, number_format=None, *, result):
    """A cell holding a formula, in the calculated style (black). Formulas are written only through here:
    polish_sheet turns any other string starting with "=" back into text. `result` is what the formula returns
    (a number, or the text it shows): every formula carries one, and `main` stores it in the saved file."""
    c = ws.cell(row=row, column=col, value=formula)
    c.font = CALC_FONT
    c.border = THIN
    c.alignment = RIGHT
    if number_format:
        c.number_format = number_format
    ws.__dict__.setdefault("live_formulas", {})[c.coordinate] = result
    return c


def live(ws, row, col, formula, expected, carta_value, number_format, percent=False):
    """A formula cell when the formula returns the figure Carta gave, else Carta's figure as a value.

    `expected` is what the formula returns for this data, worked out in Python (None when it shows a dash). A figure
    the data cannot reproduce (a partial ledger, a list that misses an investor) stays what Carta said, so building
    the workbook never changes a number. `percent` figures are in percent points and the cell holds a fraction."""
    given = to_number(carta_value)
    tolerance = PERCENT_TOLERANCE if percent else AMOUNT_TOLERANCE
    same = (expected is None and given is None) or (
        expected is not None and given is not None and abs(expected - given) <= tolerance)
    if formula is not None and same:
        shown = "—" if expected is None else round(expected / 100, 6) if percent else expected
        return calc(ws, row, col, formula, number_format, result=shown)
    if percent:
        return carta_pct(ws, row, col, carta_value)
    return carta_number(ws, row, col, carta_value, number_format, digits=0 if number_format == COUNT_FORMAT else 2)


def sum_formula(addresses):
    """The sum of cells, a dash when none holds a number (a missing figure is text, which SUM skips)."""
    args = ",".join(addresses)
    return f'=IF(COUNT({args})=0,"—",SUM({args}))'


def complete_sum_formula(addresses):
    """The sum of cells, a dash unless every one holds a number."""
    args = ",".join(addresses)
    return f'=IF(COUNT({args})<{len(addresses)},"—",SUM({args}))'


def sum_of(values):
    """What sum_formula returns for these figures (None for a dash)."""
    numbers = [to_number(v) for v in values if to_number(v) is not None]
    return sum(numbers) if numbers else None


def manual(ws, row, col, label="[Enter in IARD]"):
    c = ws.cell(row=row, column=col, value=label)
    c.fill = MANUAL_FILL
    c.font = MANUAL_FONT
    c.border = THIN
    return c

def set_widths(ws, col_widths):
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

def hdr(ws, row, values, col_widths=None):
    # Left here; polish_sheet right-aligns the header of a column whose cells hold numbers.
    for i, v in enumerate(values, 1):
        c = ws.cell(row=row, column=i, value=v)
        c.fill = HDR_FILL
        c.font = HDR_FONT
        c.border = THIN
        c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    if col_widths:
        set_widths(ws, col_widths)

def banner(ws, row, ncols, text, fill, font):
    """A merged band across `ncols` columns: every banner on every sheet is left-aligned."""
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    c = ws.cell(row=row, column=1, value=text)
    c.fill = fill
    c.font = font
    c.alignment = LEFT
    return c

def sect(ws, row, title, ncols):
    banner(ws, row, ncols, title, SECT_FILL, Font(bold=True, color="1E293B"))

def warn_banner(ws, row, text, cols=4):
    return banner(ws, row, cols, "⚠ " + text, WARN_FILL, WARN_FONT)

def info_banner(ws, row, text, cols=4):
    return banner(ws, row, cols, text, INFO_FILL, INFO_FONT)

def before_you_file(ws, row, cols):
    """The "Before you file" box at the top of a Firm Overview; returns the row below it."""
    info_banner(ws, row, f"Before you file: {BEFORE_YOU_FILE}", cols)
    return row + 2

def disclaimer_footer(ws):
    """The disclaimer under the last row of a sheet; polish_sheet wraps it like any other note."""
    ws.cell(row=ws.max_row + 2, column=1, value=CLIENT_RESPONSIBILITY).font = ITALIC

def kv(ws, row, label, value, is_carta=True, val_col=2):
    ws.cell(row=row, column=1, value=label).font = BOLD
    if is_carta:
        carta(ws, row, val_col, value)
    else:
        manual(ws, row, val_col)


# ── Sheet builders ───────────────────────────────────────────────────────────

def build_legend(wb, firm_name, reporting_date, era=False):
    ws = wb.create_sheet("Legend")
    set_widths(ws, [6, 30, 60])

    ws.cell(row=1, column=1, value=f"{firm_name} — Form ADV Part 1A Filing Reference").font = Font(bold=True, size=14)
    ws.cell(row=2, column=1, value=f"Reporting date: {reporting_date}").font = ITALIC

    ws.cell(row=4, column=1, value="Colour key").font = BOLD
    for row, fill, font, label, desc in [
        (5, None,        CARTA_FONT,  "Carta value",       "Typed-in value from Carta, shown in blue text. Change it and every black figure that depends on it follows."),
        (6, MANUAL_FILL, MANUAL_FONT, "Manual IARD entry", "Not available from Carta. Must be entered in the IARD web portal."),
        (7, None,        CALC_FONT,   "Calculated",        "A formula over the blue values, shown in black text. Do not type over it."),
    ]:
        c = ws.cell(row=row, column=2, value=label)
        if fill:
            c.fill = fill
        c.font = font
        ws.cell(row=row, column=3, value=desc)

    caveats_row = 9
    ws.cell(row=caveats_row, column=1, value="Data caveats").font = Font(bold=True, color="B45309")
    caveats = [
        "Carta does not convert currencies: firm-level amounts are subtotals per currency, never one cross-currency total.",
    ]
    for i, text in enumerate(caveats, caveats_row + 1):
        ws.cell(row=i, column=2, value=f"• {text}")


def _firm_lp_aggregates(firm_aggregates, demos):
    """Prefer SQL-computed firm_aggregates (LP records across funds). An empty block is Query 3 with
    no rows: no investors, so the counts are 0. Fall back to summing per-fund counts only if the
    block is absent (None), which double-counts any LP committed to multiple funds — flag the
    fallback so the caller can surface a warning in the sheet.
    """
    fa = firm_aggregates
    if isinstance(fa, dict):
        total = fa.get("total_lp_investors")
        return {
            "source": "firm_aggregates",
            "total_lp":   total if total is not None or fa else 0,
            "us_lp":      fa.get("us_lp_investors") or 0,
            "non_us_lp":  fa.get("non_us_lp_investors") or 0,
            "no_country": fa.get("lp_investors_no_country_on_file") or 0,
        }
    return {
        "source": "per_fund_sum",
        "total_lp":   None,
        "us_lp":      sum(d.get("us_lp_investors",              0) or 0 for d in demos.values()),
        "non_us_lp":  sum(d.get("non_us_lp_investors",          0) or 0 for d in demos.values()),
        "no_country": sum(d.get("lp_investors_no_country_on_file", 0) or 0 for d in demos.values()),
    }


def _nav_rows(lp_nav_by_currency):
    """Query 4 rows normalised to {currency, total, us, non_us, no_country, pct, pct_us}. Never summed
    across currencies. The non-US amount and share are Query 4's, over LPs with a country on file;
    a NULL share stays None and shows "—"."""
    rows = [{"currency": norm_currency(r.get("reporting_currency")),
             "total": r.get("total_lp_nav"), **{key: r.get(field) for key, field in RESIDENCY_NAV_FIELDS.items()},
             "pct": r.get("pct_non_us_lp_nav")}
            for r in lp_nav_by_currency or []]
    for r in rows:
        # Both shares are over LPs with a country on file, so they add to 100%.
        r["pct_us"] = None if r["pct"] is None else 100 - float(r["pct"])
    rows.sort(key=lambda r: currency_sort_key(r["currency"]))
    return rows




def _non_us_cells(fund_cells, indices):
    """The Per-Fund Detail cells of these funds, or [] unless every one has its 5.F.(3) amount and flag."""
    cells = [fund_cells[i] for i in indices] if fund_cells else []
    return cells if cells and all("non_us_amount" in c and "non_us_flag" in c for c in cells) else []


def fund_ref(fund_cells, index, key):
    """The address on Per-Fund Detail of one fund's figure, for a formula on another sheet."""
    return sheet_ref(PER_FUND_SHEET, fund_cells[index][key])


def build_firm_overview(wb, rollups, funds, demos, firm_aggregates, lp_nav_by_currency, method=GROSS_PLUS_UNCALLED,
                        own_funds_checked=False, own_funds_sheet=False, unconfirmed=False, fund_cells=None,
                        live_list=None, data=None):
    ws = wb.create_sheet("Firm Overview")
    set_widths(ws, [42, 22, 22, 44, 22, 22, 22])
    ranges, tally, usable = live_list or (None, None, set())

    fund_count = len(funds)
    mixed = len(rollups) > 1
    row = before_you_file(ws, 1, 7)

    no_nav = no_nav_note(funds)
    if no_nav:
        info_banner(ws, row, no_nav)
        row += 2

    lp_agg = _firm_lp_aggregates(firm_aggregates, demos)
    if lp_agg["source"] == "per_fund_sum":
        warn_banner(ws, row,
            "Firm-level LP counts may be inflated — firm_aggregates block missing from data file. "
            "Counts are summed across funds, so LPs committed to multiple funds are double-counted.")
        row += 2

    if mixed:
        warn_banner(ws, row, MIXED_CURRENCY_NOTE)
        row += 2


    # Item 5.F — one block per currency; a single block when all funds share one. Its amounts read the balance sheet
    # below, so they are filled in once that block has its rows.
    regulatory_aum_cells = []
    total_raum_rows = {}  # currency -> row of its "Total regulatory AUM" cell, which Item 5.D reads
    for r in rollups:
        cur = r["currency"]
        title = "Item 5.F — Regulatory AUM"
        title += currency_suffix(cur, mixed)
        sect(ws, row, title, 4); row += 1
        hdr(ws, row, ["Item", "Amount", "# Accounts", "Notes"]); row += 1
        disc_row, nd_row, total_row = row, row + 1, row + 2
        typed_amount, typed_accounts = saved_answers.non_discretionary_typed(data or {}, cur)
        used_amount = saved_answers.usable_non_discretionary(typed_amount, r["regulatory_aum"])
        used_accounts = saved_answers.usable_non_discretionary(typed_accounts, r["fund_count"])
        # The discretionary row is the total less the non-discretionary box, which counts only between 0 and the total.
        ws.cell(row=disc_row, column=1, value="Discretionary regulatory AUM").font = BOLD
        within = {c: f"AND({c}{nd_row}>=0,{c}{nd_row}<={c}{total_row})" for c in "BC"}
        for col, total, used, fmt in ((2, r["regulatory_aum"], used_amount, money_format(cur)),
                                      (3, r["fund_count"], used_accounts, COUNT_FORMAT)):
            letter = "BC"[col - 2]
            live(ws, disc_row, col, f"={letter}{total_row}-IF({within[letter]},{letter}{nd_row},0)", total - used, total - used, fmt)
        ws.cell(row=nd_row, column=1, value=NON_DISCRETIONARY_LABEL).font = BOLD
        carta_money(ws, nd_row, 2, typed_amount, cur); carta_count(ws, nd_row, 3, typed_accounts)
        saved_marks = [(col, saved_answers.FIRM_EDITS_ID, saved_answers.non_discretionary_key(name, cur))
                       for col, name in ((2, saved_answers.NON_DISCRETIONARY_AMOUNT), (3, saved_answers.NON_DISCRETIONARY_ACCOUNTS))
                       if (saved_answers.FIRM_EDITS_ID, saved_answers.non_discretionary_key(name, cur)) in saved_answers.marks(data or {})]
        for col, _, _ in saved_marks:
            ws.cell(row=nd_row, column=col).fill = SAVED_FILL
        earlier = f'&"; {saved_answers.earlier_label(data)}"' if saved_marks else ""
        # What the formula below returns: the over-the-total note appears when a box is outside 0..total (the same bounds
        # as `within`, so a negative total warns here too).
        out_of_range = not all(saved_answers.non_discretionary_in_range(typed, total) for typed, total in
                               ((typed_amount, r["regulatory_aum"]), (typed_accounts, r["fund_count"])))
        shown = f"{VERIFY_LABEL}. {NON_DISCRETIONARY_OVER_NOTE}" if out_of_range else VERIFY_LABEL
        if saved_marks:
            shown += f"; {saved_answers.earlier_label(data)}"
        note = calc(ws, nd_row, 4, f'=IF(NOT(AND({within["B"]},{within["C"]})),'
                                   f'"{VERIFY_LABEL}. {NON_DISCRETIONARY_OVER_NOTE}","{VERIFY_LABEL}"){earlier}', result=shown)
        note.alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(row=total_row, column=1, value="Total regulatory AUM").font = BOLD
        carta_money(ws, total_row, 2, r["regulatory_aum"], cur); carta_count(ws, total_row, 3, r["fund_count"])
        row = total_row + 1
        regulatory_aum_cells.append((cur, r, total_row, False))
        total_raum_rows[cur] = total_row  # the "Total regulatory AUM" row Item 5.D reads
        if r["raum_excluded"]:
            ws.cell(row=row, column=1, value="Before leaving out your own funds").font = ITALIC
            carta_money(ws, row, 2, r["raum_before_exclusion"], cur)
            regulatory_aum_cells.append((cur, r, row, True))
            ws.cell(row=row, column=4, value=f"{currency_label(cur)} {r['raum_excluded']:,.0f} is held through other funds "
                    f"of yours{f'; see the {OWN_FUNDS_SHEET} sheet' if own_funds_sheet else ''}.").font = ITALIC
            row += 1
        row += 1

    row = build_q11_table(ws, row, funds, method, unconfirmed, fund_cells)

    # Item 5.D
    sect(ws, row, "Item 5.D — Client Types", 4); row += 1
    kv(ws, row, "Client type",         "Pooled Investment Vehicles");  row += 1
    ws.cell(row=row, column=1, value="Number of clients").font = BOLD
    carta_count(ws, row, 2, fund_count, FUND_COUNT_FORMAT); row += 1
    # Every fund is one pooled investment vehicle here, so the type's regulatory AUM is Item 5.F's total, one row per currency.
    for r in rollups:
        cur = r["currency"]
        ws.cell(row=row, column=1, value=CLIENT_RAUM_LABEL + currency_suffix(cur, mixed)).font = BOLD
        live(ws, row, 2, f"=B{total_raum_rows[cur]}", r["regulatory_aum"], r["regulatory_aum"], money_format(cur))
        row += 1
    if lp_agg.get("total_lp") is not None:
        ws.cell(row=row, column=1, value=f"Total {LP_RECORDS_LABEL}").font = BOLD
        live(ws, row, 2, f'=SUM({ranges.col("counts_once")})' if ranges else None,
             sum(tally.firm_count.values()) if ranges else None, lp_agg["total_lp"], COUNT_FORMAT)
        ws.cell(row=row, column=4, value=LP_RECORDS_NOTE).font = ITALIC; row += 1

    row += 1
    # Item 5.F.(3), starting from the funds organized outside the US (what most filers report).
    dom = domicile_summary(funds)
    sect(ws, row, NON_US_RAUM_TITLE, 4); row += 1
    basis = domicile_basis_note(dom)
    if basis:
        warn_banner(ws, row, basis); row += 1
    hdr(ws, row, ["Item", "Amount", "# Funds", "Notes"]); row += 1
    for r in rollups:
        cur = r["currency"]
        suffix = currency_suffix(cur, mixed)
        for line in FIRM_TOTALS_ORDER:
            if line == "non_us":
                ws.cell(row=row, column=1, value=NON_US_RAUM_LABEL + suffix).font = BOLD
                if dom["complete"]:
                    members = [i for i, f in enumerate(funds) if norm_currency(f.get("reporting_currency")) == cur]
                    cells = _non_us_cells(fund_cells, members)
                    if cells:
                        # The funds' own cells decide: changing a fund's domicile or its figures on Per-Fund Detail moves both.
                        # A dash when any fund's answer is neither yes nor no (a sum would skip it).
                        flags = [sheet_ref(PER_FUND_SHEET, c["non_us_flag"]) for c in cells]
                        amounts = [sheet_ref(PER_FUND_SHEET, c["non_us_amount"]) for c in cells]
                        live(ws, row, 2, f'=IF(COUNT({",".join(flags)})<{len(flags)},"—",SUM({",".join(amounts)}))',
                             r["non_us_regulatory_aum"], r["non_us_regulatory_aum"], money_format(cur))
                        live(ws, row, 3, f'=IF(COUNT({",".join(flags)})<{len(flags)},"—",SUM({",".join(flags)}))',
                             r["non_us_fund_count"], r["non_us_fund_count"], COUNT_FORMAT)
                    else:
                        carta_money(ws, row, 2, r["non_us_regulatory_aum"], cur); carta_count(ws, row, 3, r["non_us_fund_count"])
                    if dom["unconfirmed"]:
                        ws.cell(row=row, column=4, value=SUGGESTION_LABEL).font = ITALIC
                else:
                    carta_count(ws, row, 2, None); carta_count(ws, row, 3, None)
                row += 1
            else:
                ws.cell(row=row, column=1, value=all_funds_raum_label(cur) + (suffix if not cur else "")).font = BOLD
                carta_money(ws, row, 2, r["regulatory_aum"], cur); carta_count(ws, row, 3, r["fund_count"])
                regulatory_aum_cells.append((cur, r, row, False))
                row += 1
    if not own_funds_checked:
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
        ws.cell(row=row, column=1, value=DOUBLE_COUNT_NOTE).font = ITALIC
    row += 2

    sect(ws, row, ITEM_5C2_TITLE, 4); row += 1
    ws.cell(row=row, column=1, value=FUNDS_OUTSIDE_US_LABEL).font = BOLD
    cells = _non_us_cells(fund_cells, range(len(funds))) if dom["complete"] else []
    if cells:
        flags = ",".join(sheet_ref(PER_FUND_SHEET, c["non_us_flag"]) for c in cells)
        live(ws, row, 2, f'=IF(COUNT({flags})<{len(cells)},"—",SUM({flags}))', dom["non_us"], dom["non_us"], COUNT_FORMAT)
        live(ws, row, 3, f'=IF(ISNUMBER(B{row}),B{row}/{len(cells)},"—")', dom["pct"], dom["pct"], PCT_FORMAT, percent=True)
    else:
        carta_count(ws, row, 2, dom["non_us"] if dom["complete"] else None)
        carta_pct(ws, row, 3, dom["pct"])
    ws.cell(row=row, column=4, value=f"out of {dom['total']} funds ({EACH_FUND_IS_ONE_CLIENT})").font = ITALIC
    row += 2

    # The investor look-through, beside it.
    sect(ws, row, LOOK_THROUGH_TITLE, 4); row += 1
    hdr(ws, row, ["", "LP records", "% of LP records", "Approx. % of LP NAV"]); row += 1

    us_lp      = lp_agg["us_lp"]
    non_us_lp  = lp_agg["non_us_lp"]
    no_country = lp_agg["no_country"]
    known      = us_lp + non_us_lp

    nav_rows = _nav_rows(lp_nav_by_currency)
    single_nav = bool(nav_rows) and len(nav_rows) == 1
    # The share-of-NAV column reads the LP NAV table below, so its cells are filled in once that table has its rows.
    nav_share_cells = []

    count_rows = {}
    for key, count, field in [("us", us_lp, "us_lp"), ("non_us", non_us_lp, "non_us_lp"),
                              ("no_country", no_country, "no_country")]:
        count_rows[key] = row
        ws.cell(row=row, column=1, value=RESIDENCY_LABELS[key]).font = BOLD
        live(ws, row, 2, (f'=COUNTIFS({ranges.col("counts_once")},1,{ranges.col("residency")},'
                          f'{quote(RESIDENCY_LABELS[key])})') if ranges else None,
             tally.firm_count[key] if ranges else None, count, COUNT_FORMAT)
        row += 1
    both = f'SUM(B{count_rows["us"]}:B{count_rows["non_us"]})'
    for key, part, other in [("us", us_lp, non_us_lp), ("non_us", non_us_lp, us_lp)]:
        live(ws, count_rows[key], 3, f'=IF({both}=0,"—",B{count_rows[key]}/{both})', Tally.share(part, other),
             part / known * 100 if known else None, PCT_FORMAT, percent=True)
        nav_share_cells.append((count_rows[key], "pct_us" if key == "us" else "pct"))
    carta_pct(ws, count_rows["no_country"], 3, None)
    carta_pct(ws, count_rows["no_country"], 4, None)

    row += 1
    sect(ws, row, "Item 5.F.(3) — Investor look-through: LP NAV by currency", 7); row += 1
    hdr(ws, row, ["Currency", "Total LP NAV", "US LP NAV", "Non-US LP NAV",
                  NO_COUNTRY_LABEL, "% of LP NAV (non-US)", "% of LP NAV (US)"]); row += 1
    nav_table_rows = {}
    if nav_rows:
        for n in nav_rows:
            nav_table_rows[n["currency"]] = row
            ws.cell(row=row, column=1, value=currency_label(n["currency"])).font = BOLD
            fmt = money_format(n["currency"])
            by_group = {}
            for col, key, residency in [(3, "us", "us"), (4, "non_us", "non_us"), (5, "no_country", "no_country")]:
                by_group[key] = tally.currency_nav[n["currency"]][residency] if ranges else None
                live(ws, row, col, currency_nav_formula(ranges, quote(currency_label(n["currency"])), residency) if ranges else None,
                     by_group[key], n[key], fmt)
            live(ws, row, 2, sum_formula([f"C{row}", f"D{row}", f"E{row}"]) if ranges else None,
                 sum_of(by_group.values()) if ranges else None, n["total"], fmt)
            known_nav = f'SUM(C{row}:D{row})'
            live(ws, row, 6, f'=IF({known_nav}=0,"—",D{row}/{known_nav})', Tally.share(to_number(n["non_us"]) or 0, to_number(n["us"]) or 0),
                 n["pct"], PCT_FORMAT, percent=True)
            live(ws, row, 7, f'=IF({known_nav}=0,"—",C{row}/{known_nav})', Tally.share(to_number(n["us"]) or 0, to_number(n["non_us"]) or 0),
                 n["pct_us"], PCT_FORMAT, percent=True)
            row += 1
    else:
        ws.cell(row=row, column=1, value="All funds").font = BOLD
        for col in range(2, 8):
            carta_count(ws, row, col, None)
        row += 1
        # An empty list is Query 4 with no rows; only an absent block is missing.
        if isinstance(lp_nav_by_currency, list):
            warn_banner(ws, row, "No LP NAV — no investor has NAV at the reporting date.")
        else:
            warn_banner(ws, row,
                "LP NAV is not shown — lp_nav_by_currency block missing from data file. "
                "Run Query 4 to populate it; NAV is never summed across currencies.")
        row += 1

    # The share-of-NAV column: one currency with nothing to label is a percentage, one labelled currency is a note,
    # several currencies point to the table above.
    for count_row, key in nav_share_cells:
        if single_nav:
            only = nav_rows[0]
            source = f'{"G" if key == "pct_us" else "F"}{nav_table_rows[only["currency"]]}'
            if mixed:
                suffix = currency_suffix(only["currency"], mixed)
                share = to_number(only[key])
                calc(ws, count_row, 4, f'=IF(ISNUMBER({source}),TEXT({source},"0.0%"),"—")&{quote(suffix)}',
                     result=("—" if share is None else f"{share:.1f}%") + suffix)
            else:
                live(ws, count_row, 4, f"={source}", only[key], only[key], PCT_FORMAT, percent=True)
        elif nav_rows:
            carta(ws, count_row, 4, "See per-currency NAV below").alignment = RIGHT
        else:
            carta_pct(ws, count_row, 4, None)

    row += 2

    # Balance sheet: one block per currency, from gross assets down to NAV. The figures every fund reports are
    # the sum of that fund's cells on Per-Fund Detail; the rest are formulas over the cells of this block.
    balance_cells = {}
    for r in rollups:
        cur = r["currency"]
        amounts = balance_sheet_amounts(r)
        fmt = money_format(cur)
        members = [i for i, f in enumerate(funds) if norm_currency(f.get("reporting_currency")) == cur]
        sect(ws, row, "Balance Sheet Components" + currency_suffix(cur, mixed), 4); row += 1
        hdr(ws, row, ["Component", "Amount", "", "Notes"]); row += 1
        lines = balance_sheet_rows(r)
        at = {key: f"B{row + i}" for i, (_, key, _) in enumerate(lines)}
        balance_cells[cur] = at

        def funds_cells(key):
            return [fund_ref(fund_cells, i, key) for i in members if key in fund_cells[i]] if fund_cells else []

        for label, key, note in lines:
            ws.cell(row=row, column=1, value=label).font = BOLD
            figure = amounts[key]
            if key in ("fair_market_value", "cash", "other_assets", "unfunded_commitments", "total_borrowings_outstanding",
                       "net_asset_value", "raum_excluded") and funds_cells(key):
                live(ws, row, 2, sum_formula(funds_cells(key)), sum_of([funds[i].get(key) for i in members]), figure, fmt)
            elif key == "total_gross_assets":
                parts = [at[k] for k in FUND_SUMS[key]]
                live(ws, row, 2, sum_formula(parts), sum_of([r[k] for k in FUND_SUMS[key]]), figure, fmt)
            elif key == "regulatory_aum":
                held = f"-{at['raum_excluded']}" if "raum_excluded" in at else ""
                live(ws, row, 2, f"=SUM({at['total_gross_assets']},{at['unfunded_commitments']}){held}",
                     (sum_of([r["total_gross_assets"], r["unfunded_commitments"]]) or 0) - (r["raum_excluded"] or 0),
                     figure, fmt)
            elif key == "net_assets":
                live(ws, row, 2, f"=SUM({at['total_gross_assets']})-SUM({at['total_borrowings_outstanding']})"
                                 f"-SUM({at['other_liabilities']})", figure, figure, fmt)
            elif key == "difference":
                live(ws, row, 2, f"=SUM({at['net_assets']})-SUM({at['net_asset_value']})", figure, figure, fmt)
            else:
                carta_money(ws, row, 2, figure, cur)
            if note:
                ws.cell(row=row, column=4, value=note).font = ITALIC
            row += 1
        row += 1

    # Item 5.F amounts: the balance sheet's regulatory AUM, and what it was before the own funds left it.
    for cur, r, at_row, before in regulatory_aum_cells:
        raum = balance_cells[cur]["regulatory_aum"]
        if before:
            live(ws, at_row, 2, f"={raum}+{balance_cells[cur]['raum_excluded']}", r["raum_before_exclusion"],
                 r["raum_before_exclusion"], money_format(cur))
        else:
            live(ws, at_row, 2, f"={raum}", r["regulatory_aum"], r["regulatory_aum"], money_format(cur))


def q14_for(data, fund):
    """The Q14 answer schedule_d_answers.py wrote for the fund (display, note, value), or an empty dict."""
    block = (data or {}).get("schedule_d_answers") or {}
    return (block.get("q14_by_fund") or {}).get(fund.get("fund_uuid")) or {}


def build_era_firm_overview(wb, rollups, funds, demos, method=GROSS_PLUS_UNCALLED, data=None, fund_cells=None):
    """Firm Overview for an exempt reporting adviser: no Item 5 content, one Schedule D 7.B.(1) row per fund."""
    ws = wb.create_sheet("Firm Overview")
    set_widths(ws, [42, 26, 26, 22, 26, 22])
    row = before_you_file(ws, 1, 6)
    sect(ws, row, ERA_TITLE, 6); row += 2

    no_nav = no_nav_note(funds, era=True)
    if no_nav:
        info_banner(ws, row, no_nav, 6)
        row += 2
    if len(rollups) > 1:
        warn_banner(ws, row, MIXED_CURRENCY_NOTE, 6)
        row += 2

    headline, other = q11_columns(method)
    sect(ws, row, "Schedule D §7.B.(1) — per private fund", 6); row += 1
    hdr(ws, row, ["Fund", q11_header(headline, unconfirmed=method_not_confirmed(data)), q11_header(other, True), "Q13 Beneficial owners",
                  "Q14 % owned by the adviser and related persons", "Q16 % non-US (LP NAV)"]); row += 1
    for i, f in enumerate(funds):
        d = demos.get(f.get("fund_uuid"), {}) if f.get("fund_uuid") else {}
        cur = norm_currency(f.get("reporting_currency"))
        figures = q11_figures(f)
        ws.cell(row=row, column=1, value=f.get("fund_name", "—")).font = BOLD
        q11_cell(ws, row, 2, fund_cells, i, headline, figures[headline], cur)
        q11_cell(ws, row, 3, fund_cells, i, other, figures[other], cur)
        owners = f.get("total_beneficial_owners")
        live(ws, row, 4, "=" + fund_ref(fund_cells, i, "total_beneficial_owners") if fund_cells else None,
             to_number(owners), owners, COUNT_FORMAT)
        # Q14 and Q16 are numbers shown as percentages, linked to the Per-Fund Detail cells that hold them.
        for col, key, figure in ((5, "q14", q14_for(data, f).get("value")), (6, "q16", d.get("pct_non_us_lp_nav"))):
            live(ws, row, col, "=" + fund_ref(fund_cells, i, key) if fund_cells and key in fund_cells[i] else None,
                 to_number(figure), figure, PCT_FORMAT, percent=True)
        row += 1
    row += 1
    unknown = sum(1 for f in funds if q11_note(f))
    if unknown:
        ws.cell(row=row, column=1, value="⚠ " + UNCALLED_UNKNOWN_NOTE + f" ({unknown} of {len(funds)} funds)").font = ITALIC
        row += 1
    for f in funds:
        warning = q14_for(data, f).get("note")
        if warning:
            ws.cell(row=row, column=1, value=f"⚠ {f.get('fund_name', '—')}: Q14. {warning}").font = ITALIC
            row += 1
    write_private_fund_assets(ws, row + 2, data or {}, 6)


# The card key of a Per-Fund Detail field that is written under another name, from the card table.
CARD_KEY_OF_FIELD = {field: c.key for c in saved_answers.CARD for target, field in c.writes
                     if target == "f" and field != c.key}
NOTES_COL = 5
NOTES_HEADER = saved_answers.NOTES_HEADER


def mark_saved(ws, row, col, data, fund, key):
    """Mark the cell as an answer saved in an earlier run, with Carta's value in the notes column; nothing when the saved
    answers did not change this key of this fund."""
    key = CARD_KEY_OF_FIELD.get(key, key)
    marks = saved_answers.marks(data)
    if (fund.get("fund_uuid"), key) not in marks or key not in saved_answers.CARD_BY_KEY:
        return
    carta_value = marks[(fund["fund_uuid"], key)]
    shown = saved_answers.show_value(saved_answers.CARD_BY_KEY[key].kind, carta_value, norm_currency(fund.get("reporting_currency")))
    ws.cell(row=row, column=col).fill = SAVED_FILL
    note = ws.cell(row=row, column=NOTES_COL)
    text = f"{saved_answers.earlier_label(data)}; Carta: {shown}"
    note.value = f"{note.value}; {text}" if note.value else text
    note.font = ITALIC


def write_answers(ws, row, data, fund, refs=None):
    """One fund's Schedule D 7.B.(1) Q2, Q3, Q6, Q8, Q10 (when the filing's type differs), Q14, Q15, Q23 and Q26 rows, as schedule_d_answers.py wrote them.
    Returns the next free row; nothing is written when the data file has none for the fund. When Q14 is written as a
    number, its cell goes into `refs["q14"]` for the Firm Overview to link to."""
    block = data.get("schedule_d_answers") or {}
    rows = (block.get("by_fund") or {}).get(fund.get("fund_uuid"))
    if not rows:
        return row
    if (fund.get("fund_uuid"), "organized_outside_us") in saved_answers.marks(data):
        # The user's saved yes or no differs from the record's, so Q2 starts empty, as in the guide.
        rows = [saved_answers.flipped_q2(fund) if r["id"] == saved_answers.Q2_ROW else r for r in rows]
    sect(ws, row, block.get("title", ""), NOTES_COL); row += 1
    hdr(ws, row, ["Question", answers_carta_label, "Status", "Source", "Notes"]); row += 1
    uuid = fund.get("fund_uuid")
    saved = saved_answers.overrides_of(data, uuid)
    reviewed = saved_answers.reviewed_rows(data)
    for r in rows:
        ws.cell(row=row, column=1, value=required_fields.tagged(f"{r['q']} {r['label']}", r["required"])).font = BOLD
        if r["id"] in saved:
            # The user's saved answer stands in the answer cell; Carta's value is in the notes.
            carta(ws, row, 2, saved[r["id"]]).fill = SAVED_FILL
            ws.cell(row=row, column=3, value=saved_answers.earlier_label(data))
            ws.cell(row=row, column=4, value=saved_answers.earlier_label(data))
            carta_text = saved_answers.marks(data)[(uuid, r["id"])]
            ws.cell(row=row, column=5, value=f"Carta: {carta_text.strip() or '—'}").font = ITALIC
            row += 1
            continue
        if r["status_kind"] == "manual":
            manual(ws, row, 2, r["display"])
        elif r.get("percent") is not None:
            carta_pct(ws, row, 2, r["percent"])
            if refs is not None and r["id"] == Q14_ROW:
                refs["q14"] = f"$B${row}"
        else:
            carta(ws, row, 2, r["display"])
        ws.cell(row=row, column=3, value=answers_reviewed_label if (uuid, r["id"]) in reviewed else r["status"])
        ws.cell(row=row, column=4, value=r["source_label"])
        ws.cell(row=row, column=5, value=r["note"]).font = ITALIC
        row += 1
    return row


def write_private_fund_assets(ws, row, data, ncols):
    """Schedule D Section 2.B private fund assets for an ERA: one total per currency. Returns the next free row."""
    b = (data.get("schedule_d_answers") or {}).get("private_fund_assets")
    if not b or not b.get("rows"):
        return row
    sect(ws, row, b["title"], ncols); row += 1
    for text in (b["note"], b["feeders_note"], b.get("convert_note")):
        if text:
            ws.cell(row=row, column=1, value="⚠ " + text).font = ITALIC; row += 1
    hdr(ws, row, ["Private fund assets", "Funds", "Status", "Source"][:ncols]); row += 1
    for r in b["rows"]:
        carta(ws, row, 1, r["display"])
        ws.cell(row=row, column=2, value=r["fund_count"])
        ws.cell(row=row, column=3, value=b["status"])
        ws.cell(row=row, column=4, value=b["source_label"])
        for extra in (r.get("flag"), r.get("limit_line")):
            if extra:
                row += 1
                ws.cell(row=row, column=1, value=("⚠ " if extra == r.get("flag") else "") + extra).font = ITALIC
        row += 1
    return row + 1


def q11_cell(ws, row, col, fund_cells, index, method, figure, currency):
    """A fund's Q11 figure: the Per-Fund Detail cell that holds it, or the figure itself without that sheet's cells."""
    formula = "=" + fund_ref(fund_cells, index, "q11_" + method) if fund_cells else None
    return live(ws, row, col, formula, figure, figure, money_format(currency))


def centre_q11_row(ws, row):
    """The Q11 table's amounts and currency cells sit in the middle of their columns, under a header that does too; the
    fund name stays at the left."""
    for col in (2, 3, 4):
        c = ws.cell(row=row, column=col)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def build_q11_table(wb_sheet, row, funds, method, unconfirmed=False, fund_cells=None):
    """Registered adviser: the Q11 gross asset value of each fund, headline method first, the other beside it.
    Each amount is in its own fund's currency; the total rows under the header add one currency's funds each."""
    ws = wb_sheet
    headline, other = q11_columns(method)
    sect(ws, row, "Schedule D §7.B.(1) — " + Q11_TITLE + " per fund", 4); row += 1
    hdr(ws, row, ["Fund", q11_column_header(headline, unconfirmed=unconfirmed), q11_column_header(other, True), "Notes"])
    centre_q11_row(ws, row); row += 1
    groups = q11_currency_groups(funds)
    first_fund_row = row + len(groups)
    for code, members in groups:
        ws.cell(row=row, column=1, value=q11_total_label(code, len(groups) > 1)).font = BOLD
        for col, q11_method in ((2, headline), (3, other)):
            figures = [q11_figures(funds[i])[q11_method] for i in members]
            total = q11_total(figures)
            cells = [f"{get_column_letter(col)}{first_fund_row + i}" for i in members]
            live(ws, row, col, complete_sum_formula(cells), total, total, money_format(code)).font = CALC_BOLD
        ws.cell(row=row, column=4, value=currency_label(code)).font = ITALIC
        centre_q11_row(ws, row)
        row += 1
    for i, f in enumerate(funds):
        cur = norm_currency(f.get("reporting_currency"))
        figures = q11_figures(f)
        ws.cell(row=row, column=1, value=f.get("fund_name", "—")).font = BOLD
        q11_cell(ws, row, 2, fund_cells, i, headline, figures[headline], cur)
        q11_cell(ws, row, 3, fund_cells, i, other, figures[other], cur)
        ws.cell(row=row, column=4, value=" ".join(x for x in (currency_label(cur), q11_note(f)) if x)).font = ITALIC
        centre_q11_row(ws, row)
        row += 1
    return row + 1


def domicile_cell(f):
    """Yes or No for a fund's domicile, then the state or country a record gave. The user's own answer stands alone, a
    record is named by its source, and a suggestion is marked as one; a dash when none was given."""
    flag = f.get("organized_outside_us")
    if not isinstance(flag, bool):
        return "—"
    answer = "Yes" if flag else "No"
    value = str(f.get("domicile_value") or "").strip()
    if value:
        answer += ", " + value
    source = f.get("domicile_source")
    if source == DOMICILE_USER:
        return answer
    if domicile_confirmed(source):
        return "%s (%s)" % (answer, f.get("domicile_label"))
    return answer + DOMICILE_SUGGESTED_MARK


PER_FUND_SHEET = "Per-Fund Detail"


# Per fund, the balance-sheet lines that are the sum of other lines of the same fund.
FUND_SUMS = {
    "total_gross_assets": ("fair_market_value", "cash", "other_assets"),
    "regulatory_aum": ("total_gross_assets", "unfunded_commitments"),
    "net_asset_value": ("lp_nav", "gp_nav"),
}


def _counted_criterion(ranges):
    """Every COUNTIFS / SUMIFS over the Investor List skips the rows whose Counted cell says No."""
    return f'{ranges.col("counted")},{quote("<>" + COUNTED_NO)}'


def _list_criteria(ranges, key, own_funds, extra):
    parts = [f'{ranges.col("fund")},"="&{key}', _counted_criterion(ranges)]
    if not own_funds:
        parts.append(f'{ranges.col("own")},{quote("<>" + OWN_FUND_YES)}')
    parts += [f"{ranges.col(column)},{criterion}" for column, criterion in extra]
    return ",".join(parts)


def residency_criterion(residency):
    return ("residency", quote(RESIDENCY_LABELS[residency]))


def count_formula(ranges, key, *extra):
    """The Investor List records of the fund named by the quoted `key` that are not own funds and meet the
    (column, criterion) pairs."""
    return f"=COUNTIFS({_list_criteria(ranges, key, False, extra)})"


def _own_fund_q16_term(ranges, residency_criterion_, fund_key=None, currency=None):
    """The NAV of own-fund records placed in this residency group by the Q16 column (own_funds.Q16_RULE), as `+SUMIFS(...)`."""
    parts = [f'{ranges.col("own")},{quote(OWN_FUND_YES)}', f'{ranges.col("q16")},{residency_criterion_}', _counted_criterion(ranges)]
    if fund_key is not None:
        parts.insert(0, f'{ranges.col("fund")},"="&{fund_key}')
    if currency is not None:
        parts.insert(0, f'{ranges.col("currency")},"="&{currency}')
    return f'+SUMIFS({ranges.col("nav")},{",".join(parts)})'


def nav_formula(ranges, key, *extra, own_funds=False):
    """The LP NAV of the same records; `own_funds` adds the own-fund records back (a fund's LP NAV counts every LP). A
    residency group also adds the own-fund records the Q16 column places in it."""
    out = f'=SUMIFS({ranges.col("nav")},{_list_criteria(ranges, key, own_funds, extra)})'
    for column, criterion in extra:
        if column == "residency" and not own_funds:
            out += _own_fund_q16_term(ranges, criterion, fund_key=key)
    return out


def currency_nav_formula(ranges, currency, residency):
    """The LP NAV of the records in `currency` (a quoted code: the firm's funds in that currency), not own funds."""
    label = quote(RESIDENCY_LABELS[residency])
    return (f'=SUMIFS({ranges.col("nav")},{ranges.col("currency")},"="&{currency},'
            f'{ranges.col("own")},{quote("<>" + OWN_FUND_YES)},{ranges.col("residency")},{label},{_counted_criterion(ranges)})'
            + _own_fund_q16_term(ranges, label, currency=currency))


def q11_formula(method, gross, unfunded):
    """A fund's Q11 figure from its gross assets and unfunded commitments cells."""
    if method == GROSS_ONLY:
        return f"={gross}"
    return f'=IF(AND(ISNUMBER({gross}),ISNUMBER({unfunded})),{gross}+{unfunded},"—")'


def build_per_fund_detail(wb, funds, demos=None, era=False, method=GROSS_PLUS_UNCALLED, data=None, live_list=None):
    """The per-fund sheet. Returns, per fund (by position), the addresses of its figures on the sheet, which the
    Firm Overview adds up. `live_list` is (ListRanges, Tally, usable fund names) when the workbook has an Investor List."""
    ws = wb.create_sheet(PER_FUND_SHEET)
    set_widths(ws, [42, 22, 22, 22, 50])
    ranges, tally, usable = live_list or (None, None, set())

    row = 1
    saved = (data or {}).get("saved_answers")
    if isinstance(saved, dict):
        warn_banner(ws, row, f"{saved_answers.BANNER_TEMPLATE.format(file=saved['file_name'], summary=saved['summary'])} "
                             f"{saved_answers.EXCEL_MARK_NOTE}", 5)
        row += 2
    cells = []
    for fund_index, f in enumerate(funds):
        cur = norm_currency(f.get("reporting_currency"))
        refs = {}
        cells.append(refs)
        listed = f.get("fund_name") in usable
        # The Investor List rows are found by the name Carta wrote, as a literal: the legal name on this sheet is the
        # filer's to correct, and correcting it must not lose the fund's investors.
        fund_key = quote(f.get("fund_name"))
        # Fund banner
        banner(ws, row, 5, f"▸ {f.get('fund_name', '—')}", FUND_FILL, Font(bold=True, color="FFFFFF", size=12)); row += 1

        # Identification
        sect(ws, row, "Identification (Schedule D §7.B.(1))", 5); row += 1
        # (label, value, filled from Carta, the card key of the value or None)
        for label, val, is_carta, card_key in [
            (FIELD_LEGAL_NAME,                                    f.get("fund_name"),                  True,  None),
            (FIELD_FUND_ID,                                      None,                                 False, None),
            ("Fund type classification",                         f.get("fund_type_classification"),    True,  "fund_type_classification"),
            ("Investment strategy code (Carta)",                 f.get("investment_strategy_code"),    True,  "investment_strategy_code"),
            ("Legal structure",                                  f.get("legal_structure"),              True,  "legal_structure"),
            ("Reporting currency",                               currency_label(cur),                  True,  "reporting_currency"),
            *([] if era else [(DOMICILE_FIELD_LABEL,            domicile_cell(f),                     True,  "organized_outside_us")]),
            ("Formation date",                                   parse_iso_date(f.get("formation_date")) or fmt_val(f.get("formation_date")), True, "formation_date"),
            (FIELD_FISCAL_YEAR_END,                               None,                                 False, None),
            (FIELD_OPEN_TO_NEW,                                   None,                                 False, None),
            (FIELD_EXEMPTION,                                    None,                                 False, None),
            (FIELD_FORM_D,                                       None,                                 False, None),
            (FIELD_MIN_INVESTMENT,                                None,                                 False, None),
            (FIELD_OTHER_ADVISERS,                                None,                                 False, None),
        ]:
            is_date = isinstance(val, datetime)
            kv(ws, row, label, val if is_date else fmt_val(val), is_carta=is_carta)
            if is_date:
                value_cell = ws.cell(row=row, column=2)
                value_cell.number_format = DATE_FORMAT
                value_cell.alignment = Alignment(horizontal="left")
            if card_key:
                mark_saved(ws, row, 2, data or {}, f, card_key)
            if card_key == "organized_outside_us":
                refs["domicile"] = f"$B${row}"
            row += 1

        # Balance sheet
        sect(ws, row, "Balance Sheet" if era else "Balance Sheet & Regulatory AUM", 5); row += 1
        hdr(ws, row, ["Field", "Amount", "", "", NOTES_HEADER]); row += 1
        headline, other = q11_columns(method)
        figures = q11_figures(f)
        lines = [
            ("Fair market value (cost + unrealized G/L)",  "fair_market_value"),
            ("Cash",                                        "cash"),
            ("Other assets",                                "other_assets"),
            ("Total gross assets",                          "total_gross_assets"),
            ("Total borrowings outstanding",                "total_borrowings_outstanding"),
            ("Unfunded commitments",                    "unfunded_commitments"),
            *([] if era else [("Regulatory AUM (gross assets + unfunded)", "regulatory_aum")]),
            *([] if era or not f.get("raum_excluded") else [(HELD_THROUGH_OTHER_FUNDS_NOTE, "raum_excluded")]),
            *([] if era or not isinstance(f.get("organized_outside_us"), bool) else
              [(NON_US_FUND_AMOUNT_LABEL, "non_us_amount"), (NON_US_FUND_FLAG_LABEL, "non_us_flag")]),
            ("Net asset value (NAV)",                       "net_asset_value"),
            ("LP NAV",                                      "lp_nav"),
            ("GP NAV",                                      "gp_nav"),
        ]
        refs.update({key: f"$B${row + i}" for i, (_, key) in enumerate(lines)})
        for label, key in lines:
            ws.cell(row=row, column=1, value=label).font = BOLD
            fmt = money_format(cur)
            if key in FUND_SUMS and all(part in refs for part in FUND_SUMS[key]):
                parts = FUND_SUMS[key]
                live(ws, row, 2, sum_formula([refs[p] for p in parts]), sum_of([f.get(p) for p in parts]), f.get(key), fmt)
            elif key in ("non_us_amount", "non_us_flag"):
                flag, outside = refs.get("non_us_flag"), f["organized_outside_us"]
                if key == "non_us_flag":
                    live(ws, row, 2, non_us_flag_formula(refs["domicile"]) if "domicile" in refs else None,
                         int(outside), int(outside), COUNT_FORMAT)
                else:
                    taken = f"-IF(ISNUMBER({refs['raum_excluded']}),{refs['raum_excluded']},0)" if "raum_excluded" in refs else ""
                    amount = f"IF(ISNUMBER({refs['regulatory_aum']}),{refs['regulatory_aum']},0){taken}"
                    expected = counted_raum(f) if outside else 0
                    live(ws, row, 2, f'=IF({flag}=1,{amount},IF({flag}=0,0,"—"))' if flag else None, expected, expected, fmt)
            elif key == "lp_nav" and listed:
                live(ws, row, 2, nav_formula(ranges, fund_key, own_funds=True),
                     tally.fund_all_nav[f.get("fund_name")], f.get(key), fmt)
            else:
                carta_money(ws, row, 2, f.get(key), cur)
            mark_saved(ws, row, 2, data or {}, f, key)
            row += 1
        for q11_method, label in ((headline, q11_header(headline, unconfirmed=method_not_confirmed(data))),
                                  (other, q11_header(other, True))):
            ws.cell(row=row, column=1, value=label).font = BOLD
            # The formula returns the computed figure; a figure the user saved for this method stays a value.
            live(ws, row, 2, q11_formula(q11_method, refs["total_gross_assets"], refs["unfunded_commitments"]),
                 q11_computed(f)[q11_method], figures[q11_method], money_format(cur))
            mark_saved(ws, row, 2, data or {}, f, saved_answers.Q11_CARD_KEY[q11_method])
            refs["q11_" + q11_method] = f"$B${row}"
            row += 1
        note = q11_note(f)
        if note:
            ws.cell(row=row, column=1, value="⚠ " + note).font = ITALIC; row += 1

        # Investor counts
        sect(ws, row, "Beneficial Owners (Q.13)", 5); row += 1
        owner_rows = {"beneficial_owners_lp": row, "beneficial_owners_gp": row + 1, "total_beneficial_owners": row + 2}
        refs["total_beneficial_owners"] = f"$B${owner_rows['total_beneficial_owners']}"
        for label, key in [
            (LP_RECORDS_LABEL,         "beneficial_owners_lp"),
            ("GP investors",          "beneficial_owners_gp"),
            ("Total beneficial owners", "total_beneficial_owners"),
        ]:
            ws.cell(row=row, column=1, value=label).font = BOLD
            if key == "beneficial_owners_lp" and listed:
                live(ws, row, 2, count_formula(ranges, fund_key), sum(tally.fund_count[f.get("fund_name")].values()),
                     f.get(key), COUNT_FORMAT)
            elif key == "total_beneficial_owners":
                parts = [f"$B${owner_rows['beneficial_owners_lp']}", f"$B${owner_rows['beneficial_owners_gp']}"]
                live(ws, row, 2, sum_formula(parts), sum_of([f.get("beneficial_owners_lp"), f.get("beneficial_owners_gp")]),
                     f.get(key), COUNT_FORMAT)
            else:
                carta_count(ws, row, 2, f.get(key))
            mark_saved(ws, row, 2, data or {}, f, key)
            row += 1
        if f.get("q13_note"):
            ws.cell(row=row, column=1, value="⚠ " + f["q13_note"]).font = ITALIC; row += 1
        if not f.get("investor_count_is_point_in_time"):
            ws.cell(row=row, column=1, value="⚠ Current snapshot — verify against subscription register").font = ITALIC
            row += 1

        if era:
            d = (demos or {}).get(f.get("fund_uuid"), {}) if f.get("fund_uuid") else {}
            sect(ws, row, "Question 16 (Schedule D §7.B.(1))", 5); row += 1
            for label, key in [
                ("Q16 % non-US (LP NAV)",                                "pct_non_us_lp_nav"),
            ]:
                ws.cell(row=row, column=1, value=label).font = BOLD
                carta_pct(ws, row, 2, d.get(key))
                refs["q16"] = f"$B${row}"
                row += 1

        row = write_answers(ws, row, data or {}, f, refs)

        # Capital activity — annual
        sect(ws, row, "Capital Activity — Annual", 5); row += 1
        hdr(ws, row, ["", "Total", "LP", "GP", NOTES_HEADER]); row += 1
        for label, tk, lk, gk in [
            ("Subscriptions",  "annual_subscriptions",  "annual_lp_subscriptions",  "annual_gp_subscriptions"),
            ("Distributions",  "annual_distributions",  "annual_lp_distributions",  "annual_gp_distributions"),
        ]:
            ws.cell(row=row, column=1, value=label).font = BOLD
            carta_money(ws, row, 2, f.get(tk), cur)
            carta_money(ws, row, 3, f.get(lk), cur)
            carta_money(ws, row, 4, f.get(gk), cur)
            mark_saved(ws, row, 3, data or {}, f, lk); mark_saved(ws, row, 4, data or {}, f, gk); row += 1

        # Capital activity — ITD
        sect(ws, row, "Capital Activity — Inception-to-Date", 5); row += 1
        hdr(ws, row, ["", "Total", "LP", "GP", NOTES_HEADER]); row += 1
        for label, tk, lk, gk in [
            ("Contributions",     "contributions_since_inception", "lp_contributions_since_inception", "gp_contributions_since_inception"),
            ("Distributions",     "distributions_since_inception", "lp_distributions_since_inception", None),
            ("Committed capital", "total_committed_capital",       None,                               None),
        ]:
            ws.cell(row=row, column=1, value=label).font = BOLD
            carta_money(ws, row, 2, f.get(tk), cur)
            if lk: carta_money(ws, row, 3, f.get(lk), cur)
            if gk: carta_money(ws, row, 4, f.get(gk), cur)
            mark_saved(ws, row, 2, data or {}, f, tk)
            if lk: mark_saved(ws, row, 3, data or {}, f, lk)
            row += 1

        row += 2  # spacer between funds
    return cells


DEMOGRAPHICS_NAV_TITLE = "LP NAV by country group (per fund, in the fund's own currency)"
def build_investor_demographics(wb, funds, demos, live_list=None, built=None):
    """Per-fund investor counts by country group and entity type, then the LP NAV behind the percentages. With an
    Investor List each figure is a COUNTIFS / SUMIFS over it, keyed by the fund name Carta wrote (a literal, so
    retyping the name in column A moves nothing). A per-fund LP NAV an investor edit changes stays Carta's value: `built` is
    the Tally over the rows as Carta built them, so a cell is a formula only when the edits leave its figure as Carta built it."""
    ws = wb.create_sheet("Investor Demographics")
    ranges, tally, usable = live_list or (None, None, set())
    hdr(ws, 1, [
        "Fund", "US LPs", "Non-US LPs", NO_COUNTRY_LABEL, "% Non-US (count)",
        "% Non-US (NAV)", *TYPE_LABELS.values(),
    ], col_widths=[36, 12, 12, 12, 16, 16, 14, 16, 18, 18, 14, 16])
    ws.insert_rows(1)
    sect(ws, 1, "Schedule D §7.B.(1) — Questions 14–16: Investor Demographics (per fund)", 12)

    first = 3
    nav_first = first + len(funds) + 5  # the note, a blank row, the NAV table's banner and its header sit between
    for i, f in enumerate(funds):
        row, nav_row = first + i, nav_first + i
        d = demos.get(f.get("fund_uuid"), {}) if f.get("fund_uuid") else {}
        name = f.get("fund_name")
        listed = name in usable
        key = quote(name)
        ws.cell(row=row, column=1, value=name or "—").font = BOLD
        for col, (residency, field) in enumerate(RESIDENCY_COUNT_FIELDS.items(), 2):
            live(ws, row, col, count_formula(ranges, key, residency_criterion(residency)) if listed else None,
                 tally.fund_count[name][residency] if listed else None, d.get(field), COUNT_FORMAT)
        # Both shares are over the investors with a country on file, so they read the cells beside them.
        us, non_us = (to_number(d.get(RESIDENCY_COUNT_FIELDS[k])) or 0 for k in ("us", "non_us"))
        live(ws, row, 5, f'=IF(SUM(B{row}:C{row})=0,"—",C{row}/SUM(B{row}:C{row}))', Tally.share(non_us, us),
             d.get("pct_non_us_lp_investors"), PCT_FORMAT, percent=True)
        nav_us, nav_non = (tally.fund_nav[name][k] if listed else 0 for k in ("us", "non_us"))
        live(ws, row, 6, f'=IF(SUM(B{nav_row}:C{nav_row})=0,"—",C{nav_row}/SUM(B{nav_row}:C{nav_row}))' if ranges else None,
             Tally.share(nav_non, nav_us), d.get("pct_non_us_lp_nav"), PCT_FORMAT, percent=True)
        for col, bucket in enumerate(TYPE_LABELS, 7):
            criterion = ("type", f"{get_column_letter(col)}$2")
            live(ws, row, col, count_formula(ranges, key, criterion) if listed else None,
                 tally.fund_types[name][bucket] if listed else None, d.get(TYPE_FIELDS[bucket]), COUNT_FORMAT)

    row = first + len(funds)

    if ranges is None:
        return
    sect(ws, nav_first - 2, DEMOGRAPHICS_NAV_TITLE, 12)
    hdr(ws, nav_first - 1, ["Fund", "US LP NAV", "Non-US LP NAV", NO_COUNTRY_LABEL, "Total LP NAV", "Currency"])
    for i, f in enumerate(funds):
        row = nav_first + i
        name, cur = f.get("fund_name"), norm_currency(f.get("reporting_currency"))
        listed = name in usable
        ws.cell(row=row, column=1, value=name or "—").font = BOLD
        for col, residency in enumerate(RESIDENCY_LABELS, 2):
            live(ws, row, col, nav_formula(ranges, quote(name), residency_criterion(residency)) if listed else None,
                 tally.fund_nav[name][residency] if listed else None, built.fund_nav[name][residency] if listed else None,
                 money_format(cur))
        total = sum_of(tally.fund_nav[name].values()) if listed else None
        built_total = sum_of(built.fund_nav[name].values()) if listed else None
        live(ws, row, 5, sum_formula([f"B{row}", f"C{row}", f"D{row}"]) if listed else None, total, built_total, money_format(cur))
        carta(ws, row, 6, currency_label(cur))


def investor_records(data, funds):
    """(rows, from_query_8): the Investor List's rows, or (None, False) when the data file has no investor records.

    Query 8's records (one per LP per fund, each marked when it is one of the firm's own funds) when the build kept
    them, else Query 6's rows (one per LP per fund currency), which name no fund. `from_query_8` says which: only
    with Query 8's records do the per-fund figures follow the list."""
    records, detail = data.get("lp_records"), data.get("lp_detail")
    by_uuid = {f.get("fund_uuid"): f for f in funds}
    rows = []
    from_query_8 = isinstance(records, list)
    if from_query_8:
        # The records left out of the counts are listed too, marked not counted, so the filer can switch one back on.
        for counted, group in ((True, records), (False, data.get("lp_records_left_out") or [])):
            for r in group:
                fund = by_uuid.get(r.get("fund_uuid"))
                if fund is None:
                    continue
                rows.append({"fund": fund.get("fund_name") or "", "currency": norm_currency(fund.get("reporting_currency")),
                             "type": r.get("entity_bucket"), "commitment": r.get("lp_committed"),
                             "own": bool(r.get("own_fund")), "counted": counted, "r": r})
    elif isinstance(detail, list):
        rows = [{"fund": "", "currency": norm_currency(r.get("reporting_currency")), "type": None, "commitment": None,
                 "own": False, "counted": counted, "r": r}
                for counted, group in ((True, detail), (False, data.get("lp_detail_left_out") or [])) for r in group]
    else:
        return None, False
    for row in rows:
        r = row["r"]
        row.update(investor=r.get("partner_name"), country=r.get("partner_country"), partner=r.get("partner_id"),
                   nav=to_number(r.get("lp_nav")), residency=residency_key(r.get("partner_country")),
                   q16=r.get("q16_residency") if row["own"] else None,
                   q16_suggested=r.get("q16_suggested") if row["own"] else None)
    apply_investor_edits(rows, data)
    rows.sort(key=lambda row: (
        currency_sort_key(row["currency"]), row["fund"].casefold(), RESIDENCY_ORDER.get(row["residency"], len(RESIDENCY_ORDER)),
        row["nav"] is None, -(row["nav"] or 0), (row["investor"] or "").casefold()))
    return rows, from_query_8


def apply_investor_edits(rows, data):
    """Write the saved investor edits into the rows they belong to, each marked with Carta's value for the Notes column.

    A saved country goes on every counted row of that investor that is not an own fund, and its residency follows it. A
    saved LP NAV is the investor's total in one currency: it is written on the investor's first such row, and when the
    total is lower than the rows hold, the rest comes off the next rows. Rows left out of the counts are not edited."""
    countries, navs = saved_answers.investor_edits(data)
    editable = [row for row in rows if row["counted"] and not row["own"]]
    for row in editable:
        edit = countries.get(fmt_val(row["r"].get("partner_id")))
        if edit:
            row.setdefault("built_residency", row["residency"])
            row.update(country=edit[0], residency=residency_key(edit[0]), saved_country=edit[1])
    for (partner, currency), (value, carta_nav) in navs.items():
        mine = [row for row in editable if fmt_val(row["r"].get("partner_id")) == partner and (row["currency"] or "") == currency]
        if not mine:
            continue
        # Rows hold amounts to the cent, so a total that has to come off later rows is taken off in cents too.
        change = value - sum(to_number(row["r"].get("lp_nav")) or 0 for row in mine)
        for row in mine:
            held = to_number(row["r"].get("lp_nav")) or 0
            new = round(max(held + change, 0), 2)
            change = round(change - (new - held), 2)
            row.setdefault("built_nav", row["nav"])
            row.update(nav=new, saved_nav=carta_nav)
            if not change:
                break


def built_tally(rows):
    """The Tally over the rows with Carta's own country and LP NAV, before the investor edits."""
    return Tally([dict(r, residency=r.get("built_residency", r["residency"]), nav=r.get("built_nav", r["nav"])) for r in rows])


def moved_look_through(firm_aggregates, lp_nav_by_currency, rows, built):
    """Carta's firm-level investor counts and LP NAV by currency with the moves of the investor edits added, as the guide
    shows them: an investor's country moves them between the groups, an LP NAV changes its currency's amounts. The
    formulas over the Investor List return these figures, so they stay formulas. Never moves across currencies."""
    edited = [row for row in rows or [] if "built_residency" in row or "built_nav" in row]
    if not edited:
        return firm_aggregates, lp_nav_by_currency
    now = Tally(rows)
    aggregates = dict(firm_aggregates) if isinstance(firm_aggregates, dict) else firm_aggregates
    if isinstance(aggregates, dict):
        for key, field in RESIDENCY_COUNT_FIELDS.items():
            aggregates[field] = (aggregates.get(field) or 0) + now.firm_count[key] - built.firm_count[key]
    navs = []
    for r in lp_nav_by_currency or []:
        code = norm_currency(r.get("reporting_currency"))
        r, moved = dict(r), {key: now.currency_nav[code][key] - built.currency_nav[code][key] for key in RESIDENCY_LABELS}
        for key, field in (*RESIDENCY_NAV_FIELDS.items(), (None, "total_lp_nav")):
            change = sum(moved.values()) if key is None else moved[key]
            if change:
                r[field] = round((to_number(r.get(field)) or 0) + change, 2)
        if any(moved.values()):
            r["pct_non_us_lp_nav"] = Tally.share(to_number(r.get("non_us_lp_nav")) or 0, to_number(r.get("us_lp_nav")) or 0)
        navs.append(r)
    return aggregates, navs


def residency_formula(row, ranges):
    country = f"D{row}"
    labels = {k: quote(v) for k, v in RESIDENCY_LABELS.items()}
    none = ",".join(f'TRIM({country})={quote(mark)}' for mark in NO_COUNTRY_MARKS)
    return (f'=IF(OR({none}),{labels["no_country"]},'
            f'IF(COUNTIF({ranges.us_names()},TRIM({country}))>0,{labels["us"]},{labels["non_us"]}))')


def counts_once_formula(row, ranges):
    """1 on the first row of each investor ID that is not an own fund, else 0: an investor in several funds
    counts once for the firm."""
    own, partner = list_column("own"), list_column("partner")
    counted = list_column("counted")
    return (f'=IF(OR({own}{row}={quote(OWN_FUND_YES)},{counted}{row}={quote(COUNTED_NO)}),0,IF({partner}{row}="",1,'
            f'IF(COUNTIFS(${partner}$2:{partner}{row},{partner}{row},${own}$2:{own}{row},{quote("<>" + OWN_FUND_YES)},'
            f'${counted}$2:{counted}{row},{quote("<>" + COUNTED_NO)})=1,1,0)))')


def counts_once_results(rows):
    """What counts_once_formula returns for each row: 1 on the first row of each investor ID that is neither an own
    fund nor left out of the counts."""
    counted, results = set(), []
    for row in rows:
        partner_id = fmt_val(row["partner"]).casefold()
        counts = not row["own"] and row.get("counted", True)
        results.append(int(counts and partner_id not in counted))
        if counts:
            counted.add(partner_id)
    return results


def investor_notes(data, row):
    """The Notes cell of an Investor List row: Carta's value beside each figure the saved answers changed."""
    label, notes = saved_answers.earlier_label(data), []
    if "saved_country" in row:
        notes.append(f"{label}: country; Carta: {row['saved_country'] or saved_answers.NO_COUNTRY_TEXT}")
    if "saved_nav" in row:
        shown = saved_answers.show_value(saved_answers.MONEY, row["saved_nav"], row["currency"])
        notes.append(f"{label}: LP NAV, this investor's total in {currency_label(row['currency'])}; Carta: {shown}")
    return "; ".join(notes)


def build_investor_list(wb, rows, ranges, data=None):
    """One row per LP record, each figure a value from Carta except the two black formula columns (Residency, Counts once for the firm).
    A figure a saved answer changed is filled green, with Carta's value in the Notes column."""
    ws = wb.create_sheet(INVESTOR_LIST_SHEET)
    hdr(ws, 1, [header for _, header, _ in LIST_COLUMNS], col_widths=[width for _, _, width in LIST_COLUMNS])
    column = {key: list_index(key) for key, _, _ in LIST_COLUMNS}
    counts_once = counts_once_results(rows)
    for r, row in enumerate(rows, 2):
        cur = row["currency"]
        carta(ws, r, column["fund"], fmt_val(row["fund"]))
        carta(ws, r, column["currency"], currency_label(cur))
        carta(ws, r, column["investor"], fmt_val(row["investor"]))
        carta(ws, r, column["country"], fmt_val(row["country"]))
        if "saved_country" in row:
            ws.cell(row=r, column=column["country"]).fill = SAVED_FILL
        calc(ws, r, column["residency"], residency_formula(r, ranges), result=RESIDENCY_LABELS[row["residency"]]).alignment = LEFT
        carta(ws, r, column["type"], TYPE_LABELS.get(row["type"]) or "—")
        carta_money(ws, r, column["commitment"], row["commitment"], cur)
        carta_money(ws, r, column["nav"], row["nav"], cur)
        if "saved_nav" in row:
            ws.cell(row=r, column=column["nav"]).fill = SAVED_FILL
        carta(ws, r, column["own"], OWN_FUND_YES if row["own"] else OWN_FUND_NO)
        carta(ws, r, column["partner"], fmt_val(row["partner"])).alignment = LEFT
        calc(ws, r, column["counts_once"], counts_once_formula(r, ranges), COUNT_FORMAT, result=counts_once[r - 2])
        carta(ws, r, column["q16"], RESIDENCY_LABELS.get(row["q16"]) or "—")
        carta(ws, r, column["q16_basis"], SUGGESTION_LABEL if row["q16"] and row.get("q16_suggested") else "")
        carta(ws, r, column["counted"], COUNTED_YES if row.get("counted", True) else COUNTED_NO)
        note = ws.cell(row=r, column=column["notes"], value=investor_notes(data, row) or None)
        note.font = ITALIC
    # A user adds an investor by copying a row down: the type and own-fund cells are typed, the two black formula columns fill in.
    own_column = list_column("own")
    validation = DataValidation(type="list", formula1=f'"{OWN_FUND_YES},{OWN_FUND_NO}"', allow_blank=False)
    validation.add(f"{own_column}2:{own_column}{ranges.last}")
    ws.add_data_validation(validation)
    counted_column = list_column("counted")
    counted_validation = DataValidation(type="list", formula1=f'"{COUNTED_YES},{COUNTED_NO}"', allow_blank=False)
    counted_validation.add(f"{counted_column}2:{counted_column}{ranges.last}")
    ws.add_data_validation(counted_validation)
    hdr_cell = ws.cell(row=1, column=US_NAMES_COLUMN, value=US_NAMES_HEADER)
    hdr_cell.fill, hdr_cell.font, hdr_cell.border = HDR_FILL, HDR_FONT, THIN
    hdr_cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    for i, name in enumerate(US_COUNTRY_NAMES, 2):
        carta(ws, i, US_NAMES_COLUMN, name)
    ws.column_dimensions[get_column_letter(US_NAMES_COLUMN)].width = 36
    ws.auto_filter.ref = f"A1:{get_column_letter(len(LIST_COLUMNS))}{len(rows) + 1}"
    ws.freeze_panes = "A2"


OWN_FUNDS_SHEET = "Own Funds"


def has_own_funds_sheet(data):
    """True when the workbook gets an Own Funds sheet: a registered adviser whose own-fund check found something or has a finding to show."""
    block = data.get("own_funds")
    return not is_era(data) and isinstance(block, dict) and bool(block.get("detected") or block.get("circular") or block.get("findings"))


def build_own_funds(wb, block):
    """What the firm's own funds took out of the firm figures, and why. Amounts stay in their own currency."""
    ws = wb.create_sheet(OWN_FUNDS_SHEET)
    set_widths(ws, [38, 16, 26, 22, 22, 22, 70])
    row = 1
    sect(ws, row, "Your own funds, counted once", 7); row += 1
    pairs = block.get("circular") or []
    pair_note = OWN_FUNDS_MUTUAL_PAIRS.format(names=", ".join(str(n) for n in pairs)) if pairs else ""
    if not block.get("detected"):
        if pair_note:
            ws.cell(row=row, column=1, value=pair_note).font = ITALIC
            row += 1
        for text in block.get("findings") or []:
            ws.cell(row=row, column=1, value="⚠ " + text).font = ITALIC
            row += 1
        return
    if pair_note:
        ws.cell(row=row, column=1, value=pair_note).font = ITALIC
        row += 1
    for text in block.get("findings") or []:
        ws.cell(row=row, column=1, value="⚠ " + text).font = ITALIC
        row += 1
    unconfirmed = len(block.get("unconfirmed_funds") or []) + (block.get("unconfirmed_lp_records") or 0)
    if unconfirmed:
        warn_banner(ws, row, f"{unconfirmed} of these rest on a name or amount match alone, not on a link in Carta. They are applied as "
                    "suggestions and are unconfirmed; confirm each before filing.", cols=7)
        row += 2
    hdr(ws, row, ["Item 5.F.(2)", "Currency", "", "Before", "Held through your other funds", "Counted"]); row += 1
    for c in block.get("raum_by_currency") or []:
        cur = norm_currency(c.get("currency"))
        ws.cell(row=row, column=1, value="Regulatory AUM").font = BOLD
        carta(ws, row, 2, currency_label(cur))
        carta_money(ws, row, 4, c.get("before"), cur); carta_money(ws, row, 5, c.get("excluded"), cur)
        carta_money(ws, row, 6, c.get("after"), cur)
        row += 1
    row += 1
    hdr(ws, row, ["Fund", "Role", "Basis", "Its assets (regulatory AUM)", "Left out", "Counted", "Why"]); row += 1
    for f in block.get("funds") or []:
        cur = norm_currency(f.get("currency"))
        carta(ws, row, 1, fmt_val(f.get("fund_name")))
        carta(ws, row, 2, fmt_val(f.get("role_label")))
        carta(ws, row, 3, fmt_val(f.get("basis_label")) if f.get("role_source") else "—")
        carta_money(ws, row, 4, f.get("regulatory_aum"), cur)
        carta_money(ws, row, 5, f.get("raum_excluded") or None, cur)
        carta_money(ws, row, 6, f.get("raum_counted"), cur)
        carta(ws, row, 7, fmt_val(f.get("reason")))
        row += 1
    records = block.get("lp_records") or []
    if records:
        row += 1
        sect(ws, row, "LP records that are your own funds (left out of the investor counts)", 7); row += 1
        if block.get("q16_suggested_note"):
            ws.cell(row=row, column=1, value=f"⚠ {block['q16_suggested_note']} The Investor List marks each ({SUGGESTION_LABEL}).").font = ITALIC; row += 1
        for c in block.get("lp_excluded_by_currency") or []:
            cur = norm_currency(c.get("currency"))
            ws.cell(row=row, column=1, value=f"Left out ({currency_label(cur)})").font = BOLD
            carta_count(ws, row, 2, c.get("records")); carta_money(ws, row, 4, c.get("nav"), cur)
            row += 1
        hdr(ws, row, ["Fund", "Currency", "Basis", "LP NAV", "", "", "LP record, matches"]); row += 1
        for r in records:
            cur = norm_currency(r.get("currency"))
            carta(ws, row, 1, fmt_val(r.get("fund_name")))
            carta(ws, row, 2, currency_label(cur))
            carta(ws, row, 3, fmt_val(r.get("basis_label")))
            carta_money(ws, row, 4, r.get("lp_nav"), cur)
            carta(ws, row, 7, f"{fmt_val(r.get('partner_name'))} -> {fmt_val(r.get('matched_fund_name') or 'one of your funds')}")
            row += 1
    ws.freeze_panes = "A2"


PRIOR_SHEET = "Last Year's Filing"
# The status, source and filing words come from the comparison (prior_filing.compare writes them), so the guide and
# this sheet show the same ones.


def _prior_cell(ws, row, col, item, value, currency, is_carta):
    """One value of a compared item: an amount in its own currency, a count, or a percent."""
    if is_carta:
        if item == "Q11": return carta_money(ws, row, col, value, currency)
        if item == "Q13": return carta_count(ws, row, col, value)
        return carta_pct(ws, row, col, value)
    n = to_number(value)
    if n is None:
        c = ws.cell(row=row, column=col, value="—")
    elif item == "Q11":
        c = ws.cell(row=row, column=col, value=int(round(n)))
        c.number_format = money_format(currency)
    elif item == "Q13":
        c = ws.cell(row=row, column=col, value=int(round(n)))
        c.number_format = COUNT_FORMAT
    else:
        c = ws.cell(row=row, column=col, value=n / 100)
        c.number_format = PCT_FORMAT
    c.border = THIN
    c.alignment = RIGHT
    return c


def build_prior_filing(wb, comparison):
    """Carta's Schedule D 7.B.(1) values beside last year's, one row per fund and item, with a status."""
    ws = wb.create_sheet(PRIOR_SHEET)
    hdr(ws, 1, ["Fund", "Item", "Carta", "Last year", "Status", "Note"], col_widths=[34, 38, 20, 20, 26, 60])
    review = ", ".join(comparison.get("review_labels") or [])
    ws.cell(row=2, column=1, value=f"Last year's values are from the {comparison.get('filing_label')}, from {comparison.get('source_label')}. Review the rows with a status of: {review}.").font = BOLD
    row = 3
    for note in comparison.get("notes") or []:
        warn_banner(ws, row, note, 6); row += 1
    message = (comparison.get("yes_no") or {}).get("message")
    if message:
        warn_banner(ws, row, message, 6); row += 1
    for fund in comparison.get("funds") or []:
        for it in fund.get("items") or []:
            ws.cell(row=row, column=1, value=fmt_val(fund.get("fund_name"))).border = THIN
            ws.cell(row=row, column=2, value=f"{it.get('item')} {it.get('label')}").border = THIN
            _prior_cell(ws, row, 3, it["item"], it.get("carta"), it.get("currency"), True)
            _prior_cell(ws, row, 4, it["item"], it.get("prior"), it.get("prior_currency"), False)
            ws.cell(row=row, column=5, value=fmt_val(it.get("status_label"))).border = THIN
            ws.cell(row=row, column=6, value=it.get("note") or "").border = THIN
            row += 1
    for gone in comparison.get("not_in_carta") or []:
        ws.cell(row=row, column=1, value=fmt_val(gone.get("name"))).border = THIN
        ws.cell(row=row, column=2, value="In last year's filing, not among Carta's funds for this date").border = THIN
        row += 1
    ws.freeze_panes = "A3"


def build_filing_comparison(wb, comparison):
    """The `filing_checks.comparison` block (filing_checks.py): the filing's source, the findings, the firm-level figures beside
    Carta's, the compared funds and the counted lines of the funds that are in one place only. The guide's tab shows the same."""
    ws = wb.create_sheet(comparison["title"])
    set_widths(ws, [44, 24, 24, 12, 44])
    sect(ws, 1, comparison["title"], 5)
    ws.cell(row=2, column=1, value=comparison["source"]).font = ITALIC
    row = 3
    for text in comparison["findings"]:
        warn_banner(ws, row, text, 5); row += 1
    for table in (comparison.get("table"), comparison.get("funds")):
        if not table:
            continue
        row += 1
        hdr(ws, row, table["head"]); row += 1
        for cells in table["rows"]:
            for col, value in enumerate(cells, 1):
                c = ws.cell(row=row, column=col, value=value)
                c.border = THIN
                c.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            row += 1
    row += 1
    for line in comparison["lines"]:
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)
        ws.cell(row=row, column=1, value=line).alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        ws.row_dimensions[row].height = 15 * (len(line) // 120 + 1)  # a merged cell does not size its row
        row += 1


# The categories that "Not in a category" is measured against; the HTML guide's
# ASSET_CATEGORY_KEYS lists the same keys.
ASSET_CATEGORIES = [
    ("Exchange-Traded Equity (U.S. and non-U.S.)",           "fmv_exchange_traded_equity"),
    ("Private Equity (non-public ownership interests)",       "fmv_private_equity"),
    ("Securities issued by pooled investment vehicles",       "fmv_pooled_investment_vehicles"),
    ("Options and warrants",                                  "fmv_options_and_warrants"),
    ("Digital assets / cryptocurrency",                       "fmv_digital_assets"),
    ("Other alternatives",                                    "fmv_other_alternatives"),
]


DATA_CHECKS_SHEET = "Data Checks"


def build_asset_composition(wb, rollups, checks=None):
    ws = wb.create_sheet("Asset Composition")
    set_widths(ws, [50, 22, 20])

    mixed = len(rollups) > 1
    sect(ws, 1, "Schedule D §5.K.(1) — SMA Asset Category Breakdown (Firm Rollup)", 3)
    ws.cell(row=2, column=1,
        value="Note: §5.K.(1) applies to separately managed accounts. If all AUM is in private funds, this section is N/A — confirm with adviser.").font = ITALIC
    row = 3
    if mixed:
        warn_banner(ws, row, MIXED_CURRENCY_NOTE, cols=3)
        row += 1

    for r in rollups:
        cur = r["currency"]
        if mixed:
            sect(ws, row, f"Funds reporting in {currency_label(cur)}", 3); row += 1
        hdr(ws, row, ["Asset Category", "FMV", "% of Total Active FMV"]); row += 1
        total_fmv = r.get("total_active_fmv") or 0
        for label, key in ASSET_CATEGORIES:
            val = r.get(key) or 0
            ws.cell(row=row, column=1, value=label).font = BOLD
            carta_money(ws, row, 2, val, cur)
            carta_pct(ws, row, 3, val / total_fmv * 100 if total_fmv else None); row += 1

        # What the six categories leave out: zero unless a position has no category; never shown below zero.
        rest = max(0, total_fmv - sum(r.get(key) or 0 for _, key in ASSET_CATEGORIES))
        ws.cell(row=row, column=1, value="Not in a category").font = BOLD
        carta_money(ws, row, 2, rest, cur)
        carta_pct(ws, row, 3, rest / total_fmv * 100 if total_fmv else None); row += 1

        ws.cell(row=row, column=1, value="Total Active Investment FMV").font = Font(bold=True)
        carta_money(ws, row, 2, total_fmv, cur)
        carta_pct(ws, row, 3, 100 if total_fmv else None)
        row += 1
        for check in (checks or {}).get("composition", {}).get("by_currency", []):
            if check["currency"] == cur:
                for text in (check["line"], check.get("held_line")):
                    if text:
                        ws.cell(row=row, column=1, value=text).font = ITALIC; row += 1
        row += 1


ACTIONS_SHEET = "Actions"
ACTIONS_HEADERS = ["Group", "Fund", "Form ADV item", "What to do", "Where to find it", "Status", "Your answer or notes"]
ACTIONS_WIDTHS = [16, 30, 26, 70, 40, 10, 40]
ACTIONS_STATUS_OPTIONS = '"%s,%s"' % (actions.STATUS_OPEN, actions.STATUS_DONE)
ACTIONS_HEADER_ROW = 5
ACTIONS_STATUS_COL = ACTIONS_HEADERS.index("Status") + 1


def has_data_checks(checks):
    """True when the data file's checks hold a warning or a reconciliation row, so the Data Checks sheet is worth building."""
    checks = checks or {}
    return bool(checks.get("warnings") or (checks.get("composition") or {}).get("funds"))


def build_data_checks(wb, checks):
    """Every warning in one table (Fund, Issue, Detail), then each fund's positions against its ledger value. Amounts stay in
    their own currency."""
    ws = wb.create_sheet(DATA_CHECKS_SHEET)
    hdr(ws, 1, [""], col_widths=[38, 28, 20, 20, 20, 24])
    sect(ws, 1, checks["title"], 6)
    row = 3
    warnings = checks.get("warnings") or []
    if warnings:
        hdr(ws, row, checks["head"] + ["", "", ""])
        ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=6)
        row += 1
        for w in warnings:
            ws.cell(row=row, column=1, value=w["who"]).font = BOLD
            ws.cell(row=row, column=2, value=w["label"]).alignment = Alignment(wrap_text=True, vertical="top")
            ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=6)
            c = ws.cell(row=row, column=3, value=w["cell"])
            c.alignment = Alignment(wrap_text=True, vertical="top")
            ws.row_dimensions[row].height = 15 * (1 + len(c.value) // 70)
            row += 1
        row += 1
    funds = (checks.get("composition") or {}).get("funds") or {}
    if funds:
        threshold = round((checks["composition"].get("threshold") or 0) * 100)
        sect(ws, row, f"Asset composition against the ledger value (warned below {threshold}%)", 6); row += 1
        hdr(ws, row, ["Fund", "Currency", "Positions FMV", "Ledger FMV (cost + unrealized)", "Gap", "Positions as % of ledger"]); row += 1
        for r in sorted(funds.values(), key=lambda r: (currency_sort_key(r["currency"]), -r["gap"])):
            ws.cell(row=row, column=1, value=r["fund_name"]).font = BOLD
            ws.cell(row=row, column=2, value=currency_label(r["currency"]))
            carta_money(ws, row, 3, r["positions_fmv"], r["currency"])
            carta_money(ws, row, 4, r["ledger_fmv"], r["currency"])
            carta_money(ws, row, 5, r["gap"], r["currency"])
            carta_pct(ws, row, 6, r["share"])
            row += 1
    ws.freeze_panes = "A4"


def build_actions(wb, block, done_ids=()):
    """The Actions sheet: `actions.py`'s list as it is, every row Open except those the saved answers close (`done_ids`).
    The user sets Status in the Status column (the header's filter lists a Status) and types an answer or a note beside it.
    Returns the number of rows written."""
    items = block.get("items") or []
    ws = wb.create_sheet(ACTIONS_SHEET)
    ncols = len(ACTIONS_HEADERS)
    sect(ws, 1, block.get("title", ""), ncols)
    # The legend sits on the row above the header, so it is the last thing read before the table.
    ws.merge_cells(start_row=ACTIONS_HEADER_ROW - 1, start_column=1, end_row=ACTIONS_HEADER_ROW - 1, end_column=ncols)
    ws.cell(row=ACTIONS_HEADER_ROW - 1, column=1, value=required_fields.LEGEND).font = BOLD
    first, last = ACTIONS_HEADER_ROW + 1, ACTIONS_HEADER_ROW + max(len(items), 1)
    hdr(ws, ACTIONS_HEADER_ROW, ACTIONS_HEADERS, col_widths=ACTIONS_WIDTHS)
    if not items:
        ws.merge_cells(start_row=first, start_column=1, end_row=first, end_column=ncols)
        ws.cell(row=first, column=1, value=block.get("none_text", "")).font = ITALIC
        return 0
    validation = DataValidation(type="list", formula1=ACTIONS_STATUS_OPTIONS, allow_blank=False)
    ws.add_data_validation(validation)
    for n, item in enumerate(items):
        row = first + n
        for col, key in enumerate(("group_label", "fund", "item", "text", "where"), 1):
            value = required_fields.tagged(item["item"], item["requirement"]) if key == "item" else item.get(key)
            c = ws.cell(row=row, column=col, value=value)
            c.alignment = Alignment(wrap_text=True, vertical="top")
        if item.get("group") == actions.GROUP_ENTER:
            ws.cell(row=row, column=1).fill = MANUAL_FILL
            ws.cell(row=row, column=1).font = MANUAL_FONT
        status = actions.STATUS_DONE if item.get("id") in done_ids else item.get("status")
        ws.cell(row=row, column=ACTIONS_STATUS_COL, value=status).alignment = Alignment(vertical="top")
        validation.add(ws.cell(row=row, column=ACTIONS_STATUS_COL))
        ws.cell(row=row, column=ncols).alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = ws.cell(row=first, column=1)
    ws.auto_filter.ref = "A%d:%s%d" % (ACTIONS_HEADER_ROW, get_column_letter(ncols), last)
    return len(items)


# ── Layout shared by every sheet ─────────────────────────────────────────────

LINE_HEIGHT = 15
# A note that overflows to the right stays readable up to about this many characters; a longer one is merged
# across the empty cells beside it and wrapped.
NOTE_MAX_WIDTH = 140


def _col_width(ws, col):
    return ws.column_dimensions[get_column_letter(col)].width or 10


def _chars_per_line(width, bold):
    """How many characters fit on one line of a cell `width` characters wide (bold letters are wider)."""
    return max(int(width / (1.15 if bold else 1.05)), 1)


def _wrapped_lines(text, width, bold):
    """How many lines `text` takes in a cell `width` characters wide."""
    per_line = _chars_per_line(width, bold)
    return sum(len(textwrap.wrap(part, per_line)) or 1 for part in str(text).split("\n"))


def _store_formulas_as_text(ws):
    """The only formulas in the workbook are the ones `calc` wrote. openpyxl turns any string starting with "=" into
    a formula, and a label such as "= Regulatory AUM" then shows #NAME? in Excel; a fund name typed as "=..." would
    run. Every other such cell is stored as the text it holds."""
    live_cells = ws.__dict__.get("live_formulas", {})
    for row in ws.iter_rows():
        for c in row:
            if c.data_type == "f" and c.coordinate not in live_cells:
                c.data_type = "s"


def _table_grid(ws):
    """Give every table row the one thin border across the table's full width: from the first column to the last
    column of the table's header (or of the row itself when it has none). A row with two or more values that
    follows a header or another table row is a table row too."""
    width, in_table = 0, False
    for r in range(1, ws.max_row + 1):
        cells = [ws.cell(row=r, column=k) for k in range(1, ws.max_column + 1)]
        header = [c for c in cells if c.fill == HDR_FILL]
        bordered = [c for c in cells if c.border == THIN]
        valued = [c for c in cells if c.value not in (None, "") and not isinstance(c, MergedCell)]
        if header:
            width, in_table = max(c.column for c in header), True
        elif bordered or (in_table and len(valued) >= 2):
            in_table = True
        else:
            width, in_table = 0, False
            continue
        span = max([width] + [c.column for c in bordered + valued])
        for c in cells[:span]:
            if not isinstance(c, MergedCell):
                c.border = THIN


def _align_columns(ws):
    """Numbers sit to the right, and the header of a column of numbers sits over them, to the right too."""
    for row in ws.iter_rows():
        for c in row:
            if isinstance(c.value, (int, float)) and not isinstance(c.value, bool) and c.alignment.horizontal is None:
                c.alignment = Alignment(horizontal="right", vertical=c.alignment.vertical, wrap_text=c.alignment.wrap_text)
    for r in range(1, ws.max_row):
        for c in ws[r]:
            if c.fill != HDR_FILL or isinstance(c, MergedCell):
                continue
            below = ws.cell(row=r + 1, column=c.column)
            if below.alignment.horizontal == "right" and below.value not in (None, ""):
                c.alignment = Alignment(horizontal="right", vertical="center", wrap_text=True)


def _wrap_long_text(ws):
    """Wrap text that does not fit, and size the row to show every line. A cell in a table wraps inside its
    column; a note under a table is merged across the empty cells beside it first."""
    ncols = ws.max_column
    merged = {(m.min_row, m.min_col): m for m in ws.merged_cells.ranges}
    heights = {}
    for r in range(1, ws.max_row + 1):
        table_row = any(ws.cell(row=r, column=k).border == THIN for k in range(1, ncols + 1))
        for k in range(1, ncols + 1):
            c = ws.cell(row=r, column=k)
            if isinstance(c, MergedCell) or not isinstance(c.value, str) or c.data_type == "f":
                continue
            bold = bool(c.font and c.font.bold)
            span = merged.get((r, k))
            if span:
                width = sum(_col_width(ws, j) for j in range(span.min_col, span.max_col + 1))
            elif table_row:
                width = _col_width(ws, k)
            else:
                end = k
                width = _col_width(ws, k)
                while (end < ncols and ws.cell(row=r, column=end + 1).value in (None, "")
                       and not isinstance(ws.cell(row=r, column=end + 1), MergedCell)
                       and width + _col_width(ws, end + 1) <= NOTE_MAX_WIDTH):
                    end += 1
                    width += _col_width(ws, end)
                if len(c.value) <= _chars_per_line(width, bold):
                    continue
                if end > k:
                    ws.merge_cells(start_row=r, start_column=k, end_row=r, end_column=end)
            lines = _wrapped_lines(c.value, width, bold)
            if lines == 1 and not span and not (table_row and c.alignment.wrap_text):
                continue
            c.alignment = Alignment(horizontal=c.alignment.horizontal, vertical="top", wrap_text=True)
            heights[r] = max(heights.get(r, 1), lines)
    for r, lines in heights.items():
        if lines > 1:
            ws.row_dimensions[r].height = LINE_HEIGHT * lines + 2
            for k in range(1, ncols + 1):
                c = ws.cell(row=r, column=k)
                if not isinstance(c, MergedCell):
                    c.alignment = Alignment(horizontal=c.alignment.horizontal, vertical="top",
                                            wrap_text=c.alignment.wrap_text)


def polish_sheet(ws):
    """The look every sheet shares, applied once the sheet's cells are written."""
    _store_formulas_as_text(ws)
    _table_grid(ws)
    _align_columns(ws)
    _wrap_long_text(ws)
    ws.sheet_view.zoomScale = SHEET_ZOOM.get(ws.title, DEFAULT_ZOOM)


# ── Entry point ──────────────────────────────────────────────────────────────

def _lowercase_keys(obj):
    if isinstance(obj, dict):
        return {k.lower(): _lowercase_keys(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_lowercase_keys(item) for item in obj]
    return obj


def main():
    parser = argparse.ArgumentParser(description="Generate Form ADV Excel filing reference")
    parser.add_argument("--data",  required=True, help="Path to form_adv_data.json")
    parser.add_argument("--out",   required=True, help="Output .xlsx path")
    parser.add_argument("--title", default="Form ADV Filing Reference")
    args = parser.parse_args()

    with open(args.data) as fh:
        data = _lowercase_keys(json.load(fh))

    firm_name        = data.get("firm_name", "Firm")
    reporting_date   = data.get("reporting_date", "")
    era              = is_era(data)
    method           = gross_method(data)
    # With saved answers, the funds and investor rows hold the user's values; `saved_answers.marks` says which.
    saved            = isinstance(data.get("saved_answers"), dict)
    source_funds, demos = saved_answers.effective(data) if saved else (data.get("funds", []), data.get("investor_demographics", {}))
    funds            = sort_funds_by_amount(source_funds, "total_gross_assets" if era else "regulatory_aum")
    firm_aggregates  = data.get("firm_aggregates")
    lp_nav_by_currency = data.get("lp_nav_by_currency")
    rollups          = rollup_by_currency(funds)

    message = no_ledger_data_message(funds, reporting_date)
    if message:
        print(f"ERROR: {message}", file=sys.stderr)
        sys.exit(2)

    actions.ensure(data)
    wb = Workbook()
    wb.remove(wb.active)

    # An empty list of records is an Investor List tab with no investors.
    records, from_query_8 = (None, False) if era else investor_records(data, funds)
    has_investor_list = records is not None
    built = built_tally(records or [])
    firm_aggregates, lp_nav_by_currency = moved_look_through(firm_aggregates, lp_nav_by_currency, records, built)
    live_list = None
    if has_investor_list:
        names = [f.get("fund_name") for f in funds]
        live_list = (ListRanges(len(records)), Tally(records), {n for n in names if key_is_usable(n, names)})
    checks = data.get("checks")
    build_legend(wb, firm_name, reporting_date, era)
    if has_data_checks(checks):
        build_data_checks(wb, checks)
    # The Firm Overview adds up cells of Per-Fund Detail, so that sheet is written first and the overview moved up.
    fund_cells = build_per_fund_detail(wb, funds, demos, era, method, data, live_list)
    if era:
        build_era_firm_overview(wb, rollups, funds, demos, method, data, fund_cells)
    else:
        build_firm_overview(wb, rollups, funds, demos, firm_aggregates, lp_nav_by_currency, method,
                            own_funds_checked=isinstance(data.get("own_funds"), dict),
                            own_funds_sheet=has_own_funds_sheet(data),
                            unconfirmed=method_not_confirmed(data), fund_cells=fund_cells, live_list=live_list,
                            data=data)
    wb.move_sheet("Firm Overview", offset=1 - wb.sheetnames.index("Firm Overview"))
    build_investor_demographics(wb, funds, demos, live_list, built)
    if has_investor_list:
        build_investor_list(wb, records, live_list[0], data)
    if has_own_funds_sheet(data):
        build_own_funds(wb, data["own_funds"])
    if not era:
        build_asset_composition(wb, rollups, checks)
    n_actions = build_actions(wb, data["actions"], saved_answers.done_action_ids(data))
    wb.move_sheet(ACTIONS_SHEET, offset=2 - len(wb.sheetnames))
    comparison = (data.get("prior_filing") or {}).get("comparison")
    if isinstance(comparison, dict) and comparison.get("funds"):
        build_prior_filing(wb, comparison)
    filing_comparison = (data.get("filing_checks") or {}).get("comparison")
    if isinstance(filing_comparison, dict):
        build_filing_comparison(wb, filing_comparison)

    for ws in wb.worksheets:
        disclaimer_footer(ws)
        polish_sheet(ws)

    # Excel and LibreOffice work every formula out when the file opens; the stored results are for a viewer that does not.
    wb.calculation.fullCalcOnLoad = True

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    stored = {ws.title: dict(ws.__dict__.get("live_formulas", {})) for ws in wb.worksheets}
    with_result, _ = store_formula_values(out_path, stored)
    print(f"Saved: {out_path.resolve()}")
    print(f"Actions sheet: {ACTIONS_SHEET} (sheet {wb.sheetnames.index(ACTIONS_SHEET) + 1} of {len(wb.sheetnames)}), "
          f"{n_actions} rows, Status in column {get_column_letter(ACTIONS_STATUS_COL)}")
    print(f"Formula cells with a stored value: {with_result}")


if __name__ == "__main__":
    main()
