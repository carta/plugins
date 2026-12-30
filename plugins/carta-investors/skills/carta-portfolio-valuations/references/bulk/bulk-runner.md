# Bulk Valuation Runner

Steps 3–7 of the portfolio valuations bulk path. Read this file when
entering bulk mode — either for a general portfolio run or a pre-selected
set of named companies. Creates draft valuations via `create:bulk` (new
drafts, and copy-from-previous for GPC).

---

## Step 3: Discover commands + render portfolio dashboard (bulk, many companies)

Used when the entry intent is general ("run all my valuations",
"review the portfolio") and there's no pre-selected company list.
Step 3.2 (data load + table render) lives in `SKILL.md`.

### Step 3.3: Present options, route by selection

The grouped portfolio dashboard from Step 3.2 (in `SKILL.md`) is now on screen. Print
a one-line bucket summary in prose, then suggest the two main paths as
plain text (same open-ended copy as `SKILL.md` Step 2.3).

#### Bucket summary (prose, one line)

Build dynamically from non-empty buckets only:

- Two or more buckets: `"**{N_eligible}** companies eligible — {N_draft} draft, {N_in_review} in review, {N_no_val} with no valuation."`, leaving out each empty bucket's count.
- One bucket: `"**{N_eligible}** companies eligible — {N_X} {label}."`
- No buckets: `"**{firm_name}**'s eligible companies all have final valuations."`

#### Suggest the two paths (plain text, open-ended)

After the bucket summary, suggest the two headline actions and leave the
prompt open, asked inline as plain text:

> What would you like to do next?
> - **Bulk-create draft valuations** — I'll open the runner to create drafts across the companies that need one (new and in-progress).
> - **Dive into one** — open a single company and work through it.
>
> Just tell me — or name specific companies.

Then route the free-text reply via the table below.

#### Intent routing

The reply is free text. Match on intent generously — the table below
covers the two headline paths and common freeform paraphrases.

| Reply intent | Action |
|---|---|
| Bulk-create (e.g. "bulk", "create drafts", "run them", "do the ones that need it") | All eligible companies → the plan (`references/md-table-runner.md` Step 7) |
| "just the drafts", "work on drafts" | Draft bucket → the plan (`references/md-table-runner.md` Step 7) |
| "just the in-review ones", "the ones in review" | In review bucket → the plan (`references/md-table-runner.md` Step 7) |
| "the no-val ones", "run new valuations" | No-val bucket → the plan (`references/md-table-runner.md` Step 7) |
| Dive into one (e.g. "dive in", "take a closer look") | Go to **Step 2.5 (dive into one)** in `SKILL.md` — ask which company in prose if not named |
| "pick specific companies", "let me choose", row numbers | Step 3.5 row-number picker |
| "run new for {name[, name…]}", "create one for Acme and BetaCo" | Filter no-val bucket to named matches → the plan (`references/md-table-runner.md` Step 7). If a name doesn't match an eligible no-val company, surface the mismatch and ask. |
| "everything", "all of them", "the whole portfolio" | All eligible companies → the plan (`references/md-table-runner.md` Step 7) |
| Mixed freeform (e.g. "add Zeta") | Pre-fill the bucket, append named matches, go to the plan (`references/md-table-runner.md` Step 7) |
| Ambiguous or unclear | Ask one short clarifying prose question. |

If a freeform reply names a single eligible company, treat it as
**dive-in intent** — route to Step 2.5 (dive into one). If the named
company is in the no-val bucket and the user clearly wants to bulk-create
a valuation for just it, run the bulk runner on that one company instead.

If zero eligible companies match the expressed intent, surface the
mismatch and re-ask. Do not silently fall through to "all."

### Step 3.5: Row-number resolution (when the user picks by hand)

Reached when Step 3.3's prose router detects a "pick by row number"
intent — e.g. "1, 3, 7" or "let me choose" or "I want specifics."
The grouped portfolio table is already rendered from Step 3.2 — do
**not** re-render it.

If the user hasn't yet provided row numbers, ask in prose:

> "Which companies should I work on? Pick numbers separated by commas
> (e.g. `1, 3, 7`), or `all`."

Resolve the row numbers against the numbered companies from Step 3.2.
Per Step 3.2, row numbers run as a **single sequence across the events
groups and the valuation groups** (Recent financing rounds / tender
offers / share transfers, plus every valuation group of `SKILL.md` Step 3.2's **Classify each company**, and No
valuation). The **No cap table access** and **No cap table** groups carry
no row numbers and are not pickable here. Each numbered entry holds
`corporationId`, `name`, and (later) the per-company config.

