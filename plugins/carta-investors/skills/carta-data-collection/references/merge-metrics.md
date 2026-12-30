# Merge one of the firm's metrics into another

A firm sometimes ends up with two metrics for one thing — "FTEs" and "Headcount (FTEs)" after a
rename, or one per spelling. This folds the **old** metric's history into the one the firm **keeps**,
so each company has one series.

The firm is already resolved and its settings already checked — `org_pk` comes from the skill's
Steps 1 and 2.

**This collects nothing.** No company is emailed and no request is sent. It moves values already
collected, and it points the firm's saved requirements and pinned metrics at the kept metric.

**The only write is the merge, and only after the user confirms the summary in Step 5.** Never move,
copy or delete a value any other way.

Both metrics are named by label. Never print a mnemonic or an id (`references/files-and-metrics.md`).

## Step 1 — Find the two metrics

```
read_tool({"name": "data_collection__list__metrics",
           "arguments": {"organization_pk": "<org_pk>", "includeDefaults": false}})
```

`includeDefaults: false` leaves out Carta's metrics. Match what the user named against `name`; keep
each row's id for the calls below. If a name matches nothing there, look it up once more without
`includeDefaults: false`: a match in that fuller list is a Carta metric (see below).

- **The old metric** is the one whose history moves. It is deleted if nothing is left on it, and
  hidden from the firm's list otherwise (Step 5).
- **The kept metric** is the one that stays.

**Confirm the direction whenever the words leave doubt.** "Merge FTEs and Headcount" does not say
which survives. "Fold FTEs into Headcount", "FTEs is the old name" and "rename FTEs to Headcount"
do. Ask in one `AskUserQuestion`:

> Which one do you want to keep? **FTEs** / **Headcount (FTEs)**

**Carta's metrics cannot be merged.** Whose a metric is comes from `owner_id`, as
`references/custom-metrics.md` explains. If either one is Carta's, say so plainly — "Headcount is one of Carta's metrics, so it can't be
merged" — and stop. Do not offer a workaround.

**Several old metrics into one kept metric is one merge per old metric**, previewed and confirmed
one at a time, in the order the user gave them. Say how many there are before starting. Never put
two old metrics in one confirmation.

## Step 2 — Preview

```
read_tool({"name": "data_collection__compute__kpi_merge_preview",
           "arguments": {"organization_pk": "<org_pk>",
                         "source_data_type_id": <old metric id>,
                         "target_data_type_id": <kept metric id>}})
```

If this command is not available to you, or it answers `merge_off`, merging isn't turned on for this
firm yet. Say so in one line ("Merging metrics isn't turned on for this firm yet.") and stop. Do not
retry, and do not move values any other way.

The answer carries `moving_reading_count`, `company_count`, `conflict_count`, `conflict_token`,
`conflicts_listed` and `conflicts_by_company`. A conflict is a company and period where **both**
metrics already hold a value. Each entry of `conflicts_by_company` has `company`, `entity_id`, its
full `conflict_count` and its `periods`, each with both values and its `slot`. `conflict_count` and
each company's count are always the full numbers; at most 500 conflicts are listed in all
(`conflicts_listed`), so a company's `periods` can be cut short. Keep `conflict_token`: Step 6 sends
it back. Some firms also get `merge_in_carta_url`, a link to this merge in Carta (Step 4). Say the
result in one line:

> Merging **FTEs** into **Headcount (FTEs)** moves 120 values across 30 companies. 6 other
> periods already have a value under both.

A preview that moves nothing is not a merge: say so and stop. Every other merge goes through
Step 3 first, conflicts or not. With no conflicts, check they are the same thing (Step 3), then go
to Step 5.

## Step 3 — Check they are the same thing

Compare the two before anything else. **Merging cannot be told apart from losing data if they
measure different things**, and the user may not have noticed.

Stop and ask when any of these shows:

