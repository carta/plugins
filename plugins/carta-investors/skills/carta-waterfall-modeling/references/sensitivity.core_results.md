# Sensitivity analysis — `core_results` (a batch, on request)

Only when the user asked to compare the values of a batch (`SKILL.md` §Step 5, Running several
scenarios at once), once every run's fetch loop is done. It adds to each run's output — never
replaces it. Tables per §Sensitivity tables below.

- `excel` → write the **Sensitivity** tab per `excel-output.md` §"Sensitivity" tab.
- `chat` → the two steps below.

1. **Config** — `Write` one JSON object to `<outputs-directory>/sensitivity-<slug>-<execution_id>.json` (`<outputs-directory>` and `<slug>` as
   in `artifact-output.md` §Build; `<execution_id>` is the highest run's, so each batch has its own file). When `Write`
   refuses it because a file of that name exists and was not read, `Read`
   that file, then `Write` your config to the same path: an old file holds another run's data. Run the script only after
   your `Write` succeeds, and never write the config with a shell command. Use exactly this shape:

   ```
   {
     "get_command": "<get_command from Step 3, exactly>",
     "target_name": "<company name from Step 2>",
     "root_name": "<company name from Step 2>",
     "is_multi_entity": false,
     "waterfall_date": "<WATERFALL_DATE, ISO>",
     "currency": "<currency from Step 3>",
     "entities": [
       {"display_name": "<company name>", "is_root": true, "runs": [
         {"equity_value": "<EQUITY_VALUE as the raw decimal you sent in Step 5>", "allocations": [ … ], "breakpoints": [ … ], "proceeds": null, "grand_totals": { … }}
       ]}
     ]
   }
   ```

   - `currency` — leave the key out when Step 3 returned none.
   - `runs` — one per run: its accumulated `BY_HOLDER` rows, cached `breakpoints` (or `null`) and
     `grand_totals`, verbatim.
2. **Print or publish** — with the `Artifact` tool, publish per `artifact-output.md` §Sensitivity
   page. Otherwise run, on one line, exactly as written, and print its output as is:

   ```
   uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/scripts/sensitivity_tables.py" --config "<outputs-directory>/sensitivity-<slug>-<execution_id>.json"
   ```

   Never render the tables by hand unless the script fails; then render them inline from the runs
   already held.

## Sensitivity tables

In chat, `sensitivity_tables.py` prints these tables (steps 1–2 above): do not build them yourself,
and render them by hand only when the script fails. In Excel, write them from this spec, as
`excel-output.md` §"Sensitivity" tab says.

One column per run, ascending by `EQUITY_VALUE`, headed by that value as currency; a value a run did
not return renders `—`. Single-node — no subheader.

**Payout by exit value** — one row per `allocations[i].organization_name` found in any run, sorted by
its payout in the highest run, descending. Columns: `Stakeholder` (text), then each run (currency).

| Column | Source |
| --- | --- |
| Stakeholder | `allocations[i].organization_name` |
| {exit value} | that run's `allocations[i].value_of_holdings` |

**Total row** — final row, bolded: `"Total"`, then each run's `grand_totals.value_of_holdings`.

**Breakpoints by exit value** — the highest run's `breakpoints[]` in declared order; each run's cell is
its own tier at the same position. Columns: `Breakpoint` (text), `From`, `To`, then each run (currency).

| Column | Source |
| --- | --- |
| Breakpoint | `breakpoints[i].description` (highest run) |
| From | `breakpoints[i].from_value` (highest run) |
| To | `breakpoints[i].to_value` (highest run) |
| {exit value} | that run's `breakpoints[i].value_in_tier` |

Apply `SKILL.md` §Formatting rules.
