# Payload reference

Authoritative shape for the `drafts` payload on `save_drafts`: the keys below are what goes on the
wire. Unknown keys fail with `Unknown draft field` or are dropped silently.

Certificates, option grants and PIUs have their own fields, picklists and rules in their fields file's § Payload fields. The other six types use `field_spec` and [other-types.md](other-types.md).

Contents: [Common fields](#common-fields-all-flows) · [PBO quantity](#pbo-quantity) ·
[Never emit](#never-emit) · [Picklists](#picklists) · [Date format quirks](#date-format-quirks) ·
[camelCase and snake_case](#camelcase-and-snake_case) · [Gotchas](#gotchas)

## Common fields (all flows)

| Field | Required | Type / format | Notes |
|---|---|---|---|
| `name` | always | string ≤ 256 | Full legal name |
| `email` | always | valid email | |
| `stakeholder_kind` | always | enum (uppercase) | `INDIVIDUAL` or `ORGANIZATION` — **case matters**. Never `NON-INDIVIDUAL`: the save drops it without an error and stores `INDIVIDUAL` |
| `issue_date_relationship` | always | enum | See [Picklists](#picklists) |
| `issue_date` | always, except a pending-board option grant | `YYYY-MM-DD` or `MM/DD/YYYY` | |
| `board_approval_date` | certs: always. Grants: when `needs_board_approval = false`. **PIU: optional** | `YYYY-MM-DD` or `MM/DD/YYYY` | Usually ≤ `issue_date`. |
| `currency` | always | ISO 4217 | `USD` for US; per-`so_type` autofills for grants; outside the US, [companion-surface.md § 5](companion-surface.md#5-build-the-draft-set) |
| `state_of_residency` | optional | 2-letter US state OR 3-letter ISO country | Server doesn't enforce. **Not collected by carta-issuance** |
| `notes` | optional | string | |
| `draft_pk` | retry | int | Pk of existing draft row — updates in place |
| `stakeholder_id` | optional | int | Bypasses duplicate detection |
| `delete` | optional | bool | With `draft_pk`, removes row on next save |
| `fund_structure` | optional — paper corps only | bool (Yes/No), tri-state | "Part of fund structure". `null` / `false` / `true` are distinct; send `false` as `false`, never omit it. See [fund-structure recovery](#recovering-a-fund-structure-block) |

## PBO quantity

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

## Never emit

Server-resolved, UI-only, or vestigial. Sending these raises `Unknown draft field` or is dropped.

- **Certificates**: `legend` (server fills from `legend_id`), `vesting_acceleration_name`, `vesting_acceleration`, `custom_vesting`, `vesting_type`, `early_exercise`, `milestone_terms`, `publish_board_consent`.
- **PIUs**: `legend`, `custom_vesting`, `vesting_type`, `vesting_acceleration`,
  `vesting_acceleration_name`, `early_exercise`, `document_set`, `purchase_agreement_doc`,
  `equity_incentive_plan_doc`, `attachments_uuid`, `law_firm_price`, and the two
  `DraftCertificate`-only fields above.

## Picklists

**`stakeholder_kind`** (uppercase): `INDIVIDUAL` · `ORGANIZATION`.

**`issue_date_relationship`** (exact strings):

| | |
|---|---|
| `Advisor`, `Ex-Advisor` | `Board member`, `Ex-Board member` |
| `Consultant`, `Ex-Consultant` | `Employee`, `Ex-Employee` |
| `Executive` | `Founder` |
| `International Employee`, `Ex-International Employee` | `Investor` |
| `Officer` | `Other` |

If user gives an unfamiliar value, ask them to pick from this list — never guess.

**`exemption`** (federal). A row saved blank takes `Section 4(a)(2)` on a certificate or a PIU,
and `Rule 701` on an option grant. What to send: for a certificate, an option grant or a PIU, the `exemption` row in its fields file's § Payload fields; for the other six types, `field_spec`.

- `Section 4(a)(2)`, `Section 4(a)(1-1/2)`, `Section 4(a)(7)`
- `Rule 144`, `Rule 701`
- `Reg D - 506(b)`, `Reg D - 506(c)`, `Reg D - 506`, `Reg D - 505`, `Reg D - 504`
- `Reg S`, `Reg A (Tier 1)`, `Reg A (Tier 2)`, `Reg CF`
- `Non-U.S.`, `Small Scale`, `Other`

## Grant expiration follows the plan

Compute `grant_expiration_date` from the plan's `option_plans` entry (`expiration_years`, `minus_one_day`, `expiration_date`), not a flat 10 years:

```
term_end = issue_date + expiration_years, minus 1 day if minus_one_day
option grant:        grant_expiration_date = min(term_end, plan.expiration_date)
RSU, SAR, CBU row:   grant_expiration_date = term_end
```

- `minus_one_day` defaults **true** when absent or `null`.
- **Option grants only:** if `expiration_years` is absent, fall back to 10 years, with its *I assumed* line ([companion-surface.md](companion-surface.md#i-assumed-lines)). RSU, SAR and CBU rows get no 10-year fallback.
- A row waiting for the board (`needs_board_approval` true) gets no computed `grant_expiration_date` and no `vesting_start_date` taken from `issue_date`, also an RSU row that keeps its `issue_date` ([other-types.md](other-types.md)). A date a file or the prompt gives is saved.

## Recovering a fund-structure block

Never prompt for `fund_structure` up front; accept it if supplied (parameter or sheet column), otherwise wait for `validate_drafts` to return a `fundStructure` error (matching or linked to the firm's fund structure). Recover in place without restarting:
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

