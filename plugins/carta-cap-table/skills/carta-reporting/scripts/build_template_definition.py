# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""
build_template_definition.py — turn the report a user built into a Carta report template definition.

Usage:
    uv run build_template_definition.py --config <config.json> --report-type <type> \
        --name-file <name.txt> --out <definition.json> [--report <report.json>] [--create-params <params.json>] \
        [--result <result.json>]

--config         the report_processor.py config that produced the report on screen.
--report-type    the report type that was run, e.g. securities_ledger_report.
--name-file      a text file holding the name to save the template under. A file rather than an
                 argument, so a name is never read by the shell.
--out            the definition file to write (schema v1, the body's `definition` for the save).
--report         the downloaded report JSON; defaults to the config's `local_file`.
--create-params  the arguments the report was created with; the filters among them are not saved.
--result         report_processor.py's --out file for this same config; needed to save a summary_table.
                 Its stats say which sums mix currencies, which group values the screen shows renamed,
                 and the currency of each money group, which the summary can't keep differently.

The config names columns by header, and headers follow each company's terminology. The
definition names them by `key`, which the downloaded report JSON carries on every column, so the
script looks each header up in that file. It writes only what a template stores, and only what
the screen showed: the sheets in report order, the columns with the decimal places the config's
`decimals` set on a number column, the filters and the sort, or for a sheet with a `summary_table`
aggregation, the filters and the summary (groups, pivot, sums and counts, shares, totals and
subtotals) with each column headed, and its decimal places set, as the screen showed it, and the
report's own settings (a cap table's sub-reports, its report currency) as the source's params. A
template never stores an as-of date: every run asks for one. It ignores the config's `label_overrides`:
a renamed value is a display choice, and Carta's template renders its own labels. A filter on a
renamed value cannot be reproduced reliably there (text matches case-insensitively, a rename can
land on a value the report already holds, several raw values can share a label), so the script
never rewrites a filter value. When the config has `label_overrides`, it refuses only a filter a
rename can affect: a `contains` whose text (ignoring letter case) is inside a rename's raw value
or label, or any other operator whose value equals one of them. Every other filter is saved
unchanged. A summary is refused when a group it shows is renamed, as the result's stats say.
A template names columns by key, and a column per item has none, so it is refused, except where
Carta names it another way: a security custom field, saved by its source, and a share class
column (quantity or as converted) of the Detailed or Intermediate Cap Table, saved as
`share_class:<source>.<field>`. Columns, filters, sort and a summary may all name either.

