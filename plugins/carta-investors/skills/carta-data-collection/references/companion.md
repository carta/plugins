# Data collection — the companion page

When and how to open the data collection companion page beside the chat. The other references point here rather
than repeating it. `references/deep-link.md` owns where every link comes from; this file
owns the one link the skill may add query params to.

**What the page can do depends on the firm.** Whenever `_links.companion` is present, its `send`,
`track` and `review` tabs open; `_links.companion.views`, when present, lists every tab this firm
and user can open. Unless `views` names `schedules` and `contacts`, the page is read-only: every write
happens here in the chat, through the MCP, with the action's own confirmation gate, and you never
tell the user to make a change on the page. When the list also names `schedules` and `contacts`,
the firm has the page's actions on: the user can remind, reopen and edit requests from Requests tab rows,
change schedules on the Schedules tab and contacts on the Contacts tab, replace companies'
standing requirements on the Requirements tab when `views` also names `requirements`, and send
from the setup form. A page action is offered only when `views` names the tab it lives on. The chat still writes only through the MCP with its own gate, and may mention that the page
can do the same — but those page writes go through Carta directly and the chat does not see them.
What the page shows can still move between turns, so the skill's "Read the current state before
answering or confirming" rule (`SKILL.md`, "Applies to every action") applies before every answer
and every confirmation that follows an open.

**The setup form's link comes from its own command.** When
`data_collection__get__request_setup_link` answers `enabled: true`, its `companion_url` opens the
request setup form on this page, and the user edits and sends there;
`references/request-setup-view.md`, "Open it", says which of that file's rules hold for the page.
That link comes from the command, never from `_links.companion.web_url` plus params: the table
below has no `view=setup` on purpose. Open it the same way, in the same companion.

**So does the requirements editor's.** When `data_collection__get__requirements_edit_link`
answers `enabled: true`, its `companion_url` opens the requirements editor on this page's
Requirements tab; `references/requirements-edit-view.md`, "Open it", says what holds there. The
table below has no `edit` param on purpose.

**So does a KPI merge's.** When `data_collection__compute__kpi_merge_preview` answers with
`merge_in_carta_url` and the user picks Carta's dialog (`references/merge-metrics.md`, Step 4),
that URL opens the merge dialog on this page for the old metric. The table below has no
`view=merge_kpi` on purpose.

**A form's `companion_url`, and a merge's `merge_in_carta_url`, are opened exactly as returned,** in the panel or the browser. Never add, drop or change a query
param, and never build a setup or editor URL yourself: the command writes the page's contract.

## Where the link comes from

The firm settings response from the skill's Step 2 carries `_links.companion.web_url`. Take it as
the MCP returns it and add only the query params below — never another host, path or param. The
firm settings description names these params; it is the authority if the two ever disagree.

| Param | Value |
|---|---|
| `view` | The tab that opens: `send`, `track` or `review` whenever `_links.companion` is present; `schedules`, `requirements` or `contacts` only when `_links.companion.views` names them. Never another tab. `track` opens the tab the page labels **Requests**: call it the Requests tab to the user, and never write `view=requests` |
| `period` | A period label such as `Q3 2026`, URL-encoded: `Q3%202026` |
| `status` | Request statuses, comma-separated: `overdue`, or `overdue,requested` |
| `entity_type` | One company's `entity_type`. Always sent with `entity_id` |
| `entity_id` | That company's `entity_id`. Always sent with `entity_type` |
| `group` | How the Requests tab groups its rows: `none`, `company`, `period`, `data_type` or `due_date` |
| `q` | A company name search, URL-encoded. Never `search` |

Join them with `&`, after `?` — or after `&` when `web_url` already carries a `?`.

`entity_type` and `entity_id` go together or not at all: one without the other does not pick a
company. Take both from the same row — the roster or the request — never from memory.

**The id stays in the link.** An `entity_id` in the query string is the only place this skill
lets one appear. Give the link a plain anchor — *Open Meetly* — and never print
the URL's query string, or the id, in the prose around it.

## The first open

**The companion always shows the firm the conversation is about.** So open it in the reply
where the skill's Step 2 has read `data_collection__get__firm_settings` for a firm, the gates
pass, and the response carries `_links.companion` — when the companion has not opened
in this conversation, in Claude's panel or in a browser tab, nor been found open on this firm's page
by "What the page shows now", or when it shows another firm's page. When Step 1 checks settings for two or three
candidates, open it only for the firm picked. On a later message about the firm the companion already
shows, open nothing unless a row of "When to open it" applies.

