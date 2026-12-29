# Sensitivity analysis — `niagara_results` (a batch, on request)

Only when the user asked to compare the values of a batch (`SKILL.md` §Step 5, Running several
scenarios at once), once every run's fetch loop is done. It adds to each run's output — never
replaces it. Tables per §Sensitivity tables below.

- `excel` → write the **Sensitivity** tab per `excel-output.md` §"Sensitivity" tab.
- `chat` → the three steps below.

1. **Breakpoint holders** — fetch every breakpoint of the highest run per
   `results.niagara_results.md` §Breakpoint drill (same gate; that run's `execution_id`,
   `grouping: "BY_HOLDER"`), reusing any already fetched. Set `breakpoints[i].allocations` on that
   run's cached tiers to the accumulated rows, verbatim.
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

## Sensitivity tables

In chat, `sensitivity_tables.py` prints these tables (steps 2–3 above): do not build them yourself,
and render them by hand only when the script fails. In Excel, write them from this spec, as
`excel-output.md` §"Sensitivity" tab says.

One pair of tables per entity in `ordered`, under the same `### {display name}` subheader rule as
`rendering.niagara_results.md` §Allocations table. One column per run, ascending by `EQUITY_VALUE`,
headed by that value as currency; a value a run did not return renders `—`.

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
