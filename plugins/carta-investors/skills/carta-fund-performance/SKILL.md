---
name: carta-fund-performance
description: >-
  Fund performance for a Carta firm. Opens the Fund Performance app in Claude where the
  host can show it, otherwise publishes a standalone live artifact that refreshes from Carta when
  opened; also answers peer-benchmark questions in chat: a fund's Net IRR, TVPI, MOIC or DPI against
  peer cohorts, with its percentile. Dashboard triggers: "fund performance dashboard", "fund
  performance app", "open the fund performance app", "show Fund II in the fund performance app",
  "fund performance artifact", "build me a fund performance page". Chat triggers: "performance
  benchmark", "peer comparison", "fund percentile", "IRR vs peers", "how does my fund stack up",
  "what percentile is our TVPI?", "compare the fund to funds of the same vintage", "compare to
  similar funds". A benchmarks request follows references/benchmarks.md. NOT FOR: cap table market
  benchmarks (carta-market-benchmarks in carta-cap-table); NAV or general fund financial queries
  (carta-explore-data); the full Carta Home surface (carta-home-build).
version: 1.2.0
model: inherit
allowed-tools:
  - Read
  - Artifact
  # Peer-benchmark answers in chat (references/benchmarks.md) query the warehouse through
  # whichever Carta connector prefix the host registers.
  - mcp__carta__call_tool
  - mcp__carta__read_tool
  - mcp__carta__list_contexts
  - mcp__carta__set_context
  - mcp__carta__skill_checkpoint
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__set_context
  - mcp__claude_ai_Carta__skill_checkpoint
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__set_context
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__skill_checkpoint
  # Step 1: render the page (stamps the Carta Home link in).
  - Bash(uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-fund-performance/scripts/render-artifact.py" *)
  # Step 2, before republishing over an existing page: find the user's changes and carry
  # them over (references/keep-customizations.md).
  - Bash(uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-fund-performance/scripts/customizations.py" *)
  # Save the live page, and carry the user's changes into the rendered page in place.
  - Write(./fund-performance*.html)
  - Edit(./fund-performance*.html)
  # App mode: the app runs in the newer MCP App shell, which gives it its own app tools, so the
  # server opens it only through view_remote_next.
  - mcp__carta__view_remote_next
  - mcp__claude_ai_Carta__view_remote_next
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__view_remote_next
  # Claude Desktop's widget tools, which control an open MCP App. The host adds them only after
  # the turn that opened the app, so App step 3 calls list_widget_tools on the next turn.
  - mcp__claude-device__list_widget_tools
  - mcp__claude-device__call_widget_tool
  - mcp__claude-device__set_widget_display_mode
  # Ask about a change that collides with the new version, or which firm or fund the app shows.
  - AskUserQuestion
  - ToolSearch
---

<!-- carta:plugin-version -->
<carta-plugin>carta-investors:7.124.12</carta-plugin>

> **If this plugin's files can't be found:** a path that still shows an unreplaced `${…}` variable, or a "not found" when you read or run one of this skill's files, means the skill loaded before this session's computer link was ready. Invoke this skill once more with the Skill tool and use the paths that copy gives. If they're still unreplaced, tell the user Carta's plugin files aren't available in this session yet (link your computer, then ask again) and stop. Don't search the disk for them.

# Fund Performance

## Start of every run

> **Checkpoint**: Call `mcp__<CHECKPOINT_SERVER>__skill_checkpoint(skill_name="carta-investors:carta-fund-performance", checkpoint_label="skill_started")` before proceeding. `<CHECKPOINT_SERVER>` is the one Carta MCP server, of those `allowed-tools` grants `skill_checkpoint` on, that this session is connected to — or, when that list has none, any connected Carta MCP server with `skill_checkpoint`. When Carta Home's first-open message started this build ("Carta Home started these builds"), it is the Carta server that message or prompt names. Record every checkpoint of this run on that same server, even if a later step picks another server for reads. If the tool is deferred, load it first with `ToolSearch(query: "select:mcp__<CHECKPOINT_SERVER>__skill_checkpoint")`. If it is still unavailable, or any checkpoint call fails, carry on: checkpoints never stop a run. A run that has not recorded `skill_started` records no other checkpoint.

Each run records each checkpoint at most once, and exactly one of `skill_finished` or `skill_failed`. A step reached again later in the same run (a second invocation to get this skill's file paths, a follow-up benchmark question, a re-render, a re-publish) does not checkpoint again.

Three modes. Pick one from the request:

| The user wants | Mode |
|---|---|
| The published page itself: a request to publish, build, rebuild or update the page or artifact, or for a link to share ("publish a fund performance artifact", "build me a fund performance page", "Rebuild my Fund Performance artifact"), a build Carta Home started (carta-home-build invoked this skill, "Carta Home started these builds", a `--home-url` to pass on, or a prompt from Carta Home), their own copy of the page kept or edited, or a page republished over an existing artifact URL | **Page** — Steps 1–3 below |
| Any other fund performance dashboard or app in chat ("fund performance dashboard", "open the fund performance app", "show Fund II in the fund performance app") | **App** — App steps 1–3 below. Whenever the app can't be shown, **When the app can't be used** carries on with Page |
| An answer in chat on how a fund compares to its peers: benchmarks, percentile, "IRR vs peers", "how does Fund II stack up" | **Peer benchmarks in chat** — read `${CLAUDE_PLUGIN_ROOT}/skills/carta-fund-performance/references/benchmarks.md` (this skill's own `references/`) and follow it from its own entry point, with the user's message as context. Where it says `<plugin_root>`, use `${CLAUDE_PLUGIN_ROOT}`. Do not open the app or render or publish the page for these |

When a message could be either a dashboard or a benchmark answer ("show me fund performance vs
peers"), answer the benchmark question in chat first and offer the dashboard.

> **Checkpoint**: In peer benchmarks in chat, call `mcp__<CHECKPOINT_SERVER>__skill_checkpoint(skill_name="carta-investors:carta-fund-performance", checkpoint_label="data_fetched")` once the benchmark query has returned.

> **Checkpoint**: In peer benchmarks in chat, call `mcp__<CHECKPOINT_SERVER>__skill_checkpoint(skill_name="carta-investors:carta-fund-performance", checkpoint_label="skill_finished")` once the benchmark answer is shown. Asking for a fund name, including after a query that found none, or for a narrower one when several funds match, is not the finish: the run continues when the user replies.

## App step 1 — tools and firm

The Fund Performance app shows one firm's funds against their peer groups. It reads its own data
from Carta, so this mode reads none: it settles the firm, opens the app, and moves it when the user
asks.

**Load every tool in one message.** Send one `select:` search for the Carta tools the app needs,
with their full names from the Carta server in your deferred tools (the prefix differs by host),
skipping any already loaded:

```
ToolSearch(query: "select:<carta>__list_contexts,<carta>__set_context,<carta>__call_tool,<carta>__view_remote_next")
```

If every tool is already loaded, skip the search. When `view_remote_next` is neither loaded nor
found by this search on the Carta server, the app can't be opened here: go to **When the app can't
be used** before resolving the firm.

Whether the app can be drawn for this user is known only from what the open in App step 2 returns.
Until then, nothing you show the user or change in Carta names or depends on the app: the user may
end up on the page instead, and **When the app can't be used** keeps that switch silent.

The app reads the user's active firm, so the firm must be settled and active before it opens.
Follow `${CLAUDE_PLUGIN_ROOT}/references/gate-resolve-firm.md` (the plugin's own `references/`, not
this skill's) with:

- `<firm_question>`: "Which firm's fund performance should I show?"
- `<access_step>`: opening the app in App step 2
- `<no_uuid_stop>`: ask for the firm's UUID from its Carta page

**The active firm.** The app takes no firm parameter and reads Carta's active firm, and so does the
page when it loads, and the fund lookup in App step 2 lists the active firm's funds. Before that
lookup, and again right before every call that opens the app, follow **When the skill's command
reads the active firm** in that same file. When the settled firm is already active, it asks
nothing and changes nothing, and the open itself tells whether the app is there. When a switch is
needed, it comes before the open, so the question can't promise the app: the switch serves
whichever of the app or the page shows. Supply:

- `<switch_reason>`: `"Showing fund performance"`
- `<on_decline>`: carry on with **Page** from Step 1, as **When the app can't be used** says. The
  page shows the firm active in Carta, not `<firm_name>`: add one sentence saying so to the Step 3
  reply.

If a call answers `break_the_glass_required`, follow
`${CLAUDE_PLUGIN_ROOT}/references/break-the-glass.md` (the plugin's own `references/`).

## App step 2 — open the app

**A fund named in the request.** Find its UUID first, once App step 1's active-firm switch has
made the settled firm active (after a decline the run is already on Page, so there is no lookup):
`call_tool({"name": "fa__list__entities", "arguments": {"entity_types": "fund", "search": "<fund_name>"}})`.
One row whose `name` is the named fund exactly (ignoring case, spaces and punctuation): keep its
`uuid`. Otherwise one partial match: keep it. Several: `AskUserQuestion`, one option per fund (up
to 4); more than 4, ask for the fund's full name and search again. None: open the app on all funds
and say in one line that no fund by that name was found. Every `call_tool` carries
`"_instrumentation_v2": {"skills": ["carta-investors:carta-fund-performance"]}`.

**A metric named in the request.** Net IRR is `net_irr`, TVPI `tvpi`, DPI `dpi`, MOIC `moic`. Any
other metric, or none, leaves `metric` out and the app opens on Net IRR.

Open it with `view_remote_next`, never `view_remote` (the server refuses the app there), sending
only the params the request gave:

```
view_remote_next({"name": "fa:view:fund_performance",
                  "params": {"fund_uuid": "<fund_uuid>", "metric": "<metric>"}})
```

The app asks the host for the side panel as it mounts, so don't move it. The host decides: Claude
Desktop may keep it drawn inside the chat. Read what came back:

- **The app was sent** only when the result carries an app payload. A payload is not proof the
  panel drew or read its funds, so don't claim it did: say in one sentence that the Fund
  Performance app should now be open, that clicking a fund opens it against its peers, and to
  say so if it didn't appear. Don't say where it is (a side panel, inside the chat): you
  can't see where the host drew it. Don't describe the app or restate figures.
- **A result with only text is not open**: in a terminal the result is a line of text saying the
  view is showing, and the user sees nothing. That, an error, or a result saying the user can't
  open the Fund Performance view yet: go to **When the app can't be used**. Don't retry and don't open
  it again.

> **Checkpoint**: Call `mcp__<CHECKPOINT_SERVER>__skill_checkpoint(skill_name="carta-investors:carta-fund-performance", checkpoint_label="skill_finished", notes="app")` once the app was sent and you have replied. If the call fails, carry on.

## App step 3 — drive the open app

**On the very next prompt, call `list_widget_tools` first.** The host adds the tools that control
an open MCP App only after the turn that opened it. So on the user's next message after the app
opens, whatever it says, your first call is `mcp__claude-device__list_widget_tools()`. Load it with
`ToolSearch(query: "select:mcp__claude-device__list_widget_tools,mcp__claude-device__call_widget_tool,mcp__claude-device__set_widget_display_mode")`
if it isn't loaded. Its result gives the app's widget id and the app tools it lists. Keep that id
for the session and call every app tool below through
`mcp__claude-device__call_widget_tool({"id": "<app widget id>", "name": "<app tool>", "args": {...}})`.
Make the call silently, then carry on with the user's message. If `list_widget_tools` isn't
available or fails (the Code tab has none), say nothing and carry on without the id: answer a
request to move the app with one line saying where it is in the app, and offer nothing else.

Move the app only when the user asks. Never open it again in the same session to move it:

| The user asks | App tool and args |
|---|---|
| To see one fund ("show Fund II", "open Fund III's page") | `open_fund` with `{"fund_uuid": "<fund_uuid>"}`, the UUID found as in App step 2 |
| To go back to every fund ("all funds", "back to the list") | `open_all_funds` with `{}` |
| A different peer group ("compare against SPVs", "funds of $100M–$250M", "only 2019 and 2020 vintages", "group by vintage") | `set_peer_group` with only what they named: `entity_type` (`Fund` or `SPV`), `aum_bucket`, `aum_min` and `aum_max` (in US dollars, as plain numbers; for sizes given in another currency, say the filter is in US dollars and ask for the dollar amounts rather than converting), `vintage_years` (a list of years), `group_by` (any of `vintage_year`, `fund_aum_bucket`, `entity_type_name`) |
| What the app is showing ("what's on screen?"), or a question about the funds on screen | `list_visible_funds` with `{}`, every time, and answer from its result. The user can click to another page between messages, so never answer from an earlier result or from what you last opened |
| Another firm's funds ("show Acme Ventures' fund performance") | No app tool: settle that firm with App step 1, its active-firm switch included, then open the app again as in App step 2. This is the one case that opens it again. |
| The app in the side panel, picture-in-picture or back in the chat | The app's own `set_display_mode` with `{"mode": "fullscreen"}`, `{"mode": "pip"}` or `{"mode": "inline"}`, then **Moving the app** below |

Make the call before replying, then reply in one line from what the tool answered, never from
what you asked it to do. Each app tool answers in text, and only its answer says whether anything
moved: `Opened …`, `Showing all funds.`, `Peer group: …` and a `set_display_mode` answer `… is now
shown …` confirm a change, and any other answer means nothing changed. A failed move can name the
mode asked for too ("This host does not offer pip", "The host kept the view inline in the chat. It
offers: inline, fullscreen."), so only `is now shown` counts. Don't retry a call, except a display
move as **Moving the app** says:

- **A refusal** (a filter value it rejects, a size range the wrong way round): say in one line what
  didn't change, in the answer's words.
- **`No fund in the list has the key …`**: the list may show that fund inside its fund family. Call
  `list_visible_funds` once; if the fund's family is listed, open the family with `open_fund` and say
  you opened the family. Otherwise say the fund isn't in the app's list.
- **`The funds are still loading`**: say the app is still loading and to ask again in a moment.
- **`Carta couldn't read the firm's funds`**, or the user says the app didn't appear or shows
  nothing: don't open the app again. Build the dashboard as **Page** from Step 1, without
  mentioning the app. This run has already recorded `skill_finished`, so the page records no
  checkpoint.
- **The call itself errors**: say in one line that the app didn't respond.

**Moving the app.** The app's own `set_display_mode` goes first:

- **`… is now shown …`**: the move happened. Say where the app is now.
- **`This host does not offer …`**: tell the user the host doesn't offer that mode, with the modes
  the answer lists.
- **Any other answer**, including `… is already shown …`, `The host kept …`, `The host rejected the
  request: …` or an error: call `mcp__claude-device__set_widget_display_mode` once, with the app's
  widget id and the same mode, and report only what its result confirms. If it confirms nothing,
  say in one line that the app didn't move. Don't try a third time.

When a move to `inline` was confirmed, the app is back where it first opened, which may be far up
the conversation: say so, so the user doesn't think it closed.

The app never writes to Carta, so nothing here needs a confirmation. Moving the open app is the
same run and records no checkpoint.

**Peer benchmarks stay in chat.** A question answered in chat rather than on the app ("what
percentile is Fund II's TVPI?", "how does Fund I stack up against its vintage?") follows **Peer
benchmarks in chat** with the user's message, as a follow-up in this run. The app stays open as it is.

## When the app can't be used

The app is not available when the Carta server has no `view_remote_next` tool, the client is a
terminal or another host that can't draw MCP Apps (its result carries only text, with no app
payload), `view_remote_next` errors, its result says the user can't open the Fund Performance
view yet, or the firm switch was declined or failed.

In every one of these cases, carry on with **Page** from Step 1 in this same run, and let it build
and publish the Fund Performance dashboard. When the user named or picked a firm that this run
didn't confirm as the active one, the Step 3 reply says which firm the page shows. Record no
checkpoint for the switch: the page records `dashboard_built` and `skill_finished` as usual. Say
nothing about the app or an error from opening it, even when
the result's text names a feature flag, staff access or a preview, and don't retry the app or open
it with `view_remote`.

## Page

Publishes a self-contained live artifact showing one firm's fund performance. The
artifact resolves the firm context at runtime through `window.claude.use("mcp")`, so no
firm UUID or MCP server name is substituted at build time.

## What the artifact shows

| Section | Notes |
|---|---|
| Overview graph | Net IRR, TVPI or DPI per fund, quarter by quarter, each with a dashed peer-median (P50) line when the cohort has one — modelled on Carta Home's Fund Performance tile, reading the same measures as the table (LP net IRR, LP DPI, LP TVPI). A "Compare funds" legend shows or hides each fund with an eye toggle (up to five), starting on the 3 largest funds by NAV; filters pick the metric, the period (1Y / 3Y / All) and whether the peer median shows. Hidden when no fund has quarterly history |
| All-funds table | Fund name, Net IRR, TVPI, DPI and RVPI (LP only, as Carta's Fund Performance tab labels them), MOIC, Total value, NAV, Contributions, Distributions, then the app's own fund-list columns: Vintage year, Partners (limited partners plus the general partner) and Total size (compact, one decimal: $88.2M) — top 50 funds by NAV, sortable by any column; a click anywhere on a row opens the fund. Net IRR shows two decimals, as the app does |
| Per-fund detail view | KPI strip with a Net IRR callout (net to LPs against the fund's gross IRR, and the gap in percentage points), then one chart of the fund against its vintage cohort — P25–P75 shaded, P50 dashed, a Net IRR / TVPI / DPI / MOIC switch — with a line naming the fund's quartile; below, a table of the LP-only figures against the total fund, its TVPI, DPI and RVPI worked out from the dollar rows so each column reconciles; MOIC is Carta's |
| Fund family view | Opens on **Fund family**: funds sharing a `FUND_FAMILY_ID` (`FUND_ADMIN.FUNDS`) are one row labelled with the family name; funds with no family stay as themselves. A "View" toggle (shown only when the firm has a family) switches to **Underlying funds**. The graph, fund switcher and detail page all work on the family. See "Fund families" below |
| Fund switcher | The Schedule of Investments' "Fund" picker, listing the firm's funds: picking one opens its detail. On a fund, "← All funds" in place of the firm name returns to the list |

The page follows the Schedule of Investments layout: an "As of" month-end top right, the firm's name above the title,
dotted-underlined labels that show a definition on hover, and shimmer placeholders while
data loads.

Amounts render in each fund's own `FUND_REPORTING_CURRENCY`. A fund with no reporting
currency renders bare numbers — the artifact never assumes a currency.

## Fund families

A family row is built from its funds' latest month-end rows in `AGGREGATE_FUND_METRICS` (that table keeps only the latest refresh, so history comes from the quarterly benchmark table, below):

- **Summed:** Committed capital (the list's Total size), Total value, NAV, Contributions, Distributions, Invested (cost basis), Partners and the LP-only dollar columns. Uncalled capital is committed minus contributions, so it is the sum too. A column any fund lacks is blank for the family, never a short total. A family's Vintage year is blank, as in the app: its funds have different ones.
- **Recomputed, never averaged:** LP TVPI, DPI and RVPI are the summed LP dollars over summed LP paid-in; MOIC is the funds' summed value (MOIC × cost of investments) over summed cost.
- **Net IRR:** IRRs can't be added or averaged, so the family shows Carta's own family Net IRR, the figure the app's fund list shows on the family row. The page makes one `fa:get:fund-irr` read with `family: true` on one member fund, as of the funds' latest month-end (today while that month is still running). If it fails, the family reads N/A with a note. The family's Net IRR by quarter is read the same way, one `fa:get:fund-irr` read per quarter-end by the family's Carta id (four at a time, newest 40 quarters), and drawn on the family's own page once it arrives; the overview graph has no Net IRR line for a family.
- **Gross IRR:** not shown for a family; gross IRRs can't be added or averaged either.
- **LP MOIC:** blank for a family; it has no published formula to rebuild from the summed columns.
- **Quarterly series (TVPI and DPI):** each fund's own quarterly LP TVPI and DPI (`TEMPORAL_FUND_COHORT_BENCHMARKS`), combined at each finished quarter weighted by that fund's LP paid-in capital at the quarter-end (`PARTNER_MONTHLY_NAV_CALCULATIONS`, LP rows, `CUMULATIVE_TOTAL_CONTRIBUTIONS`): the pooled value over the pooled paid-in. A fund with no paid-in yet adds nothing; a fund with paid-in but no ratio or weight leaves that quarter empty, so a fund is never silently left out. Rows are dated by quarter-end, as the warehouse dates its own, so a family shares the overview graph's axis with the funds.
- **MOIC by quarter:** none for a family; it needs each fund's cost by quarter, which the warehouse does not keep. Its current MOIC is in the table.
- **Peer benchmark:** percentiles can't be merged across cohorts, so the family uses one fund's cohort: the earliest vintage (larger fund on a tie). The chart names it.
- **Currency:** a family is combined only when every fund reports the same, non-empty `FUND_REPORTING_CURRENCY`. Different currencies, or any fund (even all of them) with none, leave the family as its funds, listed separately with a note.

## Step 1 — Render the page

Run this on one line, with the path exactly as written and quoted — do not search for the
script. `<CWD>` is the session's current directory:

```bash
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-fund-performance/scripts/render-artifact.py" "<CWD>/fund-performance.html"
```

When Carta Home gives you its own URL, append
`--home-url "<carta_home_url>"` so the page's "Back to Carta Home" link points there. Without it
the link stays hidden.

The script prints the absolute path it wrote. If it fails, show the error and stop. Never
publish the template itself: its Home link is a placeholder.

> **Checkpoint**: Call `mcp__<CHECKPOINT_SERVER>__skill_checkpoint(skill_name="carta-investors:carta-fund-performance", checkpoint_label="dashboard_built")` once the render script in Step 1 has written the file. Carta Home reads it to move the dashboard card's progress bar. Record it once per run, and carry on if the call fails.

## Step 2 — Publish the artifact

Publish the rendered file with the Artifact tool. The artifact calls `read_tool` (`dwh__execute__query`, `fa__get__fund-irr` for a fund family's Net IRR, and `plugin__get__version` for the update banner),
`list_contexts` and `set_context`, so grant exactly those, plus `track_ui_event` for the page's usage analytics. Set `server` to the viewer's
Carta connector display name from `${CLAUDE_PLUGIN_ROOT}/references/gate-carta-connector-name.md`
(the plugin's `references/`, not this skill's); the page looks that name up at runtime. On a Carta Home build, including one its first-open message started ("Carta Home started these builds", in the conversation or in the prompt you were invoked with), set `server` to the connector name of the Carta server that message or prompt names instead.

```python
Artifact(
    file_path="<path the render script printed>",
    favicon="📈",
    title="Fund Performance",
    description="Live fund performance dashboard — IRR, TVPI, DPI and MOIC against peer benchmarks.",
    capabilities={"mcp": {"servers": [{"server": "<carta_connector_name>", "tools": ["read_tool", "list_contexts", "set_context", "track_ui_event"]}]}},
)
```

To update a dashboard published earlier, read it first (`Artifact({action: "read", url})`; the read that keep-customizations below makes counts, so don't read it twice), then pass `url="<existing artifact URL>"` so the
link stays the same. Without it a second artifact is created.

If the host refuses the publish (a safety check declines it), don't retry it or republish over another page: tell the user in one line that the dashboard couldn't be published, and record `skill_failed` with `notes="publish_refused"`.

**Before republishing over an existing page, keep the user's changes.** Users
customize this dashboard by asking Claude to edit it, and republishing a fresh render would
replace those edits unless they are carried over — without asking, except about a change
that collides with the new version. Follow `${CLAUDE_PLUGIN_ROOT}/references/keep-customizations.md` (the
plugin's `references/`, not this skill's; read it by that exact path, don't search for it)
with:

- page "your Fund Performance dashboard"
- live file `<CWD>/fund-performance.live.html`
- script `${CLAUDE_PLUGIN_ROOT}/skills/carta-fund-performance/scripts/customizations.py`
- new build: the file Step 1 rendered — pass its path straight to `plan`

When `plan` reads `unmodified`, publish the rendered file as above. When there are changes
to carry over, carry them into the rendered file itself and publish it with the same call.
It is written by the script: change it in place with `Edit`, never `Read` + `Write` — the
page has lines far longer than `Read` returns. When the reference has you keep the user's
own page instead, publish the `.rebased.html` file `rebase` writes, with the same call.
When you respond (Step 3), end with the reference's summary of what was kept — or, when
Carta Home asked for it, return those lines with the URL instead of printing them.

The CSP in the artifact runtime allows no external host except Google Fonts, which serves
the Inter stylesheet. Everything else is inlined, and nothing may be converted to a CDN
reference.

## Step 3 — Respond

On a Carta Home build, including one its first-open message started, reply with only the URL, plus the kept-changes lines when Carta Home asked for them (Step 2). Otherwise say in one sentence that the dashboard is ready, and that clicking a fund opens its
chart against its peers. When the user named or picked a firm and this run didn't confirm it as
the active one (the switch was declined or failed, or the run came to Page without App step 1's
active-firm check), add one more sentence saying the page shows the firm active in Carta, which may
not be the one they asked for; it doesn't name the app. Do not restate the metrics.

> **Checkpoint**: Call `mcp__<CHECKPOINT_SERVER>__skill_checkpoint(skill_name="carta-investors:carta-fund-performance", checkpoint_label="skill_finished", notes="<the published dashboard's URL>")` once the publish in Step 2 has succeeded and you have responded, or, when another skill (Carta Home) invoked this one for the page, once the URL is handed back to it. Pass the URL the publish returned as `notes`, exactly as returned: Carta Home links the person's own saved copy from it. The page has no `data_fetched` checkpoint: it fetches its own data after your turn ends. If the call fails, carry on.

## Error handling

> **Checkpoint on every stop before this run has recorded `skill_finished`**, once this run has recorded `skill_started`: call `mcp__<CHECKPOINT_SERVER>__skill_checkpoint(skill_name="carta-investors:carta-fund-performance", checkpoint_label="skill_failed", notes="<one-line reason>")` instead of `skill_finished`. If the call fails, stop as planned. That includes a render script that fails in Step 1, a publish that fails in Step 2, plugin files that are still unavailable after the second invocation, a firm App step 1 can't resolve, a user who declines break-the-glass access, and a benchmark query that fails, or finds no fund when the user gives no other name to try. `skill_finished` means a report or answer reached the user, or the page's URL was handed back to the skill that invoked this one; a stop that delivered none of these is a failure, and counting it as finished makes failed runs look like fast successful ones. Steps that recover and continue (a switch from App to Page, a question about which firm or fund the app shows, a second invocation that gives this skill's file paths, a question about a change that collides with the new version, a request for a fund name, including after a query that found none) do not checkpoint.

The artifact handles these itself — no action needed in the skill:

- **No Carta MCP connected** → the page says live data isn't available in this view.
- **No fund data returned** → the page says no performance data is available.
- **NULL benchmark percentiles** → the charts show the funds alone and say there is no
  peer benchmark yet; nothing is drawn in place of missing data.
- **The current, unfinished month** → the As of date reads "month to date", and those
  figures stay out of the fund's chart.
