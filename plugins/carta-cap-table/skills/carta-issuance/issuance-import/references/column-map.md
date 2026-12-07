# Spreadsheet column map

The header vocabulary `parse_upload.py` recognizes, and the value picklists it
normalizes against. `COLUMN_SYNONYMS` in the script is what actually runs — this
file is the human-readable copy, and the two must be kept in step. Written as
shared data so other skills can point at it rather than fork a second table
that drifts.

Matching is on a **normalized** key: lowercased, every run of non-alphanumerics
folded to a single space, trimmed. So `Vesting Commencement Date`,
`vesting_commencement_date` and `VESTING  COMMENCEMENT  DATE` are one header.

## Where the vocabulary comes from

Two real surfaces, because these are the two things a Carta admin already has:

1. **carta-web's importer template** — `static_files/lib/eshares/example_importer_template_v2_14{,_uk,_au}.xlsx`,
   sheets **Common Certificates**, **Preferred Certificates**, **Equity Plan
   Awards**. Row 1 is instruction prose, row 2 is the header.
2. **The drafts-v2 in-app grid import** — carta-frontend-platform
   `apps/securities-management/drafts-v2/src/DraftsV2/pages/ModalImportDraftSetScreenReader/`.

Synonyms beyond those two are the obvious hand-rolled variants (`Grantee`,
`Number Of Options`, `Strike Price`) an admin's own sheet tends to use.

## Shared columns

| Header (and synonyms) | Row field |
|---|---|
| Name · Shareholder · Stakeholder · Holder · Grantee · Recipient · Full Name · Legal Name · Employee Name · Stakeholder Name · Investor · Investor Name | `name` |
| Email · Email Address · Stakeholder Email · Work Email | `email` |
| Relationship · Relationship To Company · Issue Date Relationship | `relationship` |
| Holder Type · Stakeholder Type · Entity Type · Individual Or Non Individual | `stakeholder_kind` |
| Quantity · Shares · Number Of Shares · Share Quantity · Options · Number Of Options · Units · Amount | `quantity` — an `Amount` header against a class resolved to `INVESTED_CAPITAL` produces an import note instead of a silent mapping; that class computes ownership from invested capital, not a unit count |
| Notes · Note · Comment · Comments | `notes` |
| Board Approval Date · Board Approved · Board Approval · Board Consent Date | `board_approval_date` |
| Vesting Schedule · Vesting · Vesting Template | `vesting_template_id` *(resolved)* |
| Vesting Commencement Date · Vesting Start Date · Vesting Start · Vesting Commencement | `vesting_start_date` |
| Acceleration · Acceleration Terms · Acceleration Template | `acceleration_template` *(resolved)* |
| Part of fund structure · Fund Structure | `fund_structure` — only on a paper corp's sheet. An explicit "No" carries through, like `employment_related`; `validate_drafts` blocks a row whose holder resolves to the firm's fund structure until this is Yes |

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
| Employment Related · Employment Related Securities · Employment-Related · ERS | `employment_related` — an explicit "No" carries through, unlike the yes/no flags above (a blank is what `validate_drafts` rejects on Unapproved grants) |
| Expiration Date · Grant Expiration Date · Expiry Date · Expiration · Grant Expiry | `grant_expiration_date` |
| Equity Plan Name · Equity Plan · Plan · Plan Name · Option Plan · Equity Plan For RSAs | *set-level* → `equity_plan_id` |

**`Expiration Date` is not `Exercise Expiration Date`.** The importer template carries both.
The first is when the grant itself expires (`grant_expiration_date`); the second is the
post-termination exercise window, which this skill never sends — the plan supplies it. Only the
first is mapped; the second stays unmapped and therefore reported. Don't "helpfully" add it as a
synonym.

