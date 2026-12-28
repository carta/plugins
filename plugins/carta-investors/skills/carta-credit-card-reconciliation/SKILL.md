---
name: carta-credit-card-reconciliation
description: >-
  Open a fund's Credit Card Companion page in Claude Desktop's browser pane, beside the
  chat; list or summarize its credit card transactions; stage, discard or book a split
  across funds/accounts for one. Use when the user pastes a companion link
  (/investors/firm/{firm id}/portfolio/credit-card-companion/{fund uuid}), or says "open
  the credit card companion", "show me [fund]'s card transactions", "what's pending on the
  credit card companion", "which transactions still need an account", "code this
  transaction to [account]", "split this across [funds]", "discard that split", "book that
  split", "post this to the ledger", "reconcile [fund]'s credit card", "review [fund]'s
  card spend", "categorize this month's card charges", "help me code some card
  transactions", "go through the card transactions that still need coding", or refers to
  "this transaction" while the companion is open.
model: inherit
version: 1.0.0
allowed-tools:
  # Production
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__get_current_user
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__set_context
  - mcp__claude_ai_Carta__search_tools
  - mcp__claude_ai_Carta__view_remote_panel
  # Local / legacy fallback
  - mcp__carta__call_tool
  - mcp__carta__read_tool
  - mcp__carta__get_current_user
  - mcp__carta__list_contexts
  - mcp__carta__set_context
  - mcp__carta__search_tools
  - mcp__carta__view_remote_panel
  # Cowork
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__get_current_user
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__set_context
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__search_tools
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__view_remote_panel
  # In-app browser, as references/gate-in-app-browser.md detects it. Claude Desktop exposes
  # Claude_Browser under either prefix: the remote-devices one when the session runs in the
  # cloud linked to the person's computer (as in Cowork). Claude in Chrome ships under two
  # server names depending on the host.
  - mcp__Claude_Browser__preview_start
  - mcp__Claude_Browser__tabs_context
  - mcp__Claude_Browser__tabs_create
  - mcp__Claude_Browser__navigate
  - mcp__remote-devices__Claude_Browser__preview_start
  - mcp__remote-devices__Claude_Browser__tabs_context
  - mcp__remote-devices__Claude_Browser__tabs_create
  - mcp__remote-devices__Claude_Browser__navigate
  - enable__mcp__remote-devices__Claude_Browser
  - mcp__Claude_in_Chrome__tabs_context_mcp
  - mcp__Claude_in_Chrome__tabs_create_mcp
  - mcp__Claude_in_Chrome__navigate
  - mcp__claude-in-chrome__tabs_context_mcp
  - mcp__claude-in-chrome__tabs_create_mcp
  - mcp__claude-in-chrome__navigate
  - mcp__ccd_view__show_pane
  - Read
  - ToolSearch
  - AskUserQuestion
---

<!-- carta:plugin-version -->
<carta-plugin>carta-investors:7.121.19</carta-plugin>

> **If this plugin's files can't be found:** a path that still shows an unreplaced `${…}` variable, or a "not found" when you read one of this skill's files, means the skill loaded before this session's computer link was ready. Invoke this skill once more with the Skill tool. If it's still unreplaced, tell the user Carta's plugin files aren't available in this session yet (link your computer, then ask again) and stop. Don't search the disk for them.

## Say this first, verbatim, before any tool call

When this skill engages, output this paragraph as the first thing in the reply, as plain text
with no quote prefix and no preface, before any tool call. Then continue with the user's request
(a fund or link they already gave, or ask which fund to start with). Say it once per conversation.

Welcome to Carta Credit Card Reconciliation. This skill opens the page beside the chat, so you can categorize and allocate synced credit card transactions in Carta. Tell Claude how to code a transaction, or how to allocate it across entities, and it stages the transaction as "Awaiting approval" on the page. Once transactions are finalized, they can stay staged for further review or, when you approve, be booked as a journal entry in Carta. This can be handled per transaction or in bulk across multiple transactions at a time.

# Credit Card Companion

The companion page shows a fund's credit card transactions and every split Claude has staged,
labeled "Awaiting approval." This skill's own writes all happen from chat: staging (step 6)
and discarding (step 7) only change the recommendation; booking (step 8) is the one write
that posts a journal entry to the ledger.

## Commands this skill uses

Every one of these is live, booking included. Call the one a step names — don't
`search_tools` for any of them, and never tell the GP something can't be done from chat when
a command below does it.

| Command | What it does | Arguments | Step |
|---|---|---|---|
| `fa:list:entities` | The active firm's entities (ManCo, funds, SPVs…), each with its integer `id` and its `uuid` | `entity_types`, `search`; the firm comes from `set_context` | 1, 6, 8 |
| `fa:list:fund` | The same rows as `fa:list:entities`, for a firm named by uuid. **Carta staff only** — a GP is refused it | `firm_uuid`, `entity_type`, `search` | step 1's fallback, wherever in the run it applies |
| `fa:get:companion-focus` | Which entity's companion page is open beside the chat | none; needs an active firm | 1 |
| `fa:list:credit-txn` | One page of an entity's card transactions | `fund_uuid`, `page`, `page_size` | 2 |
| `fa:list:credit-txn-account-option` | The accounts in an entity's chart whose name matches the GP's words | `fund_uuid`, `search` | 6 |
| `fa:list:credit-txn-other-entity-account-option` | Accounts other entities of the firm use that this entity hasn't turned on | `fund_uuid`, `search` | 6 |
| `fa:mutate:enable-credit-txn-account` | Turns one of those accounts on for an entity. Firm administrators only | `fund_uuid`, `account_type` | 6 |
| `fa:list:reporting-tag-category` | The firm's reporting tag categories, each with its tags and their ids; empty when the firm uses none | `firm_uuid` | 6 |
| `fa:mutate:stage-credit-txn-recommendation` | Stages a split on one or more transactions | `fund_uuid`, `recommendations` | 6 |
| `fa:delete:credit-txn-recommendation` | Discards staged splits | `fund_uuid`, `credit_txn_uuids` | 7 |
| `fa:get:credit-txn-recommendation` | Reads what is staged, with its `version` | `fund_uuid`, `credit_txn_uuids` | 8 |
| `fa:mutate:book-credit-txn-recommendation` | Books staged splits as posted journal entries | `fund_uuid`, `recommendations` | 8 |
| `fa:list:firm-asset-group` | An issuer's cost basis and value per fund holding it | `firm_uuid`, `search` | Pro-rata splits |
| `fa:compute:credit-txn-allocation` | Computes an exact, rounded pro-rata (or mixed fixed/pro-rata) split across funds | `fund_uuid`, `credit_txn_uuid`, `pieces` | Pro-rata splits |