Then hand off the picked companies to the plan (`references/md-table-runner.md` Step 7),
which is the run's one confirmation.

If zero companies match the picked numbers, surface and stop.

### Valuation date

Ask the valuation date once for the entire run, inline as plain text.
Compute date shortcuts from today. **Every option must be today or
earlier.**

Ask (use "this valuation" if one company; "all valuations in this
batch" if many):

> **What date should this valuation be as of?**
> 1. **Today** — `{today's date}`
> 2. **End of previous month** — `{eom date}`
> 3. **End of previous quarter** — `{eoq date}`
> 4. **End of previous year** — `{eoy date}`
>
> Or tell me a specific date.

Wait for the reply.

**If the user picks one of options 1–4**: capture as
`runValuationDate` and proceed.

**If the user enters a custom date**: capture the entered value as
`runValuationDate` (YYYY-MM-DD).
Validate before proceeding:
- **Format check**: must be valid YYYY-MM-DD.
- **Future-date check**: must be today or earlier. If the user enters
  a future date, respond in prose with the next-valid-options:
  > "**{user's date}** is in the future. Today is **{today's date}**,
  > so the valuation date has to be today or earlier. Want to use
  > today, or pick a different date?"
  Then re-prompt with the four shortcut options + custom date.

If invalid for any reason, ask again in prose.

This date is applied to every company in the bulk request. Date conflicts
(a valuation already exists for a company on `runValuationDate`) are
handled by the API — each conflict comes back as a failed item in
the `read_tool({"name": "portfolio_valuations__get__bulk_status", "arguments": {"workflowId": "<workflowId>"}})` response. Surface them in the Step 7 results.

---

## Step 4: Per-company approach configuration

For each picked company (in order), ask the approach before moving to
the next company. This builds the payload for the bulk call in Step 6 —
no API calls happen here yet.

### 4.1 Valuation date

The valuation date was captured once for the whole run in Step 3
(`runValuationDate`). Apply it to every company silently — do not ask
per company.

### 4.2 Approach

Ask inline as plain text:

> **{company name}** — which valuation approach?
> 1. **GPC** — Guideline Public Company method. Comps and multiples are
>    set up afterwards.
> 2. **Manual EV** — Enter a known company value directly.
> 3. **Post-Money** — Use a recent financing round's post-money valuation.

Wait for the reply, then route by the answer below.

**If "GPC"**: set `valuationMethod = "GPC"`. No further questions.

**If "Manual EV"**: ask in prose — "What is the EV for **{company
name}**? (e.g. `15000000`)" Keep its exact decimal value, cents
included, as `companyValue`. Set `valuationMethod = "MANUAL_EV"`; the
value is applied in Step 6.3.

**If "Post-Money"**: ask in prose — "What is the post-money value for
**{company name}**? (e.g. `25000000`)" Keep its exact decimal value, cents
included, as `equityValueOverride`. Set `valuationMethod = "POST_MONEY"`;
the value is applied in Step 6.3.

Repeat for every company in the confirmed list. Once all companies have
an approach, proceed to Step 5.

---

## Step 5: Render initial state

Print a one-time run summary table before submitting the bulk request.
Wrap it in a fenced code block so it stands out visually from the surrounding chat:

```
# | Company        | Approach      | Status
--|----------------|---------------|--------
1 | Acme Corp      | GPC           | Pending
2 | BetaCo         | Manual EV     | Pending
```

For a single-company run, the table has one row. Put `(indirect)` after a company's
name when a dashboard row already in context gives its `holdingType` as `INDIRECT`.
Don't fetch the dashboard for this: with no row, show the name as given.

### Step 5.1: Show the run in the Draft valuations card

Every path that submits `create:bulk` comes here first, the table runner included
(`references/md-table-runner.md` Step 8.1). Show the run in the dashboard's Draft valuations card
before submitting, so the user follows each company there while the run works, when all four hold:

- the session holds the dashboard's widget id (SKILL.md **Page navigation → App tools need the
  widget id**);
