# Input collection — Waterfall Modeling

Step 4 detail: how to collect the run inputs from `available_inputs` (the catalog
`SKILL.md` §Step 3 returned). Walk `available_inputs`. Do not hardcode option names in
your plan; act based on each entry's `input_type` and `required` fields. Collect required
inputs first, then optional.

**Settle `START_ENTITIES` first**, when `available_inputs` lists it (§`START_ENTITIES`).

**Skip a `NESTED_LIST` option with no rows** — there is nothing to pick, so leave it out of
every prompt and the "Use defaults" label, and don't count it as an optional. When it carries
`unavailable`, first say so in one line, named by its `label`: `FORBIDDEN` → _"You don't have
access to {label} for this company, so this run goes without it."_; `ERROR` → _"I couldn't load
{label} right now, so this run goes without it."_

## Pre-fill first, then one combined question

Before asking anything, fill every free-text input (`EQUITY_VALUE` or `ENTITY_VALUES`,
`WATERFALL_DATE`, other required `DECIMAL` / `INTEGER` / `ISO_DATE` / `STRING`) you can from what the
user already gave, and ask only for what is still missing:

- **The user's message** — an exit or equity value (with several start entities, a value per
  company they name) and a date. A value given for the wrong company, or a range, is not a value
  for any row: ask for it, unless §`START_ENTITIES` applies.
- **Saved inputs** — per §Saved inputs below; they fill optionals only. They never carry
  `EQUITY_VALUE` or `ENTITY_VALUES`, so those always come from the user.
- **Values from earlier this session** — only as `EQUITY_VALUE`'s exception below allows.

Ask for everything still missing among the required inputs that are free text (`EQUITY_VALUE` or
`ENTITY_VALUES`, `WATERFALL_DATE` and any other required `DECIMAL` / `INTEGER` / `ISO_DATE` /
`STRING`) in **one prose message**: the `EQUITY_VALUE` question, or one question per start entity
(§`ENTITY_VALUES`), then the other missing ones, each phrased from its `label`. The user answers
them in one reply, and a reply that leaves one out is asked for that one alone. No free-text input
missing → skip the combined message and go on to the `ENUM`s and optionals below. Step 5 comes only
after every required input has a value and every optional is resolved.

Everything else keeps its own `AskUserQuestion` call: each required `ENUM` and each optional (below).
Never fold an `ENUM` or an optional into the combined message. An ENUM or optional the user already
named in their message is taken as given and not asked again, unless the run refused it
(`SKILL.md` §Step 5): then ask for it again, opening the question with Carta's `message` quoted
exactly, field names and fractions included, and offer nothing from the refused value.

## Order & method

**Required `ENUM` inputs** (`required == true`, no `default`): prompt each one
with its own `AskUserQuestion`. Always phrase the question as a short, full
sentence from the option's `label` — never output a bare field name (a quoted
Carta refusal `message` keeps its own), and
don't restate the choices in the question (they're already the options).
The widget accepts free-text input; use it for each required `ENUM` (the free-text
inputs that are missing go into the combined message above, not into a widget of their own):

- `ENUM` → options are the `choices[].label` values; the question is the
  short sentence from the option's `label`, e.g. `"How should time-based
  vesting be handled?"`.
- `DECIMAL` / `INTEGER` / `ISO_DATE` / `STRING` → part of the combined message above: phrase the
  question conversationally with a format hint.

**Optional inputs** (`required == false`, has a `default`; a `NESTED_LIST`
defaults to `None`): collect these after all required inputs.

- **The firm has saved inputs for this target** (Step 3's cached saved inputs, filtered per §Saved
  inputs) → open with one `AskUserQuestion` — "Use saved inputs" vs "Change one or more" vs "Reset to
  defaults" — in place of the prompts below. Label it "Use saved inputs ({saved})" (§Saved inputs)
  and spell it inline as for "Use defaults", with each saved value in place of the default and each
  kept `NESTED_LIST` row by its `rows` entry's `label`. On "Change", loop through them one at a time,
  with each saved value in place of the default. Otherwise, never offer "Use saved inputs" or "Reset
  to defaults".
