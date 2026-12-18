---
name: carta-crm-get-angles
description: >
  Finds the best warm introduction path into a target company through the user's network.
  Use this skill when the user says things like "find intro angles into [company]", "how can I
  get introduced to [company]", "who do I know at [company]", "warm intro to [company]", "find
  connections at [company]", "how do I reach [company]", "warm intro into [company]", "get me an
  intro to [company]", "introduce me to someone at [company]", "who should I talk to at
  [company]", "best way into [company]", typos such as "warm into [company]", or "/carta-crm-get-angles".
  Input: a company name or domain. Output: the Angles view for that company and a short answer
  with the direct hits, the five strongest routes and one next step. Do NOT use it to look up or
  list contacts at a company with no intro question: use carta-crm-search-contacts for that.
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
  # The steps in references/v1.md, which run while the carta-crm-get-angles v2 feature is off
  - list_connectors
  - Artifact
  - ToolSearch
  # Prefix-agnostic: outside claude.ai web chat the mail connector's prefix is a session
  # UUID. Both cases, because glob matching is case-sensitive.
  - mcp__*Gmail*__create_draft
  - mcp__*gmail*__create_draft
  - Bash(cp "${CLAUDE_PLUGIN_ROOT}/skills/carta-crm-get-angles/assets/route-map.html" *)
  - Read
  # The route map the v1 steps copy, fill in and deliver: one file name, nothing else.
  - Edit(//**/get-angles-route-map.html)
  - Write(//**/get-angles-route-map.html)
version: 1.0.1
model: inherit
---

<!-- carta:plugin-version -->
<carta-plugin>carta-crm:1.23.0</carta-plugin>

## Overview

The user wants into a company they have no relationship with. Answer the question they
actually have: **who do I talk to, and through whom?** The server ranks the routes and the Carta CRM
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
  `${CLAUDE_PLUGIN_ROOT}/skills/carta-crm-get-angles/references/v1.md` (this skill's own `references/`;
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
values and replaces each list with its count (`pathsCount`, `contactsCount`, `cardPeopleCount`).
`bestWayIn`, `card`, `topRoutes`, `nextStep` and `emptyReason` stay whole. Each `card` entry carries
`kind`, `title`, `side`, `name`, `role`, `companyName` and `line`.

### If the tool has no view

Views are enabled per organisation. The call may answer:

> CRM tool 'get_company_angles' has no view — call it with crm_call_tool instead.

That is a normal answer. Repeat the same call once through `crm_read_tool`, then answer from the
full response as text (Step 3, "Without a view"). Do not retry `crm_view_tool`, and do not tell
the user about the message.

## Step 3 — Answer in words

### With a view

The user sees every route. Write a short answer from the response. Give each person's full name
once; after that, use the first name or a pronoun. Write no title such as "Angles into
<Company>", and no "Best way in" heading. Use the server's words as sent: never compute a band,
a score or an order.

1. **The direct hit leads.** When `card` is present, it is the board's bingo card and holds the
   direct hits, the people at the target the user can talk to directly: each entry has `kind`, `title`, `side` and the
   person's name and role. Open with up to three direct hits, in the server's order. For each
   one, say in one sentence who the person is: their role and the entry's `line` (the lists they
   are on and who knows them), as sent. Name each person once. Never add or reorder an entry, and
   never invent one: take every entry from `card`. When `card` is absent or empty, use the stand-in: a
   direct hit is `bestWayIn.introducer` when `bestWayIn.reaches` is absent, or when the response
   says the introducer works at the target. When there is no direct hit, open with the first
   route. Never invent a direct hit: take it only from the response.
2. **The five strongest routes.** Take them from `topRoutes`, in its order, up to five, one per
   introducer. For each route, say the introducer, the person they reach, the strength label and
   the overlap label. Write the strength label as the server sends it. When a route has only
   `routeBand` and `routeScore`, write the band word first and `routeScore` out of 5 in brackets
   after it: "Strong (4.3)". Never write "(Strong, 4.3)". Write the overlap label as sent, with
   its dates and its age. Skip a route whose person already led the answer as a direct hit.
   When the response has no `topRoutes`, take the first routes of `paths[]` in its order, up to
   five, and skip a route whose introducer you already named. When `paths[]` is only a count,
   the routes are `bestWayIn` and `bestWayIn.next`. Take the band from the server. Never work it
   out from the score. Say the word from the table below.
3. **Who to talk to first, and one next step, last.** When there is a direct hit, the next step
   is the call to action of the first direct hit, never a ranked route. Say "Talk to <name>
   first." and offer to draft the note to that person. When the entry's `line` names a colleague
   who knows them and the user does not, offer to draft the ask to that colleague instead. Do not
   use `nextStep` when there is a direct hit: the server builds it from the first ranked route,
   not from the direct hits. When there is no direct hit, the person to talk to first is the
   introducer of the first route. Use `nextStep` when the response has it. Otherwise offer to draft
   the note to that introducer.

| `routeBand` | Say |
|---|---|
| `thin` | Weak |
| `fair` | Medium |
| `strong` | Strong |

Never cite how many people an introducer knows, or any other mutual count. Never say the
routes are in the view. Never list more than five routes. Say each route once, in one sentence.

Example, for a response with no `card` and no `topRoutes`, where the introducer works at the target and also reaches a decision maker:

> Contact A works at Example Co as VP of Partnerships. That is your way in.
>
> To reach the CEO, Person B, ask Contact A for an intro, Strong (4.3). Contact C can reach Person D, Head of Healthcare M&A, Strong (4.0).
>
> Talk to Contact A first. Want me to draft the note to Contact A?

Example, for a response whose `card` holds two entries and whose `topRoutes` holds two routes:

> Contact E is a Partner at Example Co and worked with you at Old Co. Contact F, Example Co's Head of Platform, is on your Portfolio list and known to Teammate G.
>
> - Contact A can reach the CEO, Person B, Strong (4.3), Worked together at Former Co, 2019 to 2022, 3 years ago.
> - Contact C can reach Person D, Head of Healthcare M&A, Medium (3.1), Both at Prior Co, 2015 to 2018, 7 years ago.
>
> Talk to Contact E first. Want me to draft the note to Contact E?

### Without a view

Use the same three parts (direct hits, up to five routes, one next step). The skill takes routes
in the server's order and never ranks them itself.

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
