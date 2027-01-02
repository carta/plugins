---
name: carta-data-collection
description: >-
  Data collection for an investment firm's portfolio companies — asking them for financials, KPIs
  and documents, managing what has been asked, and the data collection companion page. TRIGGER on
  data collection, collecting financials or KPIs, or requesting or chasing portfolio company
  reporting: the roster ("which companies do I collect from"), a send, a schedule ("collect
  financials every quarter"), standing requirements ("always ask Meetly for a board deck") and
  changes to either, the fiscal year, status and past requests ("who is overdue", "when did we
  last request data from Meetly?", "show me the requests page"), reminders, reopening an
  answered request, whether submitted numbers look right, the firm's own metrics and document
  types, and who is asked or copied ("add Dana to these companies"). Also a
  request handed over from the investments companion. NOT FOR: entering, extracting or editing
  numbers a company has already sent; how a holding is doing or its figures; LP or investor
  contacts.
user-invocable: true
model: inherit
allowed-tools:
  - mcp__carta__get_current_user
  - mcp__carta__search_tools
  - mcp__carta__call_tool
  - mcp__carta__read_tool
  - mcp__carta__list_accounts
  - mcp__carta__list_contexts
  - mcp__carta__set_context
  - mcp__carta__break_the_glass
  - mcp__carta__view_remote
  - mcp__carta__view_remote_panel
  - mcp__carta__companion_hub__mutate__navigate
  - mcp__carta__skill_checkpoint
  - mcp__claude_ai_Carta__get_current_user
  - mcp__claude_ai_Carta__search_tools
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__list_accounts
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__set_context
  - mcp__claude_ai_Carta__break_the_glass
  - mcp__claude_ai_Carta__view_remote
  - mcp__claude_ai_Carta__view_remote_panel
  - mcp__claude_ai_Carta__companion_hub__mutate__navigate
  - mcp__claude_ai_Carta__skill_checkpoint
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__get_current_user
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__search_tools
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_accounts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__set_context
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__break_the_glass
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__view_remote
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__view_remote_panel
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__companion_hub__mutate__navigate
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__skill_checkpoint
  - mcp__remote-devices__Claude_Browser__preview_start
  - mcp__remote-devices__Claude_Browser__navigate
  - mcp__remote-devices__Claude_Browser__tabs_context
  - mcp__remote-devices__Claude_Browser__javascript_tool
  - mcp__Claude_Browser__preview_start
  - mcp__Claude_Browser__navigate
  - mcp__Claude_Browser__tabs_context
  - mcp__Claude_Browser__get_page_text
  - mcp__ccd_view__show_pane
  - enable__mcp__remote-devices__Claude_Browser
  - AskUserQuestion
  - Skill(carta-investors:carta-portco-financials-and-kpis)
  - Skill(carta-investors:carta-investment-companion)
  - Read
  - ToolSearch
---

<!-- carta:plugin-version -->
<carta-plugin>carta-investors:7.124.13</carta-plugin>

> **If this plugin's files can't be found:** a path that still shows an unreplaced `${…}` variable, or a "not found" when you read or run one of this skill's files, means the skill loaded before this session's computer link was ready. Invoke this skill once more with the Skill tool and use the paths that copy gives. If they're still unreplaced, tell the user Carta's plugin files aren't available in this session yet (link your computer, then ask again) and stop. Don't search the disk for them.

# Data collection

Data collection for an investment firm's portfolio companies. Step 0 asks what reading cannot
answer; Step 1 resolves the firm and Step 2 gates on its settings; all three apply to every
action. Step 3 routes to the action's own reference, which carries the procedure.

## Step 0 — Ask what reading cannot answer

> **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-data-collection", checkpoint_label="skill_started")` before proceeding. `<SERVER>` is the one Carta MCP server, of those `allowed-tools` grants `skill_checkpoint` on, that this session is connected to. If the tool is deferred, load it first with `ToolSearch(query: "select:mcp__<SERVER>__skill_checkpoint")`. If it is still unavailable, or any checkpoint call fails, carry on: checkpoints never stop a run. A run that has not recorded `skill_started` records no other checkpoint.

Each run records each checkpoint at most once, and exactly one of `skill_finished` or `skill_failed`. A step reached again later in the same run (the read that checks what the user sent from a form, a second action in the same conversation, the form opened again) does not checkpoint again.

Before any read, name the unknowns Carta cannot supply. If reading Carta could produce the
answer — "last quarter", "our roster", "what we usually ask them for" — read; never ask for what
a read can answer. If neither a read nor a form could produce it — which of three firms of the
same name is meant, whether the request is even about data collection — ask for **all** of them
in one `AskUserQuestion`, before spending calls on the rest of the task.

**"These", "this company", "here" point at the companion page.** Once the companion has opened
in Claude's panel in this chat, do not read `tabs_context`: the panel's page cannot be read. Take
"these" or "this company" from the requests or company your last reply was about, and name the
period, statuses and companies before any confirmation; when the last reply was about none, ask.
In a chat where the companion never opened in the panel, when the user refers to what is
on the page without naming it, read the open companion tab's URL before asking which one —
`references/companion.md`, "What the page shows now". Ask only when no companion tab is open
or its URL does not narrow to what the request needs. A tab counts only when its host matches:
the host of the server the firm is resolved on, or, with no firm yet, of a connected Carta
server's `base_url` (a firm read from the tab is used only on the server it came from). When the
tab shows the hub's Investments page or one company's page and the message is about it, the request is not data collection: hand it
over as that file's "When the tab shows the hub's Investments or a holding page" says.
Only reading the URL needs a browser tab. Once the companion has opened in Claude's panel, a
message about the firm's investments or a holding is handed over the same way: pass the
`environment` that `get_current_user` gives on the Carta server this run uses, the firm's name and
its `organization_pk` as `owner_id`, and the company the user named or your last reply was about,
when you invoke the skill.

Two boundaries keep this cheap rather than chatty. Reads that discover what the user did not
know to say — a document type that does not exist, a company on a different fiscal year — are
the skill's value; this step never trades them away, it only moves the questions reading cannot
answer to the front. And when the firm itself is not among the unknowns, fire Step 1's firm
resolution in the same reply as the question, so the wait costs nothing.

**"Financials" means the balance sheet, P&L and cash flow statement.** Wherever a request says
it, alone or beside KPIs and metrics, it goes to the form as files, never as metrics alone
(`references/request-setup-view.md`, "Financials" always goes in `file_names`).

**A form asks better than you do, so never ask for what one collects.** A send or a schedule
opens the request setup form — the companion page when
`data_collection__get__request_setup_link` answers `enabled: true`, else
`data_collection:view:request_setup` (see `references/request-setup-view.md`, "Open it") — and a
requirements change opens the requirements editor — the companion page when
`data_collection__get__requirements_edit_link` answers `enabled: true`, else
`data_collection:view:requirements_edit` (see `references/requirements-edit-view.md`, "Open it"). Those forms own **one-off or recurring**,
the companies, the period and due date, the cadence and date rules, and the files and metrics — and
they show the firm's actual roster, vocabulary and open periods, which a question cannot. "Set up
data collection" with nothing more is the form, opened at once with no company params: it comes up
with every company on the roster ticked and the user narrows it there. **No question comes before
the form**, not about companies, not about one-off or recurring. So an ambiguous company or a
metric name matching two is **not** a Step 0 unknown: it is a prefill the form resolves, or a choice
the user makes inside it. Read `references/request-setup-view.md` before asking anything on those
paths.

What is left for Step 0 is what no form covers: which firm is meant when the name matches several
accounts, whether an ambiguous request is even about data collection, and the audience — the one
field `request-setup-view.md` allows as a bare question. A way of choosing companies the roster
cannot filter — by amount invested, ownership, stage, geography — is answered in one line, not
researched: companies are picked by name, fund or tag, so say that Carta cannot filter on the
figure they named and open the form for them to tick the companies they mean. Do not go reading
fund data to work the list out yourself.

## Step 1 — Resolve the firm

Every command needs the firm's integer `organization_pk`, so resolve it first.

**Handed over from the investments companion.** When the arguments name the firm with its
`organization_pk` and an `environment` (the investments companion passes both), call
`get_current_user` on each Carta server and use the one whose `environment` matches for every
call from here on. No server matches → say this session isn't connected to that Carta
environment, and stop: the same `organization_pk` is another firm elsewhere. With the match, that
`organization_pk` is the firm: skip the lookups below and carry on from Step 2 with it. A company
the arguments name is the company the request is about. Answer as this skill without saying the
conversation moved to another skill. The hand-off skips Step 1's lookups only: Step 2's settings
read and its "Open the companion now" still run, and the investments page the pane shows is not
the companion tab.

1. Call `list_contexts` to check for an active firm and get its name. Fire
   `search_tools({"query": "data collection"})` in parallel — it has no dependency on the result.
2. If `org_pk` is not already cached in this session, call `list_accounts` with
   `search: "<firm name>"` to resolve it. Read the integer from `organization_pk:<n>`.
   **Never call `list_accounts` without the search filter** — unfiltered it returns 200+
   accounts.
3. Resolve which candidate to use, by how many came back:

   | Candidates | Do this |
   |---|---|
   | 1 | Use it. Say the name in plain text; do not ask. |
   | 2 or 3 | Settle it yourself — see below. Only ask if that fails. |
   | 4 or more | List them by name and ask which one. |

4. Call `set_context` only if the resolved firm differs from the active one.
5. Cache `org_pk` for the rest of the session. On re-entry, reuse it and skip `list_accounts` —
   `list_contexts` still runs, to catch a firm change.

### Two or three candidates — resolve it without asking

Run Step 2's settings check on **every** candidate, in parallel, in one reply. Then:

| Result | Do this |
|---|---|
| Exactly one has data collection enabled | Use it. Say which firm you picked and move on. |
| None has it enabled | Say data collection is not set up for any firm of that name. Then `AskUserQuestion`: `Try a different firm name` / `Cancel`. When every candidate answered a permission error, say the user has no data collection access at those firms instead, as Step 2 words it. |
| More than one has it enabled | Now ask, listing only the enabled ones. |

A firm the user cannot reach comes back as a 404 or a permission error — that counts as not
enabled, so it drops out of the running without a question. A `break_the_glass_required` is not
a drop-out and not a reason to elevate yet: the candidate stays in the running with its settings
unknown. When it is still viable, ask which firm, and elevate only for the one the user picks.

**Do not ask while the answer is still discoverable.** A name that matches three accounts, only
one of which collects data, has one real answer; asking makes the user do the elimination you can
do yourself. Asking is right only when two or more are genuinely viable, or there are too many to
check cheaply.

Because this already fetched the settings, do not repeat the call in Step 2 — carry the response
for the firm you picked.

**The two ids are different.** `list_contexts` returns `firm_id`, a UUID used for Snowflake.
The data collection commands need the **integer** `organization_pk` from `list_accounts`.
Sending the UUID gives a 404.

Never show either id to the user. Use the firm's name.

## Step 2 — Check the firm's settings

Skip this if Step 1 already fetched them while resolving between candidates — reuse that response
rather than calling again.

```
read_tool({"name": "data_collection__get__firm_settings",
           "arguments": {"organization_pk": "<org_pk>"}})
```

**Stop unless `data_collection_enabled` is true** — without it the firm collects no data. A 404
means the firm has no data collection configuration at all — treat it the same way and do not
retry. Say *"Data collection isn't set up for &lt;firm&gt; yet"*, then `AskUserQuestion`: `Try a different firm` / `Cancel`.

A permission error (`role_required`) is not the same as off: the user is in the firm but has no
data collection access there. Say *"You don't have data collection access at &lt;firm&gt;. A firm
admin can give it to you in the firm's settings."*, never that data collection isn't set up, and
do not call other data collection commands for that firm. Then `AskUserQuestion`: `Try a different
firm` / `Cancel`.

Hold the whole response. `flexible_data_collection`, `cadence` and `organization_name` are inputs
to the actions, not gates here. `flexible_data_collection` is the one that follows the dashboard —
a firm with it can have several requests for one company in one period, and can collect for any
period rather than only its own cadence. Call it flexible data collection, never "the v2
dashboard". `organization_name` is the firm's own name and is what the standard email wording
opens with — take it from there rather than from however the user happened to phrase the firm.

**Open the companion now.** When the gates pass and the response carries `_links.companion`,
follow `references/companion.md`, "The first open", in the same reply: it says when the
companion opens or moves for this firm, and on which URL.

## Step 3 — Route to the action

| The user wants to | Read and follow |
|---|---|
| Set up data collection, collect from companies, send or schedule — and has not said one-off or recurring | `references/request-setup-view.md`. Do not ask which; the card's Type row offers both. With no companies named, open it with no company params; the roster comes up with every company ticked |
| Send or schedule to companies picked by a figure the roster cannot filter — amount invested, ownership, stage | Say Carta cannot pick companies by that; it can by name, fund or tag. Open the request setup form empty, as `references/request-setup-view.md`, "Open it", says. Never derive the list from fund data |
| Send requests for a period — one-off | `references/request-setup-view.md` first, then `references/send-request.md` |
| Set up recurring collection | `references/request-setup-view.md` first, then `references/recurring-schedule.md` |
| Send or schedule, having already dictated the whole request | `references/send-request.md` from Step 1, or `references/recurring-schedule.md` from "The contract" |
| Know which companies they collect from | `references/send-request.md`, Step 2 alone |
| Know what already collects on a schedule | `references/recurring-schedule.md`, "Nothing duplicated" alone |
| Change what a company is normally asked for | `references/requirements-edit-view.md` first, then `references/data-requirements.md` |
| Change what a company is normally asked for, having already stated the full new set | `references/data-requirements.md`, from Step 1 |
| Know what a company is normally asked for | `references/data-requirements.md`, Step 1 alone |
| Ask this period for what last period asked, possibly changed — the requirements carry over | `references/roll-forward.md` |
| Send to the same companies as last time, nothing said about what to ask | `references/request-setup-view.md`, "Companies the prompt picks" — the form, with `recent_companies` |
| Change a request that has already been sent | `references/edit-requests.md`, part A |
| Change or stop an existing schedule | `references/edit-requests.md`, part B |
| Read or change a company's fiscal year | `references/fiscal-year.md` |
| Ask why a period covers the wrong months | `references/fiscal-year.md`, reading alone |
| Know who has answered and who has not | `references/status-and-overdue.md`, Steps 1 to 3 |
| Know who a request already sent went to — "who was the recipient", "who did we email" | `references/status-and-overdue.md`, "Who a sent request went to" |
| Know which companies have not been asked — "who didn't we request data from recently", "who has no request this year" | `references/status-and-overdue.md`, "Companies with no request" |
| Send to, or change the requirements of, a company whose collection is turned off — or turn it back on | `references/data-requirements.md`, "Turning collection back on", first |
| Know what each company sent for a period and what is missing — "which documents came in", "who has not sent their board deck", a document submission tracker | `references/submissions.md` |
| See the files a company uploaded — names, dates, download | `references/submissions.md`, Step 4 alone |
| Chase the companies that have not answered | `references/status-and-overdue.md`, from Step 1 |
| Reopen a request a company already answered, or one that closed with nothing submitted, so it can submit again — "let them resubmit", "reopen the portal" | `references/reopen-request.md` |
| Collect a number Carta does not offer | `references/custom-metrics.md` |
| Change the description or name of a metric the firm made | `references/custom-metrics.md`, "Change a metric of the firm's own" |
| Merge two of the firm's metrics, or fold an old metric's history into a renamed one | `references/merge-metrics.md` |
| Ask for a document Carta has no type for | `references/document-types.md` |
| Know who is contacted about a company | `references/contacts.md`, Step 1 alone |
| Ask why a contact seems to be missing, or who a company's request is addressed to | `references/contacts.md`, Step 1 alone |
| Change who is contacted, on any number of companies | `references/contacts.md`, from Step 1 |
| Know whether the submitted numbers look right — "does anything look wrong", "check the numbers" | `references/period-comparison.md` |
| Get numbers out of a newsletter, deck or email a company already sent, or upload a document the firm has for a company | Hand it over — see "A document the firm already has goes to its skill" below |
| Extract a file a company uploaded to its request | Hand it over — see "A submitted file goes to its session" below |

**Extraction is not collection.** Reading numbers out of a newsletter, a board deck or an email a
company already sent is extraction — a separate capability, and not something a request does. A
company that says "pull it from our newsletter" is declining the request, and this skill cannot
pull anything. Say so in one sentence, without promising it, and offer what collection can do: ask
the company to upload that same newsletter or deck as its response — the `DECK` file type covers
investor updates — so it answers with what it already writes.

**A document the firm already has goes to its skill, without asking.** When the user hands over a
file or figures for a company to get into Carta ("upload LiveKindly's balance sheet", "extract
the financials from this file", a newsletter the firm already has), and `carta-investors:carta-portco-financials-and-kpis` is in this
session's skill list, invoke it with `upload <path>` (comma-separated for several files, no
arguments for a paste), mid-flow or not. Uploading it does not answer a request and needs none.
Do not ask which skill to use, and do not name the skill to the user. When it is not listed, say
in one sentence that uploading a document isn't available in this chat.

**A submitted file goes to its session, without asking.** Carta can open an extraction session
for the files a company submits to its request. When the user asks to extract one ("extract the
balance sheet LiveKindly submitted") and `carta-investors:carta-portco-financials-and-kpis` is listed, invoke it with
`review org-id=<organization_pk> environment=<environment>`, the `environment` the companion handed
over; leave `environment=` out when this run read none. Add the company and the user's words, e.g.
`review org-id=3849 environment=sandbox LiveKindly — "extract the balance sheet LiveKindly submitted"`. That skill
lists the sessions ready to review, the company's first, and opens the one the user picks, or says
the submission has no session to review there. When
it is not listed, say in one sentence that extracting a submitted file isn't available in this
chat.

**Defining is not collecting.** A custom metric and a firm's own document type are both
definitions: creating one adds it to the firm's vocabulary and asks nobody for anything. Asking a
company for it is a separate step — and there are two, this send alone or what the company is
always asked for, which is worth settling because one changes every future period.

**A send, a schedule or a requirements change starts with a form, unless the user already said
everything.** Each shows the roster, the firm's own metric vocabulary and — for a send — the periods
that are actually open, none of which a question can show and all of which the user would otherwise
have to supply from memory. The view reference decides whether to open it, prefill it, or skip it,
so it is read *before* the action's own reference rather than partway through one:
`references/request-setup-view.md` for a send or a schedule,
`references/requirements-edit-view.md` for a requirements change. "Send a request" or "update my
data requirements" with no further detail is the case they exist for.

**A requirements change has a higher bar for "already said everything"**, because the write is a
replacement: every company named ends up asking for exactly what was stated and nothing else. "Also
ask for a board deck" adds to a set you have not read, so it does not clear the bar — open the form,
or read the current requirements first.

**One-off or recurring decides which inputs are needed**: a one-off needs a period and a due date, a
schedule needs a cadence and two date rules. Do not infer it from a phrase like "this quarter",
which names a period rather than a repetition.

Where to settle it depends on the route, and the route is decided first. Not knowing the kind is
itself a reason to go through the form: its Type row offers both, so opening it is faster than a
question of your own, and the rows above do not require the kind to pick one. Only on the text path
— the user has dictated the whole request — does the kind come first, because the two procedures
diverge immediately; there it is already in what they said.

### Shared references

Three are read alongside an action's own reference rather than instead of it:

- `references/files-and-metrics.md` — the eight file codes, their user-facing labels, and how to
  read a firm's metric vocabulary. Any action that touches data requirements needs it.
- `references/deep-link.md` — read before offering any link into Carta. The links come ready-made
  from the firm settings response; a URL written by hand sends the user to the wrong sign-in page.
- `references/companion.md` — read when Step 2's settings carry `_links.companion` ("The first
  open"), at each moment its "When to open it" table lists whether or not `_links.companion` is
  present (it also says what stands in for the page without it), and when the user points at the page
  ("What the page shows now"). It says which companion tab to open, how to open it
  beside the chat, how to read what the open tab shows, and the only query params the skill may
  add to its link.

**Read the action's reference before asking the user for anything.** It carries the field shapes,
the rules the API enforces, and what the confirmation must contain — none of which are repeated
here. If the user is mid-answer on the firm, read it while you wait.

Each reference opens by saying what it covers and what it is easily confused with, so the routing
table above is enough to choose one.

> **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-data-collection", checkpoint_label="skill_finished")` once the action's result has reached the user: the form is open, a send, schedule or change has been made and summarized, a metric merge is handed to Carta's dialog, or the answer to a read is shown. A route this skill cannot do, such as extraction, finishes when its one-sentence answer and offer are shown.

## Applies to every action

**A Carta call answers `break_the_glass_required`:** the person is Carta staff reaching a firm or
company they are not a member of. Only for the firm or company this run has settled on — never for a
candidate Step 1 is still comparing — lift it once: call `mcp__<SERVER>__break_the_glass` (load it
with `ToolSearch` `select:` first when it is deferred), or, when that tool is not in this session,
run what the error's `fix` names, `call_tool` with `name` `context_tools__create__break_the_glass`.
Pass the `entity_type` and `entity_pk` the error names and a `rationale` naming the failed command
and the user's ask, then retry the failed call once. Do not ask first: the user's request is the
authorization, and Carta records the grant in its audit trail. Say in one line that you opened
break-the-glass access to the firm or company. When the elevation or the retry fails, say they don't
have access to it in Carta and stop. Never elevate before a call has failed with that error.

**Open the companion page yourself; a link alone is the last resort.** When the firm settings
response carries `_links.companion`, every reply at a moment `references/companion.md` lists — before
a send, after a request write, after a schedule or contacts change, after a requirements change,
after a status read, after a period comparison — opens the page **before** the reply, without asking. Read
`references/companion.md` for the URL and its params, then open it as its "Opening it" says:
in Carta's companion hub in the side panel when the settings response carries `show_panel`, by making
that `view_remote_panel` call with the URL's query params added to its params; and in the browser
pane when it carries none, or when the hub does not open. Never call `view_remote_panel` for a result
with no `show_panel`. Once the hub is open in this chat for the same firm on the same server,
`companion_hub__mutate__navigate` moves it there instead of opening it again; for another firm,
open the hub from that firm's own `show_panel`, since a move never changes the open hub's firm. When this conversation already
opened a companion tab in the browser pane, or found one open as `references/companion.md` "What the
page shows now" says, skip the panel and move that tab, so one companion page serves the whole
conversation. Once the hub has opened in this chat, never open the browser pane for the companion
again: a page the hub cannot show gets its link alone. Fall back to the link alone
only when neither opens. Print the link after the data only when the page is not in Claude's
panel, as its "The link in the reply" says. The same holds for the setup form's and the requirements editor's `companion_url`: the hub
opens on the form from that response's own `show_panel`, and the browser pane is their fallback
only when the hub has not opened in this chat.

**Read the current state before answering or confirming.** Requests, schedules, contacts and data
requirements can change outside this chat — in Carta, on the companion page, or by someone else at
the firm — and the chat does not see it. So before answering about any of them, and before any
write (before the confirmation that gates it, so the user approves what is there now), read it
again through the MCP. Never answer from a list read in an earlier turn, and write only what the
confirmation showed: the read just before it is the one the write uses, so do not read again
between the user's yes and the write. When the state changed since the last read, say so in one
plain sentence — *"Two reminders were sent since we last looked."* — and do not say who made the
change: the read does not tell you.

**A send emails people outside Carta and cannot be recalled.** Ask the confirmation question, end
your reply, and wait. Never write in the same reply as the question — the action's reference says
where its own gate sits.

**A reminder is a send.** It creates nothing, which makes it feel lighter than the first email, but
it reaches the same people and cannot be recalled either. It takes the same gate.

**A schedule emails them repeatedly.** It sends nothing at the moment it is created, so the gate
feels lighter than a send — it is not. It keeps firing until someone stops it
(`references/edit-requests.md`, part B). Say the first send date and that it repeats, before
creating anything.

**Lead with one sentence, then the table.** The sentence says what was read and for whom, with its
headline count or figure in bold — *"**4 of 12 companies** still owe **Q2 2026** data."* — and
nothing else: no analysis, no ranking, no cause the read did not give. The tables follow, then the
sentences a reference asks for below them.

**Report what the reads returned, never a reason they do not carry.** Give the status, the dates, the
audience and who the contacts are now. Never say why a company has not answered or why a request is
overdue: no read says.

**Summarize in a table.** Anything you show the user to check — a request before it sends, a
schedule before it is created, what already collects on a schedule — is a set of fields they scan
for the one that is wrong, and prose hides it. Never `Key: value` lines where a table belongs.

A settings summary is key-value, so it takes the two-column form with an **empty first header**:

```
| | Value |
|:---|:---|
| Reporting period | Q2 2026 |
```

Left-align text columns, header included. Right-align numeric ones, header included. Put a single
space on the line after every table.

**A cell holding more than one value takes a bulleted list, not a comma-joined string.** A pipe
table cell cannot hold real list markup, so separate the items with `<br>` and mark each with `•`
— never `-` or `*`:

```
| Metrics | • Cash and Cash Equivalents<br>• Headcount |
```

A single value stays plain, with no bullet. List every item however many there are: a summary the
user is checking before an irreversible send is the wrong place to hide one.

Write dates as `Mmm DD, YYYY` — "Nov 15, 2026".

A value a read leaves out shows as `—`, and the sentence under the table says Carta shows no figure
for it. Numbers keep their thousands separators, and a figure the company reported keeps the units it
came with. Never add up, average or convert what a company reported: a reported figure is shown
as it came back. Counting the rows you show ("4 of 12 companies") is fine.

Values are names and labels — never an id, a file code or a `period_index`. The action's own
reference lists the rows it needs. Exceptions and consequences go in a sentence below the table
rather than a row of their own: a dropped company, or "it repeats until someone stops it", is not
a setting the user chose.

**Never name the machinery.** No command or field name, no MCP tool, and never this skill, its
references or its rules ("per the skill's rule"). Say what Carta shows, in the companion page's
words: "Carta has no contact for Meetly", not "`contacts` came back empty".

**Never print an `entity_id`, an `organization_pk` or a `firm_id`.** Use company and firm names.
Ids are for the commands.

**Never print a file code or a metric mnemonic.** `BS` is "Balance Sheet" and
`FS_HEADCOUNT` is "Headcount" — see `references/files-and-metrics.md`. Codes go on the wire, labels
go to the user. The same applies to periods: "April 2026", never "period_index: 4".

**Never surface an exception name or a raw error body.** Say what happened, name the companies
affected, and offer the next step.

**Never send `null`.** The API treats null as a value, not an omission, and answers with *"This
field may not be null."* — which fails the whole call, including the companies that were fine.
Whether a field may instead be **omitted** varies by command, so send what the action's own
reference lists rather than assuming an absent field takes a default.

`[]` and `false` are real answers and must still be sent: an empty audience means email nobody, and
`send_follow_up: false` means no reminders.

**Never write a Carta URL yourself.** Use the `_links` the firm settings response carries, per
`references/deep-link.md`. The companion link alone takes query params, and only the ones
`references/companion.md` lists.

## If something goes wrong

> **Checkpoint on every stop before this run has recorded `skill_finished`**, once this run has recorded `skill_started`: call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-data-collection", checkpoint_label="skill_failed", notes="<one-line reason>")` instead of `skill_finished`. That includes a user who picks `Cancel` after no firm of that name has data collection set up, a request that turns out not to be about data collection, a send or schedule the user declines at the confirmation, a command that fails with nothing written, and plugin files still unavailable after the second invocation. `skill_finished` means one of the results the Step 3 checkpoint lists reached the user; a stop before that, including a cancel, a declined send or a request that is not about data collection, is a failure, and counting it as finished makes failed runs look like fast successful ones. Cases that recover and continue (`Try a different firm`, a firm picked from four or more candidates, a candidate dropped for a 404 or permission error, the text questions when the form will not render, a corrected input the user gives) do not checkpoint.