The credit-txn commands call the entity `fund_uuid` whatever kind it is: a ManCo's uuid goes
there too.

**Carta MCP only — never the Carta CLI, a shell command, or another skill.** The GP using
this skill has no Carta CLI; it is a staff tool this session may happen to carry, not
something available to them. Every read and write this skill makes goes through the Carta
MCP tools, `fa:` commands and browser-pane tools named below — the full set this skill
needs. When one refuses, errors, or lacks something this skill needs, handle it as that
step says; where the step says nothing, report it to the GP and stop.

- **Never run a `carta` CLI command**, or any other shell/Bash command, to work around a
  gap — even when one is available in this session.
- **Never invoke another skill** (staff tools such as a fund-admin expense or allocation
  skill included) to compute something this skill can't — that pulls in tooling (often the
  Carta CLI itself) this skill's GP was never meant to reach, even indirectly.
- **When the GP asks for a pro-rata split** (by commitments, LP commitments, LP count,
  invested capital, an issuer or asset group's cost basis, or explicit weights) — see
  "Pro-rata splits" below. **Never sum, estimate, or compute a share yourself**: the command
  there does every figure and every rounding decision.
- **When the GP asks for a split by some other figure this skill has no command for**, don't
  assume nothing exists: search for one first (see "Find a command this skill doesn't name"
  below) before telling the GP you can't help. Only once that search turns up nothing
  workable, say plainly this skill can't compute the split and ask the GP for the amount or
  percentage to use on each piece directly. This is the same "never invent a split" rule in
  step 6: compute only from figures a command returned or the GP gave you, never a guess.

### Find a command this skill doesn't name

A command this skill doesn't document can still exist. When the GP's ask needs data with no
step below for it and no basis the "Pro-rata splits" section covers — cap table, portfolio
holdings, anything outside the credit-txn commands below — call `search_tools` with a short,
specific query (e.g. "fund cap table") before telling the GP you can't help, and try the most
relevant read-only result it returns. This is the one exception to "never call `search_tools`"
in step 0, which is about picking a Carta server, not about what this covers.

**A result with `document_returned: true`** means the response was too large to read in
this skill — it has no tool to fetch `document_url`. Re-call the same command with a
narrower `search` instead of reasoning from the stub. If it still spills, tell the GP the
result was too large to read here and ask them to narrow it (a more specific issuer name,
for instance); never fetch the URL.

### Pro-rata splits

`fa:compute:credit-txn-allocation` computes an exact, deterministic split server-side —
every weight, every rounding decision, and the cent tie-out are the command's, never this
skill's. Use it for every pro-rata request in place of step 6.2's manual line-building;
step 6.1's account resolution still applies (2 below) — see 4 below for when its
related-fund chart check runs on this path.

1. **Resolve what the split is weighted by — name exactly one `basis`, never default:**
   - **An issuer or asset group named** ("prorata based on cost basis of ... BetaHex Series
     Seed"): `basis: "issuer_cost_basis"`. Call `fa:list:firm-asset-group` with `search` set
     to the issuer name only — drop round or asset-group words, since `search` matches
     issuer names, not asset-group names. Match the GP's issuer words, ignoring case,
     against each result row's `name`. One match → that row's `id` is `issuer_id`. Several →
     ask with `AskUserQuestion`. None → say the firm has no issuer by that name and ask what
     to use instead. If the GP also named a round or asset group (e.g. "Series Seed"), match
     those words against that issuer's own `asset_groups_with_metrics[].name` and pass the
     matching entries' `id`s as `asset_group_ids` **together with** `issuer_id` — never
     `asset_group_ids` alone, and never guess which asset group without a name match; no
     match → ask with `AskUserQuestion`, listing the issuer's asset-group names. Omit
     `fund_ids` to let every fund in the firm holding what you named be included
     automatically; pass the named funds explicitly only when the GP also named them.
   - **Cost basis named with no issuer or asset group** ("prorata by cost basis" alone, or by
     "cost basis of Fund I, Fund II and Fund III" with no issuer in it): `issuer_cost_basis`
     always needs an issuer — ask with `AskUserQuestion` which issuer to use (and, optionally,
     which of its asset groups) before doing anything else. Naming funds without an issuer is
     not enough; the command refuses an `issuer_cost_basis` piece with no `issuer_id`.
   - **Commitments named** ("prorata by commitment"): confirm with `AskUserQuestion` whether
     GP commitments should count too (`basis: "commitment"`) or only LP/member commitments
     (`basis: "lp_commitment"`) — never assume one.
   - **LP count or invested capital named**: `basis: "lp_count"` or
     `basis: "invested_capital"`; no further confirmation needed.
   - **The GP gives the weights directly** ("60/40 between Fund 3 and Fund 1"): `basis:
     "weights"` with those figures — still goes through the command so the amounts are
     rounded and tied out the same way as every other basis, never hand-computed.
   - **Funds named with no basis word at all** ("prorata to Fund 3 and Fund 1"): resolve each
     named fund by the step 1 entity-lookup rule for `fund_ids`, then ask with
     `AskUserQuestion` which basis to split them by — offer commitments (GP-included and
     LP-only as two separate choices), LP count, and invested capital. Never pick one
     yourself.
2. **Resolve every piece's account, then build the transaction's `pieces`**: a pro-rata
   piece needs `account_type`/`sub_account_code` exactly as step 6.1 resolves it for a fixed
   piece — from the GP's wording or, failing that, `accounting_category` (marked defaulted
   the same way), never guessed beyond that (step 6.1's related-fund chart check runs later,
   in step 4, once the actual fund set is known — see there, not here). Build one piece per fixed share (`percent`,
   `amount`, or `remainder`) with its resolved account, and one piece per pro-rata share with
   the `pro_rata` spec from step 1 above (`basis`, plus `fund_ids`, `issuer_id`/
   `asset_group_ids`, or `weights`) and its own resolved account. Every piece needs exactly
   one of `percent`, `amount`, or `remainder` set, pro-rata pieces included: a pro-rata piece
   that covers the whole split, with no fixed piece alongside it, still needs
   `remainder: true` next to its `pro_rata` spec, or the command refuses it.
3. **Call the command:**

   ```
   call_tool
     name: "fa:compute:credit-txn-allocation"
     arguments: {"fund_uuid": "<fund_uuid>", "credit_txn_uuid": "<uuid from step 5>", "pieces": [...]}
     _instrumentation_v2: {"surface": "code-desktop"}
   ```

   A refusal — pieces not summing to the full amount, a zero basis, fewer than two funds in a
   pro-rata piece, a duplicate fund, mixed currencies, an unknown issuer or asset group, or a
   sub-account not under its account — means the split as asked can't be computed: report it
   to the GP and ask what to change. Never retry by inventing a workaround.
4. **Run step 6.1's related-fund chart check** on every fund `basis_detail` names, using
   each piece's resolved account, before staging. Each entry carries its own
   `fund_name` and `fund_uuid` — use them directly for the check and to show the GP the
   fund. Only when an entry's `fund_name` or `fund_uuid` is null (an older fund-admin), map
   that entry's `fund_id` to the `fa:list:entities` row with that same `id` instead, and use
   that row's `name`/`uuid`. A fund that lacks an account stays an option: ask the GP for
   a replacement as step 6.1's check says, once per fund and missing account (a fund can
   sit on several returned lines, one per piece, each with its own account). The GP's pick
   for "fund F lacks account X" goes only on F's returned lines that carry X (5 below); F's
   other lines and the other funds keep theirs. Re-run step 3 only when the GP chose to
   leave a fund out (explicit `fund_ids` excluding it); never drop a line the command
   returned yourself.
   **Show the GP `basis_detail`** — each fund's name, weight, its source, and its resulting
   amount, in its own currency, never assumed USD — then stage without asking again, as
   step 6.3 does, using the response's `lines` as the split to stage.