- `list_widget_tools` listed `open_bulk_run_progress` for that widget (a dashboard opened on an
  older view has no such tool, and a call it doesn't list would retire the id);
- every company in the plan has the same valuation date, after any date overrides. Pass that
  date, the one every item sends as its `valuationDate`, as `valuation_date`. The run counts a
  valuation as created only on it, so a plan whose rows' dates differ would report the
  overridden rows as unfinished;
- no company in the plan is an LLC (`targetKind: "LLC_ISSUER"`): the tool refuses the whole run
  when one is.

Otherwise, skip this and every progress call below; the chat's status lines carry the run.

```
mcp__claude-device__call_widget_tool({"id": "<dashboard widget id>",
  "name": "open_bulk_run_progress",
  "args": {
    "valuation_date": "<the plan's one valuation date>",
    "companies": [
      {"company": "<targetId>", "sets_methodology": true, "sets_allocation": true}
    ]
  }})
```

- One `companies` entry per company in the plan, in the plan's order. Pass `company` as the
  company's `targetId` string from Step 6.1, its `corporationId`. `failures` and `set` name each
  company the same way.
- `sets_methodology` is `true` when the company's item carries a `methodology` in Step 6.1, and
  `false` when it copies the previous period (`copyFromPrevious: true`): the run sets no method
  for it, so it has no methodology step to report in `set`.
- `sets_allocation` is `true` only when the confirmed plan gives the company an allocation
  method (Step 6.3 **Allocation method**). Leave it out otherwise.
- An `open_bulk_run_progress` result marked as an error names the company it couldn't match: make no more progress calls
  for the run and carry on in chat. The view answered, so the widget id stays valid, and
  `refresh_page` follows each of the run's writes as usual.

Opening it moves the dashboard to its portfolio page (SKILL.md **Page navigation → Which page to
open** names this exception), opens the Draft valuations card, lists every
company in the plan there (before its draft exists, too), tints the card's header and puts a
spinner beside each company until the run finishes. A company reported in `failures` loses its
spinner but stays listed. The card shows no failure reasons: Step 7's results table gives them
in chat.

Each refresh re-reads the portfolio and the drafts' values from Carta, and answers how far the run
has got: a company's valuation is created once its latest valuation is on `valuation_date`. A new
valuation starts with the previous one's methods and allocation, so a methodology or allocation
counts as set only once it is named in `set`.

**Keep it current.** While the run shows, `refresh_bulk_run_progress` stands in for
`refresh_page` for the run's own writes (`references/dashboard-view.md` **Refresh it after a
change**). Call it, silently, with `failures` listing only the companies that failed since the
last call, each with the error text Step 7 will show, and `set` listing the steps set since the
last call: `methodology` once a company's value is written, `allocation` once its allocation
runs.

```
mcp__claude-device__call_widget_tool({"id": "<dashboard widget id>",
  "name": "refresh_bulk_run_progress",
  "args": {
    "failures": [{"company": "<targetId>", "error": "<why, as Step 7 shows it>"}],
    "set": [{"company": "<targetId>", "steps": ["methodology"]}]
  }})
```

Steps 6.2 and 6.3 say when. Leave `failures` or `set` out when it would be empty, here and in
`finish_bulk_run` (Step 7). Only a company
whose `sets_methodology` or `sets_allocation` is `true` reports that step.

When `refresh_bulk_run_progress` or `finish_bulk_run` answers that a company isn't in the run,
it recorded nothing: correct the company and make the call once more with the same `failures`
and `set`. Still call `finish_bulk_run` when the run ends. That answer comes from the view, so the
widget id stays valid (SKILL.md **Page navigation → App tools need the widget id**).

---

## Step 6: Bulk execution

### Step 6.1: Submit the bulk request

Call `call_tool({"name": "portfolio_valuations__create__bulk", "arguments": {"items": [...]}})` with **one `items` entry per
company**, each carrying `runValuationDate` as its `valuationDate`.

```json
call_tool({
  "name": "portfolio_valuations__create__bulk",
  "arguments": {
    "items": [
      {
        "ownerId": "<ownerId>",
        "ownerKind": "FIRM",
        "targetId": "<corporationId>",
        "targetKind": "CORPORATION",
        "valuationDate": "<runValuationDate>",
        "methodology": "<gpc | dcf | asset | invested_capital | ma | post_money | backsolve | other_indication_of_value>"
      }
    ]
  }
})
```

- **`ownerId` and `targetId` must be strings** (`"1"`, not `1`) —
  numbers fail validation with a `string_type` error for every item.
- Set **exactly one** of `methodology` or `copyFromPrevious: true` per
  item — never both. Use `copyFromPrevious: true` (and omit
  `methodology`) for the "Previous period" method; use `methodology`
  for every other method.
- **`methodology` keys are snake_case**, unlike `mutate:approaches`'
  camelCase keys — the camelCase form fails with "Unknown methodology
  keys."
- **Approach → `methodology` key mapping**:

  | Method           | `methodology` key         |
  |------------------|----------------------------|
  | GPC              | `gpc`                      |
  | Backsolve        | `backsolve`                |
  | Post-Money       | `post_money`               |
  | Custom Value      | `other_indication_of_value` |
  | M&A              | `ma`                       |
  | Manual EV        | `other_indication_of_value` |

  The server also accepts `dcf`, `asset` and `invested_capital` (not
  offered here). Never offer the deprecated `pre_seed_benchmarking` /
  `mid_round_benchmarking`.
