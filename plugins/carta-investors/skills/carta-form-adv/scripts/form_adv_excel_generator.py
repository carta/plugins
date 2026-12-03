# /// script
# requires-python = ">=3.12"
# dependencies = ["openpyxl>=3.1"]
# ///
"""
Form ADV Part 1A — Excel Filing Reference Generator
Reads form_adv_data.json, writes a multi-sheet .xlsx workbook.

Blue text   = Carta-sourced value. Safe to use directly in IARD.
Orange cells = Must be entered manually in the IARD web portal.
"""

import json, argparse, re, sys, textwrap
from datetime import datetime
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.cell.cell import MergedCell
from openpyxl.utils import get_column_letter
from form_adv_ledger_gate import no_ledger_data_message
from build_form_adv_data import DOMICILE_USER
from data_checks import is_era
from schedule_d_answers import (MANUAL_FIELDS, NOTE_Q14, SUGGESTION_LABEL, UNCALLED_UNKNOWN_NOTE, domicile_confirmed)
from prior_filing import (
    GROSS_ONLY, GROSS_PLUS_UNCALLED, METHOD_NOT_CONFIRMED, NO_CURRENCY_LABEL, currency_sort_key, gross_method,
    method_not_confirmed, norm_currency, q11_figures, to_number,
)

# ── Colour palette ───────────────────────────────────────────────────────────
MANUAL_FILL  = PatternFill("solid", fgColor="FED7AA")   # light orange — manual IARD entry
HDR_FILL     = PatternFill("solid", fgColor="F1F5F9")   # pale grey   — column headers
SECT_FILL    = PatternFill("solid", fgColor="E2E8F0")   # light grey  — section dividers
FUND_FILL    = PatternFill("solid", fgColor="1E40AF")   # dark blue   — fund name banner
WARN_FILL    = PatternFill("solid", fgColor="FEF3C7")   # light amber — warning banner

CARTA_FONT   = Font(color="1E3A5F")
MANUAL_FONT  = Font(color="7C2D12", italic=True)
HDR_FONT     = Font(color="1E293B", bold=True)
WARN_FONT    = Font(bold=True, color="78350F")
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
# What the firm-level investor count is: partner records, so an investor in several funds can count once per fund.
# The HTML guide's LP_RECORDS_LABEL uses the same wording.
LP_RECORDS_LABEL = "LP records (an investor in several funds may count once per fund)"
INVESTOR_LIST_SHEET = "Investor List"
# The LP residency groups, named the same on Firm Overview, Investor List and in the HTML guide
# (its RESIDENCY map). NO_COUNTRY_LABEL is the group of LPs whose partner_country is empty.
RESIDENCY_LABELS = {"us": "US persons", "non_us": "Non-US persons", "no_country": NO_COUNTRY_LABEL}
RESIDENCY_ORDER = {key: i for i, key in enumerate(RESIDENCY_LABELS)}
# Item 5.F.(3) starts from the regulatory AUM of the funds organized outside the US: for a private fund adviser the
# clients are the funds, and most filers report this figure. The HTML template carries the same wording.
NON_US_RAUM_LABEL = "RAUM of funds organized outside the US"
NON_US_RAUM_TITLE = "Item 5.F.(3) — " + NON_US_RAUM_LABEL
ITEM_5C2_TITLE = "Item 5.C.(2) — Funds organized outside the US (% of clients)"
LOOK_THROUGH_TITLE = "Item 5.F.(3) — Investor look-through (Q16-style estimate)"
CONFIRM_AGAINST_LAST_YEAR = "Most filers report the fund-domicile figure; confirm it against last year's filing."
# Shown only when the own-fund check (Queries 7 and 8) did not run; when it ran, the "Your own funds, counted once"
# section says what was taken out.
DOUBLE_COUNT_NOTE = (
    "Carta does not mark feeders or funds that hold other funds of the same firm, so the figure may count some "
    "assets twice. Remove any your filing leaves out.")
OWN_FUNDS_CHECKED_NOTE = (
    "The own-fund check ran (Queries 7 and 8): assets held through your other funds are counted once.")
OWN_FUNDS_SHEET_POINTER = " Anything it found is on the Own Funds sheet."
OWN_FUNDS_NOTHING_REMOVED = "Own-fund check: nothing was removed from the firm figures."
# The HTML guide carries the same sentence.
OWN_FUNDS_EXPLAINED = (
    "Assets a fund holds through another of your funds are counted in that fund, so only the position is left out of "
    "the firm's regulatory AUM; the fund keeps its cash and unfunded commitments and stays in the filing. Each fund "
    "still shows its own assets in Schedule D. An LP record that is one of your own funds is left out of the investor "
    "counts, owners (Q13) and the Q16 look-through; its commitment counts toward Q14. Never added across currencies.")
OWN_FUNDS_MUTUAL_PAIRS = ("These funds hold each other, so neither is taken out; check them against the fund "
                          "documents: {names}.")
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
# {unconfirmed} and {total} are the counts of funds whose domicile answer is only the suggestion, and of all funds.
DOMICILE_UNCONFIRMED_WARNING = (
    "The domicile of {unconfirmed} of {total} funds is a suggestion, not confirmed (from fund names, reporting "
    "currency, legal structure and feeders found in the ledger). Confirm each fund's domicile before filing.")
LOOK_THROUGH_NOTE = (
    "An estimate of the non-US share held through each fund's investors, as Schedule D Question 16 asks per fund. "
    "It can differ from the figure above; agree the method with your compliance team.")
# Carta does not record whether a fund's assets are managed with discretion, so Item 5.F's
# non-discretionary figure is fixed at 0. The HTML template carries the same wording.
NON_DISCRETIONARY_ASSUMPTION = "assumed; Carta does not track discretion"

# An exempt reporting adviser (ERA) does not complete Item 5, so the ERA files carry no regulatory
# AUM, 5.D, 5.F, 5.F.(3) or asset composition. The data file's `adviser_type` is "era" for one; absent
# or anything else is a registered adviser. The HTML template's ERA_BANNER carries the same wording.
ERA_BANNER = ("Exempt reporting advisers do not complete Item 5; this guide covers Schedule D 7.B.(1) "
              "per fund (Q1, Q8, Q10, Q11, Q13, Q14, Q15, Q16, Q26)")