**A reply opens the companion at most once, on the most specific URL it has.** When this reply
also reaches a moment in "When to open it", or opens the request setup form's or the requirements
editor's `companion_url` or a merge's `merge_in_carta_url`, that URL is the first open; use this
table only when it does not:

| The request is about | Open | Example |
|---|---|---|
| Whether the submitted numbers look right — a period comparison | Review tab, for the quarter | `view=review&period=Q3%202026` |
| Contacts, when `views` names `contacts` | Contacts tab | `view=contacts` |
| Recurring requests or schedules, when `views` names `schedules` | Schedules tab | `view=schedules` |
| What companies are always asked for, when `views` names `requirements` and no editor opens | Requirements tab | `view=requirements` |
| Setting up or sending requests, when no setup form opens | Send tab, for the period when the request names one | `view=send&period=Q3%202026` |
| Anything else about the firm's data collection | Requests tab, for the most recent period with requests | `view=track&period=Q3%202026` |

For the Requests tab, the period comes from a read that can see the firm's latest requests
whatever its cadence: `data_collection__list__requests` with `include_requirements: false` and a
`look_back_date` one year before today, paged until `has_more` is false, as
`references/status-and-overdue.md` Step 1 describes. Use the most recent `period_label` it
returns. Only when that read is empty, open the Send tab instead — there is nothing to track yet.
A status read in the same reply that covers that window or more is the same read; do not make a
second one.

Do not open it:

- for a question that is not about a specific firm — how data collection works, what a file code
  means, how to phrase a reminder in general;
- when `_links.companion` is absent: the fallbacks in "When the companion link is absent" apply;
- on a later message about the firm the companion already shows that matches no row of "When to open
  it" below. The page stays where it is; never reopen it on every message.

When the conversation moves to another firm, or back to one it left, the open shows that firm's
page without adding a second companion: it opens the hub again from that firm's own
`show_panel`, as "Opening it" says, or, when the companion is a browser tab, moves that same tab to
that firm's page.

## When to open it

After the first open, each of these moments moves the open companion to a new URL:

| After this | Open | Example |
|---|---|---|
| The text-path summary before a send (`references/send-request.md` Step 5, `references/roll-forward.md` Step 4) | Send tab, for the period being sent | `view=send&period=Q3%202026` |
| The companies with no request (`references/status-and-overdue.md`, "Companies with no request") | Send tab | `view=send` |
| `data_collection__send__request` succeeds, or the user says they sent requests from the form | Requests tab, for the period sent | `view=track&period=Q3%202026` |
| `data_collection__send__reminder` succeeds for the past-due companies | Requests tab, for the period chased, filtered to what was chased | `view=track&period=Q3%202026&status=overdue` |
| `data_collection__send__reminder` succeeds for past-due and not-yet-due companies | Requests tab, for the period chased, both statuses | `view=track&period=Q3%202026&status=overdue,requested` |
| A status read for a period — which requests went out, where they stand, who has not responded (`references/status-and-overdue.md` Steps 1 to 3) | Requests tab, for that period | `view=track&period=Q3%202026` |
| A status read for who is overdue | Requests tab, for the overdue requests' period, filtered to overdue | `view=track&period=Q3%202026&status=overdue` |
| `data_collection__mutate__reopen_request` succeeds | Requests tab, for that company and the request's period | `view=track&period=Q3%202026&entity_type=CORPORATION&entity_id=<entity_id>` |
| `data_collection__update__request` succeeds | Requests tab, for that company and the request's period | `view=track&period=Q3%202026&entity_type=CORPORATION&entity_id=<entity_id>` |
| A period comparison (`references/period-comparison.md`), whether or not `data_collection__list__period_comparison` answered — the page reads Carta directly | Review tab, for the quarter | `view=review&period=Q3%202026` |
| The same, for one company | Review tab, for the quarter and that company | `view=review&period=Q3%202026&entity_type=CORPORATION&entity_id=<entity_id>` |
| A schedule is created, changed or stopped (`references/recurring-schedule.md`, `references/edit-requests.md` part B), when `views` names `schedules` | Schedules tab | `view=schedules` |
| Contacts change (`references/contacts.md` Step 4), when `views` names `contacts` | Contacts tab | `view=contacts` |
| `data_collection__update__requirements` succeeds, when `views` names `requirements` | Requirements tab | `view=requirements` |

`CORPORATION` in the examples stands for the company's own `entity_type`; a fund-admin company is
`FA_ISSUER`.

