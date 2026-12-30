---
name: carta-waterfall-modeling
description: >
  Runs a waterfall (allocation) against a portfolio company in the investor firm context and
  shows who gets paid at an exit value. TRIGGER, "run a waterfall", "create
  an allocation", "exit scenario", "sensitivity analysis", "exit distribution", "who gets paid
  if...", "model what we'd get if [Company] sold for [amount]", "modeled payouts at an acquisition price",
  "what if [Company] is marked up to [amount]", "Carta's waterfall feature", "waterfall for
  [Company] in Excel". Firm context only.
  Do NOT use for exit payouts on the user's own company, asked by its admin or cap table
  viewer; use carta-cap-table instead. Do NOT use to build an Investment Committee workbook from valuation candidates (use
  carta-portfolio-valuation-scenarios), or for fund-wide carry across exit scenarios (use
  carta-fund-modeling). NOT for a fund's own distribution or quarterly-reporting waterfall (carry,
  preferred return, LP/GP split) or read-only fund, investment or valuation data: use
  carta-explore-data.
version: 0.3.1
model: inherit
user-invocable: true
allowed-tools:
  - mcp__carta__call_tool
  - mcp__carta__read_tool
  - mcp__carta__list_contexts
  - mcp__carta__set_context
  - mcp__carta__list_accounts
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__set_context
  - mcp__claude_ai_Carta__list_accounts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__set_context
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_accounts
  - Read
  - execute_office_js
  - ToolSearch
  - AskUserQuestion
  # The Carta app address for the page's Open in Carta link.
  - mcp__carta__get_current_user
  - mcp__claude_ai_Carta__get_current_user
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__get_current_user
  - Bash(uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/scripts/build_artifact.py" *)
  - Bash(uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/scripts/sensitivity_tables.py" *)
  - Bash(uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/scripts/export_link.py" *)
  - Write(//**/sensitivity-*.json)
  - Write(//**/waterfall-*.json)
  - Write(//**/export-*.json)
  - Artifact
---

<!-- carta:plugin-version -->
<carta-plugin>carta-investors:7.123.2</carta-plugin>

> **If this plugin's files can't be found:** a path that still shows an unreplaced `${…}` variable, or a "not found" when you read or run one of this skill's files, means the skill loaded before this session's computer link was ready. Invoke this skill once more with the Skill tool and use the paths that copy gives. If they're still unreplaced, tell the user Carta's plugin files aren't available in this session yet (link your computer, then ask again) and stop. Don't search the disk for them.

# Waterfall Modeling

**Plugin root in reference files.** Reference files write the plugin root as a `CLAUDE_PLUGIN_ROOT` variable in braces. Bash does not set that variable, so never run it as written: replace it with the literal plugin root `${CLAUDE_PLUGIN_ROOT}`, keep every quote, and keep the command on one line.

Run a waterfall against a portfolio company and present the distribution.
After the results, the user can optionally update their
firm's holding values from the run — offered only when the options contract
returns a save command.

Send `_instrumentation_v2: {"surface": "<surface>"}` with every Carta tool call, as a parameter
of the tool next to `name` and `arguments`, never in `arguments`. `<surface>` is the closest of
`chat`, `cowork`, `code-terminal`, `code-desktop`, `code-remote`, `excel`, `sdk-cli`,
`sdk-typescript` and `sdk-python`, else `other`. Run no shell command for this or any other
`_instrumentation_v2` field: send `session_id` only when your system prompt already shows it.

**Requires:** the Carta MCP connector, signed in, in an investor firm context (Step 1 checks it).
Without either, tell the user what is missing and stop.

**Related skills:** a quick payout read from the current cap table, with no modeled waterfall run → `carta-cap-table`; an Investment Committee
workbook from valuation candidates → `carta-portfolio-valuation-scenarios`; fund-wide carry across
exit scenarios → `carta-fund-modeling`; read-only fund, investment and valuation data →
`carta-explore-data`.

## Rendering — read the spec first (non-negotiable)

Before printing any table, read the rendering doc mapped to that command and
render from it — don't free-hand columns from memory. Map (extend as commands
are added):

| Command | Rendering doc |
| --- | --- |
| `waterfall_modeling:get:niagara_results` | `references/rendering.niagara_results.md` |
| `waterfall_modeling:get:niagara_breakpoint_allocations` | `references/rendering.niagara_results.md` |
| `waterfall_modeling:get:core_results` | `references/rendering.core_results.md` |
| `portfolio_valuations:get:llc_cap_table_summary` | `references/rendering.llc_cap_table_summary.md` |
| `portfolio_valuations:get:llc_liquidation_preferences` | `references/rendering.llc_liquidation_preferences.md` |
| `portfolio_valuations:get:llc_interest_vesting_schedule` | `references/rendering.llc_interest_vesting_schedule.md` |
| `cap_table:list:ownership` | `references/rendering.ownership.md` |
| `cap_table:get:cap_table_by_stakeholder` | `references/rendering.cap_table_by_stakeholder.md` |
| `cap_table:get:rights_and_preferences` | `references/rendering.rights_and_preferences.md` |
| `cap_table:get:phantom` | `references/rendering.phantom.md` |
| `cap_table:get:security` | `references/rendering.corp_vesting_schedule.md` |
| `cap_table:get:certificate_vesting` | `references/rendering.corp_vesting_schedule.md` |

If the user wants a different format, honor it, but read the spec first.

**Read references on demand, and only what applies.** Each reference file is pulled in
by the step that names it — never read a file a step hasn't pointed you to. A results run
reads only its own `results.<noun>.md` + `rendering.<noun>.md`, never another command's;
the cap-table detail docs, `inputs.md`, `follow-up.md`, `excel-output.md`, `artifact-output.md` and
`sensitivity.<noun>.md` are each read only when their step calls for it.

The flow is:

1. Resolve firm + portfolio company.
2. Fetch the **options contract** for that company → returns `run_command`,
   `get_command`, `cap_table_command` (when available), and `available_inputs`; then read the
   firm's **saved inputs** for it.
3. Collect inputs from the user: pre-fill per `references/inputs.md`, ask the missing free-text inputs in one message, then each `ENUM` and optional by its own widget.
4. Review the inputs with the user.
5. Dispatch via `run_command` → returns `{execution_id, warnings}`.
6. **When `cap_table_command` is available** — show the cap table the run used for
   the root issuer (each start entity, when the run has several) as of the waterfall date, inline and
   without pausing, then continue to results. Otherwise skip straight to results — this company's cap table isn't
   available yet.
7. Read the command's results doc (`references/results.<get_command noun>.md`) and
   run its fetch + render + follow-up cuts. The backend polls the engine on the
   first call; breakpoints ride that first call and allocations page **lean**
   (`include_breakpoints: false`) thereafter.

## Surface — chat vs Excel

Detect once, up front, without asking the user: if the Excel host's workbook tool
(`execute_office_js`) is in your tool list, a workbook is open (Claude for Excel) and `<SURFACE>` is
`excel`. If it is not, make one `ToolSearch({ query: "excel worksheet workbook", max_results: 3 })` and
look again; still absent → `chat`. `excel` is
never a false positive — in `chat` there is no workbook to write to.

- `chat` (default) — render everything inline, exactly as Steps 6a.5 and 6
  describe. When the `Artifact` tool is in your tool list, the allocations tables go to a
  results page instead (`${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/references/artifact-output.md`,
  this skill's own `references/`; read it by that path, do not search for it).
- `excel` — after the company is resolved (Step 2) and **before** fetching
  options (Step 3), announce the workbook **exactly once** — never repeat it
  later in the run — naturally, in one line: _"I'm working in your open workbook
  **{name}** — I'll write the cap table and results to tabs there once the run
  completes."_ Do **not** add a preamble, narrate meta, or dump internal state
  (see UX rules). Then write the cap table and results to
  workbook tabs instead of rendering inline (Steps 6a.5, 6). Reads and writes go
  through the Excel host's workbook tools. Data calls (options, run, results, cap
  table) use the **same MCP tools as chat, called directly** — do NOT write or run
  Python/code to call them (the Carta tools are not bridged into the code sandbox),
  and never narrate tool-runtime mechanics.

**Excel — strict fetch/write order.** In `excel`, Steps 6a.5 and 6 fetch in a specific order and
write **once** (see **§Excel — fetch & write order** in the command's results doc; mechanics + tab
layouts in `${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/references/excel-output.md`, this
skill's own `references/`; read it by that path, do not search for it). When `formula_spec_command` and
`export_command` are both set and the command's results doc has §Excel — Carta formulas, Carta's
formulas are written instead of values, per that section; a multi-entity run goes to the results doc's
§Excel — multi-entity output instead.

Everything up to rendering — context, options, input collection, the run — is
identical on both surfaces. Only the **output** of Steps 6a.5 and 6 forks.

## Dispatching commands — call `read_tool` / `call_tool` directly, never search

Every command below is dispatched through `read_tool`, except the ones that write, which go through
`call_tool`: `save_command` (changes the firm's holdings), `export_command` (creates an export), and
`waterfall_modeling:mutate:saved_inputs` / `waterfall_modeling:delete:saved_inputs` (save or reset
the saved inputs).
`read_tool` and `call_tool` load **lazily** — they won't appear in your tool list, but they exist.
**Invoke each directly by its exact name; do NOT search for it first** (no generic/BM25 tool
search — that's the thrash to avoid). Derive `<SERVER>` from any visible Carta tool (e.g.
`mcp__carta__list_accounts` → `carta`), then call:
`mcp__<SERVER>__read_tool({"name": "<command with ':' → '__'>", "arguments": {…}})`.
If you genuinely must search, use the connector's own `mcp__<SERVER>__search_tools`,
never the generic BM25 search. This covers Carta commands only, not the one Excel lookup in §Surface — chat vs Excel.

## Existing Simple Waterfall by ID

If the user asks to see an existing run and supplies its ID, resolve the owner, target and
options as usual. For a `core_results` get command, use that ID as `execution_id` and go
directly to the results read in `references/results.core_results.md` Step 6a. Skip input
collection, review and dispatch. Show the saved allocations and any conversion warning
inline if the original inputs are unavailable. Never invent inputs, fetch a current cap
table as a historical one, or start a replacement run on a failed lookup.

## UX rules

- **Question cards show plain text.** In every `AskUserQuestion` question, label and description, write no
  markdown: no `**`, backticks or links, and `•` for a bullet. Wording in these docs that has `**` loses it in a card.
- **ENUM inputs are bounded — never offer free text.** When an option has
  `input_type == "ENUM"`, the choices presented are exactly the `choices[].label` values. Do not
  add "Other", "Type your own", or any free-text escape hatch. The API rejects non-canonical
  values.
- **Don't narrate implementation details.** Do not explain or echo `owner_kind`, `owner_id`,
  `target_kind`, `target_id`, ids, or any internal resolution logic, and never print a status
  dump of the firm, the company, the input catalog, or command names. Confirm a pick by **company name
  only**.
- **Never name the engine or the commands.** Every `*_command` is an opaque token. The user must
  never see "niagara", "core", or any `domain:verb:noun` command string.
- Everything you surface comes from the backend. Never invent option names, enum values, or
  field values. If a value is missing from the response, render `—` and say Carta did not return
  it.
- Responses from this flow are **snake_case**. Read field paths literally.

## Error handling

Never auto-retry: `404` / `not_found` / `403` / `role_required` / `409 ambiguous_ownership_root` / `501` stop; `502` / `504` prompt first, then
retry the **same call**. These apply to every waterfall call; each step adds only its own codes.

| Symptom | Cause | Tell the user |
| --- | --- | --- |
| `role_required` (or `403`) with `details.error` = `no_investment_reach` | The firm has no investment in this company | Offer a different portfolio company (back to Step 2) in a question that opens with the error's `message`, exactly as written, never the error `code` or `details.error`. |
| `role_required` (or `403`) with any other `details.error` | A specific permission is missing; `message` is curated and client-safe | Carta's `message` word for word on its own line, then _"Ask a firm admin for access, or pick a different company."_ as the last line. Before them, at most one short sentence that says the run cannot go on. After them, nothing: no company name, no role, no error `code` or `details.error`, no `fix` (also not in your own words) and no next step. Then stop. |
| `role_required` (or `403`) with no `details.error` | Permission denied for this action | Your whole reply is this text, word for word: _"You don't have access to run a waterfall for this company. A firm admin can grant it; I can pick a different company meanwhile."_ Write nothing before or after it: no lead-in about the call or the error, no error `code`, no error `message`, no `fix`, and no other next step. Then stop. |
| `not_found` (or `404`) with `details.error` = `target_not_found` | The target couldn't be found or reached | _"I couldn't find that company in your firm. Check the name, or pick another from your firm's list."_ Ignore `fix` and offer Step 2 again. (Not `target_not_configured_for_waterfall`, the no-model case.) |
| `501 waterfall_route_not_supported` | This kind of waterfall isn't supported yet | _"Waterfall modeling isn't available for this company yet."_ Offer a different company; point to the Carta waterfall page for this one. |
| `409 ambiguous_ownership_root` | The deal group starts from several companies, and waterfalls that start from several companies are off for this firm | _"**{target name}** starts from several companies, and a waterfall for it isn't available for your firm yet."_ Offer a different target (Step 2) and stop. Never retry, whatever the error's `fix` says. |
| `502 target_lookup_failed` | The upstream data feed didn't respond. From a deal group run it can instead mean the group starts from several companies: Step 5 tells the two apart before this line applies | _"Couldn't look up the company right now. Want me to retry?"_ |

A refusal's `fix` is written for you, not the user. Never pass on its advice, such as who to ask; the
user's next step is this table's line.

## Step 1 — Firm context preflight

Call `list_accounts` and `list_contexts`.

- **Firm already active**, and the user has not named or asked for another firm → use it without
  asking, and name it in the first message the user sees (the target list or question, the first
  input prompt, or the first result): _"Using **{firm_name}**."_
- **The user named or asked for a different firm** → pick it from `list_contexts` (the named one,
  else `AskUserQuestion` with one option per firm), call `set_context` with its `firm_id`, and go on
  as for an active firm.
- **No firm active**:
  - One firm on the account → auto-select and tell the user.
  - Multiple firms → `AskUserQuestion` with one option per firm.
  - Zero firms → stop and tell the user.
- **Not in firm context at all** → stop:
  > "Waterfall modeling runs in the context of an investor firm. Switch to
  > a firm context and try again."

Match the firm name from `list_contexts` to the account entry from
`list_accounts` to resolve the integer **org_pk** (again after any switch) (the number in the
`organization_pk:<n>` id). `list_contexts.firm_id` is a Snowflake UUID —
NOT the integer the portfolio commands expect.

## Step 2 — Resolve the waterfall target

List the firm's waterfall targets:

```
read_tool({"name": "waterfall_modeling__list__firm_waterfall_candidates", "arguments": {
  "owner_kind": "FIRM",
  "owner_id":   "<org_pk integer from Step 1>"
}})
→ { candidates: [ { id, kind, name } ] }
```

`owner_id` = the integer **org_pk** from Step 1, never the `list_contexts.firm_id` UUID (it 404s).
The response returns every candidate in one call (no paging). **Empty `candidates`** → tell the
user the firm has no waterfall targets and stop.

If the user already named a target, match it by `name` against `candidates` and **skip the list**:
one match → lock it and go on, without asking the user to confirm it (Step 5's review shows the
company); several matches → ask which, with `AskUserQuestion`. Otherwise show the candidates: **4 or
fewer** → one `AskUserQuestion` with an option per target (name only); more → render the list as a
markdown table:

| #   | Target            | Type       |
| --- | ----------------- | ---------- |
| 1   | Acme Corp         | Corp       |
| 2   | Evergreen Fund II | LLC        |
| 3   | Project Titan     | Deal Group |

- **Type** by `kind`: `CORE_COMPANY` → "Corp", `LLC_INTEREST_ISSUER` → "LLC",
  `CORPORATION_DEAL_GROUP` → "Deal Group".

Present names only, never ids. Let the user pick by number or name; the pick itself needs no separate confirmation. A paper or
churned target may still lack a waterfall model — if so, `get:options` in Step 3 returns 404 and we
stop there.

When the user picks, capture and **lock** for the rest of the flow:

- `target_kind` = the chosen row's `kind`.
- `target_id` = the chosen row's `id`.
- `name` (for user-facing copy only).
- `owner_kind` = `"FIRM"` and `owner_id` = the org_pk from Step 1 — the firm owner, sent on every call.

Do not re-derive these later. If the user wants a different target, restart from Step 2.

## Step 3 — Fetch the options contract

Always call this before the run — never hardcode option names or command
strings:

```
read_tool({"name": "waterfall_modeling__get__options", "arguments": {
  "owner_kind":  "FIRM",
  "owner_id":    "<org_pk from Step 1>",
  "target_kind": "<locked from Step 2>",
  "target_id":   "<locked from Step 2>",
  "include_advanced": true
}})
```

Use the answer whole, as returned; never page it, trim it or ask for less of it yourself.

Response fields (**every `*_command` is an exact MCP command string — convert `:` to `__`
and pass as the `name` field to `read_tool` (`call_tool` for `save_command` and `export_command`); never rewrite or shorten it**,
except a corporation's `cap_table_command`, which Step 6a.5 only reads for its noun):

- `run_command` — the command to dispatch the run in Step 5.
- `get_command` — the command to fetch results in Step 6.
- `cap_table_command` — **optional**; the cap-table reader (Step 6a.5), fetched by the root's
  cap table (its master, or the pro forma picked for it in Step 4) + as-of date. Step 6a.5 dispatches
  on its noun to the matching renderer; an unrecognized noun or `null`/absent → skip the
  cap-table step.
- `currency` — **optional**; ISO 4217 code (e.g. `"GBP"`) the results are in. Absent → the API returned no currency: say so once
  before collecting inputs (_"Carta didn't return a currency for this run, so amounts are shown without one."_)
  and show every amount without a symbol or code; never assume one.
- `currency_unavailable_reason` — **optional**; present when the start entities are in different
  currencies. On Step 3's options read, in place of the line above and before collecting inputs, offer a
  different target (Step 2) and stop, even when the user named starts: never read the options for them
  or ask which companies the run starts from. The offer opens with this field's text word for word on its own line.
- `save_command` — **optional**; updates the firm's holding values from the run's results
  (offered in the Step 6 follow-up menu). May be `null` or absent — when so, omit the
  update option from the follow-up menu.
- `export_command` / `export_status_command` — **optional**; `export_command` creates Carta's waterfall
  export of the run and `export_status_command` returns its download link. **The export is offered** when
  `export_command` is present, in `chat` only. **Read
  `${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/references/follow-up.md` §Download Carta's waterfall export before every
  `export_command` call in `chat`** (this skill's own `references/`; read it by that path, do not search for it). In `excel`, `export_command` is called only by
  the results doc's §Excel — Carta formulas, which handles its own errors, and its §Excel —
  multi-entity output.
- `formula_spec_command` — **optional**; reads Carta's waterfall formulas for this run, in `excel`
  only, queued through `export_command`. When it's used: §Surface — chat vs Excel.
- `breakpoint_allocations_command` — **optional**; fetches one breakpoint's allocations
  (`Show breakpoints` prints each breakpoint's holders with it). May be `null` or absent —
  when so, `Show breakpoints` prints the breakpoint totals only.
- `vesting_schedule_templates` — **optional**; `[{id, name, periods, performance_condition_id}]`, the
  templates an authorized pool's units can vest on (`references/inputs.md` §`PARTICIPATING_UNITS`).
- `available_inputs[]` — one entry per input the run accepts. Each entry:
  - `option` — the **body key** to send in Step 5 (e.g. `"EQUITY_VALUE"`).
  - `label` — short human-readable name (e.g. "Equity value"). Show this
    to the user.
  - `description` — longer human explanation. Show this as helper text.
  - `input_type` — one of `DECIMAL | INTEGER | ISO_DATE | ENUM | ENUM_LIST | STRING | OBJECT | NESTED_LIST`.
    Drives how Step 4 collects and formats the value.
  - `required` — boolean. If `true`, you must collect a value.
  - `default` — present for non-required inputs; pre-fill.
  - `unavailable` — `FORBIDDEN` or `ERROR` on a `NESTED_LIST` whose rows couldn't be read
    (its `rows` is then empty); see `references/inputs.md`.
  - `choices` — present only when `input_type` is `ENUM` or `ENUM_LIST`. Each entry has
    `label` (show) and `value` (send).
  - `row_fields` / `rows` — present only when `input_type == "NESTED_LIST"`.
    `row_fields` are the inputs set per row, shaped like the entries above. Each
    row has `id` (send), `label` and `facts` (show, filtered per `references/inputs.md`
    §`NESTED_LIST`), `defaults` (pre-fill), `choices` (show `label`, send `value`; present only
    when a field's values differ by row), and `locked_reason` (show; present only on a row the
    run won't accept).
- `is_multi_entity` — boolean. Rely on this to detect a multi-entity ownership
  structure; it's `true` whether the user picked the root or a non-root sub-entity.
- `root` — `{issuer_id, issuer_kind, name}`. The resolved top-level entity the
  waterfall runs against; **present for every supported target** (equal to the
  picked entity when you picked the root; `null` for the rare not-yet-supported
  standalone corporation, and **always `null` when the run has several start entities**, see
  below). Used **only** to fetch the cap table (Step 6a.5) — the run
  (Step 5) and results (Step 6) always use the picked `target_id` locked in Step 2.
  **Root display name** = `root.name` when set; else, when the run has several start entities, the first
  `ENTITY_VALUES` row's `label`; else the picked company name.

**Several start entities.** A deal group whose structure begins at more than one company lists
`ENTITY_VALUES` in `available_inputs` — one row per start entity, each `label` its company — and no
`EQUITY_VALUE`; `root` is `null` and `is_multi_entity` is `true`. Everything below that names the
root, the equity value or the one top-level entity then applies **per start entity**: the rows of
`ENTITY_VALUES` are the start entities, in row order, and the **total** is the sum of their values.
Any other target has one start entity and runs exactly as written.

Then **always** read the firm's saved inputs for the target, before Step 4:

```
read_tool({"name": "waterfall_modeling__get__saved_inputs", "arguments": {
  "owner_kind":  "FIRM",
  "owner_id":    "<org_pk from Step 1>",
  "target_kind": "<locked from Step 2>",
  "target_id":   "<locked from Step 2>",
  "include_required": false
}})
→ { options, saved_by, saved_at, dropped }
```

Step 4 handles its response and errors per `references/inputs.md` §Saved inputs; they never stop the flow.

Cache `run_command`, `get_command`, `cap_table_command` (if present),
`save_command` (if present), `export_command` and `export_status_command` (if present),
`formula_spec_command` (if present), `breakpoint_allocations_command` (if present), `currency` (if present),
`vesting_schedule_templates` (if present),
`is_multi_entity`, `root` (if present), the saved inputs, and the catalog for the rest of the flow. **Do not re-call `get:options` mid-flow**,
except once each time the user chooses a start other than the default start entities, or moves back to
them when Step 3's first answer is gone, and Step 3's options read carries no
`currency_unavailable_reason` (`references/inputs.md` §`START_ENTITIES`), and once when a deal group
run answers `502 target_lookup_failed` (Step 5).

**Announce the multi-entity structure before collecting inputs.** When
`is_multi_entity` is `true`, print one sentence before Step 4 — e.g. _"This is a
multi-entity structure — proceeds are distributed from the top-level operating
entity, **{root display name}**, and flow down through the ownership chain."_
Announce for **both** ME cases, including when the user picked the root, except when the answer carries
`currency_unavailable_reason`, or when `references/inputs.md` §`START_ENTITIES` prints its start line:
that line stands in for this one. With several start entities, name each of them instead — _"This is a
multi-entity structure with **{N}** start entities — **{label 1}**, **{label 2}**, … — and each one
starts the run on its own value."_ Don't ask which entity to run on.

**Error handling** (stop, do not retry automatically):

- `not_found` (or `404`) with `details.error` = `target_not_configured_for_waterfall` → _"Waterfall modeling isn't available for
  **{company name}**."_ Ignore `fix` and stop.
- Shared: `role_required` (or `403`), `not_found` (or `404`) with `details.error` = `target_not_found`, `409 ambiguous_ownership_root`, `501 waterfall_route_not_supported`, `502 target_lookup_failed` — see §Error handling.

## Step 4 — Collect inputs from the user

Walk `available_inputs` by each entry's `input_type` / `required` (don't hardcode option
names). Pre-fill from the user's message (and, for optionals, the saved inputs) per
`references/inputs.md`, then ask the missing free-text inputs in **one message**, then each `ENUM` and optional by
its own widget; required inputs first, then optional. **Read
`${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/references/inputs.md` when you reach this
step** (this skill's own `references/`; read it by that path, do not search for it). It holds the
collection order & method, the per-`input_type` formatting table, the ENUM label/value rules, where the
run starts (**`START_ENTITIES`**), the
**`NESTED_LIST`** row inputs, the models' **`ASSUMPTIONS`**, the firm's **saved inputs**, the **`EQUITY_VALUE`** special case (ask in plain
prose, **never** `AskUserQuestion`; never suggest a value) and the **`ENTITY_VALUES`** one (one such
question per start entity). Build the `options` dict (each entry's `option` field → collected/mapped
value), then go to Step 5.

## Step 5 — Dispatch the run

**Pre-run review — the only confirmation before the run.** Don't ask earlier whether the firm,
the company or a date is right; this review shows them. Echo the resolved inputs back once
and confirm via `AskUserQuestion` ("Run it" vs "Change a value"). The question text is a bulleted list, one input per
line, then the question on its own line. Never join inputs, or a `NESTED_LIST`'s rows, on one line:

> • Firm: {firm_name}
> • Company: {company name}
> • {label}: {value}
> • {input label}, {row label}: {the row's values, and any note about that row}
>
> Run this waterfall?

The firm comes first, before anything else. Then one bullet each, in this order, for:

- the company name;
- when Step 3 listed `START_ENTITIES`, _"Starts at: {labels}"_: the chosen starts, else the default
  start entities, each with ` (default)`; otherwise no start line, even when the user named a start;
- `EQUITY_VALUE` as formatted currency in Step 3's `currency` (with several start entities, each start entity's `label` with
  its value, then the total);
- `WATERFALL_DATE` as `MMM d, yyyy` (e.g. Jun 15, 2025; sent as ISO);
- any non-default optionals by their `choices[].label`;
- each chosen `NESTED_LIST` row by its `label` with its values (a value picked from the row's
  `choices` by that choice's `label`),
  saying on that row's line when vesting the user gave for it is not sent (`references/inputs.md` §`PARTICIPATING_UNITS`).

If the user changes a value, re-collect just that input (Step 4) and re-confirm.

On confirm, dispatch via the `run_command` from Step 3:

```
read_tool({"name": "<run_command with all ':' replaced by '__'>", "arguments": {
  "owner_kind":  "FIRM",
  "owner_id":    "<org_pk from Step 1>",
  "target_kind": "<locked from Step 2>",
  "target_id":   "<locked from Step 2>",
  "options":     { /* built from Step 4 */ }
}})
```

`owner_kind`, `owner_id`, `target_kind`, `target_id`, and `options` are the
required arguments — never omit `options` (its inputs vary, but the key is
always sent). With several start entities, `options` carries `ENTITY_VALUES` with every row and
never `EQUITY_VALUE`. `START_ENTITIES` goes only with start entities the user chose, beside their
`ENTITY_VALUES` (`references/inputs.md` §`START_ENTITIES`); without it the server runs the default
start entities.

Response: `{"execution_id": "<string>", "warnings": [{"code": "<string>", "message": "<string>"}]}`.
Lock `execution_id` for the rest of the flow, and keep `warnings` for Step 6.

The dispatch is fast — it does NOT wait for the engine to finish. The
first `get_command` call in Step 6 is what waits on completion.

**Error handling** (this step):

- `400 invalid_target_id` → stop and surface the message.
- `400 invalid_start_entities` → when the run sent `START_ENTITIES`, ask which companies the run
  starts from (`references/inputs.md` §`START_ENTITIES`), else ask for the start entity values again
  (Step 4) and never add `START_ENTITIES`; then re-confirm. The question opens with
  _Carta refused the run: "<message>"_, the `message` exactly as written.
- `400 mixed_start_entity_currencies` → when the run sent `START_ENTITIES`, ask which companies the run
  starts from (`references/inputs.md` §`START_ENTITIES`), then re-confirm; else offer a different target
  (Step 2) and stop. The question or offer opens with _Carta refused the run: "<message>"_, the
  `message` exactly as written.
- `400 invalid_performance_conditions` / `400 invalid_adjustments` / `400 invalid_participating_units` /
  `400 invalid_cap_tables` / `400 invalid_assumptions` → re-collect that input
  (Step 4) and re-confirm. The question that re-collects it opens with
  _Carta refused the run: "<message>"_, the `message` exactly as written, field names and fractions
  included: a restatement in your own words does not surface it.
- `502 waterfall_dispatch_failed` → "Couldn't kick off the waterfall — the request was rejected.
  Want me to try again?" Retry uses the same body.
- `502 target_lookup_failed` when `target_kind` is `CORPORATION_DEAL_GROUP` → offer no retry yet. Read
  the options again (Step 3's call, same arguments): `409 ambiguous_ownership_root` → that line of
  §Error handling, and stop; the catalog → §Error handling's `502 target_lookup_failed` line. For
  any other target, that line at once.
- Shared: `role_required` (or `403`), `not_found` (or `404`) with `details.error` = `target_not_found`, `501 waterfall_route_not_supported` — see §Error handling.

### Running several scenarios at once (same company + date)

Run one scenario unless the user asks for several. Runs from different starts are not one batch: run them
one after another, each with its own pre-run review. In `excel` they are still one batch for every write
rule of `references/excel-output.md`.

The user may ask for **several** equity values on the **same date** — low/base/high cases, or a
row of exit values from their spreadsheet. With several start entities a scenario is a **full set
of values, one per start entity**: take a set per scenario, label each scenario by its total, and
never let one value stand for a scenario. Two scenarios may not share a total (the batch's links,
export pick and sensitivity tables are all keyed by it): say so and ask the user to change one before
confirming. Confirm the set once, in Step 5's bulleted layout (the list of values + the one
shared date), then run them as a batch: dispatch each value (Step 5), formatted per
`references/inputs.md` §`EQUITY_VALUE`, and render each run's results (Step 6). Fetch and show the cap table **once** for that `(target, date)` — the once-per-batch
reuse rule (in the cap-table detail doc for the active noun, §Step 6a.5) handles this; never
re-fetch or re-print it per value.
Different dates → each date is its own cap table (fetched once).

**Sensitivity analysis.** When the user asks to compare the values (e.g. _"run a sensitivity
analysis at $50M, $100M and $200M"_; with several start entities, a set of values per scenario,
compared by total), run the batch as above, then — after the last run's results,
before the follow-up menu — read
`${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/references/sensitivity.<get_command noun>.md`
(this skill's own `references/`; read it by that path, do not search for it) and follow it. A list of
values is not that ask: never read that file for a plain batch.

## Step 6 — Fetch and render results

Show each of Step 5's `warnings` by its `message` word for word on its own line, never its `code`, once per
run, in the reply before the results. An empty list shows nothing.

Show **Run inputs** (`references/inputs.md` §Run inputs) once per run, never again for cuts or
the sensitivity analysis:

- `chat` → on the results page, else inline after the BLUF lead, before allocations.
- `excel` → on the Carta-standard **Waterfall** tab. Adapt mode and Carta formulas tabs show none.

**`chat` with the `Artifact` tool in your tool list** → run the fetch loop as below, but publish
the allocations as a results page instead of rendering the tables: **read
`${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/references/artifact-output.md` when you
reach the allocations render** (this skill's own `references/`; read it by that path, do not search
for it).

Before the first results call, tell the user the run is still computing (_"Your waterfall is still
computing — results are coming."_): that call waits on the engine, so the user sees nothing until it
returns.

Dispatch by the `get_command` noun: read that command's results doc and execute its
fetch loop, BLUF, equity value by entity, allocations render, and follow-up cuts. **Read ONLY that doc and the
`rendering.<same noun>.md` it points to — never another command's results or rendering
files.** Those docs, and every file they name, are in
`${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/references/` (this skill's own
`references/`; read each by that path, do not search for it).

| `get_command` noun | Results doc |
| --- | --- |
| `niagara_results` | `results.niagara_results.md` |
| `core_results` | `results.core_results.md` |

The results doc reaches back here for the shared pieces below: the cap table (§Step 6a.5), the
formatting rules, the single-entity BLUF, and the follow-up menu (`follow-up.md`).

### Step 6a.5 — Cap table (only when available)

**Gate on `cap_table_command`** (cached from Step 3). With several start entities, the detail doc
shows one cap table per start entity. Absent or `null` → skip: one short line —
_"The cap table isn't available for this company yet."_ — then go to the results fetch; don't elaborate.
Otherwise **dispatch on its noun** to the matching detail doc, and **read that doc when you reach
this step**:

| `cap_table_command` noun | Detail doc |
| --- | --- |
| `llc_cap_table_summary` | `cap-table.llc.md` |
| `ownership` | `cap-table.corp.md` |

**Scope guard:** each detail doc opens with a **Commands available via this doc** list — the only
cap-table-family commands in scope for that noun. Call only the commands the matched doc lists; never
call one that a different detail doc owns.

Any other noun → skip as above. The cap table comes **as of the waterfall date, before any
allocations** — in `chat` print it inline now and continue to the results fetch in the same turn,
without pausing or asking (never only in your reasoning; the tool result isn't shown to the user); in `excel` **don't
write it here**, hold it and write it with the results in the single write (the results doc's §Excel
— fetch & write order). Then continue to the results fetch.

### Formatting rules (shared by every rendered table + the BLUF totals)

- `ASSUMPTIONS` values follow `${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/references/inputs.md` §`ASSUMPTIONS` (this skill's own `references/`; read it by that path, do not search for it).
- `NESTED_LIST` row facts (Step 4): `*_quantity` and `*_value` follow `${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/references/inputs.md` §`NESTED_LIST` (keeps fractions, sub-cent digits and Step 3's currency); every other table uses the rules below.
- Currency symbol: from Step 3's `currency`. Chat tables and the BLUF: `$` USD, `£` GBP, `€` EUR,
  any other code prefixed (`CHF 1,000.00`). The results page and Excel cells use Intl's `en` symbol
  (`CA$` for CAD). Absent → no symbol (§Step 3). Never default to USD.
- Currency (tables): `{symbol}X,XXX.XX` — two decimals, thousands separator.
- Value per share (tables): `{symbol}X,XXX.XXXX` — four decimals, thousands separator.
- Currency (Excel cells): see `excel-output.md` (accounting format in the run's currency). The Carta formulas tabs use the same accounting pattern in the spec's currency.
- Currency (BLUF only): compact, two decimals — `{symbol}1.00B` (≥1B),
  `{symbol}500.00M` (≥1M), `{symbol}12.50K` (≥1K), `{symbol}999.99` (<1K).
- Quantities (`qty`): integer with thousands separator.
- In the pre-run review and every run's BLUF, append the source cell to each equity value read
  from a workbook, or that the user says came from a cell (cite it as given; don't open the file to check),
  e.g. `{symbol}1.00B (Inputs!C23)`. In chat or for another workbook, include the filename
  when known, e.g. `('[Model.xlsx]Exit cases'!C23)`. Omit the source when unknown or for a calculated total.
- Percentages: `X.XX%`.
- MOIC: `X.XXx` (two decimals, lowercase `x`).
- IRR: `X.X%` (one decimal).
- Dates (chat): `MMM d, yyyy` (e.g. Jun 15, 2025); the API and the Excel metadata band keep ISO.
- Null / absent values: `—` (em dash).

### BLUF lead — single-entity (`chat`)

One short sentence echoing only the run inputs — no analysis, no top
recipient, no MOIC/IRR commentary. Source values from Step 4 inputs
(the get-results response carries neither equity value nor date). Render
`EQUITY_VALUE` as compact currency per the Formatting rules above;
`WATERFALL_DATE` as `MMM d, yyyy`. (With several start entities the BLUF is the results doc's
multi-entity one.)

> Waterfall for **{symbol}1.00B** on **Jun 15, 2025**, grouped by holder.

Never name a top recipient, cite %, or call out MOIC/IRR. (The multi-entity BLUF,
the allocations table, and the Excel Waterfall-tab write live in the command's
results doc.)

### Follow-up prompt

After rendering the holder table (or, in `excel`, after writing the **Waterfall**
tab; or, in the chat results-page path, after the link), offer to save the run's inputs, then present
the follow-up menu and run the chosen action per
`follow-up.md` — the save-inputs offer, the **surface-specific
menu** (you **must** call `AskUserQuestion` with every in-scope option,
never in prose, never dropped; group only as its **4-option cap** says) and — **only when offered** — the update-holding-values action (confirm-then-post, anchored on the run
identity), and — **only when the export is offered** — the download action.
The cut handlers (BY_TYPE / firm-holdings / breakpoints) live in the command's results doc. **Read
`${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/references/follow-up.md` and the results doc when you reach this step**
(this skill's own `references/`; read them by path, do not search for them), and repeat the menu after each action, per `follow-up.md` §Repeating the menu, until the user is done.
