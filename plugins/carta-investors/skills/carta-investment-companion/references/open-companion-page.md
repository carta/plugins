# Open a companion page reliably

Adapted from the plugin's own `references/gate-in-app-browser.md` and `carta-cap-table`'s
`references/open-the-companion-page.md`, except that this file reads the page back before
`show_pane` and has no Claude in Chrome fallback. Change them together.

For this skill's reads that return a `companion_url`. Claude opens a page in its browser pane far
more often when told to, step by step, than when it is left to decide.

**The read's `companion_url` decides whether there is a page.**

- **A URL** → open it as below, without asking first.
- **`null`, or no field** → there is no page to link here. Say so in one line, without naming a
  cause, and answer in chat. Never build or guess a URL in its place.

**Always print the link** on this path, as a plain anchor (*Open Meetly's page*), whether or not
the pane opens, so the user can open it themselves. A page the hub panel opened or
moved to in this turn (`open-hub-panel.md`) gets no link.

**Once the hub panel has opened in this chat** (`open-hub-panel.md`), skip the steps below: print
the link alone and never open the browser pane.

1. **Load the browser tools** in the skill's first tool block: `ToolSearch` with the `select:`
   list the skill gives. Claude Desktop names them `mcp__Claude_Browser__…` in the Code tab and
   `mcp__remote-devices__Claude_Browser__…` in a regular chat or Cowork: use whichever prefix
   answered. If `enable__mcp__remote-devices__Claude_Browser` is the only one found, call it once
   and search again.
2. **Open it in Claude's in-app browser.** `preview_start` with `companion_url`. With no
   `preview_start`, call `tabs_context` and `navigate` that tab's `tabId` to `companion_url`.
3. **Read it back, at most twice.** `get_page_text` under the plain prefix; under
   `remote-devices`, `javascript_tool` returning `document.body.innerText`. A page that opened
   proves nothing: only its text does.
4. **Then `show_pane`** with `pane: "preview"`, so the pane is visible and not collapsed.

Follow these steps, not the read's `next_step`: that one shows the pane before the page is read
back.

| The page text shows | Do |
|---|---|
| What the skill says the page holds | `show_pane`, then answer |
| A sign-in screen | `show_pane`, ask the user to sign in, read again |
| "isn't available" | Say the page isn't on for this firm |
| "You don't have access" | Say this person can't open it here |
| An error, or still loading on the second read | Say you couldn't show the page; answer in chat |

**No `preview_start` or `navigate` under either prefix, even after the `enable__` step** → this
session has no browser pane (Evergreen, the CLI, a web chat). Say so, give the link, and answer
in chat.

Never reload the page: it updates by itself.
