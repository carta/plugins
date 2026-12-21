---
# This skill degrades when the Home tool is absent for an organization.
name: carta-crm-home
description: >
  Renders the Carta CRM Home: a landing view with pipeline by stage, recent
  contacts, deals, object counts, latest notes, this week's meetings, and a
  directory of the prompts the plugin supports.
  Use this skill when the user says things like "carta crm home", "show my crm
  home", "my crm dashboard", "crm landing page" or "/carta-crm-home". Read-only.
  Do NOT use it to publish a page: to publish
  the Home as a bookmarkable page, use carta-crm-home-build. For deal flow added
  over time, by stage, source, region or deal lead, use carta-crm-deal-flow-analytics.
  For what is in the pipeline or a list of deals, use carta-crm-search-deals.
  Do NOT use it to look up a specific record: name the record instead and Claude
  picks the right search skill. Do NOT use it for a fund firm's Carta Home
  (carta-investors' carta-home-build) or a company's cap table home
  (carta-cap-table's carta-captable-home-build).
allowed-tools:
  # Carta MCP, under each production server name — Cowork names the connector by UUID.
  - mcp__carta__crm_call_tool
  - mcp__claude_ai_Carta__crm_call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__crm_call_tool
  - mcp__carta__crm_read_tool
  - mcp__claude_ai_Carta__crm_read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__crm_read_tool
  - mcp__carta__crm_view_tool
  - mcp__claude_ai_Carta__crm_view_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__crm_view_tool
  - Skill(carta-crm:carta-crm-tutorial)
  - Skill(carta-crm:carta-crm-home-build)
version: 1.0.0
model: inherit
---

<!-- carta:plugin-version -->
<carta-plugin>carta-crm:1.23.1</carta-plugin>

# Carta CRM Home

The Home is one view tool call, made once Step 0 has answered. The server decides which cards this organization may see,
and the view fetches each card itself, in parallel. Your job is to render it as soon as Step 0 answers,
then read what the call returned.

**Speed is the contract.** The user must see the card placeholders within seconds of the
command. So the render comes straight after Step 0: no manifest read before it, no question
before it and no hand-off before it.

**Prerequisite:** the Carta CRM MCP connector, with `crm:get_crm_plugin_features` available.

## Step 0 — Read the plugin features

The Home is the Carta app this conversation opens, so do not call the Carta `welcome` tool before
it: its connection card would draw first and push the Home down. Make this call first, alone:

```
crm_read_tool({ "name": "crm:get_crm_plugin_features", "arguments": {} })
```

It returns `{ "pluginV2": boolean, "homeV2": boolean }` for the acting user.

- `pluginV2` is `true`: follow Step 1 and the rest of this file.
- `pluginV2` is `false`, the tool does not exist, or the call fails: read
  `${CLAUDE_PLUGIN_ROOT}/skills/carta-crm-home/references/v1.md` (this skill's own `references/`; do
  not search for it) and follow its steps instead of this file's. In all three cases,
  continue silently. Mention the check only when the user asks why the Home is unavailable.

Call it once per request. Do not retry it. The tool is read-only, so `crm_read_tool` must
accept it; a refusal counts as a failed call.

## Step 1 — Render the Home

Unless the user named a page with a build or publish verb (see "A page instead of the
chat" below), make this call next:

```
crm_view_tool({ "name": "crm:get_crm_home", "arguments": {} })
```

The view renders the shell and then fetches every available card itself, in parallel,
each with its own timeout. **Do not call the card tools yourself.** They are
`get_crm_home_pipeline`, `get_crm_home_contacts`, `get_crm_home_deals`,
`get_crm_home_counts`, `get_crm_home_notes` and `get_crm_home_meetings`, and calling
them here duplicates every fetch the view is already making. Do not call
`crm_call_tool` on `crm:get_crm_home` when the view answered: it already returned the manifest.

The user sees every card on screen, so do not re-list the cards' rows as text.

Read the card set from the returned manifest rather than from this list. The server ranks
the cards by the caller's own measured tool use, so both which cards appear and the order
they appear in vary per user.

### If the view is unavailable

If `crm_view_tool` answers that `get_crm_home` has no view, the MCP App bundle is off for
this organization. Retry that one call verbatim through
`crm_call_tool({ "name": "crm:get_crm_home", "arguments": {} })`, summarise the manifest it
returns (Step 2 reads `firstTimeUser` from it), and say the interactive Home needs the CRM
UI enabled. Do not retry `crm_view_tool`.

### If the tool does not exist

The Home is behind a rollout flag. When it is off the server does not register
`get_crm_home` at all, and the call fails with an unknown-tool error. That is a normal
answer for an organization outside the rollout, not a failure.

**What you do next depends on what the user asked for.**

| The user asked for | Do this |
|---|---|
| The Home itself, a dashboard, or `/carta-crm-home` | Say the Home is not switched on for their organization, and offer what they can ask for instead |
| Something a card would have shown, such as "what's in my pipeline today" | Answer the question through the skill that owns it, here `carta-crm-search-deals`. Do not mention the Home |

The second row is the important one. A phrase like "what's in my pipeline today" is a real
question that the plugin already answers, so leaving the user with "the Home is off" would
take away an answer they used to get.

**Never assemble a substitute Home.** Do not call `search_deals`, `search_tasks`,
`list_calendar_events` and the rest to imitate the card set. Handing one question to the
skill that owns it is fine, because that skill runs its own access checks. Building a
Home-shaped panel yourself runs none of the card gating, so it can show an organization
something it is not entitled to see.

## Step 2 — Offer the tutorial to a new or lapsed user

The manifest carries `firstTimeUser`, from the view call or from the fallback call. When it is `true`, the user
is new to the CRM MCP or has not used it for a while. Offer the walkthrough in one line,
after the Home:

> New here? Say "show me around" and I'll walk you through what the plugin can do.

Invoke the `carta-crm-tutorial` skill only when the user accepts. The Home is already on screen, so
the user is never kept waiting for it. When `firstTimeUser` is `false` or absent, say
nothing about the tutorial.

## Step 3 — Close with the escape hatch

A third answer exists, and it looks like success: `crm_view_tool` returns the manifest, no
error, and the host mounts nothing. You cannot tell that apart from a Home that rendered —
you never see the view — so do not guess, and do not claim it rendered.

Say one line after the call, only when the published page is available (see "A page instead of the chat"):

> If nothing appeared above, say "publish my crm home" and I'll give you a page instead.

One sentence costs a reader nothing and turns a blank surface into the page. Leave it out
where the page is unavailable. Never name a page this surface cannot produce.

## A page instead of the chat

The `carta-crm-home-build` skill publishes the Home at a stable URL the user can bookmark.
It takes many more steps than the view, so it is never the default and you never ask
"page or chat?". The conversation is the floor and the default.

Hand a page request to `carta-crm-home-build` only when that skill is in your skill list and
the `Artifact` tool is present. The build skill is internal, so a published install may not
carry it. Never invoke a skill you have not seen. Without the `Artifact`
tool this surface cannot publish at all.

Build the page only when the user names it with a build or publish verb, such as "publish
my crm home", "pin it", or "give me a link I can bookmark". In that case invoke
`carta-crm-home-build` instead of Step 1 and do not render here as well. When either is
missing, say in one line that a bookmarkable page is unavailable here, then render in the
conversation. A plain "show my crm home" names no page, so render in the
conversation.

## What the cards mean

| Card | Shows | When it is missing |
|---|---|---|
| Pipeline by stage | Open deals grouped by stage | Absent from the manifest when the deals module is off |
| Contacts added recently | Contacts added in the last 30 days | Never |
| Deals | The tenant's deals | Absent from the manifest when the deals module is off |
| Your CRM at a glance | Object counts across the tenant | Never |
| Latest notes | The most recent notes | Never |
| Meetings this week | The user's next seven days | Present but unavailable, with a reason, when interaction tracking is off |
| What you can ask | Prompts the plugin supports | Never. It is static and always renders |

Two gates behave differently, so a card goes missing in two different ways. A module
gate drops its card from the manifest entirely, because a tenant that does not buy the
module should not see the tile. An interactions gate keeps the card and marks it
unavailable with a reason, because an absent tile would be indistinguishable from a
genuinely empty week.

A card the manifest marks unavailable carries a `reason`. Report the reason if the user
asks why a card is absent. Do not offer to enable it: these are tenant permissions, not
user settings.

## After rendering

The Home has two exits. Point at whichever fits:

- a link on a card, which opens that record in the CRM web app;
- a prompt from the directory, which the user sends as their next message.

If the user picks a prompt, let the normal skill routing handle it. Do not try to answer
from the Home's payload.

## Notes

**Never render tenant data unlabelled.** The manifest names the organization, and the
view stamps it on every card. When `realOrganization` is present the user is Carta staff
viewing another tenant, and the view shows a banner. Do not remove or summarise away
either signal.

**The Home is read-only.** It never writes. If the user asks to change a record from
here, hand off to the matching add or update skill.
