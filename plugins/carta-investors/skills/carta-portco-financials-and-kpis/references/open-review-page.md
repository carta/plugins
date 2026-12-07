# Open the review page in Claude's browser pane

`references/review.md` Gate 1 sends you here when the session read returned a
`companion_url`. That URL is Carta's review page for this one session: the same review the
firm sees in Carta, with the extracted statements, the KPIs, the source documents and a
**Publish** button. The reviewer edits and publishes there. Claude opens a page in its
browser pane far more reliably when it follows these steps than when it is left to decide.

The read's `next_step` also asks you to open the page. Do that with the steps below, in
this order: they read the page back before showing the pane.

**Always print the link**, as `references/review.md` § Links says, whether or not the pane
opens, so the reviewer can open it themselves.

1. **Load the browser tools** with one `ToolSearch`:

   ```
   ToolSearch(query: "select:mcp__Claude_Browser__preview_start,mcp__Claude_Browser__tabs_context,mcp__Claude_Browser__navigate,mcp__Claude_Browser__get_page_text,mcp__Claude_Browser__javascript_tool,mcp__remote-devices__Claude_Browser__preview_start,mcp__remote-devices__Claude_Browser__tabs_context,mcp__remote-devices__Claude_Browser__navigate,mcp__remote-devices__Claude_Browser__get_page_text,mcp__remote-devices__Claude_Browser__javascript_tool,enable__mcp__remote-devices__Claude_Browser,mcp__ccd_view__show_pane")
   ```

   Claude Desktop names them `mcp__Claude_Browser__…` in the Code tab and
   `mcp__remote-devices__Claude_Browser__…` in a regular chat or Cowork. Use whichever prefix
   answered, for every call below. If `enable__mcp__remote-devices__Claude_Browser` is the
   only one found, call it once and run the `ToolSearch` again.
2. **Open the page.** `preview_start` with `companion_url`. With no `preview_start`, call
   `tabs_context` and `navigate` that tab's `tabId` to `companion_url`.
3. **Read it back, at most twice.** `get_page_text` under the plain prefix; under
   `remote-devices`, `javascript_tool` returning `document.body.innerText`. A page that
   opened proves nothing: only its text does.
4. **Then `mcp__ccd_view__show_pane`** with `pane: "preview"`, so the pane is visible and not
   collapsed. Skip it when the tool is not there.

Read the page text against this table and say one line:

| The page text shows | Say |
|---|---|
| The company's name and its statements | Nothing about the page itself: Gate 1's line follows |
| A sign-in screen | Ask the reviewer to sign in to Carta in the pane, then read the page once more. If it still asks: "Sign in to Carta in the pane. Review and publish it from the link; I'll confirm here once it's published. Write to me any time to stop waiting." |
| "isn't available" or "not found" | The review page isn't available for this firm here. Give `review_url` as a link when the read set it |
| "You don't have access" | You don't have access to this company's review in Carta |
| An error, or still loading on the second read | "I couldn't show the page here. Review and publish it from the link; I'll confirm here once it's published. Write to me any time to stop waiting." |

**No `preview_start` or `navigate` under either prefix, even after the `enable__` step** →
this session has no browser pane (the terminal, a web chat). Say: "The review page can't
open beside the chat here. Review and publish it from the link, then tell me when you're
done."

Only these tools open the page. Never use Playwright, Claude in Chrome or any other browser
server: it opens a browser the reviewer isn't looking at. Never sign in for the reviewer.

**Never reload the page**, and never open it again on a later turn: the reviewer may have
unpublished edits in it. The one exception is `references/review.md`'s wrong-company move,
which opens the page once more after the session moved. Never open another session's page
over this one until a session read shows this session `review_saved` or `dismissed`
(`references/review.md`, the publish wait and Gate 2).