GP_SHARE_NOTE = NOTE_Q14  # the Q14 row of schedule_d_answers.py; the HTML template carries a copy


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
RAUM_UNCHANGED_NOTE = "Item 5.F.(2) regulatory AUM is gross assets + uncalled (unfunded) commitments whichever Q11 method you choose."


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


def q11_column_header(method, alternative=False, unconfirmed=False):
    """A column header of the Q11 per-fund table, whose title already says Q11 gross asset value."""
    if alternative:
        return f"{Q11_COLUMN_LABELS[method]} (alternative)"
    return Q11_COLUMN_LABELS[method] + (f" ({METHOD_NOT_CONFIRMED})" if unconfirmed else "")


def q11_note(fund):
    """The caveat for a fund whose gross + uncalled figure is unknown but whose gross assets are known."""
    figures = q11_figures(fund)
    if figures[GROSS_PLUS_UNCALLED] is None and figures[GROSS_ONLY] is not None:
        return UNCALLED_UNKNOWN_NOTE
    return ""


# Funds with no NAV for the reporting date: a registered adviser still counts them as Item 5.F accounts and
# Item 5.D clients; an ERA still needs a Schedule D 7.B.(1) section for each. The HTML template's noNavNote
# builds the same two sentences.
def no_nav_note(funds, era=False):
    """Warning for funds with no NAV at the reporting date, or None when every fund has one."""
    missing = sum(1 for f in funds if f.get("net_asset_value") in (None, ""))
    if not missing:
        return None
    one = missing == 1
    if era:
        return (f"{missing} of {len(funds)} funds {'has' if one else 'have'} no NAV for the reporting date. "
                f"{'It still needs' if one else 'They still need'} a Schedule D 7.B.(1) section; "
                f"remove any your firm does not advise.")
    return (f"{missing} of {len(funds)} funds {'has' if one else 'have'} no NAV for the reporting date. "
            f"{'It still counts' if one else 'They still count'} as {'an account' if one else 'accounts'} in Item 5.F "
            f"and {'a client' if one else 'clients'} in Item 5.D; remove any your firm does not advise.")


# Amounts that sum across funds, rolled up within one currency.
ROLLUP_KEYS = [
    "regulatory_aum", "total_active_fmv",
    "fair_market_value", "cash", "other_assets", "total_gross_assets", "unfunded_commitments",
    "total_borrowings_outstanding", "other_liabilities", "net_asset_value",
    "fmv_exchange_traded_equity", "fmv_private_equity",
    "fmv_pooled_investment_vehicles", "fmv_options_and_warrants",
    "fmv_digital_assets", "fmv_other_alternatives",
]


# The Firm Overview balance sheet, from gross assets down to NAV: (label, amount, note).
# `amount` is a rollup key, or "net_assets" / "difference" for the two computed lines. The HTML
# guide's "Balance Sheet Components" table shows the same labels and notes; a test compares them.
BALANCE_SHEET_ROWS = [
    ("Fair Market Value (FMV)",          "fair_market_value",            "Accounts 1100+1101"),
    ("Cash & cash equivalents",          "cash",                         "Accounts 1000–1099"),
    ("Other assets",                     "other_assets",                 "Accounts 1102–1899"),
    ("Total Gross Assets",               "total_gross_assets",           ""),
    ("+ Unfunded commitments",           "unfunded_commitments",         "Commitment − contributions"),
    ("= Regulatory AUM",                 "regulatory_aum",               ""),
    ("− Borrowings (LOC outstanding)",   "total_borrowings_outstanding", "Accounts 2000–2099 (negated)"),
    ("− Other liabilities",              "other_liabilities",            "Accounts 2100–2999 (negated). Not part of regulatory AUM"),
    ("= Net assets per balance sheet",   "net_assets",                   "Gross assets − borrowings − other liabilities"),
    ("Total NAV",                        "net_asset_value",              "From NAV calculations"),
    ("Difference",                       "difference",                   "Net assets per balance sheet − Total NAV. Ask your fund admin if it is large"),
]


# Between "+ Unfunded commitments" and "= Regulatory AUM" when the own-fund check took assets out of the firm figure.
HELD_THROUGH_OTHER_FUNDS_ROW = ("− Held through your other funds", "raum_excluded",
                                "Positions held through another of your funds, counted there")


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
        # Only the part held in a fund also outside the US leaves this figure: the other fund counts it.
        r["non_us_regulatory_aum"] = sum((f.get("regulatory_aum") or 0) - (f.get("raum_excluded_outside_us") or 0)
                                         for f in outside)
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
        "unconfirmed": sum(1 for f in flagged if not domicile_confirmed(f.get("domicile_source"))),
        "pct": non_us / len(funds) * 100 if complete else None,
    }


def domicile_basis_note(dom):
    """The sentence under the 5.F.(3) figure about how far the domicile answers are confirmed, or None."""
    if not dom["complete"]:
        return DOMICILE_MISSING_WARNING
    if dom["unconfirmed"]:
        return DOMICILE_UNCONFIRMED_WARNING.format(unconfirmed=dom["unconfirmed"], total=dom["total"])
    return None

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
    return carta_number(ws, row, col, v, money_format(currency), digits=0)

def carta_pct(ws, row, col, v):
    """`v` is in percent points (24.3 for 24.3%); the cell stores the fraction."""
    return carta_number(ws, row, col, v, PCT_FORMAT, scale=100, digits=6)

def carta_count(ws, row, col, v, number_format=COUNT_FORMAT):
    return carta_number(ws, row, col, v, number_format, digits=0)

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

def kv(ws, row, label, value, is_carta=True, val_col=2):
    ws.cell(row=row, column=1, value=label).font = BOLD
    if is_carta:
        carta(ws, row, val_col, value)
    else:
        manual(ws, row, val_col)


# ── Sheet builders ───────────────────────────────────────────────────────────

