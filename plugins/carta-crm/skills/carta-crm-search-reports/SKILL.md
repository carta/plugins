---
name: carta-crm-search-reports
description: >
  Runs a saved report in the Carta CRM and renders its rows as a table, using the columns
  the report saved. Use this skill when the user says things like "run my report", "run the
  [name] report", "show me the [name] report", "open the [name] report", "what reports do we
  have", "list reports", or "/carta-crm-search-reports".
allowed-tools:
  - mcp__carta__crm_read_tool
  - mcp__claude_ai_Carta__crm_read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__crm_read_tool
  - mcp__carta__crm_view_tool
  - mcp__carta__crm_call_tool
  - mcp__claude_ai_Carta__crm_view_tool
  - mcp__claude_ai_Carta__crm_call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__crm_view_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__crm_call_tool
  # The steps in references/v1.md, which run while the plugin v2 feature is off
  - Read
version: 1.0.1
model: haiku
---

<!-- carta:plugin-version -->
<carta-plugin>carta-crm:1.23.1</carta-plugin>

## Overview

A saved report is a stored filter plus a stored column set over one entity: deals, contacts,
companies, investors, fundraisings or fees. Running one renders its rows as a table, using the
columns the report saved.

Reports are not searched by keyword. They are listed, chosen, then run — so Step 1 always
precedes Step 2.

For an aggregated breakdown of deal flow by sector, source or owner rather than the rows
themselves, use the `carta-crm-deal-flow-analytics` skill instead.

## Step 0 — Read the plugin features

Your first call, before any other:

```
crm_read_tool({ "name": "crm:get_crm_plugin_features", "arguments": {} })
```

- `pluginV2` is `true`: follow Step 1 and the rest of this file.
- `pluginV2` is `false`, the tool does not exist, or the call fails: read
  `${CLAUDE_PLUGIN_ROOT}/skills/carta-crm-search-reports/references/v1.md` (this skill's own `references/`;
  do not search for it) and follow its steps instead of this file's. Do not tell the user about
  this check.

Call it once per request. Do not retry it.

Every lookup in this file goes through `crm_read_tool`: it only reads, so the user is never
asked to allow it. `crm_view_tool` is only for the final display the user asked for.

## Step 1 — Find the report

**Read the list through `crm_read_tool`, never `crm_view_tool`.** `list_reports` has no view of
its own, and this step is for you rather than the user: you need each report's `id` and
`entityType` to run it.

```
crm_read_tool({ "name": "crm:list_reports", "arguments": {} })
```

Pass `entityType` to narrow the list when the user named one — `"deal"`, `"contact"`,
`"company"`, `"investor"`, `"fundraising"` or `"fees"`:

```
crm_read_tool({ "name": "crm:list_reports", "arguments": { entityType: "deal" } })
```

Then branch on what came back:

- **One clear match on name** → Step 2.
- **Several plausible matches** → do NOT guess. Name them and ask which one. Running the wrong
  report answers a question nobody asked, and looks authoritative doing it.
- **No match** → say so, and say what the reports are actually called. Never invent a report or
  a report id.
- **The user only asked what reports exist** → answer from this list and stop. There is nothing
  to render.

## Step 2 — Run the report

Use the `id` and the `entityType` from the entry you matched in Step 1. Both are on that entry;
never guess either.

```
crm_view_tool({
  "name": "crm:get_report_data",
  "arguments": {
    reportId: "<id from list_reports>",
    entityType: "<entityType from the same entry>",
    limit: 50
  }
})
```

The report's own saved columns drive the table. Do not pass a column list, and do not ask the
user which columns they want — the report already answers that.

Use `offset` to paginate, and raise `limit` when the user asks to see more rows.

### If the view is unavailable

CRM views are enabled per organisation. So the `crm_view_tool` call above may answer with:

> CRM tool 'get_report_data' has no view — call it with crm_call_tool instead.

That is a normal response, not a failure — this organisation does not have the view enabled.
Retry that one call verbatim through `crm_read_tool` and present the rows as text per Step 3.
Do **not** retry `crm_view_tool`, and do not report the message to the user.

## Step 3 — Present results

**When the table rendered**, the user already sees every row. Do NOT re-list, re-format, or
summarise the rows as text — that duplicates the answer beside the table. Say what they asked,
or acknowledge in one line, e.g. "Ran Stage A deals: 18 rows match."

`count` is the total the report matches, which can be larger than the rows on this page. When it
is, say so in that one line rather than implying the page is the whole report.

**When you fell back to `crm_read_tool`**, present the rows as a readable text table and keep the
report's column order.

If the report matched nothing:
> "That report matched no records. Its filters may be narrower than you expect."
