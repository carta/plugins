---
name: carta-waterfall-modeling
description: >
  Run a waterfall (allocation) against a portfolio company in the investor firm
  context. TRIGGER, "run a waterfall", "create an allocation", "exit scenario", "sensitivity analysis",
  "exit distribution", "who gets paid if...", "what would we get if [Company] sold for $X",
  "payouts at an acquisition price", "what if [Company] is marked up to $X", "Carta's waterfall
  feature", "exit waterfall skill", "waterfall for [Company] in Excel". Firm context only; access is
  controlled server-side. This skill MODELS a portfolio company's exit waterfall (who gets paid on exit).
  It is NOT for a fund's own distribution or quarterly-reporting waterfall (carry, preferred return, LP/GP
  split): use carta-explore-data to read its stored outputs. "What happens to carry if X" hypotheticals on a
  fund waterfall are not modeled here: use carta-fund-modeling (firm-level carry forecast across exit
  scenarios). Use carta-explore-data for read-only fund/investment/valuation data.
version: 0.3.1
model: sonnet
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
  - execute_office_js
  - AskUserQuestion
  # The Carta app address for the page's Open in Carta link.
  - mcp__carta__get_current_user
  - mcp__claude_ai_Carta__get_current_user
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__get_current_user
  - Bash(uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/scripts/build_artifact.py" *)
  - Bash(uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/scripts/sensitivity_tables.py" *)
  - Bash(uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/scripts/export_link.py" *)
  - Artifact
---

<!-- carta:plugin-version -->
<carta-plugin>carta-investors:7.97.27</carta-plugin>

> **If this plugin's files can't be found:** a path that still shows an unreplaced `${…}` variable, or a "not found" when you read or run one of this skill's files, means the skill loaded before this session's computer link was ready. Invoke this skill once more with the Skill tool and use the paths that copy gives. If they're still unreplaced, tell the user Carta's plugin files aren't available in this session yet (link your computer, then ask again) and stop. Don't search the disk for them.

# Waterfall Modeling

**Plugin root in reference files.** Reference files write the plugin root as a `CLAUDE_PLUGIN_ROOT` variable in braces. Bash does not set that variable, so never run it as written: replace it with the literal plugin root `${CLAUDE_PLUGIN_ROOT}`, keep every quote, and keep the command on one line.

Run a waterfall against a portfolio company and present the distribution.
v1 is firm-context only. After the results, the user can optionally update their
firm's holding values from the run — offered only when the options contract
returns a save command.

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
the cap-table detail docs, `inputs.md`, `follow-up.md`, `excel-output.md`, and `artifact-output.md` are each
read only when their step calls for it.

The flow is:

1. Resolve firm + portfolio company.
2. Fetch the **options contract** for that company → returns `run_command`,
   `get_command`, `cap_table_command` (when available), and `available_inputs`; then read the
   firm's **saved inputs** for it.
3. Collect inputs from the user.
4. Dispatch via `run_command` → returns `{execution_id}`.
5. **When `cap_table_command` is available** — show the cap table the run used for
   the root issuer (each start entity, when the run has several) as of the waterfall date, pause on a light prompt, then continue to
   results. Otherwise skip straight to results — this company's cap table isn't
   available yet.
6. Read the command's results doc (`references/results.<get_command noun>.md`) and
   run its fetch + render + follow-up cuts. The backend polls the engine on the
   first call; breakpoints ride that first call and allocations page **lean**
   (`include_breakpoints: false`) thereafter.

## Surface — chat vs Excel

Detect once, up front, without asking the user: if a writable Excel workbook is
open (Claude for Excel), `<SURFACE>` is `excel`; otherwise `chat`. `excel` is
never a false positive — in `chat` there is no workbook to write to.

- `chat` (default) — render everything inline, exactly as Steps 6a.5 and 6
  describe. When the `Artifact` tool is in your tool list, the allocations tables go to a
  results page instead ([`references/artifact-output.md`](references/artifact-output.md)).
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
layouts in [`references/excel-output.md`](references/excel-output.md)). When `formula_spec_command` and
`export_command` are both set and the command's results doc has §Excel — Carta formulas, Carta's
formulas are written instead of values, per that section; a multi-entity run goes to the results doc's
§Excel — multi-entity output instead.

Everything up to rendering — context, options, input collection, the run — is
identical on both surfaces. Only the **output** of Steps 6a.5 and 6 forks.

## Dispatching commands — call `read_tool` / `call_tool` directly, never search

Every command below that only reads — the options contract, `run_command`, `get_command`,
`cap_table_command`, `export_status_command` and `formula_spec_command` — is dispatched through `read_tool`; `save_command`
changes the firm's holdings and `export_command` creates an export, so both go through `call_tool`. `read_tool` and `call_tool` load **lazily** — they
won't appear in your tool list, but they exist. **Invoke it directly by its exact
name; do NOT search for it first** (no generic/BM25 tool search — that's the
thrash to avoid). Derive `<SERVER>` from any visible Carta tool (e.g.
`mcp__carta_sandbox__welcome` → `carta_sandbox`), then call:
`mcp__<SERVER>__read_tool({"name": "<command with ':' → '__'>", "arguments": {…}})`.
If you genuinely must search, use the connector's own `mcp__<SERVER>__search_tools`,
never the generic BM25 search.

## UX rules

- **ENUM inputs are bounded — never offer free text.** When an option has
  `input_type == "ENUM"`, the choices presented are exactly the
  `choices[].label` values. Do not add "Other", "Type your own", or any
  free-text escape hatch. The user picks one of the presented choices or
  cancels. (Required for correctness — the API rejects non-canonical
  values; free-text mapping isn't always unambiguous.)
- **Don't narrate implementation details.** Do not explain how you derived
  `target_kind`, `target_id`, `owner_kind`, `owner_id`, UUIDs vs
  integers, or any internal resolution logic. Do not echo "Locking: target_id: X, target_kind: Y", and
  **never print a "key facts locked" / "I have everything needed to run" status
  dump** listing the firm, issuer id/UUID, the input catalog, or command names.
  These are machinery the user doesn't need to see. If you must confirm a
  pick, confirm by **company name only** — not by ID.
- **Never name the engine or the commands.** `run_command`, `get_command`, and
  `cap_table_command` are opaque tokens. The user must never see "niagara",
  "core", or any `domain:verb:noun` command string (e.g.
  `waterfall_modeling:compute:waterfall`) — not in the BLUF, headers, follow-up
  prompts, or any plan/status narration.
- Everything Claude surfaces to the user comes from the backend
  (`get:options` catalog, run + results responses). Never invent option
  names, enum values, or field values. If a value is missing from the
  response, render `—` and say the API did not return it.
- Responses from this flow are **snake_case** (e.g. `allocated_proceeds`,
  `percentage_of_total`, `grand_totals`). Read field paths literally.

## Error handling

Never auto-retry: `404` / `403` / `501` stop; `502` / `504` prompt first, then retry the **same
call**. These recur across steps — don't restate them per step:

- `403` → permission denied; stop. The error carries a specific reason as `message` + `details.error`
  (same shape as the coded errors below). Surface `message` verbatim — it's curated and client-safe —
  and never show the raw `details.error` code. Branch on `details.error` only for a next step:
  `no_investment_reach` → offer to pick a different portfolio company (back to Step 2). A bare `403`
  (no `details.error`) → "permission denied for this action"; stop.
- `404 target_not_found` → the target couldn't be found or reached; stop. (A different 404 from
  `target_not_configured_for_waterfall`, which is the no-model case.)
- `501 waterfall_route_not_supported` → this waterfall isn't supported yet; stop.
- `502 target_lookup_failed` → _"Couldn't look up the issuer right now — the upstream data feed
  didn't respond. Want me to retry?"_

Each step below adds only its own codes.

## Step 1 — Firm context preflight

Call `list_accounts` and `list_contexts`.

- **Firm already active** → `AskUserQuestion`:
  _"Work with **{firm_name}**?"_ — options: "Yes, continue", "Pick a
  different firm".
- **No firm active**:
  - One firm on the account → auto-select and tell the user.
  - Multiple firms → `AskUserQuestion` with one option per firm.
  - Zero firms → stop and tell the user.
- **Not in firm context at all** → stop:
  > "Waterfall modeling runs in the context of an investor firm. Switch to
  > a firm context and try again."

Match the firm name from `list_contexts` to the account entry from
`list_accounts` to resolve the integer **org_pk** (the number in the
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

If the user already named a target, match it by `name` against `candidates`. Otherwise render the
list as a markdown table:

| #   | Target            | Type       |
| --- | ----------------- | ---------- |
| 1   | Acme Corp         | Corp       |
| 2   | Evergreen Fund II | LLC        |
| 3   | Project Titan     | Deal Group |

- **Type** by `kind`: `CORE_COMPANY` → "Corp", `LLC_INTEREST_ISSUER` → "LLC",
  `CORPORATION_DEAL_GROUP` → "Deal Group".

Present names only, never ids. Let the user pick by number or name and confirm the pick. A paper or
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
  before collecting inputs (_"The API didn't return a currency for this run, so amounts are shown without one."_)
  and show every amount without a symbol or code; never assume one.
- `save_command` — **optional**; updates the firm's holding values from the run's results
  (offered in the Step 6 follow-up menu). May be `null` or absent — when so, omit the
  update option from the follow-up menu.
- `export_command` / `export_status_command` — **optional**; `export_command` creates Carta's waterfall
  export of the run and `export_status_command` returns its download link. **The export is offered** when
  `export_command` is present, in `chat` only. **Read
  [`references/follow-up.md`](references/follow-up.md) §Download Carta's waterfall export before every
  `export_command` call in `chat`.** In `excel`, `export_command` is called only by
  the results doc's §Excel — Carta formulas, which handles its own errors, and its §Excel —
  multi-entity output.
- `formula_spec_command` — **optional**; reads Carta's waterfall formulas for this run, in `excel`
  only, queued through `export_command`. When it's used: §Surface — chat vs Excel.
- `breakpoint_allocations_command` — **optional**; fetches one breakpoint's allocations
  (`Show breakpoints` prints each breakpoint's holders with it). May be `null` or absent —
  when so, `Show breakpoints` prints the breakpoint totals only.
- `available_inputs[]` — one entry per input the run accepts. Each entry:
  - `option` — the **body key** to send in Step 5 (e.g. `"EQUITY_VALUE"`).
  - `label` — short human-readable name (e.g. "Equity value"). Show this
    to the user.
  - `description` — longer human explanation. Show this as helper text.
  - `input_type` — one of `DECIMAL | INTEGER | ISO_DATE | ENUM | STRING | NESTED_LIST`.
    Drives how Step 4 collects and formats the value.
  - `required` — boolean. If `true`, you must collect a value.
  - `default` — present for non-required inputs; pre-fill.
  - `unavailable` — `FORBIDDEN` or `ERROR` on a `NESTED_LIST` whose rows couldn't be read
    (its `rows` is then empty); see `references/inputs.md`.
  - `choices` — present only when `input_type == "ENUM"`. Each entry has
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
  Root display name = `root.name` when set, else the picked company name.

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
`is_multi_entity`, `root` (if present), the saved inputs, and the catalog for the rest of the flow. **Do not re-call `get:options` mid-flow.**

**Announce the multi-entity structure before collecting inputs.** When
`is_multi_entity` is `true`, print one sentence before Step 4 — e.g. _"This is a
multi-entity structure — proceeds are distributed from the top-level operating
entity, **{root display name}**, and flow down through the ownership chain."_
Announce for **both** ME cases, including when the user picked the root. With several start
entities, name each of them instead — _"This is a multi-entity structure with **{N}** start
entities — **{label 1}**, **{label 2}**, … — and each one starts the run on its own value."_

**Error handling** (stop, do not retry automatically):

- `404 target_not_configured_for_waterfall` → tell the user this company has no waterfall model
  configured, and stop.
- Shared: `403`, `404 target_not_found`, `501 waterfall_route_not_supported`, `502 target_lookup_failed` — see §Error handling.

## Step 4 — Collect inputs from the user

Walk `available_inputs` by each entry's `input_type` / `required` (don't hardcode option
names); collect **required inputs first, then optional**. **Read
[`references/inputs.md`](references/inputs.md) when you reach this step** — it holds the
collection order & method, the per-`input_type` formatting table
(DECIMAL/INTEGER/ISO_DATE/ENUM/STRING/NESTED_LIST), the ENUM label/value rules, the
**`NESTED_LIST`** row inputs, the firm's **saved inputs**, the **`EQUITY_VALUE`** special case (ask in plain
prose, **never** `AskUserQuestion`; never suggest a value) and the **`ENTITY_VALUES`** one (one such
question per start entity). Build the `options` dict (each entry's `option` field → collected/mapped
value), then go to Step 5.

## Step 5 — Dispatch the run

**Pre-run review.** Before dispatching, echo the resolved inputs back once
and confirm via `AskUserQuestion` ("Run it" vs "Change a value"): the
company name, `EQUITY_VALUE` as formatted currency (with several start entities, each
start entity's `label` with its value, then the total) under the `VALUE_TYPE` choice's `label` when
listed (_"Enterprise value: {symbol}100,000,000.00"_, _"Total (Enterprise value): {symbol}100,000,000.00"_),
`WATERFALL_DATE` as ISO, any other non-default optionals by their `choices[].label`, and each chosen
`NESTED_LIST` row by its `label` with its values (a value picked from the row's `choices` by
that choice's `label`). If the user
changes a value, re-collect just that input (Step 4) and re-confirm; a type changed there wins over
named cash or debt and follows `references/inputs.md` §`VALUE_TYPE`.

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
never `EQUITY_VALUE` or `START_ENTITIES`; the server then runs the default start entities. A listed
`VALUE_TYPE` is sent once, beside the value (`references/inputs.md` §`VALUE_TYPE`).

Response: `{"execution_id": "<string>"}`. Lock `execution_id` for the
rest of the flow.

The dispatch is fast — it does NOT wait for the engine to finish. The
first `get_command` call in Step 6 is what waits on completion.

**Error handling** (this step):

- `400 invalid_target_id` → stop and surface the message.
- `400 invalid_start_entities` → surface `message` verbatim and ask for the start entity values
  again (Step 4), then re-confirm. Never send `START_ENTITIES` to fix it.
- `400 invalid_performance_conditions` / `400 invalid_adjustments` / `400 invalid_participating_units` /
  `400 invalid_cap_tables` → surface `message` verbatim, re-collect that input (Step 4), and re-confirm.
- `502 waterfall_dispatch_failed` → "Couldn't kick off the waterfall — the request was rejected.
  Want me to try again?" Retry uses the same body.
- Shared: `403`, `404 target_not_found`, `501 waterfall_route_not_supported`, `502 target_lookup_failed` — see §Error handling.

### Running several scenarios at once (same company + date)

The user may ask for **several** equity values on the **same date** — low/base/high cases, or a
row of exit values from their spreadsheet. With several start entities a scenario is a **full set
of values, one per start entity**: take a set per scenario, label each scenario by its total, and
never let one value stand for a scenario. Two scenarios may not share a total (the batch's links,
export pick and sensitivity tables are all keyed by it): say so and ask the user to change one before
confirming. Confirm the set once (the list of values + the one
shared date), then run them as a batch: dispatch each value (Step 5), formatted per
`references/inputs.md` §`EQUITY_VALUE`, and render each run's results (Step 6). Fetch and show the cap table **once** for that `(target, date)` — the once-per-batch
reuse rule (in the cap-table detail doc for the active noun, §Step 6a.5) handles this; never
re-fetch or re-print it per value.
Different dates → each date is its own cap table (fetched once).

**Sensitivity analysis.** When the user asks to compare the values (e.g. _"run a sensitivity
analysis at $50M, $100M and $200M"_; with several start entities, a set of values per scenario,
compared by total), run the batch as above, then — after the last run's results,
before the follow-up menu — run the command's results doc §Sensitivity analysis.

## Step 6 — Fetch and render results

**`chat` with the `Artifact` tool in your tool list** → run the fetch loop as below, but publish
the allocations as a results page instead of rendering the tables: **read
[`references/artifact-output.md`](references/artifact-output.md) when you reach the allocations
render**.

Dispatch by the `get_command` noun: read that command's results doc and execute its
fetch loop, BLUF, allocations render, and follow-up cuts. **Read ONLY that doc and the
`rendering.<same noun>.md` it points to — never another command's results or rendering
files.**

| `get_command` noun | Results doc |
| --- | --- |
| `niagara_results` | [`references/results.niagara_results.md`](references/results.niagara_results.md) |
| `core_results` | [`references/results.core_results.md`](references/results.core_results.md) |

The results doc reaches back here for the shared pieces below: the cap table
(§Step 6a.5), the formatting rules, the single-entity BLUF, and the follow-up menu
([`references/follow-up.md`](references/follow-up.md)).

### Step 6a.5 — Cap table (only when available)

**Gate on `cap_table_command`** (cached from Step 3). With several start entities, the detail doc
shows one cap table per start entity. Absent or `null` → skip: one short line —
_"The cap table isn't available for this company yet."_ — then go to the results fetch; don't elaborate.
Otherwise **dispatch on its noun** to the matching detail doc, and **read that doc when you reach
this step**:

| `cap_table_command` noun | Detail doc |
| --- | --- |
| `llc_cap_table_summary` | [`references/cap-table.llc.md`](references/cap-table.llc.md) |
| `ownership` | [`references/cap-table.corp.md`](references/cap-table.corp.md) |

**Scope guard:** each detail doc opens with a **Commands available via this doc** list — the only
cap-table-family commands in scope for that noun. Call only the commands the matched doc lists; never
call one that a different detail doc owns.

Any other noun → skip as above. The cap table comes **as of the waterfall date, before any
allocations** — in `chat` print it inline now, **before** the detail doc's light prompt (never ask
first, never only in your reasoning; the tool result isn't shown to the user); in `excel` **don't
write it here**, hold it and write it with the results in the single write (the results doc's §Excel
— fetch & write order). Then continue to the results fetch.

### Formatting rules (shared by every rendered table + the BLUF totals)

- `NESTED_LIST` row facts (Step 4): `*_quantity` and `*_value` follow [`references/inputs.md`](references/inputs.md) §`NESTED_LIST` (keeps fractions, sub-cent digits and Step 3's currency); every other table uses the rules below.
- Currency symbol: from Step 3's `currency`. Chat tables and the BLUF: `$` USD, `£` GBP, `€` EUR,
  any other code prefixed (`CHF 1,000.00`). The results page and Excel cells use Intl's `en` symbol
  (`CA$` for CAD). Absent → no symbol (§Step 3). Never default to USD.
- Currency (tables): `{symbol}X,XXX.XX` — two decimals, thousands separator.
- Value per share (tables): `{symbol}X,XXX.XXXX` — four decimals, thousands separator.
- Currency (Excel cells): see [`references/excel-output.md`](references/excel-output.md) (accounting format in the run's currency). The Carta formulas tabs use the same accounting pattern in the spec's currency.
- Currency (BLUF only): compact, two decimals — `{symbol}1.00B` (≥1B),
  `{symbol}500.00M` (≥1M), `{symbol}12.50K` (≥1K), `{symbol}999.99` (<1K).
- Percentages: `X.XX%`.
- MOIC: `X.XXx` (two decimals, lowercase `x`).
- IRR: `X.XX%`.
- Participating Qty: integer with thousands separator.
- Null / absent values: `—` (em dash).

### BLUF lead — single-entity (`chat`)

One short sentence echoing only the run inputs — no analysis, no top
recipient, no MOIC/IRR commentary. Source values from Step 4 inputs
(the get-results response carries neither equity value nor date). Render
`EQUITY_VALUE` as compact currency per the Formatting rules above;
`WATERFALL_DATE` as ISO. (With several start entities the BLUF is the results doc's
multi-entity one.)

> Waterfall for **{symbol}1.00B** on **2025-06-15**, grouped by holder.

Never name a top recipient, cite %, or call out MOIC/IRR. (The multi-entity BLUF,
the allocations table, and the Excel Waterfall-tab write live in the command's
results doc.)

### Follow-up prompt

After rendering the holder table (or, in `excel`, after writing the **Waterfall**
tab; or, in the chat results-page path, after the link), offer to save the run's inputs, then present
the follow-up menu and run the chosen action per
[`references/follow-up.md`](references/follow-up.md) — the save-inputs offer, the **surface-specific
menu** (you **must** call `AskUserQuestion` with every option for the surface,
never in prose, never collapsed) and — **only when Step 3 returned `save_command`**
— the update-holding-values action (confirm-then-post, anchored on the run
identity), and — **only when the export is offered** — the download action.
The cut handlers (BY_TYPE / firm-holdings / breakpoints) live in the command's results doc. **Read that file when you reach this step**, and repeat the
menu after each action until the user is done.

## Do NOT

At-a-glance recap; each rule is stated in full where it applies above.

- **Don't invent** option names, command strings, or result fields.
- **Don't send `EQUITY_VALUE` or `START_ENTITIES`** when `available_inputs` lists `ENTITY_VALUES`.
- **Don't show raw enum values** — use `label`, map back to `value` when sending.
- **Don't re-call `get:options`** mid-flow — fetch once, reuse.
- **Don't pass `raw`** on results calls.
- **Don't mix target context** — restart Step 2 to change company.
- **Don't coerce silently** — confirm currency + date first.
- **Don't auto-retry** — 404 / 403 / 501 stop; 504 / 502 prompt first.
- **Don't branch on engine name** — dispatch via `run_command` / `get_command`.
- **Don't run more than one scenario** unasked; batch multi-value-at-one-date runs.
- **Don't print the allocations tables** when a results page was published — follow-up cuts still
  render inline.