5. **Once the basis, account and funds are settled**, pass the response's `lines` to
   `fa:mutate:stage-credit-txn-recommendation` — step 6.4's call, with these `lines` in
   place of hand-built ones, keeping every value (`account_type`, `sub_account_code`,
   `amount`, `vendor_id`, `interest_id`, `related_entity_id`, `description`) exactly as the
   command returned it. Two exceptions: an account the GP picked in 4 above for "fund F
   lacks account X" replaces `account_type` (and `sub_account_code`, set to the picked
   sub-account's or null) on every returned line whose `related_entity_id` is F and whose
   account is X, and on no other line; and
   `reporting_tag_ids`: when the GP named a reporting tag, step 6.1 resolved its id, and it
   goes on **every** returned line (the command carries no tag); otherwise keep it as
   returned. Never edit an amount or fund the command returned, or an account beyond the
   per-fund replacement above.

## 0. Pick one Carta server, and use only it

The session can carry several Carta MCP servers — sandbox, production and others — and each
serves a different Carta. Pick by the environment it answers for, never by its name.

Call `get_current_user` on every Carta server the session carries, in one block; each
answers with its `environment`. One server → use it. Several, and a link was pasted → map
the link's origin to an environment with the table in
`${CLAUDE_PLUGIN_ROOT}/references/app-host.md` (the plugin's own `references/`, not this
skill's; do not search for it. Read it backwards: the row whose app base URL is the link's origin names the
environment), and use the server whose `environment` matches. Never compare `base_url` with
the link outside a `local` server: there it is the API host, not the app host. A `local`
server serves the link whose origin is its `base_url`, by that file's `local` rule. When more
than one server could serve it, ask which with `AskUserQuestion`.

**No server matches the link** → say this session isn't connected to that Carta environment,
and stop. Several, and no link → ask which environment with `AskUserQuestion`. **Never fall
back to another server on your own**, and never call `welcome` to pick a server — every
command this skill needs for its reads and writes is named below. (`search_tools` has a
separate, narrow use for data this skill doesn't name a command for; see "Find a command
this skill doesn't name" above — never use it to pick a server.)

From here, every call in the run — `get_current_user`, `list_contexts`, `set_context` and
every `fa:` command — goes to that one server.

Every `call_tool` needs `_instrumentation_v2: {"surface": "code-desktop"}` as a parameter of
the tool call itself, beside `name` and `arguments` — never inside `arguments`.

## 1. Find the fund

**A companion link was pasted** (`/investors/firm/{carta_id}/portfolio/credit-card-companion/{fund_uuid}/`):
take `fund_uuid` straight from it; skip the rest of this step. The link's firm is the firm
chosen for this run: before any entity lookup in a later step, call `list_contexts` and
`set_context` with the firm whose `carta_id` is the link's `{carta_id}`.

**Every entity lookup in the run, in any step, runs against the firm chosen for this run** —
the firm that owns `fund_uuid`: the link's firm, or the one "Resolve the firm" picks. Each
one is the call "Resolve the entity" below describes, or its `fa:list:fund` fallback once
`set_context` has failed. A lookup in a later step (another fund a split names, by name; a
line's `related_entity_id`, by `id` with the per-type probe step 1 uses for a
companion-focus `object_id` — never by putting the number in `search`, which matches names)
is a fresh call of that kind, against this firm only,
and never takes "Resolve the entity"'s other-firm retry: nothing found means that entity
isn't in this firm — say so, and ask the GP what to use instead.

**Every other path needs the active firm first:** call `list_contexts` once, before any
firm-scoped read. A name given to the skill (as its argument or in the GP's message) may
name a firm, an entity (the ManCo or another fund), both ("Acme's ManCo"), or neither —
resolve the firm first, then the entity.

### Resolve the firm

- A name was given and it names one of the account's firms, **in one of these three forms
  only** — the bare firm name; the firm name plus a bare "ManCo" / "management company" and
  nothing else ("Acme's ManCo"); or an explicit "\<entity\> at / under / for \<firm\>"
  ("Fund II at Acme Capital") — → that is the firm; `set_context` with its UUID if it isn't
  already active. If no entity was separately named (the first or second form), entity
  resolution below defaults to that firm's ManCo; an entity named alongside the firm (the
  third form) is still searched by its own name. **A name that only begins with or contains
  a firm's name** (e.g. "Acme Capital Management Co., LLC", "Acme Capital Fund II", when
  "Acme Capital" is a firm) **is an entity's own name, not a firm match** — resolve it below,
  in "Resolve the entity".