def build_legend(wb, firm_name, reporting_date, has_investor_list, era=False, has_checks=False):
    ws = wb.create_sheet("Legend")
    set_widths(ws, [6, 30, 60])

    ws.cell(row=1, column=1, value=f"{firm_name} — Form ADV Part 1A Filing Reference").font = Font(bold=True, size=14)
    ws.cell(row=2, column=1, value=f"Reporting date: {reporting_date}").font = ITALIC

    ws.cell(row=4, column=1, value="Colour key").font = BOLD
    for row, fill, font, label, desc in [
        (5, None,        CARTA_FONT,  "Carta-sourced",     "Value computed from Carta, shown in blue text. Safe to enter directly in IARD."),
        (6, MANUAL_FILL, MANUAL_FONT, "Manual IARD entry", "Not available from Carta. Must be entered in the IARD web portal."),
    ]:
        c = ws.cell(row=row, column=2, value=label)
        if fill:
            c.fill = fill
        c.font = font
        ws.cell(row=row, column=3, value=desc)

    ws.cell(row=8, column=1, value="Sheets").font = BOLD
    if era:
        sheets = [
            ("Firm Overview",         "Schedule D §7.B.(1) per fund — Q11 gross asset value, Q13 beneficial owners, Q14 share owned by the adviser, Q16 non-US share"),
            ("Per-Fund Detail",       "Schedule D §7.B.(1) — balance sheet, NAV, capital activity, investor counts per fund"),
            ("Investor Demographics", "US vs. non-US breakdown and entity type breakdown per fund"),
            ("Manual Fields",         "All fields requiring manual IARD entry, organized by ADV item"),
        ]
    else:
        sheets = [
            ("Firm Overview",         "Items 5.C.(2), 5.D and 5.F — regulatory AUM, RAUM of funds organized outside the US (5.F.(3)) with the investor look-through beside it, and the balance sheet down to NAV"),
            ("Per-Fund Detail",       "Schedule D §7.B.(1) — balance sheet, NAV, capital activity, investor counts per fund"),
            ("Investor Demographics", "US vs. non-US breakdown and entity type breakdown per fund"),
        ]
        if has_investor_list:
            sheets.append((INVESTOR_LIST_SHEET, "Item 5.F.(3) — each LP with its country on file, US / non-US group and LP NAV"))
        sheets += [
            ("Asset Composition",     "Schedule D §5.K.(1) — FMV by asset class"),
            ("Manual Fields",         "All fields requiring manual IARD entry, organized by ADV item"),
        ]
    if has_checks:
        sheets.insert(1, (DATA_CHECKS_SHEET, "Warnings to look at before filing, and each fund's positions against its ledger value"))
    for i, (name, desc) in enumerate(sheets, 9):
        ws.cell(row=i, column=2, value=name).font = BOLD
        ws.cell(row=i, column=3, value=desc)

    ws.cell(row=16, column=1, value="Data caveats").font = Font(bold=True, color="B45309")
    if era:
        caveats = [
            ERA_BANNER + ".",
            GP_SHARE_NOTE,
            "Q16 is the non-US share of LP NAV, a look-through by each investor's country on file, and is approximate.",
            "Investor counts: 'point-in-time' = as of reporting date. 'Snapshot' = current state; verify against subscription register.",
            "Legal fund names may differ from display names in Carta. Always verify against fund formation documents.",
            "Fund type classification is derived from investment_strategy_code — confirm legal classification with counsel.",
            "Each fund's amounts are in that fund's reporting currency. Carta does not convert currencies: firm-level amounts are subtotals per currency, never one cross-currency total.",
        ]
    else:
        caveats = [
            f"{NON_US_RAUM_TITLE}: for a private fund adviser the clients are the funds, so this is the regulatory AUM of the funds organized outside the US. The data access this filing uses cannot read fund domicile, so each fund's answer comes from you or is a suggestion marked unconfirmed. {CONFIRM_AGAINST_LAST_YEAR}",
            f"{LOOK_THROUGH_TITLE}: the non-US share held through each fund's investors, by their country on file. It is approximate and can differ from the figure you file; agree the method with your compliance team.",
            "Investor counts: 'point-in-time' = as of reporting date. 'Snapshot' = current state; verify against subscription register.",
            "Legal fund names may differ from display names in Carta. Always verify against fund formation documents.",
            "Fund type classification is derived from investment_strategy_code — confirm legal classification with counsel.",
            "Regulatory AUM = Gross Assets + Unfunded Commitments (balance sheet method, per SEC instructions for private fund advisers).",
            "Each fund's amounts are in that fund's reporting currency. Carta does not convert currencies: firm-level amounts are subtotals per currency, never one cross-currency total.",
        ]
    for i, text in enumerate(caveats, 17):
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
             "total": r.get("total_lp_nav"), "us": r.get("us_lp_nav"),
             "non_us": r.get("non_us_lp_nav"), "no_country": r.get("no_country_lp_nav"),
             "pct": r.get("pct_non_us_lp_nav")}
            for r in lp_nav_by_currency or []]
    for r in rows:
        # Both shares are over LPs with a country on file, so they add to 100%.
        r["pct_us"] = None if r["pct"] is None else 100 - float(r["pct"])
    rows.sort(key=lambda r: currency_sort_key(r["currency"]))
    return rows