- The names point at different measures — dates reported vs projected dates, revenue vs
  recurring revenue, headcount vs contractors.
- The units differ (a count vs a dollar amount, text vs a number). Compare both rows' `unit_type`.
- There are conflicts and they look unrelated (Step 4's "systematic" check).

> **FTEs** counts people and **Open roles** counts vacancies. Are these the same thing?
> `Same thing, merge` / `Different, stop`

Merge only on a clear yes. If the user says they differ, stop and checkpoint as the skill's closing
rule says for a declined action.

## Step 4 — Show the conflicts, never a wall

Name a company by its `company`; one the preview could not name reads as "a company without a
name on file" — never show its `entity_id`. Two companies can share a name: tell them apart by
`entity_id` in your own bookkeeping, and by an extra detail the user knows if both appear. Show the
period as the preview labels it.

**When `conflicts_listed` is less than `conflict_count`**, the periods are cut short. Say so to the
user ("the list shows the first 500 of 1,240 conflicts"). The default rule still covers every
conflict, listed or not. An exception can only name conflicts you were shown, so tell the user when
it cannot reach the rest.

**5 conflicts or fewer:** show each, both values side by side.

```
| Company | Period | FTEs (old) | Headcount (FTEs) (kept) |
|:---|:---|---:|---:|
| Acme | Q1 2025 | 7 | 5 |
```

**More than 5:** never list them. Show instead:

- Counts by company (each company's `conflict_count`) and by period, the top five of each, then
  "+ N more". Count each conflict once per grouping.
- Three or four examples with both values.
- Whether the differences look **systematic**: every period differs, or one side is always larger
  or always a multiple of the other, suggests two different measures. Say so, and return to Step 3.
  A few scattered differences look like re-entered numbers.

### Review them in Carta instead

**When the preview carries `merge_in_carta_url` and there are more than 5 conflicts**, Carta's own
merge dialog shows every conflict by company, with a choice per period and per company, which a
chat cannot. After the counts and examples above, ask in one `AskUserQuestion`:

> 40 periods have a value under both. How do you want to settle them?
> `Review them in Carta (Recommended)` / `Decide here with one rule`

- **Review them in Carta:** open `merge_in_carta_url` exactly as returned, as
  `references/companion.md`, "Opening it", opens a form's link. Give it as
  `[Open the merge in Carta](<merge_in_carta_url>)` only when the
  dialog did not open in Claude's panel. The dialog opens on the old metric; tell the user to pick the metric
  agreed in Step 1 as the one to keep ("pick **Headcount (FTEs)** to keep") and to confirm the merge
  there. Make no merge call for this pair: the merge is the user's, in Carta. With more old metrics
  to go, say which is next and preview it (Step 2).
- **Decide here with one rule:** go on below.

Without `merge_in_carta_url`, or with 5 conflicts or fewer, go straight on below.

### One rule, then exceptions

Do not ask one question per conflict. Ask for **one rule** for every conflict, in one
`AskUserQuestion`:

> For the 6 periods that have both, which value should win?
> `Keep Headcount (FTEs)'s` / `Keep FTEs's`

The user's answer is the default for every conflict, so it is always one of the two. Then ask for
exceptions to it in the user's words — "keep the old values for 2025", "keep the old value
for Acme". Take them as plain text; there can be none.

**Turn the exceptions into `resolutions` yourself**, by walking the preview's
`conflicts_by_company`: a company matches on its entry's `entity_id` (never on the name alone: two
companies can share one), a period on the `year` and `respective_int` of each of its `periods`'
`slot`. Each matching conflict becomes `{"slot": <the conflict's slot, unchanged>,
"choice": "keep_source"}` (the old metric's value) or `"keep_target"` (the kept metric's). Send the
slot exactly as the preview gave it.

**Say what an exception caught.** "Keep the old value for 2025" matching 40 conflicts is shown as
40, and one that matches none is reported as matching none, then asked again. If two exceptions
cover the same conflict, ask which wins.

## Step 5 — Confirm

Show the whole merge once, in labels:

```
| | |
|:---|:---|
| Moving | 120 values from FTEs into Headcount (FTEs), across 30 companies |
| Both have a value | 6 periods |
| Kept metric's value wins | 4 |
| Old metric's value wins | 2 (2025, and Acme) |
```

Then say what happens to what loses:

- A value that loses a conflict ends up on the **old** metric, and nothing is ever deleted. Where
  the kept metric's value wins, the old metric's value stays on the old metric. Where the old
  metric's value wins, the two swap: the old value moves to the kept metric and the kept metric's
  previous value moves onto the old metric.
- The old metric is deleted only if nothing is left on it, and hidden from the firm's list
  otherwise. Any conflict leaves its loser there, so with conflicts it is hidden. With none, it is
  deleted, unless values still stay on it (the same upload can already hold a value of the kept
  metric).
- The firm's saved requirements and any company's pinned metric switch to the kept metric.

Ask the confirmation question, end your reply, and wait. Never write in the same reply as the
question.

## Step 6 — Merge

```
call_tool({"name": "data_collection__mutate__merge_kpis",
           "arguments": {"organization_pk": "<org_pk>",
                         "source_data_type_id": <old metric id>,
                         "target_data_type_id": <kept metric id>,
                         "default_choice": "keep_target",
                         "conflict_token": "<conflict_token from the preview>",
                         "conflict_count": <conflict_count from the preview>,
                         "resolutions": [{"slot": {...}, "choice": "keep_source"}]}})
```

One call does the whole merge. `default_choice` is the rule the user chose in Step 4 —
`keep_target` for the kept metric's value, `keep_source` for the old one's. A merge with conflicts
always sends it. `conflict_token` is the preview's, copied
unchanged; it is required with `default_choice` and identifies exactly the conflicts the user
confirmed. Send `conflict_count` (the preview's count) alongside
`conflict_token` whenever you send `default_choice`; it only appears in the confirmation. With no
conflicts, send none of the three.
`resolutions` holds the exceptions only, and may be left out.

**`conflicts_changed` (409):** something changed since the preview, not only the count (a value
edited, or one conflict swapped for another), so nothing merged. Run the preview again, show what
differs, and confirm again from Step 5. Never resend the old token.

**A refusal names the reason.** Say it in words and stop:

- A standard metric, or the same metric on both sides: cannot be merged.
- The values do not fit the kept metric's type: say which units differ, and that the kept metric
  would have to hold the same kind of value. Do not change the metric's unit to make it fit.
- The old metric has sub-metrics: say it cannot be merged while it has them.

Never retry with different choices the user did not give.

## Step 7 — Report

The answer carries `merged`, `moved_reading_count`, `unresolved_conflict_count`, `unresolved_by_company`, `source_deleted` and
`source_hidden`.

Report what the answer says and compute nothing of your own. The preview's count is the clean moves
only. `moved_reading_count` counts every value re-pointed: the clean moves, plus both values of each
`keep_source` conflict (the old value moving to the kept metric and the kept metric's value moving
onto the old one). A `keep_target` conflict moves nothing. So it can exceed the preview's count.
The answer has no count of what stayed; do not give one.

With `source_deleted`:

> Moved 120 values into **Headcount (FTEs)**. **FTEs** is deleted, nothing was left on it.

With `source_hidden`, after the 6-conflict example (4 kept, 2 old):

> Moved 124 values. **FTEs** still holds the values that lost, so it is now hidden from the firm's
> list, not deleted.

A non-zero `unresolved_conflict_count` is a conflict nothing covered. Name how many and ask which side
keeps them, then preview again (Step 2) and confirm from Step 5: every merge that sends `default_choice` needs a token from a preview taken after the last write. With more old metrics to go, say which is next.

Offer nothing else unprompted. A merge does not send or change any request.
