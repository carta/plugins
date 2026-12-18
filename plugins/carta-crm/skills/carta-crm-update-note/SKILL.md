---
name: carta-crm-update-note
description: >
  Edits an existing note, which is a comment on a deal, in the Carta CRM.
  Use this skill when the user says things like "update a note", "edit note",
  "update note content", "change a note", "update my note about [topic]",
  "change the comment on the [company] deal",
  or "/carta-crm-update-note".
  Only for edit and update requests. Do NOT use it to find, search, list or
  count notes: use carta-crm-search-notes for that.
  Do NOT use it to change deal fields such as stage, company or contacts: use
  carta-crm-update-deal instead. Do NOT use it to add a new note or comment: use carta-crm-add-note
  instead. Only edit an existing note.
allowed-tools:
  - mcp__carta__crm_call_tool
  - mcp__claude_ai_Carta__crm_call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__crm_call_tool
version: 1.0.2
model: haiku
---

<!-- carta:plugin-version -->
<carta-plugin>carta-crm:1.23.0</carta-plugin>

Requires the Carta CRM MCP (`crm_call_tool`) to be connected.

## Overview

A note is the `comment` field of a deal record. This skill finds the note, shows the change
once for approval, then saves it on the deal with `update_deal`.

## Step 1 — Find the note

If the user named the deal or its company, skip the note search and go to Step 2's
`search_deals` with that name. Otherwise search the note text by keyword:

```
crm_call_tool({ "name": "crm:search_notes", "arguments": { query: "<keyword>", limit: 10 } })
```

- One match: use it.
- Several matches: list them and ask the user to pick one. If `remainingCount > 0`, say the
  list is cut off, and fetch the next page with `offset` when the user asks.
- No match: ask for another keyword.

## Step 2 — Read the deal

Take the deal id from the selected note's result. Do not ask the user for the deal. If the
note has no deal id, search by the company name the note gives:

```
crm_call_tool({ "name": "crm:search_deals", "arguments": { query: "<company name>", limit: 10 } })
```

If the search returns no deal, ask for the exact company name. If it returns several, list
them and ask the user to pick one.

Fetch the deal to read the current comment:

```
crm_call_tool({ "name": "crm:fetch_deal_by_deal_id", "arguments": { id: "<deal id>" } })
```

## Step 3 — Show the change and confirm once

If the user has not said what to change, ask for the new text first. Then show the change below.

The saved text replaces the deal's whole `comment` field. In one message, show:

- the current comment,
- the full new comment that will be saved, with the user's change applied.

Ask the user to approve it or to edit it. This is the only confirmation before the write. Do not
run Step 4 until the user approves.

## Step 4 — Save the comment

```
crm_call_tool({
  "name": "crm:update_deal",
  "arguments": {
    id: "<deal id>",
    comment: "<approved full comment>"
  }
})
```

## Step 5 — Report the result

On success:
> "Note updated on deal **{company name}**. Open the deal in Carta CRM to check the change."

On error, say in plain words what went wrong, for example that the deal was not found or
that you do not have permission to edit it. Do not show the raw error text first. Offer to
find the deal again with carta-crm-search-deals.
