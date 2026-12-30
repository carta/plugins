# Artifact output — Waterfall Modeling

Canonical spec for publishing the results page when `<SURFACE>` is `chat` and the `Artifact`
tool is in your tool list. The run flow lives in `SKILL.md`; the fetch loop in the command's
results doc. This file covers only the build, the publish and the reply. One new page per run;
write nothing between tool calls.

For a `niagara_results` run, check first that every entity's bootstrap was sent
(`results.niagara_results.md` §Step 6b). Send any that was not, and wait for it.

## Breakpoint holders (before the build)

The page's **Breakpoints** tab lets the user expand each breakpoint to see the holders paid in it.
The page can't fetch, so the holders are fetched now and baked in. **Only when Step 3 cached
`breakpoint_allocations_command`** — absent or `null` (every core run), skip this section; the tab
shows the breakpoint totals with no arrows.

- Count the breakpoints across every entity's cached `breakpoints`. **More than 20** → skip this
  section for the run; the tab shows totals only. Say nothing about it.
- Otherwise, once the fetch loop is done, fetch **every** breakpoint of every entity
  **concurrently** — the call in the results doc's §Breakpoint drill, with `grouping: "BY_HOLDER"`,
  that entity's `node_id`, and pages `1 … total_pages`. Don't narrate the calls.
- Set `breakpoints[i].allocations` on that entity's cached tier to the accumulated rows, verbatim,
  in page order. A breakpoint whose call fails keeps no `allocations` key (it shows without an
  arrow); don't retry, don't stop the build.
- Keep the rows cached: a later `"Show breakpoints"` reuses them instead of re-fetching.

## Share classes (before the build)

The page's **By share class** tab shows a `core_results` run's proceeds per share class, as the
Exit scenarios page does. **Only for `core_results`**; a `niagara_results` run skips this section.

- Once the fetch loop is done, fetch the run's `BY_TYPE` pages: the results doc's call with
  `grouping: "BY_TYPE"`, `page_size: 25`, `include_breakpoints: false`; page 1, then pages
  `2 … ceil(total_count / page_size)` **concurrently**, with the results doc's per-call error
  handling. Don't narrate the calls.
- Keep the accumulated rows, verbatim, in page order, for the entity's `share_classes`. If the
  fetch still fails after that error handling, send `share_classes: null` (the page shows no By
  share class tab) and don't stop the build.
- Keep the rows, and the `BY_TYPE` page 1's `grand_totals`, cached: a later `"Group results by
  security type"` reuses both instead of re-fetching.

## Build

Once per run, after the results doc's fetch loop holds every entity's pages (and, when fetched,
the breakpoint holders above). `<slug>` is the
company name lowercased with non-alphanumerics collapsed to `-`; `<outputs-directory>` is the
session outputs directory, or `/tmp` when none is set. Pass every value as **one JSON
object in a file** — never as `--flag` arguments. First `Write` the object to
`<outputs-directory>/waterfall-<slug>-<execution_id>.json`, exactly in this shape:

```
{
  "owner_kind": "FIRM",
  "owner_id": "<org_pk from Step 1>",
  "target_kind": "<locked from Step 2>",
  "target_id": "<locked from Step 2>",
  "execution_id": "<locked from Step 5>",
  "get_command": "<get_command from Step 3, exactly>",
  "target_name": "<company name from Step 2>",
  "root_name": "<the root display name, SKILL.md §Step 3>",
  "is_multi_entity": <true or false, from Step 3>,
  "inputs": [ {"label": "<Input>", "display_value": "<Value used>", "source": "<Source>"} ],
  "equity_value": "<EQUITY_VALUE as the raw decimal you sent in Step 5; the total of entity_values with several start entities>",
  "entity_values": [ {"name": "<ENTITY_VALUES row label>", "value": "<VALUE as the raw decimal you sent>"} ],
  "equity_by_entity": [ {"name": "<Entity>", "equity_value": "<decimal>", "cash_adjustment": "<decimal>", "debt_adjustment": "<decimal>", "adjusted_equity_value": "<decimal>"} ],
  "waterfall_date": "<WATERFALL_DATE, ISO>",
  "currency": "<currency from Step 3>",
  "base_url": "<base_url from get_current_user>",
  "entities": [
    {"display_name": "<name>", "is_root": true, "allocations": [ … ], "share_classes": [ … ], "breakpoints": [ … ], "proceeds": "<decimal>", "grand_totals": { … }}
  ]
}
```