- **2 or fewer optionals, none a `NESTED_LIST` with rows** → ask each directly, one at a time, the same
  way as required inputs. (The ENUM `(default)` marker on the matching
  choice already shows the default — don't add a separate "use defaults?"
  prompt.)
- **3 or more optionals, or any `NESTED_LIST` with rows** → open with one `AskUserQuestion` — "Use
  defaults" vs "Change one or more". On "Change", loop through them one at
  a time. **The resolved default value(s) must appear in the "Use
  defaults" label itself, never only in the description** (option-
  description subtext does not always render): spell each one inline,
  mapping each ENUM `default` to its `choices[].label`, e.g. `"Use
  defaults — Time-based vesting: Accelerate vesting; Performance-based
  vesting: None"`; semicolon-separate when there are several. `ASSUMPTIONS` is one item there,
  counted instead of spelled out (§`ASSUMPTIONS`).
- **The user already asked for one** — their request names something an optional's `label` or
  `description` covers (e.g. granting units from an authorized pool) → collect that optional
  directly, without the "Use defaults" prompt, then walk the rest as above.

## Saved inputs

Step 3's saved-inputs read: empty `options` → nothing saved yet. Any
error → saved inputs aren't available here. Either way, say nothing and collect the optionals as above. Use
only the `options` keys whose `available_inputs` entry is not skipped above (no rows or
`unavailable`), never `START_ENTITIES`, and within a `NESTED_LIST` only the rows still in its `rows` without a `locked_reason`;
name each other saved row with the `dropped` line below. None left → no saved inputs.

