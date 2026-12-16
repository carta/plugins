# Open the companion hub in the panel

Use the plugin's `references/open-remote-panel.md` from the skill's hub panel step.
Never call the panel for a read that has no `show_panel`.

When `get:investments_page` and `list:holdings` both carry an offer in one tool block,
open the panel once, from `get:investments_page`'s offer. Another page or holding
replaces what the panel shows.

If the panel opens, say in one line that the page is beside the chat and answer from the reads.
Print no link to the page: the panel already shows it, and a link would take the user out to a
browser. Never take a figure, count or company from the panel.

If the panel does not open, follow `open-companion-page.md` with the same read's `companion_url`.
