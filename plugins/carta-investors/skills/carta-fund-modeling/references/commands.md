# Fund Modeling commands

Every command takes `firm_uuid`. All of them need Fund Modeling turned on for the user in Carta: a user without it gets "not enabled for this user" (see SKILL.md, Preflight). Use the `call_tool` of whichever Carta connector this session has (`mcp__carta__call_tool`, `mcp__claude_ai_Carta__call_tool`, …); the arguments are the same.

Six commands and four card views are yours to call. The summary card's Share button calls a command of its own; never look for it or call it, it is refused from chat. Page-only actions have no command (SKILL.md, section 8).

A scenario is a named set of what-if edits to the firm's portfolio companies (a mark, future dilution, an exit). The user's own scenarios are in progress; one the firm shares can't be edited, only copied. Fund Admin works out every figure, per fund, in the fund's own currency.

## Read

**List the scenarios.** The access check, and how to find a scenario by name.

```
call_tool({"name": "fa__list__fund_modeling_scenario", "arguments": {"firm_uuid": "<firm_uuid>"}})
```

Returns `{companion_url, home_url, scenarios: [{uuid, name, status, version, created_by, updated_by, updated_at, snapshot_basis, page_url}]}`, newest first: the scenarios the firm shares and the user's own in-progress ones. `status` says which; only an in-progress one can be edited. The list carries no figures. `home_url` (the same address as `companion_url` here) is the page with no scenario open; a scenario's `page_url` opens that scenario. All three are null when carta-mcp can't look up the firm.

**Read one scenario's figures.** Also the way to get the scenario's current `version`.

```
call_tool({"name": "fa__get__fund_modeling_scenario_results", "arguments": {"firm_uuid": "<firm_uuid>", "scenario_uuid": "<scenario_uuid>"}})
```

`fund_ids` (optional): fund uuids to report on; omit it for every fund the user sees. A fund's figures are the same whichever funds are named.

Returns:

```
{companion_url (opens this scenario), scenario: {uuid, name, status, version, updated_at},
 results: {funds: [{id, name, currency, tvpi, dpi, rvpi, gross_moic, lp_nav, lp_distributed, gp_carry,
                    net_irr, carta_net_irr, baseline: {tvpi, lp_nav, lp_distributed, gp_carry, gross_moic}}],
           unsupported, unavailable}}
```

- `baseline` is the same fund at Carta's own marks, so a fund's row against its `baseline` is what the scenario does. It carries only `tvpi`, `lp_nav`, `lp_distributed`, `gp_carry` and `gross_moic`: there is no baseline `dpi`, `rvpi` or `net_irr`.
- `net_irr` is projected at the fund's exit date; `carta_net_irr` is the one Carta reports.
- `results.unsupported` lists companies Fund Admin can't value yet (one priced through its liquidation preference stack). While it is not empty there are no fund figures.
- `results.unavailable` names warehouse inputs the user couldn't read; the figures lack them.
- `scenario.version` is the next edit's `expected_version`.

**Find companies.** Turns a company or fund the user names into the company ids an edit takes.

```
call_tool({"name": "fa__list__fund_modeling_company", "arguments": {"firm_uuid": "<firm_uuid>", "query": "<part_of_company_name>", "fund": "<fund_uuid_or_name>", "tag": "<category>:<value>", "scenario_uuid": "<scenario_uuid>", "sort": "value", "limit": 10}})
```

All but `firm_uuid` are optional. `query` is part of a company's name; `fund` a fund's uuid or name; `tag` a tag the company carries, as `"<category>:<value>"` (`"Industry:AI"`) or a bare value of any category (`"AI"`), matched whole and ignoring case and spacing, so a sector, industry, country, partner or other tag the user names is one lookup; `scenario_uuid` adds what that scenario sets for each company; `sort` is `invested`, `value` (Carta's) or `moic` (the scenario's, when `scenario_uuid` is given), highest first; `limit` keeps the first n.

Returns `{funds: [{id, name, currency}], scenario, companies: [{id, name, exited, fund_ids, currency, carta: {invested, value, moic}, by_fund: [{fund_id, invested, value}], scenario: {edited, fields, moic}, tags: {category: [values]}}], unavailable}`. `tags` are the firm's own categories and values (`{}` for an untagged company). Amounts are in the fund's currency, to 4 significant figures. A company held in funds of different currencies has no `currency` and no `carta`, only `by_fund`: never add across currencies.

