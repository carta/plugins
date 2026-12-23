---
name: carta-investment-companion
description: >-
  Use before any Carta connector tool, in the main chat, never a subagent: open the firm's
  Investments page or one holding's page beside the chat and answer from Carta reads. Use to list,
  show or pull up a firm's investments or portfolio companies ("show me my {firm} investments at
  Carta": the firm {firm}, else "{firm} Investments"; "my investments in {firm}", "what are our
  portfolio companies?"), when the user says "show me {company} inside {firm}" or with its
  ownership, "open {company}" or "how is {company} doing?", pastes a Carta link under
  /investors/firm/{firm id}/ (holding-companion, issuer-entity-link, companion/investments), or asks
  about the company open in the browser pane ("what's our ownership here?"), whatever page the chat
  started from. Answers a holding's investment, value, funds, ownership, KPIs and statements. NOT
  FOR: changing data; fund metrics or figures across companies (carta-explore-data); ownership-only
  questions (carta-portfolio-ownership); QSBS, valuations or cap table access.
user-invocable: true
model: inherit
allowed-tools:
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__get_current_user
  - mcp__claude_ai_Carta__list_accounts
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__set_context
  - mcp__carta__read_tool
  - mcp__carta__get_current_user
  - mcp__carta__list_accounts
  - mcp__carta__list_contexts
  - mcp__carta__set_context
  - mcp__carta__break_the_glass
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__get_current_user
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_accounts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__set_context
  - mcp__claude_ai_Carta__break_the_glass
  - mcp__claude_ai_Carta__view_remote_inline
  - mcp__claude_ai_Carta__view_remote_panel
  - mcp__claude_ai_Carta__companion_hub__mutate__navigate
  - mcp__carta__view_remote_inline
  - mcp__carta__view_remote_panel
  - mcp__carta__companion_hub__mutate__navigate
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__view_remote_inline
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__view_remote_panel
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__companion_hub__mutate__navigate
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__break_the_glass
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__read_tool
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__get_current_user
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__list_accounts
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__list_contexts
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__set_context
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__break_the_glass
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__view_remote_inline
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__view_remote_panel
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__companion_hub__mutate__navigate
  - mcp__claude_ai_Carta_Sandbox__read_tool
  - mcp__claude_ai_Carta_Sandbox__get_current_user
  - mcp__claude_ai_Carta_Sandbox__list_accounts
  - mcp__claude_ai_Carta_Sandbox__list_contexts
  - mcp__claude_ai_Carta_Sandbox__set_context
  - mcp__claude_ai_Carta_Sandbox__break_the_glass
  - mcp__claude_ai_Carta_Sandbox__view_remote_inline
  - mcp__claude_ai_Carta_Sandbox__view_remote_panel
  - mcp__claude_ai_Carta_Sandbox__companion_hub__mutate__navigate
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__read_tool
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__get_current_user
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__list_accounts
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__list_contexts
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__set_context
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__break_the_glass
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__view_remote_inline
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__view_remote_panel
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__companion_hub__mutate__navigate
  - mcp__claude_ai_Carta_Test__read_tool
  - mcp__claude_ai_Carta_Test__get_current_user
  - mcp__claude_ai_Carta_Test__list_accounts
  - mcp__claude_ai_Carta_Test__list_contexts
  - mcp__claude_ai_Carta_Test__set_context
  - mcp__claude_ai_Carta_Test__break_the_glass
  - mcp__claude_ai_Carta_Test__view_remote_inline
  - mcp__claude_ai_Carta_Test__view_remote_panel
  - mcp__claude_ai_Carta_Test__companion_hub__mutate__navigate
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__read_tool
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__get_current_user
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__list_accounts
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__list_contexts
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__set_context
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__break_the_glass
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__view_remote_inline
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__view_remote_panel
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__companion_hub__mutate__navigate
  - mcp__claude_ai_Carta_Preprod__read_tool
  - mcp__claude_ai_Carta_Preprod__get_current_user
  - mcp__claude_ai_Carta_Preprod__list_accounts
  - mcp__claude_ai_Carta_Preprod__list_contexts
  - mcp__claude_ai_Carta_Preprod__set_context
  - mcp__claude_ai_Carta_Preprod__break_the_glass
  - mcp__claude_ai_Carta_Preprod__view_remote_inline
  - mcp__claude_ai_Carta_Preprod__view_remote_panel
  - mcp__claude_ai_Carta_Preprod__companion_hub__mutate__navigate
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__read_tool
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__get_current_user
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__list_accounts
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__list_contexts
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__set_context
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__break_the_glass
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__view_remote_inline
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__view_remote_panel
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__companion_hub__mutate__navigate
  - mcp__claude_ai_Carta_Demo__read_tool
  - mcp__claude_ai_Carta_Demo__get_current_user
  - mcp__claude_ai_Carta_Demo__list_accounts
  - mcp__claude_ai_Carta_Demo__list_contexts
  - mcp__claude_ai_Carta_Demo__set_context
  - mcp__claude_ai_Carta_Demo__break_the_glass
  - mcp__claude_ai_Carta_Demo__view_remote_inline
  - mcp__claude_ai_Carta_Demo__view_remote_panel
  - mcp__claude_ai_Carta_Demo__companion_hub__mutate__navigate
  - mcp__Claude_Browser__preview_start
  - mcp__Claude_Browser__tabs_context
  - mcp__Claude_Browser__navigate
  - mcp__Claude_Browser__get_page_text
  - mcp__Claude_Browser__javascript_tool
  - mcp__remote-devices__Claude_Browser__preview_start
  - mcp__remote-devices__Claude_Browser__tabs_context
  - mcp__remote-devices__Claude_Browser__navigate
  - mcp__remote-devices__Claude_Browser__javascript_tool
  - enable__mcp__remote-devices__Claude_Browser
  - mcp__ccd_view__show_pane
  - ToolSearch
  - Read
  - AskUserQuestion
  - Skill(data-collection-companion-dev:carta-data-collection-dev)
  - Skill(carta-investors:carta-data-collection)
  - Skill(carta-investors:carta-portco-financials-and-kpis)
---

<!-- carta:plugin-version -->
<carta-plugin>carta-investors:7.117.18</carta-plugin>

> **If this plugin's files can't be found:** a path that still shows an unreplaced `${…}` variable, or a "not found" when you read or run one of this skill's files, means the skill loaded before this session's computer link was ready. Invoke this skill once more with the Skill tool and use the paths that copy gives. If they're still unreplaced, tell the user Carta's plugin files aren't available in this session yet (link your computer, then ask again) and stop. Don't search the disk for them.

# Investment companion page

The page is read-only. It shows one holding of the user's firm, top to bottom, in the sections
step 6's table names by the page's own headings. Nothing here changes Carta's data; step 6b can
switch the user's active firm, also for the ownership-by-fund rule, and says so. Answers come from
Carta MCP reads, never from the page. The page text read back while opening a page only shows
that the page opened: never take a figure, a count or a company from it, and never set it
against a read.

## 1. Load the tools, pick the server and the firm

In the first tool block, read `${CLAUDE_PLUGIN_ROOT}/skills/carta-investment-companion/references/pick-firm.md` and
`${CLAUDE_PLUGIN_ROOT}/skills/carta-investment-companion/references/open-companion-page.md`
(this skill's own `references/`, not the plugin's; do not search for them), and run:

```
ToolSearch(query: "select:mcp__Claude_Browser__preview_start,mcp__Claude_Browser__tabs_context,mcp__Claude_Browser__navigate,mcp__Claude_Browser__get_page_text,mcp__Claude_Browser__javascript_tool,mcp__remote-devices__Claude_Browser__preview_start,mcp__remote-devices__Claude_Browser__tabs_context,mcp__remote-devices__Claude_Browser__navigate,mcp__remote-devices__Claude_Browser__javascript_tool,enable__mcp__remote-devices__Claude_Browser,mcp__ccd_view__show_pane")
```

Then pick the Carta server and the firm as `pick-firm.md` says. Its `organization_pk` is
`owner_id` in every command below.