Then build, on one line, exactly as written. `allowed-tools` matches the command text, so a
shell variable, a different path, or a line break makes the call ask for approval:

```
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/scripts/build_artifact.py" --config "<outputs-directory>/waterfall-<slug>-<execution_id>.json" --out "<outputs-directory>/waterfall-<slug>-<execution_id>.html"
```

- `calculated_without_conversion` — include this top-level boolean only when the Core
  results for this execution explicitly return true. Otherwise omit it.
- Escape a `"` or `\` inside a value as `\"` / `\\` (it is JSON).
- `currency` — leave the key out when Step 3 returned none.
- `entity_values` — only with several start entities: one entry per `ENTITY_VALUES` row, in row order,
  and `equity_value` is their sum, which the build checks. Leave the key out for any other run.
- `equity_by_entity` — only when the results doc's §Equity value by entity applies: one entry per row of
  that table, in its order, each amount the raw decimal the table shows (debt negated, a `null`
  adjustment as `"0"`) or `null` where it shows `—`. Leave the key out for any other run.
- `base_url` — the `base_url` field of `get_current_user`; reuse it if the session already called
  it, else call it once. Never type a host. If `get_current_user` fails, leave the key out.
- `exchange_rates` — optional top-level field for Core only. Copy page 1's nonempty list
  verbatim (from_currency, to_currency, rate as a string, rate_date). Otherwise omit it.
- `inputs` — one entry per row of this run's **Run inputs** (`inputs.md` §Run inputs), in order.
- `entities` — the results doc's `per_entity`, in `ordered` order (roots first, `is_root: true` on
  them only, all of them with several start entities). `allocations` is every accumulated `BY_HOLDER` row, verbatim, in page order;
  `share_classes` the rows fetched above, or `null` for a `niagara_results` run;
  `breakpoints` the cached array (each tier with its `allocations` when fetched above), or `null`
  when unavailable this run; `proceeds` and `grand_totals` verbatim.
  `core_results` → one entity: `display_name` the company name, `is_root: true`, `proceeds: null`.

> **Path.** Bash reaches the `${CLAUDE_PLUGIN_ROOT}` path above on Claude Code and Cowork; do
> not search for it first. Only if `uv run` reports that the file does not exist, find the
> script once (this call asks for approval) and run it from the path it prints:
> ```
> find /mnt/skills /sessions "$HOME" -type f -path '*carta-waterfall-modeling/scripts/build_artifact.py' 2>/dev/null
> ```

The script prints the output path. Never copy the skill folder, edit a file inside it, or
hand-edit the HTML; if the build fails, fall back (below).

## Publish

```
Artifact({
  file_path: "<path the build printed>",
  description: "Waterfall results for <company name>.",
  icon: "chart"
})
```

## Reply

The BLUF lead and the page link, nothing else. Use the single-entity lead in `SKILL.md`, or the
multi-entity one in the results doc's §BLUF lead ending _"Per-entity breakdown on the page."_
Render the equity value in Step 3's `currency` (e.g. `£1.00B`; no symbol when absent, per `SKILL.md` §Formatting rules). Then present the
follow-up menu. (The multi-entity lead with several start entities names each start entity's value and the total.)

**Batches** (several equity values on one date): build and publish one page per run, then list
the links together, each labelled by its equity value (its total, with several start entities); one BLUF line per run.

**If the build or the publish fails**, say one line — _"Couldn't open the results page, so here
are the tables."_ — and render **Run inputs**, the results doc's §Equity value by entity when it applies,
and this run's allocations inline per Step 6 from the pages already fetched.

## Sensitivity page

Reached from `sensitivity.<get_command noun>.md`, after every run's page is published. Build from
the config that step wrote, on one line, exactly as written:

```
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/scripts/sensitivity_tables.py" --config "<outputs-directory>/sensitivity-<slug>-<execution_id>.json" --out "<outputs-directory>/sensitivity-<slug>-<execution_id>.html"
```

```
Artifact({
  file_path: "<path the build printed>",
  description: "Sensitivity analysis for <company name>.",
  icon: "chart"
})
```

List its link after the run links, labelled **Sensitivity analysis**. If the build or the publish
fails, say one line — _"Couldn't open the sensitivity page, so here are the tables."_ — and print the
tables per `sensitivity.<get_command noun>.md`.
