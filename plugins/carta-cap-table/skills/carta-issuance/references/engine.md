# The issuance engine — the rules the run builds on

Read this with [companion-surface.md](companion-surface.md) at the start of every run. That file
is the run; this one holds what it builds on: the preflight, the file import, the reference data
and its gates, row resolution and the payload.

**A run with no issuance app is not a degraded run.** It needs nothing this session lacks: never
report it as unavailable, never offer to start a dev server, and never say it is blocked on a
CLI, a tool or a connection.

Two more reads, each at its own moment:

- **[payload-reference.md](payload-reference.md)** — the authoritative field contract: types,
  formats, picklists, autofills, date quirks. Read it **before
  [Phase 1](#phase-1--resolve-each-row--reconcile-share-classes)**. Nothing earlier builds a
  payload, and it is the largest file the run reads.
- **The type-specific row file waits for `security_type`.** Read
  [option-grant-fields.md](option-grant-fields.md), *or*
  [certificate-fields.md](certificate-fields.md), *or* [piu-fields.md](piu-fields.md), *or*
  [other-types.md](other-types.md) for the other six types, once that
  resolves — exactly one, and never before.

---

## Engine hard rules

[SKILL.md § Hard rules](../SKILL.md#hard-rules) binds on every run and still binds here. These
five bind too, because they govern building the rows and the payload.

1. **The field contract lives in [payload-reference.md](payload-reference.md).** Read it before
   constructing any payload. No invented keys.
2. **Templates only — no custom payloads** for legends, acceleration, or exercise periods:
   *"Custom \<thing\> isn't supported here. Set it up in the Drafts UI in the Carta app."* Then
   stop. Do not save a draft for it unless the user asks for one. Vesting terms that no company
   schedule matches are not a stop: create the schedule as
   [new-vesting-schedule.md](new-vesting-schedule.md) says.
3. **No id sniffing.** Required values come from the files or user input, the stakeholder
   roster this run resolved against, a habit Carta computes (`issuance_defaults`, such as the
   most used vesting schedule, and `draft_set_init.lastThresholds`, the last PIU's thresholds),
   or a documented default. Never read other grants or certificates by hand to find a value.
   If none applies, the value is an item in the card after the save
   ([companion-surface.md § 6](companion-surface.md#6-ask-whats-missing-once)).
4. **Pre-save assertion.** Before *any* `save_drafts` call, walk every row
   and confirm each `always` field (per [Row templates](#row-templates)) holds a non-null value.
   If one is missing, recover **before** the call, in order: (a) the row template's documented
   default; (b) re-run the stakeholder lookup (`detail=full`) and re-stamp
   `issue_date_relationship` / `email` / `stakeholder_kind`; (c) `AskUserQuestion`.
   Both failures are **silent**: `save_drafts` accepts incomplete rows, and at issue time a row
   with `stakeholder_id=null` slips duplicate detection and creates zero securities, yet returns
   success. **Never offer to save past a missing
   `always` field, and never describe the server's tolerance to the user as an option**: *"Carta
   will accept these rows but they'll fail validation"* is not a choice to offer.
5. **Never ask who the grantees are before the rest.** A missing recipient is one open input
   among the others, never a gating question ahead of them.
   - **A bare "N \<securities\>" is a quantity, not a headcount.** *"100 option grants"*,
     *"100 certificates"* — the server's `quantity` field counts shares/options for **one**
     recipient, so with no named people and no plural-**person** language, build **one** row
     with `quantity` already set to N.
   - **Only open multiple rows when the language counts people** — *"100 employees"*, *"grants
     for 100 new hires"*, or an explicit list of names.
   - Two questions that are real forks, **not** this forbidden one: an ambiguous
     quantity-vs-headcount (rare), and *"which file did you mean?"* when the prompt referenced
     a file and [Phase 0.25](#phase-025--ingest-an-uploaded-file) found zero or several
     candidates, or the workbook has several importable sheets. Never ask *who* is in the
     file, and never ask in place of parsing a path the prompt already gave.

The incidents behind these rules are in
[incidents.md](incidents.md). Read it before weakening any of them.

---

## Voice & defaults

<!-- No [PATTERN carta-writing-style] block: the rules below are what this skill's
     user-facing text needs (Carta's date, no raw ids, jargon explained
     on first use), and the shared pattern does not cover them. -->

- **Today is Carta's date, never the session clock.** Every issue date or board approval date
  that means "today" is `knowns_seed.today_iso` from the `issuance_init` response. The clock
  can be a day ahead of Carta, and Carta refuses a future issue date. When the user names no
  date or says "today", send no `issue_date` to `issuance_init`, and take the date from the
  response.
- **Show the full text of legally binding values** (e.g. the legend body), not just the
  template name.
- **Dates display as `MM/DD/YYYY`** everywhere the user sees them. Payload formats follow
  [payload-reference.md](payload-reference.md). Never quote a draft set's Carta name (such as
  `Drafts 2026-11-12 06:18`): say "the draft set".
- **Explain jargon on first use** (Rule 144 date, Section 4(a)(2), INDIVIDUAL, legend). The
  first time a question, a card item's `body`, a *What I drafted* line, a stop or an after-issue
  note names a term of the table below, add its sentence there. In *What I drafted*, the sentence
  goes at the end of the line that names the term, and the line limit still holds. In chat, link
  that mention to the term's help article, as `[409A](<article>)` in a template or an example. A
  card's `body` gets no link. Outside the US, a 409A is the FMV: give the FMV sentence and no link.
- **No raw ids or payload field names in customer-facing text — ever**
  ([SKILL.md hard rule 8](../SKILL.md#hard-rules)).

| Term | Sentence | Help article |
|---|---|---|
| ISO and NSO (US companies only) | Employees can get ISOs, which can have tax benefits. Consultants, advisors and non-employee directors get NSOs. | |
| Cliff | Nothing vests before the cliff. | |
| RSA Purchased and Not purchased | Purchased: the holder paid, or got the shares for services. Not purchased: the holder pays later. The issue date stays empty until then. | |
| PIU threshold | The value on the issue date, per unit or for the whole company. The holder gets only the growth above it. | |
| PIU threshold type | Per unit: a value for each unit. Total company value: one value for the whole company. | |
| SAR | A SAR gives the holder the rise in share value above the base price, in cash or in shares. The holder pays nothing to exercise. | |
| CBU Dilutive | Yes: the units use shares from an equity plan or a share class. No: the units use no shares, for example cash-only units. | |
| CBU base value | The unit value on the grant date. The payout is the growth in value above it. | |
| 409A (US companies only; elsewhere use FMV) | A 409A is an independent appraisal of the fair market value (FMV) of one common share. An exercise price below it can cause tax penalties. | https://support.carta.com/s/article/need-409a-valuation |
| FMV (outside the US) | The FMV is the fair market value of one common share. The exercise price is usually the FMV on the grant date. | |
| Equity plan and its pool (say units for PIUs and CBUs) | The plan your board approved to give equity awards. Its pool is the number of shares you can grant from it. | https://support.carta.com/s/article/setup-an-equity-plan |
| Board consent | A board consent is a written approval that your directors sign, in place of a vote at a meeting. | https://support.carta.com/s/article/issuing-option-grants-through-board-consent |
| 83(b) election (US companies only) | An 83(b) election lets the holder pay tax on the value at issue, not as it vests. | https://support.carta.com/s/article/form-83b-option-exercises |

---

## Phase 0 — Preflight

**A request that states nothing to issue** has already had
[the source question](../SKILL.md#ask-where-the-details-are), before this phase. If it hasn't,
ask it before Step 1.

Four steps, in order, **all before any user interaction and before gathering any input.** These
steps are the only round trips this preflight may spend: one `ToolSearch`, one
`list_accounts` (plus at most three disambiguation probes), one `issuance_init` that
doubles as the account-level hard stop and as Phase 0.5's reference-data fetch, and one
`get_current_user` for `BASE_URL` and one `cap_table:get:company_profile` for the country, both in
the same message as `issuance_init`. For a UUID prefix or another name that gives no environment,
beside another server, its `get_current_user` goes first, alone. A server switch adds one `ToolSearch` and
one `get_current_user`
([SKILL.md § The connected Carta](../SKILL.md#the-connected-carta-must-be-the-intended-carta)).

### Step 1 — Load every tool in ONE ToolSearch call

```
ToolSearch: "select:mcp__carta__read_tool,mcp__carta__call_tool,mcp__carta__search_tools,mcp__carta__welcome,mcp__carta__list_accounts,mcp__carta__get_current_user,mcp__carta__cap_table__get__draft_set_companion,mcp__carta__cap_table__mutate__apply_plan,mcp__carta__view_remote_inline,mcp__carta__view_remote_panel,mcp__carta__skill_checkpoint"
```

`mcp__carta__` is the placeholder prefix ([Step 2](#step-2--command-names-and-base_url)):
substitute the prefix
[SKILL.md § The connected Carta](../SKILL.md#the-connected-carta-must-be-the-intended-carta)
picks; the names after it never change. Zero matches on the literal `mcp__carta__`
names means the wrong prefix, not a disconnected server — re-run the `select:` with that prefix.

**This call is the only place this skill concludes anything about the connection.** Only when
no tool ending in `read_tool` / `call_tool` / `list_accounts` / `welcome` exists, under any prefix, is Carta
gone: say so and stop. Everything else that looks like an answer is not one
([SKILL.md § Do not diagnose the Carta connection](../SKILL.md#do-not-diagnose-the-carta-connection)).

`view_remote_inline`, `view_remote_panel` and
`cap_table__get__draft_set_companion` serve [the run](companion-surface.md): a host with no app
lists no `view_remote_panel`, and that is never a connection signal. `cap_table__mutate__apply_plan`
is the issue ([SKILL.md § Issue](../SKILL.md#issue)). `skill_checkpoint` logs each hand-off
([SKILL.md § Log each hand-off](../SKILL.md#log-each-hand-off-to-the-drafts-page)).
**Every tool is loaded here, up front**, so no call after the user confirms waits on a load.

**Don't call `search_tools` in the hot path.** [Step 2](#step-2--command-names-and-base_url)
names every command, and `read_tool` / `call_tool` reach them all. `search_tools` is for a
command that table doesn't name.

### Step 2 — Command names and `BASE_URL`

Reads go through `read_tool` and writes through `call_tool`. Both take `name` and `arguments` —
and the name carries **double underscores** where this skill's prose uses colons:

```
mcp__carta__read_tool({"name": "cap_table__get__issuance_init",    "arguments": {…}})
mcp__carta__call_tool({"name": "cap_table__mutate__save_drafts",   "arguments": {…}})
```

This is the authoritative spelling table. Translate every command name in this file the same
way; `arguments`, never `params`. Names this skill once got wrong are marked.

| Prose form | Wire name |
|---|---|
| `cap_table:get:issuance_bootstrap` | `cap_table__get__issuance_bootstrap` |
| `cap_table:get:issuance_init` | `cap_table__get__issuance_init` |
| `cap_table:get:company_profile` | `cap_table__get__company_profile` |
| `cap_table:get:issuable_field_manifest` | `cap_table__get__issuable_field_manifest` |
| `cap_table:list:stakeholders` | `cap_table__list__stakeholders` |
| `cap_table:list:equity_plans` | `cap_table__list__equity_plans` |
| `cap_table:get:equity_plan` | `cap_table__get__equity_plan` |
| `cap_table:get:certificate_share_classes` | `cap_table__get__certificate_share_classes` |
| `cap_table:get:document_sets` | `cap_table__get__document_sets` |
| `cap_table:list:legends` | `cap_table__list__legends` |
| `cap_table:list:vesting_templates` | `cap_table__list__vesting_templates` |
| `cap_table:get:vesting_template` | `cap_table__get__vesting_template` |
| `cap_table:compute:create_vesting_template_preview` | `cap_table__compute__create_vesting_template_preview` |
| `cap_table:list:acceleration_templates` | `cap_table__list__acceleration_templates` |
| `cap_table:list:valuations` with `type: "409a"` — **not** `valuations_409a` | `cap_table__list__valuations` |
| `cap_table:list:valuations` without `type` — every source; **not** `international_valuations` | `cap_table__list__valuations` |
| `cap_table:get:load_drafts` | `cap_table__get__load_drafts` |
| `cap_table:list:draft_sets` — resume by name | `cap_table__list__draft_sets` |
| `cap_table:list:ownership` — context math only | `cap_table__list__ownership` |
| `cap_table:mutate:save_drafts` | `cap_table__mutate__save_drafts` |
| `cap_table:mutate:validate_drafts` | `cap_table__mutate__validate_drafts` |
| `cap_table:compute:issue_draft_set_preview` | `cap_table__compute__issue_draft_set_preview` |
| `cap_table:get:task` | `cap_table__get__task` |
| `cap_table:mutate:resolve_duplicate_stakeholder` | `cap_table__mutate__resolve_duplicate_stakeholder` |

There is no `cap_table:get:cap_table_summary` and no `cap_table:get:draft_set_init`. Do not
call either.

> **The totals are in `summary`.** `cap_table:list:ownership` (`corporation_id`, `size: 100`)
> gives a row per class, plan and block, and `summary` totals, as decimal strings. Context math
> only (e.g. percent-of-fully-diluted for a grant), never a payload source.

**`mcp__carta__` is a placeholder** — here, in every code block below, and in every reference
file. Substitute the Step 1 prefix everywhere; tool and command names never vary. The one exception:
SKILL.md's frontmatter `allowed-tools` entries are literal grant patterns — never substitute
there. `read_tool` and `call_tool` are the only surface
([incidents.md § Round-trips](incidents.md#round-trips-that-bought-nothing)). And **never call
`set_context`** — every command takes `corporation_id` as a direct param.

**Record `BASE_URL` here**, from the picked server's `get_current_user` `base_url` (e.g.
`https://demo.carta.team`). Call it on every run: every closing has a link, and every Carta
link is built from it, because a hardcoded host sends the user to another environment. Never
derive it from the tool prefix. If it is absent, say the environment is unknown; never assume
production.

#### The connected Carta must be the intended Carta — check before the first call

The hard stop is
[SKILL.md § The connected Carta must be the intended Carta](../SKILL.md#the-connected-carta-must-be-the-intended-carta)'s,
and it binds here too. The connected environment is
the one behind the `read_tool` and `call_tool` you loaded in Step 1 — its name or
`get_current_user`'s `environment` gives it (its `base_url` host when `environment` reads
`unknown`). First match wins:

- **Servers for different environments, the request names neither** → **hard stop:** ask
  which, once: *"You have Carta for \<env A\> and \<env B\>. Which should I use?"*
- **The request names no environment** → the connected one is intended. Continue, say nothing.
- **It names or implies one and that differs** → **hard stop before the first Carta call:**

> *"Your Carta connection points at \<connected\>, and this request looks like it's about
> \<intended\>. Corporation ids don't match across environments, so I'd be reading — and then
> writing to — the wrong company. Confirm which environment you want, or connect that Carta
> server."*

#### When a call fails

Classify the failure before you report it: no Carta tool under any prefix means
disconnected: stop ([Step 1](#step-1--load-every-tool-in-one-toolsearch-call)); a 5xx,
gateway error, HTML body or timeout is transient and gets **one** retry
([SKILL.md § Do not diagnose the Carta connection](../SKILL.md#do-not-diagnose-the-carta-connection)).

**The retry cap is one, and it is a hard cap.** It counts **the failing operation, not the
call**: if `save_drafts` fails twice, a follow-up issue preview against the same draft set
is the third try at the same write. After a second failure, wait.
Do not vary the call to make a retry look novel, and do not fall back to a different tool or a
`search_tools` probe.

### Step 3 — Resolve the corporation by name

If the prompt named a company and you don't already have its `corporation_id`, call
`list_accounts(search="<name>")` — **never** an unfiltered `list_accounts()`, which returns a
truncated alphabetical page that may never reach the name you want. `search` is the tool's own
name lookup; don't substitute a `search_tools` guess for it. Its `id` reads
`corporation_pk:<n>`: send only the number `<n>` as `corporation_id`. Carta refuses the
prefixed string.

**Several exact name matches: probe at most three, then ask.** A re-run at `detail="full"`
carries no extra distinguishing field.

1. If the prompt named a holder, probe **at most three** candidates with
   `cap_table:list:stakeholders` — wire `cap_table__list__stakeholders` —
   with `{"corporation_id": <id>, "search": "<that person>"}`.
2. **Stop at the first hit** and use that corporation.
3. If more than one hits, or none does inside three probes, **stop and ask which company**
   with `AskUserQuestion`, listing the candidates by any detail that differs.

**Never sweep the list.** Three probes is a hard cap: a fourth, a re-run of the same sweep with
different arguments, or a loop that "looks different" because the id changed are all the same
bug. Zero matches, or several with no named holder to probe with, go straight to step 3.

### Step 4 — Run the account-level hard stops first

**As soon as you have `security_type` and `corporation_id`, run the account-level hard stops —
before the rest of the reference data, before any save.** One
`cap_table:get:issuance_init` call answers all of them, and each one ends the run:

- **Option grant:** no plan this grant could issue from — the
  [live-plan check](#blockers--act-on-them-first).
- **Option grant:** `document_sets.count == 0`, and **PIU:** `certificate_share_classes.count
  == 0` — the [account-setup gate](#account-setup-gate-option-grant-and-piu).

Ordering is the whole point. The stop costs one call and it is knowable
first, so take it first. Everything the gate reads, Phase 0.5 reuses; it is not an extra fetch.
The other six types have their gates in [other-types.md](other-types.md).

---

## Phase 0.25 — Ingest an uploaded file

**Skip this phase entirely unless the prompt references a file.** When it does, the file
replaces the prompt as the source of the rows — everything downstream is unchanged. It does not
add a path around any gate: Phase 1 still resolves, and the run still saves, checks and issues as
[companion-surface.md](companion-surface.md) says.

Supported: `.xlsx` `.xlsm` `.csv` `.tsv` (deterministic) and `.pdf` `.docx` (text extraction).
Parsing is a local script, so the phase needs `Bash`. An image (a screenshot, photo or scan)
needs neither: you read it, as the import sub-skill's *Image mode* says.

**[../issuance-import/SKILL.md](../issuance-import/SKILL.md) owns this phase end to end**: the
Bash check and what to say when there is none, locating the file, both parser runs, merging the
result into the rows, and what to tell the user before the first save. Read it now, follow it, and
come back at [Phase 0.5](#phase-05--configure-the-issuance).

**Never hand-read a workbook.** A column read by eye is how a quantity lands in an
exercise-price field — it is the failure this whole phase exists to prevent, and it is not a
fallback when the parser is unavailable.

A sheet can hold rows of several types, and a draft set holds one. The parser reads one type at
a time, skips the other rows with its `reason` and counts them by type; the import sub-skill's
Step 2 issues each type as its own set. Never reshape an RSU row into an option grant to make it
fit.

---

## Phase 0.5 — Configure the issuance

Fetch the reference data and run the gates, before the first save. Everything still open after
them is asked once, as [companion-surface.md § 6](companion-surface.md#6-ask-whats-missing-once)
says; this section owns what has to be true before the first save.

**One call, and it is the same call Step 4 already made:**

```
mcp__carta__read_tool({"name": "cap_table__get__issuance_init", "arguments": {
  "corporation_id": <corporation_id>, "security_type": "<security_type>",
  "stakeholder_names": ["<each person the prompt named>"],
  "include_bootstrap": true, "issue_date": "<YYYY-MM-DD the user named, else omit>",
  "include_instructions": false}})
```

- **`include_instructions: false`** leaves out Carta's copy of the issuance run:
  [companion-surface.md](companion-surface.md) is the run.

- **`stakeholder_names`** resolves the people the prompt named alongside the reference data, in
  one round trip. They come back as the payload's `stakeholders` section, at `detail=full`,
  carrying `id`, `full_name`, `email`, `event_relationship` and `kind` per person. **If the prompt named nobody,
  pass no names at all**: there is nobody to resolve yet, and
  [Phase 1](#phase-1--resolve-each-row--reconcile-share-classes) resolves whatever names the
  user gives later.

  > **Never put two people in one `search=`.** It matches within one name or email: **one person
  > only**; two names come back an empty list with a healthy `200`. Several people go through `stakeholder_names` (here) or `stakeholder=`
  > ([Phase 1](#phase-1--resolve-each-row--reconcile-share-classes)).

- **`include_bootstrap: true`** adds [`blockers`](#blockers--act-on-them-first),
  `blockers_summary` and a `knowns_seed` to the same response for no extra round trip. The seed
  carries what the server could derive — the corporation's legal name, the issuer's LLC flag and
  threshold noun, currency and its candidates, the active FMV rows with their source,
  `today_iso` (Carta's date), and `jurisdiction_evidence.signals`. It deliberately does **not** carry a jurisdiction verdict.
- **`issue_date`** runs the server's grant-expiration check. Pass it when the user named a date
  other than today. For today, omit it ([Voice & defaults](#voice--defaults)) and run the check
  yourself, as the `grant_expiration.unchecked_no_issue_date` row in
  [Blockers](#blockers--act-on-them-first) says. An unparseable date is **refused, not
  ignored** — send `YYYY-MM-DD` or omit the key.

**The sections it returns, per type** — each in the same shape as its
standalone command, except `valuations_409a`, which is `{count, current_409a, history}`, and
`international_valuations`, which is `{count, active, history}`:

- *Option grant* — `vesting_templates`, `acceleration_templates`, `document_sets`,
  `valuations_409a`, `international_valuations`, `option_plans`.
- *Certificate* — `certificate_share_classes`, `legends`, `vesting_templates`,
  `acceleration_templates` (a cert takes the company default schedule when one is set, else
  vesting is opt-in; it needs the same two lists once it has a schedule).
- *PIU* — `certificate_share_classes` (**read as the unit classes**: same endpoint and shape, so
  the section keeps that name and its fallback command), `option_plans`, `vesting_templates`,
  `acceleration_templates`, `document_sets`, `draft_set_init`. **No `legends`, no valuations** —
  a PIU has no legend and no exercise price. Threshold value types are not a section: they are
  the fixed pair `Unit` / `Overall`. `draft_set_init` carries the issuer's `thresholdNoun`
  (`"hurdle"` on the growth-shares preset), `isLLC` and `lastThresholds`, the threshold of the
  newest PIU per unit class: the threshold type default and the value hint read it.
- *Option grant, RSU, SAR, CBU, RSA, PIU, certificate* — also `issuance_defaults`, when Carta sends it:
  `is_409a_required` (true only for option grants, RSUs and SARs), `latest_409a` (`price`
  `{amount, currency}`, `effective_date`, `is_stale`: expired or over 12 months old,
  `has_financing_after`: a priced round, SAFE or note after it; null when there is none or the
  user cannot see it), `default_vesting_template` and `setup_urls`. Read each key only when it is present:
  an older Carta sends none. [§ 409A checks](#409a-checks) reads it.

Every section is fetched server-side in parallel, so `stakeholder_names` and
`include_bootstrap` cost no extra wall-clock — they remove round trips rather than adding them.

**Partial failure is non-fatal.** A section that failed comes back `null` and is named in the
top-level `errors` array (`[{section, message}]`); fall back to that section's own standalone
command. **The command name is not always the section name:**

| Failed section | Fallback command | Wire name |
|---|---|---|
| `valuations_409a` | `cap_table:list:valuations` with `type: "409a"`, only when `international_valuations` came back | `cap_table__list__valuations` |
| `international_valuations` | `cap_table:list:valuations` without `type` | `cap_table__list__valuations` |
| `acceleration_templates` | `cap_table:list:acceleration_templates` | `cap_table__list__acceleration_templates` |
| `option_plans` | `cap_table:list:equity_plans` | `cap_table__list__equity_plans` |
| `stakeholders` | `cap_table:list:stakeholders`, `stakeholder` = the `stakeholder_names` you sent | `cap_table__list__stakeholders` |
| `vesting_templates`, `legends` | `cap_table:list:<section name>` | `cap_table__list__<section name>` |
| `document_sets`, `certificate_share_classes` | `cap_table:get:<section name>` | `cap_table__get__<section name>` |

Page a `list:` fallback with `size: 100` and `after: next` while `has_next`. Its fields map to
the section's: plan `reserved_quantity`, `share_class_id`, `share_class_name` are `size`,
`common_share_class_id`, `common_share_class_name`; the class's `certificate_share_classes`
`prefix` is `common_share_class_prefix`; `cap_table:get:equity_plan` `terms.grant_expiration`,
`terms.minus_one_day` are `expiration_years`, `minus_one_day`. Template `summary`,
`is_prebuilt`, `is_custom` are `summary_short`, `is_prebuilt_schedule`, `is_custom_template`.
Legend `is_default` is `default`.

Stakeholder rows give `name` (`full_name`), `relationship` (`event_relationship`) and `kind`:
`individual` → `INDIVIDUAL`, `organization` → `ORGANIZATION`; ask about any other kind, never
send it. A `not_found` is handled as [Phase 1](#phase-1--resolve-each-row--reconcile-share-classes) says.

`draft_set_init` has **no** standalone command — it arrives only as a section of this response.
When it is missing, treat its fields as unknown ([PIU eligibility](#piu-check-issuer-eligibility)
and [piu-fields.md](piu-fields.md)), never as `false`.

An empty `errors` means full success — use the payload directly. This is the only fallback path;
the rest of this file says "from the `issuance_init` payload".

**Read each section under its own name.** Never let one section's `count: 0` stand in for
another's. Exactly one count may stop the flow — the [account-setup
gate](#account-setup-gate-option-grant-and-piu) below, on `document_sets.count` read under that
name and no other. Every other count, zero included, never gates: the run goes on regardless
(engine rule 5).

### Account-setup gate (option grant and PIU)

Runs once, immediately after the `issuance_init` payload is read — before FMV, jurisdiction,
plan, or any save ([Step 4](#step-4--run-the-account-level-hard-stops-first)) — and
skipped entirely for `certificate`.

**Read the count from its section under that exact name**
([incidents.md § Reading server data wrong](incidents.md#reading-server-data-wrong)).
`count >= 1` always passes, and no other section's zero ever gates.

| `security_type` | Section | On `count == 0` |
|---|---|---|
| `option_grant` | `document_sets` | **Hard stop** — `document_set_id` is an `always` field on every grant row |
| `piu` | `certificate_share_classes` | **Hard stop** — `prefix` is an `always` field, so the batch could never issue |
| `piu` | `document_sets` | **Soft** — a PIU needs one only when the issuer's own properties demand it, and no MCP command exposes those. Ask no document set when the list is empty and say the one-liner below; `validate_drafts` decides ([SKILL.md hard rule 4](../SKILL.md#hard-rules)) |
| `certificate` | — | skipped |

Hard stop, before saving anything (no unit class: see [Missing setup](mutate-recovery.md#missing-setup-the-page-that-adds-it)):

> *"Your corporation doesn't have any option-grant document templates set up yet. Create one in the Carta app, then come back."*
> *"Your corporation doesn't have any unit classes set up yet. Create one in the Carta app, then come back."*

Soft, one line in the reply:

> *"This company has no profits-interest document templates. Carta will reject the issuance if your company requires a grant agreement — set one up in the Carta app if it does."*

**A section that failed to fetch** — `null`, absent, or not the documented `{count, results}`
shape — is a failed fetch, **not** `count: 0`. Run that section's own fallback command and
gate on its count; if the fallback errors too, surface its message verbatim and stop as a
fetch failure, never with a no-templates message. Two things follow, and both have shipped
wrong securities:

- **An absent field is unknown, never a fact.** A read that omits a key may be flag-gated,
  trimmed, or partial. Never tell the user a thing is "not configured" on that basis — say
  what you could not see, or let the server answer.
- **Never silently drop an explicit request.** If the user asked for something and a read
  suggests it is unavailable, send it and surface the server's verdict, or stop and say you
  cannot honor it. Issuing without it ships a security that reads as complete and is not — a
  PIU with no matching interest in the parent LLC.

**Why stopping here doesn't break engine rule 5.** Rule 5 forbids asking for *fields the user
can give* ahead of the rest. These fields pick **among existing records** and cannot create one,
so for an `always` field zero records makes it unfillable from any surface and the batch can
never issue — an **account-setup blocker**, the same category as an unreachable Carta MCP,
resolved in the Carta app rather than here. For a *conditional* field (PIU document sets) the
blocker isn't certain, which is why that one is soft.

**The gate reads only the sections in the table above.** It is not a "stop on any empty
section" rule and must not be read as one.

### Blockers — act on them first

`include_bootstrap: true` returns `blockers`, a list of `{key, severity, message, evidence}`,
plus `blockers_summary` (`{total, hard_stop, needs_decision, informational, keys}`). They are
the gate, not advice. **Branch on `key`, never on the message text.** **`blockers` is always
emitted, so an empty list means clean — never read absence as "old server".**

| Severity | What you do |
|---|---|
| `hard_stop` | **Save nothing.** Stop and tell the user what is wrong, in the blocker's own `message` |
| `needs_decision` | Continue, but put the decision to the human. Never resolve it yourself, and never re-derive a verdict the blocker deliberately withheld |
| `informational` | Note it in one line of the reply. Do not block |

The keys:

| Key | Severity | Means |
|---|---|---|
| `option_plan.none_selectable` | `hard_stop` | No live plan this grant could issue from: every one expired, or the company has none. A live plan with no shares left does not fire it: see below |
| `grant_expiration.before_issue_date` | `hard_stop` | The plan-derived expiry lands before the issue date, so the server rejects the grant |
| `grant_expiration.unchecked_no_issue_date` | `informational` | No `issue_date` was passed, so the server did not run the check above; carries each plan's derived expiry instead. Compare each expiry with `knowns_seed.today_iso`: an expiry before it is the `before_issue_date` hard stop |
| `valuation.no_active_fmv` | `needs_decision` | No live valuation to price from. A [US company](#option-grant-resolve-the-fmv-and-the-jurisdiction) gets the 409A offer in [mutate-recovery.md § Fix it in this chat](mutate-recovery.md#fix-it-in-this-chat). Every other company gets no offer: give the link to `BASE_URL/corporations/<CORP_ID>/valuations/international/`, where an admin adds the valuation |
| `valuation.multiple_active_same_class` | `needs_decision` | An HMRC report's AMV and UMV are both live — the admin picks; leave the exercise price unanswered until they do |
| `jurisdiction.unresolved_conflict` | `needs_decision` | Competing signals and **deliberately no verdict** |

**`jurisdiction.unresolved_conflict` is the one to be careful with.** `jurisdiction_evidence`
holds signals and no ranking on purpose: a ranked field is a default, a default gets taken, and
the wrong one sets real holders' tax treatment. Put the competing evidence to the admin and use
their answer. **Do not run the precedence ladder
[below](#option-grant-resolve-the-fmv-and-the-jurisdiction) over it** — that ladder is for a run
with no blocker to consult, and re-deriving a verdict here is the silent default this blocker
exists to prevent.

**Option grants: no live plan is a `hard_stop`.** `equity_plan_id` is required on the first
mutate, so a corporation with no plan this grant could issue from cannot issue at all — and
nothing downstream says so. The account-setup gate reads `document_sets` and passes, the admin
answers every field, and the run dies at `save_drafts` after that.
`option_plan.none_selectable` is the mechanism: it catches no plan and expired plans. For no plan
or an expired plan (named, with its date), stop with its message and end it as
[Missing setup](mutate-recovery.md#missing-setup-the-page-that-adds-it) says:

> *"\<Company\>'s only [equity plan](<article>), \<name\>, expired on \<MM/DD/YYYY\>. Carta can't issue an
> option grant without a live plan — adopt a new one or extend that one in the Carta app, then
> come back."*

**A live plan with no shares left, or too few, is not a stop.** Save the drafts on it, so the set
is on the issuance page with the other sets of the run. Carta refuses the issue until the pool
grows, and the set's checks name the shortfall. Tell the user, in one line, that the set issues
once the pool has room, and offer [the pool increase](mutate-recovery.md#fix-it-in-this-chat).

**If `blockers` is absent** — the bootstrap extras failed, or `include_bootstrap` was omitted —
run that one check by hand before the first save: count the `option_plans` rows whose `is_expired` is
**false**, and stop on zero the same way. The expiry also caps
`grant_expiration_date` ([option-grant-fields.md](option-grant-fields.md#option-grant-row)), so
a plan that expired years ago produces an expiry before the issue date too.

One or more live plans → carry them to [Option-plan
reconciliation](#option-plan-reconciliation-option-grant), which picks among them.

### PIU: check issuer eligibility

Profits interests belong to LLCs and partnerships. **Nothing server-side rejects a PIU on a
C-corp** — not the draft-set views, not the validators — so this check exists only here. Read
`draft_set_init.isLLC` from the `issuance_init` payload:

- **`true`** → continue.
- **`false`** → warn once with `AskUserQuestion` before the first save: *"\<Company\> isn't
  set up as an LLC or partnership on Carta, and profits interests are normally issued by one.
  Continue anyway, or switch to certificates?"* Continuing is the admin's call; the server will
  accept it either way.
- **absent or `null`** (the section failed, or the field is missing) → treat as **unknown, not
  as `false`**. Continue without the warning — never block on a failed fetch.

### 409A checks

When `issuance_defaults.is_409a_required` is true, check the 409A once per set, before the
first save, and say it in one line of *What I drafted*. For an option grant or a SAR, it is the
price line, with the warning below in place of its "from the [409A](<article>) of <date>":

- **Option grant or SAR**: `latest_409a.has_financing_after` true → *"A new financing came after
  your [409A](<article>) of <effective_date>. A grant priced from this 409A can cause tax penalties. Update
  your 409A before you issue."* Else `is_stale` true → *"Your [409A](<article>) of <effective_date> is more
  than 12 months old or expired. A grant priced from this 409A can cause tax penalties. Update
  your 409A before you issue."* A price below the 409A needs no line here: the save's check
  warns, and § 6 asks it. When the 409A expired, say only the line of
  [§ Option grant: resolve the FMV](#option-grant-resolve-the-fmv-and-the-jurisdiction) step 4.
- **RSU**: an RSU has no price, so only a 409A on its grant date matters, never its age. An
  expired 409A counts as no 409A: `latest_409a` is not null, and the save's check gives *"There is
  no fair market value on file for share class …"* on the issue date. Say that the
  [409A](<article>) of <effective_date> expired, and make the 409A offer for it, not an item.
  `latest_409a` null → say you can't find a [409A](<article>) in Carta for <grant date>, and that an RSU needs
  one on its grant date,
  and ask in that line whether the company has one. Only when the user says it has none, make the 409A offer
  [mutate-recovery.md § Fix it in this chat](mutate-recovery.md#fix-it-in-this-chat) gives: a
  null can also mean the user may not see valuations.

With no `issuance_defaults`, or `is_409a_required` false, say none of these.

### Option grant: resolve the FMV and the jurisdiction

**Skipped entirely for `certificate` and `piu`** — neither has an exercise price, so there is
no FMV to resolve and no `so_type` jurisdiction to gate.

Both are batch-level: every row in one draft set shares them. Resolve once.

A **US company** has the resolved jurisdiction `US`, `company_profile` `country`
`USA` or none, and no EMI, CSOP or share-price signal.

**The FMV is not "the 409A".** A company outside the US prices grants from an EMI, CSOP or
share-price valuation and may have no 409A — reading only `valuations_409a` is what left
those admins with an empty exercise price. Prefer `international_valuations`, which covers every
source *including* 409A and carries the currency and status that `valuations_409a` cannot.

Read `international_valuations.active` — already filtered to live valuations server-side, so do
**not** re-derive it from dates. Each row carries `price`, `currency`, `valuation_type`,
`effective_date`, `share_class_type` and `share_class_name`. Then, in this order:

1. **Narrow to the chosen option plan's common share class** (`common_share_class_name` on the
   plan — the fallback to match on when a valuation row omits `share_class_type`). An option
   prices off the plan's common share class, so a live preferred FMV is another class's price
   and is dropped. A corp with an Ordinary share price of 0.75 and a Seed Preferred FMV of 1.00
   must price its options at **0.75**.
2. **Exactly one row survives** → that price is the exercise-price default. Name its source,
   the rows' shared
   `support_reference_type` — `409A` / `EMI` / `CSOP` / `SHARE_PRICE` (the
   `*_VALUATION_REPORT` wire forms mean the same thing).
3. **Two or more survive on the same class** → **do not pick.** An HMRC report yields both an
   **AMV** (actual market value, discounted for restrictions) and a **UMV** (unrestricted market
   value); nothing in the payload says which a grant is priced from, and the difference changes
   the holder's tax position. Put both to the admin as one item and use their answer.
4. **`active` is empty but `history` isn't** → the valuation expired. A US company: say *"Your [409A](<article>)
   expired on <expiration_date>."*, ask no price (a grant needs a 409A on its grant date), and make the
   409A offer in [mutate-recovery.md § Fix it in this chat](mutate-recovery.md#fix-it-in-this-chat).
   Any other company: say when cover ended, and ask for the price.
5. **`active` and `history` are both empty** → this is `valuation.no_active_fmv`: ask no price.
   Give the link or the 409A offer that [Blockers](#blockers--act-on-them-first) names for it.

**If the section is missing** — a US-only corp can be refused it, since it is permissioned
separately, in which case it comes back `null` in `errors`. Fall back to the `valuations_409a`
section: use `current_409a` when its `is_expired` is false, and treat `is_expired: true` as the
expired case. When that section failed too, read only the `international_valuations` fallback
below, never with `type`.

**The `international_valuations` fallback, `cap_table:list:valuations` without `type`**, puts
rows in `results`, newest first. Apply the steps above: live rows have `status: "active"`; with
none, the newest row is the expired case. The price is `price.amount` in `price.currency`.
`price_type` replaces `valuation_type` (drop `asc718` rows: they never price a grant), and
`source` replaces `support_reference_type`. Narrow by matching `share_class_name` or
`other_share_class_names` to the plan's `common_share_class_name`. If `has_next` is true, call
again with `after: next`.

**Derive the jurisdiction too** — it gates which three `so_type`s the option-type question may
offer ([payload-reference.md § Picklists](payload-reference.md#picklists)), and offering a UK
company ISO/NSO instead of EMI/CSOP hands the holder the wrong tax treatment. Prefer
`jurisdiction_evidence.signals` from the bootstrap seed; where it does not settle the question,
the precedence order is:

1. the active valuation's `currency` (`GBP` → UK, `AUD` → AU, `USD` → US);
2. `option_plans[].scheme_type == "EMI"` → UK;
3. an `EMI`/`CSOP` `support_reference_type` in the valuations payload → UK;
4. the company's `country` from [companion-surface.md § 3](companion-surface.md#3-start)'s
   `cap_table:get:company_profile` read: `GBR` → UK, `AUS` → AU;
5. otherwise `US` — and say so in the reply, so a wrong guess is visible and correctable rather
   than silent.

**Never offer all nine option types across US/UK/AU at once.** Three, for the resolved
jurisdiction. Set the batch `currency` from the same source the jurisdiction came
from, and remember the payload `currency` and `exemption` are ultimately the per-`so_type`
autofill's ([payload-reference.md](payload-reference.md#so_type-auto-fill-rules)), not this one.

---

## Phase 1 — Resolve each row + reconcile share classes

Your working set is the rows from the files and the prompt — one entry per holder, each
carrying its own quantity and the fields given. Phase 1 *resolves* each row; it does **not** ask
again for the person, the quantity, or any field already given.

**Read [payload-reference.md](payload-reference.md) first if you haven't** — every run. It is
the field contract (engine rule 1) and it governs the mapping you are about to do, most sharply
the per-field date formats.

**Resolve from what Phase 0.5 already fetched.** Match each row's name case-insensitively
against the `issuance_init` payload's `stakeholders` section, which carries `full_name`,
`email`, `id`, `kind` and `event_relationship` per person:

- **Exactly one match** → reuse `email`, `event_relationship`, `kind`, `id`. Stamp
  `stakeholder_id` to bypass duplicate detection. **No MCP call.**
- **No match** → the person is new, or was named after Phase 0.5 fetched (routine). Batch *only these misses* into **one** `cap_table:list:stakeholders`
  (`cap_table__list__stakeholders`) call passing
  `stakeholder=` (the missed names), not `search=`; rows map as the
  [fallback table](#phase-05--configure-the-issuance) says. A `not_found` fails the whole call and
  names each new stakeholder: call once more with the other names. `ambiguous` is a `which_person`
  item. Never ask for an email already on the cap table.
- **Multiple matches on one name** → a `which_person` item
  ([companion-surface.md § 6](companion-surface.md#6-ask-whats-missing-once)).

> **`search` matches one person; `stakeholder` matches many.** Two people in one `search` match
> nothing and look like "nobody here". **A zero-result `search` with more than one name is a
> malformed query, not an absent person**: re-issue it as `stakeholder=`, else you duplicate
> stakeholders.

> **The number of stakeholder calls is bounded by roster misses, never by row count.** A
> per-name `search` loop is the serial round-trip pattern this skill was slow for — and
> concatenating every row's name into one `search` to make that loop look batched is the same bug
> wearing a disguise, with the added defect that it silently matches nobody.

**Precedence for the two fields the files or prompt can also supply:** a non-empty
`relationship` stamps `issue_date_relationship`, and `stakeholder_kind` (defaulting to
`INDIVIDUAL`, or `ORGANIZATION` for an entity as
[companion-surface.md § 5](companion-surface.md#5-build-the-draft-set) step 1 says and for a new
holder of a preferred class as [certificate-fields.md](certificate-fields.md) says) stamps itself — but **only when the lookup found no match**. For an existing
stakeholder the cap-table record always wins.

Dropping any of `email`, `issue_date_relationship`, `stakeholder_kind`, or `stakeholder_id`
from a stamped row is a contract violation (engine rule 4).

**Push back on parsing only** — a required field empty, a quantity that isn't a parseable
number, a date that doesn't parse (ask for `YYYY-MM-DD` or `MM/DD/YYYY`), a broken email shape,
or a required price that is `0`/blank, *except* the two legitimate `0` cases: a **ZEPO** grant
and a **certificate/RSA on an LLC**. Everything else is the server's call — don't pre-validate
price-vs-FMV, decimals, future dates, negatives, state codes, exemption picklists, or prefix
format.

### Share-class reconciliation (certificate)

Matching a user-supplied class name, the sole-class-only default, and the
ambiguous-match table: [certificate-fields.md § Share-class
reconciliation](certificate-fields.md#share-class-reconciliation-certificate).

### Unit-class + equity-plan reconciliation (PIU)

Both live in [piu-fields.md § Resolution helpers](piu-fields.md#resolution-helpers-piu). Two
facts differ sharply from the other types: the unit class comes from
`certificate_share_classes`, is carried as `prefix`, and is **labelled "Unit class"**; and the
equity plan is **per row, optional, and never defaulted** — an empty plan issues off the unit
class's own authorized total, a different server-side ceiling, so attaching the only plan
silently changes the pool math. `equity_plan_id` is never passed on a PIU mutate.

### Option-plan reconciliation (option grant)

Use the `option_plans` section from the Phase 0.5 `issuance_init` payload.

- **The files or prompt name it** → use that plan.
- **Otherwise** → default to the latest non-expired plan with shares left (the highest `id`), or,
  when no live plan has shares left, the latest non-expired plan.
- **Zero non-expired** → you should never arrive here: [Phase 0.5's live-plan
  check](#blockers--act-on-them-first) already stopped the run. If you do, stop now with that
  same message rather than issuing off an expired plan.
- Skip expired plans (`is_expired: true`); **never recompute** `available_quantity`.

Pass `equity_plan_id` **only on the first mutate** that creates the set — it is locked
server-side after. Also stamp the chosen plan's `name` onto every row as `plan_name`, a
[review-only field](option-grant-fields.md#review-only-fields-option-grant--never-sent-to-the-mutate)
never sent to the mutate.

---

## Resume an existing draft set

Loading a set by id or name, of any of the nine types, and entering the run on it:
[resume-flow.md](resume-flow.md#resume-an-existing-draft-set).

---

## Shared resolution helpers

The picklist source, default posture and what gets stamped for each field that picks among the
company's records. Each one the files and prompt leave open is an item in the one ask
([companion-surface.md § 6](companion-surface.md#6-ask-whats-missing-once)), never a question of
its own, except the default schedule below.

### Vesting resolution

Use the `vesting_templates` section from the Phase 0.5 `issuance_init` payload: one option per
template (name + `summary_short` + `vesting_type`) → `vesting_template: <id>`; `"No vesting"` →
leave unset. When a file, an image or the prompt states vesting terms, read
[new-vesting-schedule.md](new-vesting-schedule.md) before you pick, also when a template seems to
match: it completes the terms, matches them, or creates the schedule that none matches.

| Flow | Default posture | "No vesting" |
|---|---|---|
| Certificate | The default below, else opt-in | Normal |
| PIU | The default below, else opt-in | Normal |
| Option grant | Required server-side | Accepted, but warn — atypical |
| RSA, RSU, SAR, CBU | The default below, else an item in the ask | Normal |

When `issuance_defaults.default_vesting_template` is set, that template is the
pick when no file or the prompt gives a schedule, as
[companion-surface.md § 5](companion-surface.md#5-build-the-draft-set) step 1 says; it is not an
item in the ask.

### Acceleration resolution

Only if vesting is set. Use the `acceleration_templates` section from the `issuance_init`
payload: one option per template → `acceleration_template: <id>`; `"No acceleration"` → leave
unset.

### Type-specific helpers

- **Legend** (certificate) — [certificate-fields.md § Legend
  resolution](certificate-fields.md#legend-resolution-certificate).
- **Dividend accrual start date** (certificate) —
  [certificate-fields.md](certificate-fields.md#dividend-accrual-start-date-resolution).
- **Rule 144 difference reason** (certificate, only when `rule_144_date` ≠ `issue_date`) —
  [certificate-fields.md](certificate-fields.md#rule-144-difference-reason).
- **Exercise periods, document set, board approval** (option grant) —
  [option-grant-fields.md § Resolution
  helpers](option-grant-fields.md#resolution-helpers-option-grant).
- **Corresponding interest** (certificate, capital interests only) —
  [certificate-fields.md](certificate-fields.md#corresponding-interest-capital-interests).
- **Unit class, equity plan, threshold value and type, document set, board approval,
  corresponding interest** (PIU) — [piu-fields.md § Resolution
  helpers](piu-fields.md#resolution-helpers-piu). **The unit class is never ranked.** A sole
  class is the default; with two or more, ask — filling it in for the user puts the holder in a
  class nobody chose.

---

## Row templates

Fill literally. Every slot must hold a value before the save; a `None` or empty is a skill bug —
reapply the default, re-call the stakeholder lookup, or ask (engine rule 4). Each file also
lists the **review-only** fields stamped alongside the payload, which are display-only and
never sent to the mutate.

- **Certificate** — [certificate-fields.md § Certificate
  row](certificate-fields.md#certificate-row).
- **Option grant** — [option-grant-fields.md § Option-grant
  row](option-grant-fields.md#option-grant-row).
- **PIU** — [piu-fields.md § PIU row](piu-fields.md#piu-row).

## Pre-mutate checklist

Tick before any mutate — every save included, not just the final apply:

- [ ] `security_type` resolved and passed on every call
- [ ] Every row's `issue_date_relationship`, `email`, `stakeholder_kind` and `stakeholder_id` came from the `issuance_init` `stakeholders` section (or the Phase 1 `stakeholder=` lookup), not from the files or prompt alone
- [ ] **Cert:** share class resolved → `prefix`. **Grant:** option plan resolved, `so_type` autofills applied (`currency`, `exemption`). **PIU:** unit class resolved → `prefix`, `threshold_value` and `threshold_value_type` both set, equity plan resolved **or deliberately empty**
- [ ] Every `always` field populated per the row template; pre-save assertion passed (engine rule 4)
- [ ] **For the apply only:** the user confirmed the latest preview's `summary`, as [companion-surface.md § 8](companion-surface.md#the-review) says
- [ ] If retry: `draft_set_id` + each row's `draft_pk` in the payload ([SKILL.md hard rule 3](../SKILL.md#hard-rules))

---

## Build the mutate payload from your Phase-1-resolved rows

Three rules govern the `drafts` payload, and each one fails the whole mutate when got wrong:

- **Per-field date formats.** `grant_expiration_date`, `vesting_start_date` and `rule_144_date`
  are `CharField(10)` and take **`MM/DD/YYYY` only** — an ISO string comes back
  `Date is invalid`, with no server-side coercion. Every other date goes out ISO. Rows carry ISO
  everywhere upstream of this call. Conversion is idempotent, so a row already in `MM/DD/YYYY`
  is fine.
- **Non-payload keys stripped**: `import_notes`, `row_key`, and the review-only
  `plan_name` / `document_set_label` / `exercise_periods_text` / `legend_body`. Any of them
  present is an unknown-field rejection.
- **Empty means omit**, while a real `0` price, `needs_board_approval: false`, and an explicit
  `vesting_template: null` all survive.

The date rule bites hardest on an [imported](#phase-025--ingest-an-uploaded-file) batch, where
rows arrive in ISO, so all three `CharField`s need converting — Phases 0.5 and 1 did not touch
them.

**Let the serializer enforce all three** rather than doing it by hand, and pass what it returns
as `drafts` verbatim, with your scratchpad directory written out in full:

```bash
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-issuance/scripts/serialize_drafts.py" --security-type <option_grant|certificate|piu> --rows "<scratchpad>/_rows.json" --out "<scratchpad>/_drafts.json"
```

Exit 2 with the row and field named means a date couldn't be read — fix it and re-run rather
than sending it.

Re-run the pre-save assertion (engine rule 4) on the resolved rows, then mutate.

---

## Validate without issuing

`validate_drafts` only checks the draft set and saves nothing. carta-mcp marks it read-only
(`search_tools` returns `read_only: true`), so it goes through `read_tool`.

```
mcp__carta__read_tool({"name": "cap_table__mutate__validate_drafts", "arguments": {
  "corporation_id": <corporation_id>, "security_type": "<certificate|option_grant|piu>",
  "draft_set_id": <draft_set_id>}})
```

Returns `{validation, duplicates}` only.
