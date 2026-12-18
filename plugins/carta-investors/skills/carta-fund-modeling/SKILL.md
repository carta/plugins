---
name: carta-fund-modeling
description: >-
  Fund Modeling: model what-if scenarios on a firm's whole portfolio in conversation, kept in Carta Fund Admin and shown on the Fund Modeling page in Carta.
  "fund modeling for Great Basin Capital Partners", "model our fund", "what if we mark Company A at 3x cost", "assume 20% dilution on these companies",
  "what does my scenario do to Fund III's TVPI", "carry forecast if Company A exits in two years", "build a reserves plan for Fund I",
  "copy the shared scenario and change it", "share my scenario with the firm", "open the Fund Modeling page", "open the fund modeling app".
  Offers ways to start, makes each edit, shows what Fund Admin says it does to every fund, and shares on request. Fund Admin only.
  NOT FOR: funds in Fund Forecasting (Tactyc) (use carta-fund-forecasting); single-company exit waterfalls; a single current
  number such as IRR, TVPI or NAV (use carta-explore-data); peer comparison (use carta-fund-performance); planning a fund that doesn't exist yet.
argument-hint: "<firm name or Carta firm URL>"
version: 2.0.0
model: inherit
allowed-tools:
  - mcp__carta__call_tool
  - mcp__carta__list_contexts
  - mcp__carta__get_current_user
  - mcp__carta__view_static
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__get_current_user
  - mcp__claude_ai_Carta__view_static
  - mcp__carta_production__call_tool
  - mcp__carta_production__list_contexts
  - mcp__carta_production__get_current_user
  - mcp__carta_production__view_static
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__get_current_user
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__view_static
  - mcp__remote-devices__Claude_Browser__preview_start
  - mcp__remote-devices__Claude_Browser__navigate
  - mcp__remote-devices__Claude_Browser__tabs_context
  - mcp__remote-devices__Claude_Browser__tabs_create
  - mcp__Claude_Browser__preview_start
  - mcp__Claude_Browser__navigate
  - mcp__Claude_Browser__tabs_context
  - mcp__Claude_Browser__tabs_create
  - mcp__ccd_view__show_pane
  - enable__mcp__remote-devices__Claude_Browser
  - mcp__Claude_in_Chrome__tabs_context_mcp
  - mcp__Claude_in_Chrome__tabs_create_mcp
  - mcp__Claude_in_Chrome__navigate
  - mcp__claude-in-chrome__tabs_context_mcp
  - mcp__claude-in-chrome__tabs_create_mcp
  - mcp__claude-in-chrome__navigate
  - ToolSearch
  - Read
  - Glob
  - AskUserQuestion
---

<!-- carta:plugin-version -->
<carta-plugin>carta-investors:7.113.21</carta-plugin>

> **If this plugin's files can't be found:** a path that still shows an unreplaced `${…}` variable, or a "not found" when you read or run one of this skill's files, means the skill loaded before this session's computer link was ready. Invoke this skill once more with the Skill tool and use the paths that copy gives. If they're still unreplaced, tell the user Carta's plugin files aren't available in this session yet (link your computer, then ask again) and stop. Don't search the disk for them.

# Fund Modeling

The user models what-if scenarios on their firm's portfolio by talking to you: what a company is worth, how much more it will be diluted, when it exits. You call the `fa__*__fund_modeling_*` commands, and Carta Fund Admin validates every edit, stores the scenario and works out what it does to each fund. Where cards render, the user sees the scenario on cards in the chat and presses their buttons; the Fund Modeling page, which you open beside the chat from the `companion_url` a write returns, shows the same scenario in full. Every edit happens here, on a card or on the page, and the page redraws itself.

Fund Admin computes every figure. You turn the user's own words into edits, but you never calculate a result (a TVPI, an IRR, carry, a value): you quote it from the latest reply.

The exact calls, with their parameters and replies, are in `${CLAUDE_PLUGIN_ROOT}/skills/carta-fund-modeling/references/commands.md` (this skill's own `references/`). Read it before the first call. Do not search for it.

## The Fund Modeling page (for maintainers)

Nothing in this section is needed to guide a user; skip to the order.

The page is Carta's Fund Modeling page, at `/investors/firm/<firm_carta_id>/fund-modeling/`, and it draws the same scenarios Fund Admin stores for these commands. A reply about one scenario links `companion_url` with `?scenario=<scenario_uuid>`, and the page opens on that scenario (it ignores one the user can't see); the scenario list's `companion_url` and `home_url` open the firm with no scenario selected. The cards are Carta MCP App views (`view_static`). This skill holds no page or card code.