**The hub panel.** When a read's result has `show_panel`, read
`${CLAUDE_PLUGIN_ROOT}/skills/carta-investment-companion/references/open-hub-panel.md`
and the plugin's `${CLAUDE_PLUGIN_ROOT}/references/open-remote-panel.md` together.
Do not search for them. Follow those steps in place of `open-companion-page.md` for that
read's page, and print no link to a page the panel opened or moved to in this turn. A result with no `show_panel` opens its page
as `open-companion-page.md` says, everywhere below, until the hub has opened in this chat: from
then on, such a page gets its `companion_url` alone, as a link, and never the browser pane. Once the panel has opened in this chat,
never open or navigate the browser pane for a later page the hub opens or moves to: moving the hub is the whole action.
The browser pane's page is then not a link (`pick-firm.md`) and step 4's pane check does not apply:
a request for one company that names none and no link asks which company, and a read with
`show_panel` follows the panel steps above.

**A `portfolio_holding` command answers `Unknown tool`, or that it is not enabled for this
user:** the companion pages are not on for
this person on that server. Say in one line that the companion pages aren't available for them on
this Carta environment, and stop. Do not search for another command, do not open a page, and do
not hand the request to another skill: only this skill's reads check the firm by its id.

**A Carta call answers `break_the_glass_required`:** read
`${CLAUDE_PLUGIN_ROOT}/references/break-the-glass.md` (the plugin's own `references/`, not this
skill's; do not search for it) and follow it.

## 2. Which holding

**The user asks for the firm's investments, not one company** ("show me {firm}'s investments",
"show me {firm} investments", "my investments in {firm}", "list our portfolio companies", "open all investments", "back to All investments", or a pasted
`/investors/firm/{firm id}/companion/investments` link with no entity link id after it, which
gives the firm already): there is
no holding. Skip the rest of this step and steps 3 to 6. First, in one tool block, call
`portfolio_holding:get:investments_page` with `{"owner_id": <owner_id>}`. Pass nothing else.
That call is never skipped, wherever the firm was picked.
Follow `open-companion-page.md` with the result's `companion_url`, unless the hub panel opened or moved for this read (`open-hub-panel.md`). The page names the firm and
lists its investments, each company linking to its own page. Print its link unless the hub panel
opened or moved to the page in this turn. A null
`companion_url` → say in one line there is no Investments page here, and offer to open a
company's page. Never build or guess a URL.

In the same tool block, call `portfolio_holding:list:holdings` with `{"owner_id": <owner_id>}`.
Pass nothing else. That read says what the firm holds, whether or not the page opened: say how
many holdings the firm has (`count`), name the first ten rows, in the read's order, and offer to
open a company's page. The read gives up to 25 rows and the reply still names ten: the page is
where the list is read. More than ten holdings → say the names are the first ten; when the page
opened, say it lists the rest; otherwise say there are more and offer to find one by name.

Otherwise read `${CLAUDE_PLUGIN_ROOT}/skills/carta-investment-companion/references/pick-holding.md`
(this skill's own `references/`, not the plugin's; do not search for it) and follow it. It ends with the holding's `name` and `entity_link_id`.

## 3. Read the holding

Call `portfolio_holding:get:holding` with `{"owner_id": <owner_id>, "entity_link_id":
"<entity_link_id>"}`. Pass nothing else.

A refusal (not held, no access) → say this person can't open this holding, and stop. A name in
`unavailable` is a part that couldn't be read: leave it out, and if asked about it, say it
couldn't be read. Never fill it in.

**Several companies on one entity link.** A refusal that says the entity link carries several
companies names each with its `corporation_id`. Call the read again with `"corporation_id":
<the picked row's corporation_id>` added, and add the same `corporation_id` to every later
`portfolio_holding` read and view of this holding that takes an `entity_link_id`. When the holding
came with no `corporation_id` (a hand-over), take the listed company whose name is the holding's
`name`; when none matches exactly, ask which company with `AskUserQuestion`, one option per
listed company. Pass a `corporation_id` only for a holding whose read was refused this way, and
never one the refusal did not list; never answer about one company from a read of the other.

## 4. Open the page

Check the pane first, before anything in `open-companion-page.md`.