## Write

Both writes return `show_card` (only where cards render), `next_step` and `companion_url` first, then the scenario, what changed, and the figures before and after:

```
{show_card?, next_step, companion_url (opens this scenario), scenario: {uuid, name, status, version, updated_at},
 changed: [...], before: {funds, unsupported, unavailable} | null, after: {funds, unsupported, unavailable}}
```

`before` and `after` have the shape of `results` above. `scenario.version` is the `expected_version` for the next edit. The top-level `next_step` is absent, and `companion_url` is null, when carta-mcp can't build the page's address.

`show_card` leads the reply only where cards render: `{tool: "view_static", arguments: {name, params}, rule}`, the edit card after a create and the summary card after an edit. Make that call with its `arguments` exactly as given, before `next_step` and before replying: it is that card. Never write its figures in the chat instead. With no `show_card`, show what `SKILL.md`, "Cards, never hand-built tables", calls for: the card where cards render, the tables in `results-tables.md` in the Claude Code terminal. Only the client decides which.

The top-level `next_step` is the instruction to open `companion_url` beside the chat (`open-the-page.md`).

Both writes change only the user's own in-progress scenarios and run without a confirmation; SKILL.md, section 5 says what to tell the user after each.

**Create a scenario.** Blank, on Carta's marks, or a copy of another.

```
call_tool({"name": "fa__create__fund_modeling_scenario", "arguments": {"firm_uuid": "<firm_uuid>", "name": "<scenario_name>", "color": "#1A73E8", "copy_from": "<scenario_uuid>"}})
```

- `name`: up to 120 characters.
- `copy_from` (optional): the uuid of a scenario the user can see, shared or their own, to start from its edits. Omit it for a blank scenario. A copy of a shared scenario is made this way, with no confirmation; name it `<shared name> (copy)` unless the user gave a name.
- `color` (optional): `#RRGGBB`.
- `payload` and `source_key` (optional, together): only for copying a scenario saved in the old local app (`local-scenarios.md`). `payload` is that scenario's saved `{companies, assumptions, extensions}`, created whole as the user's own in-progress scenario; `source_key` (`local:<id>`) comes back as the new scenario's `snapshot_basis.source_key` in the scenario list, so the same one is never copied twice. Never with `copy_from`. A payload Fund Admin won't take is refused as `bad_payload`.

`changed` is empty and `before` is null. `after` has the new scenario's figures. A copy starts at version 1 with the source's edits.

**Edit a scenario.** Every change goes through this one command.

```
call_tool({"name": "fa__mutate__fund_modeling_scenario", "arguments": {"firm_uuid": "<firm_uuid>", "scenario_uuid": "<scenario_uuid>", "expected_version": <expected_version>, "changes": [{"companies": ["<company_id>"], "edit": {"type": "reprice", "mode": "moic", "value": 3}}]}})
```

- `changes`: a non-empty list of `{"companies": [<company_id>, ...], "edit": {...}}`, at most 50 changes and 500 companies. Company ids come from `fa__list__fund_modeling_company`; names are not accepted. `edits.md` maps the user's words to each `edit`.
- `expected_version`: the scenario's version from your last read or write. A stale one is refused and nothing changes.
- All or none: one refused change leaves the scenario as it was.
- `changed`: `[{company_id, name, before, after}]`, only the fields that moved (`mark_multiple`, `future_dilution`, `include_in_nav`, `exited`, `exit_timing_quarters`, `waterfall_mode`, `archived`, `secondaries`). A change that moves nothing saves nothing and keeps the version, so `changed` is empty.
- A scenario the firm shares is refused as `scenario_shared`: copy it with `fa__create__fund_modeling_scenario` and `copy_from`, then edit the copy.

## Share

**Share a scenario with the firm.** A confirm-level write, only in the Claude Code terminal and after the confirmation in SKILL.md, section 7. Where cards render the user presses Share on the summary card instead: never call this there.

```
call_tool({"name": "fa__mutate__publish_fund_modeling_scenario", "arguments": {"firm_uuid": "<firm_uuid>", "scenario_uuid": "<scenario_uuid>", "scenario_name": "<scenario_name>", "expected_version": <expected_version>}})
```