- No name was given, or the given name matches no firm → one firm is active
  (`active_firm_id`) → use it, no `set_context` needed. **Only a firm taken this way, while
  other firms exist on the account, is not the GP's explicit pick** — a firm the GP named
  (above), or picked below with `AskUserQuestion`, is. Entity resolution refers back to this
  distinction.
- Otherwise, exactly one firm exists → `set_context` with its UUID.
- Otherwise (several firms, none active) → ask which with `AskUserQuestion`. If a name was
  given and matched no firm, say plainly that no firm is named that (it may be an entity
  name instead) before asking which firm it's under. Then `set_context` with the one they
  pick.
- No firm at all → say the account has no firm, and stop.

Never guess a firm.

A firm-scoped read can still come back "No firm context set" (what `fa:list:entities` and
`fa:get:companion-focus` answer when none is active) if no firm was made active — `set_context`
with the firm chosen for this run and retry that one read, once.

`set_context` can fail ("Failed to set staff context"), as it does for Carta staff outside
production. `fa:list:entities` and `fa:get:companion-focus` both read the firm from the active
context, so when it fails: note it, treat `fa:get:companion-focus` as showing no visible
entry, and use `fa:list:fund` in place of `fa:list:entities` for every entity lookup this run
makes, in any step — the chosen firm's `firm_uuid`, and `entity_type` in place of
`entity_types`. If it's refused too, say the firm couldn't be selected, and stop.

### Resolve the entity

**A firm's credit cards are normally held by its management company (ManCo)** — so once the
firm is resolved and no entity was named, default to its ManCo rather than asking the GP
which fund they mean. A named fund or other entity is still used as named. The six valid
`entity_types` values are: `elimination`, `fund`, `gp_entity`, `management_co`, `spv`,
`syndicate_spv`. Every entity lookup is one `fa:list:entities` call against the active firm
(or its `fa:list:fund` fallback above), filtered by `search` or `entity_types` — never
unfiltered, which overflows the response on a firm with many entities:

```
call_tool
  name: "fa:list:entities"
  arguments: {"search": "<name>"}  or  {"entity_types": "<type>"}
  _instrumentation_v2: {"surface": "code-desktop"}
```

- **A name was given that is an entity's own name, not the firm's** (e.g. "Acme Fund II,"
  or "Acme Management Company, LLC" when "Acme" is the firm): `fa:list:entities` with
  `search: "<name the user gave>"`. From the results, prefer an exact name
  match (case-insensitive): one exact match → use it silently, even if partial matches also
  came back. One result with no exact match → use it. Several exact matches, or no exact
  match among multiple results → ask with `AskUserQuestion`.

  An entity is a candidate by its name alone. **Never drop or hide an entity because its
  chart of accounts lacks the account the split uses** — that is step 6.1's related-fund
  chart check, which runs after the entity is chosen and never removes it. When asking,
  put the best name match first: a name whose fund number, ignoring an entity suffix such as
  ", L.P." or ", LLC", matches the GP's as a whole word once both are in the same form (the
  digit ↔ roman numeral conversion below) ("Fund 1" → "Acme Ventures Fund I, L.P.", ahead of
  "Fund II" and "Fund III").

  **Any `search` here that finds nothing, and the name ends in a number** ("Fund 3") or **a
  roman numeral** ("Fund III"): `search` matches on a *contains*, so "Fund 3" never matches a
  fund actually named "Fund III", and "Fund III" never matches one named "Fund 3". Before
  treating that search as a no-match, retry it once with that number converted to the other
  form (digit ↔ roman numeral, I–X) and re-run the same exact-match rule above on the retry's
  results. Still no match → it's a genuine "None" for that search.

  None, **and the active firm wasn't the GP's explicit pick** (see "Resolve the firm") → the
  entity may belong to one of the account's other firms instead: say nothing by that name
  was found under the active firm, ask with `AskUserQuestion` which firm it's under (one
  option per other firm from `list_contexts`), `set_context` with the one they pick, and
  search that firm once more (the numeral retry above applies to this search too). Still no
  match there → say so and stop.

  None otherwise → say the firm has no entity by that name.

  Never guess an entity, and never retry the firm more than once.

- **No entity and no firm were named in this message** (just "this"/"this transaction," a
  reference to an already-open companion, or nothing at all): check whether the companion is
  actually open —

  ```
  call_tool
    name: "fa:get:companion-focus"
    arguments: {}
    _instrumentation_v2: {"surface": "code-desktop"}
  ```

  Collect every entry with `page` = `credit_card_companion` and `visible` = `true`; each
  `object_id` is a fund's **integer id**, not its uuid — this only tells you which fund's
  companion page is open, never which transaction row, so a specific transaction still needs
  step 5.

  For each visible entry, resolve its `object_id` to an entity row by calling
  `fa:list:entities` once per entity type in this order — `management_co`, `fund`, then the
  remaining valid types listed above — with `entity_types: "<type>"`, until a row's `id`
  matches. Stop as soon as a type yields a match; skip remaining types. If no type yields a match
  for an entry, report it and stop.

  - **No visible entry** → fall through to the ManCo default below.
  - **Exactly one visible entry** → use the resolved fund row.
  - **Several visible entries** (the companion can be open on more than one fund entity,
    including a fund as well as a ManCo) → ask the GP with `AskUserQuestion` which one they
    mean, one option per resolved entity, and use the one they pick. Never guess which open
    page "this" refers to.

- **Otherwise** (a firm was named in this message, or companion-focus above showed no
  visible entry): default to the firm's ManCo — `fa:list:entities` with
  `entity_types: "management_co"`. One ManCo → use it, without asking which fund. Several ManCos → ask with
  `AskUserQuestion`, one option per entity. None → say the firm has no management company
  entity on Carta, and stop.

## 2. Read every one of the fund's transactions

```
call_tool
  name: "fa:list:credit-txn"
  arguments: {"fund_uuid": "<fund_uuid>", "page": 1, "page_size": 30}
  _instrumentation_v2: {"surface": "code-desktop"}
```

If the call fails with `retryable: false` and the message says the Credit Card Companion
isn't turned on for this fund's firm — tell the GP it isn't enabled for their firm, that
retrying won't help, and stop.

**Read the first response's `next_step` before anything else.** When it tells you to call a
view tool (`view_remote_panel`), call it exactly as written, in this turn, without asking: the
credit card panel opens beside the chat and is the page. Call it once, on the first page only.