**The pane already shows this holding** (the last segment of its current URL's path, from
`tabs_context`, ignoring a trailing slash, a query string or a fragment, is this
`entity_link_id`, under any of the three holding paths; and, when step 3 passed a
`corporation_id`, the URL's `corporation_id` query parameter is that id): the user is already on the page, in
the firm's companion hub or on its own. Do not open, navigate or read anything back: print the
link, say the page is beside the chat, and answer from the reads. Opening `companion_url` there
would reload the page the user is reading.

**Handed over after a publish** (`pick-firm.md`): the user just published this company's
financials, so the page must show them. When none of `profit_and_loss`, `balance_sheet` and
`cash_flow` is in the holding read's `related_reads`, or all three are in `unavailable`,
the new figures are not showing yet. A company with only some of the three still opens its page. Skip this page: call `portfolio_holding:get:investments_page`
with `{"owner_id": <owner_id>}` and follow `open-companion-page.md` with its `companion_url`
instead, unless the hub panel opened or moved for this read (`open-hub-panel.md`). Either way,
say in one line that the new figures are still being added and the firm's Investments page is
open, and stop. A null `companion_url` → say nothing and stop.

Otherwise follow `open-companion-page.md` with the read's `companion_url`, unless the hub panel opened or moved for this read (`open-hub-panel.md`). The page holds the
company's name and a Holdings section. Always print the link, even when the browser pane opens;
when the hub panel opened or moved to the page in this turn instead, print none.

## 5. Say what you found

A lead sentence, then the figures in a table, as "How to show it" in step 6 says. The lead names
the company (`name`, and `industry` when known), the firm, and how many of its funds hold the
company (`fund_count`), and says the page is beside the chat when it is open:

> **Globex** (Software), held by **{fund_count} funds** of **Krakatoa Ventures**. Its page is open beside the chat.

The table holds the firm's ownership on each basis step 6 lets you state, and the issuer
`total`'s cost, value and `multiple`, one row each, in the two-column form. Then offer what the
user can ask next, by the page's section names, and the firm's Investments page, in one line.

A read with `cost_value_gap` leads differently: name the company, then give the sentence step 6
has for that gap in place of the fund count, and leave the cost, value and multiple rows out of
the table.

Two dates, never one for the other. `valuation_date` is the date of the valuation behind the
value, the page's "As of": give the value as of it. `as_of_date` is the date the holdings were
read for: name it only when the user asked for a date. A read with no `valuation_date` gives
the value as of `as_of_date`.

Money needs its currency. Use the read's `currency`. When it has none, the funds hold in
different currencies: give each fund's figures with that fund's `currency`, never one total, and
never add figures across funds. Never assume USD.

## 6. Questions

Answer in chat from the reads and name the page section where the user can see more, as the
Section column spells it: those are the page's headings, top to bottom.

### Show me the cap table or the rounds

When the user asks to *see* the company's ownership or cap table by share class, or its
financing history or rounds ("show me the cap table", "show me the rounds"), and the matching view
is offered, open it instead of writing the table. A view is offered when the server lists it:
before the first one, run `ToolSearch(query: "select:mcp__<server>__view_remote_inline")`, with
`<server>` the name of the Carta server step 1 picked (the prefix its `read_tool` carries), and
read the server's help for the view. A read with `cap_table_updating: true` or `ownership_gap`
opens no view: its own rule below gives the answer. A view the server does not list, or no
`view_remote_inline`, is not offered, and the answer is a table, as "How to show it" says.

| The user asks to see | View |
|---|---|
| Ownership, the cap table by share class | `portfolio_holding:view:ownership` |
| Financing history, the rounds | `portfolio_holding:view:financing_history`, except for a holding whose read carries `financing_history_view: funding_rounds`, which opens no view (see its rule below), and none for a read that carries `shows_financing_history: false` (see its rule) |

Call `view_remote_inline` with `{"name": "<view>", "params": {"owner_id": <owner_id>,
"entity_link_id": "<entity_link_id>"}}` (plus `"corporation_id"` when step 3 passed one), the same
ids step 3 read the holding with. Then reply with
one lead sentence in the page's words and nothing else: the view shows the section, so do not
re-type its figures as a table. When the view answers that there is no view to show, answer from
the reads, as the rest of this step says.

Only a request that says to show, see, open or display the section opens a view. A question
("what is the financing history?", "what are the rounds?", "list the rounds", "tell me about the
cap table") gets the table, as "How to show it" says, with no view. A question about one figure
("what's our fully diluted ownership?", "how much did they raise?", "what was the last
post-money?") is answered in words from the reads, with no view.

### How to show it

The chat is read beside the page, so it speaks the page's language and shows figures the way the
page does.

- **A lead sentence, then the table.** One sentence with the answer's scope and its headline
  figure, bold, in compact money: what was read and for whom, the firm by name. State only
  figures the read carries. *"**Globex**, in **Krakatoa Ventures**' portfolio, raised **{the
  read's total, compact}** in financing rounds."* Then the table, then any
  sentence a rule below asks for (what a total leaves out, which funds a figure covers). No
  sentence of the answer, before or after the table, is an analysis, a ranking, a cause or a
  comparison between periods or rows, unless a rule below asks for it: the table shows how the
  figures moved. None says how many rounds there were, either: the financing read's `count` and
  `row_count` count its rows, and one round can close in several share classes while a SAFE or a
  note has a row of its own, whatever `shown_as` calls a row.
- **Rows and columns are the page's.** A list of rows (financing rounds, shareholders, share
  classes, statement lines, KPIs) is a table with the page section's own column names, in its
  order, rows in the order the read gives them. A set of single figures (the Overview's) is the
  two-column form with an empty first header:

  ```
  | | {company} |
  |:---|---:|
  | {what the figure is} | {the read's figure} |
  ```

  Left-align text columns and right-align numbers, headers included.
- **Totals come from the read, as the last row, bold.** Never add a column up yourself, and never
  give a total the read does not carry. A column the read totals in more than one currency gets one
  total row per currency.
- **Asked how a figure is calculated, show what makes it up.** A figure that is the sum of rows
  the page shows gets those rows, then its own total, then one line naming what it adds up: the
  Holdings total is the funds' rows, the Top 10 total is the ten rows shown and not the whole
  company, the firm's ownership is its rows under each share class (as its rule below says), and
  Amount raised is the share classes and the convertibles (as its rule below says). A ratio is
  explained in words, with the read's own figures and no new one: the gross return multiple is
  the value over the cost, and the remaining shares in the latest plan are a fraction of the
  company's fully diluted shares. Never answer "Carta returned it" or "I didn't calculate it":
  say what the figure is made of, for these figures. Any other figure (a KPI, a statement line, a
  round's post-money) is the company's or Carta's own as its read gives it: say which, and name
  no parts.
- **Render straight through.** Every figure is the read's own: no recomputed share, ratio or
  difference, no column the read lacks. A value the read leaves out shows as `—`, and the sentence
  under the table says Carta shows no figure for it.
- **Columns by section:**

  | Section | Columns |
  |---|---|
  | Financing history | Round · Closing date · Cash raised · Shares · Original issue price · Fully diluted · Post-money |
  | Ownership (share classes) | Share class · Authorized shares · Outstanding · Outstanding ownership · Fully diluted · Fully diluted ownership · Amount raised |
  | Top 10 shareholders | Stakeholder · Outstanding · Outstanding ownership · Fully diluted · Fully diluted ownership · Total cash raised |

  For a holding whose read carries `financing_history_view: funding_rounds`, the Financing history
  columns are the `columns` of `related_reads.financing_history.shown_as`, not the row above.

  Statements and KPIs: one row per line or KPI, in the read's order and under the read's own
  label, letter for letter (`Gross Margin %`, `50000 - Cost of Goods Sold`), since that is how
  the page lists them; then one column per period, oldest first. The table holds the latest six
  periods the read gives, as the page's table does, unless
  the user asks for others. When it leaves out periods the read gave, or lines or KPIs the user
  asked for, say under it how many, and that the page's section shows them. Each read is a
  table of its own, headed by its page section's name (KPIs, Profit & loss, Balance sheet, Cash
  flow), in an answer that draws on several ("how is it doing?") as in any other: a row of one
  read never goes into another read's table, and a statement read beside the KPIs changes
  nothing in the KPI table.
- **Formatting:**
  - Money: the read's currency symbol, thousands separators, whole units (`$4,500,000`), except
    in a table column whose `shown_as` example shows two decimals, which keeps them
    (`$4,500,000.00`); a per-share price to two decimals (`$1.25`). In the lead sentence only,
    compact to one decimal (`$4.5M`, `$850.0K`).
  - Ownership: a percentage to three decimals (the read's 0.15 is `15.000%`); other percentages
    to one decimal.
  - Multiples: two decimals and a lowercase `x` (`1.42x`).
  - Share counts: whole numbers with thousands separators.
  - Dates: `Mmm D, YYYY` (`Mar 4, 2025`).
  - Periods: a column is headed by the period as the read names it. A statement's period is
    its end date (`Sep 30, 2026`); a KPI's is a month, `Mmm YYYY` (`09/2026` is `Sep 2026`).
    Never a quarter or a fiscal year: the read does not say which one a period is.
  - Text the company typed (a KPI whose `unit` is `TEXT`): as typed, whatever its label says
    (`7000000` stays `7000000`). Never as money, a percentage or a number with separators.
  - A negative amount in parentheses: `($120,000)`.
- **Never name the machinery.** No command, field or read name (`firm_fully_diluted_ownership`,
  `portfolio_holding:get:holding`), no id, and never this skill or its rules ("per the skill's
  rule"). Say what Carta shows, in the page's words: "Carta shows no outstanding ownership for
  your firm here", not "`firm_outstanding_ownership` is missing from the read".

| The user asks | Read | Section |
|---|---|---|
| About the company? CEO? | `portfolio_holding:get:holding`: `industry`, `ceo`, `tags` | Overview |
| Primary contact? Who do we talk to there? | `portfolio_holding:get:holding` (already read): `primary_contact` | Overview |
| What did we invest? What is it worth? Which funds? | `portfolio_holding:get:holding` (already read): each fund's shares, cost, value, gain/loss, and the issuer total; on a read with `cost_value_gap`, which funds hold it also takes the "Our ownership by fund?" row's read, as the `cost_value_gap` rule says | Holdings |
| Our ownership? How much do we own? Fully diluted or outstanding? | `portfolio_holding:get:holding` (already read): `firm_fully_diluted_ownership` and `firm_outstanding_ownership`; for a basis whose figure is 0 or above 1, except a read with `ownership_gap`, `portfolio_holding:get:top_shareholders` with `related_reads.top_shareholders.params` | Overview |
| How is our ownership calculated? Which share classes make it up? | for a basis whose figure is above 0 and at most 1, except a read with `ownership_gap`, `portfolio_holding:get:top_shareholders`, with `related_reads.top_shareholders.params`: `viewing_firm` | Ownership |
| Our ownership by fund? On a past date? | `portfolio_holding:list:ownership` with `companies` set to the holding's `name` cut at its first comma, since the read splits `companies` on commas and matches part of a name (`Globex` for "Globex, Inc."), never `owner_id`, which this read does not take, and `as_of` for a past date: the company whose `company_name` is the holding's whole name: give only `shares_held` (call them fully diluted shares) and `fully_diluted_ownership`, for the company and for each of its `funds` | Overview |
| Share classes? The company's cap table? | `cap_table:list:ownership`, with `related_reads.ownership_by_share_class.params`; while the answer has a non-null `next`, call it again with the same params and `after` set to `next` | Ownership |
| Gross return multiple? Cost and value on the Overview? | `portfolio_holding:get:holding` (already read): `fund_admin_schedule` | Overview |
| Remaining option pool? Shares left to grant? | `portfolio_holding:get:holding` (already read): `option_pool` | Overview |
| Top holders? Where do we rank? | `portfolio_holding:get:top_shareholders`, with `related_reads.top_shareholders.params` | Top 10 shareholders |
| Financing history? Last round? Cash raised in each round? Last post-money valuation? | `related_reads.financing_history`'s `command` with its `params` when the holding read carries `financing_history_view: funding_rounds` (`cap_table:get:funding_rounds` with the company's `corporation_id`); otherwise `cap_table:list:financings`, with `related_reads.financing_history.params`; none when the read carries `shows_financing_history: false`, see its rule | Financing history |
| Total cash raised? How much has the company raised? Amount raised? | `cap_table:compute:amount_raised` with the `corporation_id` from `related_reads.ownership_by_share_class.params`, and `financing_history_view: "funding_rounds"` when the holding read carries it (one call, no other read); when it answers that it is not enabled, or `Unknown tool`, `cap_table:list:ownership`, with `related_reads.ownership_by_share_class.params`; while the answer has a non-null `next`, call it again with the same params and `after` set to `next`: `summary.total_cash_raised`, and the `cash_raised` of each row whose `kind` is `share_class`, `warrant_block` or `note_block` | Ownership |
| SAFEs, convertible notes? | `cap_table:list:ownership`, with `related_reads.ownership_by_share_class.params`; while the answer has a non-null `next`, call it again with the same params and `after` set to `next`: the rows whose `kind` is `note_block`, one per round, with `principal`, `interest` and `cash_raised` | Ownership |
| Revenue, margins, profit? | `portfolio_holding:get:statement`, with `related_reads.profit_and_loss.params` | Profit & loss |
| Cash, debt, equity? | `portfolio_holding:get:statement`, with `related_reads.balance_sheet.params` | Balance sheet |
| Cash flow? | `portfolio_holding:get:statement`, with `related_reads.cash_flow.params` | Cash flow |
| Burn, headcount, ARR, other KPIs? | `portfolio_holding:get:kpis`, with `related_reads.kpis.params` | KPIs |

- **The firm's ownership is `firm_fully_diluted_ownership` and `firm_outstanding_ownership`,
  and nothing else**, except as the rule for a figure of 0 or above 1 says, except for a read
  with `cap_table_updating: true`, and except a read with `ownership_gap`, and for
  ownership by fund or on a past date, which `portfolio_holding:list:ownership` gives as the
  table says. Both are fractions held by the funds this person can view:
  `firm_fully_diluted_ownership` of the company's fully diluted shares (the page's Ownership
  tile), and `firm_outstanding_ownership` of its outstanding shares only. Name the basis with
  every figure ("{the figure} fully diluted"). Asked for "our ownership" with no basis → give fully
  diluted, and outstanding beside it when the read has it. Give each as a percentage to three
  decimals, as the page does (0.15 is 15.000%), and say it covers the funds they can view.
  Each basis stands on its own: a figure that is missing, 0 or above 1 changes the answer on
  its basis only, and the other basis's figure is still given. A basis not in the read → say Carta shows no figure on that basis for this company, and never work one out. Neither in the
  read → Carta shows no ownership figure for this firm: say so in one line, and add that they can ask for the firm's ownership by fund, which the table's
  `portfolio_holding:list:ownership` row answers here. Do not hand that request to another skill. Never work one out, and never say what a
  division would give: not from the Holdings shares, which are fund admin positions and not the
  cap table's count, not from a share class total, and not from a shareholder row's shares. Saying
  how a figure the read gives is made up is the next rule's, not working one out.
- **Asked how the firm's ownership is calculated or what makes it up** ("how did you get our
  outstanding ownership?", "which share classes is that?", "how is that number calculated?"), for
  a basis whose figure the holding read gives above 0 and at most 1, except a read with
  `ownership_gap`, whose sentence is the answer: call `portfolio_holding:get:top_shareholders` with
  `related_reads.top_shareholders.params`, once, and read its `viewing_firm`, the firm's own rows
  that the Ownership section shows under each share class. Give its `holdings` as a table, in the
  read's order, with the columns Holding · Outstanding · Outstanding ownership · Fully diluted ·
  Fully diluted ownership; a warrant or option plan row, which counts toward fully diluted only,
  shows `—` in both outstanding columns. The last row, bold, is `viewing_firm.name` with the
  group's own figures. Then:
  - Each basis whose group figure is, to three decimals, the figure you gave for it → say it is
    the sum of the rows, by name, with each row's own figure: "**15.420%** outstanding is
    **9.310%** in Series B Preferred plus **6.110%** in Series A Preferred." When the rows'
    figures shown to three decimals do not add up to it exactly, add that the difference is
    rounding. Each row is the firm's shares of that holding over the company's outstanding (or
    fully diluted) shares, so the rows add up to the firm's figure: say so in one line. This
    comparison of the two reads is the one this rule sets, and it is the only one.
  - A basis whose group figure differs → give the rows, and no sum and no reason for that basis:
    say the page's Ownership tile and these rows are Carta's own figures, each as Carta gives it.
  - No `viewing_firm` (the read lacks it, refuses, or answers `cap_table_updating: true`), or no
    `top_shareholders` in `related_reads` → say Carta shows no breakdown of the firm's ownership
    by share class for this company. When the read has `figure_compositions`, say what the figure
    counts, as its rule says. Never work a breakdown out.
  - Asked in the same message why one basis is higher, answer that too, as the
    `figure_compositions` rule says.
- **`portfolio_holding:list:ownership` answers on the fully diluted basis only.** Never quote,
  restate or compare its `outstanding_ownership`, for the company or for a fund: it counts
  warrants and as-converted shares as issued shares, so it can read higher than the cap table.
  Outstanding ownership for the firm is `firm_outstanding_ownership` from
  `portfolio_holding:get:holding`, as the rule above says, today only.
- **`portfolio_holding:list:ownership` answers for the connector's active firm, not for an
  `owner_id`.** When its answer carries `firm` and `firm.owner_id` is not the firm in hand, use
  none of its figures: say the connector is on another firm, and offer to switch to the firm in
  hand. On a yes, switch as step 6b's "Anything else" steps 1 and 3 do (the `list_contexts` row
  by `carta_id`, then `set_context` with its `firm_id`, saying the active firm is now this one),
  then call `portfolio_holding:list:ownership` again. With no such row, say the connector can't
  be switched to this firm here, and give no ownership by fund. An answer with no `firm` is used
  as it is.
- **A fund's own outstanding ownership comes from the Investments page with that fund picked.**
  Asked for the outstanding ownership of a fund or SPV the user names, as of today, in this
  company or across the fund's companies → read it as
  `${CLAUDE_PLUGIN_ROOT}/references/fund-outstanding-ownership.md` says (the plugin's own
  `references/`, not this skill's; do not search for it), and for one company give only that
  company's row. Where that file says to answer as this skill says, and for outstanding
  ownership by fund with no fund named or on a past date → say Carta gives outstanding
  ownership here for the firm as a whole, as of today, and for one fund at a time on the firm's
  Investments page; give the fully diluted figures `portfolio_holding:list:ownership` has for
  ownership by fund or on a past date, and otherwise the firm's from
  `portfolio_holding:get:holding`, never a figure from an Investments answer that file says not
  to use; and never work an outstanding figure out, not from `shares_held` and not from
  `outstanding_shares`.
- **A read with `cap_table_updating: true` gives no cap table figure.** Carta is rebuilding the
  company's cap table, and until it is done its figures are incomplete. Say in one line that Carta
  is updating this company's cap table, that it usually takes a few seconds, and that they can
  ask again in a moment. Give no ownership (fully diluted or outstanding), option pool, share
  class, shareholder row or rank from that read or another one meanwhile, never quote, estimate
  or work one out, and never fall back to `portfolio_holding:get:top_shareholders` for it. The
  Investments list is another read: its row for this company carries a stored ownership, so
  leave that figure out too, even when the list was read earlier in this chat. When the user
  asks again, read the holding again: never answer from the read that said updating. No "Not in
  the read" answer about a cap table figure applies: a figure the read leaves out while it is
  updating is not missing from the company.
- **A read with `ownership_gap` gives the answer: say why, and stop looking for a figure.**
  Say it in one plain sentence, in the page's words. Do not call
  `portfolio_holding:get:top_shareholders` or any other read to find a figure, never estimate
  one, and never say the ownership is "zero" or "missing" (a 0% that a gap below gives is not
  "zero"). This wins over the rule below for a
  figure of 0 or above 1, and over the rule above for how the firm's ownership is calculated. By value:
  - `not_shared` → "**{Company}** doesn't share ownership with your firm on Carta." When the read
    has `can_request_cap_table_access: true`, add that they can ask the company for cap table
    access from the company's page in Carta.
  - `no_shares_held` → "The funds you can view hold no shares on **{Company}**'s Carta cap table today."
    The 0.000% on both bases may be given beside it, as the page shows, except when
    `position_end.reason` is `went_public` or `left_carta` (the rule below).
  - `no_cap_table` → "**{Name}** isn't linked to a company on Carta, so Carta shows no cap table
    or ownership for it here." {Name} is the holding's name as the read gives it. Never say the
    company has no cap table, and never point to another entry by matching names.
  - `investor_records_only` → "**{Company}**'s cap table on Carta is firm-managed: it lists only
    the holdings investors recorded, not the whole company, so Carta has no ownership figure for
    it." Never give a percentage for it on either basis, not 0% and not 100%.
  - `convertibles_only` → "Your funds hold only convertibles on **{Company}**'s Carta cap table,
    which carry no shares until they convert, so ownership is 0% on a share basis today." The
    read's figures are kept: give the 0.000% on both bases beside it, as the page shows. Never
    say the firm has no position or has exited.
  - `updating` → the `cap_table_updating` rule above.
  A read without `ownership_gap` follows the rules as written.
- **When the holding read has `ownership_gap: "no_shares_held"`, `position_end` says how the
  position ended; word it by `reason`, and never guess a reason from anything else** (a zero
  ownership, an Inactive badge, canceled securities, the firm-wide list). `acquired`, `sold` or
  `dissolved` → "Exited", and how: acquired, sold in a secondary, or dissolved, with `ended_on`
  as the date when it is there. `went_public` → the company went public and its cap table left
  Carta on that date, and shares the funds hold since then are not on Carta. `left_carta` → the
  company no longer keeps its cap table on Carta, so the funds' securities show as canceled
  there, which does not mean they were sold. Never call `went_public` or `left_carta` an exit,
  and never say the firm holds 0% for them. With no `position_end`, say only that the funds hold
  no shares on the company's cap table today, and never infer an exit, a sale or a write-off.
- **When the holding read has `reference_cap_table: true`, its cap table figures come from the
  firm's reference cap table,** the one Carta measures the firm's ownership against: the option
  pool, and the share classes, shareholders and Top 10, convertibles and amount raised that the
  reads in its `related_reads` give. With the first such figure in an answer, say once "From
  your reference cap table". Financing history is the exception: Carta keeps it on the company
  itself, so `related_reads.financing_history` carries the company's own id, and its rounds, last
  round and post-money valuation are never called figures from the reference cap table. Take
  every id from `related_reads` as given: never replace it with the holding's `corporation_id`,
  and never read the company's own cap table to check a figure or fill a gap. A holding read
  without `reference_cap_table` says nothing about a reference cap table.
- **When the Top 10 read has `summed_holders`, its ranks cover only the holders the company's cap
  table names.** Carta sums every other holder into that one group. Say in the lead sentence that
  it ranks the named holders ("the largest named holder"), give the firm's rank as its rank among
  them (with no row for the firm, it is not among the top ten named holders), and never call a row
  the company's largest or top shareholder overall. Give
  `summed_holders` in a sentence under the table, under its `name` as the read has it and with its
  figures: never as a table row, never with a rank and never added to the total. A read without
  `summed_holders` says nothing about summed holders.
- **An ownership figure of 0, or above 1 (more than 100%), is never stated on its basis.** The
  other basis's figure still stands. A figure like that is not a stake the firm holds on that
  basis: the read could not set the firm's shares against the company's total, as when the
  company's cap table on Carta carries no shares. Call
  `portfolio_holding:get:top_shareholders` with `related_reads.top_shareholders.params` and take
  the row with `is_viewing_firm`; its figure on the same basis (`fully_diluted_ownership` or
  `outstanding_ownership`), above 0 and at most 1, is the firm's ownership on that basis: give
  it as the firm's row on the company's cap table, and say it counts the whole firm. No such
  row, or that figure outside that range → say Carta shows no ownership figure on that basis for
  the firm on this company's cap table, and give no percentage for it.
- **The primary contact is `primary_contact`:** give its `name`, `title` and `email` as the
  read has them. Not in the read → Carta shows no contact for this holding: say so, and say the
  page's About card shows one when the company has it. Never take a name or an email from the
  page, and never look one up with another command.
- **The Overview's cost, value and gross return multiple are `fund_admin_schedule`** when the
  read has it: its `total`, one figure per currency symbol, and `gross_return_multiple`. Never
  add figures of different symbols, and never work a multiple out. Not in the read → answer cost
  and value from the Holdings `total`, and say Carta shows no gross return multiple. A `multiple`
  that is null (cost of 0 or less) is the same: Carta shows no gross return multiple.
- **A read with `cost_value_gap` says why it has no cost, value, gain or multiple, and that one
  sentence is all the reply says about them.** `no_fund_admin_position` → "No fund admin
  position is linked to **{Company}**'s holding, so its page shows no cost, value or funds."
  `fund_admin_schedule_refused` → "Carta doesn't show you fund admin cost or value for
  **{Company}**." When the user asked for the gain or the multiple, name them in the first
  ("…shows no cost, value, gain, multiple or funds") or the second ("…fund admin cost, value,
  gain or multiple for **{Company}**"). For cost, value, gain and multiple it replaces the sentence any other rule gives when
  the read leaves one out, the rule above's for the gross return multiple included; every other
  figure keeps its own rule. Never write "held by 0 funds", and
  give no cost, value or multiple row. Then, in the same reply: when
  `portfolio_holding:list:investments` was read in this chat and its row of exactly this name
  has a cost or value, give them as the Investments list's, each worded by its own key of that
  row's `sources` (step 6b); otherwise, when the holding read has `cost_value_from_cap_table`,
  call that read (its `command` with its `params`) and give the row of exactly this name as the
  rule says; without `cost_value_from_cap_table`, offer the firm's Investments list, which can show
  what the company's cap table records. Both are true at once: the holding's page shows no cost or
  value because no fund admin position is linked, and the Investments list has a cost and value
  from the company's cap table. Never call either a correction of the other, never take back a
  figure given earlier from the list, and add no remark on how far to trust either. A read without
  `cost_value_gap` follows the rules as written.
- **Asked which funds hold a holding whose read has `cost_value_gap`, the funds come from
  `portfolio_holding:list:ownership`.** The fund admin books' empty `funds` says nothing about who
  holds the shares; the company's cap table does. Give the gap's sentence, then call the read as
  the "Our ownership by fund?" row says, and give each of the company's `funds` as that row does,
  as the funds that hold shares on the company's cap table. Then say Carta has no figure for what
  each fund invested, for the read's `cost_value_gap` reason, worded as the `cost_value_gap` rule above words it. A company under the read's
  `firm_level_companies` instead is held by the firm as a whole, with no fund behind it: say so,
  with that entry's `fully_diluted_ownership`. A read that fails, or says why it is empty
  (`empty_because`), means Carta could not read the firm's ownership by fund here; never say that
  no fund holds the company. Otherwise, a read with no row for the company means Carta lists no
  fund holding shares on its cap table today: say that. Never say Carta cannot say which funds
  hold the company, or that it has no list of funds.
- **`option_pool` is the company's latest equity plan only, so name it "Remaining shares in
  latest plan"**, never "remaining option pool" or "the option pool", even when the user asks for
  the option pool by that name: give `shares_available`, and `fraction_of_fully_diluted` as a
  percentage of fully diluted, under that name. `is_only_plan` true → add that it is the company's
  only plan. `is_only_plan` false → add that the company has other plans, which this figure leaves
  out, and never call it the company's whole pool. Not in the read → Carta shows no remaining
  shares in the latest plan for this company: say so.
- **A read with `figure_compositions` says what each figure counts.** It has an entry for each of
  `fully_diluted_ownership`, `outstanding_ownership`, `option_pool_available`, `amount_raised`
  (the Ownership tile), `share_classes_amount_raised` (the share class table's Total) and
  `financing_rounds_cash_raised` (Financing history; a funding-rounds holding has no such entry), with `counts` and `leaves_out` lists drawn
  from `common_classes`, `preferred_classes`, `options`, `warrants`, `option_pool` and
  `convertibles`; `over` names the figure a ratio is of, and `estimated` is true when Carta
  estimates the cash raised.
  - A question about how a figure is calculated, or why two figures differ, is answered from these
    lists in plain words: "Amount raised counts common, preferred, warrants and convertibles;
    Financing history counts preferred rounds and convertibles, so it leaves out common." Name
    only the parts the lists give, and never a part they don't. When `estimated` is true, say
    Carta estimates it.
  - Asked why one ownership basis is higher than the other: say first which one is higher,
    when the question has it the other way round. Both are the funds' shares as a fraction of a
    total, and `over` names it. Fully diluted's total also counts each part that is in its
    `counts` list and in outstanding's `leaves_out` list, named as the lists give them and no
    other, so it is the bigger total.
    - Outstanding is the higher figure → the bigger total is the whole reason: give it and stop.
      Say nothing about what the funds' own position holds or lacks.
    - Fully diluted is the higher figure → say it reads higher only when the funds' own shares
      include those parts, which the read does not break out, and name no other cause.
  - A total you give may carry one clause naming what it counts.
  - Never work a figure out from them, and never put a field or part key in the answer: say
    "common", "preferred", "options", "warrants", "the option pool" and "convertibles".
  - A read without `figure_compositions` follows the rules as written, and names no part a figure counts beyond what those rules say.
- **Never compute across reads, and never explain a gap between them.** No percentage, ratio, sum
  or difference from the figures of two different reads. When two figures differ, by one unit or
  by millions, give each figure with the page section it comes from (the table's Section column)
  and no reason for the difference; asked for one, say Carta gives none, and name no candidate.
  A reason is given only for two figures a rule here sets against each other, or from
  `figure_compositions` entries for both: "they count different things" is a reason no read gave.
  Cost and value are a gap the reads do explain: the holding read gives the fund admin books'
  figures, and an Investments list figure whose key in `sources` says `cap_table_records` is the
  cap table's. Both are right. Never say one read is wrong, never call the difference a
  discrepancy or a data problem, and never take back a figure already given: say where each
  comes from.
- **Call each read with the params `related_reads` gives, nothing else.** Pass `frequency`
  (MONTH, QUARTER, SEMI_ANNUAL or ANNUAL) only when the user asks for a cadence, and
  `include_forecast: true` on a statement only when they ask for forecasts.
- **No `ownership_by_share_class`, `convertibles`, `top_shareholders` or `financing_history` in `related_reads`** →
  the holding is not a corporation with a cap table on Carta, so its page has none of those
  sections. Say so. A read with `shows_financing_history: false` is not this case: its rule is below. Never call a cap table command with ids of your own.
- **A `key_metrics.metrics[]` entry with `not_shown`** (`cash_increased` on Burn Rate,
  `not_applicable` on Runway) has no `value`: Carta's card shows no figure for it. Say in one plain
  sentence what Carta shows instead (no burn rate because cash grew over the period; runway not
  applicable), state no number for that metric, and work none out from other figures such as cash
  or net income.
- **KPIs and statements:** give each figure with its period, and money with the currency the
  read names; with none, say the amounts are in the company's reporting currency and give no
  symbol. A percentage or `change` comes as a fraction (0.15 is 15%). No periods, or an empty
  list → the company has reported none: say so.
- **A statement cell is its own line's figure for its own period.** A line's `values` has a
  key for each period the line has a figure for. A period with no key there is a blank cell,
  `—`, on any line, one whose other figures are all 0 included: write a 0 only where the read
  gives 0. A line's own `partial_periods` names the periods its figure covers only part of:
  put `*` after the figure in those cells of that line, and say once under the table that a
  starred figure covers only part of its period. A line that does not name the period gets no
  `*` there, whatever the line above it, the lines under it or the rest of the table name.
- **Top holders:** `shareholders` comes ranked as the page ranks it, by fully diluted shares,
  ten at most; `is_viewing_firm` marks the firm's own row, and `total` is those rows' total.
  Give the rows as they come: never rank, pick or add rows yourself, and never give a row as
  the firm's ownership, except as the rule for an ownership figure of 0 or above 1 says. Outside
  the table, and except as that rule says, the firm's row gives its rank and no percentage: the
  row counts the whole firm, while the firm's ownership covers the funds this person can view. No row with `is_viewing_firm` → the firm is not among the top ten
  holders: say so, and never estimate or work out its rank. `shares_stakeholder_detail` false, or a refusal → the company doesn't
  share its cap table by stakeholder with this firm: say so and offer ownership by share class.
- **When the holding read carries `shows_financing_history: false`, Carta shows this firm no Financing history for the company**, and `related_reads` names no `financing_history`. Say so in one sentence. Give no round, cash raised per round, last round or post-money valuation, open no `portfolio_holding:view:financing_history`, and call neither `cap_table:get:funding_rounds` nor `cap_table:list:financings` for it. Never give a reason for it that the read does not carry. The two rules below do not apply, and every other answer leaves the Financing history out: the Total cash raised answer has no Financing history table and no line about it, no figure's explanation names what Financing history counts, and the Amount raised is never compared with a Financing history total.
- **When the holding read carries `financing_history_view: funding_rounds`, every financing figure
  comes from `cap_table:get:funding_rounds`, never from `cap_table:list:financings`.** Carta shows
  this viewer the company's funding rounds, and the share-class list prices a round's post-money
  differently, so never mix rows or figures from the two reads. The next bullet is about the
  share-class list: it does not apply.
  - One row per `funding_rounds` entry, latest `closing_date` first, under the columns of
    `related_reads.financing_history.shown_as` and its row rule, filled from `name`,
    `closing_date`, `cash_raised_by_currency` (each currency on its own, never added together),
    `fully_diluted` and `post_money_value`. The table has no total row and no price column unless
    the user asks for prices.
  - **A round's price** (price per share, issue price, "what did they pay per share") is the
    round's `price_per_share`. Null, or no such field on the round → say Carta shows no price for
    that round, and show `—`. Never give a round's `original_issue_price`, a breakdown row's
    `original_issue_price`, `price_source` or `overrides` as its price, never offer one of them in
    its place, and never work a price out (post-money divided by fully diluted, cash divided by
    shares).
  - **Total cash raised** calls `cap_table:compute:amount_raised` with the extra param
    `financing_history_view: "funding_rounds"`. Never add the rounds' `cash_raised_by_currency`
    into a total, and never call a figure "cash raised in financing rounds": Carta's funding
    rounds show no total, and rounds can share securities. Asked for the Financing history total
    → say Carta's funding rounds have no total, give each round's cash, and offer the company's
    amount raised. When the rule below says the command is not available, answer as the "Total
    cash raised, otherwise" rule says and leave out its line about the Financing history total.
    Otherwise the "when `cap_table:compute:amount_raised` is available" rule below applies, with
    that param and without its Financing history table.
  - A round whose `post_money_value` is null has no post-money valuation on Carta: show `—` for
    it and say Carta shows no post-money for that round. Never work one out, from an issue price
    and a share count for example, and never take one from another read.
  - The last post-money valuation is the `post_money_value` of the round with the latest
    `closing_date` among those that have one, given with that round's name and date. No round has
    one → say no round has a post-money valuation.
  - Open no `portfolio_holding:view:financing_history`: it draws the share-class list, which is
    not what Carta shows this viewer. Give the rounds as a table in the reply, with the holding's
    page link as above.
  - An empty `funding_rounds` → say Carta lists no funding rounds for the company. A refused read
    → say Carta did not return the funding rounds. Never fall back to the other read to fill
    the answer.
- **Financing history, for a holding without `financing_history_view: funding_rounds`:** `results` come latest closing date first, one per share class or
  convertible block; `has_next` true means they hold the latest rounds only: say so when you
  list them. The cash raised is `summary.total_cash_raised`, one amount per
  currency, never added together. It counts these rows only, as the Financing history section's
  total does: shares issued outside a financing round, such as founders' common stock, are not
  in it. The Ownership section's Amount raised also counts those shares, so it can be the larger
  figure. Whenever you give the total, call it the cash raised in financing rounds, and when the
  user sets it against the Ownership section's Amount raised or a share class's amount raised,
  say the Financing history total leaves out shares issued outside a round. A question about the
  company's total cash raised is answered by the next rule, not by this total. The last post-money valuation is the `post_money` of the
  latest row that has both a `post_money` and a `closing_date`, the first one in the read's order
  when several close that day; give it with that row's name and date, in the same sentence. No such row → say no round has a post-money valuation.
- **Total cash raised, when `cap_table:compute:amount_raised` is available** (for a funding-rounds holding, with the changes its rule names): call it to find
  out, once, with the `corporation_id` in `related_reads.ownership_by_share_class.params` (and
  `financing_history_view: "funding_rounds"` for a funding-rounds holding), and
  read nothing else for the total. Never look the command up first: its own answer says whether
  it is on. An answer that it is not enabled, or `Unknown tool`, means it is not available here:
  say nothing of the command, and answer as the next rule says. The updating rule
  applies to `cap_table_updating`. Lead with `total`, the Ownership section's Amount raised: one
  bold figure per currency, as compact money in the lead sentence. When `note` is present, say it
  and never call the figures company totals. The answer has two tables, each under its own
  heading, because they group the same money in two ways: never one table holding rows of both,
  and never a sentence or row that adds the two tables together.

  **Amount raised**, the Ownership section's figure, as its parts:

  | Raised through | Amount raised |
  |:---|---:|
  | Share classes (the table's total) | {share_classes_total} |
  | Convertibles | {convertibles_total} |
  | **Amount raised** | **{total}** |

  Rows, each figure as the command returned it, one row per currency: "Share classes (the
  table's total)" with `share_classes_total`; "Convertibles" with `convertibles_total` when it has
  an amount; and the bold Amount raised row with `total`. The table holds only the parts of
  `total` and `total` itself, so it reads as a sum: under it, say Amount raised counts the share
  classes and, when the Convertibles row is there, the convertibles. Never add the parts up
  yourself, never give a difference, and never combine currencies.

  **Financing history**, the same money as the Financing history section counts it:

  | Financing history | Cash raised |
  |:---|---:|
  | **Financing history ({what it counts})** | **{financing_rounds_total}** |
  | {an outside_rounds name} (left out) | {its cash_raised} |

  The first row, bold, is `financing_rounds_total`, one row per currency as the command returned
  it, labelled with what it counts: "preferred
  rounds", or "preferred rounds and convertibles" when `convertibles_in_financing_history` is
  true. Then one row per `outside_rounds` entry, with its name, "(left out)" and its
  `cash_raised`, one row per currency. Under the table, one line says what it shows: Financing history counts
  preferred rounds (and convertibles, when `convertibles_in_financing_history` is true), so it
  leaves out the rows below it, which the Amount raised table above already counts in its share
  classes. With no `outside_rounds`, the table is its bold row alone, and the line says only
  what Financing history counts. Never add this table's rows up, never give a total row
  for it, never say it equals the Amount raised, and never combine currencies. When the answer names `financing_history` in
  `unavailable`, Carta refused the Financing history read for that cap table (it does for a
  firm's reference cap table): leave out the Financing history table, never call the missing figures zero, and never say the
  company has no financing history.
- **Total cash raised, otherwise** is the share class read's `summary.total_cash_raised`: the Ownership
  section's Amount raised tile, which counts every share class (common stock issued outside a
  round included), the warrants and the convertibles. Read it without being asked for the parts.
  While the share class read's answer has a non-null
  `next`, call it again with the same params and `after` set to `next`. Lead with the total, then
  show what makes it up:

  | Raised through | Amount raised |
  |:---|---:|
  | {a share class or warrant block, as the read names it} | {its cash_raised} |
  | Convertibles (SAFEs and notes) | {the note_block rows' cash_raised, per currency} |
  | **Total** | **{summary.total_cash_raised}** |

  Each row's `cash_raised` and the read's `summary.total_cash_raised` are lists of
  `{amount, currency}`: show each entry in its own currency, put several entries in one cell
  separated by `; `, never add amounts in different currencies, and show an empty Total list as
  `—`. One row per share class and per warrant block (rows with `kind` `share_class` or
  `warrant_block`) with an amount above 0, named as the read names it, then one Convertibles row
  with the `cash_raised` of the `note_block` rows added per currency, when it is above 0. The
  Total row is the share class read's `summary.total_cash_raised`, never a sum of the rows. When
  the rows do not reach the total, still give the
  read's total, and say the Ownership section lists the rest; never work out the gap. When the
  financing rounds' total is in the same answer or was given earlier in the chat, each total
  keeps its own section's name, and one line says what the Financing history total counts: the
  financing rounds only, and name the share classes here that have no financing round. Never
  say how far apart the two totals are, in money or in words.

## 6b. Beyond this holding's page

### Cost, value or ownership for every investment

When the user asks for cost, value or the firm's ownership across the firm's investments ("cost,
value and ownership for all investments", "our ownership in every company", "outstanding ownership
across the portfolio"), call `portfolio_holding:list:investments` with `{"owner_id": <owner_id>}`,
and again with `"page"` added while the answer's `page` is below its `pages` (a ranking, as the
rule below says, is one read). It is the firm's
Investments page as a read, checked by the firm's id: no warehouse and no `set_context`.

- **The table is the page's.** Write it as the answer's `shown_as` says: its columns in that
  order, one row per investment in the read's order, each figure in its column's format, except
  the ownership of a company whose cap table is updating, as the blank rule below says. A figure
  a row leaves out shows as `—`. Never fill one in from another read, and never read each holding
  in turn for it; the one holding read this table makes is the blank rule's, for a company whose
  cap table was updating.
- **A ranking is Carta's order, never yours.** Asked for the largest, smallest, top or bottom
  investments by cost, value, gain/loss, multiple or ownership ("our largest positions", "biggest
  write-downs", "top five by value"), call the read with `"sort_by"` set to that figure (`cost`,
  `value`, `gain_loss`, `gross_return_multiple`, `fully_diluted_ownership` or
  `outstanding_ownership`), `"page_size"` set to how many the user asked for (5 when they gave no
  number) and, for the smallest or the biggest losses, `"sort_direction": "ascending"`. Read that
  one page only, never another page, and give only its rows, in the order they come; say what the order covers
  from the answer's `order`: "of the {ranked} investments Carta ranks by {figure} ({total} in all)". A row whose `missing` names the ranked figure
  `zero_amount` is ranked as zero and counted in `ranked`: give it in its place, with the figure
  as zero in Carta. `order.currencies` with more
  than one currency → say Carta ordered by amount whatever the currency, and never call a row
  larger than one in another currency. Never rank, order or pick a largest or smallest row
  yourself, from one page or from all of them: an answer whose `order.by` is null, or with no
  `order`, is ranked by no figure. The read refusing `sort_by` → say Carta's list gives no ranking
  here, and that the Investments page's columns sort; give no ranking of your own. When the
  answer has `how_to_reply`, follow it.
- **Money stays in its own currency.** Each amount comes keyed by its currency: the key is the
  currency's ISO code or its symbol as Carta stores it (`USD` and `$` are the same currency). Write
  each amount with its currency, and give no total, since the read carries none.
- **A figure a row leaves out is never worked out.** A row with a cost and a value and no
  `gain_loss` or `gross_return_multiple`, and no `zero_amount` for it in `missing`, has none in Carta: say "Carta shows no gain/loss for
  **{Company}**" or "Carta shows no multiple for **{Company}**", which is also what `missing` says
  with `carta_shows_none`. Never divide, subtract or compare a row's cost and value to give a
  multiple, a gain, a loss, "1.00x", "flat", "at cost" or "no gain or loss", and give no reason
  Carta shows none, since the read carries none. A figure `missing` names `zero_amount` is zero in
  Carta: say so, and never give another figure of that row as worked out from it (no "written
  off", no "lost all of its value", no percentage).
- **A row's `sources` says where each money figure comes from.** It has a key for each of
  `cost`, `value` and `gain_loss` the row gives and Carta names a source for: word each figure by
  its own key, since one row's cost and value can differ in source, and give no source for a
  figure with no key (the multiple never has one). `fund_admin_books` → the firm's fund admin
  books, the figures that holding's page gives. `cap_table_records` → the company's cap table:
  a cost is what the funds paid for their securities there, and a value is what a sale returned,
  a value the firm entered, or cost, never a fair value. A sentence that names several
  rows under one source says "their figures" and lists no figure by name, since a row in the
  group can lack one: a row with a cost and no value has no value to give a source for.
  *"**Globex**, **Initech** and {n} more take their figures from the company's cap table; the
  rest come from your fund admin books."* A source is said, and that is all: the
  reply adds no advice on how to read, trust or use a figure. When the figures do not all share one
  source, say so once under the table, naming up to five companies with a figure from the cap
  table, and which figure when a row mixes the two, then counting the rest. A company whose
  holding read in this chat had `cost_value_gap`, and whose row of exactly that name here has a
  cost or value, gets one line of its own there: its page shows no cost or value for the read's
  `cost_value_gap` reason, worded as the `cost_value_gap` rule above words it, and the row's figures come from what its `sources` names,
  the company's cap table. A read without `sources` follows the rules as written.
- **A count in a note is the answer's `row_counts`.** It counts the investments `total` counts
  and is the same on every page, so it stands for the whole table. A sentence that says how many
  investments something is true of gives the number `row_counts` has for exactly that: never a
  number counted from the rows, and never one worked out from another. Each count is for one figure and one reason: never add two
  counts into a total, and never give two figures' counts as one ("{n} have zero cost and value"
  is wrong when `row_counts` gives {n} for cost and {n} for value: say each), except the two
  ownership figures under one reason with the same count, as the blank rule's sentences do. `row_counts.sources` has,
  for each of `cost`, `value` and `gain_loss`, how many rows take that figure from each source.
  With it, the note on rows that differ in source is one clause for each money figure in the
  table, with that figure's own counts, and a source the figure has no count for is left out:
  *"Cost comes from your fund admin books for {n} investments and from the company's cap table
  for {n}; value, for {n} and {n}; gain/loss, for {n} and {n}."* `row_counts.missing` has, for
  each figure a row's `missing` can name (cost and value with `zero_amount` included), how many
  rows leave it out for each reason, and the blank rule's sentences give those counts for the ownership figures: *"The firm's
  holdings in {n} investments are canceled, so Carta shows no ownership for them."* When a reason's count differs between the two ownership
  figures, the sentence names each figure with its own count. Companies named beside a count are
  examples, "such as" up to five of them, with no "and {n} more" after them. What `row_counts`
  has no number for, a blank with no reason among them, gets no number: the sentence names up to
  five companies and then says "and others". An answer without `row_counts` follows the rules as
  written.
- **Rows whose names are the same or alike are rows like any other.** Each goes in the table
  as the read gives it, and none is added to another. The read never says how two rows relate,
  so no sentence of the reply is about them: not that a name repeats, and not what the rows
  have in common.
- **A follow-up that picks rows out of the list is the same table, shorter.** Asked which
  investments have no cost, or no ownership, or a figure above or below an amount, answer with
  the rows of the read that fit, in the read's order, under the same `shown_as` columns, one
  figure to a cell: the two ownership figures keep their two columns. Why a figure is blank
  goes under the table, as the rule below says, never in a cell.
- **Say why a figure is blank, under the table, in the page's words.** A row's `missing` names the
  figures the row leaves out, each with its reason: the ownership figures with `no_cap_table` or
  `holdings_canceled` (the sentences below), and `gain_loss` or `gross_return_multiple` with
  `carta_shows_none` (the rule above: Carta shows none, with no reason and no offer to open the
  page), and `cost`, `value` or `gain_loss` with `zero_amount` (Carta stores an amount of zero
  there and its page shows an empty cell: say Carta stores zero and shows no figure there, with no
  offer to open the page). `no_cap_table` → Carta has no cap table for these entries, so it shows no ownership for
  them; `holdings_canceled` → the firm's holdings there are canceled, so Carta shows no ownership
  for it. The reason
  explains the ownership and stops there, for one row or for a group of them: *"The firm's
  holdings in {up to five companies, then how many more} are canceled, so Carta shows no
  ownership for them."* A blank cost or value with no entry in `missing` is a blank with no reason in the read.
  It gets a sentence of its own, never a place in a reason's sentence. Name up to five such
  companies per reason, then count the rest. A
  company whose latest holding read in this chat said `cap_table_updating: true` → both its
  ownership cells show `—`, whatever the row carries: say under the table that Carta is updating
  that company's cap table and they can ask again in a moment. When they ask for the table
  again, read that company's holding again first, so its ownership is back in the table once
  that read has figures. The
  answer's `not_shown` → say once that Carta doesn't show that figure for this firm, and leave its
  column out. For a blank with no reason in the read, other than a `gain_loss` or
  `gross_return_multiple` with `carta_shows_none` and a figure with `zero_amount`, say Carta shows no figure there and offer to
  open that company's page, whose read says why.
- **The command answers that it is not enabled** → the Investments list is not on for this person.
  Say nothing of it, and answer as a data warehouse question, as the rest of this step says. Step
  1's `Unknown tool` rule is not for this command.

### Anything else

The holding reads answer what this company's page shows, and the read above answers cost, value
and ownership for every investment. A ranking of the firm's investments by cost, value, gain/loss,
multiple or ownership is that read with `sort_by`. Anything else, for example any other question
across several companies, a comparison or ranking, a firm-wide or fund-level trend, or a metric or
period the page doesn't show, is a data warehouse question.

1. Call `list_contexts` once with `firm_id="<owner_id>"`, and take the row of
   `structured_content.firms` whose `carta_id` is `owner_id`. Never take a row by its name or its
   place in the list: for Carta staff this call is a search across every firm.
2. **No such row** → say this question needs Carta's data warehouse, which isn't available for
   this firm here, and offer what the holding reads can answer. Stop. Never guess or estimate an
   answer.
3. **That row** → if its `firm_id` (a UUID, not `owner_id`) isn't `active_firm_id`, call
   `set_context` with that `firm_id`. `set_context` switches the user's active Carta firm in
   every chat they have open: say in the answer that the active firm is now this one. Then call
   `dwh:execute:question` with the user's question in plain words.
4. Say the figures come from the data warehouse: they can lag the page and won't always match
   it. Never add a warehouse figure to one from the holding reads, and never give a warehouse
   figure as what the page shows.

## 7. Not here

- **Data collection goes to its own skill, without asking.** When the user asks to request,
  collect or chase data from the holding or the firm's companies, to review a company's response
  to a request, or what has been asked of them ("request data from BetaHex", "who hasn't sent their financials?", "have we sent Meetly a
  request recently?"), invoke the `Skill` tool. Pick the skill by the session's skill list, not by
  which plugin this skill is in: when `data-collection-companion-dev:carta-data-collection-dev` is
  listed, invoke it, every time. It takes data collection in place of
  `carta-investors:carta-data-collection`, which is only for a session without it. As `args`, pass
  one line:
  - **To `carta-data-collection-dev`:** the firm, its `organization_pk` (this skill's `owner_id`),
    the `environment` of the Carta server the firm was read from, the company when the request is
    about one, and the user's words, e.g. `Krakatoa Ventures (organization_pk 1, environment
    test): request data from BetaHex — "I would like to request data from BetaHex"`. It picks its
    server by that `environment`; an `organization_pk` names a different firm on another
    environment, so never leave the environment out.
  - **To `carta-data-collection`:** the firm's name, the company and the user's words only, e.g.
    `Krakatoa Ventures: request data from BetaHex — "I would like to request data from BetaHex"`.
    Never give it the `organization_pk`: it doesn't pick a server by environment, so it resolves
    the firm by name itself.

  Do not ask which skill to use, and do not name the skill to the user. Say data collection isn't
  available here only when neither skill is in this session.
- **A document or figures for the holding go to their skill, without asking.** When the user
  drops, attaches or names a file, or pastes figures, to get them into Carta ("here are Meetly's
  Q3 numbers", "upload this board deck", "extract the financials from this file"), invoke
  `carta-investors:carta-portco-financials-and-kpis` with `upload <path>` (comma-separated for
  several files, no arguments for a paste). Do not ask which skill to use, and do not name the
  skill to the user.
- **Financials waiting for review go to the same skill, without asking.** When the user asks to
  review, open, publish or dismiss financials Carta has already extracted for the holding ("review
  Meetly's financials", "Meetly has financials ready to review", "publish Meetly's Q3
  extraction"), or pastes a session reference shaped
  `organizations/<org_pk>/extraction-sessions/<id>`, invoke
  `carta-investors:carta-portco-financials-and-kpis`. As `args`, pass `review <reference> environment=<environment>`
  when there is a reference. Without one, pass `review org-id=<owner_id> environment=<environment>`,
  the `environment` of the Carta server the firm was read from, with the company and the user's
  words, e.g. `review org-id=1 environment=sandbox Meetly — "review Meetly's financials"`: that skill lists
  the firm's sessions ready to review and asks which to open. A file the company submitted to its
  data collection request ("extract the KPI workbook Meetly submitted") goes there the same way,
  with `review org-id=<owner_id> environment=<environment>`, the company and the user's words: Carta can open an
  extraction session for a submission's files. Do not ask which skill to use, and do not name
  the skill to the user.
- **Writes of any kind.** Say a request to change data is outside this skill.
