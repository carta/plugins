---
name: get-angles
description: >
  Finds the best warm introduction path into a target company through the user's network.
  Use this skill when the user says things like "find intro angles into [company]", "how can I
  get introduced to [company]", "who do I know at [company]", "warm intro to [company]", "find
  connections at [company]", "how do I reach [company]", or "/get-angles". Input: a company name
  or domain. Output: the Angles view for that company and a short answer naming the best way in.
allowed-tools:
  - mcp__carta__crm_read_tool
  - mcp__claude_ai_Carta__crm_read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__crm_read_tool
  - mcp__carta__crm_call_tool
  - mcp__claude_ai_Carta__crm_call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__crm_call_tool
  - mcp__carta__crm_view_tool
  - mcp__claude_ai_Carta__crm_view_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__crm_view_tool
  - AskUserQuestion
  # The steps in references/v1.md, which run while the get-angles v2 feature is off
  - list_connectors
  - Artifact
  - ToolSearch
  # Prefix-agnostic: outside claude.ai web chat the mail connector's prefix is a session
  # UUID. Both cases, because glob matching is case-sensitive.
  - mcp__*Gmail*__create_draft
  - mcp__*gmail*__create_draft
  - Bash(cp "${CLAUDE_PLUGIN_ROOT}/skills/get-angles/assets/route-map.html" *)
  - Read
  - Edit
  - Write
version: 1.0.1
model: inherit
---

<!-- carta:plugin-version -->
<carta-plugin>carta-crm:1.20.33</carta-plugin>

## Overview

The user wants into a company they have no relationship with. Answer the question they
actually have: **what is my single best way in?** The server ranks the routes and the Carta CRM
view draws them. This skill resolves the company, asks for the view once, and states the answer
in words.

Finding the company, and the text fallback when the tool has no view, go through `crm_read_tool`:
it only reads, so the user is never asked to allow it. The only write is adding a company, through
`crm_call_tool`. Send calls that do not depend on each
other in the same turn.

Never narrate the machinery. No tool names, no "let me call". Progress lines belong in the
user's world: "Checking who you know at Tunic Pay…".

**No emoji.** Status is carried by words.

**Never invent a person, a title, an employer or a date.** Every name in the answer comes from
the tool response.

## Step 0 — Read the plugin features

In your first turn, make this call, in parallel with Step 1's `crm:find_company` call when the
user gave a name:

```
crm_read_tool({ "name": "crm:get_crm_plugin_features", "arguments": {} })
```

- `getAnglesV2` is `true`: follow Step 1 and the rest of this file.
- `getAnglesV2` is `false` or missing, the tool does not exist, or the call fails: read
  `${CLAUDE_PLUGIN_ROOT}/skills/get-angles/references/v1.md` (this skill's own `references/`;
  do not search for it) and follow its steps instead of this file's. Do not tell the user about
  this check.
  This plugin's root is `${CLAUDE_PLUGIN_ROOT}`: wherever `references/v1.md` writes
  `<plugin_root>`, write this path out in full.
  The tool is read-only, so `crm_read_tool` must accept it; a refusal counts as a failed call.

Call it once per request. Do not retry it.

## Step 1 — Get the domain

- The user gave a domain (`stripe.com`): use it as-is.
- The user gave a name: resolve it through `crm_read_tool`, never `crm_view_tool`. This step is
  for you, and a view hides the rows you need.

```
crm_read_tool({ "name": "crm:find_company", "arguments": { "name": "<company name>" } })
```

One confident match: take its `domain`. Several plausible matches: ask which one with
`AskUserQuestion`. Never take the first result silently. No match: say the company was not
found and stop.

A match with `source: "external"` is a company nobody saved in the CRM. Use its domain the same
way. The route graph can know it.

## Step 2 — Ask for the view

```
crm_view_tool({ "name": "crm:get_company_angles", "arguments": { "domain": "<domain>" } })
```

Make the view call once. The only reason for a second view call is a company you just added in
"When the company is not in the CRM". Do not call it again with `www.`, a different suffix or a
guessed domain. Make no other call for the answer.

When the view renders, the user sees every route. The text you get back keeps the single
values and replaces each list with its count (`pathsCount`, `contactsCount`). `bestWayIn`,
`card` and `emptyReason` stay whole. Each `card` entry carries `kind`, `title`, `side`, `name`,
`role` and `companyName`.

### If the tool has no view

Views are enabled per organisation. The call may answer:

> CRM tool 'get_company_angles' has no view — call it with crm_call_tool instead.

That is a normal answer. Repeat the same call once through `crm_read_tool`, then answer from the
full response as text (Step 3, "Without a view"). Do not retry `crm_view_tool`, and do not tell
the user about the message.

## Step 3 — Answer in words

### With a view

