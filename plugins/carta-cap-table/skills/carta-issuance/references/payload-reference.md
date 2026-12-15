# Payload reference

Authoritative shape for the `drafts` payload on `save_drafts`. Read this before constructing any payload — no invented keys.
Unknown keys fail with `Unknown draft field` or are dropped silently.

This is the **final mutate** contract: the keys below are what goes on the wire.

Contents: [Common fields](#common-fields-all-flows) ·
[Certificate-only](#certificate-only-fields) · [Option-grant-only](#option-grant-only-fields) ·
[PIU-only](#piu-only-fields) ·
[Never emit](#never-emit) · [Picklists](#picklists) ·
[so_type auto-fill](#so_type-auto-fill-rules) · [Date format quirks](#date-format-quirks) ·
[camelCase and snake_case](#camelcase-and-snake_case) · [Gotchas](#gotchas)

## Common fields (all flows)

| Field | Required | Type / format | Notes |
|---|---|---|---|
| `name` | always | string ≤ 256 | Full legal name |
| `email` | always | valid email | |
| `stakeholder_kind` | always | enum (uppercase) | `INDIVIDUAL` or `ORGANIZATION` — **case matters**. Never `NON-INDIVIDUAL`: the save drops it without an error and stores `INDIVIDUAL` |
| `issue_date_relationship` | always | enum | See [Picklists](#picklists) |
| `issue_date` | always, except a pending-board option grant | `YYYY-MM-DD` or `MM/DD/YYYY` | **Omit the key entirely when `needs_board_approval` is `true`.** `DraftOptionsIssueDateFieldValidator` rejects it: *"Issue date is not applicable for grants that are not board approved."* A grant takes its issue date from the board's approval, so there is none to send yet |
| `board_approval_date` | certs: always. Grants: when `needs_board_approval = false`. **PIU: optional** | `YYYY-MM-DD` or `MM/DD/YYYY` | Usually ≤ `issue_date`. Grants: omit entirely when pending — server rejects empty string. **PIU has no ordering rule against `issue_date` and no pending state** — omit the key to issue with no date on record. |
| `currency` | always | ISO 4217 | `USD` for US; per-`so_type` autofills for grants; outside the US, [companion-surface.md § 5](companion-surface.md#5-build-the-draft-set) |
| `state_of_residency` | optional | 2-letter US state OR 3-letter ISO country | Server doesn't enforce. **Not collected by carta-issuance** |
| `notes` | optional | string | |
| `draft_pk` | retry | int | Pk of existing draft row — updates in place |
| `stakeholder_id` | optional | int | Bypasses duplicate detection |
| `delete` | optional | bool | With `draft_pk`, removes row on next save |
| `fund_structure` | optional — paper corps only | bool (Yes/No), tri-state | "Part of fund structure" designation. **Never prompt for it** — accepted when the caller supplies it (parameter or sheet column), and otherwise only surfaced when `validate_drafts` demands it. `null` / `false` / `true` are distinct; send `false` as `false`, never omit it. See [fund-structure recovery](#recovering-a-fund-structure-block) |

## Certificate-only fields

| Field | Required | Type / format | Notes |
|---|---|---|---|
| `prefix` | always | string (1–10 chars) | Share-class prefix. **NOT `share_class` / `shareClass` / `share_class_id`** |
| `quantity` | always, except on an `INVESTED_CAPITAL` class | positive number | Read the class's `quantity_semantics` — see [PBO quantity](#pbo-quantity) |
| `law_firm_price` | paid issuances | decimal | Up to 50 decimal places. `0` allowed for LLC corporations (rejected with *"Value must be greater than 0"* for non-LLC corps) |
| `legend_id` | US issuers | int | **Never send `legend` body** |
| `exemption` | when `field_spec` has it | enum | The `field_spec` `default_value` when it has one (`Non-U.S.` outside the US), else from the share class, then the holder's relationship — see [certificate-fields.md § Exemption](certificate-fields.md#exemption) |
| `prefix_number` | optional | int or `<letters>-<digits>` | Server auto-numbers if omitted. Free-form strings raise `ValueError` |
| `cash_paid` | optional | decimal ≥ 0 | |
| `corresponding_interest` | optional, capital interests only | bool | Also issues the matching capital interest in the parent LLC. Only `true` is meaningful. Unasked, send it only on an `INVESTED_CAPITAL` class that reports `has_corresponding_interest` true where the `field_spec` lists it, **or whenever the user explicitly asked for one** ([certificate-fields.md](certificate-fields.md#corresponding-interest-capital-interests)) |
| `debt_canceled` | optional | decimal ≥ 0 | |
| `convertible_note` | optional | string ≤ 256 | Pk or label — no server FK validation. **Not collected by carta-issuance** |
| `rule_144_date` | US restricted | `MM/DD/YYYY` only (CharField) | Optional at save; enforced at issue |
| `rule_144_difference_reason` | if `rule_144_date` ≠ `issue_date` | enum | |
| `vesting_template` | `default_vesting_template`, else opt-in | int | Posture: [engine.md § Vesting resolution](engine.md#vesting-resolution) |
| `vesting_start_date` | if `vesting_template` set | `MM/DD/YYYY` only (CharField) | |
| `acceleration_template` | optional | int | |
| `dividend_accrual_start_date` | optional — share class has non-cash dividends | `YYYY-MM-DD` or `MM/DD/YYYY` | Send it only when the user gives a date; left out, the certificate accrues from its issue date. Server rejects it on any other class (`"Cash"`, `"No dividend"`, or no value) |
| `employment_related` | optional — UK issuers | bool (Yes/No) | UK HMRC "Other ERS" designation. Accepted, but **not collected by carta-issuance** — unlike Unapproved option grants, no certificate validation rule requires it, so this skill doesn't ask. Remains valid server-side for other callers |

### PBO quantity

A certificate or PIU `quantity` depends on the class's `quantity_semantics`
(`cap_table:get:certificate_share_classes`, or `sections.certificate_share_classes` on the
bootstrap). carta-web sends the key only when the corporation accepts percentage-based
ownership (PBO) issuance.

| `quantity_semantics` | `quantity` |
|---|---|
| `PERCENT` | Percentage points, 0 to 100, at most 12 decimal places. `2.75` is 2.75%. `0` is valid. Never convert it to a share count |
| `INVESTED_CAPITAL` | Never sent — omit the key, even when the user gives one. Invested capital sets the ownership and carta-web stores the quantity as null; a stored one reads as a unit count |
| `UNIT`, or no key | A positive count of shares or units, as before |

Each row reads its own class, so one draft set can mix `UNIT` and `PERCENT` rows. A
percentage on any other class goes back to the user: ask for a percentage-based class (on a PIU,
also to clear a plan whose unit class is not `PERCENT`). With no `PERCENT` class, say issuing a
percentage needs one, or, when no class carries `quantity_semantics`, that this company does not
issue by percentage. Never send the percentage as a count.
Option grants have no share class and are always `UNIT`.

On a `PERCENT` or `INVESTED_CAPITAL` class, `authorized` and `available` do not limit the
issuance. Do not add percentages to unit counts.

## Option-grant-only fields

| Field | Required | Type / format | Notes |
|---|---|---|---|
| `so_type` | always | enum (case-sensitive) | US, none given: `ISO` for an Employee, `NSO` otherwise ([option-grant-fields.md § Grant type](option-grant-fields.md#grant-type)) |
| `quantity` | always | positive integer | |
| `exercise_price` | always except ZEPO | decimal | **ZEPO: hard-set `"0"`**. ISO warns if `< FMV` |
| `needs_board_approval` | always | bool | `true` = grant is pending board approval (omit `board_approval_date`). `false` = grant already approved (collect `board_approval_date`). Resolved via Board approval resolution. |
| `vesting_template` | always | int | Required server-side |
| `vesting_start_date` | non-milestone template | `MM/DD/YYYY` only (CharField) | Milestone defaults server-side |
| `acceleration_template` | optional | int | |
| `grant_expiration_date` | always | `MM/DD/YYYY` only (`CharField`) | Default is the **plan's** term — see [Grant expiration](#grant-expiration-follows-the-plan). Required for ISO. ISO `YYYY-MM-DD` is rejected with `Date is invalid` — see [Date format quirks](#date-format-quirks) |
| `exemption` | US issuers | enum | Autofilled by `so_type` — but **omit on US grants**; the server defaults to `Rule 701`. See [so_type auto-fill rules](#so_type-auto-fill-rules) |
| `state_exemption` | US, optional | string | Free-form; don't default. **Not collected by carta-issuance** |
| `document_set_id` | always | int | |
| `custom_label` | optional | string | Server auto-generates `ES-{n}`. Unique per corp |
| `early_exercise` | optional | bool | **Rejected for ZEPO** |
| `auto_exercise_at_vest` | optional | bool | |
| `is_flexible_issue_date` | optional | bool | |
| `is_hmrc_notified` | EMI only, optional | bool | Cleared for other `so_type` |
| `hmrc_notified` | EMI only, optional | `YYYY-MM-DD` or `MM/DD/YYYY` | Stored as `DateTimeField` on the draft model — server normalises both inputs |
| `ato_notified` | Startup Concessions/Non-Concessional/ZEPO only, optional | bool | |
| `employment_related` | **`Unapproved` — required** | bool (Yes/No) | UK HMRC "Other ERS" designation. `validate_drafts` rejects a blank one, so **collect it up front**. `No` is a valid answer; only unanswered fails. Not required for `EMI` / `CSOP` (own returns) — omit for every other `so_type`. See [so_type auto-fill rules](#so_type-auto-fill-rules) |
| `grant_reason` | optional | enum | See [Picklists](#picklists) — schema-enforced, not free text. **Never infer it**; leave unset unless the user or file named one |
| `employee_id`, `cost_center`, `job_title`, `salary` | optional | string / decimal | Pass-through — **not collected by carta-issuance** (design feedback dropped these from this skill's surfaces; they remain valid server-side for other callers) |

`equity_plan_id` lives on the draft **set**, not the row — pass on the first mutate only.

## PIU-only fields

| Field | Required | Type / format | Notes |
|---|---|---|---|
| `prefix` | always | string (1–10 chars) | The **unit class** prefix. **NOT `share_class` / `share_class_id`** |
| `quantity` | always, except on an `INVESTED_CAPITAL` class | positive number | Read the class's `quantity_semantics` — see [PBO quantity](#pbo-quantity) |
| `threshold_value` | always | decimal ≥ 0, ≤ 12 dp | The value the unit shares above. The user gives it; the last PIU's is only a hint ([piu-fields.md § Threshold value and type](piu-fields.md#threshold-value-and-type)) — a `0` is valid and must survive |
| `threshold_value_type` | always | enum | `Unit` or `Overall` only — see [Picklists](#picklists) |
| `exemption` | always | enum | Unconditionally required, unlike a certificate's. The `field_spec` `default_value`: `Rule 701`, or `Non-U.S.` outside the US ([piu-fields.md § Exemption](piu-fields.md#exemption)) |
| `option_plan` | **optional** | plan pk **as a string** | Empty issues off the unit class's own authorized total; set issues off the plan's pool. The plan's share class must match `prefix`. See the gotchas below |
| `document_set_id` | conditional | int | Server fills `purchase_agreement_doc` + `equity_incentive_plan_doc` from it. Required only when the issuer's properties demand the documents |
| `vesting_template` | `default_vesting_template`, else opt-in | int | Posture: [engine.md § Vesting resolution](engine.md#vesting-resolution) |
| `vesting_start_date` | if `vesting_template` set | `MM/DD/YYYY` only (CharField) | |
| `acceleration_template` | optional | int | |
| `corresponding_interest` | optional | bool | Also issues a matching interest in the parent LLC. Only `true` is meaningful. Send it when the unit class reported `has_corresponding_interest`, **or whenever the user explicitly asked for one** — `DraftCorrespondingInterestValidator` is the authority, not the share-class read ([piu-fields.md](piu-fields.md#an-explicit-request-is-never-silently-dropped)) |
| `prefix_number` | optional | int or `<letters>-<digits>` | Server auto-numbers if omitted. Digits only after coercion |
| `cash_paid` | optional | decimal ≥ 0 | "Consideration price" — UK growth shares only |
| `is_flexible_issue_date` | optional | bool | Only ever stamped `true` server-side, never `false` |
| `employment_related` | optional | bool | Accepted, but **not collected by carta-issuance** — no PIU validation rule requires it, unlike an Unapproved grant |
| `dividend_accrual_start_date` | optional — unit class has non-cash dividends | `YYYY-MM-DD` or `MM/DD/YYYY` | As on a certificate: send it only when the user gives a date; left out, the PIU accrues from its issue date. Server rejects it on any other unit class ([certificate-fields.md § Dividend accrual start date resolution](certificate-fields.md#dividend-accrual-start-date-resolution)) |

**Not on a PIU at all.** No `exercise_price`, `so_type`, `grant_expiration_date`,
`law_firm_price`/price-per-share, `legend_id`/`legend`, `rule_144_date`,
`rule_144_difference_reason`.

## Never emit

Server-resolved, UI-only, or vestigial. Sending these raises `Unknown draft field` or is dropped.

- **Certificates**: `legend` (server fills from `legend_id`), `vesting_acceleration_name`, `vesting_acceleration`, `custom_vesting`, `vesting_type`, `early_exercise`, `milestone_terms`, `publish_board_consent`.
- **PIUs**: `legend`, `custom_vesting`, `vesting_type`, `vesting_acceleration`,
  `vesting_acceleration_name`, `early_exercise`, `document_set`, `purchase_agreement_doc`,
  `equity_incentive_plan_doc`, `attachments_uuid`, `law_firm_price`, and the two
  `DraftCertificate`-only fields above.
- **Option grants**: `exercise_periods`; all termination/exercise count+period pairs (`voluntary_termination_count`/`_period`, `involuntary_termination_count`/`_period`, `involuntary_termination_cause_count`/`_period`, `death_exercise_count`/`_period`, `disability_exercise_count`/`_period`, `retirement_exercise_count`/`_period`); `document_set`; `form_of_option_doc`, `form_of_exercise_doc`, `equity_incentive_plan_doc`, `attachments_uuid`.

## Picklists

**`stakeholder_kind`** (uppercase): `INDIVIDUAL` · `ORGANIZATION`. `NON-INDIVIDUAL` is the bulk stakeholder
import's label, not a draft value: the save drops it and stores `INDIVIDUAL`.

**`issue_date_relationship`** (exact strings):

| | |
|---|---|
| `Advisor`, `Ex-Advisor` | `Board member`, `Ex-Board member` |
| `Consultant`, `Ex-Consultant` | `Employee`, `Ex-Employee` |
| `Executive` | `Founder` |
| `International Employee`, `Ex-International Employee` | `Investor` |
| `Officer` | `Other` |

If user gives an unfamiliar value, ask them to pick from this list — never guess.

**`exemption`** (federal). A row saved blank takes the draft model's default:
`Section 4(a)(2)` for a certificate and a PIU (the shared `DraftIssuableMixin` default), `Rule
701` for an option grant. So a certificate and a PIU send the `field_spec` `default_value` when
it has one ([piu-fields.md § Exemption](piu-fields.md#exemption)), and a certificate whose
`field_spec` requires one with no default takes the one its share class and holder's
relationship give ([certificate-fields.md § Exemption](certificate-fields.md#exemption)). On a PIU the field is
*unconditionally* required, unlike a certificate's.

- `Section 4(a)(2)`, `Section 4(a)(1-1/2)`, `Section 4(a)(7)`
- `Rule 144`, `Rule 701`
- `Reg D - 506(b)`, `Reg D - 506(c)`, `Reg D - 506`, `Reg D - 505`, `Reg D - 504`
- `Reg S`, `Reg A (Tier 1)`, `Reg A (Tier 2)`, `Reg CF`
- `Non-U.S.`, `Small Scale`, `Other`

**`so_type`** (case-sensitive — from carta-frontend-platform `drafts-v2/src/DraftsV2/constants/soType.ts`):

| Region | Values |
|---|---|
| US | `ISO`, `NSO`, `INTL` |
| UK | `EMI`, `CSOP`, `Unapproved` |
| AU | `Startup Concessions`, `Non-Concessional`, `ZEPO` |

Frontend enum key for *Startup Concessions* is `ESS`; canonical persisted string is `Startup Concessions`. Always emit `Startup Concessions` regardless of user phrasing. *ESOP* is ambiguous — ask which of `Startup Concessions` / `Non-Concessional` / `ZEPO`.

**`threshold_value_type`** (PIU): `Unit` · `Overall`.

> The **field manifest** declares this field as `FAIR_MARKET_VALUE` / `OTHER`
> (`eshares/issuables/field_manifest/field_metadata/certificate.py`). That is a different,
> CLI-facing surface. The drafts path this skill uses accepts **only** `Unit` and
> `Overall` — `DraftThresholdValueTypeFieldValidator` rejects anything else with *"X is
> not a valid threshold value type"*, and the Drafts UI renders exactly these two
> (`draft_certificate_view.py::_get_threshold_value_types`). Never reconcile the skill to
> the manifest.

**`rule_144_difference_reason`** (only when `rule_144_date` ≠ `issue_date`):

`has_determined_144_date` · `non_restricted_144` · `relevance_provision` · `affiliates` · `non_affiliates`

**`grant_reason`** (carta-web's own field schema — `GRANT_REASON_CHOICES` in `lib/issuance_fields.py` is authoritative):

New Hire · Merit · Promotion · Refresh · Corporate transaction · Relationship change · Retention · Advisor · Consultant · Board · Performance bonus · Boxcar grant

**Leave it unset unless the user or the file named a reason.** It is optional, so an unset
value costs nothing and is trivially editable later; a wrong one is a plausible-looking record
nobody re-reads. Do **not** infer it from surrounding language — a prompt that says *"grants for
our new hires"* is describing the batch, not asserting `New Hire` for each person in it, and a
run that read it that way stamped `New Hire` on employees who had been at the company for
years. The same applies to `Promotion` from a raise mentioned in passing, or `Retention` from
context about attrition.

## Grant expiration follows the plan

`grant_expiration_date` is a **silent default**, so getting it wrong is invisible until someone
tries to exercise. Compute it from the plan the grant sits on, not from a flat ten years.

The plan's own entry in `option_plans` carries all three inputs:

| Field | Meaning |
|---|---|
| `expiration_years` | the plan's term — usually 10, but read it, don't assume |
| `minus_one_day` | whether the term ends a day short |
| `expiration_date` | when the **plan** itself expires — the ceiling on an option grant under it |

```
term_end = issue_date + expiration_years, minus 1 day if minus_one_day
option grant:        grant_expiration_date = min(term_end, plan.expiration_date)
RSU, SAR, CBU row:   grant_expiration_date = term_end
```

A grant issued 08/31/2026 on a 10-year plan expires **08/30/2036** when `minus_one_day` is
true, and 08/31/2036 when it is false. `minus_one_day` defaults **true** server-side, so a flat
+10 years is wrong on more plans than it is right, and lands the date a day late.

**Cap at the plan (option grants).** Carta checks only that the grant date is on or before the
plan's `expiration_date`; it does not check the grant's expiration against it. The cap is this
skill's own rule for option grants, so that no option grant outlives the plan it sits on. A plan
issued against late in its life is the normal way to hit it: a 2035-expiring plan with a 10-year
term caps every grant written after its tenth-to-last year. When the cap applies, tag the review `(capped — plan expires
<date>)` instead of `(default — plan term)`, so the shortened term is visible rather than
looking like an arithmetic slip. If `expiration_date` is absent, use `term_end` unchanged.

`minus_one_day` is tri-state: `true` / `false` / **absent or `null`**, the last meaning the plan
states no preference. Treat that case as the server does — apply the minus-one-day convention —
and tag the review `(default — plan term)` either way, so the computed date is visible and
correctable. If an option grant's plan has no `expiration_years`, fall back to 10 years and say
so. An RSU, SAR or CBU row gets no cap and no 10-year fallback.

## so_type auto-fill rules

Apply before review. Tag each as `(autofill — <so_type> rule)`. Override only on explicit user input.
A US grant with no `so_type` in the files or the prompt is `ISO` for an Employee and `NSO`
otherwise, as [option-grant-fields.md § Grant type](option-grant-fields.md#grant-type) says.

| `so_type` | `currency` | `exemption` |
|---|---|---|
| `ISO`, `NSO`, `INTL` | `USD`; outside the US, [companion-surface.md § 5](companion-surface.md#5-build-the-draft-set) | (omit — server defaults to `Rule 701`) |
| `EMI`, `CSOP` | `GBP` | `Non-U.S.` |
| `Unapproved` | `GBP` | (pass through corp default) |
| `Startup Concessions`, `Non-Concessional`, `ZEPO` | `AUD` | `Small Scale` |

**Omit `exemption` on US grants — don't stamp `Section 4(a)(2)`.** Options granted under a
written compensatory plan are exempt under **Rule 701**, and the server already defaults to it:
carta-web's option-grant draft model sets `exemption`'s default to `Rule 701`, and the Drafts
UI's own picker lists it first for US issuers. Sending `Section 4(a)(2)` — the private-placement
exemption, correct for **certificates** — overrides that correct default with a wrong one on a
securities-law field. Omitting the key lets the server decide. A user who names an exemption
explicitly still wins; this rule is only about what the skill stamps unasked.

**ZEPO** — `exercise_price = "0"` (hard-set); `early_exercise = false` (server rejects ZEPO + early exercise).

**HMRC fields** — show `is_hmrc_notified` / `hmrc_notified` only when `so_type = EMI`. Cleared otherwise.

**ATO field** — show `ato_notified` only when `so_type ∈ {Startup Concessions, Non-Concessional, ZEPO}`.

**`employment_related`** — **collect up front when `so_type = Unapproved`**, never leave it to validation. `validate_drafts` hard-fails a blank one: *"Unapproved grants must be designated as employment related so they can be reported correctly in the HMRC Other ERS annual return. Select Yes or No."* Because the draft set already exists by then, the admin is stranded mid-flow — ask at collection instead.

Yes/No, and **`No` is a real answer** — only "unanswered" fails. Ask plainly: *was this grant acquired by reason of employment?* (HMRC's ITEPA 2003 Part 7 concept; the Other ERS annual return only covers grants flagged as employment related, so a blank silently drops the grant out of the return).

`EMI` and `CSOP` are **not** affected — they are reported on their own HMRC returns and the field stays optional there. Omit it for every `so_type` other than `Unapproved`.

Server-side the field is gated per-issuer (UK incorporation), so a non-UK issuer never sees the rule. Sending it is harmless for a non-UK issuer, so key the question off `so_type = Unapproved` rather than trying to detect the issuer's country.

## Recovering a fund-structure block

`fund_structure` is the one conditionally-required field the skill **must not ask about
up front**. It applies to a single customer, the gate is server-owned (paper corp + the
`BBO_DRAFT_ISSUANCE_HOLDING_ENTITY` flag), and a run that never touches it must behave
exactly as before. So: no form field, no chat question, no prompt. Accept it when the
caller supplies it — as a `save_drafts` parameter or the sheet's "Part of fund structure"
column — and otherwise wait for the server to ask.

`validate_drafts` asks by failing. When a holder resolves to the firm's fund structure and
the designation is not `true`, it returns a critical error keyed `fundStructure`:

> `"<name>" matches an entity in <firm>'s fund structure. Enable Fund Structure for this security to continue.`

or, when the stakeholder is already linked:

> `"<name>" is already linked to <firm>'s fund structure. Enable Fund Structure for this security to continue.`

Recover in place — the draft set already exists, so never restart the flow:

1. Surface the server's message **verbatim**, naming the row it came from. Do not
   paraphrase it or infer the designation on the admin's behalf; the message names a real
   entity match and the answer is theirs to confirm.
2. Ask only now, and only for the blocked rows, via `AskUserQuestion`.
3. Re-save those rows with `save_drafts`, carrying `draft_set_id` **and** each row's
   `draft_pk` so they update in place instead of duplicating.
4. Re-run `validate_drafts` and confirm it comes back clean before issuing.

A `false` answer does not clear this error — only `true` does. If the admin says the holder
is genuinely unrelated to the fund structure, the match itself is wrong: persist the
`false`, stop, and route them to Carta support rather than looping on validation.

## Date format quirks

Most date fields are `DateField`s and accept both `YYYY-MM-DD` and `MM/DD/YYYY`. Three fields are stored as `CharField(max_length=10)` on the draft model and accept **`MM/DD/YYYY` only** — an ISO `YYYY-MM-DD` string is rejected with `Date is invalid`:

- `rule_144_date` (certificate)
- `vesting_start_date` (all three flows)
- `grant_expiration_date` (option grant)

`hmrc_notified` (option grant) is a `DateTimeField` — it accepts both `YYYY-MM-DD` and `MM/DD/YYYY` and the server normalises the input.

Mixing formats across a payload is fine — each field is parsed independently. Date inputs in a rendered form return ISO; reformat the three CharFields to `MM/DD/YYYY` before the mutate.

## camelCase and snake_case

The MCP gateway auto-converts a known allow-list (`lawFirmPrice` → `law_firm_price`, `legendId` → `legend_id`, `soType` → `so_type`, `exercisePrice` → `exercise_price`, `vestingTemplate` → `vesting_template`, `vestingStartDate` → `vesting_start_date`, `accelerationTemplate` → `acceleration_template`, `grantExpirationDate` → `grant_expiration_date`, `customLabel` → `custom_label`, `earlyExercise` → `early_exercise`, `autoExerciseAtVest` → `auto_exercise_at_vest`, `isFlexibleIssueDate` → `is_flexible_issue_date`, `isHmrcNotified` → `is_hmrc_notified`, `hmrcNotified` → `hmrc_notified`, `atoNotified` → `ato_notified`, `needsBoardApproval` → `needs_board_approval`, `documentSetId` → `document_set_id`, `employeeId` → `employee_id`, `costCenter` → `cost_center`, `jobTitle` → `job_title`, `grantReason` → `grant_reason`, `issueDateRelationship` → `issue_date_relationship`, `stakeholderKind` → `stakeholder_kind`, `stakeholderId` → `stakeholder_id`, `boardApprovalDate` → `board_approval_date`, `issueDate` → `issue_date`, `prefixNumber` → `prefix_number`, `ruleOf144Date` → `rule_144_date`, `rule144Date` → `rule_144_date`, `rule144DifferenceReason` → `rule_144_difference_reason`, `stateOfResidency` → `state_of_residency`, `stateExemption` → `state_exemption`, `cashPaid` → `cash_paid`, `debtCanceled` → `debt_canceled`, `convertibleNote` → `convertible_note`, `dividendAccrualStartDate` → `dividend_accrual_start_date`, `employmentRelated` → `employment_related`, `fundStructure` → `fund_structure`, `optionPlan` → `option_plan`,
`vestingAccelerationName` → `vesting_acceleration_name`, `correspondingInterest` →
`corresponding_interest`).

**`documentSet` is an error key, not a payload key.** `validate_drafts` reports a
document-set problem under that name, but the payload field is `document_set_id` — sending
`documentSet` is silently dropped rather than rejected.

Unknown camelCase or snake_case typos fail with `UsageError: Unknown draft field <key>`. **Always emit snake_case.**

## Timeouts & retries

Each mutate has a different server-side ceiling (`validate_drafts` 90s, `save_drafts` up to
600s for large batches) — a timeout on any of them is a real
possibility for a big batch, not an edge case. **The wrong retry re-sends the call with the
wrong params and creates a duplicate draft set or double-issues** — the retry contract
below exists to prevent that. Never blindly repeat the exact call that just timed out; the
draft set may already have been created or updated server-side even though the response
never came back.

- **`validate_drafts` timeout** — retry with `draft_set_id` only, no `drafts` (the
  `draft_set_id`-only path — see [Validate without
  issuing](engine.md#validate-without-issuing)). The rows are already saved server-side
  from the preceding `save_drafts` call in this same phase, so re-sending them isn't
  necessary and the smaller payload is also less likely to time out again. Never fall back
  to re-sending the full `drafts` array on a `validate_drafts` retry — that's strictly more
  data for no benefit.
- **`save_drafts` timeout** — the response never arrived, but some or all rows may have
  saved anyway. On retry, thread `draft_pk` for every row this run has already assigned
  one to (from a prior successful save this session) — rows with a known
  `draft_pk` update in place instead of creating a duplicate row. Rows that never got a
  `draft_pk` (this is their first save) go in the retry with their full payload, unchanged.
  Never retry a timed-out `save_drafts` by omitting `draft_set_id` — that mints a **second**
  draft set with the same rows (SKILL.md hard rule 3), doubling the draft clutter on the corp.
- **`apply_plan` timeout** — the highest-stakes case: the issue may have started before the
  response was lost. **Never apply the same plan again.** Preview the issue again: an issue that
  started blocks the preview, and its check says so (issued, in progress, or waiting for its
  board consent) — report that. A clean preview means nothing started: ask the approval again
  with the new `summary`. Issuing the same batch twice creates duplicate live securities with
  no automatic undo.

## Gotchas

| Gotcha | Detail |
|---|---|
| Stakeholder match vs. create | Without `stakeholder_id`, carta-web matches on (`name`, `email`). Match → issues to existing; no match → creates new. Include `stakeholder_id` to bypass dup detection. |
| Vesting required for grants | Unlike certs, grants persist `vesting_template` server-side. "No vesting" accepted but atypical — warn. |
| Exercise periods come from plan | Display only. Custom → Drafts UI. |
| Document set is server-resolved | Send `document_set_id` only; server populates the 3 doc pks + attachments uuid. |
| FMV gate (grants) | If `corporation.require_fmv() AND draft.from_plan` and no current FMV: server returns *"Fair market value is required"* with a link. Skill cannot update FMV — surface verbatim, route to UI. |
| Custom-label clash | User-supplied `custom_label` colliding with `ES-{n}` or another grant's label is rejected. Ask for new label or clear, re-save with `draft_pk`. |
| Set name length | carta-web rejects `draft_set_name` > 30 chars with a 400. Trim if user volunteers a long label. |
| Dividend accrual start date is share-class-gated | The resolved share class's `dividend` field (`"Non-cash"` / `"Cash"` / `"No dividend"` / `null`, returned by `cap_table:get:certificate_share_classes`, wire `cap_table__get__certificate_share_classes`) controls whether a date the user gives may be sent — allowed for `"Non-cash"`, forbidden otherwise. Never prompt for it. Sending it on any other class raises a server validation error; surface verbatim and recover via `AskUserQuestion`. |
| Fund-structure block is server-detected, never predicted | Only carta-web knows whether a holder matches the firm's fund structure, so don't guess and don't pre-prompt. Let `validate_drafts` raise the critical `fundStructure` error, then recover in place — see [fund-structure recovery](#recovering-a-fund-structure-block). Only `true` clears it; a `false` persists but stays blocked. |
| PIU plan is per row and optional | `option_plan` decides which ceiling the server checks: set → the plan's pool (`DraftPIUEquityPlanAvailableQuantityValidator`); empty → the unit class's authorized total (`DraftPIUShareClassAvailableQuantityValidator`). A plan whose share class differs from the row's `prefix` is rejected with *"Equity plan share class must match the selected share class"*. `equity_plan_id` is **never** sent for a PIU — the plan is a row field. |
| A PIU plan the issuer doesn't own is silently blanked | `save_drafts` clears an `option_plan` belonging to another corporation instead of erroring (`SaveDraftTaskRunnerV2._validate_option_plan_ownership`). An empty plan on a reloaded draft after a save that set one means the plan wasn't theirs — say so; don't re-send it. |
| PIU document requirements are corp-property-gated | The grant agreement is required only when the issuer's properties demand it, and the equity incentive plan document only on a plan-issued row. Neither property is readable from any MCP command, so the server is authoritative — the [account-setup gate](engine.md#account-setup-gate-option-grant-and-piu) is deliberately soft here. |
| A PIU's `threshold_value` is a `CharField` on the draft, a `DecimalField(default=0)` on the issued security | An empty draft threshold becomes `0` at issue rather than erroring, so a missing threshold issues a unit that shares in **all** value. That is why it is an `always` field for the pre-save assertion (engine rule 4), not merely a validated one. |
| `law_firm_price = 0` is LLC-only | A `0` price per share validates only for LLC corporations; non-LLC corps are rejected at the validate/issue step with *"Value must be greater than 0"*. Don't pre-block `0` for LLC issuers (alongside ZEPO option grants). Treat the server as the source of truth — surface its message verbatim if a non-LLC `0` is rejected. |
