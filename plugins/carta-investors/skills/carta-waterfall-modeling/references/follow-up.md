# Follow-up prompt & cuts (Waterfall Modeling)

The post-results menu and the handlers for each cut. `SKILL.md` §Follow-up prompt
points here once the holder table is rendered (chat) or the **Waterfall** tab is
written (excel). Table specs live in `references/rendering.<get_command noun>.md`
(the results shape — e.g. `rendering.niagara_results.md`); formatting in
`SKILL.md` §Formatting rules.

## Save inputs (before the menu)

Before the first "What next?" menu of a run, once per run — in a batch, once after the last run and,
when the user asked for one, its sensitivity analysis (§Follow-up prompt) — offer
to save its optional inputs when it had any and sent no `START_ENTITIES`, and the cached saved inputs (`SKILL.md` Step 3) are saved
inputs they differ from or empty `options` (`references/inputs.md` §Saved inputs). Otherwise —
including when the Step 3 read failed — go straight to the menu.

Ask **one** `AskUserQuestion` — options "Save inputs" / "Not now" — listing each optional input as
`• {label}: {value}` (an ENUM by its `choices[].label`, a `NESTED_LIST` by each row's `label`):

> Save these inputs for {company}? Your firm's next waterfall for {company} will offer them.

On "Save inputs", send the run's full `options` from Step 5 (a save replaces what was saved before):

```
call_tool({"name": "waterfall_modeling__mutate__saved_inputs", "arguments": {
  "owner_kind":  "FIRM",
  "owner_id":    "<org_pk from Step 1>",
  "target_kind": "<locked from Step 2>",
  "target_id":   "<locked from Step 2>",
  "options":     { /* the options sent in Step 5 */ }
}})
```

Success → _"Saved — your firm's next waterfall for **{company}** will offer these inputs."_ Set the
cached saved inputs to the optional entries of the `options` sent, with `saved_at` now, `saved_by`
null and no `dropped`. Then the menu.

- `409 saved_inputs_conflict` → "Someone else just saved inputs for **{company}** — save these
  instead?" Retry the same call.
- `400` → go to the menu, opening it with _Carta refused the save: "<message>"_, the `message` exactly
  as written.
- Any other error → "Couldn't save the inputs right now." Go to the menu.

## Follow-up prompt

A request to switch firm or company, at any point, runs the flow again from `SKILL.md` §Step 1 (firm)
or §Step 2 (company); nothing carries over from the old
context (target, options, saved inputs, execution).

**A requested sensitivity analysis comes first.** When the user asked to compare a batch's values
(`SKILL.md` §Running several scenarios at once), run `sensitivity.<get_command noun>.md` after the
last run's results; the menu waits until its tables are printed, published or written.

After rendering the holder table (or, in `excel`, after writing the **Waterfall** tab), present the
"What next?" menu with `AskUserQuestion` — **always**, every surface, regardless of how earlier inputs
were collected. Offer **every** in-scope option (§Repeating the menu) via `AskUserQuestion` — never in prose, never dropped,
never a "want X, or all set?" sentence. In `excel`, the "Group results by security type" and "Show only
my firm's holdings" cuts render **inline in chat — not written to the tab unless the user asks** (same
render-then-write-on-request pattern as the holder drill).

> "What next?"

### The menu (2 levels)

A **top menu** (what you show first, capped at 4) plus **groupings** that open a second
`AskUserQuestion`. Attach a description as subtext to any entry whose label is vague (marked below); if
the surface can't render subtext, append it bracketed in the label. Self-explanatory entries need none.

**Top menu** — priority order:

- **Explore the cap table** — opens the Explore sub-menu. Present **when the cap table offers an
  exploration**: an **LLC** cap table (non-empty `holders` in its summary fetch → holder drill, plus liquidation preferences),
  or **any corp** cap table. Subtext: _"Look deeper into this cap table."_
