# Show a pending stakeholder changes queue beside the chat

What the HR-system queue skill and the profile-changes queue skill both do with the read's own
`next_step`. One home for the branch, because one panel holds both queues: a change to how it is
rendered has to reach both skills at once.

A skill reading this brings one thing of its own, named in the skill: the link text it posts for
the page.

## Follow `next_step` as written

It is the server's own instruction for what shows the queue beside the chat, kept current there
and not here. Follow it in the same turn, without waiting to be asked. Don't invent navigation of
your own, and don't show the queue twice because both `next_step` and the gate mention it.

Which surface it names depends on the company, so read it rather than assuming:

- **A panel.** The step names a view and tells you to render it. Render it and nothing else: no
  browser, no page, no link. The panel keeps itself up to date and holds both queues, so render
  it once for the company — a second read of either queue does not need a second panel — and
  don't repeat its rows in the chat.
- **A page.** The step comes with `companion_url` (the same address as
  `_links.companion.web_url`). The procedure is one file, shared with every cap-table skill that
  opens a page: read `${CLAUDE_PLUGIN_ROOT}/references/open-the-companion-page.md` — the plugin's
  own `references/`, not a skill's — and follow it with `companion_url` as the address. Read it
  by that path; do not search for it.
- **Neither.** Answer from the rows in the chat. Open nothing and post no link; naming a Carta
  screen in words, where the skill says to, is not a surface.

## Neither surface takes the admin's answer

**Every pick and approval happens in the chat.** Both the panel and the page show the queue and
collect nothing, so never tell the admin to click, edit or approve on one.

So showing the queue is not the end of your turn. "Don't repeat its rows" means the rows, and
nothing else: the summary, the recommendations and the picks all still belong to this turn, and
each row the panel marks **Pick in chat** is one you have yet to put to the admin. Go on to your
skill's summarise gate and its picks without waiting to be asked.
