# MCP Tool Reference

Lazy-loaded reference for `carta-reporting`. `Read` this file on demand when resolving
required params (Step 3) or filter IDs — it is not part of the always-loaded SKILL.md.

```
# Reads go through read_tool; reporting__create__report changes data, so it goes through call_tool

# PARAM CONTRACT — send exactly the argument names below and nothing else; unknown keys are rejected.
#   This contract alone decides what may be sent. A report type's params_schema (from
#   reporting__search__report_types) decides only what to ask the user for: its `required` list.
#   An optional param that params_schema lists but this contract does not (include_drafts,
#   with_formula_enabled) is never sent.
#   reporting__create__report       call_tool   corporation_id, report_type, as_of_date, report_name,
#                                               export_format, preview, the filter keys and per-type params below
#                                               (no formula flag: live Excel totals come from report_processor aggregations)
#   reporting__get__report_status   read_tool   user_report_pk
#   reporting__get__download_url    read_tool   user_report_pk, corporation_id — only once status is "complete"
#   reporting__search__report_types read_tool   corporation_id, query, json_export_supported (optional)
#   reporting__create__report_template call_tool corporation_id, name, definition, visibility (optional),
#                                               show_on_cap_table (optional)
#   reporting__get__report_template_columns read_tool corporation_id, report_type, sheet (optional)
#   reporting__compute__report_template_check read_tool corporation_id, definition, template_id (optional)
#   reporting__list__report_templates read_tool  corporation_id
#   reporting__get__report_template read_tool    corporation_id, template_id
#   reporting__mutate__report_template_columns call_tool corporation_id, template_id, columns,
#                                               parent_version (optional)
#   reporting__create__report_template_run call_tool corporation_id, template_id, as_of_date (optional)
#   reporting__get__report_template_run read_tool    corporation_id, template_id, run_id

call_tool({"name": "reporting__create__report", "arguments": { corporation_id, report_type, as_of_date, report_name, export_format: "json" }})
  → { user_report_pk }
  # Always pass export_format: "json". Never pass "xlsx".
  #
  # OPTIONAL params (any report type):
  #   preview          — pass true for a faster partial report
  #
  #   Filter params — supported per report type:
  #   Full support (stakeholder_ids, equity_plan_ids, security_ids, share_class_ids, issued_from, issued_to):
  #     exercised_and_settled_report, equity_plan_report, vesting_details_report,
  #     historical_terminations_report, common_securities_report, equity_awards_outstanding,
  #     equity_plan_granted_report, options_outstanding_report, securities_ledger_report,
  #     share_registry_report, rule_701_compliance_report, canceled_and_returned_report, eightythreeb_elections_report
  #   termination_modeling_report: equity_plan_ids, security_ids, share_class_ids, issued_from, issued_to (stakeholder_ids not supported)
  #   stakeholder_ledger_report, stakeholder_details_report: stakeholder_ids only
  #   Passing unsupported filters for a report type has no effect.
  #   stakeholder_ids  — comma-separated integer IDs, e.g. "42,7,99"
  #   equity_plan_ids  — comma-separated integer IDs
  #   security_ids     — comma-separated TYPE:ID strings, e.g. "CERTIFICATE:42,OPTION:7"
  #     valid types: CERTIFICATE, RSA, RSU, OPTION, SAR, CBU, PIU, WARRANT, CONVERTIBLE_NOTE
  #   share_class_ids  — comma-separated integer IDs
  #   issued_from      — grant issuance start date, MM/DD/YYYY
  #   issued_to        — grant issuance end date, MM/DD/YYYY
  #
  # REQUIRED params by report_type — the API fails silently or errors if these are omitted.
  # Collect any that the user has not already provided via AskUserQuestion BEFORE calling this command.
  #
  # Each entry in the reporting__search__report_types response carries a params_schema for its own
  # report type. Use its `required` list when present; this table is the fallback for when search
  # was not called. Never send an optional param from params_schema that the PARAM CONTRACT omits.
  #
  #   stakeholder_ownership_details_report
  #     stakeholder_pk       — the stakeholder to report on (REQUIRED)
  #
  #   termination_modeling_report
  #     stakeholder_pk       — the stakeholder to model (REQUIRED)
  #     termination_reason   — one of: voluntary | involuntary | with_cause |
  #                            retirement | disability | death (REQUIRED)
  #
  #   historical_terminations_report
  #     stakeholder_pk       — the stakeholder whose history to pull (REQUIRED)
  #
  #   vesting_details_report
  #     stakeholder_pk       — filter to a specific stakeholder (REQUIRED)
  #     issued_from          — grant issuance start date, MM/DD/YYYY (REQUIRED)
  #     issued_to            — grant issuance end date, MM/DD/YYYY (REQUIRED)
  #
  #   cap_table_summary_report
  #     reports              — comma-separated sub-reports to include (REQUIRED):
  #                            summary_cap | intermediate_cap | detailed_cap |
  #                            ledgers | drafts | summary_grouped_cap
  #     # Unrecognised names are dropped silently, and so are names the caller may not run:
  #     #   intermediate_cap  — never available to a share-class-scoped admin. The sheet rolls every
  #     #     non-preferred holder into one aggregate row, which would disclose out-of-scope
  #     #     holdings. Offer summary_cap / detailed_cap / ledgers instead; do not retry.
  #     #   transactions_ledger — Carta staff only, for every role.
  #     # A dropped sheet is absent from the workbook, so it reads as filtered_row_count = 0
  #     # rather than an error. Do not report that as "no rows matched those filters".
  #     group_selected       — grouping dimension, e.g. 'Relationship', 'Cost Center',
  #                            'Job Title' (REQUIRED when reports includes summary_grouped_cap)
  #     report_currency      — optional ISO 4217 code, e.g. "EUR". Adds a "Total Cash Raised (<CCY>)" column
  #                            (key total_cash_raised_in_report_currency), only when some cash was raised in
  #                            another currency than this one.
  #
  #   equity_plan_report
  #     starting_date        — report period start, MM/DD/YYYY (REQUIRED)
  #     ending_date          — report period end, MM/DD/YYYY (REQUIRED)
  #     show_stakeholder_sums_sheet  — true | false (REQUIRED)
  #     show_events_ledger_sheet     — true | false (REQUIRED)

# Filter ID lookup commands:
read_tool({"name": "cap_table__list__stakeholders", "arguments": { corporation_id, size: 1 }})
  → { results: [...], summary: { count: N, by_relationship: [{ relationship, count }] } }
  # summary.count is every stakeholder; the top-level count is only the rows on this page.
  # Use summary.count to infer company size for status message branching (Step 4).

read_tool({"name": "cap_table__list__stakeholders", "arguments": { corporation_id, search: "<name>" }})
  → { results: [{ id, name, email, kind, relationship, address }] }
  # Resolves a stakeholder name to its numeric id for use in stakeholder_ids.
  # search matches part of the name or email.

read_tool({"name": "cap_table__get__certificate_share_classes", "arguments": { corporation_id }})
  → { results: [{ id, name, prefix }] }
  # Returns available share classes (Common, Series A, etc.) with their numeric id.
  # Not staff-only: admits staff, company editors, HR admins, and in-scope share-class-scoped
  # admins. A read-only company viewer IS rejected (403) — fall back to AskUserQuestion.
  # For a scoped admin the result is already narrowed to their share classes.

read_tool({"name": "cap_table__list__equity_plans", "arguments": { corporation_id, size: 100 }})
  → { results: [{ id, name, share_class_id, share_class_name, reserved_quantity, available_quantity, is_expired }] }
  # Returns equity plans with their numeric id and linked share class id.
  # Not staff-only: admits company viewers, HR admins and in-scope share-class-scoped admins.
  # share_class_id links a plan to its share class — use to resolve equity_plan_ids
  # when the user filters by share class.

# security_ids — resolve label to TYPE:ID (all available to non-staff users):
#
# These resolve a label through the security's LIST endpoint, which is share-class scoped. For a
# share-class-scoped admin a security outside the scope is simply absent, so the lookup reports the
# label as not found — identical to a typo. Do not retry it, do not widen the search, and do not
# call it an error: say the security is not in the part of the cap table this account can see.
read_tool({"name": "cap_table__get__certificate", "arguments": { corporation_id, label: "<label>" }})
  → { id, label, ... }   # CERTIFICATE:<id>

read_tool({"name": "cap_table__get__option_grant", "arguments": { corporation_id, label: "<label>" }})
  → { id, label, ... }   # OPTION:<id>

read_tool({"name": "cap_table__get__rsu", "arguments": { corporation_id, label: "<label>" }})
  → { id, label, ... }   # RSU:<id>

read_tool({"name": "cap_table__get__rsa", "arguments": { corporation_id, label: "<label>" }})
  → { id, label, ... }   # RSA:<id>

read_tool({"name": "cap_table__get__piu", "arguments": { corporation_id, label: "<label>" }})
  → { id, label, ... }   # PIU:<id>

read_tool({"name": "cap_table__get__warrant", "arguments": { corporation_id, label: "<label>" }})
  → { id, label, ... }   # WARRANT:<id>

read_tool({"name": "cap_table__list__sars", "arguments": { corporation_id, search: "<label>", detail: "minimal" }})
  → { results: [{ id, label, ... }] }   # SAR:<id>

read_tool({"name": "cap_table__list__cbus", "arguments": { corporation_id, search: "<label>", detail: "minimal" }})
  → { data: { count, results: [{ id, label, ... }], ... }, meta }   # CBU:<id>

read_tool({"name": "cap_table__get__limited_admin_scope", "arguments": { corporation_id }})
  → { corporation_id, is_limited_admin,
      share_classes: [{ id, name, prefix }] | null, option_plan_ids: [...] | null }
  # Whether this caller's cap-table access is narrowed to specific share classes.
  # null means unrestricted; [] means the grant denies every share class — never read one as the
  # other. A 403/404 or a missing command means "treat as unrestricted": every other cap_table
  # command already scopes itself server-side, so this only affects how the result is described.

read_tool({"name": "reporting__search__report_types", "arguments": { corporation_id, query, json_export_supported: true }})
  → {
      count: N,
      results: [{report_type, name, similarity, answers_question, params_schema, runs_through_api_report}],
      questions: [{question, similarity, answers, hide_from_ui}]
    }
  # `results` is already filtered to what this account may run — a share-class-scoped admin sees a
  # shorter list. A report type absent from it is unavailable, not mis-ranked: never fall back to a
  # hardcoded list and never retry it.
  # runs_through_api_report — true when reporting__create__report can run the type. Send it only
  # types with true (or, when the field is absent, types from `results`); any other type fails, and
  # the user runs it from the Reports page in Carta instead.

read_tool({"name": "reporting__get__report_status", "arguments": { user_report_pk }})
  → { status, url }   # status: "pending" | "complete" | "error" | "not_found"
                 # url (complete only) is a Carta web page that needs a Carta sign-in: never give it
                 # to the user; get the file through download_url.
                 # never pass corporation_id — endpoint is user-scoped and rejects it

read_tool({"name": "reporting__get__download_url", "arguments": { user_report_pk, corporation_id }})
  → { download_url }   # S3 presigned URL — pass to report_files.py download, not WebFetch.
                       # not_found: re-check report_status once; if "complete", call this once more;
                       # if "pending", resume polling within the attempts left; never call this more
                       # than twice.

# Custom reports (the tools say "report template") — keep a report in Carta to run again at a new as-of date.
# Offered only when reporting__list__report_templates succeeds for the company ("Save as a custom report" and step 2b in SKILL.md).
# Every one of them answers "Custom reports aren't enabled for this company." when they are off: do not retry.

call_tool({"name": "reporting__create__report_template", "arguments": { corporation_id, name, definition, visibility }})
  → { id, display_name, report_type, visibility, show_on_cap_table, version, message }
  # name — 1-255 characters, unique among the company's custom reports (case-insensitive).
  # visibility — optional: "creator" (only the person saving; the default) or "company_admins".
  # show_on_cap_table — optional: true also makes it a tab beside the cap table; off when left out.
  #   Refused (a show_on_cap_table problem) where the company has no cap table views.
  # definition — the object build_template_definition.py writes to its --out file; pass it as the file holds it.
  #   A custom report holds ONE report type: `source` is a single object, and Carta refuses `sources`, `join`
  #   (unsupported_block), `dates`, formulas and aggregations (not_supported). A date filter keeps its exact date.
  #   Totals go in a sheet's `summary`, never `aggregations`.
  #   { schema_version: 1, default_name, source: { report_type, params },
  #     sheets: [{ name, from: { match: "exact" | "prefix" | "suffix", value, merge? },
  #                columns: [{ key, decimals?, header? }], filters: [{ key, op, value }], sort: [{ key, direction }] }] }
  #   `decimals` (0-6) sets the decimal places a number column (decimal, integer, money, percentage) shows;
  #   leave it out for Carta's default. Carta refuses it on any other column, a custom field included.
  #   `params` are the report's own settings, as the report was created with them (a cap table's `reports`,
  #   `group_selected`, `report_currency`); never the scoping filters. Carta refuses a param a report needs on
  #   every run (forbidden_param): starting_date, ending_date, to_date, stakeholder_pk, option_plan_pk,
  #   organization_pk. build_template_definition.py refuses a report created with one, so an equity_plan_report,
  #   or a report run for one stakeholder, can't be saved. Carta checks the rest and refuses one a custom report
  #   can't keep (unknown_field).
  #   A sheet with totals has `summary` in place of `columns` and `sort` (its filters run first), written from a
  #   report_processor `summary_table`:
  #     summary: { rows: [1 or 2 keys], pivot?: key, values: [{ key, fn: "sum" | "count",
  #                percent_of?: "total" | "group", id?, header?, decimals? }], totals?: { rows?, columns? },
  #                subtotals?, order?: "key_asc" | "value_desc", headers?: { <row key>: <1-60 characters> } }
  #   `id` is needed when a key repeats (a sum and its share); `header` is 1-60 characters; `headers`
  #   names a row column's header. A pivot takes one value with no percent_of, id or header. Carta sums a money column whatever its currency, so totals of amounts in
  #   more than one currency are never saved, and it labels a money group in dollars, so a summary grouped by
  #   money in another currency is never saved either.
  #   Columns, filters and sort are named by `key`, never by header. A per-item column (one per share
  #   class, plan, currency…) has no key, and Carta refuses `dynamic` (unknown_dynamic_column). A security
  #   custom field (`dynamic: "custom_property"`) is an exception: name it `{dynamic: "custom_property",
  #   source: <its source in the report JSON>}` wherever a key goes; Carta stores it by the field's id, so a
  #   rename keeps it, and its values are today's at every as-of date. A share class column of the cap
  #   table's Detailed or Intermediate Cap Table sheet (`dynamic: "share_class"`, `field` quantity or
  #   as_converted) is named by the key `share_class:<source>.<field>`; a company without share class columns
  #   turned on refuses it (share_class_columns_off). For cash
  #   raised per currency, a cap table with a report_currency has a keyed total instead, when some cash was
  #   raised in another currency.
  #   A company's stakeholder custom property (Manage stakeholders) is `{dynamic: "custom_event", source:
  #   <property name>}` wherever a key goes; Carta stores it by id as `stakeholder_property:<id>`, also a key.
  #   `stakeholder_property:first:<id>,<id>[,...]` (2 to 6 ids, read from the `stakeholder_property:<id>` keys in a
  #   custom report's `current_version.definition`, never written from memory) is
  #   the first non-blank of those properties per row, in the order written; head it with the summary's
  #   `headers`. Only sheets whose report writes stakeholder properties take these (the ledgers, Stakeholder
  #   Details, All Stakeholder Ledger, the equity award reports), never the Detailed or Intermediate Cap Table.
  #   A company without the feature on refuses them; tell the user and do not retry.
  #   Merged sheets are saved as one sheet whose `from` matches every merged sheet by a common start or
  #   end of name, with `merge: true`; a prefix or suffix value is 1-31 characters. Carta refuses a report
  #   type it does not take yet (unsupported_report_type, its reason names the types it takes). No as-of
  #   date or formulas.
  #   At most 10 sheets with distinct tab names and at most 200 columns per sheet; op is one of
  #   > < >= <= = != contains in; `in` takes a list of 1 to 100 values and every other op one value;
  #   direction is asc or desc.
  # Failures are tool errors, never an empty result:
  #   "Carta did not save this custom report" — not available for this user or company; nothing was saved.
  #   "…the user can't run this report here" — their access does not cover this report type; nothing was saved.
  #   a list of "path: reason (code)" lines — the definition was refused; nothing was saved.
  #   "A custom report with that name already exists" — ask for another name. A retried save answers the same,
  #     so after any save that may have gone through, list the custom reports before saving again.
  # Needs the write permission: scope_required is handled as for reporting__create__report.

read_tool({"name": "reporting__get__report_template_columns", "arguments": { corporation_id, report_type, sheet }})
  → { report_type, label, params, filter_ops, max_decimals,
      sheets: [{ sheet, requires?, columns: [{ key, header, type, decimals, has_values? }] }] }
  # The sheets and columns a custom report of report_type can name, and nothing else. `key` is what the
  # definition names a column by; `header` is the header the report shows. `decimals: true` means the column
  # takes `decimals` (0 to max_decimals); false means Carta refuses it there. The company's own columns are
  # listed under the keys a save stores: custom_property:<id>, share_class:<id>.<field>,
  # stakeholder_property:<id>. `sheet` (optional, a sheet name exactly as listed) keeps one sheet. Read it once
  # per report type and keep it; a report type it does not list can't be saved (not_found).

read_tool({"name": "reporting__compute__report_template_check", "arguments": { corporation_id, definition, template_id }})
  → { valid, errors: [{ path, code, reason }] }
  # Saves nothing. Checks the definition as a save would and lists every problem at once, not only the first.
  # template_id (optional) checks it as the next version of that custom report, which keeps its report type.
  # Name, visibility and show_on_cap_table are not checked: the save checks those.
  # "…the user can't run this report here" — their access does not cover this report type.

read_tool({"name": "reporting__list__report_templates", "arguments": { corporation_id }})
  → { templates: [{ id, display_name, report_type, origin, visibility, created_by, current_version,
                    created, last_modified, last_run }] }   # newest change first; only what the user may see

read_tool({"name": "reporting__get__report_template", "arguments": { corporation_id, template_id }})
  → { id, display_name, report_type, visibility, origin, current_version: { version, schema_version, created, definition } }

call_tool({"name": "reporting__mutate__report_template_columns", "arguments": { corporation_id, template_id, columns, parent_version }})
  → { id, display_name, report_type, visibility, show_on_cap_table, version, message }
  # Changes decimal places or headers on columns of a saved custom report and saves the next version, leaving everything
  # else as it was. Use it, not a resave of the whole definition (references/change-column-settings.md).
  # columns — [{ key, sheet?, decimals?, header? }]: key as current_version.definition lists it; sheet, the sheet's name,
  #   only when the custom report has more than one sheet; decimals 0-6 on a number column, header 1-60
  #   characters, or null to clear either. Only a sheet's `columns` take a change, never a summary's values.
  # parent_version — the current_version.version you read; when someone saved a newer one since, nothing is saved.
  # message "Nothing new was saved…" — the columns already had those settings.
  # Needs the write permission: scope_required is handled as for reporting__create__report.

call_tool({"name": "reporting__create__report_template_run", "arguments": { corporation_id, template_id, as_of_date }})
  → { id, template_id, version, as_of_date, status: "queued", ... }
  # Runs the custom report's current version at as_of_date (YYYY-MM-DD; never after today). Offered by step 2b.
  # Needs the write permission: scope_required is handled as for reporting__create__report.

read_tool({"name": "reporting__get__report_template_run", "arguments": { corporation_id, template_id, run_id }})
  → { id, status, outcome, error, as_of_date, download_url, absent_columns, notice }
  # status: queued | running | succeeded | failed. Poll every 3 s while queued or running; stop after 10 minutes.
  # outcome: ok | withheld (succeeded) or unknown_column | unmatched_sheet | port_error (failed).
  # download_url is set only when succeeded: a short-lived signed link; report_files.py downloads it.
  # absent_columns: [{ sheet, key, reason? }], the selected columns (or whole sheets, key null) whose cells are empty.
  # reason is optional: no_values (none at this date), deleted, or shared_name (another stakeholder property has the
  # same name; rename one and run again). A stock column, a whole sheet or a field the reader may not see has none.
  # notice is present only when outcome is withheld: show it to the user as written.
```
