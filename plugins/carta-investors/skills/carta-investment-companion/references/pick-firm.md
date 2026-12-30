# Pick the Carta server and the firm

For this skill, whose commands take the firm's `organization_pk` as `owner_id`.

## Handed over by another companion skill

**Another companion skill handed you the holding** (the server's `environment`, the firm's
`owner_id` and name, and, when it has them, the holding's `name` and `entity_link_id`): call `get_current_user` on
every Carta server and use the one whose `environment` matches (none matches → say this session isn't
connected to that Carta environment, and stop), and that `owner_id` and firm name, in place of
the server pick and the firm pick. Every other rule in this file still applies. The read still
checks the holding against what the caller can see.

**A hand-over after a publish** (`handed over after a publish: environment <environment>,
owner_id <owner_id>, holding <name>`) takes the same server rule, except that no matching server ends
the run without a word, and carries no firm name and no `entity_link_id`: the `owner_id` is the firm. It asks the user nothing: `pick-holding.md` resolves the
name inside that `owner_id`, and any outcome other than exactly one holding ends the run
without a word. The user was just told the publish is done; a stop here adds nothing.

## A link counts the same way from chat or from the pane

A **link** below is either one the user pasted, or the page Claude's browser pane is showing now
(the current tab's URL from `tabs_context`) when it is a Carta companion page. A companion page
can link to another inside the pane, so the pane's page is where the user last was, whichever
skill opened the pane first: the firm's companion hub leads from its data collection page to its
Investments page and on to a holding. Read `tabs_context` before asking which company or firm. The firm's
Investments page names the firm and no holding. Anything the user names or pastes in this
message beats the pane: the pane's page counts as the link only when
the message names no company, no firm and no link (for example "this company" or "what's our
ownership here?").

## The Carta server

Pick the server as `${CLAUDE_PLUGIN_ROOT}/references/carta-server-selection.md` says, with the
host table it reads, `${CLAUDE_PLUGIN_ROOT}/references/app-host.md` (both are the plugin's own
`references/`, not this skill's; do not search for them). Five things differ here:

- **The marker.** A Carta server here is one that offers `get_current_user` beside `read_tool`
  and `list_accounts`.
- **The proxy.** Run every command through `read_tool` where that file says `call_tool`, in the
  same shape: the parameters that file puts beside `name` and `arguments` go beside them here
  too. Every command this skill names only reads, and a host can run `read_tool` without asking
  the user to approve each call. Never use `call_tool`, except for the one elevation the
  skill's step 1 names when a call answers `break_the_glass_required`, and for
  `companion_hub__mutate__navigate` when ToolSearch finds no tool of that name, the fallback
  `open-hub-panel.md` names for moving a hub that is already open. `set_context` in the
  skill's step 6b is not a command: it is called directly, and it switches the user's active firm.
- **The link** is one pasted or the pane's page, as above.
- **The commands** are the ones this skill names, not `fa:` commands, and the firm is picked as
  below, not from `firm_memberships`.
- **A rejected command.** Never call `search_tools`. A `portfolio_holding` command rejected as the
  skill's step 1 says ends the run there; a command the skill names a fallback for takes that
  fallback; any other rejected command is reported, not searched for.

## Calling `list_accounts`

`list_accounts` is a tool of its own, not a command: call it directly, never through `read_tool`
or `call_tool`. Before the first call in a chat, load its schema with
`ToolSearch(query: "list_accounts")` (the server's tools carry a prefix this file cannot name).
Pass `search` and `detail` as its own arguments, never inside `name`, `params` or `arguments`: a
call shaped like `read_tool` has its search dropped, and the answer is the login's whole list.

An answer to a call with `search` that lists accounts, none of whose names contains the search
text, ignoring case, was not filtered: the call was shaped wrong. Load the schema and call once
more with `search` as its own argument. A second such answer → say Carta's firm search did not
answer, and stop. An answer that lists no account was filtered: it is "none" in the firm pick
below. Never conclude from an unfiltered answer that the login has no investment firm, and never
ask the user for the firm's id because of it.

## The firm

Pick the firm once in a chat. A later message keeps it, with the Carta server it was picked
on, unless that message gives another firm: by a link, or by name. A hand-over (above) is a
pick: its server and its `owner_id` replace the firm this chat picked before, and stand for the
messages after it.

- **A link:** the number after `/investors/firm/` is the firm's `organization_pk`.
- **"Investments in {name}", "{name} investments":** the name is the firm's, not a holding's;
  resolve it as below. Only when no investment firm matches it is it a company to look up.
- **Resolve the firm with the Carta MCP server's own tools only:** `list_accounts` below
  resolves it. Never hand the pick to another skill or to a command-line tool, which external
  users do not have, and a pick made elsewhere skips this skill's steps.
- **The user named a firm:** when it is the name of the firm this chat already picked,
  ignoring case, that firm stands, as below. Otherwise call `list_accounts` with `detail` "full"
  and `search` set to the name, and keep the accounts whose type is `investment_firm`. Exactly
  one → use it. Several → exactly one of them named exactly what the user said, ignoring case, is the firm; otherwise
  the choice is among these matches and no other firm: two to four → ask with
  `AskUserQuestion`, by name; more → list them by name in chat and wait for the typed pick.
  Matches that share a name are told apart by the number in their id, shown as the firm
  number. Never call `list_accounts` again without `search` to choose among them: that list is
  the login's own accounts and can leave the matches out. None → pick from the full list below.
- **No firm named, and this chat already picked one:** that firm stands, while the pick (the
  firm's name and its `owner_id`) is still in the conversation. Make no `get_current_user` or
  `list_accounts` call to pick the server or the firm again: nothing changed since. A company
  the message names is looked up in that firm. A conversation that was compacted or resumed
  and no longer shows the pick has none, and the active firm of `list_contexts` is never one:
  it can have been set in another chat.
- **No firm named, and none picked yet:** call `list_accounts` with `detail` "full" and no
  `search`, and keep the `investment_firm` accounts. One → use it without asking. None → say
  this Carta login is not a member of an investment firm, and stop. Two to four → ask with `AskUserQuestion`, by name. More
  → list them by name in chat and wait for the typed pick.

A firm's id reads `organization_pk:<n>`; `<n>` is `owner_id`. Name the firm once in every
answer, a later one in the chat included: in its lead sentence ("**Globex**, in **Krakatoa
Ventures**' portfolio, …"), so the user always sees which firm an answer is for.
Never show an id to the user, but for that firm number between firms that share a name.