**Precedence:** a value in the file wins over the plan's computed default ([payload-reference.md
§ Grant expiration](../../references/payload-reference.md#grant-expiration-follows-the-plan)).
If the column is absent or blank the default applies exactly as
before. This matters because on a standard ten-year term the two agree and nobody notices,
while on a shortened term the default silently disagrees and still reads as plausible — the same
failure shape as an unmatched vesting schedule.

`Equity Plan Name` is deliberately **not** a row field: the plan lives on the
draft *set*, passed on the first mutate only (carta-issuance *Option-plan
reconciliation*). More than one distinct plan in a sheet is a `batch_errors`
entry, not a per-row value.

## Certificate

| Header (and synonyms) | Row field |
|---|---|
| Share Class · Class · Security Class · Share Class Name · **Unit Class** · Unit Class Name | `share_class_prefix` *(resolved — matches name **or** prefix)* |
| Price Per Share · Purchase Price · Price · Price Paid Per Share | `price_per_share` |
| Legend · Legend Code · Build Legend | `legend_id` *(resolved — matches code, name or label)* |
| Certificate ID · Certificate Number · Cert ID · Certificate No | `prefix_number` |
| Rule 144 Date · 144 Date | `rule_144_date` |
| Cash Paid · Total Cash Paid | `cash_paid` |
| Debt Canceled · Debt Cancelled | `debt_canceled` |

`Certificate ID` in the template is a prefix plus a number (`CS-1`), but only
the number is a payload field — the prefix comes from the resolved share class.
The script keeps the numeric part and records the original in `import_notes`, so
the surface that collects the terms shows what the sheet actually said instead of silently
reshaping it.

A `Rule 144 Date` that differs from the issue date also sets
`rule_144_mode: "other"` and notes that a reason is still needed — no template
column carries `rule_144_difference_reason`, so the admin picks it on the surface that
collects the terms.

## Profits interest unit

Anchored on carta-web's own PIU template —
`static_files/lib/eshares/draft_importer/v3/import_pius_spreadsheet.xlsx`, sheet
**Samle PIUs draft set.csv** (the typo is in the shipped file, so match on
`piu`, not the full sheet name). Row 1 is instruction prose, row 2 the header.

| Header (and synonyms) | Row field |
|---|---|
| Unit Class · Unit Class Name (and every `share_class_prefix` synonym above) | `share_class_prefix` *(resolved — matches name **or** prefix)* |
| Equity Plan · Equity Plan Name · Plan · Plan Name | `option_plan` *(resolved **per row** — see below)* |
| Threshold Equity Value · Threshold Value · Threshold · Hurdle Value · Hurdle | `threshold_value` |
| Threshold Value Type · Threshold Type · Hurdle Value Type · Hurdle Type | `threshold_value_type` |
| Flexible Issue Date | `is_flexible_issue_date` |
| Document Set · Documents · Document Template | `document_set_id` *(resolved)* |

The template's own header is **"Threshold equity value"**, not "Threshold value".

> **The template's help row is off by one from that column onward.** The cell
> under *Threshold equity value* reads *"Example: Unit or Overall"* and the one
> under *Threshold value type* repeats the federal-exemption text. That is an
> upstream carta-web bug — do not read the picklist out of the spreadsheet.

**The equity plan resolves per row, not batch-level.** Unlike an option grant —
whose draft set is locked to one plan, so two plan names in one sheet is a batch
error — a PIU's plan is a row field and may legitimately differ row to row, or
be blank. A blank cell yields no `option_plan` key **and no note**: empty is a
real answer that issues the units off the unit class's own authorized total. An
unmatched or expired plan name notes the row and leaves the field unset.

There is **no** Security# and **no** cash-paid column in the PIU template, and
the sheet's `Federal exemption`, `State exemption`, `Employee ID`, `Job title`,
`Annual salary` and `State of residency` columns are deliberately unmapped — they
are reported as columns this flow does not set.

## Headers recognized but carrying no field

`Currency` — informational. Real payload `currency` comes from the per-`so_type`
autofill, not the sheet (carta-issuance Phase 0.5).

`Principal` · `Principal Amount` (a convertible note), `Warrant Block` (a warrant) and
`Base Price` · `SAR Base Price` (a SAR) — they only decide the sheet's type
([§ Security types](#security-types)). The run reads their cells from `_import_records.json`.
`Purchase Amount` and `Investment Amount` are not on this list: certificate and grant sheets
carry them too, so they stay unmapped and reported.

## Value picklists

Matched exactly against Carta's own choices, case- and
punctuation-insensitively. **No fuzzy matching** — an unmatched value leaves the
field blank with an `import_notes` entry.

**`relationship`** — the full `issue_date_relationship` list, identical to the
importer template's own: Advisor · Ex-Advisor · Board member · Ex-Board member ·
Consultant · Ex-Consultant · Employee · Ex-Employee · Executive · Founder ·
International Employee · Ex-International Employee · Investor · Officer · Other

**`threshold_value_type`** (PIU) — `Unit` · `Overall`, and nothing else.
`DraftThresholdValueTypeFieldValidator` rejects any other value. *"per unit"* is
**not** a match and is noted rather than guessed at — the field manifest's
`FAIR_MARKET_VALUE` / `OTHER` belong to a different carta-web surface.

**`stakeholder_kind`** — `INDIVIDUAL` from *individual, person, natural person*;
`ORGANIZATION` from *non individual, entity, organization, organisation,
company, corporation, trust, llc*. It matches `lib/issuance_fields.py`'s
`STAKEHOLDER_KIND_CHOICES`. Never `NON-INDIVIDUAL`: that is the bulk stakeholder
import's label, and the draft save drops it and stores `INDIVIDUAL`.

**`option_type`** — ISO · NSO · INTL · EMI · CSOP · Unapproved ·
Startup Concessions · Non-Concessional · ZEPO

**`grant_reason`** — New Hire · Merit · Promotion · Refresh ·
Corporate transaction · Relationship change · Retention · Advisor · Consultant ·
Board · Performance bonus · Boxcar grant

**Booleans** — true from *yes, y, true, t, 1, x, checked*; false from
*no, n, false, f, 0*, blank. Anything else is a note, not a guess.

## Security types

The parser decides a sheet's type in this order:

1. **The `Type` cells.** When every filled `Type` cell names one type, that is the sheet's type:
   an option type (`OPTION_TYPES`) for an option grant, or one of the names below.
2. **The headers and the sheet name**, as the sections above say. A threshold column decides a
   PIU, then a principal, warrant block or base price column decides its type (above), then
   the grant and certificate headers. A sheet name decides RSUs,
   RSAs, SARs, CBUs, warrants and convertible notes on whole words only (`RSUs`, `Restricted
   Stock Units`, `Warrants`, `SAFEs`, `Convertible Notes`, `Convertibles`, …), so `Anniversary`
   is not an RSA sheet. Bare `Warrant`, `SAFE` and `Convertible` decide nothing: they also name
   certificate and grant sheets (`Warrant Exercise Certificates`, `Safe Harbor Option Grants`,
   `Convertible Preferred Certificates`).

| `Type` cell | `security_type` |
|---|---|
| RSU · Restricted Stock Unit | `rsu` |
| RSA · Restricted Stock Award | `rsa` |
| SAR · Stock Appreciation Right | `sar` |
| CBU · Cash Bonus Unit | `cbu` |
| Warrant | `warrant` |
| Convertible Note · SAFE | `convertible_note` |

A row whose `Type` names another type than the sheet's is **skipped** with the parser's
`reason` and counted in the report's `other_types`; `--security-type` reads those rows as their
own set. A row is never coerced into another type. An RSU, RSA, SAR, CBU, warrant or
convertible note sheet goes out as its cells per row (`_import_records.json`), not through the
tables above.

A row with a **blank** `Type` cell is of the sheet's own type. A `--security-type` run of another
type skips it, so each row is read by one run only.

A **filled** `Type` cell that names none of the types above and no `OPTION_TYPES` value is of
the type the sheet's headers and name decide (step 2). When they decide no type, every run
skips the row and reports it in `skipped_rows`. A certificate sheet whose `Type` column
holds share classes (`Common`, `Preferred`) stays a certificate sheet. The importer template's
`Type` column also lists Israeli types (`3(i)`, `102 Capital Gains Track`,
`102 Ordinary Income Track`, `Non-Trustee`). Those aren't in `OPTION_TYPES`, so on a sheet whose
headers decide option grants the row imports as an option grant with an unmatched
`option_type` note, and the admin picks a type the skill can issue. If Carta adds them to the
issuance flow, add them to `OPTION_TYPES`.

## Dates

Parsed in this order: `YYYY-MM-DD`, `MM/DD/YYYY`, `DD/MM/YYYY`, `MM-DD-YYYY`,
`DD-MM-YYYY`, `YYYY/MM/DD`, `Mon D, YYYY`, `D Mon YYYY`, `Month D, YYYY`.
Excel-native date cells are read as dates directly, which is the common case and
sidesteps the ambiguity entirely.

**`MM/DD` wins over `DD/MM` when both parse** — the template's own examples are
US-format, and a silent flip between them is the kind of error that reaches the
cap table looking plausible. `03/04/2026` reads as March 4. A non-US admin whose
sheet means April 3 sees the date on the surface that collects the terms before anything is
saved, which is
the intended catch — but if UK/AU imports turn out to trip on this regularly,
the fix is an explicit `--date-order` flag, not a heuristic.