def build_firm_overview(wb, rollups, funds, demos, firm_aggregates, lp_nav_by_currency, method=GROSS_PLUS_UNCALLED,
                        own_funds_checked=False, own_funds_sheet=False, unconfirmed=False):
    ws = wb.create_sheet("Firm Overview")
    set_widths(ws, [42, 22, 22, 44, 22, 22, 22])

    fund_count = len(funds)
    mixed = len(rollups) > 1
    row = 1

    no_nav = no_nav_note(funds)
    if no_nav:
        warn_banner(ws, row, no_nav)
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

    # Item 5.F — one block per currency; a single block when all funds share one.
    for r in rollups:
        cur = r["currency"]
        title = "Item 5.F — Regulatory AUM"
        title += currency_suffix(cur, mixed)
        sect(ws, row, title, 4); row += 1
        hdr(ws, row, ["Item", "Amount", "# Accounts", "Notes"]); row += 1
        for label, amt, accts, note in [
            ("Discretionary regulatory AUM",  r["regulatory_aum"], r["fund_count"], None),
            ("Non-discretionary AUM",          0,                  0,               NON_DISCRETIONARY_ASSUMPTION),
            ("Total regulatory AUM",           r["regulatory_aum"], r["fund_count"], None),
        ]:
            ws.cell(row=row, column=1, value=label).font = BOLD
            carta_money(ws, row, 2, amt, cur); carta_count(ws, row, 3, accts)
            if note:
                ws.cell(row=row, column=4, value=note).font = ITALIC
            row += 1
        if r["raum_excluded"]:
            ws.cell(row=row, column=1, value="Before leaving out your own funds").font = ITALIC
            carta_money(ws, row, 2, r["raum_before_exclusion"], cur)
            ws.cell(row=row, column=4, value=f"{currency_label(cur)} {r['raum_excluded']:,.0f} is held through other funds "
                    f"of yours{f'; see the {OWN_FUNDS_SHEET} sheet' if own_funds_sheet else ''}.").font = ITALIC
            row += 1
        row += 1

    row = build_q11_table(ws, row, funds, method, unconfirmed)

    # Item 5.D
    sect(ws, row, "Item 5.D — Client Types", 4); row += 1
    kv(ws, row, "Client type",         "Pooled Investment Vehicles");  row += 1
    ws.cell(row=row, column=1, value="Number of clients").font = BOLD
    carta_count(ws, row, 2, fund_count, FUND_COUNT_FORMAT); row += 1
    if lp_agg.get("total_lp") is not None:
        ws.cell(row=row, column=1, value=f"Total {LP_RECORDS_LABEL}").font = BOLD
        carta_count(ws, row, 2, lp_agg["total_lp"]); row += 1

    row += 1
    # Item 5.F.(3), starting from the funds organized outside the US (what most filers report).
    dom = domicile_summary(funds)
    sect(ws, row, NON_US_RAUM_TITLE, 4); row += 1
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
    ws.cell(row=row, column=1, value=CONFIRM_AGAINST_LAST_YEAR).font = BOLD; row += 1
    basis = domicile_basis_note(dom)
    if basis:
        warn_banner(ws, row, basis); row += 1
    hdr(ws, row, ["Item", "Amount", "# Funds", "Notes"]); row += 1
    for r in rollups:
        cur = r["currency"]
        suffix = currency_suffix(cur, mixed)
        ws.cell(row=row, column=1, value=NON_US_RAUM_LABEL + suffix).font = BOLD
        if dom["complete"]:
            carta_money(ws, row, 2, r["non_us_regulatory_aum"], cur); carta_count(ws, row, 3, r["non_us_fund_count"])
            if dom["unconfirmed"]:
                ws.cell(row=row, column=4, value=SUGGESTION_LABEL).font = ITALIC
        else:
            carta_count(ws, row, 2, None); carta_count(ws, row, 3, None)
        row += 1
        ws.cell(row=row, column=1, value=all_funds_raum_label(cur) + (suffix if not cur else "")).font = BOLD
        carta_money(ws, row, 2, r["regulatory_aum"], cur); carta_count(ws, row, 3, r["fund_count"])
        row += 1
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
    note = (OWN_FUNDS_CHECKED_NOTE + (OWN_FUNDS_SHEET_POINTER if own_funds_sheet else "")) if own_funds_checked else DOUBLE_COUNT_NOTE
    ws.cell(row=row, column=1, value=note).font = ITALIC
    row += 2

    sect(ws, row, ITEM_5C2_TITLE, 4); row += 1
    ws.cell(row=row, column=1, value=FUNDS_OUTSIDE_US_LABEL).font = BOLD
    carta_count(ws, row, 2, dom["non_us"] if dom["complete"] else None)
    carta_pct(ws, row, 3, dom["pct"])
    ws.cell(row=row, column=4, value=f"out of {dom['total']} funds ({EACH_FUND_IS_ONE_CLIENT})").font = ITALIC
    row += 2

    # The investor look-through, beside it.
    sect(ws, row, LOOK_THROUGH_TITLE, 4); row += 1
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
    ws.cell(row=row, column=1, value=LOOK_THROUGH_NOTE).font = ITALIC; row += 1
    hdr(ws, row, ["", "LP records", "% of LP records", "Approx. % of LP NAV"]); row += 1

    us_lp      = lp_agg["us_lp"]
    non_us_lp  = lp_agg["non_us_lp"]
    no_country = lp_agg["no_country"]
    known      = us_lp + non_us_lp

    nav_rows = _nav_rows(lp_nav_by_currency)
    def nav_share(key):
        """One currency with nothing to label: a real percentage. Otherwise the cell is a note (text)."""
        if len(nav_rows) == 1 and not mixed:
            return nav_rows[0][key]
        if len(nav_rows) == 1:
            n = nav_rows[0]
            return fmt_pct(n[key]) + currency_suffix(n["currency"], mixed)
        if nav_rows:
            return "See per-currency NAV below"
        return None

    for label, count, pct_c, pct_n in [
        (RESIDENCY_LABELS["us"],         us_lp,      us_lp / known * 100 if known else None,      nav_share("pct_us")),
        (RESIDENCY_LABELS["non_us"],     non_us_lp,  non_us_lp / known * 100 if known else None,  nav_share("pct")),
        (RESIDENCY_LABELS["no_country"], no_country, None, None),
    ]:
        ws.cell(row=row, column=1, value=label).font = BOLD
        carta_count(ws, row, 2, count); carta_pct(ws, row, 3, pct_c)
        if isinstance(pct_n, str):
            carta(ws, row, 4, pct_n).alignment = RIGHT
        else:
            carta_pct(ws, row, 4, pct_n)
        row += 1

    row += 1
    sect(ws, row, "Item 5.F.(3) — Investor look-through: LP NAV by currency", 7); row += 1
    hdr(ws, row, ["Currency", "Total LP NAV", "US LP NAV", "Non-US LP NAV",
                  NO_COUNTRY_LABEL, "% of LP NAV (non-US)", "% of LP NAV (US)"]); row += 1
    if nav_rows:
        for n in nav_rows:
            ws.cell(row=row, column=1, value=currency_label(n["currency"])).font = BOLD
            for col, key in enumerate(["total", "us", "non_us", "no_country"], 2):
                carta_money(ws, row, col, n[key], n["currency"])
            carta_pct(ws, row, 6, n["pct"]); carta_pct(ws, row, 7, n["pct_us"]); row += 1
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

    ws.cell(row=row + 1, column=1,
        value="⚠ The investor look-through is approximate; see the Legend.").font = ITALIC
    row += 3

    # Balance sheet: one block per currency, from gross assets down to NAV.
    for r in rollups:
        cur = r["currency"]
        amounts = balance_sheet_amounts(r)
        sect(ws, row, "Balance Sheet Components" + currency_suffix(cur, mixed), 4); row += 1
        hdr(ws, row, ["Component", "Amount", "", "Notes"]); row += 1
        for label, key, note in balance_sheet_rows(r):
            ws.cell(row=row, column=1, value=label).font = BOLD
            carta_money(ws, row, 2, amounts[key], cur)
            if note:
                ws.cell(row=row, column=4, value=note).font = ITALIC
            row += 1
        row += 1


