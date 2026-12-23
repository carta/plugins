# Spreadsheet column map

Header vocabulary recognized by `parse_upload.py` (`COLUMN_SYNONYMS` is authoritative). Matching normalizes headers (lowercase, non-alphanumerics collapsed to single spaces, trimmed).

## Shared columns

| Header (and synonyms) | Row field |
|---|---|
| Name · Shareholder · Stakeholder · Holder · Grantee · Recipient · Full Name · Legal Name · Employee Name · Stakeholder Name · Investor · Investor Name | `name` |
| Email · Email Address · Stakeholder Email · Work Email | `email` |
| Relationship · Relationship To Company · Issue Date Relationship | `relationship` |
| Holder Type · Stakeholder Type · Entity Type · Individual Or Non Individual | `stakeholder_kind` |
| Quantity · Shares · Number Of Shares · Share Quantity · Options · Number Of Options · Units · Amount | `quantity` (`Amount` against `INVESTED_CAPITAL` produces a note) |
| Notes · Note · Comment · Comments | `notes` |
| Board Approval Date · Board Approved · Board Approval · Board Consent Date | `board_approval_date` |
| Vesting Schedule · Vesting · Vesting Template | `vesting_template_id` *(resolved)* |
| Vesting Commencement Date · Vesting Start Date · Vesting Start · Vesting Commencement | `vesting_start_date` |
| Acceleration · Acceleration Terms · Acceleration Template | `acceleration_template` *(resolved)* |
| Part of fund structure · Fund Structure | `fund_structure` *(explicit "No" preserved)* |

## Option grant

| Header (and synonyms) | Row field |
|---|---|
| Grant Date · Issue Date · Date Issued · Date Of Grant | `issue_date` |
| Type · Award Type · Option Type · Grant Type | `option_type` |
| Exercise Price · Strike Price · Exercise Price Per Share | `exercise_price` |
| Document Set · Documents · Document Template | `document_set_id` *(resolved)* |
| Award ID · Label · Custom Label · Grant Label · Award Label · Grant Number | `custom_label` |
| Grant Reason · Reason | `grant_reason` |
| Early Exercise · Allow Early Exercise | `early_exercise` |
| Auto Exercise At Vest · Auto Exercise | `auto_exercise_at_vest` |
| HMRC Notified · HMRC Notification | `is_hmrc_notified` |
| HMRC Notified Date · HMRC Notification Date | `hmrc_notified` (also sets `is_hmrc_notified`) |
| ATO Notified · ATO Notification | `ato_notified` |
| Employment Related · Employment Related Securities · Employment-Related · ERS | `employment_related` *(explicit "No" preserved)* |
| Expiration Date · Grant Expiration Date · Expiry Date · Expiration · Grant Expiry | `grant_expiration_date` *(wins over plan default; never map `Exercise Expiration Date`)* |
| Equity Plan Name · Equity Plan · Plan · Plan Name · Option Plan · Equity Plan For RSAs | *set-level* → `equity_plan_id` (>1 plan → `batch_errors`) |

## Certificate

| Header (and synonyms) | Row field |
|---|---|
| Share Class · Class · Security Class · Share Class Name · Unit Class · Unit Class Name | `share_class_prefix` *(resolved by name or prefix)* |
| Price Per Share · Purchase Price · Price · Price Paid Per Share | `price_per_share` |
| Legend · Legend Code · Build Legend | `legend_id` *(resolved by code, name or label)* |
| Certificate ID · Certificate Number · Cert ID · Certificate No | `prefix_number` *(strips prefix with note)* |
| Rule 144 Date · 144 Date | `rule_144_date` *(if ≠ `issue_date`, sets `rule_144_mode: "other"` + note)* |
| Cash Paid · Total Cash Paid | `cash_paid` |
| Debt Canceled · Debt Cancelled | `debt_canceled` |

## Profits interest unit

| Header (and synonyms) | Row field |
|---|---|
| Unit Class · Unit Class Name (and `share_class_prefix` synonyms above) | `share_class_prefix` *(resolved)* |
| Equity Plan · Equity Plan Name · Plan · Plan Name | `option_plan` *(resolved **per row**; a blank cell is valid: no key and no note; an unmatched or expired plan name notes the row and leaves the field unset)* |
| Threshold Equity Value · Threshold Value · Threshold · Hurdle Value · Hurdle | `threshold_value` |
| Threshold Value Type · Threshold Type · Hurdle Value Type · Hurdle Type | `threshold_value_type` (`Unit` or `Overall` only; *"per unit"* is not a match and is noted) |
| Flexible Issue Date | `is_flexible_issue_date` |
| Document Set · Documents · Document Template | `document_set_id` *(resolved)* |

Note: Carta's PIU template help row is off by one from `Threshold equity value` onward; ignore its example text.

## Headers recognized with no payload field

- `Currency` — Phase 0.5 / `so_type` autofill supplies payload `currency`. For one option grant,
  conflicting currencies across sources leave the exercise price unset and block saving.
- `Principal` · `Principal Amount` (`convertible_note`), `Warrant Block` (`warrant`), `Base Price` · `SAR Base Price` (`sar`) — type signals only; read from `_import_records.json`. `Purchase Amount` and `Investment Amount` are not on this list: certificate and grant sheets carry them too, so they stay unmapped and reported.

## Value picklists

Exact normalized match only (no fuzzy matching); see [payload-reference.md § Picklists](../../references/payload-reference.md#picklists) and the type's fields file for full lists. Booleans: true = `yes/y/true/t/1/x/checked`; false = `no/n/false/f/0`/blank. `stakeholder_kind`: `INDIVIDUAL` (individual/person/natural person) or `ORGANIZATION` (non individual/entity/organization/company/corporation/trust/llc).

## Security types

Detection order:
1. **`Type` cells:** when every filled cell names one type (`OPTION_TYPES` → `option_grant`, or table below), that type wins.
2. **Headers and sheet name:** threshold column → `piu`; `Principal`/`Warrant Block`/`Base Price` → its type; whole-word sheet names (`RSUs`, `Warrants`, `SAFEs`, `Convertibles`, etc. — not bare `Warrant`/`SAFE`/`Convertible`); then grant vs certificate header count and sheet-name tiebreak.

| `Type` cell | `security_type` |
|---|---|
| RSU · Restricted Stock Unit | `rsu` |
| RSA · Restricted Stock Award | `rsa` |
| SAR · Stock Appreciation Right | `sar` |
| CBU · Cash Bonus Unit | `cbu` |
| Warrant | `warrant` |
| Convertible Note · SAFE | `convertible_note` |

Rows of another type are skipped and counted in `other_types` (`--security-type` reads them as their own set). Blank `Type` cells belong to the sheet's own type; unrecognized filled `Type` cells (e.g., Israeli `3(i)`) fall back to the header/sheet-name type (or skip if none).

## Dates

Parsed in order: `YYYY-MM-DD`, `MM/DD/YYYY`, `DD/MM/YYYY`, `MM-DD-YYYY`, `DD-MM-YYYY`, `YYYY/MM/DD`, `Mon D, YYYY`, `D Mon YYYY`, `Month D, YYYY` (Excel-native dates read directly). `MM/DD` wins over `DD/MM` when ambiguous.