_{saved}_ is "saved by {saved_by.name} on {saved_at as ISO date}", or "saved on {saved_at as ISO
date}" when `saved_by` or its `name` is null. Before the prompt, print one line: _"There are saved
**{firm_name}** inputs for **{company}**, {saved}."_ Then one line per `dropped` row: _"**{label}**
({option's `label`}) is no longer available for this company, so this run goes without it."_ — or
_"A saved {option's `label`} row is no longer available for this company, so this run goes without
it."_ when `label` is null.

**Reset to defaults** — on that choice, or when the user asks to reset at that prompt, confirm
with one `AskUserQuestion` — "Reset to defaults" / "Cancel" (Cancel returns to the prompt):

> Reset your firm's saved inputs for **{company}**? Its next waterfalls start from the defaults.

Then:

```
call_tool({"name": "waterfall_modeling__delete__saved_inputs", "arguments": {
  "owner_kind":  "FIRM",
  "owner_id":    "<org_pk from Step 1>",
  "target_kind": "<locked from Step 2>",
  "target_id":   "<locked from Step 2>"
}})
```

Success → _"Reset — **{company}** runs on the defaults again."_ Set the cached saved inputs to
empty `options`. Any error → _"Couldn't reset the saved inputs right now."_ Either way, collect
this run's optionals from the defaults, as above.

## Run inputs

Keep the source with each value as you collect it, per company and scenario. On a change, replace
both. A typed replacement drops the cell even if the amounts match. Never ask for a source or
send one in `options`.

After the run, build **Run inputs** — `Input`, `Value used`, `Source` — in pre-run review order:

- One row per input the run used, including known defaults. Use the review's labels and formats.
  Skip unavailable options and locked rows. Never guess a default.
- For a `NESTED_LIST`, name each field used by its row and field labels. For `ASSUMPTIONS`, use
  the row label alone and show each value in its format (§`ASSUMPTIONS`), including model defaults.
- With several start entities, show each company's value, then the total (`Calculated`). Show
  each cap table choice by label, including the default when known.
- **Source** — the workbook reference per `SKILL.md` §Formatting rules (in Source only),
  `You` for a value the user gave without naming a cell, `Default` for an applied default, `Model default` for an
  assumption left at its default, `—` when unknown. Never infer the source from a matching value.
  Show `Saved inputs` for each saved value the user kept.

## Formatting by `input_type`

| `input_type` | What to collect & how to send                                                                                                                                                                                                                                   |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `DECIMAL`    | Free text (e.g. `123,123,213`, with or without a currency symbol). Strip any currency symbol, commas, and whitespace. **Round to at most 6 decimal places.** Send as a plain decimal string (e.g. `"123123213"` or `"123123213.50"`).                                        |
| `INTEGER`    | Free text. Strip formatting. Send as an integer string.                                                                                                                                                                                                         |
| `ISO_DATE`   | ISO `YYYY-MM-DD`. Accept whatever the user types and convert to ISO, using the current session date as the anchor for relative terms (e.g. `"next Friday"`, `"EoY"`). Never ask a separate question to confirm the conversion: the Step 5 pre-run review shows the resolved date and is the one place the user corrects it. |
| `ENUM`       | Render each `choices[i].label` to the user (never the `value`). `AskUserQuestion` with one option per `choices[i].label`. If the input has a `default`, append ` (default)` to the label of the matching choice. Send the matching `choices[i].value` in the body. |
| `ENUM_LIST`  | `START_ENTITIES` → **`START_ENTITIES` — where the run starts** below. |
| `STRING`     | Free text. Send as-is.                                                                                                                                                                                                                                          |
| `OBJECT`     | A row field: `VESTING` → **`PARTICIPATING_UNITS` — authorized-pool units** below. |
| `NESTED_LIST` | `ENTITY_VALUES` → **`ENTITY_VALUES` — one value per start entity** below. `ASSUMPTIONS` → **`ASSUMPTIONS` — the models' assumptions** below. Any other: see **`NESTED_LIST` — row inputs** below. Send a list with one object per chosen row: `[{"id": "<row id>", "<row_fields[].option>": "<value>", ...}]`, each value formatted by its row field's `input_type`. No rows chosen → omit the option. |

**Never show raw enum values to the user.** Always use `label` /
`description` (option level) and `choices[].label` (choice level). When
displaying a default for an ENUM input, find the `choices` entry whose
`value` matches `default` and show its `label`.

## `EQUITY_VALUE` — special handling

**Never suggest a company / exit / equity value yourself.** For any monetary input (notably `EQUITY_VALUE`),
don't pre-fill, offer amounts as options, or anchor on a placeholder like "1B" —
the user types the number. Any format hint is illustrative only, not a recommendation.

For `EQUITY_VALUE` specifically, when no prior values are surfaceable
(the common case), do **not** use `AskUserQuestion` at all — it forces
a multi-choice widget with a mandatory option list, which invariably
leads to either invented amount options (100M, 500M) or noise
like _"I need help with format"_. Just **ask the question in plain
prose**.

Name the entity the value applies to — **{root display name}**: _"What equity value
should I run the waterfall at for **{root display name}**? Enter the total exit or
liquidity value in {currency} (e.g. 10,000,000)."_ {currency} is Step 3's `currency`; when it's
absent, leave out "in {currency}". In the combined message, this is its first question. When `is_multi_entity`, tag it **(the
top-level entity)** so the user enters the top-level exit value, not the picked
sub-entity's — Step 3 already announced the structure, so don't re-explain it.

The user replies in their next message; the reply carries the value.

**This plain-prose, no-`AskUserQuestion` treatment is scoped to the combined free-text message
(§Pre-fill), `ENTITY_VALUES` and `NESTED_LIST` rows only** — not a session mode. The moment you have
the values, switch back: every `ENUM`, every optional **and every later prompt, including the Step 6
follow-up menu, uses `AskUserQuestion`**.

The **only** exception: if specific values for this same company surfaced earlier this session —
the user named one, a prior waterfall ran at one, or a valuation / spreadsheet lookup produced
some — surface those exact values as suggestions, and **only** those. Present every such value as
a discrete option and cite its source (e.g. _"Use one from earlier — {symbol}800M (low), {symbol}1.2B (base),
{symbol}1.6B (high) — or type your own?"_). If none exists for this company this session, no
suggestions — period.

A workbook value picked from earlier keeps its source (§Run inputs).

However the value arrives — typed, picked from earlier, or read from a spreadsheet — send it
as a `DECIMAL` (§Formatting by `input_type`): **round to at most 6 decimal places** and send a
plain decimal string, never a number.

## `ENTITY_VALUES` — one value per start entity

A required `NESTED_LIST` that stands in for `EQUITY_VALUE` when the run has several start entities
(`SKILL.md` §Step 3). Each row is one start entity: `id` (send) and `label` (its company; show).
Its row field is `VALUE` (required).

- **Ask, don't offer.** The `NESTED_LIST` table and "Use defaults" prompt do not apply: never show
  the rows as a table and never offer defaults or a saved value, since no row carries one. Ask in
  plain prose, one question per row in row order, each named for its company and never
  `AskUserQuestion`: _"What equity value should I run the waterfall at for **{row label}**? Enter the
  total exit or liquidity value in {currency} (e.g. 10,000,000)."_ (no "in {currency}" when Step 3
  returned none). Put them together in the one combined message above, and with the date when it is
  missing too. The user replies in their next message; each reply is that row's `VALUE`. Never suggest a value, as for `EQUITY_VALUE`, with the same one
  exception: values for this same company that surfaced earlier this session.
- **Every row is required.** Ask for each row; a row never goes unasked, left out or defaulted. A
  user who gives all the values in one message has answered every question that message covers.
- **Send every row**: `{"id": "<row id>", "VALUE": "<decimal string>"}` in row order, each `VALUE`
  formatted as for `EQUITY_VALUE` (§Formatting by `input_type`).
- **Never send `EQUITY_VALUE`** with it. Without `START_ENTITIES`, Carta takes the default start
  entities from the rows.
- **Saved inputs never fill it.** Step 3's saved-inputs read leaves required inputs out, so no row
  value comes back; ask every row afresh, and when a saved `options` still lists `ENTITY_VALUES`
  ignore it.
- **The total** is the sum of the rows' `VALUE`s, in Step 3's `currency`. Show it wherever the
  values are shown: the pre-run review (`SKILL.md` §Step 5), the results and the save confirmation.
  Add the values as decimals, never as floats.

## `START_ENTITIES` — where the run starts

Only when Step 3's options read lists `START_ENTITIES` and carries no `currency_unavailable_reason`:
otherwise the run starts where Step 3 says, and never send `start_entity_ids` or `START_ENTITIES`.
When that read lists no `START_ENTITIES`, carries no `currency_unavailable_reason`, and the user named a
start that is not where the run starts, say in one line before asking for any input: _"I can't start
this run at **{named company}**."_ A value the user gave for that company is not used: ask for
`EQUITY_VALUE` or `ENTITY_VALUES`, whichever is listed, as for any missing input.

Each choice is a company of the deal group. The
**default start entities** are the `ENTITY_VALUES` rows of Step 3's options read, else its `root` (the
choice whose `value` is its `issuer_id`). They stay when a later read replaces that answer.

- **Never ask for it** unless a line below or `SKILL.md` §Step 5 says to ask which companies the run
  starts from. Leave it out of the input questions and the "Use defaults" label, and don't count it as
  an optional; the pre-run review shows it (`SKILL.md` §Step 5).
- **Asking which companies the run starts from:** in plain prose, never `AskUserQuestion`, naming each
  `START_ENTITIES` choice of Step 3's options read by its `label`.
- **The user gives an equity value for a company among its `choices` that is not a current start
  (the default start entities, or the chosen starts while one holds), or says where the run starts**
  (e.g. "start from {company}") → the chosen starts are the companies they gave values for or named; a
  default start entity they gave no value for, or asked to leave out, is left out. Don't ask.
- **A chosen start holds** for the rest of the flow, later runs included, until the user moves it. A
  start changed at the pre-run review is settled as above, and its values asked again.
- **No start chosen, or the chosen starts are the default start entities** → leave `START_ENTITIES` out of
  the run; the pre-run review still shows the default start entities on its "Starts at" line. If a read for
  chosen starts has replaced Step 3's answer, use Step 3's first answer again; only when you no longer
  have it, read the options again with Step 3's call (no `start_entity_ids`). Nothing else below applies.

Otherwise read the options again for the chosen starts: Step 3's `get:options` call with one more
argument, `"start_entity_ids": "<chosen choices' values, comma-separated>"`. Its answer replaces
Step 3's whole options answer (everything `SKILL.md` §Step 3 caches from it) for the rest of the
flow; keep Step 3's first answer too. Then say in one line where the run starts:
_"This run starts at **{chosen labels}** and covers them and the companies their proceeds flow down to."_
The answer carries `currency_unavailable_reason` → in place of the line above and Step 3's `currency`
line, ask in plain prose which companies the run should start from, opening with that text word for word
on its own line.
`400 invalid_start_entities` → ask in plain prose which companies the run should start from, opening
with _Carta refused the run: "<message>"_, the `message` exactly as written; the reply names the chosen starts. Any other error is handled as in Step 3.

Collect the rest from that answer, with one value per chosen start:

- It lists `ENTITY_VALUES` (several chosen starts) → ask each row as §`ENTITY_VALUES` says.
- It lists `EQUITY_VALUE` (one chosen start, its `root`) → ask it as §`EQUITY_VALUE` says, and send it
  as that start's one `ENTITY_VALUES` row: `[{"id": "<the chosen choice's value>", "VALUE": "<decimal
  string>"}]`, never as `EQUITY_VALUE`. Everywhere else the skill names `EQUITY_VALUE`, use that
  value.

Send `START_ENTITIES` as the list of chosen choices' `value`s, in `choices` order, beside
`ENTITY_VALUES` with one row per chosen start, keyed by its id.

## `CASH_AND_DEBT_ADJUSTMENTS` — cash and debt per entity

An optional `NESTED_LIST`, one row per entity: collect it by §`NESTED_LIST` — row inputs, with these:

- Name the currency in the ask: _"Which entities should I adjust for cash or debt? Give the number
  and the cash and/or debt amount in {currency} for each (e.g. 1 with 2,000,000 cash)."_ {currency}
  as in §`EQUITY_VALUE`.
- A chosen row needs a cash or a debt amount: ask for it before Step 5, and never send a row with
  only its `id`.

## `PARTICIPATING_UNITS` — authorized-pool units

An optional `NESTED_LIST`, one row per pool: collect it by §`NESTED_LIST` — row inputs, with these:

- **`VESTING`** (`OBJECT`) goes only on a row whose `facts.pool_vesting_available` is true; any other row is
  sent without it, even when the user names a template for it.
- Templates come from Step 3's `vesting_schedule_templates`: when any are listed, for each chosen row that takes
  `VESTING` and has no template, or none, named, ask which with `AskUserQuestion`, its question listing each
  template by its `name` (_"also vests on a performance condition"_ beside one with a `performance_condition_id`),
  or none to include its units fully vested.
- Send `"VESTING": {"template_id": "<the template's id>"}` on that row, adding `"start_date"` (`ISO_DATE`) only
  when that row has one, typed or kept from saved inputs; show the template by its `name`, with any start date,
  never its `id`. The `VESTING` row field's `description` also offers an explicit schedule and performance
  conditions: send neither.
- Vesting given for a row but not sent (a schedule of the user's own, a start date with no template, a template
  not listed, a pool that can't take one) → that row's line in the pre-run review says so, and so does the reply.

## `ASSUMPTIONS` — the models' assumptions

An optional `NESTED_LIST`: one row per assumption a company's waterfall model declares. Each row is one
assumption: `id` (send), `label` (its company and assumption; show) and `defaults.ASSUMPTION_VALUE`
(its default). Its row field is `ASSUMPTION_VALUE`.

- **Show a value in its row's `facts.format`**: `PERCENT` is a fraction, shown ×100 with two decimals, or
  more when the value needs them (`"0.08"` → `8.00%`, `"0.123456"` → `12.3456%`); `MULTIPLE`
  is the number with an `x` (`"2.5"` → `2.5x`); `CURRENCY` as a `_value` fact;
  `NUMBER`, or any other format, as a `_quantity` fact (§`NESTED_LIST`).
- **"Use defaults"** names them as one count: `{N} assumptions at their model defaults` (`1 assumption
  at its model default`), N the rows without a `locked_reason`; none → leave them out.
- **On "Change"**, render the rows as §`NESTED_LIST` says, with these columns only: `#`, the row
  `label`, Default (its default, in its format), Help (`facts.help`; blank when absent) and Locked. Then
  ask in plain prose: _"Which assumptions should I change? Give the number and the new value for each
  (e.g. 2 at 3x)."_
- A percent (`8%`, or a bare `8`) is sent as a fraction (`"0.08"`); a multiple (`3x`, or a bare `3`) as
  the plain number (`"3"`). Never check a value against `facts.min` or `facts.max`: the run refuses one
  out of range (`SKILL.md` §Step 5).
- Send `{"id": "<row id>", "ASSUMPTION_VALUE": "<decimal string>"}` for every row whose value, typed or
  kept from saved inputs, differs from its `defaults.ASSUMPTION_VALUE`. A row at that default is **not**
  sent.

## `NESTED_LIST` — row inputs

Render `rows` as a numbered table — `#`, the row `label`, then one column per `facts` key
(Title Case; `*_percentage` facts are fractions — show them ×100 as `X.XX%`, so `"1"` →
`100.00%`; a fact whose key ends in `_quantity` is a unit count — show it with thousands
separators, dropping zero decimals but keeping real fractions and the sign, so `"781707.0"` →
`781,707`, `"12.5"` → `12.5`, `"-50"` → `-50`; a fact whose key ends in `_value` is money — show
it as currency in Step 3's `currency` (no symbol when absent), with thousands separators and at least
two decimals, keeping any more the value has, so `"1.25"` → `$1.25`, `"0.0045"` → `$0.0045`,
`"1000"` → `$1,000.00`, or `£1.25` for GBP). Never show row `id`s, a fact whose key ends in
`_id`, or a fact column where any row's value is an underscore-joined UPPER_SNAKE_CASE code (e.g.
`NOT_RECOGNIZED`, `PER_UNIT_THRESHOLD`) — these are raw values, not for the user; short all-caps
labels such as an interest-type prefix (`PSU`) stay. Rows with no `facts` still get the table, with
only `#` and the label: never a bulleted or numbered list. Then ask in plain
prose, phrased from the option's `label` and naming each `row_fields[].label` in the
format hint: _"Which performance conditions should I recognize? Give the number, payout
percentage, and recognition date for each (e.g. 1 at 50% on 2026-12-31)."_

- A percentage (`50%`, or a bare `50` for a percentage field) is sent as a fraction
  (`"0.5"`).
- A row field the user leaves out → the row's `defaults` value; otherwise
  `PAYOUT_PERCENTAGE` → the row's `max_payout_percentage`, `RECOGNITION_DATE` →
  `WATERFALL_DATE`, and any other non-required row field is left out.
- A row with a `locked_reason` can't be picked: show the reason in a last **Locked** column
  (blank on other rows), and never send its `id`. If the user's pick includes a locked row (by
  number, label, range or "all"), say its reason and ask again.
- "None" → omit the option.

**A row with `choices`** carries its own set for one of its fields. Add one more table column
listing them as `a`, `b`, `c`… per row (`1a`, `1b`, …); show, default-mark and send them as
for `ENUM` (§Formatting by `input_type`), with `defaults[<field>]` as the default. Ask for
the letter per row the user wants different from default, phrased from the option's
`label`: _"Which cap tables should I use? Give the letter for each entity you change (e.g.
2b)."_ A row the user doesn't name keeps its default and is **not** sent — only rows
changed from default go in the list.

Build the `options` dict by taking each entry's `option` field as the key
and the collected/mapped value as the value — then continue to `SKILL.md` §Step 5.
