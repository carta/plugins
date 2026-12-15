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

**`threshold_value_type`** (PIU): `Unit` · `Overall`
Ignore `FAIR_MARKET_VALUE` and `OTHER` from the CLI field manifest — `DraftThresholdValueTypeFieldValidator` rejects them.

**`rule_144_difference_reason`** (only when `rule_144_date` ≠ `issue_date`):

`has_determined_144_date` · `non_restricted_144` · `relevance_provision` · `affiliates` · `non_affiliates`

**`grant_reason`** (schema-enforced, authoritative in `lib/issuance_fields.py`):

New Hire · Merit · Promotion · Refresh · Corporate transaction · Relationship change · Retention · Advisor · Consultant · Board · Performance bonus · Boxcar grant

**Leave `grant_reason` unset unless the user or file explicitly named one.** Never infer it from surrounding phrasing (e.g., *"grants for our new hires"*).

## Grant expiration follows the plan

Compute `grant_expiration_date` from the plan's `option_plans` entry (`expiration_years`, `minus_one_day`, `expiration_date`), not a flat 10 years:

```
term_end = issue_date + expiration_years, minus 1 day if minus_one_day
option grant:        grant_expiration_date = min(term_end, plan.expiration_date)
RSU, SAR, CBU row:   grant_expiration_date = term_end
```

- `minus_one_day` defaults **true** when absent or `null`. Tag the review `(default — plan term)` either way, so the computed date is visible and correctable.
- **Option grants only:** cap at `plan.expiration_date` when present, tagging `(capped — plan expires <date>)` instead; if `expiration_years` is absent, fall back to 10 years and say so. RSU, SAR, and CBU rows get no cap and no 10-year fallback.

## so_type auto-fill rules

Apply before review; tag `(autofill — <so_type> rule)`. Explicit user input overrides. US default when unset: `ISO` for `Employee`, `NSO` otherwise ([option-grant-fields.md § Grant type](option-grant-fields.md#grant-type)).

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

**`employment_related`** — **collect up front when `so_type = Unapproved`**, never leave it to validation (Yes/No — *"was this grant acquired by reason of employment?"*; `No` is valid, blank fails `validate_drafts`). Omit for all other `so_type`s (including `EMI` and `CSOP`).

## Recovering a fund-structure block

Never prompt for `fund_structure` up front; accept it if supplied, otherwise wait for `validate_drafts` to return a `fundStructure` error (matching or linked to the firm's fund structure). Recover in place without restarting:
1. Surface the server's message **verbatim**, naming the row.
2. Ask only for the blocked rows via `AskUserQuestion`.
3. Re-save with `save_drafts` carrying `draft_set_id` and each row's `draft_pk`.
4. Re-run `validate_drafts` and confirm it comes back clean before issuing.

Only `true` clears the error. If the admin says the holder is unrelated, persist `false`, stop, and route to Carta support.

## Date format quirks

Most date fields (`DateField`, plus `hmrc_notified` `DateTimeField`) accept `YYYY-MM-DD` or `MM/DD/YYYY`. Three `CharField(10)` fields accept **`MM/DD/YYYY` only** (ISO fails with `Date is invalid`):
- `rule_144_date` (certificate)
- `vesting_start_date` (all flows)
- `grant_expiration_date` (option grant)

## camelCase and snake_case

**Always emit snake_case.** The gateway auto-converts standard camelCase draft keys, and unknown typos fail with `UsageError: Unknown draft field <key>`. Note: `documentSet` is a `validate_drafts` error key only — always send `document_set_id` (`documentSet` is silently dropped).

## Timeouts & retries

Mutates can time out on large batches (`validate_drafts` 90s, `save_drafts` 600s) after succeeding server-side. Never blindly repeat a timed-out call:

- **`validate_drafts` timeout:** retry with `draft_set_id` only, no `drafts` ([Validate without issuing](engine.md#validate-without-issuing)).
- **`save_drafts` timeout:** retry with the same `draft_set_id` (never omit it — hard rule 3) and each known `draft_pk` so existing rows update in place; rows without a `draft_pk` send their full payload.
- **`apply_plan` timeout:** **never apply the same plan again.** Preview the issue again: if it started, the preview blocks and reports its status; if clean, re-confirm with the new `summary`.

## Gotchas

| Gotcha | Detail |
|---|---|
| Stakeholder match vs. create | Without `stakeholder_id`, carta-web matches on (`name`, `email`) or creates new; pass `stakeholder_id` to bypass duplicate detection. |
| Custom-label clash | Colliding `custom_label` is rejected; ask for a new label or clear it and re-save with `draft_pk`. |
| Set name length | `draft_set_name` > 30 chars fails with 400; trim if volunteered longer. |
| Unowned PIU `option_plan` | `save_drafts` silently blanks an `option_plan` owned by another corp; if blank on reload, say so instead of re-sending. |
| Empty PIU `threshold_value` | Stored as `CharField` on draft but `DecimalField(default=0)` on issue, so an empty draft silently becomes `0`; keep it `always` in the pre-save assertion. |
| Dividend accrual start date | Send it only when the user gives one and the share (or unit) class's `dividend` is `"Non-cash"`; never prompt for it. Any other class rejects it — surface verbatim, recover via `AskUserQuestion`. |
| `law_firm_price = 0` | LLC corporations only; non-LLC corps reject `0` with *"Value must be greater than 0"*. |