- `scenario_name` and `expected_version`: the stored name and the version from your last read, which the user confirmed. A different name is refused and nothing is shared; a stale version is refused as `plan_stale`.
- Only the user's own in-progress scenario can be shared. One already shared is refused with no error code, saying so.
- The client must be able to ask the user to confirm. Where it can't, the refusal says so and nothing is shared: don't call it again.
- Returns `{next_step, companion_url, scenario: {uuid, name, status, version, updated_at}}`, led by `show_card` where cards render. The scenario is shared only when `scenario.status` is `shared`. Sharing raises `version`.

Copying a shared scenario is `fa__create__fund_modeling_scenario` with `copy_from`, above. It needs no confirmation.

## Cards

The cards go through `view_static`, not `call_tool`: use the `view_static` of the same connector. Opening a card changes nothing. Each returns the card where the client renders it, and on every client `_terminal_fallback`, the card as text. The edit, summary and starters buttons show only when the session can write; the welcome card's buttons only open other cards.

**Show the welcome card.** The first card. A heading with an Open Fund Modeling button, a short description of what Fund Modeling does for the firm's portfolio, a **Start a new scenario** button and, when the user has scenarios, **Open existing scenario** listing their five most recent (their own in-progress ones and the shared ones they created, newest first) with an Open button each, then examples of what to say. **Start** shows the starters card in its place. **Open** shows that scenario's edit card (in progress) or summary card (shared) in its place. Each tells you, outside the chat, which card it showed; if it couldn't show it, show that card once. The card creates and changes nothing, and its buttons work for a session that can't write. The Open Fund Modeling button opens the page in the user's default browser, which is no substitute for opening it beside the chat. Needs only the firm. `_terminal_fallback`: the heading and description, then "Start a new scenario" and, when there are scenarios, "Open existing scenario (<names>)" as a numbered list, then the page link when known.

```
view_static({"name": "fa:view:fund_modeling_welcome", "params": {"firm_uuid": "<firm_uuid>"}})
```

**Show the starters card.** A blank scenario on Carta's marks, or a copy of a shared scenario (the firm's newest eight), as buttons. A button creates nothing: it shows the edit card for the new scenario in the card's place, where the user names it and creates it by applying changes or pressing Create without changes, and tells you, outside the chat, which starting point the user chose. Don't create the scenario. Needs only the firm. `_terminal_fallback`: the blank scenario and each shared scenario as a list.

```
view_static({"name": "fa:view:fund_modeling_starters", "params": {"firm_uuid": "<firm_uuid>"}})
```

**Show the edit card.** Every company of the firm, which the user filters (a search box, a fund dropdown, a tag dropdown when the firm has tags, Select all) and picks on the card, then a **Describe your changes** box and **Send to Claude**. A shared scenario has no box; its **Copy to edit** button copies it and shows the copy's edit card.

- **For an in-progress scenario**, pass `scenario_uuid`. **For a new one**, pass no `scenario_uuid`: blank with neither, or a copy with `copy_from` (a scenario uuid from the list; both together are refused). The card names a new scenario (`name`) and creates it when the user presses Apply or **Create without changes**; never create it for what the user does on the card.
- `query` (part of a company's name) and `fund` (a fund's uuid or name) only set the filter the card opens with, as in `fa__list__fund_modeling_company`. Both are optional. There is no `tag` param: a tag the user names goes in a proposal's `who`.
- The card's reply lists the firm's tags for you as `tags: [{"category": "Industry", "values": ["AI", "Fintech"]}]`; a category with more than 50 values gives `{"category", "value_count"}` and no values.
- **Send to Claude** tells you, outside the chat, the card's params (`firm_uuid`, `scenario_uuid` or, for a scenario not created yet, `name` and any `copy_from`, `selected`, `description`), and the user's message reads "Propose changes to <name>: <description> (N companies selected: …)". Answer only by showing this card again with those params exactly as given plus `proposal` (SKILL.md, section 4a). `selected`, `description`, `name` and `copy_from` go back exactly as the card gave them: `selected` is the card's own record of the picks: `{"ids": [...]}`, or after Select all the filter `{"query", "fund", "tag", "all": true}`. With nothing picked there is no `selected`, and the card's message says `Selected: 0 companies`.
- **Apply** sends `fa__mutate__fund_modeling_scenario` itself (for a new scenario, the create first), then shows the summary card in its place and tells you, outside the chat, what changed and the scenario's new version: don't repeat the edit or show the summary again. If the scenario changed since the card opened, Apply is refused and the card offers Reload.

