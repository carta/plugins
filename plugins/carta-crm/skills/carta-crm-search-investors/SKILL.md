---
name: carta-crm-search-investors
description: >
  Searches for and retrieves investor records from the Carta CRM.
  Use this skill when the user says things like "find an investor", "search investors",
  "look up an investor", "show me investor details for [name]", "full details on [name]", "tell me about [name]", "get investor by ID",
  "list investors", "what investors do we have", or "/carta-crm-search-investors".
  Returns investor details including ID, name, and custom fields.
  The investor ID returned can be used with the carta-crm-update-investor skill.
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
<carta-plugin>carta-crm:1.23.0</carta-plugin>

## Overview

Look up investors in the Carta CRM. A request about **one named investor** renders that
investor's card; a request for a **set** renders a table. Route on that distinction first —
it decides every call below.

## Step 0 — Read the plugin features

Your first call, before any other:

```
crm_read_tool({ "name": "crm:get_crm_plugin_features", "arguments": {} })
```

- `pluginV2` is `true`: follow Step 1 and the rest of this file.
- `pluginV2` is `false`, the tool does not exist, or the call fails: read
  `${CLAUDE_PLUGIN_ROOT}/skills/carta-crm-search-investors/references/v1.md` (this skill's own `references/`;
  do not search for it) and follow its steps instead of this file's. Do not tell the user about
  this check.

Call it once per request. Do not retry it.

Every lookup in this file goes through `crm_read_tool`: it only reads, so the user is never
asked to allow it. `crm_view_tool` is only for the final display the user asked for.

## Step 1 — Determine intent: one investor, or a set?

- **Detail** — the user named one investor and wants the record: "full details on Preqin",
  "tell me about Index Ventures", "more on this investor", "who is Preqin". → Step 2.
- **List** — the user wants a set, or filtered or plural results: "investors in my
  pipeline", "seed-stage investors", "what investors do we have". → Step 3.
- **By ID** — the user gave an investor ID → Step 2, skipping the resolve.

A named single investor is a **detail** request even when the user says "search" or "find".
If it's genuinely unclear, treat it as a list and ask what they want to narrow to.

## Step 2 — Detail: resolve the name, then render the card

**Resolve through `crm_read_tool`, never `crm_view_tool`.** This step is for you, not the
user: a view call collapses every array in the response to a count, so the rows — and the
`id` you need — never reach you, and the user gets a list they did not ask for.

```
crm_read_tool({
  "name": "crm:search_investors",
  "arguments": { query: "<investor name>", limit: 10 }
})
```

Then branch on how many candidates came back:

- **Exactly one match** → render its card and stop:
  ```
  crm_view_tool({ "name": "crm:get_investor", "arguments": { id: "<id>" } })
  ```
- **Several matches** → do NOT guess. Render the candidates as a view and ask which one:
  ```
  crm_view_tool({
    "name": "crm:search_investors",
    "arguments": { query: "<investor name>", limit: 10 }
  })
  ```
  Then ask: "Several investors match — which one did you mean?" When they pick, call
  `get_investor` for it. Firms often share a stem ("Index", "Index Ventures"), so opening
  the top hit unasked shows the wrong record with full confidence.
- **No match** → say so; do not render an empty view.

When the user gives an ID outright, there is nothing to resolve — one call, one card.

Render at most one card per request. If the user named several investors, ask which to open
rather than stacking views.

## Step 3 — List: search and render the table

```
crm_view_tool({
  "name": "crm:search_investors",
  "arguments": {
    query: "<search term>",
    limit: 20
  }
})
```

Increase `limit` if the user asks to see more results. Use `offset` to paginate.

### If the view is unavailable

CRM views are enabled per organisation, and single-record views behind a second flag on
top of that. So any `crm_view_tool` call above may answer with:

> CRM tool 'search_investors' has no view — call it with crm_call_tool instead.

That is a normal response, not a failure — this organisation does not have that view
enabled. Retry that one call verbatim through `crm_read_tool` and present the result as
text per Step 4. Do **not** retry `crm_view_tool`, and do not report the message to the
user.

A detail request whose card has no view still resolves the same way: keep the
`crm_read_tool` resolve from Step 2 and present the chosen record as text.

## Step 4 — Present results

**When a card rendered**, the user sees the whole record. Do not restate its fields.
Answer what they asked, or acknowledge in one line.

**When a table rendered**, the user already sees every row. Do NOT re-list, re-format, or
summarise them as text — that duplicates the table. Answer the question they actually
asked, or acknowledge in one line (e.g. "Found 9 investors — the ID is in the first
column, for `/carta-crm-update-investor`.").

**When you fell back to `crm_read_tool`**, display all non-empty fields in a readable
summary and show the ID prominently — the user will need it to run `/carta-crm-update-investor`.

If no investors are found:
> "No investors found matching your search. Try a different name or keyword."
