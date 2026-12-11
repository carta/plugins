# Open the companion hub in the panel

For a read whose result has `show_panel`. The Carta connector adds it only when the companion hub
opens beside the chat as an MCP App for this person in this Claude app, so its presence is the
whole decision: never call the panel for a read that has none.

1. **Load the panel tool.** `ToolSearch` with `select:mcp__<server>__view_remote_panel`, where
   `<server>` is the prefix of the Carta server that answered the read.
2. **Call it as written.** Call `show_panel.tool` on that server with `show_panel.arguments`,
   changing and adding nothing.
3. **Then answer.** Print the read's `companion_url` as a plain link (*Open Meetly's page*), say in
   one line that the page is beside the chat, and answer from the reads. The panel only shows the
   page: never take a figure, a count or a company from it.

`get:investments_page` and `list:holdings` run in one tool block and both carry `show_panel`: open
the panel once, from `get:investments_page`'s. Asking for another page or holding calls it again,
which replaces what the panel shows.

**It does not open** (step 1 finds no `view_remote_panel`, the call answers "Unknown view", that it
is not enabled for this user or that the hub isn't available for this firm, or the host answers
with text instead of showing the panel) →
follow `open-companion-page.md` with the same read's `companion_url`, as for a read with no
`show_panel`.