```
view_static({"name": "fa:view:fund_modeling_scenario_edit", "params": {"firm_uuid": "<firm_uuid>", "scenario_uuid": "<scenario_uuid>", "query": "<part_of_company_name>", "fund": "<fund_uuid_or_name>"}})
```

Answering a description sent from the card, here for a copy not created yet:

```
view_static({"name": "fa:view:fund_modeling_scenario_edit", "params": {"firm_uuid": "<firm_uuid>", "copy_from": "<scenario_uuid>", "name": "<scenario_name>", "selected": {"ids": ["<company_id>"]}, "description": "<the_users_text>", "proposal": {"changes": [{"edit": {"type": "dilution", "dilution": 0.2}, "who": {"selected": true}}], "left_out": ["<request_no_edit_can_do>"]}}})
```

`proposal` is `{"changes": [{"edit": {...}, "who": {...}}], "left_out": [...]}`, at most 50 changes. Each `edit` is exactly one `fa__mutate__fund_modeling_scenario` takes (`edits.md`). Each `who` is exactly one of:

| `who` | For |
|---|---|
| `{"selected": true}` | The companies picked on the card: "these", "the selected ones". Only when the card says some are selected |
| `{"fund": "<fund_uuid_or_name>"}` | Every company in a fund the user names |
| `{"tag": "<category>:<value>"}` | Every company with a tag the user names by sector, industry, country, partner or another tag, from the card's `tags` (`"Industry:AI"` for "the AI sector"). A bare value (`{"tag": "AI"}`) matches any category |
| `{"all": true}` | Every company of the firm |
| `{"names": ["<company_name>"]}` | Companies the user names, as they wrote them; carta-mcp matches them, and the card warns about a name it can't match |
| `{"companies": ["<company_id>"]}` | A ranking ("the five biggest by value"): ids from `fa__list__fund_modeling_company` with `sort` and `limit` |

`left_out` holds the parts of the description no edit does (SKILL.md, section 8), in the user's words, and any value `edits.md` doesn't cover or group the `who` forms can't name for sure, with the question. Never an explanation. The card shows them as not included.

`_terminal_fallback`: the scenario's name, status and version (for a new one, its name and "not created yet"), each company with its id and Carta multiple, any proposed changes, and the version to send as `expected_version` (for a new one, to create it first).

**Show the summary card.** One table per fund, in that fund's own currency, with Carta's baseline beside the scenario's figures (`tvpi`, `dpi`, `rvpi`, `gross_moic`, `lp_nav`, `lp_distributed`, `gp_carry`, `net_irr`, `carta_net_irr`), notes for `results.unsupported` and `results.unavailable`, the progress (Create, Edit, Results, Share), the scenario's status and version, and the **Edit**, **Share** and **Open the scenario** buttons. Nothing is added across funds. **Share** shares an in-progress scenario with the firm when the user presses it: opening the card shares nothing. **Edit** shows the edit card in its place. The card's figures are `fa__get__fund_modeling_scenario_results`'s: quote them, never work one out. If the scenario changed since the card opened, a button is refused: show the card again. Don't pass `last_edit`: it is the edit card's own, and it is what shows the last edit's before and after.

```
view_static({"name": "fa:view:fund_modeling_scenario_summary", "params": {"firm_uuid": "<firm_uuid>", "scenario_uuid": "<scenario_uuid>"}})
```

`_terminal_fallback`: the name, status and version, the progress as done or to do, then each fund with its figures in its currency, the companies that can't be valued, and "Ready to share" when it can be.

**Progress.** The cards show four steps, read off what Fund Admin returns: **Create** is done once the scenario exists, **Edit** once its version is above 1 (a copy of a shared scenario starts at 1, so it shows Edit as to do until edited), **Results** when the figures were read and every company could be valued, **Share** when the scenario's status is `shared`.