- **The cuts** — `Group results by security type` · `Show only my firm's holdings` · `Show breakpoints`
  (**chat only** — the **Waterfall** tab already prints each entity's breakpoints — and only when this
  run's breakpoints are cached). Shown individually
  when they fit, else collapsed into a single **See a different cut** — see **4-option cap**. Its subtext
  names only the cuts its sub-menu opens; with all three: _"Group by security type, filter to firm
  holdings, or show breakpoints for this same waterfall."_
- **Update holding values** — conditional: only when Step 3 returned `save_command`, this run sent no
  `START_ENTITIES` AND it isn't saved yet (never show one the backend didn't offer; never re-offer
  once saved). Subtext: _"Update
  your firm's current holdings values using these waterfall results."_
- **Download Carta's waterfall export** — only when the export is offered (`SKILL.md` §Step 3: Step 3
  returned `export_command`, surface `chat`). Subtext: _"Get the link to Carta's waterfall export of
  this run."_
- **No, I'm done** — always. In `excel`, your whole reply to it is one short line: no table, result or BLUF.

**Sub-menus** — each is a second `AskUserQuestion` = its leaves + `Back` (→ top menu); after any
sub-menu action renders, return to the top menu.

- **Explore the cap table** → leaves depend on the cap table: **LLC** → `Drill into a holder` ·
  `Show liquidation preferences` · `Back`; **corp** → `Show ownership by stakeholder` · `Drill into a
  holder` · `Show rights & preferences` · `Back`.
- **Save or export this run** → `Update holding values` and `Download Carta's waterfall export`, each
  only when offered, + `Back`. Used only when the **4-option cap** below puts them here.
- **See a different cut** → the surface's cuts + `Back` — chat: `Group results by security type` ·
  `Show only my firm's holdings` · `Show breakpoints` · `Back`; excel, or a run with no cached
  breakpoints, drops `Show breakpoints`, and §Repeating the menu can leave one out.

**4-option cap.** `AskUserQuestion` accepts at most 4 options. Count what's in scope: `Explore the cap
table` + the cuts (3 chat / 2 excel or with no cached breakpoints) + `Update holding values` + `Download Carta's waterfall export` +
`No, I'm done`. **If the total exceeds 4, collapse the cuts into `See a different cut`** (a lone cut stays its own entry). If it still
exceeds 4, put `Update holding values` and `Download Carta's waterfall export` under one `Save or
export this run` entry (subtext: _"Update your holdings or get the export link."_), so the export is
always reachable when offered. Never collapse a list that already fits (≤4). The resulting top menus
(each ≤4) for a run with cached breakpoints; a chat run without them has 2 cuts, so any row that then
fits in 4 shows `Group results by security type` · `Show only my firm's holdings` in place of `See a
different cut`, as the excel rows do:

| Surface | Cap table | Update offered | Export offered | Top menu |
|---|---|---|---|---|
| chat | yes | yes | yes | `Explore the cap table` · `See a different cut` · `Save or export this run` · `No, I'm done` |
| chat | yes | no | yes | `Explore the cap table` · `See a different cut` · `Download Carta's waterfall export` · `No, I'm done` |
| chat | yes | yes | no | `Explore the cap table` · `See a different cut` · `Update holding values` · `No, I'm done` |
| chat | yes | no | no | `Explore the cap table` · `See a different cut` · `No, I'm done` |
| chat | no | yes | yes | `See a different cut` · `Update holding values` · `Download Carta's waterfall export` · `No, I'm done` |
| chat | no | no | yes | `See a different cut` · `Download Carta's waterfall export` · `No, I'm done` |
| chat | no | yes | no | `See a different cut` · `Update holding values` · `No, I'm done` |
| chat | no | no | no | `Group results by security type` · `Show only my firm's holdings` · `Show breakpoints` · `No, I'm done` |
| excel | yes | yes | no | `Explore the cap table` · `See a different cut` · `Update holding values` · `No, I'm done` |
| excel | yes | no | no | `Explore the cap table` · `Group results by security type` · `Show only my firm's holdings` · `No, I'm done` |

The cap table's date is not on a menu: it changes only on request
(§`references/cap-table.llc.md` / `cap-table.corp.md`).

### Handlers

The three results cuts — `"Group results by security type"`, `"Show only my firm's
holdings"`, `"Show breakpoints"` — are shape-specific: run each per the command's results
doc §Follow-up cuts (`references/results.<get_command noun>.md`). The cap-table and save
handlers below are shared.