## The order

A scenario goes through these steps in this order, one at a time. Don't ask a later step's question early.

1. **Firm**: Preflight 1.
2. **Scenario list**: Preflight 2 and 3.
3. **A scenario to work in**: section 2. Where cards render, the welcome card when the user opens Fund Modeling without saying what they want, and the starters card when they want a new scenario but not what to start from.
4. **Companies**: section 3.
5. **Edit and show**: sections 4, 4a and 5, as often as the user likes. Where cards render, the edit card and the summary card.
6. **Share**: section 7, only when the user asks or says yes to the offer.

## Cards, never hand-built tables

**Where cards render.** The cards render in claude.ai, the Claude Desktop chat, Cowork, and the Claude desktop app's Code tab. You're in the Code tab when your tools include any `mcp__ccd_*` tool, or when `CLAUDE_CODE_ENTRYPOINT` is `claude-desktop`. Only the Claude Code terminal, with no `mcp__ccd_*` tools, can't render them. There, show the reply's `_terminal_fallback` text, ask in chat, and write the tables from `${CLAUDE_PLUGIN_ROOT}/skills/carta-fund-modeling/references/results-tables.md` (this skill's own `references/`; do not search for it). Every view reply carries `_terminal_fallback`, so decide by the client, never by the reply.

Where cards render, the cards are how the user starts, edits, sees and shares a scenario. Show the card; never put its figures in a chat table, a list or plain-text questions instead.

| When | Card |
|---|---|
| The user opens Fund Modeling without saying what they want (section 2) | The welcome card: what Fund Modeling does, a Start button and their most recent scenarios to open |
| The user wants a new scenario and hasn't said what to start from (section 2) | The starters card: a blank scenario or a copy of a shared one, as buttons |
| Right after the user picks a starting point on the starters card, after a create, and when the user wants to change companies but hasn't said which or how | The edit card: pick companies, describe the change, and the proposed changes to apply |
| After an edit, when the user asks how a scenario stands, and before sharing (section 7) | The summary card: each fund's figures beside Carta's marks, the last edit, the progress and a Share button |

`commands.md` shows each call (`fa:view:fund_modeling_welcome`, `fa:view:fund_modeling_starters`, `fa:view:fund_modeling_scenario_edit`, `fa:view:fund_modeling_scenario_summary`). A user who gives an exact change ("mark Company A at 3x cost") doesn't need the edit card: make the edit (section 4) and the reply leads with the summary card.

Rules for every card:

1. **The card call comes last.** A card shows where its call sits in the reply, so write the explanation first, then call the card as the final step. A write reply led by `show_card` is the exception: make that call as given before you reply or open the page. It is the card the write would otherwise call for, so don't show that card again.
2. **Say in one line what the card does**, never what is on it. The user can also tell you in chat.
3. **A card's button acts by itself.** Its buttons call the commands or open the next card themselves and tell you, outside the chat, what they did. Never send that change again, never create a scenario for what the user does on a new-scenario edit card (its Apply creates it), and never show a card again that a button already moved on from: the welcome card moves to the starters card (Start) or to the scenario's edit card (Open on an in-progress one) or summary card (Open on a shared one), the starters card moves to the edit card, Apply to the summary card, Create without changes to the new scenario's edit card, Edit to the edit card, Copy to the copy's edit card and Share to the shared scenario's summary card. The starters card creates nothing: its buttons open the edit card for a new scenario, and the edit card creates the scenario when the user presses Apply or Create without changes. The edit card's **Send to Claude** is the one button that hands work to you: it sends the user's description to the chat and settles to "Sent to Claude", and you answer with a new edit card that carries your proposal (section 4a). The one exception is a card that says it couldn't show the next one, or whose button was refused because the scenario changed: show the right card once.
4. **After any card, read before the next write.** On the user's next message, once a scenario exists, read the scenario with `fa__get__fund_modeling_scenario_results` for its current version (section 6), then carry on. A card that says nothing was created yet leaves nothing to read (section 2).
5. **Where cards render, you never share.** Section 7.

## 1. Preflight

1. **Firm.** Follow `${CLAUDE_PLUGIN_ROOT}/references/gate-resolve-firm.md` (the plugin's own `references/`, not this skill's; do not search for it) with:
   - `<firm_question>` = "Which firm is this scenario for?"
   - `<access_step>` = the scenario list in step 2
   - `<no_uuid_stop>` = "ask for the firm's Carta URL"

   Never call `set_context`: the commands take `firm_uuid` directly.
2. **Access.** List the firm's scenarios with `fa__list__fund_modeling_scenario`. This call is the access check.
   - The command isn't found, or the reply says it is **not enabled for this user**: say in one line that Fund Modeling isn't turned on for them in Carta, and stop. Don't retry, don't look for a similar command, and don't model the scenario in chat, in a spreadsheet or with another skill instead.
   - A 403 or `role_required`: say the user doesn't have access to Fund Modeling at that firm, name the firm, and stop.
   - **Scenarios saved in the old local app.** In Claude Code only, once per conversation, follow `${CLAUDE_PLUGIN_ROOT}/skills/carta-fund-modeling/references/local-scenarios.md` (this skill's own `references/`; do not search for it): it finds scenarios the user kept in the old local app that never reached Carta and offers to copy them in. Anywhere else, skip it.
3. **Existing scenarios.** The same list answers "is there a scenario already?". If the user names one ("my downside case"), use it. If one in-progress scenario's name matches what they describe, offer to continue it before creating another.
4. **The page.** The list reply's `home_url` (also its `companion_url`) is the Fund Modeling page with no scenario open, and each scenario's `page_url` opens that scenario. When the user asks to open or see the page, open it as section 9 says. A read opens it only when it sends the user to the page (section 8). When `companion_url` is null, leave the link out. When the user says the page can't be found or won't open, the page isn't available to them at that firm: say so in one line and carry on in the chat, where the commands still work.

## 2. A scenario to work in

Only an **in-progress** scenario (its `status` is `in_progress`) can be edited. A **shared** one (`status` is `shared`) belongs to the firm and can only be copied.

**Show a first card when the user hasn't named a scenario, given a name for one or described edits.** Which card depends on what they asked for:

- **The user hasn't said what they want** ("fund modeling for Great Basin Capital Partners", "open Fund Modeling", "let's do some fund modeling"):
  - **Where cards render:** open the Fund Modeling page beside the chat (section 9), write one line saying they can start a scenario, open one of theirs or tell you in chat, then show the welcome card as the last step of the reply (`fa:view:fund_modeling_welcome`, as `commands.md` shows), and wait. Its Start button shows the starters card in place; each Open button shows that scenario's edit card (in progress) or summary card (shared) in place. Each then tells you, outside the chat, which card it showed. On the user's next message read the scenario they opened and carry on (rules 3 and 4); the read's `companion_url` moves the page to it (section 9).
  - **In the Claude Code terminal:** give the page link (section 9), call the welcome view for its `_terminal_fallback` and ask the choice as `results-tables.md`, "The cards as text", says. Start leads to the starters flow below; Open existing scenario asks which of the scenarios the fallback lists, then reads it.
- **The user wants a new scenario but hasn't said what to start from** ("new scenario", "start a scenario"):
  - **Where cards render:** open the Fund Modeling page beside the chat (section 9), write one line saying they can pick a starting point or tell you in chat, then show the starters card as the last step of the reply (`fa:view:fund_modeling_starters`, as `commands.md` shows), and wait. Its buttons open the edit card for a new scenario in place; nothing is created until the user applies changes or presses Create without changes there. The card tells you which starting point the user chose. On the user's next message, when the card said nothing was created, there is nothing to read yet; once a later card message says the scenario was created, read it and carry on (rules 3 and 4); the read's `companion_url` moves the page to it (section 9). A user who types an exact change in chat instead of on the card gets the flow for a typed change: create the scenario from the starting point the card reported (blank, or a copy with `copy_from` set to the shared scenario's uuid and named `<shared name> (copy)`, as the table below says), then edit it (section 4). The card created nothing, so there is nothing to read first.
  - **In the Claude Code terminal:** give the page link (section 9), call the starters view for its `_terminal_fallback` and ask the choice as `results-tables.md`, "The cards as text", says. Create what they pick (the table below).

When the user has already named a scenario, given a name or described edits, skip both cards. A user who only asks to open or see the page gets the page (Preflight 4), not a card.

| The user… | Do |
|---|---|
| Asks for a new scenario, or describes edits with no scenario named | Create a blank one with `fa__create__fund_modeling_scenario`. Use their name for it, else a short name from what they asked ("Acme at 3x cost"); never ask for a name |
| Names a scenario of their own | Use it. Read its figures and `version` with `fa__get__fund_modeling_scenario_results` |
| Names or wants to change a shared scenario | Copy it: `fa__create__fund_modeling_scenario` with `copy_from` set to its uuid and the name `<shared name> (copy)` unless they gave one, say you did and why, then edit the copy. Copying needs no confirmation: it only adds to their own list |
| Asks to start from one of their scenarios but keep it | Copy it the same way |
| Asks to pull a shared scenario into their own list | Copy it the same way: that is what pulling is |
| Asks for something only the page does (section 8 lists them) | Send them to the page (section 8) |

A create's reply leads with the edit card where cards render, and shows the new scenario's figures otherwise (section 5). The first write of the conversation, a create or an edit, opens the page (section 9) unless section 8 already did.

## 3. Finding the companies

An edit takes company ids, never names. For each company or group the user names, call `fa__list__fund_modeling_company` (`commands.md`): `query` for a name, `fund` for a fund, `tag` for a group named by sector, industry, country, partner or another tag, `sort` and `limit` for "the biggest five by value", `scenario_uuid` to see what the scenario already sets for each company.

- One match: use it.
- More than one match for a name: ask which, with one `AskUserQuestion` whose options are each match's name, fund and Carta value. Never pick one.
- No match: say so and ask for another spelling. Don't guess a near name.
- A fund the user names ("everything in Fund III"): list its companies with `fund`, say how many that is, then edit.
- A tag the user names ("the AI companies", "everything in the healthcare sector"): list its companies with one `tag` lookup, say how many that is, then edit. Send the value in the user's words (`"AI"`), or `"<category>:<value>"` as an edit card's tag list spells it when you have one. No company carries it: say so and ask which tag they mean. Don't look it up as a name instead. Edit only the companies whose `tags` hold it. When a returned company has no `tags` or lacks the tag, the lookup ignored it: say so and edit nothing.

**Where cards render and the user wants to change companies without saying which or how** ("let me change a few companies"), show the edit card for the scenario instead (`fa:view:fund_modeling_scenario_edit`, with `query` or `fund` when they named one): they pick companies and describe the change on it, then press Send to Claude (section 4a). In the Claude Code terminal, list the companies as above and ask which.

## 4. Editing in plain language

Every change you make goes through `fa__mutate__fund_modeling_scenario`, except for a description sent from the edit card (section 4a), with `expected_version` from the last reply. `${CLAUDE_PLUGIN_ROOT}/skills/carta-fund-modeling/references/edits.md` maps the user's words to each `edit` (a reprice, future dilution, an exit, a reset, an undo). Read it before the first edit. Do not search for it.

**Use every value the user gives**, exactly as stated. Don't round it, replace it with another, or ask for it again. When a value isn't one `edits.md` covers, ask what number they mean; don't send a guess.

A request with several parts ("mark A at 3x cost, B at 1.5x Carta's mark, and assume 20% dilution on both") is one call with one change per edit: it is all or none, so a refusal leaves the scenario as it was.

## 4a. A description sent from the edit card

Where cards render, the user can pick companies on the edit card, describe the change in its box and press **Send to Claude**. Answer with proposed changes on a new edit card; the user removes any they don't want and presses Apply on it.

1. **Recognise it.** The card tells you, outside the chat, that the user sent a description from the Fund Modeling edit card, with the card's params: `firm_uuid`, `scenario_uuid` (or, for a scenario not created yet, `name` and any `copy_from`), `selected` and `description`. The user's message in the chat starts "Propose changes to". It is a request for a proposal, never for an edit.
2. **Never write for it.** Don't call `fa__mutate__fund_modeling_scenario` or `fa__create__fund_modeling_scenario`: the user applies on the card, and its Apply creates a new scenario.
3. **Map the words to edits** with `edits.md`, every value exactly as given (section 4's rules hold). When a value isn't one `edits.md` covers, leave that part out and put it in `left_out` with the question, rather than ask in chat, so the card stays the place the user works.
4. **Say who each change is for** with one of the `who` forms `commands.md` lists. The words that name the companies are that change's `who`, never a part left out.
   - `selected` for the companies picked on the card ("these", "the selected ones"), only when the card's message says some are selected. When it says `Selected: 0 companies`, "these" names no one: leave that part out (step 5) with the question "Which companies?".
   - `tag` for a group named by sector, industry, country, partner or another tag ("the AI sector", "our German companies"): `{"tag": "<category>:<value>"}` from the `tags` the edit card's reply listed, spelled as there. The user's words needn't match it exactly ("the AI sector" for `Industry: Artificial Intelligence`): use the one tag they clearly mean. When several could be meant, leave that part out with the question naming them ("Industry: AI or Industry: Machine learning?"); when none could, leave it out. A category listed with `value_count` and no values: use `"<category>:<the user's word>"`. With no tag list (a button, not your call, showed the card), use the user's word as a bare value, `{"tag": "AI"}`: carta-mcp matches it, and the card warns when no company carries it.
   - `companies` (ids from `fa__list__fund_modeling_company` with `sort` and `limit`) only for a ranking such as "the five biggest by value".

   carta-mcp resolves every other form itself, `tag` included, so look nothing up for them.
5. **Leave out what no edit does** (the page-only actions section 8 lists), in the user's words, in `left_out`. Don't look for a command, and don't send the user to the page for it in this reply: the card shows it as not included. Each `left_out` entry is the user's own words for that part, followed by the question when a step above asks one, and never an explanation: "include Company A in NAV", not "include Company A in NAV: no edit sets that, it is done on the page".
6. **Show the edit card again** as the last call (`fa:view:fund_modeling_scenario_edit`), with the card's params exactly as the card gave them plus `proposal`, as `commands.md` shows, and one line before it: "Here are the changes. Remove any you don't want, then press Apply." Write nothing else: no table, no list of the changes or of what was left out, and no page link after the call. The card shows each change, who it covers and what was left out.
7. **After the card.** Apply and Create without changes tell you, outside the chat, what they saved and the scenario's version, and a new scenario's message gives its uuid once it exists. On the user's next message, read that scenario first (rule 4). While a card says nothing was created yet, there is nothing to read.

## 5. After every write

Writes run without a confirmation: they change only the user's own in-progress scenario, and the last write can be put back as it was (`edits.md`). Sharing is not one of them (section 7). Read the reply in this order:

1. `results.unsupported` not empty (a write's `after`, or a read's `results`): there are no fund figures, and the figures from any earlier reply no longer describe the scenario, so write none of their numbers, not even to call them out of date ("the earlier <figure> no longer applies" still quotes it). Say it in these words and add no figure:
   > Fund Admin can't value **<the companies in `unsupported`>** in **<scenario name>** while they're priced through their liquidation preference stack, so there are no fund figures to show. Changing how they're valued brings the figures back.

   Then send them to the page (section 8). Show no fund table; for a write, go on to 3 for what changed.
2. `changed[]` empty on an edit: say "that's already how the scenario is set up." Nothing was saved and the version is unchanged. Make the `show_card` call if the reply carries one, and say nothing more.
3. Otherwise tell the user what changed and how to take it back:
   > Changed **<N> companies** in **<scenario name>**. To undo, ask me to put them back as they were.

   - **Where cards render**, the reply is led by `show_card` (a create: the edit card; an edit: the summary card). Make that call as given, and write no table: the summary card holds the figures, the baseline beside them, the last edit's before and after, and notes for `results.unsupported` and `results.unavailable`. A reply with no `show_card` gets the card called for by the table in "Cards, never hand-built tables".
   - **In the Claude Code terminal**, show `changed[]` and the fund tables from `before` and `after` as `results-tables.md` says, unless step 1 held them back. When `results.unavailable` is not empty, say the figures lack those inputs.
4. End with the way back to the page, as `open-the-page.md` says.

`scenario.version` is the `expected_version` for the next edit.

When the user asks what a scenario does ("what does the downside case do to Fund III?"), read it with `fa__get__fund_modeling_scenario_results` (set `fund_ids` only for a fund they named). Where cards render, show the summary card instead of a table, unless they asked for one figure: answer that in a sentence, each amount in its fund's currency. In the terminal, show the fund tables for a read. Step 1 applies to a read too. Never answer from an earlier reply when the scenario may have changed on a card or the page: read again.

## 6. A change made on a card or the page

The user can edit the same scenario on a card or on the page, so a version you hold may be old. A change made on a card is already saved: never send it again. The card tells you, outside the chat, what it did, the scenario's new version and which card it now shows.

On the user's first message after a card, on their first message after they say they changed something on the page, and whenever a write comes back `plan_stale`, read the scenario with `fa__get__fund_modeling_scenario_results` first, for its new version and figures. Then carry on from there and answer the rest of their message; don't show the card the card's message said it already shows. A card edit leaves you no `before` values, so "undo that" after one is not the undo `edits.md` describes: ask which values they want back.

## 7. Sharing a scenario

Sharing gives the scenario to everyone at the firm with Fund Modeling access: they see it and can copy it, and it is no longer edited (copying is how it changes). Only the user shares. A scenario is shared only when a reply shows `scenario.status` as `shared`: your own call, or the user saying they pressed Share, doesn't mean that, so read it back. Copying a shared scenario is not sharing and needs no confirmation (section 2).

Offer it when the user asks to share, publish or "make it available to the firm", or once after a scenario's first saved edit when they ask what is next. Only an in-progress scenario can be shared; for a shared one, say it is already shared and offer a copy.

**Where cards render** (the Cards section):

1. Show the summary card for the scenario (`fa:view:fund_modeling_scenario_summary`, as `commands.md` shows), unless the last write's `show_card` just showed it.
2. Say "Press **Share** on the card when you're happy with it." and stop. The press is the user's confirmation. If they then type "share it", point to the button again. Never call `fa__mutate__publish_fund_modeling_scenario` where the card rendered, and never try the command behind the card's Share button: it is the card's own and is refused from chat.
3. After a press, the card tells you outside the chat what happened. On the user's next message read the scenario (section 6) and say it is shared only when `scenario.status` is `shared`.

**In the Claude Code terminal**, where there is no card to press:

1. Read the scenario with `fa__get__fund_modeling_scenario_results` for its stored `name` and `version`. If `status` is `shared`, say so and stop. Show its figures as `results-tables.md` says if they haven't seen them.
2. Show what is about to happen and ask once:
   > **Share the Fund Modeling scenario "<name>" at version <version>?** Everyone at <firm name> with Fund Modeling access will see it and can copy it. It can't be edited after that, and this chat can't take it back.

   Use `AskUserQuestion` with options `"Share scenario"` / `"Cancel"`. Continue only on "Share scenario". Anything else: stop and say nothing was shared.
3. Call `fa__mutate__publish_fund_modeling_scenario` with `scenario_name` and `expected_version` from that read, exactly as `commands.md` shows. Carta may ask the user to confirm once more; show its question word for word and never answer it for them.
4. Say it is shared, and who sees it, only when the reply's `scenario.status` is `shared`.

Refusals are in section 10. After any refusal, never call the share command again for that scenario without a new read and a new confirmation.

## 8. What happens on the page, not here

There is no command to delete or rename a scenario, set a company's valuation mode, include a company in NAV, archive a company, or change its secondaries. When the user asks for one of these, say it is done on the Fund Modeling page and send them there. Don't look for a command, and don't say it is done.

Reserves and dry-powder planning, pacing and the Reports charts have no command either: they are on the page's Reserves and Reports tabs, for the scenario open there. For a reserves plan, send the user to the page and name the tab. What a scenario does to each fund's TVPI, IRR and carry is a read (section 5), not a page visit.

**Sending the user to the page**, wherever this skill does: when `companion_url` is not null and the page hasn't been opened in this conversation, open it as section 9 says; when it has been opened, say it is already open (beside the chat in Claude's browser, in its Chrome tab in Claude in Chrome) and end the reply as `open-the-page.md` says, without navigating it; when `companion_url` is null, say "on the Fund Modeling page in Carta" with no link and no offer to open it.

## 9. The page and the currency

- **Open the page beside the chat** once per conversation: on the first write reply that carries a top-level `next_step`, the first time the welcome or starters card is about to be shown (section 2), or the first time section 8 sends the user to the page, whichever comes first, in the same turn; after that only when the user asks to see it. The write reply's `companion_url` already carries `?scenario=<uuid>`, so the page opens on that scenario: open that address exactly, never one you built. When the user later asks to see another scenario, open that scenario's `companion_url` or `page_url`. For the welcome and starters cards there is no scenario yet, so open the list reply's `home_url`. A page opened on `home_url` has no scenario open: the first later reply that carries a scenario's `companion_url` (the read on the user's next message after a card created or opened it, or a write's `next_step`) navigates the page tab to it, once. A card's own Open buttons (Open the scenario, Open Fund Modeling) open the user's default browser, which is no substitute. Follow `${CLAUDE_PLUGIN_ROOT}/skills/carta-fund-modeling/references/open-the-page.md` (this skill's own `references/`; do not search for it); it also says how each reply ends. Never build the address yourself. When `companion_url` is null, say nothing about a page except as section 8 says.
- Write every amount in its **fund's currency** (`results.funds[].currency`, a company's `currency`). Never assume one, never default to USD, and never put a `$` on a number the reply gives in another currency.
- **Never add amounts across funds or companies in different currencies.** Show one table per fund. A company held in funds of different currencies has no single currency: show its `by_fund` rows, not a total.

## 10. When a call fails

| Reply | Do |
|---|---|
| `plan_stale` (the scenario changed since your last read) | Re-read with `fa__get__fund_modeling_scenario_results`, tell the user it changed (on a card, in the page or by another request) and what, and re-apply the edit once if it still makes sense. At most one retry. For a share, never reuse the old yes: ask again at the new version (section 7) |
| `scenario_shared` | Copy the scenario (section 2) and edit the copy |
| A share refused as already shared (no error code) | Say it is already shared and nothing changed. Offer a copy |
| A share refused because the stored name isn't the one confirmed | Read the scenario again, name it as stored and ask which scenario they mean. Nothing was shared |
| A share refused because confirmation isn't available | Say it can't be shared from here right now and nothing was shared. Don't call it again for this scenario; where cards render, the summary card's Share button is the way |
| A card says it couldn't show the next card | Show that card once |
| `unknown_scenario` | List the scenarios again and ask which one |
| `unknown_company` | Find the company with `fa__list__fund_modeling_company`; a name was sent where an id belongs |
| `unknown_fund` / `unknown_copy_from` | Name the fund or scenario as the list gives it |
| `too_many_scenarios` | Say the user holds as many scenarios as the firm allows and ask which to delete on the page (section 8) |
| `no_carta_moic` | That company has no single multiple on cost (no cost, or funds of different currencies). Offer a multiple of Carta's mark instead |
| `invalid_argument` or another validation error | Read the message back as a question about that value. Don't guess a fix |
| 403 or `role_required` | As in Preflight: no access at that firm. Name the firm and stop |
| Not enabled for this user | As in Preflight: Fund Modeling isn't turned on for them. Stop |

## 11. Never

- Calculate a result yourself (a TVPI, an IRR, carry, a value, a total).
- Add amounts across funds or companies in different currencies, or write a number in a currency the reply didn't give.
- Say a scenario was saved, changed, shared or deleted unless the reply says so.
- Call `set_context`.
- Fall back to another skill, a spreadsheet or a scenario worked out in chat when the commands aren't available.
- Send a company's name where an id belongs, or pick between companies that share a name.
- Edit a shared scenario instead of copying it.
- Write a fund figure, from this reply or an earlier one, while the latest `results.unsupported` names a company, even to say it is out of date.
- Ask about a value the user already gave.
- Write a card's figures as a chat table or plain-text questions where cards render.
- Show a card again that a button already moved on from, create a scenario for what the user does on a new-scenario edit card, or send a change a card already saved.
- Call `fa__mutate__fund_modeling_scenario` or `fa__create__fund_modeling_scenario` for a description sent from the edit card.
- Propose a change for `{"selected": true}` when the card says no company is selected, or write an explanation into `left_out`.
- Call `fa__mutate__publish_fund_modeling_scenario` where the summary card rendered, or try the command behind the card's Share button.
- Share a scenario without the user's own Share press (where cards render) or their yes to the confirmation (in the terminal).