- **The bulk API sets no value** (no `companyValue`, no
  `equityValueOverride`). Post-Money, Custom Value and Manual EV values
  are applied per company in Step 6.3.

Capture the `workflowId` from the response (`{status: "submitted",
workflowId}`).

If the call is rejected, surface the error message and stop. With the run showing in the Draft
valuations card, finish it first (Step 7 **Finish the run first**).

Tell the user:
> ⏳ Valuations are being created — this may take a moment…

### Step 6.2: Poll for completion

Call `read_tool({"name": "portfolio_valuations__get__bulk_status", "arguments": {"workflowId": "<workflowId>"}})` every
**10 seconds** (`sleep 10` between calls) until complete. Response shape:

```json
{
  "status": "completed",
  "workflowId": "<id>",
  "summary": { "created": 4, "errors": 1 },
  "results": [
    {
      "index": 0,
      "ownerId": "1",
      "targetId": "81",
      "status": "created",
      "projectId": 11,
      "candidateId": 12,
      "valuationId": 1589
    },
    {
      "index": 2,
      "ownerId": "1",
      "targetId": "235",
      "status": "error",
      "error": "OIP or conversion ratio is missing for share class \"Series A Preferred\""
    }
  ]
}
```

- `status` is `"pending"` while running, `"completed"` when done; treat
  anything else as pending.
- Per-item results are keyed by `targetId` (string) and carry
  **`projectId`/`candidateId`** (camelCase) — match on `targetId`, then
  pass them as `project_id`/`candidate_id` into Step 6.3.
- Failed items have `status: "error"` and an `error` message but no
  `projectId`/`candidateId` — there is nothing to follow up on for these;
  surface the `error` text directly in the Step 7 summary.
- A company that already has a valuation on its item's valuation date, draft
  or final, fails with `A valuation project already exists on {date}`. The run
  changes nothing on that valuation, and `bulk-results.md` says how to show
  the row and open it.

Stop when:

- **Complete** — the response contains final results for all companies.
  Proceed to Step 6.3, then Step 7.
- **Timeout** (60 minutes elapsed with no completion) — surface an
  error and proceed to Step 7 with whatever partial results are
  available.
- **Error** returned by the API — surface the error message and stop. With the run showing in
  the Draft valuations card, finish it first (Step 7 **Finish the run first**).

While polling, print a brief update each time:
`⏳ Still creating valuations… (checked {N}s ago)`.

With the run showing (Step 5.1), call `refresh_bulk_run_progress` once, when the poll comes back
**Complete**, passing every `error` item in `failures`. Don't call it after the polls before
that: no draft exists until creation is complete, so a refresh would show nothing new.

### Step 6.3: Set values and allocation methods for Post-Money and Custom Value companies

After the bulk run completes, set the value for every **Post-Money**,
**Custom Value** and **Manual EV** company; if there are none, skip this
step. **Manual EV is Custom Value** — same methodology, same
`mutate:custom_value` call with its captured `companyValue`. Skipping
this leaves the valuation at zero while the summary claims a value.

**Backsolve has no follow-up here.** Its project is created like any
other; only the transaction price (and its date and share class) is
set afterwards, in the Backsolve flow (`references/dive-in/backsolve/backsolve.md`),
and no command in the bulk run sets it. Show it as **created** with a
"set transaction price" note, never as failed or "can't be created in
bulk".

For each **Post-Money** company that succeeded in the bulk run, call
`call_tool({"name": "portfolio_valuations__mutate__post_money", "arguments": {...}})`:

```json
call_tool({
  "name": "portfolio_valuations__mutate__post_money",
  "arguments": {
    "ownerId": "<ownerId>",
    "project_id": <projectId from bulk status>,
    "candidate_id": <candidateId from bulk status>,
    "equityValueOverride": "<post-money value captured in Step 4.2, as a plain decimal string>"
  }
})
```

For each **Custom Value / Manual EV** company that succeeded, call
`call_tool({"name": "portfolio_valuations__mutate__custom_value", "arguments": {...}})`:

```json
call_tool({
  "name": "portfolio_valuations__mutate__custom_value",
  "arguments": {
    "ownerId": "<ownerId>",
    "project_id": <projectId from bulk status>,
    "candidate_id": <candidateId from bulk status>,
    "companyValue": "<custom value captured in Step 4.2, as a plain decimal string, e.g. \"129670555.40\">"
  }
})
```

