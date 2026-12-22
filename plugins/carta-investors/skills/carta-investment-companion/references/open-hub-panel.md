# Open the companion hub in the panel

Use the plugin's `references/open-remote-panel.md` from the skill's hub panel step.
Never call the panel for a read that has no `show_panel`.

When `get:investments_page` and `list:holdings` both carry an offer in one tool block,
open the panel once, from `get:investments_page`'s offer.

**Once the hub is open in this chat**, a later read's offer moves it instead of opening it again.
After a `view_remote_panel` call in this conversation showed the companion hub, first say in one
short line that you are moving the hub beside the chat to the page, then load
`select:mcp__<server>__companion_hub__mutate__navigate` with ToolSearch, on the server whose
`view_remote_panel` showed the hub, and call that tool with the offer's
`show_panel.arguments.params` in place of the panel steps: the open hub moves to that page within
a few seconds, so no second panel tab opens. It moves only the user's own panel and changes
nothing in Carta. Only when ToolSearch finds no such tool, call `call_tool` on the same server with
`{"name": "companion_hub__mutate__navigate", "arguments": <the same params>}` instead. Then answer
from the reads and print no link to the page: the hub shows it, and a link would send the user out
to a browser beside the app. When the move answers that the command is unknown or refused, or the
user says the hub is closed, open the panel from the offer as above.

If this turn's `view_remote_panel` opens the panel, say in one line that the page is beside the
chat and answer from the reads. Print no link to the page: the panel already shows it, and a link would take the user out to a
browser. Never take a figure, count or company from the panel.

A `view_remote_panel` call that returns the view with no error is success, even though you cannot
see the panel yourself: never also open the browser pane for that page. Once the hub is open in
this chat, a later page the hub moves to is not opened or navigated in the browser pane either:
moving the hub is the whole action.

If the panel does not open and the hub has not opened in this chat, follow
`open-companion-page.md` with the same read's `companion_url`. Once the hub has opened in this
chat, print that `companion_url` alone, as a link, and never open the browser pane.