**Every Requests tab URL carries `period` when the requests have a known period.** Without
`period`, the Requests tab lists only requests from the firm's previous period onward, on the firm's
own cadence — a monthly firm sees last month and later, so its Q3 2026 requests are not there and
the tab reads "No requests yet". A `status` filter does not widen that window. So add
`period=<label>` for the period of the requests the reply is about — sent, chased, reopened,
updated or listed — alongside any `status`, entity or other filter. When those requests span
several periods, use the most recent of them, and say in one line that the Requests tab shows that
period and the chat lists the others.

At each of these moments, move the companion to the built URL yourself — see "Opening it" below.
Do not ask first and do not offer it as a choice. If the page was never opened in this
conversation, this is its first open.

**Before a send, the Send tab shows what each company will be asked for.** Open it with the
summary, before `Send this?`, so the user can check the per-company requirements before anything
goes out. It is not the confirmation: the user still answers the summary's question here. The
setup form (`references/request-setup-view.md`) sends from inside itself and already shows the
requirements, so it takes no Send tab.

**After a request write (a send, a reminder, a reopen or a request update), the Requests tab shows the result.** Open
it with the report, once; its link replaces the sent-requests link. When a reminder batch or a send partly failed, still open it, after
saying which companies the write reached.

**After a status read, the Requests tab shows the same requests.** Open it with the status tables,
once, filtered to match the question: the period of the requests listed, as the rule above sets
it, and a `status` only when the question is about exactly one status the firm settings
description names — "who is overdue".
"Who has not responded" spans several statuses, as `references/status-and-overdue.md` Step 2
defines, so it takes the period alone. Its
link replaces the sent-requests link here too.

## What the page shows now

Once the companion has opened in Claude's panel in this chat, do not read `tabs_context`: the
panel's page cannot be read. Take "these" or "this company" from the requests or company your last
reply was about, and name the period, statuses and companies before any confirmation. When the
last reply was about none, ask.

In a chat where the companion never opened in the panel, when the user points at the page without
naming what they mean — "this company", "these", "here", "the ones on the page", "that request" —
the open companion tab says what they are looking at. Read its URL; do not ask which one.

1. **Find the companion tab** with `tabs_context`, from the tools "Opening it" below loads. The
   companion tab is the one whose host and path are those of `_links.companion.web_url`, whatever
   its query string. When no firm is resolved yet and the path carries `/investors/firm/<organization_pk>/`, that is the firm,
   but only on the Carta server it came from: an `organization_pk` that did not come from
   `list_accounts` is another firm on another environment. So first call `get_current_user` on
   each connected Carta server and keep the one whose `base_url` host is the tab's host. No server
   matches → fall back to asking, as when no companion tab is open. With the match, run the
   skill's Step 2 for that firm on that server, and check that the tab's host and path are those
   of its `_links.companion.web_url`.
   A companion tab found here already shows this firm's page: it counts as opened for "The first
   open", and it moves only at a moment in "When to open it". The reads step 3 makes to answer
   about what the tab shows are not such a moment: the tab stays where it is. A later write — a
   reminder, a reopen, an update — still moves it as its row says.
2. **Take the selection from the query string**, URL-decoded:

   | Param | Means |
   |---|---|
   | `view` | The tab: `send`, `track` (the Requests tab), `review`, `schedules`, `requirements` or `contacts` |
   | `period` | The period label, such as `October 2026` or `Q3 2026` |
   | `status` | The statuses shown, comma-separated |
   | `entity_type` + `entity_id` | The one company shown |
   | `q` | A company name search: the companies whose names match |
   | `group` | Only how rows are grouped; it selects nothing |

3. **Answer from MCP reads, never from the page.** The URL picks the filter; the reads say what is
   there now. "Remind these" on `view=track&period=October%202026&status=overdue` is the overdue
   October 2026 requests: read `data_collection__list__requests` with that period's first day as
   `look_back_date`, keep only the rows of that period whose status is `overdue` (the read returns
   later periods too, since `look_back_date` is a floor), and chase them as `references/status-and-overdue.md`
   Step 4 says — drafts and confirmation included. "What's missing here?" on a URL with
   `entity_type` and `entity_id` is that company's request for the URL's period, or its most
   recent one: read it with `data_collection__list__requests` narrowed to that company, then
   `data_collection__get__request` or `references/submissions.md` for what is still missing. The
   skill's "Read the current state before answering or confirming" rule holds as always.

Fall back to asking, as without the page, when:

- no companion tab is open, or no connected Carta server's `base_url` has the tab's host;
- the tab's URL is not a companion URL (a hub Investments or
  holding page is handed over instead, as "When the tab shows the hub's Investments or a holding
  page" says);
- the message names a company, period or request itself — what the user says beats the page;
- the URL does not narrow to what the request needs — "this company" on a URL with no
  `entity_id`, "this schedule" on the Schedules tab.