Keep calling with `page` + 1 (same `fund_uuid`, same `page_size`) while the last response's
`has_next` is true, and keep every row from every page. **One page is never the whole
fund** — rows come newest first, so the rows a single page leaves out are the *older*
unreconciled and staged ones, the ones most likely to still need attention. Read every page
before reporting totals (step 4), answering any question about all of the fund's
transactions, identifying a transaction by name or amount (step 5), or saying a named
transaction isn't there.

Each row has `status`: `unreconciled` (nothing staged yet), `pending_in_chat` (a split is
staged — `draft.lines` show fund/account/amount; the page labels it "Awaiting approval", so
call it that to the GP), or `reconciled` (`journal.lines` show what
was booked, `journal.url` links the entry). `accounting_category` is the account a reconciliation rule or Plaid category suggests;
null once reconciled.

## 3. Open the page

**When step 2's `view_remote_panel` call succeeded, the panel is open: skip the rest of this
step** and go to step 4. Otherwise (no `next_step` named it, or the call failed), open the
page below.

Open the page in the same turn, without waiting to be asked. The address is `companion_url`
from the transactions read, or the pasted link's own origin plus
`/investors/firm/{carta_id}/portfolio/credit-card-companion/{fund_uuid}/`.
With neither (the panel call failed and the read carried no `companion_url`), don't open
anything: skip the rest of this step and end the reply with one line, "The Credit Card
Companion panel couldn't open; ask me to try again." No link.

