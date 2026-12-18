---
name: carta-crm-update-deal
description: >
  Updates an existing deal record in the Carta CRM.
  Use this skill when the user says things like "update a deal", "move deal to [stage]",
  "change deal stage", "edit deal", "update deal fields", "add a CRM tag to the deal",
  "assign deal lead", "change the company URL on a deal", "link contacts to deal",
  or "/carta-crm-update-deal".
  Accepts a deal ID or company name (will search if no ID provided).
  Only the fields explicitly provided are changed — all other fields are left untouched.
  Do NOT use it to edit a deal's comment or note: use carta-crm-update-note instead.
  Do NOT use it to change a company record (its name, URL or details): use
  carta-crm-update-company instead. Do NOT use it to change a contact's own details: use
  carta-crm-update-contact instead. Linking contacts to a deal stays here.
  Do NOT use it for fund deal categories such as Partner, Geography or Board
  seat. Those are managed in Carta Fund Admin.
allowed-tools:
  - mcp__carta__crm_call_tool
  - mcp__claude_ai_Carta__crm_call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__crm_call_tool
  - AskUserQuestion
version: 1.0.2
model: inherit
---

<!-- carta:plugin-version -->
<carta-plugin>carta-crm:1.23.0</carta-plugin>

Requires the Carta CRM MCP (`crm_call_tool`) to be connected.

## Overview

Change only the deal fields the user names. Find the deal, show the change once for
approval, then save it with `update_deal`.

## Step 1 — Find the deal

If the user gave a deal ID, use it. Otherwise search by company name:

```
crm_call_tool({ "name": "crm:search_deals", "arguments": { query: "<company name>", limit: 25 } })
```

- One match: use it.
- Several matches: list them with company name and stage, and ask the user to pick one. If
  `remainingCount > 0`, say the list shows the first 25 and offer to narrow the search.
- No match: ask for the exact company name.

Then read the deal, so Step 3 can show the current values:

```
crm_call_tool({ "name": "crm:fetch_deal_by_deal_id", "arguments": { id: "<deal id>" } })
```

## Step 2 — Work out the change

Ask what to change only if the user has not said. Talk about fields by their labels, and map
each label to its key yourself:

| Label | Key | Notes |
|-------|-----|-------|
| Stage | `stageId` | Look up the stage id by name with `crm:get_deal_pipelines_with_stages` |
| Company name on the deal | `company.name` | The deal's own copy, not the company record |
| Company URL on the deal | `company.url` | Starts company enrichment |
| Tags | `tags` | The saved list replaces the whole list, see below |
| Deal lead | `dealLead` | A user id |
| Date added | `addedAt` | ISO 8601 date |
| Custom fields | `fields` | Find field ids by label with `crm:get_deal_custom_fields` |
| Advisers, introducers, management | `people.advisers`, `people.introducer`, `people.management` | Contact ids |

`tags` replaces the deal's whole tag list. To add a tag, send the current tags from Step 1
plus the new one. To remove a tag, send the current tags without it. When the user asks to
replace all tags, send only the new list.

## Step 3 — Show the change and confirm once

Show a table of only the fields that change, with the current value and the new value.
Ask once with `AskUserQuestion`, with the options "Update deal" and "Cancel". Do not save
anything until the user picks "Update deal". On "Cancel", stop and say nothing was changed.

## Step 4 — Save the deal

Send only the keys that change:

```
crm_call_tool({
  "name": "crm:update_deal",
  "arguments": {
    id: "<deal id>",
    stageId: "<stage id>",
    company: { name: "<name>", url: "<url>" },
    tags: ["<tag1>", "<tag2>"],
    dealLead: "<user id>",
    addedAt: "<ISO 8601 date>",
    fields: { "<field_id>": "<value>" },
    people: {
      advisers: ["<contact id>"],
      introducer: ["<contact id>"],
      management: ["<contact id>"]
    }
  }
})
```

## Step 5 — Report the result

On success:
> "Deal for **{company name}** updated. Changed: {changed field labels}. Open the deal in Carta CRM to check it."

On error, say in plain words what went wrong, for example that the deal was not found or
that the stage is not in this pipeline. Offer the fix: find the deal again, or list the
stages of the pipeline. Do not show raw error text or tool names first.

## Updating several deals

When the user wants the same change on several deals, find each deal (Step 1), then show
one table with every deal and its change, and confirm once (Step 3). Save each deal
(Step 4), then report:
> "Updated N deals: {company names}."