Send `companyValue` as a string, and `equityValueOverride` above the same way.
Sent as a JSON number, a figure with cents is rejected ("Input should be a
valid integer, got a number with a fractional part") and nothing is saved; as a
string it saves exactly. No `$`, commas or other formatting in the string.

Print a status line for each:

```
`{Company}  → Setting post-money value...`
`{Company}  ✓ Post-money value  ({value})`
`{Company}  → Setting custom value...`
`{Company}  ✓ Custom value  ({value})`
```

On failure (after one retry): mark the company's row in the Step 7
summary with a note — `✓ Created · ❌ Value not set` — so the user knows
the valuation exists but needs the value set manually.

With the run showing (Step 5.1), call `refresh_bulk_run_progress` straight after each value that
is set, with that company in `set` as `methodology`, and after each one that fails, with that
company in `failures` and the reason `Value not set`.

**Allocation method.** When the confirmed plan gives a company an allocation
method (`, Waterfall allocation` or `, Common Stock Equivalent allocation`), run
it once the company's value is written. Skip it when the value wasn't set.
`✓ Allocation` means the allocation ran, so the standard scenario's
`allocation.isCompleted` is true: saving the method alone is not enough.

1. **Check the company supports it.** Call
   `read_tool({"name": "portfolio_valuations__get__configuration", "arguments": {"valuation_id": <valuationId from bulk status>}})`.
   `config.allocationMethodologies` is the only source for what the valuation
   can run (`references/dive-in/allocation.md` Gate 0). If the method isn't in
   it, write nothing, print
   `{Company}  ❌ Allocation not set ({method} isn't available)`, and give the
   row the `Allocation not set` note in the results table.
2. **Save it.**

   ```json
   call_tool({
     "name": "portfolio_valuations__mutate__allocation",
     "arguments": {
       "ownerId": "<ownerId>",
       "project_id": <projectId from bulk status>,
       "candidate_id": <candidateId from bulk status>,
       "allocationMethodology": "<WATERFALL | COMMON_STOCK_EQUIVALENT>"
     }
   })
   ```

   On failure (after one retry) print `{Company}  ❌ Allocation not saved`;
   the results table shows the row's Allocation as `Failed`.
3. **Run it**, as `allocation.md` Step 7 does after a save:
   `call_tool({"name": "portfolio_valuations__compute__allocation", "arguments": {"ownerId": "<ownerId>", "project_id": <projectId>, "candidate_id": <candidateId>}})`.
   If it still fails after one retry, keep the save and print
   `{Company}  ❌ Allocation not run`; the results table shows `Failed`.

Print `{Company}  ✓ Allocation  (Waterfall)` (or `Common Stock Equivalent`)
only when the compute succeeds. With the run showing (Step 5.1), call
`refresh_bulk_run_progress` once the compute succeeds, with that company in `set` as
`allocation`, or, when the allocation isn't available,
isn't saved or isn't run, with that company in `failures` and the reason the line above prints. A bulk run never sets OPM: it needs volatility
and time to exit, which the run doesn't collect.

Skip any Post-Money, Custom Value, or Manual EV company that failed in
the bulk run — the run returned no project to update.

---

## Step 7: Bulk run results

**Finish the run first.** With the run showing (Step 5.1), call `finish_bulk_run`
however the run ends: once Step 6.3 has finished, or straight away when `create:bulk` is
rejected or Step 6.2 stops on an error, with every unsettled company in `failures` and that
error. Pass any failure not reported yet in `failures` (a timeout's companies that never settled
included), and in `set` any step set since the last refresh. Finishing takes the spinners and the
tint off the Draft valuations card, which then holds only the drafts.

```
mcp__claude-device__call_widget_tool({"id": "<dashboard widget id>",
  "name": "finish_bulk_run",
  "args": {
    "failures": [{"company": "<targetId>", "error": "<why, as Step 7 shows it>"}],
    "set": [{"company": "<targetId>", "steps": ["allocation"]}]
  }})
```

Then call `refresh_page` once: the run's calls re-read only the portfolio and the drafts' values,
so this updates a company or valuation page the user moved to during the run.

Once Step 6.3's value writes have finished, read
`references/bulk/bulk-results.md` and follow it. That file builds the
**Bulk run results** table. It covers every row,
including failed ones (error text, plus a **Fix in Carta** link
unless it is a date conflict) and
Backsolve rows (created, with a "set transaction price" note, never shown as
failures). It also handles the **Dive in** hand-off into Step 2.5.

Don't start it earlier. Built before Step 6.3 lands, Post-Money and Custom
Value rows would show a zero EV.