Never print the URL's query string or an id when saying what you took from it: say the period,
the statuses and the company by name.

## When the tab shows the hub's Investments or a holding page

The firm's companion hub leads from the data collection page to its Investments page
(`/investors/firm/<organization_pk>/companion/investments`) and on to one company's page
(`/investors/firm/<organization_pk>/companion/investments/<entity link id>`). A tab on either is
not the companion tab: the user has left data collection for the firm's investments.
Only reading the URL needs a browser tab. Once the companion has opened in Claude's panel, a
message about the firm's investments or a holding is handed over the same way: pass the
`environment` that `get_current_user` gives on the Carta server this run uses, the firm's name and
its `organization_pk` as `owner_id`, and the company the user named or your last reply was about,
when you invoke the skill.

- **The message is about that page or that company** (what the firm invested, its value,
  ownership, shareholders, financing, statements or KPIs, or "this company" with nothing about a
  request): it is not a data collection request. Leave the tab where it is: open nothing and
  navigate nothing. When `carta-investors:carta-investment-companion` is listed in this
  session's skills, invoke it with the Skill tool; with a browser tab, it reads the firm and the
  company from the tab. When it is not listed, say this chat covers data collection only, and stop. Never answer
  about a holding from data collection reads.
- **The message is about data collection:** it belongs here, and the tab narrows nothing, as
  when no companion tab is open. "The first open" opens the companion page as "Opening it" says;
  it never navigates the hub tab, which is the user's own page.

## Opening it

**Carta's connector decides where the companion opens.** A result that carries `show_panel` opens in
Carta's companion hub, in Claude's side panel beside the chat: the hub adds its top nav (Home,
Investments, Data collection), and a company's name opens that investment's page in the same panel.
A result with no `show_panel` opens in the browser pane, as the rest of this section says. Never
call `view_remote_panel` for a result that has no `show_panel`, and never build that call yourself.

| To open | Use the `show_panel` of | With |
|---|---|---|
| A tab of the page | The firm settings response that gave this firm's `_links.companion`. It holds for that firm for the rest of the conversation | Its `arguments`, adding to `arguments.params` every query param the companion URL carries, URL-decoded, under the same name: `view`, and any of `period`, `status`, `entity_type`, `entity_id`, `group` and `q`. Leave out a param the URL does not carry |
| The setup form, the requirements editor or a KPI merge | That command's own response, which gave the `companion_url` or `merge_in_carta_url` | Its `arguments` exactly as returned: they open the form itself |

For the Requests tab on October 2026, the call is:

```
view_remote_panel({"name": "companion_hub:view:hub",
                   "params": {"owner_id": <as returned>, "page": "data_collection",
                              "view": "track", "period": "October 2026"}})
```

**When this conversation already opened a companion tab in the browser pane**, or found one open as
"What the page shows now" says, skip the panel and move that tab, so the user never has two
companion pages.

**To open the panel**, load `select:mcp__<server>__view_remote_panel` with `ToolSearch`, where
`<server>` is the prefix of the Carta server that returned the `show_panel`, then make the call at
most once per open. Never retry a refusal, with one exception: a refusal that asks for
`_instrumentation_v2` means a field was missing, not that the view is unavailable. Retry the same
call once, adding `_instrumentation_v2` as the error describes, and treat it as refused only if that
retry is refused too.

**Once the hub is open in this chat**, move it instead of opening it again. Move it only when the
hub last opened in this chat is for this same firm on this same server. For another firm, open the
hub from that firm's own `show_panel`: a move never changes the open hub's firm. First say in one
short line that you are moving the hub beside the chat to the page, then load
`select:mcp__<server>__companion_hub__mutate__navigate` with ToolSearch, on the server whose
`view_remote_panel` showed the hub, and call that tool with the params from the table above: the
open hub moves to that page or form within a few seconds, so no second panel tab opens. It moves
only the user's own panel and changes nothing in Carta. Only when ToolSearch finds no such tool, call
`call_tool` on the same server with `{"name": "companion_hub__mutate__navigate", "arguments": <the
same params>}` instead. When the move answers that the command is unknown or refused, or the user
says the hub is closed, open the hub from the `show_panel` as above.

**When the hub opens or moves** (in the panel, or as a card in the chat that opens it there), the
companion is open: reply in full as the action's own reference says, even when the view's own help
asks for one sentence, open nothing in the browser pane, skip the read-back below, and print no link
to the page, as "The link in the reply" says. A form saves from the hub as it does on the page.
**Once the hub has opened in this chat, the browser pane is never used for the companion again:** a
later page the hub cannot show (no `show_panel`, or a move or an open refused) gets its link printed
alone, never a browser tab beside the app.

