# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""
report_processor.py — download, filter, transform, and preview cap table report JSON.

Usage:
    uv run report_processor.py --config <config.json> [--out <result.json>]

<config.json> holds the config below. The result goes to stdout; with --out it goes to that
file and stdout carries a short summary (shape: "Script Reference" in the carta-reporting SKILL.md).

Config JSON fields:
  download_url    str              S3 presigned URL
  sheets          list[str]|dict   Sheets to include (null = all except the data-quality
                                   sheets "Data Warnings" and "Defective Securities", which
                                   only a list or dict naming them includes, and which ignore
                                   the global transforms).
                                   List form: filter to named sheets, apply global transforms.
                                   Dict form: per-sheet config — each key is a sheet name,
                                   value is an object with any of: columns, filters, sort,
                                   formulas, aggregations, decimals. Per-sheet values override globals.
  columns         list[str]        Global columns to include, in order (null = all)
  filters         list             Global filter predicates (see below)
  sort            list             Global sort spec (see below)
  formulas        list             Global formula column definitions (see below)
  aggregations    object           Global summary or group-by aggregation (see below)
  label_overrides dict             Map raw string cell values → display names, applied to all
                                   string-typed columns across every sheet (e.g. {"CBU": "Phantom Units"}).
                                   Matching is exact and case-sensitive. Applied before filtering and column selection.
  decimals        dict             Decimal places to show per column header, 0 to 6
                                   (e.g. {"Ownership %": 4, "Shares": 0}). Set on number columns
                                   only, never on a pivot: each such output column carries
                                   "decimals"; every other header, one the sheet lacks included,
                                   is listed in stats.decimals_not_applied.
  preview         int              Return first N rows only per sheet (null = all rows)

Per-sheet dict example:
  {
    "download_url": "...",
    "sheets": {
      "Equity Grants":    {"columns": ["Grant ID", "Award Type"], "sort": [{"column": "Grant Date", "direction": "desc"}]},
      "Vesting Schedule": {"columns": ["Grant ID", "Vest Date", "Shares Vested"]}
    }
  }

Filter:
  {"column": "Vested %", "op": ">", "value": 0.5}
  {"column": "Share Class", "op": "in", "value": ["Class A", "Class B"]}
  ops: > < >= <= = != contains in
  `in` takes a list of values and keeps a row that `=` would keep for any one of them; every
  other op takes one value.

Sort:
  {"column": "Grant Date", "direction": "asc"}   # direction: asc | desc

Formulas:
  pct_of_total  {"name": "% of Total",   "op": "pct_of_total", "column": "Shares Issued"}
                Denominator is the sum of the rows in this file, not the company total. A
                share-class-scoped caller gets a scoped denominator -- label it accordingly.
  running_sum   {"name": "Running Total", "op": "running_sum",  "column": "Amount"}
  ratio         {"name": "Ratio",         "op": "ratio",        "numerator": "A", "denominator": "B"}
  delta         {"name": "Change",        "op": "delta",        "column": "Price"}

Aggregations:
  Summary row:
    {"type": "summary", "columns": {"Shares Issued": "sum", "Vested %": "avg"}}
  Group-by:
    {"type": "group_by", "group_by": "Stakeholder Name",
     "columns": {"Shares Issued": "sum", "Grant Count": "count"}}
  Supported ops: sum avg min max count
  Summary table (the group, pivot and totals a Carta custom report keeps; see apply_summary_table):
    {"type": "summary_table", "rows": ["Share Class", "Vesting Schedule"],
     "values": [{"column": "Units", "fn": "sum"},
                {"column": "Units", "fn": "sum", "percent_of": "group", "name": "% of class"}],
     "totals": {"rows": true}, "subtotals": true}
    {"type": "summary_table", "rows": ["Vesting Schedule"], "pivot": "Threshold Value",
     "values": [{"column": "Units", "fn": "sum"}], "totals": {"rows": true, "columns": true}}

