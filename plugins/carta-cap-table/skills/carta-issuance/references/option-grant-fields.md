# Option-grant-only fields

For `security_type` `option_grant` only. Vesting and acceleration: [engine.md § Shared resolution
helpers](engine.md#shared-resolution-helpers).

---

## Per-type values

| | `option_grant` |
|---|---|
| Account gate | stop if no live option plan ([§ No live plan](#no-live-plan)) |
| `company_setup` picks | 409A, plan, vesting template, document set |
| Summary adds | exercise price + 409A, pool room |
| `set_label` | `Options #<draft_set_id>` |
| `cap_table:list:securities` `type` | `option` |
| Library `document_type` | `Option Agreement`, `Board Consent`, `Equity Plan` |
| Never recommend | share class, valuation-based price |

---

## No live plan

**Option grants: no live plan is a `hard_stop`.** `option_plan.none_selectable` catches no plan and
expired plans. For no plan or an expired plan (named, with its date), stop with its message and end
it as [Missing setup](mutate-recovery.md#missing-setup-the-page-that-adds-it) says:

> *"\<Company\>'s only [equity plan](<article>), \<name\>, expired on \<MM/DD/YYYY\>. Carta can't issue an option grant without a live plan — adopt a new one or extend that one in the Carta app, then come back."*

---

## Option grant: resolve the FMV and the jurisdiction

**Skipped for `certificate` and `piu`.** Both are batch-level; resolve once.
A **US company** has resolved jurisdiction `US`, `company_profile.country` `USA` or none, and no EMI,
CSOP, or share-price signal.

Prefer `international_valuations.active` (already filtered to live valuations):
1. **Narrow to the chosen option plan's common share class** (`common_share_class_name`), dropping
   preferred-class FMVs.
2. **One row survives** → exercise-price default; name `support_reference_type` (`409A`/`EMI`/`CSOP`/`SHARE_PRICE`; the `*_VALUATION_REPORT` wire forms mean the same thing).
3. **Two or more survive on the same class** (e.g. HMRC AMV + UMV) → **do not pick**; put both to
   the admin as one item.
4. **`active` empty, `history` non-empty** → expired (also `valuation.no_active_fmv`). Use the *US company* definition above: a company whose `company_profile.country` is another country is not one, also when the valuation is a 409A or in USD. US company: say *"Your [409A](<article>) expired on <expiration_date>."*, ask no price, and make the 409A offer ([mutate-recovery.md § Fix it in this chat](mutate-recovery.md#fix-it-in-this-chat)). Non-US: say when cover ended and ask for the price as a typed value (in a question, only the options `I'll type it` and `Leave it for now`), with no 409A and no expired price in any option or offer.
5. **Both empty** → `valuation.no_active_fmv`: ask no price and do not call `AskUserQuestion` for an exercise price; follow [Blockers](engine.md#blockers--act-on-them-first).

If `international_valuations` is `null`, fall back to `valuations_409a` (`current_409a`;
`is_expired` true is step 4, with its `expiration_date`); if both failed, call `cap_table:list:valuations` without `type` (page with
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

Set batch `currency` from the same source; per-`so_type` autofill ([§ so_type auto-fill rules](#so_type-auto-fill-rules)) governs final `currency`/`exemption`.

---

## One option grant

**One option grant** — before defaults or saving, check the [proposal](../issuance-import/SKILL.md#one-option-grant).
Conflicts (chat, guided answers or spreadsheet), invalid inputs and ambiguous recipients block saving
on every host, including without a script. Leave disputed fields unset, show sources, and ask which
value to use. Missing values follow normal fill rules; two-document disagreements stay a post-save
`documents_disagree` item ([§ 6](companion-surface.md#6-ask-whats-missing-once)).

For `which_person`, finish an incomplete lookup first (write all results and matching `total` to
`_reference.json`'s `stakeholders` and rerun). With a complete roster, ask the admin to choose an
existing holder or a new person:
- If the chosen existing holder shares an email with a namesake or lacks an email, stamp its
  `stakeholder_id` and details directly without rerunning (get any missing email before saving).
- Otherwise record the [answer](../issuance-import/SKILL.md#one-option-grant) and rerun. For
  `new_person`, a new person needs a distinct email from every namesake (Carta matches an identical
  name and email to the existing holder); save name and email without `stakeholder_id`
  ([§ 7](companion-surface.md#7-answers)). If validation flags only the rejected namesakes as
  possible duplicates, resolve that draft with `stakeholder_id: null` per
  [Duplicate resolution](mutate-recovery.md#duplicate-resolution) without asking again, then
  validate; if the call is refused, tell the admin and don't issue. For an existing holder, use
  `stakeholder_id` and details from `resolved_from.email`.

Skip further name matching once settled.

---

## Option-grant row

Fill literally, under [engine.md § Row templates](engine.md#row-templates)'s rule: every slot
holds a value before review, and a `None` or empty is a skill bug.

```python
{
    "name": <stakeholder.name>, # always
    "email": <stakeholder.email>, # always
    "stakeholder_id": <stakeholder.id>, # always for an existing holder; omit for a new person
    "stakeholder_kind": <stakeholder.kind | "INDIVIDUAL">, # always; resolve as certificate-fields.md
    "issue_date_relationship": <stakeholder.event_relationship>, # always
    "so_type": <file/user, else US: ISO for Employee, NSO otherwise>, # always — § Grant type
    "quantity": <user>, # always
    "exercise_price": <user or "0" for ZEPO>, # always except ZEPO; "0" on others goes back before save (engine.md § Phase 1)
    "currency": <autofill per so_type>, # always
    "needs_board_approval": <bool>, # always — false if consent, signed agreement grant date (§ Board approval), or user gives date; true=pending
    "board_approval_date": <consent, signed agreement grant date, or user, YYYY-MM-DD>, # omit when pending
    "issue_date": <file/user, else board_approval_date, else today_iso, YYYY-MM-DD>, # OMIT when pending: the server refuses one before approval
    "vesting_template": <template.id | null>, # always — null only after explicit "No vesting"
    "vesting_start_date": <holder's documents start date, else issue_date, MM/DD/YYYY>, # non-milestone — § Vesting start date
    "grant_expiration_date": <plan term from issue_date, never after the option_plans entry's expiration_date, MM/DD/YYYY>, # always; when pending, only a date a file or the prompt gives
    "exemption": <autofill per so_type, or omit>, # US — omit
    "document_set_id": <doc_set.id>, # always; omit when the company has none
    "acceleration_template": <template.id or omit>, # optional — only with vesting
    "notes": <user or omit>, # optional
    "custom_label": <user or omit>, # optional
    "early_exercise": <bool or omit>, # optional
    "auto_exercise_at_vest": <bool or omit>, # optional
    "is_flexible_issue_date": <bool or omit>, # optional
    "is_hmrc_notified": <bool or omit>, # EMI only — cleared for other so_type
    "hmrc_notified": <user, YYYY-MM-DD or MM/DD/YYYY, or omit>, # EMI only
    "employment_related": <bool>, # REQUIRED for Unapproved on UK issuers — ask up
    # front, never leave to validation; omit otherwise
    "ato_notified": <bool or omit>, # AU types only (Startup Concessions/Non-Concessional/ZEPO)
    "grant_reason": <user or omit>, # optional — picklist, not free-form
    "draft_pk": <previous_save.draft_pk or omit>, # retry only
}
```

`equity_plan_id` lives on the draft *set*, not the row — pass on the first mutate only.

### Review-only fields (option grant) — never sent to the mutate

Stamp these onto every resolved row for the review surfaces to render:

| Key | Value |
|---|---|
| `plan_name` | the resolved option plan's `name` ([Option-plan reconciliation](engine.md#option-plan-reconciliation-option-grant)) |
| `document_set_label` | the resolved document set's `name` ([Document-set resolution](#resolution-helpers-option-grant)) |
| `exercise_periods_text` | the line of [Exercise-periods resolution](#resolution-helpers-option-grant) |

---

## Payload fields

| Field | Required | Type / format | Notes |
|---|---|---|---|
| `so_type` | always | enum (case-sensitive) | US, none given: `ISO` for an Employee, `NSO` otherwise ([§ Grant type](#grant-type)) |
| `quantity` | always | positive integer | |
| `exercise_price` | always except ZEPO | decimal | **ZEPO: hard-set `"0"`**. ISO warns if `< FMV` |
| `needs_board_approval` | always | bool | `true` = pending (omit `board_approval_date`; when `field_spec` requires it, `needs_input` source); `false` = approved, with date ([§ Board approval resolution](#board-approval-resolution)) |
| `vesting_template` | always | int | |
| `vesting_start_date` | non-milestone template | `MM/DD/YYYY` only (CharField) | Milestone defaults server-side |
| `acceleration_template` | optional | int | |
| `grant_expiration_date` | always; when pending, only a given date | `MM/DD/YYYY` only (`CharField`) | Default: `issue_date` + plan `expiration_years`, 1 day less when `minus_one_day` (true when absent), and **never after the `option_plans` entry's `expiration_date`: take the earlier date** ([Grant expiration](payload-reference.md#grant-expiration-follows-the-plan)). Required for ISO. [Date format quirks](payload-reference.md#date-format-quirks) |
| `exemption` | US issuers | enum | **Omit on US grants**; server defaults to `Rule 701` ([so_type auto-fill rules](#so_type-auto-fill-rules)) |
| `state_exemption` | US, optional | string | **Not collected by carta-issuance** |
| `document_set_id` | always, once the company has one | int | |
| `custom_label` | optional | string | Server auto-generates `ES-{n}` |
| `early_exercise` | optional | bool | **Rejected for ZEPO** |
| `auto_exercise_at_vest` | optional | bool | |
| `is_flexible_issue_date` | optional | bool | |
| `is_hmrc_notified` | EMI only, optional | bool | Cleared for other `so_type` |
| `hmrc_notified` | EMI only, optional | `YYYY-MM-DD` or `MM/DD/YYYY` | |
| `ato_notified` | Startup Concessions/Non-Concessional/ZEPO only, optional | bool | |
| `employment_related` | **`Unapproved` — required** | bool (Yes/No) | UK HMRC "Other ERS" designation: [so_type auto-fill rules](#so_type-auto-fill-rules) |
| `grant_reason` | optional | enum | [Picklists](#picklists-option-grant) |
| `employee_id`, `cost_center`, `job_title`, `salary` | optional | string / decimal | **Not collected by carta-issuance** |

### Never emit (option grant)

- **Option grants**: `exercise_periods`; all termination/exercise count+period pairs (`voluntary_termination_count`/`_period`, `involuntary_termination_count`/`_period`, `involuntary_termination_cause_count`/`_period`, `death_exercise_count`/`_period`, `disability_exercise_count`/`_period`, `retirement_exercise_count`/`_period`); `document_set`; `form_of_option_doc`, `form_of_exercise_doc`, `equity_incentive_plan_doc`, `attachments_uuid`.

### Picklists (option grant)

**`so_type`** (case-sensitive):

| Region | Values |
|---|---|
| US | `ISO`, `NSO`, `INTL` |
| UK | `EMI`, `CSOP`, `Unapproved` |
| AU | `Startup Concessions`, `Non-Concessional`, `ZEPO` |

Always emit `Startup Concessions`, also for *ESS*. *ESOP* is ambiguous — ask which of `Startup Concessions` / `Non-Concessional` / `ZEPO`.

**`grant_reason`** (schema-enforced, not free text):

New Hire · Merit · Promotion · Refresh · Corporate transaction · Relationship change · Retention · Advisor · Consultant · Board · Performance bonus · Boxcar grant

**Leave `grant_reason` unset unless the user or file explicitly named one.** Never infer it from surrounding phrasing (*"grants for our new hires"*).

| Gotcha | Detail |
|---|---|
| Custom-label clash | Colliding `custom_label` is rejected; ask for a new label or clear it and re-save with `draft_pk`. |

## so_type auto-fill rules

Apply before review; each filled value gets its own [*I assumed* line](companion-surface.md#i-assumed-lines). Explicit user input overrides.

| `so_type` | `currency` | `exemption` |
|---|---|---|
| `ISO`, `NSO`, `INTL` | `USD`; outside the US, [companion-surface.md § 5](companion-surface.md#5-build-the-draft-set) | (omit — server defaults to `Rule 701`) |
| `EMI`, `CSOP` | `GBP` | `Non-U.S.` |
| `Unapproved` | `GBP` | (pass through corp default) |
| `Startup Concessions`, `Non-Concessional`, `ZEPO` | `AUD` | `Small Scale` |

**US grants** — omit `exemption` unless explicitly given (never stamp `Section 4(a)(2)` — server defaults to `Rule 701`).

**ZEPO** — `exercise_price = "0"` (hard-set); `early_exercise = false`.

**HMRC fields** — show `is_hmrc_notified` / `hmrc_notified` only when `so_type = EMI`. Cleared otherwise.

**ATO field** — show `ato_notified` only when `so_type ∈ {Startup Concessions, Non-Concessional, ZEPO}`.

**`employment_related`** — **collect up front when `so_type = Unapproved`**, never leave it to validation (Yes/No — *"was this grant acquired by reason of employment?"*; `No` is valid, blank fails `validate_drafts`). Omit for all other `so_type`s (including `EMI` and `CSOP`, which have their own returns).

---

## Resolution helpers (option grant)

### Exercise-periods resolution

**Display only — never sent.** Render the plan's six count+period pairs as one line in the
review, tagged `(inherited from <plan name>)`, and stamp it onto every row as
`exercise_periods_text`. Never emit the termination/exercise fields.

### Document-set resolution

**Don't re-issue `cap_table:get:document_sets` for data the
[account-setup gate](engine.md#account-setup-gate-option-grant-and-piu) already holds.** None →
stamp nothing, as the gate says.

Use the `document_sets` list the gate validated — init's section, or the gate's fallback fetch
when init named the section in `errors`. One → default silently, stamp `document_set_id`, tag
`(default — only template)`. Multiple → a `needs_input` cell, an item asked after the save,
that recommends the newest set (the highest `id`). Never emit the document fields
([§ Never emit](#never-emit-option-grant)). Stamp the chosen set's
`name` onto every row as `document_set_label`.

### Board approval resolution

A board approval date the files or prompt give: `needs_board_approval = false` and that date.
Each row's date comes from the consent that lists its holder. When two consents give one holder different dates, the cell is a `documents_disagree`
item, its source with `alternatives`.

**A signed agreement's grant date is a board approval date the files give.** With no board
consent for the grant and no other board approval date in the files or prompt, a signed option
agreement (for an RSU, a signed RSU award agreement) that gives the grant date is that date:
`needs_board_approval = false`, and `board_approval_date` and `issue_date` that grant date.
Create no board consent for these rows. Signed means it carries the signatures: each signer's
name with a signature mark or a signing date, or an e-signature stamp such as a DocuSign
envelope id. A form of agreement, a template, a blank signature line or an offer letter "subject
to approval by the Board" is not signed: the rule below applies. Say it as one line of *What I
drafted*: *"The agreement has a grant date of 03/03/2026, so I marked the grants board approved
on that date. If the board has not approved them, tell me and I will mark them pending."*
When the user says the board has not, save those rows again pending, as below; an option row
drops `issue_date`, an RSU row keeps it.

With none: save the rows pending board approval, and ask nothing before the save:
`needs_board_approval = true`, **no `board_approval_date` key** (an empty string errors; a date
contradicts pending). Never save a grant approved with no document or user word for it. The source
of `needs_board_approval` is `{kind: "company_setup", label: "No board approval given"}`
(`default_used` when the set is built from documents), or `added_by_you` with the user's words as
`note` when the user says the board has not approved; never `needs_input`. The empty date gets no
source, except when `field_spec` requires `board_approval_date` for a pending row: record a
`needs_input` source for it, it is an item (card or question), and write no Board approval line in
*I assumed* (not even for `needs_board_approval`). Else no item asks the date; after the save
(after [companion-surface.md § 5](companion-surface.md#5-build-the-draft-set) step 6, before any
card, § 8 or reply — on every host, app hosts included), unless the user said it has not, ask one
`AskUserQuestion`, "Has your board already approved these grants?": "Yes — I'll give the approval
date" / "Not yet"; never "Do they need board approval?". "Not yet" answers
only this question: the grants stay pending, and the same turn goes on to the open items or, with none,
to § 8 (with no app, before any reply, the first step that applies in
[issue-and-close.md § Stays a draft](issue-and-close.md#stays-a-draft)).
*I assumed* gives [its Board approval date row](companion-surface.md#i-assumed-lines).

When the user then gives the date, save the rows again with `needs_board_approval = false`, that
date as `board_approval_date`, each of the two with an `added_by_you` source, the `issue_date` of
[companion-surface.md § 5](companion-surface.md#5-build-the-draft-set) step 1, the
`grant_expiration_date` counted from it, and the
`vesting_start_date` of [§ Vesting start date](#vesting-start-date). A pick with no date typed is
no date: ask for it, and save nothing approved until the user gives it.

Render the review's Board approval cell as `Awaiting board approval` when `true`.

### The preview

When `issue_summary` is absent or `held_for_board_rows` is 0, skip this choice and preview
directly. When `missing_signatory` is true, skip this choice and follow
[mutate-recovery.md § Missing signatory](mutate-recovery.md#missing-signatory), its one preview included.

Before the preview, when the draft set read's `issue_summary` has `held_for_board_rows` above 0
and `missing_signatory` false, ask one `AskUserQuestion`, "How should these grants get board
approval?", none recommended: "Board already approved — I'll give the date" (save them approved,
then read the set again), left out when the user said in this same turn it has not, as a `Not yet` to
the board approval question does; "Publish board
consent to all board members" (emails every board member), unless `publishes_board_consent` is
false; "Don't send it yet" (they stay drafts until a board consent you create in Carta approves
them). On any later turn when the user asks to issue again, read the set and ask this question
again with "Board already approved — I'll give the date" included (an earlier turn's "Not yet" or
"Don't send it yet" does not carry over). When only "Don't send it yet" is left, take it without
asking; both then and whenever the user asked to send the consent while `publishes_board_consent`
is false, say in the reply that Carta can't send a board consent for these grants and they wait
for a board consent you create in Carta. Skip this question when the user asked Carta to send the
consent and `publishes_board_consent` is not false. Send `"publish_board_consent": true` only then
or after the publish pick; a yes to an approval question is neither. After "Don't send it yet"
with `issuable_rows` 0, preview and confirm nothing: end as an unconfirmed issue does
([companion-surface.md § The review](companion-surface.md#the-review)).

### Grant type

`so_type` comes from the files or the prompt first, also an ISO for a non-employee: save it, and its check error is an item. Else, at a US company: `ISO` for a row
whose `issue_date_relationship` is `Employee`, `NSO` for every other row, with its
[*I assumed* line](companion-surface.md#i-assumed-lines). A row
with no known relationship, and a grant outside the US, keeps the grant type that no file or
the prompt gives as a `needs_input` item.

### Vesting start date

On a schedule that is not milestone-based, `vesting_start_date` is the vesting start or vesting
commencement date the holder's documents or the prompt give, also through a clause that names
another document ("vesting begins on the recipient's start date", "the effective date of the
advisor agreement"): the date that document gives for this holder. An offer letter's start date
is the vesting start when a consent or the letter says vesting begins on the start date. Else it
is the row's `issue_date`, with its [*I assumed* line](companion-surface.md#i-assumed-lines). A
row waiting for the board gets no start date from this rule.

### Tax note

A US grant with `early_exercise` true: say in one line of *What I drafted* and again after the
issue, *"If <holder> exercises early, they may file an [83(b) election](<article>) with the IRS within 30 days
after the exercise. The holder files it, not Carta. Ask your counsel."* It is optional.

---

## Close

| State | Template |
|---|---|
| Issued, grant (uniform) | *"N \<so_type\> option grants issued on \<company\> — \<issue date\>. Open \<company\>'s securities ledger in Carta to see the new grants, or find them under the \<plan name\> plan."* |
| Issued, grant (mixed) | as above, but *"N option grants (X ISOs, Y NSOs) issued on …"* |
