# Rendering — waterfall results (`*_results` shape)

Column/row spec for the **waterfall results** (per-entity allocations + breakpoints),
the `…:get:niagara_results` response shape. Number formatting (currency / % / MOIC /
IRR) is in `SKILL.md` **§Formatting rules**; Excel cell formatting + metadata band in
`references/excel-output.md`.

## Equity value by entity (multi-entity, when the amounts are returned)

Only when the kept `nodes_summary` (`results.niagara_results.md` §Step 6a) lists more than one entity
and at least one entry has `adjusted_equity_value`. One row per entity in `ordered`, matched by
`node_id`, named as in its §Step 6b. No Total row: proceeds flow between entities.
Columns and their `colType`: `Entity` (text), `Equity value`, `Cash adjustment`, `Debt adjustment`
and `Adjusted equity value` (all currency).

| Column                | Source                                                                                       |
| --------------------- | -------------------------------------------------------------------------------------------- |
| Equity value          | `equity_value`                                                                               |
| Cash adjustment       | `cash_adjustment` (`null` → `0`)                                                             |
| Debt adjustment       | `debt_adjustment`, negated (`null` → `0`); in chat a deduction shows as `({symbol}3,000.00)` |
| Adjusted equity value | `adjusted_equity_value`                                                                      |

Any other absent or `null` amount is `—`; never calculate one.

## Allocations table (always — grouping `BY_HOLDER`)

Render one table per entity in `ordered` (`results.niagara_results.md` §Step 6b). Multi-entity adds
a `### {display name}` subheader above each table; single-entity omits the
subheader. Each entity's Total row uses **that entity's own** `proceeds` and `grand_totals` —
there is no graph-wide Total across entities (proceeds at the root flow down
through the chain).

The rules below apply within each per-entity table.

Sort the accumulated `allocations` by `.allocated_proceeds.proceeds` descending.
Columns and their `colType` (drives number format + width): `Group / Interest`
(text), `Proceeds` (currency), `% of Proceeds` (pct), `Invested Capital`
(currency), `Participating Qty` (qty), `MOIC` (moic), `IRR` (irr).

For each `allocations[i]` (a holder group), emit one **group row**
followed by one sub-row per `allocations[i].interest_allocations[j]`:

**Group row** — first column = `allocations[i].group_name` (the holder name):

| Column            | Source                                                                                                          |
| ----------------- | --------------------------------------------------------------------------------------------------------------- |
| Proceeds          | `allocations[i].allocated_proceeds.proceeds`                                                                    |
| % of Proceeds     | `allocations[i].allocated_proceeds.percentage_of_total`                                                         |
| Invested Capital  | `allocations[i].total_invested_capital`                                                                         |
| Participating Qty | `allocations[i].allocated_proceeds.units`                                                                       |
| MOIC              | `allocations[i].moic` (render `—` if `null`)                                                                    |
| IRR               | If `allocations[i].interest_allocations.length == 1`, use `interest_allocations[0].irr_percentage`; else `—`    |

**Sub-row (BY_HOLDER)** — first column = `"{type_name} — {interest_label}"`
(e.g. "Class A Units — A-1"), built from `interest_allocations[j].type_name`
and `interest_allocations[j].interest_label`. Prefix with `↳ ` or indent.

| Column            | Source                                                           |
| ----------------- | ---------------------------------------------------------------- |
| Proceeds          | `interest_allocations[j].allocated_proceeds.proceeds`            |
| % of Proceeds     | `interest_allocations[j].allocated_proceeds.percentage_of_total` |
| Invested Capital  | `interest_allocations[j].invested_capital`                       |
| Participating Qty | `interest_allocations[j].allocated_proceeds.units`               |
| MOIC              | `interest_allocations[j].moic` (render `—` if `null`)            |
| IRR               | `interest_allocations[j].irr_percentage` (render `—` if `null`)  |

**Total row** — final row, bolded. Pull Proceeds from the top-level `proceeds` and the rest from
`grand_totals` (both present on every page response):