def q14_for(data, fund):
    """The Q14 answer schedule_d_answers.py wrote for the fund (display, extra_note, value), or an empty dict."""
    block = (data or {}).get("schedule_d_answers") or {}
    return (block.get("q14_by_fund") or {}).get(fund.get("fund_uuid")) or {}


def build_era_firm_overview(wb, rollups, funds, demos, method=GROSS_PLUS_UNCALLED, data=None):
    """Firm Overview for an exempt reporting adviser: no Item 5 content, one Schedule D 7.B.(1) row per fund."""
    ws = wb.create_sheet("Firm Overview")
    set_widths(ws, [42, 26, 26, 22, 26, 22])
    row = 1
    sect(ws, row, ERA_BANNER, 6); row += 2

    no_nav = no_nav_note(funds, era=True)
    if no_nav:
        warn_banner(ws, row, no_nav, 6)
        row += 2
    if len(rollups) > 1:
        warn_banner(ws, row, MIXED_CURRENCY_NOTE, 6)
        row += 2

    headline, other = q11_columns(method)
    sect(ws, row, "Schedule D §7.B.(1) — per private fund", 6); row += 1
    hdr(ws, row, ["Fund", q11_header(headline, unconfirmed=method_not_confirmed(data)), q11_header(other, True), "Q13 Beneficial owners",
                  "Q14 % owned by the adviser and related persons", "Q16 % non-US (LP NAV)"]); row += 1
    for f in funds:
        d = demos.get(f.get("fund_uuid"), {}) if f.get("fund_uuid") else {}
        cur = norm_currency(f.get("reporting_currency"))
        figures = q11_figures(f)
        ws.cell(row=row, column=1, value=f.get("fund_name", "—")).font = BOLD
        carta_money(ws, row, 2, figures[headline], cur)
        carta_money(ws, row, 3, figures[other], cur)
        carta_count(ws, row, 4, f.get("total_beneficial_owners"))
        q14 = q14_for(data, f)
        carta(ws, row, 5, q14.get("display", "—")).alignment = RIGHT
        carta_pct(ws, row, 6, d.get("pct_non_us_lp_nav"))
        row += 1
    row += 1
    unknown = sum(1 for f in funds if q11_note(f))
    if unknown:
        ws.cell(row=row, column=1, value="⚠ " + UNCALLED_UNKNOWN_NOTE + f" ({unknown} of {len(funds)} funds)").font = ITALIC
        row += 1
    ws.cell(row=row, column=1, value="⚠ " + GP_SHARE_NOTE).font = ITALIC
    row += 1
    for f in funds:
        extra = q14_for(data, f).get("extra_note")
        if extra:
            ws.cell(row=row, column=1, value=f"⚠ {f.get('fund_name', '—')}: Q14. {extra}").font = ITALIC
            row += 1
    ws.cell(row=row, column=1,
        value="⚠ Q16 excludes investors with no country on file from the share; Q13 counts partner records per fund.").font = ITALIC
    write_private_fund_assets(ws, row + 2, data or {}, 6)


def write_answers(ws, row, data, fund):
    """One fund's Schedule D 7.B.(1) Q2, Q3, Q6, Q8, Q14, Q15, Q23 and Q26 rows, as schedule_d_answers.py wrote them.
    Returns the next free row; nothing is written when the data file has none for the fund."""
    block = data.get("schedule_d_answers") or {}
    rows = (block.get("by_fund") or {}).get(fund.get("fund_uuid"))
    if not rows:
        return row
    sect(ws, row, block.get("title", ""), 5); row += 1
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)
    ws.cell(row=row, column=1, value=block.get("sub", "")).font = ITALIC; row += 1
    hdr(ws, row, ["Question", "Carta's answer", "Status", "Source", "Notes"]); row += 1
    for r in rows:
        ws.cell(row=row, column=1, value=f"{r['q']} {r['label']}").font = BOLD
        if r["status_kind"] == "manual":
            manual(ws, row, 2, r["display"])
        elif r.get("percent") is not None:
            carta_pct(ws, row, 2, r["percent"])
        else:
            carta(ws, row, 2, r["display"])
        ws.cell(row=row, column=3, value=r["status"])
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


def build_q11_table(wb_sheet, row, funds, method, unconfirmed=False):
    """Registered adviser: the Q11 gross asset value of each fund, headline method first, the other beside it.
    Each amount is in its own fund's currency and nothing is added across funds."""
    ws = wb_sheet
    headline, other = q11_columns(method)
    sect(ws, row, "Schedule D §7.B.(1) — " + Q11_TITLE + " per fund", 4); row += 1
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
    ws.cell(row=row, column=1, value=RAUM_UNCHANGED_NOTE).font = ITALIC; row += 1
    hdr(ws, row, ["Fund", q11_column_header(headline, unconfirmed=unconfirmed), q11_column_header(other, True), "Notes"]); row += 1
    for f in funds:
        cur = norm_currency(f.get("reporting_currency"))
        figures = q11_figures(f)
        ws.cell(row=row, column=1, value=f.get("fund_name", "—")).font = BOLD
        carta_money(ws, row, 2, figures[headline], cur)
        carta_money(ws, row, 3, figures[other], cur)
        ws.cell(row=row, column=4, value=" ".join(x for x in (currency_label(cur), q11_note(f)) if x)).font = ITALIC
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