- `"Show ownership by stakeholder"` (corp; reached via **Explore the cap table** → `Show ownership by
  stakeholder`) → run the **Ownership by stakeholder** view in `references/cap-table.corp.md`
  §Ownership by stakeholder. Return to the top menu after.

- `"Drill into a holder"` (reached via **Explore the cap table** → `Drill into a holder`) → run the
  **Holder drill** flow for the shown cap table: **LLC** → `references/cap-table.llc.md` §Holder drill
  (only reachable when its summary fetch has a non-empty `holders` list); **corp** →
  `references/cap-table.corp.md` §Holder drill. Return to the top menu after.

- `"Show liquidation preferences"` (LLC) / `"Show rights & preferences"` (corp), reached via
  **Explore the cap table** → run the companion flow for the shown cap table: **LLC** →
  `references/cap-table.llc.md` §Liquidation preferences; **corp** → `references/cap-table.corp.md`
  §Rights & preferences. **In `excel`, the LLC flow's Cap Table write offer comes first** — then return
  to the top menu.

- `"Save or export this run"` → open its sub-menu; run the chosen leaf's handler below and return to
  the top menu.

- `"Update holding values"` → write the **full run** into Carta as
  the firm's holding values. See "Update holding values" below. (Only present when
  it is offered.)

- `"Download Carta's waterfall export"` → see "Download Carta's waterfall export" below. (Only present
  when the export is offered.)

- The user asks what a cell the Carta formulas wrote does (`excel`) → one `execute_office_js` (renderer
  pasted per `excel-output.md` §Carta formulas) returns `explain(binding, pages, <sheet>, <address>)`, with `binding` and `pages` read from the
  `wf:<execution_id>:spec:*` blobs and `<address>` one cell such as `C12`.
  Explain the cell from its `explains`, `row`, `heading` and `formula`; `null` → it isn't one of
  Carta's formulas; say so. Return to the top menu after.

### Repeating the menu

After each follow-up render, show the top-level "What next?" prompt again until the user picks "No, I'm
done". **Start from this run's full top menu (§The menu), never from the last menu shown**, and take out
only what this table says for the **last** thing shown. **What an earlier menu left out is back as soon as
something else is shown**: in chat, after `Show breakpoints` and then `Group results by security type`, offer
`Show breakpoints` again and leave out only `Group results by security type`.