Stdout is JSON. On success: {"out": <file>, "sheets": [<sheet name>, ...], "dropped_params": [...]},
where dropped_params are the report's scoping filters (people, plans, securities, share classes,
issue dates), which every run of the template leaves open; it is [] when the report had none. A
create param the report needs on every run (a period's dates, a stakeholder, a plan) refuses the
save, as Carta would. Every other create param but the run-time ones is kept in `source.params` as
it was sent: Carta decides which of those a template may keep, and refuses the save naming any it can't.
When it cannot save the report it writes nothing, exits 1, and prints
{"refused": [<reason in plain words>, ...]} with every reason it found.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

# The plugin's shared lib/ sits above the skill; walk up so this runs standalone under `uv run`.
for _root in Path(__file__).resolve().parents:
    if (_root / "lib" / "report_display.py").is_file() and (_root / "lib" / "report_rows.py").is_file():
        sys.path.insert(0, str(_root / "lib"))
        break
from report_display import column_decimals, detect_hidden_columns, excel_sheet_name, normalize_columns  # noqa: E402
from report_rows import is_structural  # noqa: E402
from report_summary import SUMMARY_TABLE, default_header, summary_value_header  # noqa: E402

SCHEMA_VERSION = 1

# The definition schema's limits, as references/mcp-tool-reference.md (reporting__create__report_template)
# lists them. Carta refuses a definition past them.
MAX_NAME = 255
MAX_SHEETS = 10
MAX_COLUMNS = 200
MAX_AFFIX = 31  # a prefix or suffix `from.value`
LIST_OP = "in"
FILTER_OPS = (">", "<", ">=", "<=", "=", "!=", "contains", LIST_OP)
MAX_FILTER_VALUES = 100  # the values of one `in` filter
SORT_DIRECTIONS = ("asc", "desc")

# Create params that every run sets for itself. They are not part of what a template stores.
RUN_TIME_PARAMS = frozenset(
    {"corporation_id", "report_type", "report_name", "export_format", "preview", "as_of_date"}
)

# Scoping filters a template leaves open on every run (mcp-tool-reference.md, filter params).
SCOPING_FILTERS = frozenset(
    {"stakeholder_ids", "equity_plan_ids", "security_ids", "share_class_ids", "issued_from", "issued_to"}
)

# Params a report needs on every run, which Carta refuses to store (forbidden_param): a template
# keeps no dates, and a pinned id would go stale or name another company's record.
PER_RUN_PARAMS = frozenset(
    {"starting_date", "ending_date", "to_date", "stakeholder_pk", "option_plan_pk", "organization_pk"}
)

# A config field that transforms the data beyond select, filter and sort, with what to tell the user.
UNSUPPORTED = {
    "formulas": "Formulas (computed columns) can't be saved in a custom report yet.",
}
# What to tell the user about an aggregation a custom report can't keep as its `summary`.
AGGREGATION_REFUSALS = {
    "summary": "A Total row under the detail rows can't be saved in a custom report; totals by a column can.",
    "group_by": (
        "These group totals can't be saved as shown. A custom report keeps sums and counts by one or two "
        "columns, laid out its own way, so I'd show them that way first."
    ),
}
# Carta's custom report labels a money group in dollars, whatever currency its amounts are in.
GROUP_LABEL_CURRENCY = "USD"
MAX_SUMMARY_HEADER = 60  # also the limit of a summary value's id
# Custom event columns exist only at some dates and have no key, so none can be saved; nor can any
# other dynamic column (one per equity plan, currency...). A security custom field (custom_property)
# is saved by its name, as the report JSON names it, and Carta stores its id. A share class column of
# the cap table's Detailed and Intermediate sheets is saved by the key Carta reads it by,
# share_class:<source>.<field>: the source is the class's id.
CUSTOM_FIELD_KINDS = frozenset({"custom_event"})
CUSTOM_PROPERTY_KIND = "custom_property"
SHARE_CLASS_KIND = "share_class"
SHARE_CLASS_FIELDS = frozenset({"quantity", "as_converted"})
SHARE_CLASS_SHEETS = frozenset({"Detailed Cap Table", "Intermediate Cap Table"})
# Cash raised per currency: a report currency gives the cap table one keyed total instead.
CURRENCY_KIND = "currency"
# Of those, the ones the config can also set for a single sheet.
UNSUPPORTED_PER_SHEET = ("formulas",)


class FieldRef(dict):
    """A security custom field as a definition names it, {"dynamic": "custom_property", "source": <name>},
    wherever a key goes. Hashable, so it is counted and compared like a key."""

    def __init__(self, source):
        super().__init__(dynamic=CUSTOM_PROPERTY_KIND, source=source)

    def __hash__(self):
        return hash((CUSTOM_PROPERTY_KIND, self["source"]))

    def __str__(self):
        return self["source"]


class TemplateRefused(Exception):
    def __init__(self, reasons):
        super().__init__("; ".join(reasons))
        self.reasons = reasons


def _unsupported_features(config):
    found = [feature for feature in UNSUPPORTED if config.get(feature)]
    sheets = config.get("sheets")
    if isinstance(sheets, dict):
        for feature in UNSUPPORTED_PER_SHEET:
            if feature not in found and any(sheet.get(feature) for sheet in sheets.values()):
                found.append(feature)
    reasons = [UNSUPPORTED[feature] for feature in found]
    reasons += _unreproducible_filters(config)
    return reasons


def _unreproducible_filters(config):
    """Refusal reasons for filters that touch a renamed value.

    A template cannot keep a `label_overrides` rename, and report_processor filters on the
    relabelled text. A rename replaces whole cells only, so it changes a filter's rows only when
    a `contains` text is inside a raw value or label, or another operator's value, or any
    value of an `in` list, equals one (ignoring letter case, as report_processor does)."""
    overrides = config.get("label_overrides")
    if not overrides:
        return []
    sheets = config.get("sheets")
    filters = list(config.get("filters") or [])
    if isinstance(sheets, dict):
        filters += [item for sheet in sheets.values() for item in sheet.get("filters") or []]
    reasons = []
    for item in filters:
        if not isinstance(item, dict):
            continue
        op = item.get("op")
        value = item.get("value")
        for one in value if op == LIST_OP and isinstance(value, list) else [value]:
            text = str(one).lower()
            for raw, label in overrides.items():
                names = (str(raw).lower(), str(label).lower())
                if text and any(text in name if op == "contains" else text == name for name in names):
                    reasons.append(
                        f'The filter on "{item.get("column")}" uses "{one}", a renamed value '
                        f'("{raw}" is shown as "{label}"), and a template can\'t keep that rename. '
                        "Filter on another column to save it."
                    )
                    break
    return reasons


def _sheet_transforms(config, report):
    """{sheet name: (columns, filters, sort, aggregations, decimals, shared)} for the sheets to save, in the order
    report_processor shows them: report order. A named sheet the report lacks comes last, so it
    is refused.

    A per-sheet value replaces the global one. No `sheets` means every sheet of the report. In a
    `sheets` list, a `merge_sheets` target stands for its sources, as report_processor's own
    sheet list names the merged tab once its sources are folded into it.
    `shared` names the fields that came from the global value: report_processor applies those to
    every sheet and skips, on a sheet, a column that sheet lacks.
    """
    sheets = config.get("sheets")
    per_sheet = sheets if isinstance(sheets, dict) else {}
    merged = config.get("merge_sheets") or {}
    if isinstance(sheets, list):
        sheets = [src for name in sheets for src in (merged[name] if isinstance(merged.get(name), list) else [name])]
    if sheets is None:
        names = list(report)
    else:
        names = [name for name in report if name in sheets] + [name for name in sheets if name not in report]
    transforms = {}
    for name in names:
        own = per_sheet.get(name, {})
        values, shared = [], set()
        for field in ("columns", "filters", "sort", "aggregations", "decimals"):
            if field in own:
                values.append(own[field])
            else:
                values.append(config.get(field))
                shared.add(field)
        columns, filters, sort, aggregations, decimals = values
        transforms[name] = (columns, filters or [], sort or [], aggregations or None, decimals, frozenset(shared))
    return transforms


def _shown_columns(sheet):
    """The sheet's columns as report_processor names and hides them: a blank header reads
    "Column N", and technical identifier columns are hidden by default."""
    columns = normalize_columns(sheet["columns"])
    n_cols = len(sheet["columns"])
    rows = [row for row in sheet.get("rows") or [] if not is_structural(row, n_cols)]
    return detect_hidden_columns(columns, rows)


def _column_key(sheet_name, column, reasons):
    """The column's key, as a definition names it, or None after recording why it has none."""
    header = column.get("name")
    kind = column.get("dynamic")
    # A dynamic column is refused even when it also carries a key: the key does not make it
    # appear at every as-of date.
    if column.get("key") and not kind:
        return column["key"]
    if kind == CUSTOM_PROPERTY_KIND and isinstance(column.get("source"), str) and not column.get("key"):
        return FieldRef(column["source"])
    if (
        kind == SHARE_CLASS_KIND
        and sheet_name in SHARE_CLASS_SHEETS
        and column.get("field") in SHARE_CLASS_FIELDS
        and str(column.get("source", "")).isdigit()
        and not column.get("key")
    ):
        return f"{SHARE_CLASS_KIND}:{column['source']}.{column['field']}"
    if kind in CUSTOM_FIELD_KINDS:
        reasons.append(
            f'"{header}" in "{sheet_name}" is a custom column that exists only at some dates, '
            "so it can't be saved in a template."
        )
    elif kind == CURRENCY_KIND:
        reasons.append(
            f'"{header}" in "{sheet_name}" is cash raised in one currency, which can\'t be saved in a template. '
            'Set a report currency instead: when some cash was raised in another currency, the report adds '
            '"Total Cash Raised" in that currency, which a template keeps.'
        )
    elif kind:
        reasons.append(
            f'"{header}" in "{sheet_name}" is a column per share class, plan or other item, '
            "which can't be saved in a template."
        )
    else:
        reasons.append(f"\"{header}\" in \"{sheet_name}\" carries no stable key, so it can't be saved in a template.")
    return None


def _saved_column(key, decimals):
    """A definition column: a custom field as its reference, any other as {"key"}, with the decimal
    places the screen set on it. A custom field holds text, so it never takes decimals."""
    if isinstance(key, FieldRef):
        return key
    return {"key": key} if decimals is None else {"key": key, "decimals": decimals}


def _incomplete(item, fields, what, sheet_name, reasons):
    missing = [field for field in fields if not isinstance(item, dict) or field not in item]
    if missing:
        reasons.append(f'A {what} on "{sheet_name}" is missing its {", ".join(missing)}.')
    return bool(missing)


def _sheet_definition(sheet_name, sheet, transforms, headers_elsewhere, stats, reasons):
    columns, filters, sort, aggregations, decimals, shared = transforms
    shown = _shown_columns(sheet)
    # report_processor shows set decimals on number columns only, so only those are saved. Every
    # value of a summary is a number, headed as the screen heads it.
    try:
        places, _ = column_decimals(shown, decimals)
    except ValueError as error:
        reasons.append(f'In "{sheet_name}", {error}.')
        places, decimals = {}, None
    by_header = {}
    for column in shown:
        by_header.setdefault(column["name"], []).append(column)

    def applies(header, field):
        """False for a global column this sheet lacks but another saved sheet has:
        report_processor skips it here. One no saved sheet has is a typo, and is refused."""
        return header in by_header or field not in shared or header not in headers_elsewhere

    def key_of(header):
        matches = by_header.get(header)
        if not matches:
            reasons.append(f'"{sheet_name}" has no column "{header}".')
            return None
        if len(matches) > 1:
            reasons.append(f'"{sheet_name}" has several columns headed "{header}", so it is unclear which to save.')
            return None
        return _column_key(sheet_name, matches[0], reasons)

    definition = {"name": excel_sheet_name(sheet_name), "from": {"match": "exact", "value": sheet_name}}
    kind = (aggregations or {}).get("type", "summary")
    is_summary = bool(aggregations) and kind == SUMMARY_TABLE
    if aggregations and not is_summary:
        reasons.append(AGGREGATION_REFUSALS.get(kind, AGGREGATION_REFUSALS["summary"]))

    if is_summary:
        # The summary decides the columns and their order, so the sheet keeps neither columns nor sort.
        summary = _summary(sheet_name, aggregations, stats, key_of, decimals or {}, reasons)
        if summary is not None:
            definition["summary"] = summary
        keys, output_headers = [], set()
    elif columns:
        chosen = [header for header in columns if applies(header, "columns")]
        keys = [key_of(header) for header in chosen]
        headers = chosen
        output_headers = {header for header in chosen if header in by_header}
    else:
        # The columns the screen shows: a spacer only lays the sheet out, and a hidden column
        # (an id or an email address) was never in front of the user.
        visible = [c for c in shown if not c.get("spacer") and not c.get("hidden")]
        keys = [_column_key(sheet_name, c, reasons) for c in visible]
        headers = [c["name"] for c in visible]
        output_headers = {c["name"] for c in shown}

    saved = [(header, key) for header, key in zip(headers, keys) if key is not None] if not is_summary else []
    saved_keys = [key for _, key in saved]
    if not keys and not is_summary:
        reasons.append(f'"{sheet_name}" has no column to save.')
    if len(saved_keys) > MAX_COLUMNS:
        reasons.append(f'"{sheet_name}" has {len(saved_keys)} columns; a template keeps at most {MAX_COLUMNS} per sheet.')
    repeated = sorted({key for key in saved_keys if saved_keys.count(key) > 1}, key=str)
    if repeated:
        reasons.append(f'"{sheet_name}" names the same column more than once ({", ".join(map(str, repeated))}).')

    if not is_summary:
        definition["columns"] = [_saved_column(key, places.get(header)) for header, key in saved]

    # report_processor filters before it selects columns, so a filter may name any column.
    saved_filters = []
    for item in filters:
        if _incomplete(item, ("column", "op", "value"), "filter", sheet_name, reasons):
            continue
        if not applies(item["column"], "filters"):
            continue
        if item["op"] not in FILTER_OPS:
            reasons.append(
                f'A filter on "{sheet_name}" uses "{item["op"]}"; use one of {" ".join(FILTER_OPS)}.'
            )
            continue
        value = item["value"]
        if item["op"] == LIST_OP:
            if not isinstance(value, list) or not 1 <= len(value) <= MAX_FILTER_VALUES:
                reasons.append(
                    f'A filter on "{item["column"]}" in "{sheet_name}" uses "{LIST_OP}", '
                    f"which takes a list of 1 to {MAX_FILTER_VALUES} values."
                )
                continue
            values = value
        else:
            values = [value]
        if not all(isinstance(one, (str, int, float, bool)) for one in values):
            reasons.append(f'A filter on "{item["column"]}" in "{sheet_name}" compares to a value that is not text, a number or true/false.')
            continue
        key = key_of(item["column"])
        if key is not None:
            saved_filters.append({"key": key, "op": item["op"], "value": value})
    if saved_filters:
        definition["filters"] = saved_filters

    # It sorts after selecting, and skips a sort on a column the output lacks: save only the
    # sort the screen applied. A summary orders its own rows, so its sheet has none.
    saved_sort = []
    for item in sort:
        if _incomplete(item, ("column",), "sort", sheet_name, reasons):
            continue
        if item["column"] not in output_headers:
            continue
        direction = item.get("direction", "asc")
        if direction not in SORT_DIRECTIONS:
            reasons.append(f'The sort on "{item["column"]}" in "{sheet_name}" is "{direction}"; use asc or desc.')
            continue
        key = key_of(item["column"])
        if key is not None:
            saved_sort.append({"key": key, "direction": direction})
    if saved_sort:
        definition["sort"] = saved_sort
    return definition


def _summary(sheet_name, spec, stats, key_of, decimals, reasons):
    """The `summary` block for a report_processor summary_table, or None after recording why it
    can't be saved. report_processor already refused every shape a custom report can't hold, so
    this maps headers to keys and writes each value's header as the screen showed it. `stats` is
    report_processor's stats for this sheet, run on the config being saved: it says what the screen
    shows that Carta would show differently."""
    pivot = spec.get("pivot")
    groups = [*spec["rows"], *([pivot] if pivot else [])]
    group_keys = [key_of(header) for header in groups]
    value_keys = [key_of(value["column"]) for value in spec["values"]]
    if stats is None:
        reasons.append(
            f'The totals in "{sheet_name}" can\'t be checked: run report_processor.py on the config being saved '
            "and pass its result with --result."
        )
        return None
    _check_groups_as_shown(sheet_name, groups, stats, reasons)
    _check_one_currency(sheet_name, spec["values"], stats, reasons)
    if None in group_keys or None in value_keys:
        return None

    summary = {"rows": group_keys[: len(spec["rows"])]}
    if pivot:
        summary["pivot"] = group_keys[-1]
    taken = set(summary["rows"])
    values = []
    for value, key in zip(spec["values"], value_keys):
        out = {"key": key, "fn": value["fn"]}
        if "percent_of" in value:
            out["percent_of"] = value["percent_of"]
        if not pivot:
            header = summary_value_header(value)
            # Carta heads a value without a header by default_header; any other header is kept as shown.
            if header != default_header(value):
                if len(header) > MAX_SUMMARY_HEADER:
                    reasons.append(
                        f'The column "{header}" in "{sheet_name}" has a name longer than {MAX_SUMMARY_HEADER} '
                        "characters, which a custom report can't keep. Give it a shorter name."
                    )
                out["header"] = header
            # A value takes the decimals set on its header; a pivot's columns are headed by group values.
            if header in decimals:
                out["decimals"] = decimals[header]
            # Each column needs its own key: a column summed twice (an amount and its share) takes an id.
            if key in taken:
                out["id"] = _summary_id(value, key, taken)
            taken.add(out.get("id", key))
        values.append(out)
    summary["values"] = values
    totals = {name: True for name in ("rows", "columns") if (spec.get("totals") or {}).get(name)}
    if totals:
        summary["totals"] = totals
    if spec.get("subtotals"):
        summary["subtotals"] = True
    if spec.get("order"):
        summary["order"] = spec["order"]
    return summary




def _summary_id(value, key, taken):
    base = f'{key}_{value["fn"]}' + (f'_of_{value["percent_of"]}' if "percent_of" in value else "")
    base = base[:MAX_SUMMARY_HEADER - 3]
    candidate, n = base, 2
    while candidate in taken:
        candidate, n = f"{base}_{n}", n + 1
    return candidate


def _check_groups_as_shown(sheet_name, groups, stats, reasons):
    """Refuse a group label Carta would show differently: a value the screen shows renamed comes back
    under its raw name, and a money group in another currency comes back labelled in dollars."""
    renamed = stats.get("renamed_group_values") or {}
    currencies = stats.get("group_currencies") or {}
    for header in dict.fromkeys(groups):
        if renamed.get(header):
            raw, label = next(iter(renamed[header].items()))
            reasons.append(
                f'The totals in "{sheet_name}" are grouped by "{header}", which shows "{raw}" as '
                f'"{label}", and a custom report can\'t keep that rename.'
            )
        code = currencies.get(header)
        if code and code != GROUP_LABEL_CURRENCY:
            reasons.append(
                f'The totals in "{sheet_name}" are grouped by "{header}", amounts in {code}, and a custom '
                "report would label them in dollars."
            )


def _check_one_currency(sheet_name, values, stats, reasons):
    """Refuse a sum the screen left blank for mixed currencies: Carta's custom report would add them together."""
    mixed = set(stats.get("mixed_currency_columns") or [])
    for header in dict.fromkeys(v["column"] for v in values if v["fn"] == "sum"):
        if header in mixed:
            reasons.append(
                f'"{header}" in "{sheet_name}" holds amounts in more than one currency, and a custom report '
                "would add them together, so its totals can't be saved."
            )


def _merge_affix(sources, sheet_names):
    """(match, value) naming exactly these sheets among all the report's sheets: their common end
    (else start) of name, cut to the schema's limit. None when neither picks out exactly these sheets."""
    wanted = set(sources)
    reversed_names = [name[::-1] for name in sources]
    for match, value in (
        ("suffix", os.path.commonprefix(reversed_names)[::-1][-MAX_AFFIX:]),
        ("prefix", os.path.commonprefix(list(sources))[:MAX_AFFIX]),
    ):
        if not value:
            continue
        picked = {n for n in sheet_names if (n.endswith(value) if match == "suffix" else n.startswith(value))}
        if picked == wanted:
            return match, value
    return None


def _merge_sheets(config, sheets_by_source, transforms, report, reasons):
    """Fold each `merge_sheets` target into one definition sheet that matches its sources by a
    common end or start of name and merges them. The order is report_processor's: the sheets not
    merged, in report order, then each merged sheet in `merge_sheets` order."""
    merged = config.get("merge_sheets") or {}
    merged_out, merged_sources = [], set()
    for target, sources in merged.items():
        missing = [src for src in sources if src not in sheets_by_source] if isinstance(sources, list) else []
        if not isinstance(sources, list) or len(sources) < 2 or missing:
            reasons.append(f'The merged sheet "{target}" needs at least two sheets the report shows.')
            continue
        # report_processor pops each source the first time a merge uses it.
        if len(set(sources)) != len(sources) or merged_sources & set(sources):
            reasons.append(f'The merged sheet "{target}" uses a sheet that is already merged, so it can\'t be saved in a template.')
            continue
        affix = _merge_affix(sources, list(report))
        if affix is None:
            reasons.append(
                f'The sheets merged into "{target}" share no start or end of name that picks out only them, '
                "so the merge can't be saved in a template."
            )
            continue
        parts = [sheets_by_source[src] for src in sources]
        # report_processor totals each sheet before it merges them; a custom report would total the merged rows.
        if any((transforms[src][3] or {}).get("type") == SUMMARY_TABLE for src in sources):
            reasons.append(f'The sheets merged into "{target}" are totalled one by one, which a custom report can\'t keep.')
            continue
        picks = [{k: part.get(k) for k in ("columns", "filters", "sort")} for part in parts]
        if any(p != picks[0] for p in picks[1:]):
            reasons.append(f'The sheets merged into "{target}" pick, filter or sort columns differently, so they can\'t be saved as one sheet.')
            continue
        match, value = affix
        sheet = {"name": excel_sheet_name(target), "from": {"match": match, "value": value, "merge": True}}
        sheet.update({k: v for k, v in parts[0].items() if k not in ("name", "from")})
        merged_out.append(sheet)
        merged_sources.update(sources)
    return [sheet for source, sheet in sheets_by_source.items() if source not in merged_sources] + merged_out


def build_definition(config, report, report_type, default_name, create_params=None, result_stats=None):
    """(definition, dropped_params) for the report the config describes. Raises TemplateRefused."""
    reasons = []
    reasons.extend(_unsupported_features(config))
    if not default_name.strip():
        reasons.append("The template needs a name.")
    elif len(default_name) > MAX_NAME:
        reasons.append(f"The name is {len(default_name)} characters; a template name has at most {MAX_NAME}.")

    if not all(isinstance(sheet, dict) and isinstance(sheet.get("columns"), list) for sheet in report.values()):
        reasons.append("The downloaded file is not a finished report.")
        raise TemplateRefused(reasons)

    transforms = _sheet_transforms(config, report)
    if not transforms:
        reasons.append("There is no sheet to save.")
    present = [name for name in transforms if name in report]
    headers = {name: {c["name"] for c in _shown_columns(report[name])} for name in present}
    sheets_by_source = {}
    # report_processor folds a merged source's stats into its tab; a summary there is refused as a merge.
    merged = {src for srcs in (config.get("merge_sheets") or {}).values() if isinstance(srcs, list) for src in srcs}
    for sheet_name, sheet_transforms in transforms.items():
        if sheet_name not in report:
            reasons.append(f'The report has no sheet called "{sheet_name}".')
            continue
        elsewhere = set().union(*(headers[name] for name in present if name != sheet_name))
        sheets_by_source[sheet_name] = _sheet_definition(
            sheet_name, report[sheet_name], sheet_transforms, elsewhere,
            (result_stats or {}).get(sheet_name, {} if sheet_name in merged else None), reasons
        )
    sheets = _merge_sheets(config, sheets_by_source, transforms, report, reasons)
    # The limit counts the definition's sheets: a merged sheet is one, however many it folds in.
    if len(sheets) > MAX_SHEETS:
        reasons.append(f"The report has {len(sheets)} sheets; a template keeps at most {MAX_SHEETS}.")

    tab_names = [sheet["name"].casefold() for sheet in sheets]
    clashing = sorted({sheet["name"] for sheet in sheets if tab_names.count(sheet["name"].casefold()) > 1})
    if clashing:
        reasons.append(f"Two sheets would get the same tab name ({', '.join(clashing)}).")
    needed = sorted(set(create_params or {}) & PER_RUN_PARAMS)
    if needed:
        reasons.append(f"This report needs {', '.join(needed)} on every run, which a template can't keep.")
    if reasons:
        raise TemplateRefused(list(dict.fromkeys(reasons)))
    dropped = sorted(set(create_params or {}) & SCOPING_FILTERS)
    # The report's own settings (sub-reports, report currency...) go as sent; Carta checks which a
    # template may keep. Every run leaves the scoping filters open.
    params = {
        name: value for name, value in (create_params or {}).items()
        if name not in RUN_TIME_PARAMS and name not in SCOPING_FILTERS and name not in PER_RUN_PARAMS
    }
    definition = {
        "schema_version": SCHEMA_VERSION,
        "default_name": default_name,
        "source": {"report_type": report_type, "params": params},
        "sheets": sheets,
    }
    return definition, dropped


def _refuse(reasons):
    print(json.dumps({"refused": reasons}, ensure_ascii=False))
    sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Build a Carta report template definition")
    parser.add_argument("--config", required=True, help="the report_processor.py config JSON file")
    parser.add_argument("--report-type", required=True, help="the report type that was run")
    parser.add_argument("--name-file", required=True, help="text file holding the name to save the template under")
    parser.add_argument("--out", required=True, help="the definition JSON file to write")
    parser.add_argument("--report", help="the downloaded report JSON (default: the config's local_file)")
    parser.add_argument("--create-params", help="JSON file of the arguments the report was created with")
    parser.add_argument("--result", help="report_processor.py's --out file for this config")
    args = parser.parse_args()

    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    name = Path(args.name_file).read_text(encoding="utf-8").strip()
    if not name:
        _refuse(["The template needs a name."])
    report_path = args.report or config.get("local_file")
    if not report_path:
        _refuse(["The downloaded report file is not on this computer, so its columns can't be read."])
    report = json.loads(Path(report_path).read_text(encoding="utf-8"))
    create_params = json.loads(Path(args.create_params).read_text(encoding="utf-8")) if args.create_params else None
    result_stats = json.loads(Path(args.result).read_text(encoding="utf-8"))["stats"] if args.result else None

    try:
        definition, dropped = build_definition(config, report, args.report_type, name, create_params, result_stats)
    except TemplateRefused as refused:
        _refuse(refused.reasons)
    Path(args.out).write_text(json.dumps(definition, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"out": args.out, "sheets": [s["name"] for s in definition["sheets"]], "dropped_params": dropped}, ensure_ascii=False))


if __name__ == "__main__":
    main()
