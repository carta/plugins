---
name: carta-crm-search-notes
description: >
  Searches for and retrieves note records from the Carta CRM.
  Use this skill when the user says things like "find a note", "search notes",
  "look up a note", "show me notes about [topic]", "list notes",
  "find notes mentioning [keyword]", "how many notes did we write per month",
  or "/carta-crm-search-notes".
  Returns note details including ID, title, and text content.
  Read-only. Do NOT use it to edit or add a note: use carta-crm-update-note or carta-crm-add-note.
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
  # Steps for the fallback path in references/v1.md
  - Read
version: 1.0.2
model: haiku
---

<!-- carta:plugin-version -->
<carta-plugin>carta-crm:1.23.1</carta-plugin>

## Overview

Search for notes in the Carta CRM by keyword using `search_notes`.
Return results in a readable summary.

## Step 0 — Read the plugin features

Your first call, before any other:

```
crm_read_tool({ "name": "crm:get_crm_plugin_features", "arguments": {} })
```

- The response reports the plugin v2 feature as enabled (ignore the Home feature in the same response): follow Step 1 and the rest of this file.
- Otherwise (the response reports the plugin v2 feature disabled, the tool does not exist, or the call fails): read
  `${CLAUDE_PLUGIN_ROOT}/skills/carta-crm-search-notes/references/v1.md` (this skill's own `references/`;
  do not search for it) and follow its steps instead of this file's. Do not tell the user about
  this check.

Call it once per request. Do not retry it.

Every lookup in this file goes through `crm_read_tool`: it only reads, so the user is never
asked to allow it. `crm_view_tool` is only for the final display the user asked for.

## Step 1 — Collect the search term

If the user asks how many notes there are, or how they spread over time or by a field, go to
Count notes and skip Steps 1 to 3.

If the user provided a keyword or topic, use it directly.
If no search term was given, ask for one.

## Step 2 — Execute the search

Use `crm_view_tool` so the result renders as an interactive table the user can sort and
click through. It takes exactly the same `name` and `arguments` as `crm_read_tool`.

```
crm_view_tool({
  "name": "crm:search_notes",
  "arguments": {
    query: "<search term>",
    limit: 20
  }
})
```

Increase `limit` if the user asks to see more results. Use `offset` to paginate
when `remainingCount > 0`.

### If the view is unavailable

CRM views are enabled per organisation, so the call above may answer with:

> CRM tool 'search_notes' has no view — call it with crm_call_tool instead.

That is a normal response, not a failure — this organisation does not have CRM views
enabled. Retry the call verbatim through `crm_read_tool` and present the result as text
per Step 3. Do **not** retry `crm_view_tool`, and do not report the message to the user.

## Step 3 — Present results

**When the view rendered**, the user already sees every note on screen. Do NOT re-list the
titles or re-print the note text — that duplicates the table. Answer the question they
actually asked, or acknowledge in one line (e.g. "11 notes mention pricing.").

**When you fell back to `crm_read_tool`**, display each note's title, text (truncated to
~200 chars if long), and creation date and owner where available.

If the user asked something the table doesn't answer on its own — a theme across the
notes, or which one is relevant — read the content and answer that directly.

If no notes are found:
> "No notes found matching your search. Try a different keyword."

Note the total count and offer to paginate if `remainingCount > 0`.

## Count notes

When the user asks how many notes there are, or how they spread over time or by a field, use
`crm:aggregate_notes` instead of a search.

1. Call `crm_read_tool({ "name": "crm:get_note_fields", "arguments": {} })` first. Use only the
   field ids it returns in `filters`. Do not guess a field id.
2. Call `crm_read_tool({ "name": "crm:aggregate_notes", "arguments": { ... } })` to get the count.
   `group_by` takes the keys the tool lists (`month`, `deal`, `company`, `owner`, `tag` and the
   others), never a field id. To count per day, week, quarter or year, pass `group_by: "month"`
   with `group_by_granularity`. No other `group_by` key takes `group_by_granularity`.
3. If the call fails, read the error, fix the arguments from the `get_note_fields` result and
   retry once. Do not send the same arguments again.