**Find the browser, once per conversation.** Read
`${CLAUDE_PLUGIN_ROOT}/references/gate-in-app-browser.md` (the plugin's own `references/`, not
this skill's; do not search for it) and follow it to set `browser_family`. When it is
`claude_browser`, run one more ToolSearch, with the prefix that answered the gate:

```
ToolSearch(query: "select:mcp__Claude_Browser__preview_start,mcp__remote-devices__Claude_Browser__preview_start,mcp__ccd_view__show_pane")
```

`show_pane` exists only in the Code tab; a regular chat or Cowork has `preview_start` alone.

**Open it and show it, in one step.** Never read the page back: the transactions read already
has everything step 4 reports, and Claude may be refused reading a Carta site it can still
show.

- `claude_browser`, first open: call `preview_start` with the address. It opens the pane; its
  `tabId` is the page tab. With no `preview_start`, call
  `tabs_context` once and `navigate` the tab already on this fund's credit card companion,
  else the active tab, else (no tab, or the pane isn't open yet) `navigate` straight to the
  address. `navigate` alone loads the page into a collapsed pane.
- `claude_browser`, either way: when you have `mcp__ccd_view__show_pane`, call it with
  `{"pane": "preview"}` right after, so the pane is in view even if the GP had collapsed it.
  With no `show_pane` (a regular chat or Cowork), the pane may stay hidden, however the page
  opened.
- `claude_in_chrome`: `tabs_context_mcp`, then `tabs_create_mcp`, then `navigate` that new tab.
  Never navigate a Chrome tab you did not open in this conversation.
- `none`: don't open anything.

Keep the page tab's `tabId` and `navigate` it for any later open in this conversation.

When the open (`preview_start` or `navigate`) lands on a `login.` address, ask the GP to sign in to Carta in that pane or tab
once; the page loads after they do, and the sign-in is kept for later sessions. Carta staff
sign-in isn't allowed in Claude's browser, so tell a staff tester to use a non-staff account.

When an open fails:
- **"blocked by your organization's policy" or "site policy check is unavailable"** → don't
  retry; `browser_family` is `none` for the rest of the conversation.
- **Any other error in Claude's browser** → call `tabs_context` once and `navigate` the same
  address once more. When that fails too, `browser_family` is `none`. In Claude in Chrome,
  make one attempt.
- Never try another browser tool, and don't mention the failure unless the GP asks why the
  page didn't open.

The page refreshes itself, so never reload it after a stage, discard or booking.

## 4. Report

A few lines, counted across **every page read in step 2**: how many transactions, how many
are unreconciled, how many are awaiting approval (`pending_in_chat`) and how many are
reconciled. Name a staged split's fund/account breakdown when there's only one or the user
asked about a specific transaction.

End the reply that opened the page with one way back to it:
- the panel (step 2's `view_remote_panel` call succeeded): one line, "The Credit Card
  Companion is open beside the chat." No link and no keyboard shortcut.
- `claude_browser`: no link. With no `show_pane`, make the reply's first line "Press
  Cmd+Shift+B (Ctrl+Shift+B on Windows) to see the Credit Card Companion page.", before
  anything else, and end without the closing line. With `show_pane`, end with one line: "The
  Credit Card Companion page is open beside the chat. Cmd+Shift+B (Ctrl+Shift+B on Windows)
  shows the pane if it is hidden."
- `claude_in_chrome`: say the page is open in a Chrome tab, and end with
  `[Open the Credit Card Companion page](<companion_url>)`.
- `none`: end with that same link. It is the page for the rest of the conversation.

Whenever you list transactions, number them with a `#` column (1, 2, 3… in the order shown),
labeled by their step 5 label; step 5 resolves a number the GP gives later ("txn 2").

Close by saying what the GP can do from here: ask you to stage a split on a transaction —
you'll show the lines and ask whether to book it right after.

## 5. Identify the transaction a write is for

Steps 6, 7 and 8 write against one specific transaction's `credit_txn_uuid`. Nothing in
step 1 gives you that — a companion-focus entry's `object_id` is the fund, not a selected
row — so resolve it here before any of them writes anything. Once resolved, its **step 5
label** is `<name> · <effective_date> · <amount>` — steps 6, 7 and 8 use that exact label in
what they show the GP.

- The GP gave row numbers ("txn 1, 2 and 3") → the rows with those `#` numbers in the latest
  list you showed (step 4). No list shown yet, or a number past its end → show the numbered
  list and ask which they mean.
- The GP named identifying details (an amount, a vendor/name, a date) that match **exactly
  one** row across every page read in step 2 → use that row.
- Otherwise → ask with `AskUserQuestion`: one option per candidate row, labeled with the step
  5 label. Cap at four options; with more plausible candidates, ask the GP to narrow it (a
  vendor, a date, an amount) rather than listing them all.
- **Never guess** which row "this transaction" means from nothing to narrow it by.

## 6. Stage a split

Only when the GP names how a transaction should be coded — which fund(s), how much on each
when there are several pieces. **Never invent a split**: this skill never guesses an amount
or a fund the GP didn't give it. The account is the one piece it resolves without asking when
the GP left it out — see 1 below for when `accounting_category` decides it.

**A pro-rata request** ("prorata", "pro-rata", "split by commitments/cost basis/...") follows
"Pro-rata splits" above, which replaces step 6.2's manual line-building only — 1 below still
resolves each piece's account (the pro-rata section's own 2 covers how).

- **Several transactions coded the same way** ("txn 1, 2 and 3 to travel"): resolve the
  account once, build each transaction's lines, show them all in one summary (3 below),
  and stage them in one call — one `recommendations` entry per transaction.
- **A row with a positive amount** is money back on the card — a payment of the card's
  balance (often named like "AUTOMATIC PAYMENT") or a refund — not a purchase. Before staging
  one, say what it looks like and ask the GP to confirm they mean to code it to the account
  they named. A row with a negative amount is an ordinary spend and needs no such
  confirmation.

1. Resolve each piece's account before building its line. **When the GP named the account
   in words, search for it — never ask the GP for an account number first.**
   - The GP gave the chart-of-accounts number directly (e.g. "account 6130") → that is
     `account_type`; skip the lookup below.
   - The GP named the account in words (e.g. "code this to Software") → call
     `fa:list:credit-txn-account-option` with that wording as `search`:

     ```
     call_tool
       name: "fa:list:credit-txn-account-option"
       arguments: {"fund_uuid": "<fund_uuid>", "search": "<the GP's wording>"}
       _instrumentation_v2: {"surface": "code-desktop"}
     ```

     The command matches on a *contains*, so it can return more than the GP meant — find
     the candidates from its results this way:
     - Every account name and every sub-account name that **equals** the GP's wording
       (case-insensitive) is an exact match. One exact match → that is the answer; use it
       even if other, partial matches came back alongside it. Two or more exact matches →
       those exact matches, and only those, are the candidates for the rule below.
     - No exact match → every matching account name and every matching sub-account name is
       its own candidate instead (an account whose own name partially matches and that
       also has a partially matching sub-account is **two** candidates, not one).
     - A GP who asks for accounts from other entities, or for one this entity doesn't have, gets
       "Another entity's account" below, whatever this search returned.
     - From the candidates found above: exactly one → use it. Two to four → ask with
       `AskUserQuestion`, one option per candidate, labeled with its name and account
       number; cap at four options, and with more candidates, tell the GP how many
       accounts match and ask for more specific wording or the account number, then search
       again, rather than listing them all. Zero → follow "Another entity's account" below.
     - Whichever candidate is used, its `account_type` is the line's `account_type`; if it
       was a sub-account, that sub-account's `formatted_number` is also the line's
       `sub_account_code`. **Never guess an account_type from the wording alone.**
   - **The GP named no account for a piece**: default to the transaction's own
     `accounting_category` (step 2) instead of asking — resolve it exactly like GP-named
     wording above, with the same `fa:list:credit-txn-account-option` call and
     exact-match/candidate rules. One unambiguous result → use it silently and just name the
     account you used when you report the staged split (5 below); never ask the GP to
     confirm a single suggestion — `AskUserQuestion` needs two or more options, so there's
     nothing to ask about one. Two to four candidates → ask with `AskUserQuestion` among
     them, same as above; more than four → ask the GP to narrow it, same as above. **Mark a
     piece resolved this way as defaulted, not GP-named** — 5 below treats it differently.
   - **`accounting_category` is null** (a reconciled row always has none; an unreconciled
     one can too, e.g. an "AUTOMATIC PAYMENT" row with nothing to suggest), **or the GP
     explicitly asks you to suggest something else** (e.g. "what account should this be?"):
     `fa:list:credit-txn-account-option` requires `search` — there's no call that lists a
     fund's whole chart at once. Search a few likely category words drawn from the vendor or
     memo (e.g. "Travel", "Office", "Other", "Misc") and show the GP the best two to four
     matches across those searches, each with its name and account number so they're easy to
     tell apart; include an option for the GP to just name the account themselves.
   - **The GP says a piece is for another fund** ("on behalf of Fund II", "allocate to Fund
     II", "intercompany to Fund II"): that piece is a line on the account the GP named, with
     `related_entity_id` set to that fund's integer `id` — find it with step 1's entity
     lookup, searching the fund's name and picking among the results by "Resolve the
     entity"'s exact-match rules. Booking adds the Due From / Due To lines between the two
     entities itself, so never ask the GP for an intercompany or due-to account. If step 1
     took the fund from a pasted link, it set no firm: first take the firm whose `carta_id`
     is the link's from `list_contexts` and make it the active firm, then search under it.
     Search only the active firm: no match → say the firm has no entity by that name;
     never switch firms in the middle of a split.
   - **A line's `related_entity_id` names a different fund**: that fund keeps its own chart
     of accounts, which can differ from the primary fund's — the lookup above only checked
     the primary `fund_uuid`. Before staging the split (3 below), call
     `fa:list:credit-txn-account-option` again with that related fund's `fund_uuid` (the
     `uuid` on its row, found by the step 1 entity-lookup rule) and the
     same wording, to confirm the account exists there too. `search` matches names only, so
     when the GP gave a number instead, call `fa:list:credit-txn-other-entity-account-option`
     for that fund without `search`: a result with that `account_type` means the fund lacks
     it, and none means carry on. It doesn't have it →
     the fund stays in the split; a missing account never rules a fund out. Tell the GP the
     fund is there and can take its share, but needs an account from its own chart or one
     turned on for it. Search that fund's chart with the same wording (none when the GP gave a
     number), then a few category words from the vendor or memo (as for a null
     `accounting_category` above). The line books only on that fund
     (the card's entity books just the Due From), so suggest for that fund alone —
     never filtered by the card entity's chart or any other fund's. Each fund's line can
     take a different account. Ask once per fund and missing account (a fund on two lines
     with different accounts can lack only one of them), with `AskUserQuestion` and at most
     four options: leaving the fund out, plus up to three best matches. Draw those matches
     from that fund's chart and, only when the GP named the account (not one defaulted from
     `accounting_category`), from `fa:list:credit-txn-other-entity-account-option`, called for
     that fund as "Another entity's account" 1 says (with the same wording, or filtered by
     `account_type` when the GP gave a number): rank every account the two return together and
     keep the best three, whichever list each came from. Label one from the fund's chart with its
     name and account number, and one from the other-entity lookup
     "Turn on <name> (<account_type>)", described as in "Another entity's account" 3. On a
     turn-on pick, follow "Another entity's account" 4 and 5 with that fund's `fund_uuid`.
     The pick goes only on that fund's lines that carry the missing account. Never silently
     substitute an account. Skipping this check still fails, just later: the stage call in 4
     enforces it per fund and refuses the whole batch with "Account type ... not enabled for
     this fund".
   - **The GP names a reporting tag** ("tag it Marketing", "Department: Sales"): call
     `fa:list:reporting-tag-category` for the firm (the active firm's `firm_uuid`). Reuse the
     answer only while the chosen firm stays the same; look it up again after the firm
     changes, since tag ids and the "no tags" verdict belong to one firm:

     ```
     call_tool
       name: "fa:list:reporting-tag-category"
       arguments: {"firm_uuid": "<firm_uuid>"}
       _instrumentation_v2: {"surface": "code-desktop"}
     ```

     Match the GP's wording to a tag `name` (and to its category `name` when they gave one),
     case-insensitively, with the same rule as accounts: one exact match → its `id` goes in
     `reporting_tag_ids` on each line it applies to (every returned line, on a pro-rata
     split); two to four candidates → ask with `AskUserQuestion`, one option per candidate
     labeled "Category: Tag"; more than four, or none → say so and ask for other wording. **Never guess an id** and never use one that is not in this
     list. A line takes at most one tag per category: ask which one when the GP names two
     from the same category. **`results` empty** means the firm does not use reporting tags:
     tell the GP so, stage the split without `reporting_tag_ids`, and never offer or mention
     tags for that firm to a GP who did not ask.
2. Build one line per piece of the split the GP described: `account_type` (resolved
   above), `amount` (a positive debit amount — the lines sum to the transaction's absolute
   amount, not its signed value; Carta posts the opposite, card/payable side of the entry
   itself, so a negative amount meant as a credit is refused as "Credits exceed debits"),
   and, when the GP named them, `sub_account_code` (resolved above, or given directly),
   `vendor_id`, `interest_id`, `related_entity_id` (another fund of the firm this line is
   booked for — that fund's **integer `id`**, found by name by the step 1 entity-lookup
   rule, never its `fund_uuid`; sending the uuid there is refused as a validation
   error), `description`,
   `reporting_tag_ids` (resolved above; leave it out unless the GP named a tag). One piece
   with no amount named takes the transaction's whole absolute amount; several pieces with
   no amounts → ask how much goes on each.
3. Once the transaction, account, funds and amounts are all settled, stage without asking
   the GP to confirm: staging only writes a recommendation, and booking (step 8) is the
   confirmed write. Ask only for what is missing. Staging replaces any split already staged
   on that transaction, so say so when one exists.
4. Stage:

   ```
   call_tool
     name: "fa:mutate:stage-credit-txn-recommendation"
     arguments: {"fund_uuid": "<fund_uuid>", "recommendations": [{"credit_txn_uuid": "<uuid from step 5>", "lines": [...]}]}
     _instrumentation_v2: {"surface": "code-desktop"}
   ```

   All or nothing across every transaction in the call — one bad line refuses the whole
   request. A `related_entity_not_accessible` refusal means a line named a fund outside this
   firm; a conflict means the transaction is already booked and can't be re-staged. "Account
   type ... not enabled for this fund" on an account the GP named → "Another entity's
   account". Report any other refusal and its fix; never retry with a different fund to work
   around it.
5. Staging is not booking: nothing has posted to the ledger yet. Never guess at whether a
   later write will succeed (an account "existing in both funds' charts" says nothing about
   whether booking will be refused) — let the booking call in step 8 speak for itself.

   In this same turn, before stopping, show a preview of the journal entry: each staged line
   as a debit (fund, account, amount, in its currency, never assumed USD, and its reporting
   tags as "Category: Tag"), plus one line naming what Carta adds automatically and gives no amount for here: the offsetting
   card/payable entry, and, for any line with `related_entity_id`, the Due From / Due To
   entries between the two funds. Say plainly that booking posts to the ledger and can't be
   undone from chat.

   **The GP already said "book" or "post" in this same request** ("book txn 1, 2 and 3 to
   travel") **and named the account for every piece** (none was defaulted in 1): their own
   word is the confirmation — skip the question below and continue straight into step 8,
   starting at 8.1.

   **Otherwise** — the GP hasn't said "book" yet, or any piece's account was defaulted
   from `accounting_category`: ask with `AskUserQuestion`:
   - **"Book it now"** — continue straight into step 8, starting at 8.1 (read the version
     back fresh — the stage call above may not carry it).
   - **"Leave it staged"** — say nothing has posted; the GP can change (step 6), book, or
     discard it later.
   - **"Discard it"** — go straight into step 7.2 (skip 7.1's own confirmation: this
     question already was one).

### Another entity's account

By default a line takes only an account its entity already has. Look at other entities' accounts
only when the search in 6.1 found none, the GP asks to see them or names an account this entity
doesn't have, or staging refused their account as not enabled. Never for a lookup of
`accounting_category`: there, tell the GP nothing matches and ask what to use.

1. Call it for the entity that books the line, with the GP's wording as `search` (omit `search`
   when they asked to browse). When the GP gave a number rather than a name, omit `search` and
   take only the result whose `account_type` equals that number; no such result → 2.

   ```
   call_tool
     name: "fa:list:credit-txn-other-entity-account-option"
     arguments: {"fund_uuid": "<fund_uuid>", "search": "<the GP's wording>"}
     _instrumentation_v2: {"surface": "code-desktop"}
   ```

2. No results → say no account matching that wording is on this entity or available from
   another, and ask what to use instead. `search` matches account names only, so if the GP may
   have named a sub-account, ask for its parent account's name and search once more.
3. With results, ask with `AskUserQuestion`, at most four options: up to three accounts, each
   labeled "Turn on <name> (<account_type>)" and described as not yet active on this entity and
   active on the `active_on_entities` names (say how many in all when `active_on_entity_count`
   is higher than the names listed), plus "Use a different account". An account whose name
   equals the GP's wording (case-insensitive) is the only one to offer, whatever else matched.
   Otherwise, with more than three results, list their names and account numbers in the reply
   (the first 20, saying how many in all), ask which one they mean, then ask this question
   about that one. Turning an account on changes the
   entity's chart of accounts, so never do it without this yes; the GP saying "book" is not one.
4. On the GP's yes:

   ```
   call_tool
     name: "fa:mutate:enable-credit-txn-account"
     arguments: {"fund_uuid": "<fund_uuid>", "account_type": <account_type from 1>}
     _instrumentation_v2: {"surface": "code-desktop"}
   ```

   This write is gated `CONFIRM`: a first call may come back `NOT RUN` with a question and a
   `_gate` to send back. Ask that question word for word with `AskUserQuestion`, then call
   again with the same arguments plus the `_gate` it names. Never answer it yourself.

   A refusal means the account was not turned on: tell the GP the reason given (only a firm
   administrator can turn one on) and ask what to use instead. Don't try another account for
   them.
5. Tell the GP the account is now on for that entity, then carry on with step 6's split. For its
   sub-accounts, search `fa:list:credit-txn-account-option` again.

## 7. Discard a staged split

Only when the GP asks to drop what's staged — never to "undo" a mistake you'd rather fix by
discarding and restaging; stage the corrected lines instead (step 6 replaces the old split in
one call). Reached from step 6.5's "Discard it" choice, start at 2: that question was 1's own
confirmation.

1. Confirm which transaction (from step 5) with `AskUserQuestion` before writing: "Discard
   the staged split on <step 5 label>?" / "Cancel".
2. On confirmation:

   ```
   call_tool
     name: "fa:delete:credit-txn-recommendation"
     arguments: {"fund_uuid": "<fund_uuid>", "credit_txn_uuids": ["<uuid from step 5>", ...]}
     _instrumentation_v2: {"surface": "code-desktop"}
   ```

   This write is gated `CONFIRM`: a first call may come back `NOT RUN` with a question and a
   `_gate` to send back. Ask that question word for word with `AskUserQuestion`, then call
   again with the same arguments plus the `_gate` it names. Never answer it yourself.
3. A transaction with nothing staged is not an error — say so rather than treating it as a
   failure. A booked recommendation can't be discarded; report that refusal as-is.
4. Report what was discarded (or that there was nothing to discard).

## 8. Book a staged split

Booking needs one approval from the GP: their own "book" or "post" (go straight through
1-3, then book at 4, with no `AskUserQuestion` of its own — 3 only shows the lines, it
doesn't ask; when that same request also stages the split, 6.5 decides whether the word is
enough), or picking "Book it now" at step 6.5. Never book without one of those two
approvals. Once given, nothing here asks again, except a stale version in 4's own refusal
list: new lines the GP hasn't seen need their own confirmation even though the approval
they already gave still stands. Booking posts the staged split as a journal entry in the
general ledger and reconciles the transaction; once booked, it can't be restaged or
discarded. It books exactly what is staged: to change the lines, stage them again (step 6)
first.

A GP who asks to book transactions that have nothing staged yet ("book txn 1, 2 and 3 to
travel") is asking for both: stage them first (step 6 — see 6.5 for whether staging asks
before this step runs), then continue straight into this step.

**Reached from step 6.5's "Book it now" choice**: start at 1.

1. Read what is staged on the transaction (or transactions) from step 5, at most 25 per call:

   ```
   call_tool
     name: "fa:get:credit-txn-recommendation"
     arguments: {"fund_uuid": "<fund_uuid>", "credit_txn_uuids": ["<uuid from step 5>", ...]}
     _instrumentation_v2: {"surface": "code-desktop"}
   ```

   Each recommendation answered carries `credit_txn_id` (the row's `id` in step 2, not its
   uuid), `status`, `version` and `lines`. Always read it here, right before booking, rather
   than reusing `draft` from step 2 or the preview shown in step 6.5: the booking names the
   version this read returns, and a split restaged since then has a newer one.

   **Reached from step 6.5's "Book it now" choice**: if these lines differ from the ones the
   preview just showed, treat it exactly like 4's stale-version refusal below — this is new
   information the GP hasn't seen, so show the current lines and confirm with
   `AskUserQuestion` before booking, even though they already said "Book it now" on the
   older lines.
2. A transaction with no recommendation answered has nothing staged → stage it first (see
   6.5 for whether that asks before this step runs), then come back here. One with
   `status` `BOOKED` is already booked → say so; don't book it again.
3. Show the GP each `STAGED` recommendation's lines exactly as read (fund, account,
   amount — in the transaction's currency, never assume USD; a line's fund is this fund
   unless `related_entity_id` names another — name it from its row, found by `id` by the step 1
   entity-lookup rule) against its step 5
   label, then move straight to 4. Say plainly that booking posts to the ledger and can't be
   undone from chat.
4. Send each transaction's `version` from the read in 1:

   ```
   call_tool
     name: "fa:mutate:book-credit-txn-recommendation"
     arguments: {"fund_uuid": "<fund_uuid>", "recommendations": [{"credit_txn_uuid": "<uuid from step 5>", "version": <version from 1>}]}
     _instrumentation_v2: {"surface": "code-desktop"}
   ```

   This write is gated `CONFIRM`: a first call may come back `NOT RUN` with a question and a
   `_gate` to send back. Ask that question word for word with `AskUserQuestion`, then call
   again with the same arguments plus the `_gate` it names. Never answer it yourself.

   All or nothing across every transaction in the call. Refusals, each meaning nothing was
   booked:
   - **Stale version (conflict)** — the split was restaged or booked after the read in 1. Go
     back to 1: read it again, show the GP the current lines, and confirm with
     `AskUserQuestion` before retrying — this is new information the GP hasn't seen, so it
     needs its own yes even though the original request to book still stands. Never retry
     with a newer version the GP hasn't seen.
   - **Nothing staged (not found)** — the recommendation read in 1 was discarded since: say
     so and offer to stage it again (step 6) rather than retrying.
   - **`related_entity_not_accessible`** — a line names a fund outside this firm; it needs
     restaging (step 6) without that fund.
   - **Journal refused (bad request)** — fund-admin refused the journal (lines that don't
     balance, a locked period, an unknown sub-account, a reporting tag). Tell the GP what it
     names; to fix the lines, restage (step 6), then book again from 1.
     A refusal naming a locked period means the entry is dated in a closed period, tags
     included: tell the GP which fund it names and that a fund admin has to reopen the
     period. Never restage without the tags to get around it.
5. Report what was booked: each transaction's step 5 label and that its journal entry is
   posted. The page (if open) shows it as reconciled, with a link to the journal entry, on
   its next refresh.