def build_per_fund_detail(wb, funds, demos=None, era=False, method=GROSS_PLUS_UNCALLED, data=None):
    ws = wb.create_sheet("Per-Fund Detail")
    set_widths(ws, [42, 22, 22, 22, 50])

    row = 1
    for f in funds:
        cur = norm_currency(f.get("reporting_currency"))
        # Fund banner
        banner(ws, row, 5, f"▸ {f.get('fund_name', '—')}", FUND_FILL, Font(bold=True, color="FFFFFF", size=12)); row += 1

        # Identification
        sect(ws, row, "Identification (Schedule D §7.B.(1))", 5); row += 1
        for label, val, is_carta in [
            ("Legal fund name (verify vs. Carta display name)",  f.get("fund_name"),                  True),
            ("Private Fund ID Number",                           None,                                 False),
            ("Fund type classification",                         f.get("fund_type_classification"),    True),
            ("Investment strategy code (Carta)",                 f.get("investment_strategy_code"),    True),
            ("Legal structure",                                  f.get("legal_structure"),              True),
            ("Reporting currency",                               currency_label(cur),                  True),
            *([] if era else [(DOMICILE_FIELD_LABEL,            domicile_cell(f),                     True)]),
            ("Formation date",                                   parse_iso_date(f.get("formation_date")) or fmt_val(f.get("formation_date")), True),
            ("Fiscal year end month",                            None,                                 False),
            ("Open to new investors? (Y/N)",                     None,                                 False),
            ("3(c)(1) or 3(c)(7) exemption?",                   None,                                 False),
            ("Form D file number (021- from SEC EDGAR)",         None,                                 False),
            ("Minimum investment amount",                        None,                                 False),
        ]:
            is_date = isinstance(val, datetime)
            kv(ws, row, label, val if is_date else fmt_val(val), is_carta=is_carta)
            if is_date:
                value_cell = ws.cell(row=row, column=2)
                value_cell.number_format = DATE_FORMAT
                value_cell.alignment = Alignment(horizontal="left")
            row += 1

        # Balance sheet
        sect(ws, row, "Balance Sheet" if era else "Balance Sheet & Regulatory AUM", 5); row += 1
        hdr(ws, row, ["Field", "Amount", "", "", ""]); row += 1
        headline, other = q11_columns(method)
        figures = q11_figures(f)
        for label, key in [
            ("Fair market value (cost + unrealized G/L)",  "fair_market_value"),
            ("Cash",                                        "cash"),
            ("Other assets",                                "other_assets"),
            ("Total gross assets",                          "total_gross_assets"),
            ("Total borrowings outstanding",                "total_borrowings_outstanding"),
            ("Unfunded commitments",                    "unfunded_commitments"),
            *([] if era else [("Regulatory AUM (gross assets + unfunded)", "regulatory_aum")]),
            ("Net asset value (NAV)",                       "net_asset_value"),
            ("LP NAV",                                      "lp_nav"),
            ("GP NAV",                                      "gp_nav"),
        ]:
            ws.cell(row=row, column=1, value=label).font = BOLD
            carta_money(ws, row, 2, f.get(key), cur); row += 1
        for label, value in ((q11_header(headline, unconfirmed=method_not_confirmed(data)), figures[headline]),
                             (q11_header(other, True), figures[other])):
            ws.cell(row=row, column=1, value=label).font = BOLD
            carta_money(ws, row, 2, value, cur); row += 1
        note = q11_note(f)
        if note:
            ws.cell(row=row, column=1, value="⚠ " + note).font = ITALIC; row += 1
        if not era:
            ws.cell(row=row, column=1, value="⚠ " + RAUM_UNCHANGED_NOTE).font = ITALIC; row += 1

        # Investor counts
        sect(ws, row, "Beneficial Owners (Q.13)", 5); row += 1
        for label, key in [
            ("LP investors",          "beneficial_owners_lp"),
            ("GP investors",          "beneficial_owners_gp"),
            ("Total beneficial owners", "total_beneficial_owners"),
        ]:
            ws.cell(row=row, column=1, value=label).font = BOLD
            carta_count(ws, row, 2, f.get(key)); row += 1
        if f.get("q13_note"):
            ws.cell(row=row, column=1, value="⚠ " + f["q13_note"]).font = ITALIC; row += 1
        pit = f.get("investor_count_is_point_in_time")
        ws.cell(row=row, column=1,
            value=f"Count basis: {'Point-in-time as of reporting date' if pit else '⚠ Current snapshot — verify against subscription register'}").font = ITALIC
        row += 1

        if era:
            d = (demos or {}).get(f.get("fund_uuid"), {}) if f.get("fund_uuid") else {}
            sect(ws, row, "Question 16 (Schedule D §7.B.(1))", 5); row += 1
            for label, key in [
                ("Q16 % non-US (LP NAV)",                                "pct_non_us_lp_nav"),
            ]:
                ws.cell(row=row, column=1, value=label).font = BOLD
                carta_pct(ws, row, 2, d.get(key)); row += 1

        row = write_answers(ws, row, data or {}, f)

        # Capital activity — annual
        sect(ws, row, "Capital Activity — Annual", 5); row += 1
        hdr(ws, row, ["", "Total", "LP", "GP", ""]); row += 1
        for label, tk, lk, gk in [
            ("Subscriptions",  "annual_subscriptions",  "annual_lp_subscriptions",  "annual_gp_subscriptions"),
            ("Distributions",  "annual_distributions",  "annual_lp_distributions",  "annual_gp_distributions"),
        ]:
            ws.cell(row=row, column=1, value=label).font = BOLD
            carta_money(ws, row, 2, f.get(tk), cur)
            carta_money(ws, row, 3, f.get(lk), cur)
            carta_money(ws, row, 4, f.get(gk), cur); row += 1

        # Capital activity — ITD
        sect(ws, row, "Capital Activity — Inception-to-Date", 5); row += 1
        hdr(ws, row, ["", "Total", "LP", "GP", ""]); row += 1
        for label, tk, lk, gk in [
            ("Contributions",     "contributions_since_inception", "lp_contributions_since_inception", "gp_contributions_since_inception"),
            ("Distributions",     "distributions_since_inception", "lp_distributions_since_inception", None),
            ("Committed capital", "total_committed_capital",       None,                               None),
        ]:
            ws.cell(row=row, column=1, value=label).font = BOLD
            carta_money(ws, row, 2, f.get(tk), cur)
            if lk: carta_money(ws, row, 3, f.get(lk), cur)
            if gk: carta_money(ws, row, 4, f.get(gk), cur)
            row += 1

        # Per-fund manual fields
        sect(ws, row, "Manual Fields — Enter in IARD", 5); row += 1
        for label in [
            "Auditor name, city, country, PCAOB registration #",
            "Custodian name and address",
            "Is custodian a related person? (Y/N)",
            "Frequency of asset valuation",
            "Who performs valuation (internal / third-party)?",
            "Side pocket arrangement? (Y/N)",
            "Gate on investor redemptions? (Y/N)",
            "Primary adviser for this fund? (Y/N)",
        ]:
            ws.cell(row=row, column=1, value=label).font = BOLD
            manual(ws, row, 2); row += 1

        row += 2  # spacer between funds