Output JSON: {"data", "stats", "warnings"} — the full shape is the Output block under
"Script Reference" in the carta-reporting SKILL.md.

  kept_row_count is the data rows in the result, before the preview cut: after grouping,
  without the totals rows an aggregation adds. displayed_row_count counts the displayed rows
  other than section headings and `_t` totals rows (a `summary` aggregation's Total row is
  counted; a `summary_table`'s subtotal and Total rows are not), so it is < kept_row_count
  exactly when a preview cut data rows.

  Each column dict may carry "hidden": true — set automatically by
  detect_hidden_columns() for technical identifier columns (ID-suffixed names,
  UUID/hash-shaped or email-shaped values) that carry no end-user meaning.
  Hidden columns are a display default only: they still appear in the output,
  are re-showable in the artifact's Columns panel, and are never dropped. A column the
  config names (in `columns`, as the group_by key, or in the aggregation columns) is
  un-hidden in the output.
"""

import argparse
import json
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path

# The plugin's shared lib/ sits above the skill; walk up so this runs standalone under `uv run`.
for _root in Path(__file__).resolve().parents:
    if (_root / "lib" / "report_rows.py").is_file() and (_root / "lib" / "report_numbers.py").is_file():
        sys.path.insert(0, str(_root / "lib"))
        break
from report_display import (  # noqa: E402
    DATA_QUALITY_SHEETS,
    NUMBER_TYPES,
    column_decimals,
    detect_hidden_columns,
    normalize_columns,
)
from report_hosts import DOWNLOAD_TIMEOUT_SECONDS, check_download_url  # noqa: E402
from report_numbers import parse_fraction, parse_number  # noqa: E402
from report_rows import is_structural, relabel_structural  # noqa: E402
from report_summary import SUMMARY_TABLE, summary_value_header  # noqa: E402


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _parse_numeric(val):
    return parse_number(val)


def _numeric_parser(ctype):
    """The reader for a column's cells, report_numbers.parse_fraction for every number column:
    percentage columns hold fractions, and a "46.81%" cell is a fraction in any column.
    Filters, sorts, formulas and aggregations all use it."""
    return parse_fraction


# The engine's parseDate (skills/carta-reporting/assets/artifact_engine.html) reads the same formats; change them together.
def _parse_date(val):
    if val is None:
        return None
    text = str(val).strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d", "%b %d, %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(text, fmt)
        except (ValueError, TypeError):
            continue
    # ISO-8601 timestamps ("2024-03-01T00:00:00Z"): compare by calendar day.
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return datetime(parsed.year, parsed.month, parsed.day)


def _col_map(columns):
    return {col["name"]: i for i, col in enumerate(columns)}


# ---------------------------------------------------------------------------
# Download
# ---------------------------------------------------------------------------

def download(url):
    import requests
    check_download_url(url)
    r = requests.get(url, timeout=DOWNLOAD_TIMEOUT_SECONDS)
    r.raise_for_status()
    return r.json()


# ---------------------------------------------------------------------------
# Filter
# ---------------------------------------------------------------------------

ORDERING_OPS = (">", "<", ">=", "<=")
LIST_OP = "in"
VALID_FILTER_OPS = ORDERING_OPS + ("=", "!=", "contains", LIST_OP)
ORDERED_TYPES = NUMBER_TYPES + ("date",)


def unknown_columns(spec, names):
    """Sorted names a filter or sort spec asks for that are not in `names`: those entries do nothing."""
    return sorted({e["column"] for e in spec or [] if "column" in e and e["column"] not in names})


def _equals_values(f):
    """The values a filter keeps rows equal to: the list of `in`, the one value of `=`, none for any other op."""
    if f["op"] == LIST_OP:
        return f["value"]
    return [f["value"]] if f["op"] == "=" else []


def _keeps(val, op, thr, ctype):
    """Whether a cell passes one filter. `in` passes when `=` passes for any value of its list."""
    if op == LIST_OP:
        return any(_keeps(val, "=", one, ctype) for one in thr)
    keep = True
    try:
        if ctype in NUMBER_TYPES:
            parse = _numeric_parser(ctype)
            v, t = parse(val), parse(thr)
            if v is None or t is None:
                keep = False
            elif op == ">":        keep = v > t
            elif op == "<":        keep = v < t
            elif op == ">=":       keep = v >= t
            elif op == "<=":       keep = v <= t
            elif op == "=":        keep = v == t
            elif op == "!=":       keep = v != t
            elif op == "contains": keep = str(thr).lower() in str(val).lower()
        elif ctype == "date":
            v, t = _parse_date(val), _parse_date(thr)
            if v is None or t is None:
                keep = False
            elif op == ">":        keep = v > t
            elif op == "<":        keep = v < t
            elif op == ">=":       keep = v >= t
            elif op == "<=":       keep = v <= t
            elif op == "=":        keep = v == t
            elif op == "!=":       keep = v != t
            elif op == "contains": keep = str(thr).lower() in str(val or "").lower()
        else:
            vs, ts = str(val or "").lower(), str(thr).lower()
            if op == "contains":   keep = ts in vs
            elif op == "=":        keep = vs == ts
            elif op == "!=":       keep = vs != ts
    except (ValueError, TypeError):
        keep = False
    return keep


def _make_filter_predicate(columns, filters):
    """Return a (predicate, unknown_filter_columns) pair for the given filter list.

    Raises ValueError on an unrecognized op. A silently-ignored op would leave
    every row kept, which reads as a successful filter that returned everything.
    """
    if not filters:
        return (lambda row: True), []
    idx_map  = _col_map(columns)
    type_map = {col["name"]: col["type"] for col in columns}

    for f in filters:
        missing = [k for k in ("column", "op", "value") if not isinstance(f, dict) or k not in f]
        if missing:
            raise ValueError(
                f"Filter {f!r} is missing {', '.join(missing)}. "
                'Each filter is {"column": ..., "op": ..., "value": ...}.'
            )

    bad_ops = sorted({f["op"] for f in filters if f["op"] not in VALID_FILTER_OPS})
    if bad_ops:
        raise ValueError(
            f"Unrecognized filter op(s): {', '.join(repr(o) for o in bad_ops)}. "
            f"Valid ops are: {', '.join(VALID_FILTER_OPS)}. "
            "Note equality is '=', not '=='."
        )

    for f in filters:
        takes_list = f["op"] == LIST_OP
        if takes_list != isinstance(f["value"], list) or (takes_list and not f["value"]):
            raise ValueError(
                f"Filter {f!r}: '{LIST_OP}' takes a list of one or more values, and no other op takes a list."
            )

    # A filter on a column the sheet does not have cannot be evaluated. Report it
    # rather than dropping it, so the caller can surface the typo.
    unknown_filter_columns = unknown_columns(filters, idx_map)

    def predicate(row):
        for f in filters:
            col_name = f["column"]
            if col_name not in idx_map:
                continue
            idx = idx_map[col_name]
            val = row[idx] if idx < len(row) else None
            if not _keeps(val, f["op"], f["value"], type_map.get(col_name, "string")):
                return False
        return True

    return predicate, unknown_filter_columns


def unsupported_filters(columns, filters):
    """Filters that cannot restrict anything: an ordering op on a text column.

    The predicate keeps every row for these, so a report run with one is not
    filtered on that column; the caller must say so."""
    type_map = {col["name"]: col.get("type") for col in columns}
    return [{"column": f["column"], "op": f["op"]} for f in filters or []
            if f["column"] in type_map and f["op"] in ORDERING_OPS
            and type_map[f["column"]] not in ORDERED_TYPES]


def apply_filters(columns, rows, filters):
    if not filters:
        return rows
    pred, _ = _make_filter_predicate(columns, filters)
    return [row for row in rows if pred(row)]


# ---------------------------------------------------------------------------
# Empty-row elimination
# ---------------------------------------------------------------------------

def drop_empty_rows(columns, rows):
    """Drop rows where every numeric/money/percentage/integer column is null or zero.

    Identity-type columns (text, string, etc.) are excluded from the check —
    a row is "empty" only when it carries no quantitative data. This removes
    placeholder security-type rows (e.g. Options, RSAs) that Carta emits even
    when the company has never issued that type.

    A row is kept if at least one value column is non-null and non-zero.
    Rows where ALL value columns are None, 0, "0", or "" are dropped.
    If the report has no value columns at all, no rows are dropped.
    """
    value_types = NUMBER_TYPES
    value_indices = [i for i, col in enumerate(columns) if col.get("type") in value_types]
    if not value_indices:
        return rows

    def _is_empty_value(v):
        if v is None or v == "" or v == "0":
            return True
        n = _parse_numeric(v)
        return n is not None and n == 0.0

    kept = []
    for row in rows:
        has_value = any(
            not _is_empty_value(row[i] if i < len(row) else None)
            for i in value_indices
        )
        if has_value:
            kept.append(row)
    return kept


# ---------------------------------------------------------------------------
# Column selection
# ---------------------------------------------------------------------------

def select_columns(columns, rows, column_names):
    """Returns (new_columns, new_rows, missing_column_names)."""
    if not column_names:
        return columns, rows, []

    idx_map = _col_map(columns)
    missing = [n for n in column_names if n not in idx_map]
    pairs   = [(columns[idx_map[n]], idx_map[n]) for n in column_names if n in idx_map]

    new_cols  = [c for c, _ in pairs]
    idxs      = [i for _, i in pairs]
    new_rows  = [[row[i] for i in idxs if i < len(row)] for row in rows]

    return new_cols, new_rows, missing


# ---------------------------------------------------------------------------
# Formulas
# ---------------------------------------------------------------------------

# Formulas that combine a column's values across rows, so they cannot run over amounts in several currencies.
CROSS_ROW_FORMULAS = ("pct_of_total", "running_sum", "delta")


def _cross_row_type(source_col):
    """The type of a running_sum or delta column: an amount stays an amount, so it keeps its currency."""
    return "money" if source_col.get("type") == "money" else "decimal"


def apply_formulas(columns, rows, formulas, mixed_currency_columns=()):
    """Returns (new_columns, new_rows, skipped_formula_names, mixed_currency_skips).

    A column built from one source column records its name as "source"; main() reads it to give a
    money formula column the currency of its source cells, then strips it from the output.

    A cross-row formula over a column in mixed_currency_columns is skipped; the columns
    skipped for that reason are mixed_currency_skips."""
    if not formulas:
        return columns, rows, [], []

    idx_map  = _col_map(columns)
    new_cols = list(columns)
    new_rows = [list(r) for r in rows]
    skipped  = []
    mixed_skips: list = []

    for f in formulas:
        op   = f.get("op")
        name = f.get("name", op)

        if op in CROSS_ROW_FORMULAS and f.get("column") in mixed_currency_columns:
            skipped.append(name)
            if f["column"] not in mixed_skips:
                mixed_skips.append(f["column"])

        elif op == "pct_of_total":
            src = f.get("column")
            if src not in idx_map:
                skipped.append(name)
                continue
            idx  = idx_map[src]
            parse = _numeric_parser(new_cols[idx].get("type"))
            vals = [(parse(r[idx]) if idx < len(r) else None) or 0.0 for r in new_rows]
            total = sum(vals) or 1.0
            new_cols.append({"name": name, "type": "percentage", "source": src})
            for r, v in zip(new_rows, vals):
                r.append(round(v / total, 6))

        elif op == "running_sum":
            src = f.get("column")
            if src not in idx_map:
                skipped.append(name)
                continue
            idx     = idx_map[src]
            running = 0.0
            parse   = _numeric_parser(new_cols[idx].get("type"))
            new_cols.append({"name": name, "type": _cross_row_type(new_cols[idx]), "source": src})
            for r in new_rows:
                running += (parse(r[idx]) if idx < len(r) else None) or 0.0
                r.append(round(running, 4))

        elif op == "ratio":
            num_col = f.get("numerator")
            den_col = f.get("denominator")
            if num_col not in idx_map or den_col not in idx_map:
                skipped.append(name)
                continue
            ni, di = idx_map[num_col], idx_map[den_col]
            parse_n = _numeric_parser(new_cols[ni].get("type"))
            parse_d = _numeric_parser(new_cols[di].get("type"))
            new_cols.append({"name": name, "type": "decimal"})
            for r in new_rows:
                n = parse_n(r[ni]) if ni < len(r) else None
                d = parse_d(r[di]) if di < len(r) else None
                r.append(round(n / d, 6) if n is not None and d else None)

        elif op == "delta":
            src = f.get("column")
            if src not in idx_map:
                skipped.append(name)
                continue
            idx  = idx_map[src]
            prev = None
            parse = _numeric_parser(new_cols[idx].get("type"))
            new_cols.append({"name": name, "type": _cross_row_type(new_cols[idx]), "source": src})
            for r in new_rows:
                curr = parse(r[idx]) if idx < len(r) else None
                r.append(round(curr - prev, 4) if curr is not None and prev is not None else None)
                prev = curr

        else:
            skipped.append(name)

        # Refresh idx_map after each formula adds a column
        idx_map = _col_map(new_cols)

    return new_cols, new_rows, skipped, mixed_skips


# ---------------------------------------------------------------------------
# Aggregations
# ---------------------------------------------------------------------------

def _agg_values(vals, op):
    nums = [v for v in vals if v is not None]
    if not nums and op != "count":
        return None
    if op == "sum":   return round(sum(nums), 4)
    if op == "avg":   return round(sum(nums) / len(nums), 4) if nums else None
    if op == "min":   return min(nums)
    if op == "max":   return max(nums)
    if op == "count": return len(nums)
    return None


def _agg_inputs(rows, idx, op, parse):
    """Cell values to aggregate. `count` counts non-empty cells of any type;
    every other op needs numbers, read with `parse` (the column's `_numeric_parser`)."""
    cells = [r[idx] for r in rows if idx < len(r)]
    if op == "count":
        return [c for c in cells if c not in (None, "")]
    return [parse(c) for c in cells]


def _currencies_of(row_ids, name, currencies):
    """{code: currency} over the cells of column `name` in the given rows that carry a currency."""
    found = {}
    for i in row_ids:
        cur = currencies[i].get(name)
        if cur:
            found[cur["code"]] = cur
    return found


# A summary table groups, pivots and totals rows exactly as a Carta custom report's summary does, so
# an answer built with one shows what a custom report's summary shows. Change them together.
SUMMARY_FNS = ("sum", "count")
PERCENT_BASES = ("total", "group")
SUMMARY_ORDERS = ("key_asc", "value_desc")
MAX_SUMMARY_ROWS = 2
BLANK_LABEL = "(blank)"
TOTAL_LABEL = "Total"


def check_summary_table(spec):
    """Raise ValueError for a summary table a custom report cannot hold, with the rule it breaks."""
    rows, values, totals = spec.get("rows"), spec.get("values"), spec.get("totals") or {}
    has_pivot = "pivot" in spec
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_SUMMARY_ROWS or len(set(rows)) != len(rows):
        raise ValueError("summary_table rows must name 1 or 2 different columns to group by")
    if not isinstance(values, list) or not values or not all(isinstance(v, dict) for v in values):
        raise ValueError('summary_table values must be a list like [{"column": ..., "fn": "sum"}]')
    for value in values:
        if value.get("fn") not in SUMMARY_FNS:
            raise ValueError(f"summary_table fn must be sum or count, not {value.get('fn')!r}")
        if "percent_of" in value and value["percent_of"] not in PERCENT_BASES:
            raise ValueError("summary_table percent_of must be total or group")
        if value.get("percent_of") == "group" and len(rows) < MAX_SUMMARY_ROWS:
            raise ValueError("percent_of group is a share of the first row column's group, so it needs two rows")
    if has_pivot and (len(values) != 1 or "percent_of" in values[0] or "name" in values[0]):
        raise ValueError("a pivot takes exactly one value, without percent_of or name: its columns are the pivot's values")
    if totals.get("columns") and not has_pivot:
        raise ValueError("totals.columns adds a Total column to a pivot, so it needs a pivot")
    if spec.get("subtotals") and len(rows) != MAX_SUMMARY_ROWS:
        raise ValueError("subtotals total each group of the first row column, so they need two rows")
    if spec.get("order", "key_asc") not in SUMMARY_ORDERS:
        raise ValueError("summary_table order must be key_asc or value_desc")


def groups_of(spec):
    """The columns a summary table groups by: its row columns, then its pivot."""
    return [*spec["rows"], *([spec["pivot"]] if "pivot" in spec else [])]


def _decimal_text(number):
    """A number as plain digits, without trailing zeros or an exponent: 12.50 is "12.5", 1E+2 is "100"."""
    text = format(Decimal(str(number)).normalize(), "f")
    return "0" if text == "-0" else text


class _SummaryColumn:
    """A column the summary table reads: its position, type, and how a cell reads as a group."""

    def __init__(self, index, ctype, symbol):
        self.index, self.type, self.symbol = index, ctype, symbol

    def cell(self, row):
        return row[self.index] if self.index < len(row) else None

    def group(self, row):
        cell = self.cell(row)
        if self.type in NUMBER_TYPES:
            return _numeric_parser(self.type)(cell)
        return None if cell in (None, "") else cell

    def number(self, row):
        """The cell as an amount to sum: a blank or unreadable cell adds nothing."""
        return _numeric_parser(self.type)(self.cell(row)) or 0

    def order(self, group):
        """Numbers sort as numbers, anything else as text without case, and blank sorts last."""
        if group is None:
            return (1, 0, "")
        if self.type in NUMBER_TYPES:
            return (0, group, "")
        return (0, 0, str(group).lower())

    def label(self, group):
        """A group as a row label or a pivot header; money carries the symbol of the currency its cells are in."""
        if group is None:
            return BLANK_LABEL
        if self.type == "money":
            return f"{self.symbol}{group:,.2f}"
        if self.type in NUMBER_TYPES:
            return _decimal_text(group)
        return str(group)


def apply_summary_table(columns, rows, spec, currencies, base_currency):
    """Group the rows by 1 or 2 columns, optionally pivot one column into columns, and sum or count.

    spec: {"rows": [col, col?], "pivot"?: col, "values": [{"column", "fn": "sum"|"count",
    "percent_of"?: "total"|"group", "name"?}], "totals"?: {"rows"?: bool, "columns"?: bool},
    "subtotals"?: bool, "order"?: "key_asc"|"value_desc"}.
    Each group row holds its labels, then its amounts; a percentage is a fraction rounded to 6
    places, None when what it divides by is zero. With `subtotals`, each first-level group is
    followed by its "Total <group>" row; `totals.rows` adds a grand Total row. Both are `{"_t"}`
    rows. `value_desc` orders groups by their first value, largest first, ties in key order; with
    `subtotals` it orders the groups inside each first-column group, and the first-column groups
    and their Total rows stay in key order.
    A money value whose amounts are in more than one currency is None in every cell and named in
    the returned mixed columns, and `value_desc` keeps key order when that value is the first.
    A money row or pivot column that holds more than one currency raises: its groups would mix
    amounts under one currency symbol.
    """
    check_summary_table(spec)
    idx = _col_map(columns)
    types = {col["name"]: col.get("type") for col in columns}
    pivot_name = spec.get("pivot")
    values = spec["values"]
    named = [*groups_of(spec), *(v.get("column") for v in values)]
    missing = [name for name in dict.fromkeys(named) if name not in idx]
    if missing:
        raise ValueError(f"summary_table names columns this sheet does not have: {', '.join(map(str, missing))}")
    for value in values:
        if value["fn"] == "sum" and types[value["column"]] not in NUMBER_TYPES:
            raise ValueError(f'summary_table can only sum a number column, and "{value["column"]}" is not one')

    all_ids = range(len(rows))

    def several_currencies(name):
        return types[name] == "money" and len(_currencies_of(all_ids, name, currencies)) > 1

    def currency_of(name):
        """The one currency a money column's cells are in; the sheet's when they carry none."""
        found = _currencies_of(all_ids, name, currencies) if types[name] == "money" else {}
        return next(iter(found.values()), base_currency or {})

    source = {name: _SummaryColumn(idx[name], types[name], currency_of(name).get("symbol", "")) for name in named}
    row_sources = [source[name] for name in spec["rows"]]
    pivot = source[pivot_name] if pivot_name else None
    totals = spec.get("totals") or {}
    mixed = list(dict.fromkeys(v["column"] for v in values if v["fn"] == "sum" and several_currencies(v["column"])))
    mixed_groups = [name for name in dict.fromkeys(groups_of(spec)) if several_currencies(name)]
    if mixed_groups:
        raise ValueError(
            f"summary_table can't group by {', '.join(mixed_groups)}: it holds amounts in more than one currency"
        )

    def measure(group_rows, value):
        if value["fn"] == "count":
            return len(group_rows)
        return round(sum(source[value["column"]].number(row) for row in group_rows), 4)

    def blank(value):
        """A sum over amounts in several currencies is left blank: they don't add up to anything."""
        return value["fn"] == "sum" and value["column"] in mixed

    def amount(group_rows, value, denominator=None):
        if blank(value):
            return None
        number = measure(group_rows, value)
        if "percent_of" not in value:
            return number
        return round(number / denominator, 6) if denominator else None

    grand = [measure(rows, value) for value in values]
    pivots = sorted({pivot.group(row) for row in rows}, key=pivot.order) if pivot else []

    def cells(group_rows, parent):
        if pivot:
            by_pivot = {}
            for row in group_rows:
                by_pivot.setdefault(pivot.group(row), []).append(row)
            out = [amount(by_pivot.get(group, []), values[0]) for group in pivots]
            return out + ([amount(group_rows, values[0])] if totals.get("columns") else [])
        return [amount(group_rows, value, grand[i] if value.get("percent_of") == "total" else parent[i])
                for i, value in enumerate(values)]

    def grouped(keys, source_rows):
        groups = {}
        for row in source_rows:
            groups.setdefault(tuple(key.group(row) for key in keys), []).append(row)
        return groups

    def ordered(groups):
        def key_order(item):
            return tuple(key.order(group) for key, group in zip(row_sources, item[0]))
        # Never order by a sum the table leaves blank for mixed currencies.
        if spec.get("order") == "value_desc" and not blank(values[0]):
            return sorted(groups.items(), key=lambda item: (-measure(item[1], values[0]), key_order(item)))
        return sorted(groups.items(), key=key_order)

    def labels(groups):
        return [key.label(group) for key, group in zip(row_sources, groups)]

    first_level = grouped(row_sources[:1], rows)
    parents = {top: [measure(top_rows, value) for value in values] for top, top_rows in first_level.items()}
    out_rows = []
    if spec.get("subtotals"):
        for top, top_rows in sorted(first_level.items(), key=lambda item: row_sources[0].order(item[0][0])):
            for groups, group_rows in ordered(grouped(row_sources, top_rows)):
                out_rows.append(labels(groups) + cells(group_rows, parents[top]))
            top_label = row_sources[0].label(top[0])
            out_rows.append({"_t": [top_label, f"{TOTAL_LABEL} {top_label}", *cells(top_rows, parents[top])]})
    else:
        for groups, group_rows in ordered(grouped(row_sources, rows)):
            out_rows.append(labels(groups) + cells(group_rows, parents[groups[:1]]))
    if totals.get("rows"):
        out_rows.append({"_t": [TOTAL_LABEL, *[None] * (len(row_sources) - 1), *cells(rows, grand)]})

    out_cols = [{"name": name, "type": "string" if types[name] in NUMBER_TYPES else types[name]}
                for name in spec["rows"]]
    if pivot:
        value_type = "integer" if values[0]["fn"] == "count" else types[values[0]["column"]]
        value_cols = [{"name": pivot.label(group), "type": value_type} for group in pivots]
        if totals.get("columns"):
            value_cols.append({"name": TOTAL_LABEL, "type": value_type})
        value_names = [values[0]["column"]] * len(value_cols)
    else:
        value_cols = [{"name": summary_value_header(value),
                       "type": "percentage" if "percent_of" in value
                       else "integer" if value["fn"] == "count" else types[value["column"]]}
                      for value in values]
        value_names = [value["column"] for value in values]
    out_cols += value_cols
    headers = [col["name"] for col in out_cols]
    repeated = sorted({h for h in headers if headers.count(h) > 1})
    if repeated:
        raise ValueError(f"summary_table would show more than one column called {', '.join(repeated)}: give each value its own name")

    # A money amount is in the one currency its column's cells carry; every other cell takes none.
    value_currencies = [
        next(iter(_currencies_of(all_ids, name, currencies).values()), None)
        if col["type"] == "money" and name not in mixed else None
        for col, name in zip(value_cols, value_names)
    ]
    row_currencies = [None] * len(spec["rows"]) + value_currencies
    # The currency each money group column is labelled in, for the custom report save to check.
    group_currencies = {name: currency_of(name).get("code") for name in dict.fromkeys(groups_of(spec))
                        if types[name] == "money"}
    return out_cols, out_rows, None, {"rows": [row_currencies] * len(out_rows), "mixed_columns": mixed,
                                      "group_currencies": group_currencies}


def apply_aggregations(columns, rows, agg_spec, currencies=None, base_currency=None):
    """
    agg_spec types:
      summary       — appends one totals row at the bottom.
      group_by      — collapses rows by a key column, producing one row per group.
      summary_table — groups, pivots and totals as a custom report keeps it (apply_summary_table).
    currencies, when given, is one {money column name: currency} per row (only for cells that
    hold an amount). An amount aggregate over more than one currency is left as None: adding
    100 USD to 100 EUR is not 200 of anything.
    Returns (new_columns, new_rows, summary_meta, agg_currencies).
    A summary's totals row is `{"_t": [cells]}`, like a totals row in the source report.
    summary_meta is {"count": N, "ops": {col_name: op}} for summary type, else None; a column
    whose total was left out is not in its ops, so the Excel export writes no formula for it.
    agg_currencies is {"rows": [...], "mixed_columns": [...]}: "rows" holds, per row the
    aggregation produced (the totals row, or each group), a per-column list of the currency its
    amounts are in (None for non-money cells), and "mixed_columns" the columns left out.
    """
    no_currencies = {"rows": [], "mixed_columns": []}
    if not agg_spec:
        return columns, rows, None, no_currencies
    currencies = currencies or [{} for _ in rows]
    mixed: list = []

    def aggregate(row_ids, idx, col, op):
        """(value, currency) for one aggregate cell over the given rows."""
        name = col["name"]
        group_rows = [rows[i] for i in row_ids]
        found = _currencies_of(row_ids, name, currencies) if op != "count" else {}
        if len(found) > 1:
            if name not in mixed:
                mixed.append(name)
            return None, None
        value = _agg_values(_agg_inputs(group_rows, idx, op, _numeric_parser(col.get("type"))), op)
        return value, next(iter(found.values()), None)

    agg_type = agg_spec.get("type", "summary")
    if agg_type == SUMMARY_TABLE:
        return apply_summary_table(columns, rows, agg_spec, currencies, base_currency)
    idx_map  = _col_map(columns)
    agg_cols = agg_spec.get("columns", {})

    if agg_type == "summary":
        summary, summary_currencies = [], []
        all_rows = range(len(rows))
        # The label goes in the first visible column without an op (a hidden column is dropped by the
        # Excel export and the artifact); with no such column there is no label.
        label_idx = next((i for i, col in enumerate(columns)
                          if not agg_cols.get(col["name"]) and not col.get("hidden")), None)
        for i, col in enumerate(columns):
            op = agg_cols.get(col["name"])
            value, currency = None, None
            if i == label_idx:
                value = "Total"
            elif op:
                value, currency = aggregate(all_rows, i, col, op)
            summary.append(value)
            summary_currencies.append(currency)
        ops = {name: op for name, op in agg_cols.items() if name not in mixed}
        # `_t`, not a plain list: the artifact reads a list as a totals row only when its first cell
        # starts with "Total", and never reads summary_meta.
        return (columns, rows + [{"_t": summary}], {"count": 1, "ops": ops},
                {"rows": [summary_currencies], "mixed_columns": mixed})

    elif agg_type == "group_by":
        group_col = agg_spec.get("group_by")
        if group_col not in idx_map:
            return columns, rows, None, no_currencies
        g_idx = idx_map[group_col]

        # Collect each group's row positions, preserving insertion order
        groups: dict = {}
        for i, row in enumerate(rows):
            key = row[g_idx] if g_idx < len(row) else None
            groups.setdefault(key, []).append(i)

        # Output columns: group column first, then aggregated columns in original order
        out_cols  = [columns[g_idx]]
        agg_specs = []
        for col in columns:
            if col["name"] in agg_cols and col["name"] != group_col:
                op       = agg_cols[col["name"]]
                out_type = "integer" if op == "count" else col["type"]
                out_cols.append({"name": col["name"], "type": out_type})
                agg_specs.append((idx_map[col["name"]], col, op))

        out_rows, out_currencies = [], []
        for key, row_ids in groups.items():
            out_row, row_currencies = [key], [None]
            for cidx, col, op in agg_specs:
                value, currency = aggregate(row_ids, cidx, col, op)
                out_row.append(value)
                row_currencies.append(currency)
            out_rows.append(out_row)
            out_currencies.append(row_currencies)

        return out_cols, out_rows, None, {"rows": out_currencies, "mixed_columns": mixed}

    return columns, rows, None, no_currencies


# ---------------------------------------------------------------------------
# Sort
# ---------------------------------------------------------------------------

def sort_rows_with_indices(columns, rows, orig_indices, sort_spec):
    """Sort rows while keeping orig_indices in sync. Returns (rows, orig_indices)."""
    if not sort_spec:
        return rows, orig_indices

    idx_map  = _col_map(columns)
    type_map = {col["name"]: col["type"] for col in columns}
    paired   = list(zip(orig_indices, rows))

    for s in reversed(sort_spec):
        col_name = s.get("column")
        if col_name not in idx_map:
            continue
        ci      = idx_map[col_name]
        ctype   = type_map.get(col_name, "string")
        reverse = s.get("direction", "asc") == "desc"

        def key_fn(pair, ci=ci, ctype=ctype):
            """The sort key of the row's cell; None when it has no value."""
            row = pair[1]
            val = row[ci] if ci < len(row) else None
            if ctype in NUMBER_TYPES:
                return _numeric_parser(ctype)(val)
            if ctype == "date":
                return _parse_date(val)
            return str(val or "").lower() if val is not None else None

        # Rows without a value go last whichever the direction, so reverse applies to the rest only.
        keyed   = [(key_fn(p), p) for p in paired]
        present = sorted((k for k in keyed if k[0] is not None), key=lambda k: k[0], reverse=reverse)
        paired  = [p for _, p in present] + [p for k, p in keyed if k is None]

    orig_indices_out = [p[0] for p in paired]
    rows_out         = [p[1] for p in paired]
    return rows_out, orig_indices_out


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

# The column types label_overrides renames cells in.
LABEL_TYPES = ("string", "text", None)


def renamed_group_values(columns, raw_rows, row_indices, names, label_overrides):
    """{column: {raw value: label}} for each rename label_overrides made in the named columns of the
    given raw rows: the group labels a summary table shows that the report itself does not hold."""
    position = _col_map(columns)
    found = {}
    for name in names:
        i = position.get(name)
        if i is None or columns[i].get("type") not in LABEL_TYPES:
            continue
        cells = (raw_rows[oi][i] for oi in row_indices if i < len(raw_rows[oi]))
        renames = {cell: label_overrides[cell] for cell in cells
                   if isinstance(cell, str) and cell in label_overrides and label_overrides[cell] != cell}
        if renames:
            found[name] = renames
    return found


def apply_label_overrides(columns, rows, label_overrides):
    """Replace exact string cell values in string/text columns using the override map.

    label_overrides: dict mapping old value → new value, e.g. {"CBU": "Phantom Units"}.
    Only applied to columns whose type is string/text (not numeric or date).
    Matching is case-sensitive and exact (whole-cell only).
    """
    if not label_overrides:
        return rows
    col_indices = [i for i, col in enumerate(columns) if col.get("type") in LABEL_TYPES]
    if not col_indices:
        return rows
    result = []
    for row in rows:
        new_row = list(row)
        for i in col_indices:
            if i < len(new_row) and new_row[i] in label_overrides:
                new_row[i] = label_overrides[new_row[i]]
        result.append(new_row)
    return result


def _with_base_currency(row_currency, base):
    """A row_currencies entry with every cell left on the sheet's base currency set to `base`."""
    if row_currency is None:
        return base
    if isinstance(row_currency, list):
        return [base if c is None else c for c in row_currency]
    return row_currency


def main():
    parser = argparse.ArgumentParser(description="Download, filter and transform a Carta report")
    parser.add_argument("--config", required=True, help="Path to the JSON config file")
    parser.add_argument("--out", help="Write the result JSON here instead of stdout")
    args = parser.parse_args()
    with open(args.config) as f:
        config = json.load(f)

    download_url    = config.get("download_url")
    local_file      = config.get("local_file")
    sheets_config   = config.get("sheets")
    preview_n       = config.get("preview")
    label_overrides = config.get("label_overrides") or {}

    # Global transforms — used when sheets is a list or None
    g_columns     = config.get("columns")
    g_filters     = config.get("filters", [])
    g_sort        = config.get("sort", [])
    g_formulas    = config.get("formulas", [])
    g_aggregations = config.get("aggregations")
    g_decimals     = config.get("decimals")

    if local_file:
        with open(local_file) as f:
            data = json.load(f)
    elif download_url:
        data = download(download_url)
    else:
        raise ValueError("Either 'local_file' or 'download_url' is required")

    # Resolve which sheets to process and their per-sheet transforms
    per_sheet = isinstance(sheets_config, dict)
    if per_sheet:
        allowed = set(sheets_config.keys())
    elif isinstance(sheets_config, list):
        allowed = set(sheets_config)
    else:
        allowed = None

    def sheet_transforms(name):
        if name in DATA_QUALITY_SHEETS:
            # Global transforms are written for the report's own sheets, so these take only their own entry.
            sc = sheets_config.get(name, {}) if per_sheet else {}
            return (sc.get("columns"), sc.get("filters", []), sc.get("sort", []),
                    sc.get("formulas", []), sc.get("aggregations"))
        if per_sheet:
            sc = sheets_config.get(name, {})
            return (
                sc.get("columns",      g_columns),
                sc.get("filters",      g_filters),
                sc.get("sort",         g_sort),
                sc.get("formulas",     g_formulas),
                sc.get("aggregations", g_aggregations),
            )
        return g_columns, g_filters, g_sort, g_formulas, g_aggregations

    def sheet_decimals(name):
        """The sheet's own `decimals`, else the global one; a data-quality sheet takes only its own."""
        own = sheets_config.get(name, {}) if per_sheet else {}
        if "decimals" in own or name in DATA_QUALITY_SHEETS:
            return own.get("decimals")
        return g_decimals

    result: dict = {}
    stats:  dict = {}
    warnings: dict = {}

    requested = sorted(allowed) if allowed is not None else []
    unknown_sheets = [n for n in requested if n not in data]
    if unknown_sheets:
        warnings["unknown_sheets"] = {"requested": unknown_sheets, "available": list(data)}

    # Data-quality sheets are reported by row count, and returned only when `sheets` names them.
    named = allowed or set()
    left_out = {n: len(s["rows"]) for n, s in data.items() if n in DATA_QUALITY_SHEETS - named}
    if left_out:
        warnings["data_quality"] = left_out

    for sheet_name, sheet in data.items():
        if allowed is not None and sheet_name not in allowed:
            continue
        if sheet_name in left_out:
            continue

        columns, filters, sort_spec, formulas, aggregations = sheet_transforms(sheet_name)

        # Currency metadata from the sheet JSON
        raw_currency  = sheet.get("currency", {})
        base_currency = {"code": raw_currency.get("code", "USD"),
                         "symbol": raw_currency.get("symbol", "$")}
        # row_indexes → entire row uses the override currency
        # cell_indexes → [[row_idx, col_idx], ...] for mixed-currency rows
        row_currency_map:  dict = {}  # orig_row_idx → override currency info
        cell_currency_map: dict = {}  # (orig_row_idx, orig_col_idx) → override currency info
        for ov in raw_currency.get("overrides", []):
            ov_info = {"code": ov["code"], "symbol": ov["symbol"]}
            for ridx in ov.get("row_indexes", []):
                row_currency_map[ridx] = ov_info
            for cell in ov.get("cell_indexes", []):
                cell_currency_map[(cell[0], cell[1])] = ov_info

        cols           = normalize_columns(sheet["columns"])
        all_rows       = sheet["rows"]
        # Section and total rows are set aside: every transform below assumes plain data rows.
        n_cols         = len(sheet["columns"])
        structural     = [(i, r) for i, r in enumerate(all_rows) if is_structural(r, n_cols)]
        orig_indices   = [i for i, r in enumerate(all_rows) if not is_structural(r, n_cols)]
        rows           = [all_rows[i] for i in orig_indices]
        original_count = len(rows)
        cols           = detect_hidden_columns(cols, rows)

        # Record original column name→index before any selection/reorder
        orig_col_name_to_idx = {col["name"]: i for i, col in enumerate(cols)}

        # Replace raw security type labels (e.g. "CBU") with configured display names
        # before filtering so filters against display names (e.g. "Phantom Units") work.
        rows = apply_label_overrides(cols, rows, label_overrides)
        structural = [(i, relabel_structural(r, label_overrides)) for i, r in structural]

        # Filter with index tracking
        unknown_filter_cols: list = []
        unsupported_filter_list: list = []
        if filters:
            pred, unknown_filter_cols = _make_filter_predicate(cols, filters)
            unsupported_filter_list = unsupported_filters(cols, filters)
            pairs = [(oi, r) for oi, r in zip(orig_indices, rows) if pred(r)]
            orig_indices = [p[0] for p in pairs]
            rows         = [p[1] for p in pairs]

        # Count what the filters matched, before the unrelated empty-row drop below.
        # Folding the drop into this number made a no-op filter look like it worked.
        filtered_count = len(rows)

        # Automatically drop rows where all numeric/value columns are null or zero.
        # This removes placeholder security-type rows (e.g. Options, RSAs) that
        # Carta emits even when the company has never issued that security type.
        # A filter asking for zero on a numeric column (`= 0`, or `in` with a 0 in its list) wants the
        # all-zero rows: they are an answer, not placeholders, so the drop is skipped.
        numeric_parsers = {c["name"]: _numeric_parser(c["type"]) for c in cols if c.get("type") in NUMBER_TYPES}
        asks_for_zero = any(numeric_parsers[f["column"]](value) == 0
                            for f in filters or [] if f["column"] in numeric_parsers
                            for value in _equals_values(f))
        nonempty = rows if asks_for_zero else drop_empty_rows(cols, rows)
        if len(nonempty) < len(rows):
            kept_set     = {id(r) for r in nonempty}
            pairs        = [(oi, r) for oi, r in zip(orig_indices, rows) if id(r) in kept_set]
            orig_indices = [p[0] for p in pairs]
            rows         = [p[1] for p in pairs]

        empty_rows_dropped = filtered_count - len(rows)

        # Sort the rows before column selection, so a sort column need not be selected, and before
        # formulas, so running_sum and delta follow the requested order.
        # A group_by sorts again after grouping, to order the groups by the columns they have.
        sortable = {col["name"] for col in cols}
        rows, orig_indices = sort_rows_with_indices(cols, rows, orig_indices, sort_spec)

        cols, rows, missing_cols = select_columns(cols, rows, columns)
        # Map: output column position j → original column index (None for unknown)
        new_to_old_col = [orig_col_name_to_idx.get(col["name"]) for col in cols]

        def _cell_override(orig_row_idx, orig_col_idx):
            """The override currency of one cell: its row's, else its own; None means the base."""
            return (row_currency_map.get(orig_row_idx)
                    or cell_currency_map.get((orig_row_idx, orig_col_idx)))

        # The currency of every money cell that holds an amount, per data row: what decides
        # whether a total, a group total or a CROSS_ROW_FORMULAS formula may combine a column's amounts.
        money_cols = [(j, col["name"]) for j, col in enumerate(cols) if col.get("type") == "money"]
        row_amount_currencies = [
            {name: _cell_override(oi, new_to_old_col[j]) or base_currency for j, name in money_cols
             if j < len(row) and row[j] not in (None, "")}
            for oi, row in zip(orig_indices, rows)
        ]
        mixed_currency_cols = {name for _, name in money_cols
                               if len(_currencies_of(range(len(rows)), name, row_amount_currencies)) > 1}

        n_before_formulas = len(cols)
        cols, rows, skipped_fmls, formula_mixed = apply_formulas(cols, rows, formulas, mixed_currency_cols)
        # A money formula column is in the currency of its source column's cells, on every row,
        # also where the source cell is empty. A total or group total over it reads the same value.
        # The other formula columns have no original column index.
        formula_currency: dict = {}  # output column index → override currency, None for the base
        for j in range(n_before_formulas, len(cols)):
            source = cols[j].pop("source", None)
            new_to_old_col.append(None)
            if cols[j].get("type") == "money" and source is not None:
                found = _currencies_of(range(len(rows)), source, row_amount_currencies)
                currency = next(iter(found.values()), base_currency)
                for amounts in row_amount_currencies:
                    amounts[cols[j]["name"]] = currency
                formula_currency[j] = None if currency == base_currency else currency

        cols, rows, summary_meta, agg_currencies = apply_aggregations(
            cols, rows, aggregations, row_amount_currencies, base_currency)
        is_summary_table = bool(aggregations) and aggregations.get("type") == SUMMARY_TABLE
        if is_summary_table:
            # What a custom report save checks about the groups on screen: which values are renamed
            # (orig_indices are still the rows the summary grouped) and each money group's currency.
            summary_stats = {
                "renamed_group_values": renamed_group_values(
                    normalize_columns(sheet["columns"]), all_rows, orig_indices, groups_of(aggregations),
                    label_overrides),
                "group_currencies": agg_currencies["group_currencies"],
            }
        if aggregations and aggregations.get("type") == "group_by":
            # Each group's currencies travel with it, so the order of the groups cannot strand them.
            sortable |= {col["name"] for col in cols}
            rows, group_order = sort_rows_with_indices(cols, rows, list(range(len(rows))), sort_spec)
            agg_currencies["rows"] = [agg_currencies["rows"][i] for i in group_order]
        elif is_summary_table:
            # The summary orders its own rows, so no sort applies: report each as not run.
            sortable = set()
        mixed_currency_columns = sorted(set(formula_mixed) | set(agg_currencies["mixed_columns"]))
        # Data rows in the full result: after grouping, without the totals rows, before the preview cut.
        # Section and source total rows are still set aside here, so every `{_t}` row is a total
        # the aggregation produced.
        kept_count = sum(1 for r in rows if not isinstance(r, dict))

        # Naming a column — in `columns`, as the group_by key, or as an aggregated column — is a
        # request to see it, even a technical identifier.
        named = set(columns or []) | set((aggregations or {}).get("columns", {}))
        if aggregations and aggregations.get("group_by"):
            named.add(aggregations["group_by"])
        cols = [{k: v for k, v in col.items() if k != "hidden"} if col["name"] in named else col
                for col in cols]
        # A pivot's columns are headed by group values, which a saved custom report can't set decimals on.
        pivoted = is_summary_table and aggregations.get("pivot")
        places, decimals_not_applied = column_decimals([] if pivoted else cols, sheet_decimals(sheet_name))
        cols = [{**col, "decimals": places[col["name"]]} if col["name"] in places else col for col in cols]

        # After aggregations: summary appends one totals row (no original index);
        # group_by and summary_table collapse all rows (all original indices lost).
        if summary_meta and summary_meta.get("count", 0) > 0:
            orig_indices = orig_indices + [None]
        elif aggregations and aggregations.get("type") in ("group_by", SUMMARY_TABLE):
            orig_indices = [None] * len(rows)

        # Build row_currencies parallel to rows.
        # Each entry is one of:
        #   None                            → use base currency for all cells
        #   {"code":..., "symbol":...}      → row_indexes override (whole row)
        #   [None | {"code":..., "symbol":...}, ...]  → cell_indexes overrides (per output column)
        def _row_currency_entry(orig_row_idx):
            if orig_row_idx is None:
                return None
            if not formula_currency:
                if orig_row_idx in row_currency_map:
                    return row_currency_map[orig_row_idx]
                if not cell_currency_map:
                    return None
            cell_entries = [formula_currency[j] if j in formula_currency else _cell_override(orig_row_idx, old_ci)
                            for j, old_ci in enumerate(new_to_old_col)]
            return cell_entries if any(e is not None for e in cell_entries) else None

        # Structural rows only keep their meaning while the data rows are untouched:
        # a filter, sort, column pick, formula or aggregation would strand them.
        structural_dropped = 0
        if structural:
            if filters or sort_spec or formulas or aggregations or columns:
                structural_dropped = len(structural)
            else:
                merged = sorted(list(zip(orig_indices, rows)) + structural, key=lambda p: p[0])
                orig_indices = [p[0] for p in merged]
                rows         = [p[1] for p in merged]

        row_currencies = [_row_currency_entry(oi) for oi in orig_indices]

        # Rows the aggregation produced take the currency their amounts were added up in.
        def _aggregate_currency_entry(cells):
            entry = [None if c == base_currency else c for c in cells]
            return entry if any(entry) else None

        produced = [_aggregate_currency_entry(cells) for cells in agg_currencies["rows"]]
        if produced:
            row_currencies[len(row_currencies) - len(produced):] = produced

        displayed      = rows[:preview_n] if preview_n is not None else rows
        row_currencies = row_currencies[:preview_n] if preview_n is not None else row_currencies

        # Everything shown but section headings and source totals rows; the summary's own Total row
        # is the last row, a `_t` dict like a source totals row, and is counted.
        summary_idx = len(rows) - 1 if summary_meta else None
        displayed_row_count = sum(1 for i, r in enumerate(displayed)
                                  if i == summary_idx or not is_structural(r, len(cols)))

        result[sheet_name] = {"columns": cols, "rows": displayed,
                              "currency": base_currency,
                              "row_currencies": row_currencies,
                              "summary_meta": summary_meta}
        stats[sheet_name]  = {
            "original_row_count":    original_count,
            "filtered_row_count":    filtered_count,
            "empty_rows_dropped":    empty_rows_dropped,
            "kept_row_count":        kept_count,
            "displayed_row_count":   displayed_row_count,
            "missing_columns":       missing_cols,
            "unknown_filter_columns": unknown_filter_cols,
            "unknown_sort_columns":  unknown_columns(sort_spec, sortable),
            "unsupported_filters":   unsupported_filter_list,
            "skipped_formulas":      skipped_fmls,
            "mixed_currency_columns": mixed_currency_columns,
            "structural_rows_dropped": structural_dropped,
            "decimals_not_applied":   decimals_not_applied,
        }
        if is_summary_table:
            stats[sheet_name].update(summary_stats)

    # merge_sheets: {"Target Tab Name": ["Source Sheet A", "Source Sheet B"]}
    # Concatenates rows from source sheets into a single output tab; removes sources from output.
    # Columns in `result` are already normalized by normalize_columns in the per-sheet loop above.
    for target_name, sources in config.get("merge_sheets", {}).items():
        merged_cols: list | None = None
        merged_rows: list = []
        merged_row_currencies: list = []
        merged_currency: dict | None = None
        merged_sources: list = []  # sources whose rows were extended into merged_rows
        merged_summary = None
        # List stats are the union over the sources actually merged, in first-seen order.
        lists = {k: [] for k in ("missing_columns", "unknown_filter_columns", "unknown_sort_columns",
                                 "unsupported_filters",
                                     "skipped_formulas", "mixed_currency_columns", "decimals_not_applied")}
        schema_warnings: list = []
        counts = {"original_row_count": 0, "filtered_row_count": 0,
                  "empty_rows_dropped": 0, "kept_row_count": 0,
                  "displayed_row_count": 0, "structural_rows_dropped": 0}
        for src in sources:
            if src not in result:
                warnings.setdefault("merge_sources_missing", []).append(
                    {"target": target_name, "source": src})
                continue
            s = result.pop(src)
            src_stats = stats.pop(src, None) or {}
            if merged_cols is None:
                merged_cols    = s["columns"]
                merged_currency = s.get("currency")
            else:
                src_names = [c["name"] for c in s["columns"]]
                ref_names = [c["name"] for c in merged_cols]
                if src_names != ref_names:
                    schema_warnings.append(
                        f"'{src}' schema mismatch: expected {ref_names}, got {src_names}"
                    )
                    continue  # skip rows — mismatched schema would corrupt column alignment
            for key in counts:
                counts[key] += src_stats.get(key, 0)
            merged_rows.extend(s["rows"])
            merged_sources.append(src)
            merged_summary = s.get("summary_meta")
            for k, acc in lists.items():
                acc.extend(x for x in src_stats.get(k, []) if x not in acc)
            src_rcs = s.get("row_currencies") or [None] * len(s["rows"])
            src_currency = s.get("currency")
            if src_currency and src_currency != merged_currency:
                # The merged tab takes the first source's base currency; a source in another
                # currency pins it on every row, or its amounts show in the wrong currency.
                src_rcs = [_with_base_currency(rc, src_currency) for rc in src_rcs]
            merged_row_currencies.extend(src_rcs)
        if merged_cols is not None:
            # A summary's `=SUM` would span every source's rows, including each source's own Total
            # row and amounts in other currencies. With several sources the Total rows stay as
            # literal single-currency values, so the merged tab carries no summary_meta.
            merged_summary = merged_summary if len(merged_sources) == 1 else None
            result[target_name] = {"columns": merged_cols, "rows": merged_rows,
                                   "currency": merged_currency or {"code": "USD", "symbol": "$"},
                                   "row_currencies": merged_row_currencies,
                                   "summary_meta": merged_summary}
            # Count stats are sums over the sources actually merged.
            stats[target_name] = {**counts,
                                  **lists,
                                  "merged_from": sources,
                                  **({"schema_warnings": schema_warnings} if schema_warnings else {})}

    if args.out:
        with open(args.out, "w") as f:
            json.dump({"data": result, "stats": stats, "warnings": warnings}, f, indent=2, default=str)
        # stats only: `data` can run to thousands of lines and stays in the file.
        # `warnings` is added only when non-empty, so the caller still sees skipped sheets.
        summary = {"out": args.out, "stats": stats}
        if warnings:
            summary["warnings"] = warnings
        print(json.dumps(summary, default=str))
    else:
        json.dump({"data": result, "stats": stats, "warnings": warnings}, sys.stdout, indent=2, default=str)


if __name__ == "__main__":
    main()