| Column            | Source                                  |
| ----------------- | --------------------------------------- |
| Group / Interest  | `"Total"`                               |
| Proceeds          | top-level `proceeds` (render `—` if `null`) |
| % of Proceeds     | `100.00%` (of this entity's own total)  |
| Invested Capital  | `grand_totals.total_invested_capital`   |
| Participating Qty | `grand_totals.participating_units`      |
| MOIC / IRR        | blank                                   |

Apply `SKILL.md` §Formatting rules.

**"Other holders" rollup.** Results may include one aggregate row for collapsed holders,
identified by `interest_allocations[j].holder_id == "other-holders"` — a whole group in
`BY_HOLDER`, sub-rows in `BY_TYPE`. Render it like any other group/sub-row (`group_name` /
`type_name` as returned; `MOIC`/`IRR` may be `—`); one per entity. Key off `holder_id` —
`group_id` isn't returned. Not a firm holding — see `results.niagara_results.md`
§Firm-holders filter.

### Answering on-demand questions (the response carries more than it prints)

The allocations response carries two decomposition fields on every interest-allocation row, every
group, and `grand_totals` that the **Allocations table above does not print**. Never add them as
default columns. On a direct ask, read the key off the already-fetched page (no re-fetch, no recompute):

| Ask (natural language) | Key | Level |
|---|---|---|
| return of capital / invested capital to return / capital still owed | `invested_capital_to_return` | interest row |
| return of capital for a whole holder group | `total_invested_capital_to_return` | group |
| return of capital across the entity | `invested_capital_to_return` | `grand_totals` |
| preferred return to pay / accrued preferred still owed | `preferred_return_to_pay` | interest row |
| preferred return to pay for a whole holder group | `total_preferred_return_to_pay` | group |
| preferred return to pay across the entity | `preferred_return_to_pay` | `grand_totals` |

Format per `SKILL.md` §Formatting rules; null-dropped — never fabricate.

## Breakpoints table (chat: on request · excel: always, on the Waterfall tab)

Each node has its own cached `breakpoints[]` from Step 6. Render in
declared order — no sort.

| Column                 | Source                              |
| ---------------------- | ----------------------------------- |
| Breakpoint             | `breakpoints[i].name`               |
| From                   | `breakpoints[i].from`               |
| To                     | `breakpoints[i].to`                 |
| Proceeds in tier       | `breakpoints[i].proceeds_in_tier`   |
| Remaining proceeds     | `breakpoints[i].remaining_proceeds` |
| Participating quantity | `breakpoints[i].participating_units`|
| Proceeds per unit      | `breakpoints[i].proceeds_per_unit`  |
| Invested Capital       | `breakpoints[i].total_invested_capital` |

`colType`: `Breakpoint` text; `Participating quantity` qty; all others (From, To,
Proceeds in tier, Remaining proceeds, Proceeds per unit, Invested Capital) currency.

Apply `SKILL.md` §Formatting rules.

**Multi-entity**: render one table per node, under a `### {entity name}`
subheader, in the same root-first order. If the user targeted one entity
by name (see `results.niagara_results.md` §Follow-up cuts), render only that entity's breakpoints.

## Breakpoint drill table (chat only — printed with Show breakpoints)

One table per drilled breakpoint, under a `#### {breakpoint.name}` subheader, printed right after
that entity's breakpoints table (beneath the entity's `### {entity name}` subheader when
multi-entity). Sort `allocations` by
`.allocated_proceeds.proceeds` descending.

| Column            | Source                                                   |
| ----------------- | -------------------------------------------------------- |
| Group             | `allocations[i].group_name`                              |
| Proceeds          | `allocations[i].allocated_proceeds.proceeds`             |
| % of Proceeds     | `allocations[i].allocated_proceeds.percentage_of_total`  |
| Participating Qty | `allocations[i].allocated_proceeds.units`                |
| Proceeds per unit | `allocations[i].allocated_proceeds.proceeds_per_unit`    |

**Total row** — final row, bolded: `"Total"`, `breakpoint.proceeds_in_tier`, `100.00%`,
`breakpoint.participating_units`, `breakpoint.proceeds_per_unit`.

`colType`: `Group` text; `% of Proceeds` pct; `Participating Qty` qty; `Proceeds` and `Proceeds per
unit` currency.

Apply `SKILL.md` §Formatting rules.

## Sensitivity tables (a batch, per `results.niagara_results.md` §Sensitivity analysis)

In chat, `sensitivity_tables.py` prints these tables (`results.niagara_results.md` §Sensitivity analysis,
steps 2–3): do not build them yourself, and render them by hand only when the script fails. In Excel,
write them from this spec, as `excel-output.md` §"Sensitivity" tab says.

One pair of tables per entity in `ordered`, under the same `### {display name}` subheader rule as the
Allocations table. One column per run, ascending by `EQUITY_VALUE`, headed by that value as currency;
a value a run did not return renders `—`.

**Several start entities:** a run is a set of values, so it is ordered by its **total** and headed
by that total as currency. Before the first entity's tables, print one **Start entity values** table:
a row per start entity (`Start entity` text, then each run, currency) and a bolded `Total` row,
from the run's `entity_values`. The script prints it.

**Payout by exit value** — one row per `allocations[i].group_name` found in any run, sorted by its
proceeds in the highest run, descending. Columns: `Stakeholder` (text), then each run (currency).

| Column | Source |
| --- | --- |
| Stakeholder | `allocations[i].group_name` |
| {exit value} | that run's `allocations[i].allocated_proceeds.proceeds` |

**Total row** — final row, bolded: `"Total"`, then each run's top-level `proceeds`.

**Breakpoints by exit value** — the highest run's `breakpoints[]` in declared order; each run's cell is
its own tier at the same position. Columns: `Breakpoint` (text), `From`, `To`, then each run (currency).

| Column | Source |
| --- | --- |
| Breakpoint | `breakpoints[i].name` (highest run) |
| From | `breakpoints[i].from` (highest run) |
| To | `breakpoints[i].to` (highest run) |
| {exit value} | that run's `breakpoints[i].proceeds_in_tier` |

Apply `SKILL.md` §Formatting rules.