def build_investor_demographics(wb, funds, demos):
    ws = wb.create_sheet("Investor Demographics")
    hdr(ws, 1, [
        "Fund", "US LPs", "Non-US LPs", NO_COUNTRY_LABEL, "% Non-US (count)",
        "% Non-US (NAV)", "Individuals", "Corporate/LLC", "Trust/Foundation",
        "Pension/Retirement", "Fund Investors", "Uncategorized",
    ], col_widths=[36, 12, 12, 12, 16, 16, 14, 16, 18, 18, 14, 16])

    sect_row = 1
    ws.insert_rows(1)
    sect(ws, 1, "Schedule D §7.B.(1) — Questions 14–16: Investor Demographics (per fund)", 12)

    row = 3
    for f in funds:
        fund_uuid = f.get("fund_uuid")
        d = demos.get(fund_uuid, {}) if fund_uuid else {}
        ws.cell(row=row, column=1, value=f.get("fund_name", "—")).font = BOLD
        for col, key in enumerate([
            "us_lp_investors", "non_us_lp_investors", "lp_investors_no_country_on_file",
            "pct_non_us_lp_investors", "pct_non_us_lp_nav",
            "individual_investors", "corporate_investors", "trust_foundation_investors",
            "pension_plan_investors", "fund_investors", "uncategorized_investors",
        ], 2):
            val = d.get(key)
            if key.startswith("pct_"):
                carta_pct(ws, row, col, val)
            else:
                carta_count(ws, row, col, val)
        row += 1

    ws.cell(row=row + 1, column=1,
        value="⚠ Country detection is approximate. Partners with no country on file are excluded from the US/non-US %.").font = ITALIC


def build_investor_list(wb, lp_detail):
    """One row per LP per fund currency (Query 6), filterable. NAV stays in its own currency."""
    ws = wb.create_sheet(INVESTOR_LIST_SHEET)
    hdr(ws, 1, ["Currency", "Investor", "Country on file", "Residency", "LP NAV"],
        col_widths=[16, 40, 22, 20, 22])
    rows = sorted(lp_detail, key=lambda r: (
        currency_sort_key(norm_currency(r.get("reporting_currency"))),
        RESIDENCY_ORDER.get(r.get("residency"), len(RESIDENCY_ORDER)),
        -(to_number(r.get("lp_nav")) or 0), (r.get("partner_name") or "").casefold()))
    for row, r in enumerate(rows, 2):
        cur = norm_currency(r.get("reporting_currency"))
        carta(ws, row, 1, currency_label(cur))
        carta(ws, row, 2, fmt_val(r.get("partner_name")))
        carta(ws, row, 3, fmt_val(r.get("partner_country")))
        carta(ws, row, 4, RESIDENCY_LABELS.get(r.get("residency"), fmt_val(r.get("residency"))))
        carta_money(ws, row, 5, r.get("lp_nav"), cur)
    ws.auto_filter.ref = f"A1:E{len(rows) + 1}"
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
        ws.cell(row=row, column=1, value=" ".join(t for t in (OWN_FUNDS_NOTHING_REMOVED, pair_note) if t)).font = ITALIC
        row += 1
        for text in block.get("findings") or []:
            ws.cell(row=row, column=1, value="⚠ " + text).font = ITALIC
            row += 1
        return
    ws.cell(row=row, column=1, value=OWN_FUNDS_EXPLAINED).font = ITALIC
    row += 1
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
        sect(ws, row, "LP records that are your own funds (left out of counts and look-through)", 7); row += 1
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


ASSET_REMAINDER_NOTE = (
    'Categories come from the asset flags Carta holds for each position, and each position is counted in one category. '
    '"Not in a category" is total active FMV minus the six categories: zero when every position is in a category, '
    "and never shown below zero.")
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
        ws.cell(row=row, column=1, value=ASSET_REMAINDER_NOTE).font = ITALIC
        row += 1
        for check in (checks or {}).get("composition", {}).get("by_currency", []):
            if check["currency"] == cur:
                for text in (check["line"], check.get("held_line")):
                    if text:
                        ws.cell(row=row, column=1, value=text).font = ITALIC; row += 1
        row += 1


ERA_MANUAL_ROWS = [
    ("Item 1",    "Identifying information about the adviser (names, addresses, contacts, websites, books and records)", "IARD / internal"),
    ("Item 2.B",  "Basis for reporting as an exempt reporting adviser (venture capital or private fund adviser)",        "Internal legal"),
    ("Item 2.C",  "State securities authority notice filings",                                                            "Internal legal"),
    ("Item 3",    "Form of organization, fiscal year end, state or country of organization",                            "Formation documents"),
    ("Sched D 2.B", "Schedule D Section 2.B private fund assets for 203(m) advisers",                                    "Carta's figure is on the Firm Overview sheet; agree the method with your compliance team"),
    ("Item 6",    "Other business activities",                                                                           "Internal"),
    ("Item 7.A",  "Affiliated advisers and broker-dealers",                                                              "Internal legal"),
    ("Item 7.B",  "Private funds the adviser or a related person advises (Schedule D 7.B.(1) per fund)",               "Fund list from Carta"),
    ("Item 10",   "Control persons",                                                                                     "Ownership records"),
    ("Item 11",   "Disclosure information (regulatory / criminal history)",                                              "Compliance / legal"),
    ("Sched A/B/C", "Direct owners, executive officers and indirect owners of the adviser",                             "Cap table / ownership records"),
]


def has_data_checks(checks):
    """True when the data file's checks hold a warning or a reconciliation row, so the Data Checks sheet is worth building."""
    checks = checks or {}
    return bool(checks.get("warnings") or (checks.get("composition") or {}).get("funds"))


def build_data_checks(wb, checks):
    """Every warning in one list, then each fund's positions against its ledger value. Amounts stay in their own currency."""
    ws = wb.create_sheet(DATA_CHECKS_SHEET)
    hdr(ws, 1, [""], col_widths=[38, 16, 20, 20, 20, 24])
    sect(ws, 1, checks["title"], 6)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=6)
    ws.cell(row=2, column=1, value=checks["sub"]).font = ITALIC
    row = 4
    warnings = checks.get("warnings") or []
    if warnings:
        hdr(ws, row, ["Fund", "Currency", "Check"]); row += 1
        for w in warnings:
            ws.cell(row=row, column=1, value=w.get("fund_name") or "All funds").font = BOLD
            ws.cell(row=row, column=2, value=currency_label(norm_currency(w.get("currency"))) if w.get("fund_uuid") or w.get("currency") else "")
            ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=6)
            c = ws.cell(row=row, column=3, value=f"{w['headline']} {w['detail']}")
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


