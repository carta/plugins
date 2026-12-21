# The issuance engine — the rules the run builds on

Read this with [companion-surface.md](companion-surface.md) at the start of every run. That file
is the run; this one holds preflight, file import, reference data and gates, row resolution, and
payload rules.

**A run with no issuance app is not a degraded run.** Never report it as unavailable, offer to start
a dev server, or say it is blocked on a CLI, tool, or connection.

Two more reads, each at its own moment:
- **[payload-reference.md](payload-reference.md)** — authoritative field contract; read **before
  [Phase 1](#phase-1--resolve-each-row--reconcile-share-classes)**.
- **One type-specific file once `security_type` resolves** — [option-grant-fields.md](option-grant-fields.md),
  [certificate-fields.md](certificate-fields.md), [piu-fields.md](piu-fields.md), or
  [other-types.md](other-types.md).

---

## Engine hard rules

[SKILL.md § Hard rules](../SKILL.md#hard-rules) binds on every run, plus these five:

1. **The field contract lives in [payload-reference.md](payload-reference.md).** Read it before
   constructing any payload. No invented keys.
2. **Templates only — no custom payloads** for legends, acceleration, or exercise periods: say
   [SKILL.md § Out of scope](../SKILL.md#issue-securities)'s Drafts UI sentence. Stop and do not
   save unless asked. Unmatched vesting terms are not a stop: create the schedule per
   [new-vesting-schedule.md](new-vesting-schedule.md).
3. **No id sniffing.** Required values come from the files or user input, the stakeholder roster
   this run resolved against, a habit Carta computes (`issuance_defaults`, such as the most used
   vesting schedule, and `draft_set_init.lastThresholds`, the last PIU's thresholds), or a
   documented default. Never read other grants or certificates by hand to find a value. If none
   applies, the value is an item in the card after the save
   ([companion-surface.md § 6](companion-surface.md#6-ask-whats-missing-once)).
4. **Pre-save assertion.** Before *any* `save_drafts`, verify every `always` field
   ([Row templates](#row-templates)) is non-null. If missing, recover **before** saving: (a) row
   template default; (b) re-run `list:stakeholders` and re-stamp
   `issue_date_relationship`/`email`/`stakeholder_kind`; (c) `AskUserQuestion`. Never save past a
   missing `always` field or offer Carta's server tolerance as an option (a null `stakeholder_id`
   silently creates zero securities).
5. **Never ask who the grantees are before the rest.** A missing recipient is one open input among
   others, never a gating question.
   - **A bare "N \<securities\>" is a quantity, not a headcount.** Without named people or
     plural-person language (*"100 employees"*, *"grants for 100 new hires"*), build **one** row
     with `quantity = N`.
   - Real forks (not forbidden): rare ambiguous quantity-vs-headcount, or *"which file/sheet did you
     mean?"* when [Phase 0.25](#phase-025--ingest-an-uploaded-file) finds 0 or multiple files/sheets.
     Never ask *who* is in the file, and never ask in place of parsing a path the prompt already gave.

---

## Voice & defaults

- **Today is Carta's date, never the session clock.** Use `knowns_seed.today_iso` from `issuance_init`;
  when the user names no date or says "today", omit `issue_date` and read `today_iso`.
- **Show full text of legally binding values** (e.g. legend body), not just template names.
- **Display dates as `MM/DD/YYYY`** everywhere user-facing; payload formats follow
  [payload-reference.md](payload-reference.md). Never quote a draft set's Carta name (such as
  `Drafts 2026-11-12 06:18`): say "the draft set".
- **Explain jargon on first use** (Rule 144 date, Section 4(a)(2), INDIVIDUAL, legend). The first
  time a question, a card item's `body`, a *What I drafted* line, a stop or an after-issue note names
  a term of the table below, add its sentence there. In *What I drafted*, the sentence goes at the
  end of the line that names the term, and the line limit still holds. In chat, link that mention to
  the term's help article, as `[409A](<article>)` in a template or an example. A card's `body` gets
  no link. Outside the US, a 409A is the FMV: give the FMV sentence and no link.
- **No raw ids or payload field names in customer-facing text — ever** ([SKILL.md hard rule 8](../SKILL.md#hard-rules)).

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

If the request states nothing to issue, ask [the source question](../SKILL.md#ask-where-the-details-are)
before Step 1.

Run these four steps in order before any user interaction or input gathering: one `ToolSearch`, one
`list_accounts` (plus ≤ 3 disambiguation probes), one `issuance_init` (serving both account hard
stops and Phase 0.5), and, in the same message as `issuance_init`, `get_current_user` (for
`BASE_URL`) and `cap_table:get:company_profile` (for `country`). If a UUID/ambiguous prefix sits
beside another server, call its `get_current_user` first alone. A server switch adds one `ToolSearch`
and one `get_current_user` ([SKILL.md § The connected Carta](../SKILL.md#the-connected-carta-must-be-the-intended-carta)).

### Step 1 — Load every tool in ONE ToolSearch call

```
ToolSearch: "select:mcp__carta__read_tool,mcp__carta__call_tool,mcp__carta__list_accounts,mcp__carta__get_current_user,mcp__carta__cap_table__get__draft_set_companion,mcp__carta__cap_table__mutate__apply_plan,mcp__carta__view_remote_inline,mcp__carta__view_remote_panel,mcp__carta__skill_checkpoint"
```

Send every name, also unused ones: only a search that named a host tool rules its host out
([companion-surface.md § 1](companion-surface.md#1-tools)). Substitute the prefix picked by
[SKILL.md § The connected Carta](../SKILL.md#the-connected-carta-must-be-the-intended-carta) for
`mcp__carta__` (zero matches on it means wrong prefix, not disconnected: retry with the
picked prefix). If no prefix exposes the [Carta connector](../SKILL.md#identify-the-carta-connector),
report it unavailable and stop. A `view_remote_panel` not loaded after a `ToolSearch` that named it
only means no app host, never a connection error. No `search_tools`: every command is in Step 2.

### Step 2 — Command names and `BASE_URL`

Reads use `read_tool`, writes use `call_tool`, both taking `{"name": "<wire name>", "arguments": {…}}`
(never `params`; replace `:` with `__`). Never call `set_context` (pass `corporation_id` directly).
Substitute Step 1's prefix for `mcp__carta__` everywhere except SKILL.md frontmatter `allowed-tools`.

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
| `cap_table:list:valuations` (`type: "409a"`, not `valuations_409a`; omit `type` for all sources, not `international_valuations`) | `cap_table__list__valuations` |
| `cap_table:get:load_drafts` | `cap_table__get__load_drafts` |
| `cap_table:list:draft_sets` (resume by name, type known) | `cap_table__list__draft_sets` |
| `cap_table:list:drafts` (resume by name or id, type unknown) | `cap_table__list__drafts` |
| `cap_table:list:ownership` (context math only; totals in `summary` as decimal strings) | `cap_table__list__ownership` |
| `cap_table:mutate:save_drafts` | `cap_table__mutate__save_drafts` |
| `cap_table:mutate:validate_drafts` | `cap_table__mutate__validate_drafts` |
| `cap_table:compute:issue_draft_set_preview` | `cap_table__compute__issue_draft_set_preview` |
| `cap_table:get:task` | `cap_table__get__task` |
| `cap_table:mutate:resolve_duplicate_stakeholder` | `cap_table__mutate__resolve_duplicate_stakeholder` |

There is no `cap_table:get:cap_table_summary` or `cap_table:get:draft_set_init`.

**Record `BASE_URL`** from `get_current_user.base_url` on every run (build all Carta links from it;
never derive from prefix or assume production; if absent, say the environment is unknown).

#### The connected Carta must be the intended Carta — check before the first call

Follow [SKILL.md § The connected Carta must be the intended Carta](../SKILL.md#the-connected-carta-must-be-the-intended-carta)
using the Step 1 server's name or `get_current_user.environment` (or `base_url` host when `unknown`):
- Servers for different environments, request names neither → hard stop: *"You have Carta for \<env A\> and \<env B\>. Which should I use?"*
- Request names no environment → continue silently.
- Request names/implies a different environment → hard stop before the first Carta call:
  *"Your Carta connection points at \<connected\>, and this request looks like it's about \<intended\>. Corporation ids don't match across environments, so I'd be reading — and then writing to — the wrong company. Confirm which environment you want, or connect that Carta server."*

#### When a call fails

If Step 1 finds no usable connector, stop. Transient errors (5xx, gateway error, HTML body, timeout)
get **one** retry ([SKILL.md § Identify the Carta connector](../SKILL.md#identify-the-carta-connector)),
a hard cap. It counts **the failing operation, not the call**: if `save_drafts` fails twice, a
follow-up issue preview against the same draft set is the third try at the same write. After a
second failure, wait. Do not vary the call or fall back to another tool or `search_tools`.

### Step 3 — Resolve the corporation by name

If `corporation_id` is unknown, call `list_accounts(search="<name>")` (never unfiltered).

**Several exact name matches:** probe **at most three** candidates with `cap_table__list__stakeholders`
(`{"corporation_id": <id>, "search": "<named holder>"}`), stop at the first hit, and if 0 or >1 hit
(or no holder was named), ask with `AskUserQuestion` listing distinguishing details. Never sweep >3.

### Step 4 — Run the account-level hard stops first

As soon as you have `security_type` and `corporation_id`, run `cap_table:get:issuance_init` to check
the account-level hard stops before any save (Phase 0.5 reuses the same response):
- **No companion:** no `companion` in `issuance_init` → stop before any save (no `prepare_drafts`/`save_drafts`), say [SKILL.md](../SKILL.md#issue-securities)'s Drafts UI sentence, log `out_of_scope`.
- **Option grant:** no live plan ([Blockers](#blockers--act-on-them-first))
- **PIU:** `certificate_share_classes.count == 0` ([Account-setup gate](#account-setup-gate-option-grant-and-piu))

The other six types have their gates in [other-types.md](other-types.md).

---

## Phase 0.25 — Ingest an uploaded file

**Skip unless the prompt references a file.** Supported: `.xlsx`/`.xlsm`/`.csv`/`.tsv` (deterministic)
and `.pdf`/`.docx` (text extraction), parsed via local script (requires `Bash`); images need no
script (*Image mode* in `issuance-import`).

Follow [../issuance-import/SKILL.md](../issuance-import/SKILL.md) end to end, then return at
[Phase 0.5](#phase-05--configure-the-issuance). The file replaces the prompt as the source of the
rows; it does not add a path around any gate. **Never hand-read a workbook**, and hand-reading is not
a fallback when the parser is unavailable. For multi-type
sheets, issue each type as its own set; never reshape an RSU row into an option grant.

---

## Phase 0.5 — Configure the issuance

One call (the same call Step 4 made):

```
mcp__carta__read_tool({"name": "cap_table__get__issuance_init", "arguments": {
  "corporation_id": <corporation_id>, "security_type": "<security_type>",
  "stakeholder_names": ["<each person the prompt named>"],
  "include_bootstrap": true, "issue_date": "<YYYY-MM-DD the user named, else omit>",
  "include_instructions": false}})
```

- `include_instructions: false`: [companion-surface.md](companion-surface.md) is the run.
- `stakeholder_names`: resolves named people (`id`, `full_name`, `email`,
  `event_relationship`, `kind`). Omit if nobody is named yet. Never pass two people in one `search=`.
- `include_bootstrap: true`: returns `blockers`, `blockers_summary`, and `knowns_seed` (legal name,
  LLC flag, threshold noun, currency/candidates, active FMVs, `today_iso`, `jurisdiction_evidence.signals` — no verdict).
- `issue_date`: pass `YYYY-MM-DD` only when user named a date other than today; omit for today and
  check `grant_expiration.unchecked_no_issue_date` against `today_iso`.

**Sections returned per type** (`valuations_409a`: `{count, current_409a, history}`;
`international_valuations`: `{count, active, history}`):
- *Option grant*: `vesting_templates`, `acceleration_templates`, `document_sets`, `valuations_409a`, `international_valuations`, `option_plans`.
- *Certificate*: `certificate_share_classes`, `legends`, `vesting_templates`, `acceleration_templates`.
- *PIU*: `certificate_share_classes` (unit classes), `option_plans`, `vesting_templates`, `acceleration_templates`, `document_sets`, `draft_set_init` (`thresholdNoun`, `isLLC`, `lastThresholds`). No `legends` or valuations; threshold types are `Unit`/`Overall`.
- *Option grant, RSU, SAR, CBU, RSA, PIU, certificate*: `issuance_defaults` when present (`is_409a_required`, `latest_409a` `{price {amount, currency}, effective_date, is_stale, has_financing_after}`, `default_vesting_template`, `setup_urls`).

**Partial failure is non-fatal.** A failed section is `null` and listed in `errors`; call its fallback:

| Failed section | Fallback command | Wire name |
|---|---|---|
| `valuations_409a` | `cap_table:list:valuations` (`type: "409a"`, only when `international_valuations` succeeded) | `cap_table__list__valuations` |
| `international_valuations` | `cap_table:list:valuations` (no `type`) | `cap_table__list__valuations` |
| `acceleration_templates` | `cap_table:list:acceleration_templates` | `cap_table__list__acceleration_templates` |
| `option_plans` | `cap_table:list:equity_plans` | `cap_table__list__equity_plans` |
| `stakeholders` | `cap_table:list:stakeholders` (`stakeholder` = `stakeholder_names`) | `cap_table__list__stakeholders` |
| `vesting_templates`, `legends` | `cap_table:list:<section name>` | `cap_table__list__<section name>` |
| `document_sets`, `certificate_share_classes` | `cap_table:get:<section name>` | `cap_table__get__<section name>` |

Page `list:` fallbacks with `size: 100` and `after: next` while `has_next`. Field mappings: plan
`reserved_quantity`/`share_class_id`/`share_class_name` → `size`/`common_share_class_id`/`common_share_class_name`;
class `prefix` → `common_share_class_prefix`; `get:equity_plan` `terms.grant_expiration`/`terms.minus_one_day`
→ `expiration_years`/`minus_one_day`; template `summary`/`is_prebuilt`/`is_custom` → `summary_short`/
`is_prebuilt_schedule`/`is_custom_template`; legend `is_default` → `default`; stakeholder `name`/
`relationship`/`kind` (`individual` → `INDIVIDUAL`, `organization` → `ORGANIZATION`, ask on others) →
`full_name`/`event_relationship`/`kind`. `draft_set_init` has no fallback — treat missing fields as
unknown, never `false`.

**Read each section under its own name.** Only the [account-setup gate](#account-setup-gate-option-grant-and-piu)
counts below can stop the flow; no other `count: 0` gates.

### Account-setup gate (option grant and PIU)

Runs once right after `issuance_init`, before any save ([Step 4](#step-4--run-the-account-level-hard-stops-first));
skipped for `certificate`:

| `security_type` | Section | On `count == 0` |
|---|---|---|
| `option_grant` | `document_sets` | **No template** — save on, as below |
| `piu` | `certificate_share_classes` | **Hard stop** (`prefix` is `always`) |
| `piu` | `document_sets` | **Soft** — omit question and note in one line; `validate_drafts` decides ([SKILL.md hard rule 4](../SKILL.md#hard-rules)) |

Hard stop, before saving anything (no unit class: see [Missing setup](mutate-recovery.md#missing-setup-the-page-that-adds-it)):

> *"Your corporation doesn't have any unit classes set up yet. Create one in the Carta app, then come back."*

**No template** (option grant, or RSU or SAR with `document_sets` `count` 0) is not a stop. Render
the app, save the rows with no `document_set_id` and file the sources: Carta's check shows the
missing agreements on the Documents cell, and holds the issue. Then say the `document_set` line of
[Missing setup](mutate-recovery.md#missing-setup-the-page-that-adds-it).

Soft one-liner:
> *"This company has no profits-interest document templates. Carta will reject the issuance if your company requires a grant agreement — set one up in the Carta app if it does."*

A missing/`null`/malformed section is a **failed fetch**, not `count: 0`: run its fallback command
and gate on that count (if the fallback fails too, report its error verbatim and stop as a fetch
failure). Two rules follow:
- **An absent field is unknown, never a fact.** Never claim something is "not configured" from an
  omitted key.
- **Never silently drop an explicit request.** Send it and surface the server's verdict, or stop and
  say you cannot honor it.

### Blockers — act on them first

`include_bootstrap: true` always returns `blockers` (`[{key, severity, message, evidence}]`) and
`blockers_summary`. **Branch on `key`, never on message text.**
- `hard_stop`: save nothing; stop and report `message`.
- `needs_decision`: continue, put the decision to the human; never resolve it yourself. Exception: a non-US `valuation.no_active_fmv` with no `history` stops like a `hard_stop` (see its row).
- `informational`: note in one line of the reply; do not block.

| Key | Severity | Means |
|---|---|---|
| `option_plan.none_selectable` | `hard_stop` | No live plan (none or all expired). A live plan with 0 shares left does not fire it (see below) |
| `grant_expiration.before_issue_date` | `hard_stop` | Plan-derived expiry < issue date |
| `grant_expiration.unchecked_no_issue_date` | `informational` | No `issue_date` passed; compare each plan's derived expiry against `knowns_seed.today_iso` (expiry < today = `before_issue_date` hard stop) |
| `valuation.no_active_fmv` | `needs_decision` | No live valuation. [US company](#option-grant-resolve-the-fmv-and-the-jurisdiction): 409A offer ([mutate-recovery.md § Fix it in this chat](mutate-recovery.md#fix-it-in-this-chat)). Non-US, no `history`: stop and save nothing; ask no exercise price and offer no 409A; reply with `BASE_URL/corporations/<CORP_ID>/valuations/international/`. Non-US with `history`: FMV step 4 |
| `valuation.multiple_active_same_class` | `needs_decision` | HMRC AMV and UMV both live — admin picks; leave exercise price unanswered until they do |
| `jurisdiction.unresolved_conflict` | `needs_decision` | Competing signals and **no verdict** — present evidence to admin; **do not** run the precedence ladder below |

**Option grants: no live plan is a `hard_stop`.** `option_plan.none_selectable` catches no plan and
expired plans. For no plan or an expired plan (named, with its date), stop with its message and end
it as [Missing setup](mutate-recovery.md#missing-setup-the-page-that-adds-it) says:

> *"\<Company\>'s only [equity plan](<article>), \<name\>, expired on \<MM/DD/YYYY\>. Carta can't issue an option grant without a live plan — adopt a new one or extend that one in the Carta app, then come back."*

**A live plan with no/too few shares left is not a stop.** Save drafts on it, note in one line that
the set issues once the pool has room, and offer [the pool increase](mutate-recovery.md#fix-it-in-this-chat).
If `blockers` is absent, check `option_plans` for `is_expired == false` manually and stop on zero.

### PIU: check issuer eligibility

Read `draft_set_init.isLLC` (nothing server-side rejects a PIU on a C-corp):
- `true` → continue.
- `false` → warn once via `AskUserQuestion` before the first save: *"\<Company\> isn't set up as an
  LLC or partnership on Carta, and profits interests are normally issued by one. Continue anyway, or
  switch to certificates?"*
- absent/`null` → treat as unknown; continue without warning.

### 409A checks

When `issuance_defaults.is_409a_required` is true, check once per set before the first save and put
it in one line of *What I drafted* (for option grant/SAR, replacing "from the [409A](<article>) of <date>").
In chat, link the first 409A.
- **Option grant or SAR**: `latest_409a.has_financing_after` true → *"A new financing came after your [409A](<article>) of <effective_date>. A grant priced from this 409A can cause tax penalties. Update your 409A before you issue."* Else `is_stale` true → *"Your [409A](<article>) of <effective_date> is more than 12 months old or expired. A grant priced from this 409A can cause tax penalties. Update your 409A before you issue."* (Below-409A price is handled by save check + § 6; expired 409A uses [FMV step 4](#option-grant-resolve-the-fmv-and-the-jurisdiction).)
- **RSU**: only a 409A on the grant date matters. Expired 409A (`latest_409a` non-null, save check says *"There is no fair market value on file for share class …"*): say the [409A](<article>) of <effective_date> expired and make the 409A offer (not an item). `latest_409a` null: say you can't find a [409A](<article>) in Carta for <grant date>, and that an RSU needs one on its grant date, and ask if the company has one — make the 409A offer ([mutate-recovery.md § Fix it in this chat](mutate-recovery.md#fix-it-in-this-chat)) only if they say none.

With no `issuance_defaults` or `is_409a_required` false, say none of these.

### Option grant: resolve the FMV and the jurisdiction

**Skipped for `certificate` and `piu`.** Both are batch-level; resolve once.
A **US company** has resolved jurisdiction `US`, `company_profile.country` `USA` or none, and no EMI,
CSOP, or share-price signal.

Prefer `international_valuations.active` (already filtered to live valuations; covers 409A, EMI,
CSOP, SHARE_PRICE):
1. **Narrow to the chosen option plan's common share class** (`common_share_class_name`), dropping
   preferred-class FMVs.
2. **One row survives** → exercise-price default; name `support_reference_type` (`409A`/`EMI`/`CSOP`/`SHARE_PRICE`; the `*_VALUATION_REPORT` wire forms mean the same thing).
3. **Two or more survive on the same class** (e.g. HMRC AMV + UMV) → **do not pick**; put both to
   the admin as one item.
4. **`active` empty, `history` non-empty** → expired (also `valuation.no_active_fmv`). US company: say *"Your [409A](<article>) expired on <expiration_date>."*, ask no price, and make the 409A offer ([mutate-recovery.md § Fix it in this chat](mutate-recovery.md#fix-it-in-this-chat)). Non-US: say when cover ended and ask for the price.
5. **Both empty** → `valuation.no_active_fmv`: ask no price and do not call `AskUserQuestion` for an exercise price; follow [Blockers](#blockers--act-on-them-first).

If `international_valuations` is `null` in `errors`, fall back to `valuations_409a` (`current_409a`,
checking `is_expired`); if both failed, call `cap_table:list:valuations` without `type` (page with
`after: next` while `has_next`; live rows have `status: "active"`; price is `price.amount` in
`price.currency`; drop `price_type == "asc718"`; `source` = `support_reference_type`; match
`share_class_name` or `other_share_class_names` to `common_share_class_name`).

**Jurisdiction** (gates which 3 `so_type`s to offer — never offer all 9 across US/UK/AU): prefer
`jurisdiction_evidence.signals`; otherwise:

1. the active valuation's `currency` (`GBP` → UK, `AUD` → AU, `USD` → US);
2. `option_plans[].scheme_type == "EMI"` → UK;
3. `EMI`/`CSOP` `support_reference_type` in valuations → UK;
4. the company's `country` from [companion-surface.md § 3](companion-surface.md#3-start)'s `cap_table:get:company_profile` read: `GBR` → UK, `AUS` → AU;
5. otherwise `US` (state this assumption in the reply).

Set batch `currency` from the same source; per-`so_type` autofill ([payload-reference.md](payload-reference.md#so_type-auto-fill-rules)) governs final `currency`/`exemption`.

---

## Phase 1 — Resolve each row + reconcile share classes

Working set = rows from files/prompt (do not re-ask given fields). Read
[payload-reference.md](payload-reference.md) first if not yet read.

Match each row's name case-insensitively against `issuance_init`'s `stakeholders` section:
- **One match** → reuse `email`, `event_relationship`, `kind`, `id` (stamp `stakeholder_id`). No MCP call.
- **No match** → batch all misses in **one** `cap_table__list__stakeholders` call with `stakeholder=`
  (never `search=` for multiple names, and never a per-name loop). On `not_found` (names new
  stakeholders), re-call once with remaining names. `ambiguous` → `which_person` item. Never ask for
  an email already on the cap table. **A zero-result `search` with more than one name is a malformed
  query, not an absent person**: never conclude the people are new from one; re-issue it as
  `stakeholder=`, else you duplicate stakeholders.
- **Multiple matches** → `which_person` item ([companion-surface.md § 6](companion-surface.md#6-ask-whats-missing-once)).

For existing stakeholders, the cap-table record always wins on `issue_date_relationship` and
`stakeholder_kind`. For new stakeholders, use file/prompt `relationship` and `stakeholder_kind`
(defaulting to `INDIVIDUAL`, or `ORGANIZATION` per [companion-surface.md § 5](companion-surface.md#5-build-the-draft-set)
step 1 / [certificate-fields.md](certificate-fields.md)). Never drop `email`, `issue_date_relationship`,
`stakeholder_kind`, or `stakeholder_id` (engine rule 4).

**Push back on parsing only** — empty required field, unparseable quantity/date (ask `YYYY-MM-DD` or
`MM/DD/YYYY`), broken email shape, or `0`/blank required price (except **ZEPO** and **certificate/RSA
on an LLC**). Leave all other validation (price vs FMV, decimals, future dates, state codes,
exemptions, prefix) to the server.

### Share-class reconciliation (certificate)

See [certificate-fields.md § Share-class reconciliation](certificate-fields.md#share-class-reconciliation-certificate).

### Unit-class + equity-plan reconciliation (PIU)

See [piu-fields.md § Resolution helpers](piu-fields.md#resolution-helpers-piu): unit class comes from
`certificate_share_classes`, goes in `prefix`, and is **labelled "Unit class"**; equity plan is
**per row, optional, and never defaulted** (never pass `equity_plan_id` on a PIU mutate).

### Option-plan reconciliation (option grant)

From `issuance_init`'s `option_plans`: use the named plan, else the latest non-expired plan
(`is_expired: false`, highest `id`) with shares left (else the latest non-expired). Zero non-expired
→ stop with Phase 0.5's [live-plan check](#blockers--act-on-them-first) message; never issue off an
expired plan. Never recompute `available_quantity`. Pass `equity_plan_id` only on the first mutate;
stamp `plan_name` as a [review-only field](option-grant-fields.md#review-only-fields-option-grant--never-sent-to-the-mutate).

---

## Resume an existing draft set

See [resume-flow.md](resume-flow.md#resume-an-existing-draft-set).

---

## Shared resolution helpers

The picklist source, default posture, and "no value" handling for each open pick; each becomes
one item in [companion-surface.md § 6](companion-surface.md#6-ask-whats-missing-once),
never a question of its own, except the default schedule below.

### Vesting resolution

From `vesting_templates`: one option per template (name + `summary_short` + `vesting_type`) →
`vesting_template: <id>`; `"No vesting"` → leave unset. When files/image/prompt state vesting terms,
read [new-vesting-schedule.md](new-vesting-schedule.md) before picking, also when a template seems
to match or the terms leave out the length: it completes the terms, matches them, or creates the
schedule that none matches. Stated terms never take `default_vesting_template`.

| Flow | Default posture | "No vesting" |
|---|---|---|
| Certificate / PIU | `default_vesting_template`, else opt-in | Normal |
| Option grant | `default_vesting_template`, else item in ask | Accepted, warn — atypical |
| RSA, RSU, SAR, CBU | `default_vesting_template`, else item in ask | Normal |

When `issuance_defaults.default_vesting_template` is set, that template is the pick when no file or
the prompt gives a schedule, as [companion-surface.md § 5](companion-surface.md#5-build-the-draft-set)
step 1 says; it is not an item in the ask.

When it is not set, an "item in ask" flow's schedule is a `needs_input` card item, even with one
template or a clean check: never pick or omit it.

### Acceleration resolution

Only when vesting is set: `acceleration_templates` → `acceleration_template: <id>`; `"No acceleration"` → unset.

### Type-specific helpers

- **Certificate**: [Legend](certificate-fields.md#legend-resolution-certificate), [Dividend accrual start date](certificate-fields.md#dividend-accrual-start-date-resolution), [Rule 144 difference reason](certificate-fields.md#rule-144-difference-reason), [Corresponding interest](certificate-fields.md#corresponding-interest-capital-interests).
- **Option grant**: [Exercise periods, document set, board approval](option-grant-fields.md#resolution-helpers-option-grant).
- **PIU**: [Unit class, equity plan, threshold, document set, board approval, corresponding interest](piu-fields.md#resolution-helpers-piu) (**unit class is never ranked**; sole class defaults, ≥2 asks), Dividend accrual start date (as Certificate).

---

## Row templates

Every `always` slot must be non-null before saving (engine rule 4); review-only fields are never sent:
- [certificate-fields.md § Certificate row](certificate-fields.md#certificate-row)
- [option-grant-fields.md § Option-grant row](option-grant-fields.md#option-grant-row)
- [piu-fields.md § PIU row](piu-fields.md#piu-row)

## Pre-mutate checklist

Before every mutate:
- [ ] `security_type` passed on every call
- [ ] `issue_date_relationship`, `email`, `stakeholder_kind`, `stakeholder_id` from `issuance_init` / `stakeholder=` lookup
- [ ] **Cert:** `prefix`. **Grant:** option plan + `so_type` autofills (`currency`, `exemption`). **PIU:** `prefix`, `threshold_value` + `threshold_value_type`, equity plan resolved or deliberately empty
- [ ] Every `always` field populated (engine rule 4)
- [ ] **Apply only:** user confirmed latest preview's `summary` ([companion-surface.md § 8](companion-surface.md#the-review))
- [ ] Retry: `draft_set_id` + each row's `draft_pk` ([SKILL.md hard rule 3](../SKILL.md#hard-rules))

---

## Build the mutate payload from your Phase-1-resolved rows

Run the serializer to enforce `MM/DD/YYYY` on `grant_expiration_date`/`vesting_start_date`/`rule_144_date`
(ISO elsewhere), strip non-payload/review-only keys (`import_notes`, `row_key`, `plan_name`,
`document_set_label`, `exercise_periods_text`, `legend_body`), and omit empties while keeping `0`
prices, `needs_board_approval: false`, and explicit `vesting_template: null`. Pass what it returns
as `drafts` verbatim, with your scratchpad directory written out in full. Any file you hand a script
is written fresh from this turn's own fetch, in this session's scratchpad. Never read one back and
never inherit one.

```bash
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-issuance/scripts/serialize_drafts.py" --security-type <option_grant|certificate|piu> --rows "<scratchpad>/_rows.json" --out "<scratchpad>/_drafts.json"
```

Exit 2 names an unreadable date — fix and re-run. Re-run engine rule 4, then mutate.

---

## Validate without issuing

`validate_drafts` is read-only (`read_tool`) and returns `{validation, duplicates}` without saving:

```
mcp__carta__read_tool({"name": "cap_table__mutate__validate_drafts", "arguments": {
  "corporation_id": <corporation_id>, "security_type": "<certificate|option_grant|piu>",
  "draft_set_id": <draft_set_id>}})
```