The user sees every route. Write a short answer of at most three short paragraphs from
`bestWayIn`. Give each person's full name once; after that, use the first name or a pronoun.
1. **The direct hit leads.** When `card` is present, it is the board's bingo card and holds the
   direct hits: up to three entries, each with `kind`, `title`, `side` and the person's name and
   role. Open with those entries, in order. Say who each person is and why they matter, in one
   sentence per entry. Name each person once. Never add, drop or reorder an entry, and never
   invent one: take every entry from `card`. When `card` is absent or empty, use the stand-in: a
   direct hit is `bestWayIn.introducer` when `bestWayIn.reaches` is absent, or when the response
   says the introducer works at the target. Open with who they are and why they matter, then say
   that is the way in. When there is no direct hit, open with the best route. Never invent a
   direct hit: take it only from the response.
2. **At most two routes, each with band and score.** The routes are `bestWayIn` and
   `bestWayIn.next`. When `bestWayIn.reaches` is present, say to ask `introducer` for an
   introduction to `reaches`, with the band word first and `routeScore` out of 5 in brackets after
   it: "Strong (4.3)". Never write "(Strong, 4.3)". Skip a route whose person already led the
   answer from `card`. Add one backup route only when `bestWayIn.next` is present: it has the
   shape of `bestWayIn`, with its own band and score. Add no backup when it is absent. Never pick
   a backup from `paths[]`. Take the band from the server. Never work it out from the score. Say
   the word from the table below.
3. **One offer, last.** End with one offer: draft the note to the person to contact.

| `routeBand` | Say |
|---|---|
| `thin` | Weak |
| `fair` | Medium |
| `strong` | Strong |

Never cite how many people an introducer knows, or any other mutual count. Never say the
routes are in the view, and never list the routes again. Say each route once, in one sentence.

Example, for a response with no `card`, where the introducer works at the target and also reaches a decision maker:

> Morgan Winter works at Ziegler as VP of Partnerships. That is your way in.
>
> To reach the CEO, Dan Hermann, ask Morgan for an intro, Strong (4.3). Backup: Jenny Poth can reach Neil Borg, Head of Healthcare M&A, Strong (4.0).
>
> Want me to draft the note to Morgan?

Example, for a response whose `card` holds two entries, a former colleague of the user at the target and a saved contact there:

> Priya Nair is a Partner at Ziegler and worked with you at Northwind. Sam Ortiz, Ziegler's Head of Platform, is also in your contacts. Both are direct hits.
>
> To reach the CEO, Dan Hermann, ask Morgan Winter for an intro, Strong (4.3).
>
> Want me to draft the note to Priya?

### Without a view

Use the same three parts (direct hit, at most two routes, one offer). The skill never names a route the server did
not pick, so it does not choose one from `paths[]`.

### When there is no best way in

When `bestWayIn` and `emptyReason` are both absent, say "There is no strong way in." and stop,
with or without a view.

### When the answer is empty

`bestWayIn` and `paths[]` can be absent. Read `emptyReason`. When it is `domain_not_found` for a
`source: "external"` match from Step 1, go to "When the company is not in the CRM" instead.
Otherwise say the sentence for the reason, and stop. Do not pad the answer with weak routes.

| `emptyReason` | Say |
|---|---|
| `domain_not_found` | "<domain> is not linked to a company in your CRM." |
| `company_not_loaded` | "<Company> is saved in your CRM but has not been opened yet. Open it once in the CRM, then ask again." |
| `company_not_found` | "The CRM could not load the record for <Company>." |
| `contact_pool_above_threshold` | "Your contact list is too large for this search." |
| `no_shared_employers` | "You and the people there share no past employer." |
| `only_unreachable_paths` | "There are shared employers, but each route goes through someone not saved in your CRM." |

### When the company is not in the CRM

This section runs only when the call answered `domain_not_found` for a `source: "external"`
match the user confirmed in Step 1. A domain the user typed, or a `source: "crm"` match, never
leads here: there is no name to take, or the record already exists.

Show what is about to happen and ask once, with `AskUserQuestion` and the options
`"Add company"` / `"Cancel"`:

> **Add <Company> to your CRM?** <company name> (<domain>), from the company search.
> The whole team will see this record. Then I'll search for routes.

Continue only on `"Add company"`. Anything else: stop and tell the user nothing was changed.

```
crm_call_tool({
  "name": "crm:create_company",
  "arguments": { "name": "<company name>", "fields": { "website": "https://<domain>" } }
})
```

Take the name and the domain from the `find_company` match the user confirmed. Then repeat the
Step 2 call once. If it answers `domain_not_found` again, say "<Company> is saved, but its
routes are not ready yet. Try again later." and stop. Never add the company twice. Any other
empty answer: say its `emptyReason` from the table above and stop.

## Out of scope

Adding the company is the only write. The skill does not draft an introduction email or create
a contact. When the user asks for an email, write the message in chat from the answer, and let
them send it.
