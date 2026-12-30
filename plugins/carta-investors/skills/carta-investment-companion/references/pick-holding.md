# Resolve the company to a holding

For this skill, when it opens one holding. Needs `owner_id` from
`${CLAUDE_PLUGIN_ROOT}/skills/carta-investment-companion/references/pick-firm.md` (this skill's own
`references/`, not the plugin's; do not search for it).

- **Handed over by another companion skill** (as `pick-firm.md` defines it): take `name` and
  `entity_link_id` as given and skip the search. With a `name` and no `entity_link_id`, search for it
  as "A company was named" says; with neither, the request is about the whole firm unless the user's
  message names a company.
- **Handed over after a publish** (as `pick-firm.md` defines it): call
  `portfolio_holding:list:holdings` with `{"owner_id": <owner_id>, "search": "<name as given>"}`,
  the `owner_id` from the hand-over and no other. Exactly one row → take it. Two or more, none,
  or a refusal → stop without saying anything and without asking: the caller already told the
  user what happened.
- **A link, pasted, or open in the pane when the user named no company** (as `pick-firm.md`
  defines it): the UUID that is the last segment of a `/portfolio/holding-companion/<entity_link_id>`,
  `/portfolio/issuer-entity-link/<entity_link_id>` or `/companion/investments/<entity_link_id>`
  path, ignoring a trailing slash, a query string or a fragment, is the `entity_link_id`. Call
  `portfolio_holding:list:holdings` with `{"owner_id": <owner_id>, "entity_link_id":
  "<entity_link_id>"}`. One row → take it. No row → the firm doesn't hold it, or this person
  can't see it: say so, and stop. Several rows → one entity link carries several companies:
  take the row whose `corporation_id` is the link's `corporation_id` query parameter; when the
  link has none, ask which company with `AskUserQuestion`, one option per row, labelled with its
  name.
- **A company was named:** call `portfolio_holding:list:holdings` with `{"owner_id":
  <owner_id>, "search": "<name as the user wrote it>"}`. The search can return every holding
  whose name contains the term, so a row is **named in full** only when its name is what the
  user wrote, ignoring case, punctuation and a trailing legal suffix: "Globex" names "Globex"
  and "Globex, Inc.", and not "Globex Robotics" or "Initech SPV (Globex, Inc.)".
  - One row → take it.
  - Several rows, exactly one of them named in full → take that one, without asking.
  - Several rows otherwise → the choice is among the rows named in full when there are several,
    and among all the rows when there is none. Two to four → ask with `AskUserQuestion`, one
    option per row, labelled with its name. More → list them by name in chat and wait for the
    typed pick. When `has_more` is true, say there are more and ask for a more specific name.
  - None → say the firm holds no company by that name, and stop. Never guess one.
- **Neither:** ask which company.

Keep the row's `name`, `entity_link_id` and `corporation_id`. The holding's other ids are worked
out by the server from the firm's own holdings, so never pass an `entity_type`, and pass a
`corporation_id` only as "Several companies on one entity link" in `SKILL.md` says.