def build_manual_fields(wb, era=False):
    ws = wb.create_sheet("Manual Fields")
    hdr(ws, 1, ["ADV Item", "Field", "Where to Find It"], col_widths=[12, 48, 42])

    sect(ws, 1, "Fields That Must Be Entered Manually in IARD", 3)
    hdr(ws, 2, ["ADV Item", "Field", "Where to Find It"])

    row = 3
    sched_d = [
        ("§7.B.(1)", "Private Fund ID Number",                                    "Generate in IARD portal"),
        ("§7.B.(1)", "Legal fund name (verify vs. Carta display name)",           "Fund formation documents"),
        ("§7.B.(1)", "Primary adviser for this fund? (Y/N)",                     "Advisory agreement"),
        ("§7.B.(1)", "Other advisers / sub-advisers",                             "Fund documents"),
        ("§7.B.(1)", "Fiscal year end month",                                     "Fund documents"),
        ("§7.B.(1)", "Currently open to new investors? (Y/N)",                   "Internal"),
        ("§7.B.(1)", "Minimum investment amount",                                  "Subscription agreements"),
        ("§7.B.(1)", "Auditor name, city, country, PCAOB registration #",        "Audit engagement letter"),
        ("§7.B.(1)", "Frequency of asset valuation",                              "Fund documents / valuation policy"),
        ("§7.B.(1)", "Who performs valuation (internal / third-party)?",          "Valuation policy"),
        ("§7.B.(1)", "Is custodian a related person? (Y/N)",                     "Custody agreement"),
        ("§7.B.(1)", "Fund exemption: 3(c)(1) or 3(c)(7)?",                     "Fund formation documents"),
        ("§7.B.(1)", "Form D file number (021- from SEC EDGAR)",                 "SEC EDGAR"),
        *(("§7.B.(1)", field, where) for field, where in MANUAL_FIELDS),
        ("§7.B.(1)", "Side pocket arrangement? (Y/N)",                            "Fund documents"),
        ("§7.B.(1)", "Gate on investor redemptions? (Y/N)",                      "Fund documents"),
    ]
    registered = [
        ("5.A",      "Total number of employees (full-time + part-time)",        "Internal HR records"),
        ("5.B",      "Employees performing investment advisory functions",         "Internal HR records"),
        ("5.C",      "Types of compensation arrangements (checkboxes)",           "Advisory agreements / fund docs"),
        ("5.E",      "% of regulatory AUM using performance-based fees",          "Advisory agreements"),
        ("5.G",      "Types of advisory services provided (checkboxes)",          "Advisory agreements"),
        ("5.J",      "Sponsor wrap fee programs? (Y/N)",                          "Internal"),
        *sched_d,
        ("Item 6",   "Other business activities",                                 "Internal"),
        ("Item 7.A", "Affiliated advisers and broker-dealers",                    "Internal legal"),
        ("Item 8",   "Participation or interest in client transactions",          "Compliance records"),
        ("Item 9",   "Custodian name, address, sweep arrangements",               "Custody agreement"),
        ("Item 10",  "Control persons",                                            "Ownership records"),
        ("Item 11",  "Disclosure information (regulatory / criminal history)",    "Compliance / legal"),
        ("Sched A/B","Direct and indirect ownership of the adviser",              "Cap table / ownership records"),
    ]
    for item, field, source in (ERA_MANUAL_ROWS + sched_d if era else registered):
        ws.cell(row=row, column=1, value=item)
        c = ws.cell(row=row, column=2, value=field)
        c.fill = MANUAL_FILL; c.font = MANUAL_FONT
        ws.cell(row=row, column=3, value=source).font = ITALIC
        row += 1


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
    """The workbook holds figures and labels, never formulas. openpyxl turns any string starting with "=" into a
    formula, and a label such as "= Regulatory AUM" then shows #NAME? in Excel; a fund name typed as "=..." would
    run. Such a cell is stored as the text it holds."""
    for row in ws.iter_rows():
        for c in row:
            if c.data_type == "f":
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
            if isinstance(c, MergedCell) or not isinstance(c.value, str):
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
    funds            = sort_funds_by_amount(data.get("funds", []),
                                         "total_gross_assets" if era else "regulatory_aum")
    demos            = data.get("investor_demographics", {})
    firm_aggregates  = data.get("firm_aggregates")
    lp_nav_by_currency = data.get("lp_nav_by_currency")
    rollups          = rollup_by_currency(funds)

    message = no_ledger_data_message(funds, reporting_date)
    if message:
        print(f"ERROR: {message}", file=sys.stderr)
        sys.exit(2)

    wb = Workbook()
    wb.remove(wb.active)

    # An empty list is Query 6 with no rows: an Investor List tab with no investors.
    lp_detail = data.get("lp_detail")
    has_investor_list = isinstance(lp_detail, list) and not era
    checks = data.get("checks")
    build_legend(wb, firm_name, reporting_date, has_investor_list, era, has_data_checks(checks))
    if era:
        build_era_firm_overview(wb, rollups, funds, demos, method, data)
    else:
        build_firm_overview(wb, rollups, funds, demos, firm_aggregates, lp_nav_by_currency, method,
                            own_funds_checked=isinstance(data.get("own_funds"), dict),
                            own_funds_sheet=has_own_funds_sheet(data),
                            unconfirmed=method_not_confirmed(data))
    if has_data_checks(checks):
        build_data_checks(wb, checks)
    build_per_fund_detail(wb, funds, demos, era, method, data)
    build_investor_demographics(wb, funds, demos)
    if has_investor_list:
        build_investor_list(wb, lp_detail)
    if has_own_funds_sheet(data):
        build_own_funds(wb, data["own_funds"])
    if not era:
        build_asset_composition(wb, rollups, checks)
    build_manual_fields(wb, era)
    comparison = (data.get("prior_filing") or {}).get("comparison")
    if isinstance(comparison, dict) and comparison.get("funds"):
        build_prior_filing(wb, comparison)

    for ws in wb.worksheets:
        polish_sheet(ws)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    print(f"Saved: {out_path.resolve()}")


if __name__ == "__main__":
    main()
