# Open the Fund Modeling page beside the chat

How the skill puts the firm's Fund Modeling page into Claude's own browser pane, or a Claude in
Chrome tab when the pane isn't available, and how a reply leads back to it. It follows
`carta-cap-table`'s `references/open-the-companion-page.md`, which other Carta companions use;
change the two together. The Claude in Chrome tool names, this order, and the new-tab first open
and its one attempt in Chrome follow `carta-investors`'s `references/gate-in-app-browser.md`;
change them with it.

Every scenario read and write (`fa__list__fund_modeling_scenario`,
`fa__get__fund_modeling_scenario_results`, `fa__create__fund_modeling_scenario`,
`fa__mutate__fund_modeling_scenario` and `fa__mutate__publish_fund_modeling_scenario`) returns
`companion_url`. The reply about one scenario links the page with `?scenario=<scenario_uuid>`, so the
page opens on that scenario; the list's `companion_url` and `home_url` open the firm with no scenario
selected, and each listed scenario's `page_url` opens it. The create, edit and share writes lead with a
top-level `next_step` that says to open `companion_url`; a read carries the link and no `next_step`.
The welcome and starters cards are the cases with no scenario to link: open the list reply's
`home_url`, the firm's page.
A write led by `show_card` makes that card call first (`SKILL.md`, "Cards, never hand-built tables"),
then this file opens the page. This file is how. Never build the address yourself: `companion_url` and
`page_url` are the only ones, and each is opened exactly as given. When it is null, there is no link
to give: say nothing about a page except what `SKILL.md` section 8 says.

## When

Open the page once per conversation, in the same turn and without being asked: at the first write
reply that carries a `next_step`, the first time the welcome or starters card is about to be shown (open
`home_url`, before the card), or the first time `SKILL.md` section 8 sends the user to the page,
whichever comes first. Don't post the link first (a markdown link in the chat opens the user's
default browser, never the pane beside the chat). A read that sends nobody to the page is not a
request to see it. The welcome and starters cards get the page first because their buttons, or the edit card the starters card opens, create or open a scenario
without a write reply reaching you, and a card's own Open buttons (Open the scenario, Open Fund
Modeling) open the user's default browser, not the pane.

A page opened on `home_url` has no scenario open. The first later reply that carries a scenario's
`companion_url` (the read on the user's next message after a card created or opened it, or a write's `next_step`)
navigates the page tab to that address, once. After that, open it again only when the user asks to
see it, on the `companion_url` of the scenario they mean (`page_url` for one from the list); never
navigate the open page unprompted, since it redraws itself after each write.

Only the browser families below open the page. Never use Playwright or any other
browser-automation tool: it opens a separate browser the user isn't looking at.

## Find the browser, once per conversation

The first time, send these two searches in one message:

```
ToolSearch(query: "+Claude_Browser preview_start navigate tabs_context tabs_create", max_results: 10)
ToolSearch(query: "select:mcp__ccd_view__show_pane,mcp__Claude_in_Chrome__tabs_context_mcp,mcp__Claude_in_Chrome__tabs_create_mcp,mcp__Claude_in_Chrome__navigate,mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__tabs_create_mcp,mcp__claude-in-chrome__navigate")
```

If `enable__mcp__remote-devices__Claude_Browser` is the only browser tool the first search
returns, call it once and run the first search again. The browser is then the first of these
with a `navigate` tool, and every later call uses that tool's prefix:

1. **Claude's browser**: a tool the first search returned (`mcp__Claude_Browser__` or
   `mcp__remote-devices__Claude_Browser__`).
2. **Claude in Chrome**: `mcp__Claude_in_Chrome__` or `mcp__claude-in-chrome__`.
3. **None**: the link is the page for the rest of the conversation. Open nothing and call no
   `mcp__ccd_view__show_pane`. Don't say you looked.

Don't search again later in the conversation.

`Claude_Preview` is a different family: its `preview_start` launches a local server from
`.claude/launch.json` and can't open a Carta address. When `Claude_Preview` is all you have,
the link is the page.

## Open it

Keep the `tabId` of the tab the page opens in: that is the **page tab**.

1. **A page tab is kept**: `navigate` it to `companion_url`.
2. **Claude's browser with `preview_start`**: call it with `companion_url`.
3. **Claude's browser otherwise**: call `tabs_context` once, take the tab already on a Fund Modeling
   page (an address containing `/fund-modeling/`), else the active tab, else `tabs_create`, and `navigate` it.
4. **Claude in Chrome**: `tabs_context_mcp`, then `tabs_create_mcp`, then `navigate` that new
   tab. Never navigate a Chrome tab you didn't open.

In the same step, call `mcp__ccd_view__show_pane` with `{"pane": "preview"}` when you have it,
so the page doesn't load into a collapsed pane.

**One retry, in Claude's browser only.** When `navigate` or `preview_start` fails with any error
but the policy ones below, before any other call, call `tabs_context` once and `navigate` the
tab from step 3 to the same address once. If that fails too, or the one Chrome attempt fails, the browser is None for
the rest of the conversation. Never make a third attempt or try another tool. Don't mention the
failure unless the user asks why the page didn't open.

- **A `login.` address**: ask the user to sign in to Carta there once, and never type a
  credential for them. Carta staff sign-in (Okta) isn't allowed in Claude's browser: tell a
  staff tester to sign in with a non-staff Carta account.
- **"blocked by your organization's policy" or "site policy check is unavailable"**: don't
  retry and don't call `tabs_context`. The browser is None for the rest of the conversation.

Never reload the page or read it back: it redraws itself after each change.

## The way back to it

Answer in chat as well; the page is there to look at, not instead of an answer. Then:

- **Claude's browser**: post no page link, in any reply. End the reply that opened the page with
  one line: "The Fund Modeling page is open beside the chat. Cmd+Shift+B (Ctrl+Shift+B on Windows)
  shows the pane if it is hidden."
- **Claude in Chrome**: say once that the page is open in a Chrome tab. End the reply that
  opened it, and every reply that wrote something or sends the user to the page, with
  `[Open the Fund Modeling page](<companion_url>)`.
- **None**: end every reply that wrote something, and every reply that sends the user to the page
  or answers a request to see it, with `[Open the Fund Modeling page](<companion_url>)`.

The reply that shows the welcome or starters card ends on the card call, so in each case above that ending
line goes in the text before the call.

The link is always that markdown link, never a bare URL or a code block, and it is the reply's
only page link.