| Last thing shown | Taken out of the next menu and its sub-menu |
|---|---|
| One whole cut (`Show breakpoints`: every entity's) | That cut |
| The export link, outside a batch | The export |
| `Show ownership by stakeholder`, `Show rights & preferences` or `Show liquidation preferences`, when only one cap table was shown | That view, from the **Explore the cap table** sub-menu only |
| Anything else: the breakpoints of only one of several entities, one breakpoint's holders, one scenario's export in a batch, a view of one of several cap tables, a holder drill, an error, an export still being prepared | Nothing: show the full top menu, every cut in it |

Then apply the **4-option cap** to the entries that remain. **One cut left → list it by its own name, never
under `See a different cut`.** If only `No, I'm done` would remain, take nothing out. An entry whose own condition no longer holds stays off.

**Explore the cap table** itself always stays on the top menu. After `Show ownership by stakeholder` → `Drill into a holder` · `Show rights & preferences` · `Back`.

For example, in chat with a cap table and neither the update nor the export offered:

| Just shown | Next top menu |
|---|---|
| `Group results by security type` | `Explore the cap table` · `Show only my firm's holdings` · `Show breakpoints` · `No, I'm done` |
| `Show only my firm's holdings` | `Explore the cap table` · `Group results by security type` · `Show breakpoints` · `No, I'm done` |
| `Show breakpoints` | `Explore the cap table` · `Group results by security type` · `Show only my firm's holdings` · `No, I'm done` |
| `Show breakpoints`, for only one of several entities or one breakpoint | `Explore the cap table` · `See a different cut` · `No, I'm done` |

With the export also offered, the top menu still has `See a different cut`, now with the cuts that remain:

| Just shown | Its subtext | Its sub-menu |
|---|---|---|
| `Group results by security type` | _"Filter to firm holdings or show breakpoints for this same waterfall."_ | `Show only my firm's holdings` · `Show breakpoints` · `Back` |
| `Show only my firm's holdings` | _"Group by security type or show breakpoints for this same waterfall."_ | `Group results by security type` · `Show breakpoints` · `Back` |
| `Show breakpoints` | _"Group by security type or filter to firm holdings for this same waterfall."_ | `Group results by security type` · `Show only my firm's holdings` · `Back` |

## Update holding values (only when offered)

Shown in the follow-up menu only when offered (§The menu's **Update holding values**). Writes the
**entire waterfall run** (the locked `execution_id`) into Carta as the firm's holding values —
**not** the cut currently on screen.

**Offer it at most once per run.** Once this run is saved, drop the option for the rest of
its follow-up loop (the success message says so).
It returns only after a **new** waterfall run (a new `execution_id`).

Menu option — label **"Update holding values"**; helper _"Update your firm's
current holdings values using these waterfall results."_

### Confirm first (echo the config, then one question)

Do **not** reprint the results table. First **echo the run config** in chat as a
short markdown bulleted list, so the user re-reads exactly what gets written:

- **Company:** {company name}{when `is_multi_entity` and `root` is not null: ` (via top-level entity {root display name})`}
- **Equity value:** {`EQUITY_VALUE` as **full** currency — e.g. `99,000,000.00` with the run's symbol,
  the table style per `SKILL.md` §Formatting rules, not the compact BLUF style}
  — with several start entities, one line per start entity instead, **{row label}:** its `VALUE` in
  the same style, then **Total:** the sum
- **Waterfall date:** {`WATERFALL_DATE` as `MMM d, yyyy`}
- {one line per input option: `**{label}:** {choices[].label}`, appending
  ` (default)` when the chosen value is that option's default}

Source every value from the Step 4 inputs cached this session (the results
responses don't carry them).

Then ask **one** consolidated `AskUserQuestion` — options "Update holding values"
/ "Cancel" (Cancel returns to the follow-up menu). Question text (only the
`{where}` clause varies by surface — `chat` → "the results above"; `chat` with a results page →
"the results page"; `excel` → "the {tab this run was written to} tab"):

> Update your firm's holding values for {company} from this waterfall run?
> This writes the proceeds shown in {where} into Carta. To overwrite
> later, run a new waterfall and update again.

**If a filtered or regrouped cut is currently displayed** (the user ran "Group by
security type" or "Show only my firm's holdings" since the full BY_HOLDER
results), add one clarifying line to the question: _"This updates from the full
waterfall run, not the current cut."_

### Post

On "Update holding values", call `save_command` (colon → `__`, opaque — never
type the engine name):

```
call_tool({"name": "<save_command with all ':' replaced by '__'>", "arguments": {
  "owner_kind":      "FIRM",
  "owner_id":        <locked from Step 1>,
  "target_kind":     "<locked from Step 2>",
  "target_id":       "<locked from Step 2>",
  "execution_id":    "<locked from Step 5>",
  "context":         "PORTFOLIO_VALUATION_MARK"
}})
→ response: { status, redirect_url }
```

### Render the result, then re-show the menu

Lead line by `status`:

- `status == "CREATED"` → _"Done — your firm's holding values for **{company}**
  now reflect this waterfall's proceeds."_
- `status == "UPDATED"` → _"Done — your firm's holding values for **{company}**
  have been updated with this waterfall's proceeds."_

Then, **only if `redirect_url` is a non-null absolute URL**, append the export
line — the URL **verbatim, exactly as returned**, after the colon; do **not**
wrap it in markdown, shorten it, or prepend a base URL:

> Export this data via the multi-entity waterfall report in the Carta Firm
> Reports Page: {redirect_url}

If `redirect_url` is `null`, **omit the export line entirely** — the lead line
stands alone. The update still succeeded; the user simply lacks the all-funds
view permission the report requires. Do **not** imply it was saved anywhere else.

**Mark this run as updated** — drop "Update holding values" from the follow-up
menu for the rest of its loop, and append one line so the change is clear (not a
bug): _"This waterfall run is saved. Run another waterfall scenario to update
again."_

Then repeat the follow-up menu (now minus the update option). Updating is not
"done".

### Error handling (never auto-retry)

- `409 execution_pending` → "The run is still finalizing — want me to try the
  update again?" Retry the same call.
- `role_required` (or `403`) → "You don't have permission to update holding values for this firm."
  Return to the menu.
- `not_found` (or `404`) with `details.error` = `target_not_found` → "That target couldn't be found or reached." Return to
  the menu.
- `501 save_context_not_supported` → "Updating holding values isn't supported for
  this run." Return to the menu.
- `502 target_lookup_failed` → `SKILL.md` §Error handling's line. Retry the same call.
- `500 waterfall_save_failed` → "Something went wrong updating — want me to
  retry?" Retry the same call.

`role_required` / `403` / `not_found` / `404` / `501` stop; `409` / `502` / `500` prompt first, then retry the same call.

## Download Carta's waterfall export (only when offered)

Prepares Carta's waterfall export of the **entire run** (the locked `execution_id`), not the cut on
screen; for a multi-entity run, the top-level entity's consolidated export, which holds every entity.
In `chat`, also followed whenever the user asks for it. In `excel`, reached only from the results
doc's §Excel — multi-entity output. In a batch, first ask via
`AskUserQuestion` which scenario, by its equity value (its total, with several start entities), and use that run's `execution_id`; keep one
`user_report_pk` per `execution_id`.

### Create

Skip when a `user_report_pk` is kept for this `execution_id`. Call `export_command` (colon → `__`, opaque),
never with a `node_id`, and keep the `user_report_pk`:

```
call_tool({"name": "<export_command with all ':' replaced by '__'>", "arguments": {
  "owner_kind":   "FIRM",
  "owner_id":     <locked from Step 1>,
  "target_kind":  "<locked from Step 2>",
  "target_id":    "<locked from Step 2>",
  "execution_id": "<locked from Step 5>"
}})
→ response: { success, user_report_pk }
```

### Get the link

Call `export_status_command` (colon → `__`, through `read_tool`):

```
read_tool({"name": "<export_status_command with all ':' replaced by '__'>", "arguments": {
  "owner_kind":     "FIRM",
  "owner_id":       <locked from Step 1>,
  "user_report_pk": <the kept user_report_pk>
}})
→ response: { status, user_report_pk, download_url?, expires_at?, report_url? }
```

- `complete` → write `{"company": "<company name>", "status": <the response, verbatim>}` (in a batch,
  add `"scenario": "<its equity value, or its total with several start entities, in compact form, as in its BLUF>"`) to
  `<outputs-directory>/export-<user_report_pk>.json` (`<outputs-directory>` as in `artifact-output.md` §Build), then run, on one line, exactly as written:

  ```
  uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-waterfall-modeling/scripts/export_link.py" --config "<outputs-directory>/export-<user_report_pk>.json"
  ```

  Its output, as is, is your **whole reply, and it ends your turn**: no prompt, question or tool call
  after it. If the script fails, your whole reply is `[Download Carta's waterfall export](<download_url>)`, or
  `[Open Carta's waterfall export in Carta](<report_url>)` when there is no `download_url`. Never show
  the URL itself. In `excel`, skip the script: reply with that link, then _"Open it, right-click each
  tab, and pick **Move or Copy** to bring it into this workbook."_
- `pending` → call it once more; still `pending` → _"Carta is still preparing it. Pick **Download
  Carta's waterfall export** again in a moment."_
- `error` → _"Carta couldn't prepare the export for this run. Pick **Download Carta's waterfall
  export** to try again."_ Forget the `user_report_pk`.
- `not_found` → forget the `user_report_pk` and create it again (§Create), once.

Never fetch or read the export. Then repeat the prompt it was picked from, or the menu per §Repeating
the menu: after `complete`, on the user's next message, unless it asks for something else.

### Error handling (never auto-retry)

- `409 waterfall_run_failed` → "This waterfall run failed, so it has no export. Run a new waterfall."
- `504 waterfall_still_computing` → "The run is still finishing — want me to try again?" Retry the
  same call.
- `502` → "Couldn't prepare the export just now — want me to retry?" Retry the same call.
- `400` → "Carta's export isn't available for this run. Your waterfall results aren't affected."

No export error stops the run: after its message (codes not listed here per `SKILL.md` §Error
handling), repeat the prompt or menu the download was picked from.