**When the hub does not open** (`ToolSearch` finds no `view_remote_panel`, the call is refused, or
the host answers with text instead of showing it) and the hub has not opened in this chat, open the
URL, or the form's `companion_url` or `merge_in_carta_url`, in the browser pane as below.

Ignore a form response's `next_step`: it does not know what this chat already has open, and
following it could open a second form.

**In the browser pane:** before replying, open the companion URL yourself, without asking. **The companion tab** is any tab
on a data collection companion page — this firm's or, after a firm change, the previous firm's —
whatever its query string. There is only ever one: never open a second. If a companion tab already
shows this exact URL, there is nothing to open. If one shows another tab, filter or firm, move it
to the new URL, so the browser always ends on the URL just built, in one companion tab. Never navigate a tab that shows
anything else: it is the user's own page.

Open it in **Claude's browser pane**. Run `ToolSearch` with
`select:mcp__remote-devices__Claude_Browser__preview_start,mcp__remote-devices__Claude_Browser__navigate,mcp__remote-devices__Claude_Browser__tabs_context,mcp__remote-devices__Claude_Browser__javascript_tool,mcp__Claude_Browser__preview_start,mcp__Claude_Browser__navigate,mcp__Claude_Browser__tabs_context,mcp__Claude_Browser__get_page_text,mcp__ccd_view__show_pane,enable__mcp__remote-devices__Claude_Browser`
to load the tools. If `enable__mcp__remote-devices__Claude_Browser` is the only one found, call it
once and search again. Then call `tabs_context`. When there is a companion tab, `navigate` it to
the new URL; otherwise call `preview_start` with the companion URL. In the same step, call
`mcp__ccd_view__show_pane` with pane `preview` when it is available, so the pane is visible. Load
the tools once per session.

**Then read the page back, at most twice**: `get_page_text` under the `mcp__Claude_Browser__`
prefix; under `mcp__remote-devices__`, `javascript_tool` returning `document.body.innerText`. A
page that opened proves nothing: only its text does. The text only shows whether the page opened:
never take a figure, a company or a status from it, and never set it against a read.

| The page text shows | Do |
|---|---|
| One of the page's headings: *Data collection requests*, *What we ask for*, *Data collection review*, *Recurring requests*, *Company contacts*, *Company data* or *Set up data collection* | Nothing about the page: answer |
| A Carta sign-in screen | Ask the user to sign in to Carta in the pane, then read it once more. Still a sign-in → say the page will show once they sign in there, and answer from the reads |
| *"You don't have access"* | Say this person can't open the companion page here, and answer from the reads |
| *"isn't available"*, *"not found"* or *"no longer exists"* | Say the companion page isn't available for this firm here, and answer from the reads |
| *"We couldn't load this page"*, another error, a blank page, or still *Loading…* on the second read | Say the page couldn't show beside the chat, point to the link, and answer from the reads |

Never sign in for the user, and never reload the page to fix it: it updates by itself.

When no `Claude_Browser` tool is available, or the page is blocked by policy, the link alone is
the page. Do not say you looked for a browser.

## When the companion link is absent

A server that does not return `_links.companion` has no companion page to open. Then:

- After a request write (a send, a reminder, a reopen or a request update), offer the sent-requests link per
  `references/deep-link.md`.
- After a status read, offer the sent-requests link per `references/deep-link.md`, once, after
  the tables.
- Before a send, offer nothing in its place — the summary table already shows the request.
- After a schedule write, offer the recurring-requests link per `references/deep-link.md`. The
  same holds when the companion link is present but `views` does not name `schedules`.
- After a contacts change, offer nothing; the same holds when `views` does not name `contacts`.
- After a requirements change, offer nothing; the same holds when `views` does not name
  `requirements`.
- After a period comparison, give the summary alone — or, when `references/period-comparison.md`
  Step 2 found the comparison unavailable, only the sentence that Step 2 gives.

## The link in the reply

When the companion opened, or the hub moved to it, in Claude's panel, print no link to the page: the panel shows it, and a link would send the user out
to a browser beside the app. Otherwise, whether the page opened in the browser pane or not at all,
print the link in the reply, with its plain anchor, after the data, so a user without one can click
it.

When the page read back as a sign-in screen, add one short line after the link: *"Sign in to Carta
once in the pane; the page then stays signed in."* When the page opened in the panel or the pane after a period comparison that `references/period-comparison.md` Step 2 found unavailable,
also say the Review tab beside the chat shows the comparison. A sign-in is never a reason to skip
the open.
