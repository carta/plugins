# Results — `niagara_results` (fetch loop, BLUF, cuts)

Step 6 orchestration for the `…:get:niagara_results` command: the multi-entity
fetch loop, the BLUF lead, and the follow-up cuts. Table specs are in
`rendering.niagara_results.md`; the shared shell (surface fork, cap table,
formatting rules, follow-up menu) stays in `SKILL.md`.

The flow is two nested loops: **outer across entities** (in `nodes_summary`
order, root first), **inner across pages** of the active entity. Always start
with grouping `BY_HOLDER`.

**Several start entities.** Every entity `nodes_summary` marks `is_root` is a start entity, and
"root" in this doc and in `rendering.niagara_results.md` then means all of them: they come first, in
`nodes_summary` order, ahead of every other entity. A call with no `node_id` answers one entity:
read its `node_id` from the response.

## Excel — fetch & write order (`excel` only)

`chat` ignores this — it renders inline as the steps below describe. In `excel`, the
three steps below fetch in order and write **once**; mechanics + tab layouts in
`excel-output.md`. **When `formula_spec_command` and `export_command` are both set** (`SKILL.md` §Surface —
chat vs Excel), step 1 runs as written; a multi-entity run then goes to §Excel — multi-entity output, and any other run to §Excel — Carta
formulas, which replaces steps 2–3 (fetch the root cap table; don't write it). A cut that reads cached allocations fetches the Step 6b pages when first picked.

1. **Bootstrap alone, first (Step 6a)** — run Step 6a as written (no `raw`, page size by tier
   count, nothing else fetched this wave): one breakpoints-only fetch that waits out the engine
   compute and returns the root's breakpoints. *Small* holds them in context; *large* must also
   stash the **full** breakpoints array, plus its `nodes_summary` when §Equity value by entity
   applies, to blobs **this same turn, before snipping** any tool result — **never a placeholder
   or partial stub to fill later**; archived results return only capped slices, so a stub or a
   snip-first both force a re-fetch.
2. **Then fetch everything else in parallel** — compute is done. The **root** cap table
   (if present and not already written for this `(target, date)` — reuse rule in the cap-table detail doc)
   **+** the root's lean pages `1…ceil(total_count/page_size)` (`include_breakpoints:
   false`) **+** each non-root's bootstrap, then the non-roots' lean pages once their
   `total_count` is known. **Fetch pages concurrently, never one at a time** — small: all
   at once, hold; large: waves of ~3–4 pages, batch-stashing each wave before the next.
   Use the page size from step 1 and just start — don't re-deliberate sizes.
3. **Write once.** One final `execute_office_js` builds each block programmatically and
   writes with one writer helper — **Cap Table block first, then the Waterfall block**
   (skip cap table when `cap_table_command` is absent or an unrecognized noun) — from the held pages (small)
   or the blobs (large). Atomic: nothing written until every page is in hand. **Never**
   read the workbook back to verify, and never write per tab in separate calls.

Announce _"pulling the cap table"_ then _"pulling the allocations"_ as data is
gathered; don't narrate individual fetches. Write mechanics and both tab layouts —
the single-call build, the run's currency, column widths, metadata band, and the
existing-tab classify → Carta-standard/Adapt decision — live in
`excel-output.md` §Write mechanics.

## Excel — multi-entity output (`excel` only)

When `formula_spec_command` and `export_command` are both set (`SKILL.md` §Surface — chat vs Excel) and
`nodes_summary` (step 1) lists more than one entity, ask **one**
`AskUserQuestion` — options "Values: {root} only" / "Values: every entity" / "Download Carta's waterfall
export":

> How should I write the **{company}** waterfall to the workbook?

- "Values: {root} only" → steps 2–3 for the root alone. With several start entities it reads
  "Values: the start entities only" and writes every start entity.
- "Values: every entity" → steps 2–3.
- "Download Carta's waterfall export" (only when `export_status_command` is set) → `follow-up.md`
  §Download Carta's waterfall export, then this question again. Nothing is written.

## Excel — Carta formulas (`excel` only)

1. **Queue** — call `export_command` (colon → `__`, opaque), dispatched per `SKILL.md` §Dispatching
   commands, and keep the `user_report_pk`. The connector has no `call_tool`, or the call errors → the
   single write (steps 2–3 above).

   ```
   call_tool({"name": "<export_command with all ':' replaced by '__'>", "arguments": {
     "owner_kind":   "FIRM",
     "owner_id":     <locked from Step 1>,
     "target_kind":  "<locked from Step 2>",
     "target_id":    "<locked from Step 2>",
     "execution_id": "<locked from Step 5>",
     "kind":         "formula_spec"
   }})
   → response: { success, user_report_pk }
   ```

2. **Read page 1** — call `formula_spec_command` (colon → `__`, through `read_tool`):

   ```
   read_tool({"name": "<formula_spec_command with all ':' replaced by '__'>", "arguments": {
     "owner_kind":     "FIRM",
     "owner_id":       <locked from Step 1>,
     "user_report_pk": <the kept user_report_pk>,
     "page":           1
   }})
   → response: { status, user_report_pk, page, pages, blocks, rows, entity?, currency? }
   ```

   - `pending` → call it again with the same arguments, **at most 10 calls in all**. Still `pending`
     after the 10th → stop and tell the user Carta is still preparing the formulas for this run, and to
     ask again in a moment; on their ask, read page 1 again with the kept `user_report_pk`. Don't vary
     the call, don't switch to another tool, and don't fall back to the single write.
   - `error` / `not_found` → queue again (step 1) once; a second `error` / `not_found` → the single
     write (steps 2–3 above).
   - `complete` → page 1 also carries `entity` and `currency`; stash it per `excel-output.md`
     §Carta formulas step 1.
3. **Read pages 2 … `pages`** in order, the same call with `page`. Each page goes to
   `excel-output.md` §Carta formulas step 1.
   - `pending` → as page 1: the same call, **at most 10 calls for that page**, then stop and tell the
     user Carta is still preparing page <page> of the formulas, and to ask again in a moment; on their
     ask, read that page again with the kept `user_report_pk`.
   - `error` / `not_found` → stop and tell the user Carta couldn't prepare page <page> of the formulas
     for this run, and to ask again to retry; on their ask, start this section again from step 1. Until
     then, don't queue again and don't fall back to the single write.

Any fallback to the single write in this section → tell the user in one line that Carta's formulas
couldn't be prepared for this run, so the tabs hold values; when `call_tool` is missing, say the
connector needs it allowed.

## Step 6a — Bootstrap nodes_summary

Fetch page 1 first, omitting `node_id`. Backend defaults to the root entity
and returns `nodes_summary` — the graph-wide table of contents — which
decides what to fetch next.

```
read_tool({"name": "<get_command with all ':' replaced by '__'>", "arguments": {
  "owner_kind":   "FIRM",
  "owner_id":     "<org_pk from Step 1>",
  "target_kind":  "<locked from Step 2>",
  "target_id":    "<locked from Step 2>",
  "execution_id": "<locked from Step 5>",
  "grouping":     "BY_HOLDER",
  "page":         1,
  "include_breakpoints": true,
  "include_allocations": false
}})
→ response: { grouping, page, page_size, total_pages, total_count,
             allocations: [], breakpoints, proceeds, grand_totals,
             node_id: "<root node_id>", nodes_summary: [...] }
```

The results call always sends `owner_kind`, `owner_id`, `target_kind`,
`target_id`, and `execution_id`. `grouping` is only ever `BY_HOLDER` or
`BY_TYPE` — never send another value.

This is a **breakpoints-only bootstrap** (`include_allocations: false`) — it returns
`breakpoints`, `total_count`, `proceeds`, `grand_totals`, and `nodes_summary` with no
`allocations` (Step 6b's lean loop owns those). **Never pass `raw`** — it returns the
unformatted payload, far larger, and blows the size cap. **Cache** its `breakpoints` for the
node+execution — static per node, so they ride on this mandatory compute-waiting
call with no separate fetch. Plan the Step 6b loop off `total_count`, not
`total_pages`. Fetch nothing else this wave — parallel calls just hit "still computing".

**The tier count picks the page size — decide by tier count, not row count** (few rows at 25
still oversize when each holder has many interest sub-rows): ≤ 50 tiers and bootstrap fit →
*small* (`page_size: 25`); else *large* (`page_size: 10`).

`nodes_summary[i]` shape: `{ node_id, name, is_root, total_holders, equity_value?,
cash_adjustment?, debt_adjustment?, adjusted_equity_value? }`. Only a page 1 read with no
`node_id` carries the four amounts: keep the first one's for §Equity value by entity.
Backend does NOT sort. Find the roots by `is_root`; fall back to
`nodes_summary[0]` if no entry is flagged.

```
roots     = [n in nodes_summary where n.is_root]  (nodes_summary order), else [nodes_summary[0]]
non_roots = [n in nodes_summary if n is not in roots]
ordered   = [*roots, *non_roots]
```

Match the response above to its entity by its own `node_id`; every other root is bootstrapped as
Step 6b does a non-root (by that entity's `node_id`). Every entity's results come from a response
whose `node_id` is that entity's.

The cap table (`SKILL.md` §Step 6a.5) is shown after this bootstrap, before Step 6b.

## Step 6b — Loop entities × pages

Bootstrap each entity in `ordered` once, then page its allocations **lean** (per
the loop below). The root's bootstrap is Step 6a; each non-root gets its own. **Never skip a
non-root's bootstrap**, even when `nodes_summary` lists its holders: its breakpoints, proceeds and
`total_count` come only from it.

**Fetch concurrently** once the root bootstrap (Step 6a) returns and compute is
done: batch 1 = the root's lean pages + each non-root's bootstrap; batch 2 = the
non-roots' lean pages (once their `total_count` is known). Accumulate by `node_id`
regardless of arrival order; render/write order still follows `ordered`.

```
per_entity = {}  // node_id -> { display_name, is_root, allocations, breakpoints, proceeds, grand_totals }

for entity in ordered:
  if entity.node_id == Step 6a response.node_id:
    bootstrap = Step 6a response            // already in hand — don't re-fetch
  else:
    bootstrap = call get_command with page=1, include_breakpoints=true,
                include_allocations=false, node_id=entity.node_id
  cache bootstrap.breakpoints + bootstrap.proceeds + bootstrap.grand_totals + bootstrap.total_count

  // lean pages own every allocation; breakpoints already cached; plan off total_count.
  // page_size from Step 6a (25 small / 10 large); no `raw`.
  for page in 1 .. ceil(bootstrap.total_count / page_size):
    call get_command with page=page, page_size=<25 small | 10 large>,
         include_breakpoints=false, node_id=entity.node_id
    accumulate response.allocations
```

**Display name** for each entity: prefer `entity.name`. If `null`, fall back
to the order-positional label `"Entity 1"`, `"Entity 2"`, … (root is
`"Entity 1"`, non-roots increment in natural order). Never invent names from
issuer ids or other fields.

Single-entity structures (`nodes_summary.length == 1`) take this loop
exactly once — same shape.

**Error handling** (per-call):

- `504 waterfall_still_computing` **or** the literal `Upstream request timed out, please retry`
  → the engine is still computing (the first call waits it out). "The waterfall is still
  computing. Want me to retry?" Retry the **same** call (same entity, same page).
- `502 waterfall_execution_failed` → "The compute failed. Want me to try again?" Retry is the same as 504.
- `400 invalid_request` (e.g. entity index out of range) → stop and surface the message. Do not retry.
- `response too large` on a **lean allocation page** → a signal, not truncation (no rows
  lost): halve `page_size` and re-page that entity from page 1, discarding partials;
  stop at `page_size: 1`. **Never drop data to fit** — no group-level
  only, no omitting sub-rows/holders/tiers; shrinking `page_size` is the only answer.
- `response too large` on the **breakpoints-only bootstrap** (too many tiers) → skip breakpoints:
  run the lean loop from page 1 as usual (`include_breakpoints: false`, and no `node_id` on the root's
  page 1) — its first page still carries `total_count`, `proceeds`, `grand_totals`, and
  `nodes_summary` — and tell the user breakpoints are unavailable this run.
- Shared: `role_required` (or `403`), `not_found` (or `404`) with `details.error` = `target_not_found`, `502 target_lookup_failed` — see `SKILL.md` §Error handling.

## BLUF lead — multi-entity (`chat`)

`is_multi_entity` is false → use the shared single-entity BLUF in `SKILL.md`. When
`is_multi_entity`:

> Running against **{root display name}** (the top-level entity for this
> deal) at **{symbol}1.00B** on **Jun 15, 2025**, grouped by holder. Per-entity
> breakdown below.

With several start entities, name each one with its value, then the total:

> Running **{label 1}** at **{value 1}**, **{label 2}** at **{value 2}**, … (**{total}** in all) on
> **Jun 15, 2025**, grouped by holder. Per-entity breakdown below.

Values and total from Step 4's `ENTITY_VALUES`, compact currency in Step 3's `currency` (never an assumed `$`). Never name a top recipient, cite %, or call out MOIC/IRR.

## Equity value by entity

When `rendering.niagara_results.md` §Equity value by entity applies, show that table once per run,
for each run of a batch:

- `chat` → on the results page, else inline after the BLUF lead and **Run inputs**, before allocations.
- `excel` → on the **Waterfall** tab only, per `excel-output.md` §"Waterfall" tab.

## Allocations table

Render per `rendering.niagara_results.md` §Allocations table — one BY_HOLDER
table per entity in `ordered`, group rows + interest sub-rows + per-entity Total.

## Follow-up cuts

The shared follow-up menu is in `follow-up.md`; these are the `niagara_results`
cut handlers it dispatches to.

- `"Group results by security type"` → re-run the **same entity × page** loop above with
  `grouping: "BY_TYPE"`. Multi-entity: one BY_TYPE table per entity, in the same
  root-first order. Reuse the group row + total row + formatting rules from the BY_HOLDER
  table (`rendering.niagara_results.md` §Allocations table) — only the **sub-row** changes
  (see below). The group row's first column is `group_name`, which is the security-type
  name in this grouping.

  **Sub-row (BY_TYPE)** — first column = `"{holder_name} — {interest_label}"`
  (e.g. "Acme Holdings LP — A-1"), built from
  `interest_allocations[j].holder_name` and
  `interest_allocations[j].interest_label`. Prefix with `↳ ` or indent.
  All other sub-row columns are identical to the BY_HOLDER sub-row.

- `"Show only my firm's holdings"` → fetch firm holders, filter the
  cached allocations per-node, and re-render. See "Firm-holders filter" below.

- `"Show breakpoints"` → `breakpoints` is cached per node from its
  bootstrap (Step 6a/6b); the lean allocation pages return none. Render per
  `rendering.niagara_results.md` §Breakpoints table. **Multi-entity**: one
  breakpoints table per entity, in the same root-first order as the allocations
  tables, under a `### {entity name}` subheader. Accept free-text targeting like
  `"Show breakpoints for Acme Holdings LLC"` — match `nodes_summary[i].name`
  case-insensitively (substring match is fine for fuzzy disambiguation). If the
  match is ambiguous, ask via `AskUserQuestion` with the candidate entities. If
  unmatched, list the entities and ask again. **Single-entity**: render the one
  breakpoints table without a subheader. In both cases, then print **every** rendered
  breakpoint's holders right after its entity's breakpoints table, per the **Breakpoint drill**
  below — don't offer it first.

## Breakpoint drill (with Show breakpoints, or on a direct ask)

**Gate on `breakpoint_allocations_command`** (cached from Step 3). Absent or `null` → render the
breakpoints table only and return to the menu.

**Which breakpoints.**
- **From `"Show breakpoints"`** → every breakpoint of every entity whose breakpoints table was just
  rendered, in declared order. No picker. Before fetching, say one line, e.g. _"Fetching the
  holders in each breakpoint…"_. **More than 20 breakpoints** across those entities → ask first via
  `AskUserQuestion` (`All breakpoints` · `Pick one breakpoint` · `Back to menu`), since each
  breakpoint is at least one call.
- **Direct ask for one breakpoint's holders** (e.g. _"who gets paid in the second breakpoint?"_) →
  match it against `breakpoints[].name` or its position (multi-entity: match the entity first, as in
  `"Show breakpoints"` above). Ambiguous → list the candidates and take a **free-text** pick.
  Fetch only that breakpoint.

**Fetch concurrently** — one call per breakpoint (plus extra pages), never one at a time. Read
`rendering.niagara_results.md` §Breakpoint drill table first, then:

```
read_tool({"name": "<breakpoint_allocations_command with all ':' replaced by '__'>", "arguments": {
  "owner_kind":       "FIRM",
  "owner_id":         "<org_pk from Step 1>",
  "target_kind":      "<locked from Step 2>",
  "target_id":        "<locked from Step 2>",
  "execution_id":     "<locked from Step 5>",
  "breakpoint_index": <the breakpoint's 0-based position in that entity's breakpoints[]>,
  "grouping":         "<active grouping>",
  "node_id":          "<the entity's node_id>",
  "page":             1,
  "page_size":        <page_size from Step 6a (25 small / 10 large)>
}})
→ response: { grouping, page, page_size, total_pages, total_count,
             breakpoint, allocations, node_id, nodes_summary }
```

- `<active grouping>` — whichever grouping is currently active (`BY_HOLDER`, or `BY_TYPE` after
  `"Group results by security type"`).
- `execution_id` — in a batch (`SKILL.md` §Running several scenarios at once), drill each run's
  breakpoints with that run's own `execution_id`.
- Page `1 … total_pages` and accumulate `allocations` per breakpoint.
- Return to the menu after.

Errors: same as the Step 6b per-call handling (`response too large` → halve `page_size`);
`400 invalid_request` → surface the message and return to the menu.

## Firm-holders filter (only on request)

Lazy — only fetch when the user picks "Show only my firm's holdings".
Cache the result so repeat selections don't refetch.

```
read_tool({"name": "waterfall_modeling__list__firm_holders", "arguments": {
  "owner_kind":      "FIRM",
  "owner_id":        <locked from Step 1>,
  "target_kind":     "<locked from Step 2>",
  "target_id":       "<locked from Step 2>"
}})
→ response: { holders: [{holder_id, legal_name, issuer_id}, ...] }
```

Build a set `firm_holder_ids = { h.holder_id for h in response.holders }`.

Filter each cached **per-node** `allocations` (whichever grouping is currently
active — BY_HOLDER or BY_TYPE). The single firm_holder_ids set applies across
all nodes — backend returns the same firm-holder set regardless of which
issuer in the ME structure was used for the firm-holders fetch.

- **BY_HOLDER**: keep group `g` if any
  `g.interest_allocations[j].holder_id` is in `firm_holder_ids`. Within
  a kept group, drop sub-rows whose `holder_id` is not in the set. If
  every sub-row is dropped, drop the group.
- **BY_TYPE**: same rule applied at the sub-row level — drop
  `interest_allocations[j]` entries whose `holder_id` is not in
  `firm_holder_ids`. Drop the type group if no sub-rows remain.

The `"other-holders"` rollup never matches a `firm_holder_id`, so it's already dropped from
the firm cut; it stays in the full table.

Per-node, re-sum proceeds + units across the kept rows for a "Firm subtotal"
row, appended after the filtered group rows but before that node's
unfiltered "Total" row. Each node's unfiltered Total row stays put and is
labeled "Total (full waterfall)" so the firm vs. full delta is visible
**per entity**.

If `firm_holder_ids` is empty, render once (not per-node):

> "No firm-scoped holdings on this waterfall — your portfolios don't
> hold any of the targets in this waterfall."

and return to the follow-up prompt without altering the tables.

If `firm_holder_ids` is non-empty but no entity has a matching sub-row,
render the entity sections as empty under their headers with a single line:

> "No firm-scoped holdings in **{entity name}**."

**Error handling**:

- `not_found` (or `404`) with `details.error` = `target_not_found` → tell the user the issuer couldn't be resolved
  for firm scoping; offer to keep the unfiltered table.
- `501 firm_holders_route_not_supported` → tell the user firm filtering
  isn't supported for this issuer kind yet. Keep the unfiltered table.
- `role_required` (or `403`) → permission denied. Stop the filter; keep the unfiltered table.

## Sensitivity analysis (a batch, on request)

Only when the user asked to compare the values of a batch (`SKILL.md` §Step 5, Running several
scenarios at once), once every run's fetch loop is done. With no such ask, skip this section: no
breakpoint fetch, no config, no script, no tables. It adds to each run's output — never replaces it.
Tables per `rendering.niagara_results.md` §Sensitivity tables.

- `excel` → write the **Sensitivity** tab per `excel-output.md` §"Sensitivity" tab.
- `chat` → the three steps below.

1. **Breakpoint holders** — fetch every breakpoint of the highest run per §Breakpoint drill (same
   gate; that run's `execution_id`, `grouping: "BY_HOLDER"`), reusing any already fetched. Set
   `breakpoints[i].allocations` on that run's cached tiers to the accumulated rows, verbatim.
2. **Config** — `Write` one JSON object to `<outputs-directory>/sensitivity-<slug>-<execution_id>.json` (`<outputs-directory>` and `<slug>` as
   in `artifact-output.md` §Build; `<execution_id>` is the highest run's, so each batch has its own file). When `Write`
   refuses it because a file of that name exists and was not read, `Read`
   that file, then `Write` your config to the same path: an old file holds another run's data. Run the script only after
   your `Write` succeeds, and never write the config with a shell command. Use exactly this shape:

   ```
   {
     "get_command": "<get_command from Step 3, exactly>",
     "target_name": "<company name from Step 2>",
     "root_name": "<the root display name, SKILL.md §Step 3>",
     "is_multi_entity": <true or false, from Step 3>,
     "waterfall_date": "<WATERFALL_DATE, ISO>",
     "currency": "<currency from Step 3>",
     "entities": [
       {"display_name": "<name>", "is_root": true, "runs": [
         {"equity_value": "<EQUITY_VALUE as the raw decimal you sent in Step 5>", "allocations": [ … ], "breakpoints": [ … ], "proceeds": "<decimal>", "grand_totals": { … }}
       ]}
     ]
   }
   ```

   - **Several start entities** — each run's `equity_value` is that scenario's **total**, as a raw
     decimal, and the run adds `"entity_values": [{"name": "<row label>", "value": "<VALUE as sent>"}, …]`
     in row order (every run of every entity carries the same names). Every start entity has `is_root: true`, and they come first.

   - `currency` — leave the key out when Step 3 returned none.
   - `entities` — each run's `per_entity`, in `ordered` order (roots first, `is_root: true` on them
     only); `runs` — one per run: its accumulated `BY_HOLDER` rows, cached `breakpoints` (or `null`),
     `proceeds` and `grand_totals`, verbatim.
3. **Print or publish** — with the `Artifact` tool, publish per `artifact-output.md` §Sensitivity
   page. Otherwise run, on one line, exactly as written, and print its output as is:

   ```
   uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/scripts/sensitivity_tables.py" --config "<outputs-directory>/sensitivity-<slug>-<execution_id>.json"
   ```

   Then print the highest run's breakpoint holders per `rendering.niagara_results.md` §Breakpoint
   drill table. Never render the tables by hand unless the script fails; then render them inline from
   the runs already held.
