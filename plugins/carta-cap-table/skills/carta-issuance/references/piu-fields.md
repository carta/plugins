# PIU-only fields

For `security_type` `piu` only. Vesting and acceleration: [engine.md § Shared resolution
helpers](engine.md#shared-resolution-helpers).

A PIU is a **profits interest**: the holder shares only in value **above a threshold**.
That threshold is the security's economic term, so a PIU has **no price of any kind** — no
exercise price, no price per share. It also has no legend and no Rule 144 date.

---

## Per-type values

| | `piu` |
|---|---|
| Account gate | PIU rows of same gate; `prefix` = unit class; set `option_plan` only if named; never send `equity_plan_id` |
| `company_setup` picks | unit class, plan, vesting template, acceleration, document set |
| Summary adds | threshold, plan/unit-class room, corresponding interest ([§ What to say](#what-to-say-about-a-corresponding-interest)) |
| `set_label` | `PIUs #<draft_set_id>` |
| `cap_table:list:securities` `type` | `piu` |
| Library `document_type` | `PIU Award Agreement`, `Board Consent`, `Equity Plan` |
| Never recommend | unit class, plan, threshold value |

---

## Account-setup gate (PIU)

Hard stop, before saving anything (no unit class: see [Missing setup](mutate-recovery.md#missing-setup-the-page-that-adds-it)):

> *"Your corporation doesn't have any unit classes set up yet. Create one in the Carta app, then come back."*

Soft one-liner:
> *"This company has no profits-interest document templates. Carta will reject the issuance if your company requires a grant agreement — set one up in the Carta app if it does."*

---

## PIU: check issuer eligibility

Read `draft_set_init.isLLC` (nothing server-side rejects a PIU on a C-corp):
- `true` → continue.
- `false` → warn once via `AskUserQuestion` before the first save: *"\<Company\> isn't set up as an
  LLC or partnership on Carta, and profits interests are normally issued by one. Continue anyway, or
  switch to certificates?"*
- absent/`null` → treat as unknown; continue without warning.

---

## Payload fields

| Field | Required | Type / format | Notes |
|---|---|---|---|
| `prefix` | always | string (1–10 chars) | The **unit class** prefix. **NOT `share_class` / `share_class_id`** |
| `quantity` | always, except on an `INVESTED_CAPITAL` class | positive number | Read the class's `quantity_semantics` — see [PBO quantity](payload-reference.md#pbo-quantity) |
| `threshold_value` | always | decimal ≥ 0, ≤ 12 dp | The value the unit shares above. The user gives it; the last PIU's is only a hint ([§ Threshold value and type](#threshold-value-and-type)) — a `0` is valid and must survive |
| `threshold_value_type` | always | enum | `Unit` or `Overall` only — see [Picklists](#picklists-piu) |
| `exemption` | always | enum | Unconditionally required, unlike a certificate's. The `field_spec` `default_value`: `Rule 701`, or `Non-U.S.` outside the US ([§ Exemption](#exemption)) |
| `option_plan` | **optional** | plan pk **as a string** | Empty issues off the unit class's own authorized total; set issues off the plan's pool. The plan's share class must match `prefix`. See [§ Equity-plan reconciliation](#equity-plan-reconciliation--per-row-optional-prefix-matched) |
| `document_set_id` | conditional | int | Server fills `purchase_agreement_doc` + `equity_incentive_plan_doc` from it. Required only when the issuer's properties demand the documents |
| `vesting_template` | `default_vesting_template`, else opt-in | int | Posture: [engine.md § Vesting resolution](engine.md#vesting-resolution) |
| `vesting_start_date` | if `vesting_template` set | `MM/DD/YYYY` only (CharField) | |
| `acceleration_template` | optional | int | |
| `corresponding_interest` | optional | bool | Matching interest in parent LLC. Carta fills from unit class on save; send only for user's answer (`true` yes/request, `false` no) ([§ An explicit request](#an-explicit-request-is-never-silently-dropped)) |
| `prefix_number` | optional | int or `<letters>-<digits>` | Server auto-numbers if omitted. Digits only after coercion |
| `cash_paid` | optional | decimal ≥ 0 | "Consideration price" — UK growth shares only |
| `is_flexible_issue_date` | optional | bool | Only ever stamped `true` server-side, never `false` |
| `employment_related` | optional | bool | **Not collected by carta-issuance** |
| `dividend_accrual_start_date` | optional — unit class has non-cash dividends | `YYYY-MM-DD` or `MM/DD/YYYY` | As on a certificate |

**Not on a PIU at all.** No `exercise_price`, `so_type`, `grant_expiration_date`,
`law_firm_price`/price-per-share, `legend_id`/`legend`, `rule_144_date`,
`rule_144_difference_reason`.

### Picklists (PIU)

**`threshold_value_type`** (PIU): `Unit` · `Overall`
Never `FAIR_MARKET_VALUE` or `OTHER` (the field manifest's words): the drafts path rejects them.

| Gotcha | Detail |
|---|---|
| Empty PIU `threshold_value` | An empty draft silently issues as `0`; keep it `always` in the pre-save assertion. |

---

## PIU row

Fill literally, under [engine.md § Row templates](engine.md#row-templates)'s rule: every slot
holds a value before review, and a `None` or empty is a skill bug.

```python
{
    "name": <stakeholder.name>, # always
    "email": <stakeholder.email>, # always
    "stakeholder_id": <stakeholder.id>, # always for an existing holder; omit for a new person
    "stakeholder_kind": <stakeholder.kind | "INDIVIDUAL">, # always
    "issue_date_relationship": <stakeholder.event_relationship>, # always
    "prefix": <unit_class.prefix>, # always — NOT share_class
    "quantity": <user>, # a percentage on a PERCENT class; omitted on INVESTED_CAPITAL (payload-reference.md § PBO quantity)
    "currency": <"USD", or outside the US companion-surface.md § 5>, # always
    "threshold_value": <user>, # always — never the last PIU's; see § Threshold value and type
    "threshold_value_type": "Unit" | "Overall", # always — user, else the last PIU's
    "issue_date": <file/user, else board_approval_date, else knowns_seed.today_iso, YYYY-MM-DD>, # always
    "exemption": <field_spec default_value>, # always — Rule 701, or Non-U.S. outside the US; see § Exemption
    "option_plan": <plan.id as str or OMIT>, # optional — omit = off the unit class
    "board_approval_date": <user, YYYY-MM-DD, or omit>, # optional — no pending state
    "document_set_id": <doc_set.id or omit>, # see Document set below
    "vesting_template": <template.id or omit>, # default_vesting_template, else opt-in
    "vesting_start_date": <MM/DD/YYYY>, # only with a non-milestone template (CharField); see § Vesting
    "acceleration_template": <template.id or omit>, # optional — only once vesting is set
    "corresponding_interest": <true, false or omit>, # only the user's own answer
    "prefix_number": <digits or omit>, # optional — server auto-numbers
    "cash_paid": <user or omit>, # optional — UK growth shares only
    "dividend_accrual_start_date": <user, else omit>, # optional; only when the unit class has non-cash dividends
    "is_flexible_issue_date": <bool or omit>, # optional
    "notes": <user or omit>, # optional
    "draft_pk": <previous_save.draft_pk or omit>, # retry only
}
```

**`equity_plan_id` is never sent for a PIU**: the plan is the *row* field `option_plan`.

### Review-only fields (PIU) — never sent to the mutate

Stamp these onto every resolved row for the review surfaces to render:

| Key | Value |
|---|---|
| `unit_class_label` | the resolved unit class's `name` |
| `equity_plan_label` | the resolved plan's `name`, or unset when the row has no plan |
| `document_set_label` | the resolved document set's `name` |
| `threshold_noun` | the issuer's own word — `issuance_init`'s `draft_set_init.thresholdNoun` |

---

## Resolution helpers (PIU)

### Unit-class reconciliation

**Read the `certificate_share_classes` section of `issuance_init` as the unit classes** (its
fallback is `cap_table:get:certificate_share_classes`). Match and default as
[certificate-fields.md § Share-class
reconciliation](certificate-fields.md#share-class-reconciliation-certificate) does, and capture
the **`prefix`** — with two differences:

- **Label it "Unit class" everywhere the user sees it**, never "Share class".
- **Read `dividend` as for a certificate.** A date the user gives goes on the row only on a
  `"Non-cash"` unit class; never ask for one ([certificate-fields.md § Dividend accrual start
  date resolution](certificate-fields.md#dividend-accrual-start-date-resolution)).

With two or more classes, ask for `a unit class`, recommend none and never pre-select. An
explicitly named class is still honoured, row-level or via the prefix the prompt named, except
where a percentage meets a class or plan class that is not `PERCENT`
([payload-reference.md § PBO quantity](payload-reference.md#pbo-quantity)); carry one in **only
when the prompt actually named one.** A defaulted class still leaves the plan empty.

### Equity-plan reconciliation — per row, optional, prefix-matched

1. **Empty is a real answer.** A PIU with no plan draws on the **unit class's own authorized
   total**; one from a plan draws on the **plan's pool**.
2. **Never default a plan**, also with exactly one plan: the default is **no plan**, and the
   surface offers the list.
3. **The plan's unit class must match the row's.** A chosen plan sets the unit class to its
   `common_share_class_prefix` and locks it; a chosen class with no plan narrows the picker to that class's
   plans. A plan row with no prefix falls back to a `common_share_class_name` only one class
   carries; with neither, do not pre-validate and quote the server's message on rejection.

`option_plan` carries the plan's **primary key as a string**, not its name. Skip expired plans (`is_expired: true`) and never
recompute `available_quantity`.

**A plan that vanishes from a reloaded draft was not the issuer's**: `save_drafts` silently
blanks an `option_plan` another corporation owns. Say so; do not send it again.

### Threshold value and type

**The user gives the value. The last PIU's value is only a hint.** The threshold is a term of the
grant: it must be at least the company's value on the issue date, or the grant can be taxable.
The last PIU's threshold was set on another day, so it is often stale.

- A value and type the user or the files give always win. When they give only one of the two,
  ask for the other; never fill it from the last PIU.
- When they give neither, read `issuance_init`'s `draft_set_init.lastThresholds`: one row per
  unit class, the newest issued PIU that has a threshold, newest first. Take the row whose
  `shareClassPrefix` is the row's unit class, else the first row.
  - Its `thresholdValueType` fills the type in the first save, a `company_setup` source named for that PIU; never a card item.
  - The value is a `needs_input` cell, asked in the unit of that type, so the number the user
    gives matches the type saved beside it. Its question gives the last value only as a hint:
    - `Overall`: *"Your last PIU used a <noun> of <currency> <value> for the whole company on
      <issueDate>. What is the company value on the issue date? The <noun> must be at least that
      value, or the grant can be taxable."*
    - `Unit`: *"Your last PIU used a <noun> of <currency> <value> per unit on <issueDate>. What is
      the value per unit on the issue date? The <noun> must be at least that value, or the grant
      can be taxable."*

    The noun is `thresholdNoun`; the currency is the row's `currency` (leave it out when the row
    has none). Never offer the last value as an option to keep: on the card the item is a `type_value` with `input` `number` and no `options`, its `body` worded as above.
- No row, or no `lastThresholds`: ask the value and the type, as for any required field.

- `threshold_value` — a decimal, `>= 0`, at most 12 decimal places. A genuine `0` is
  valid (the unit shares in value from the first dollar) and must survive serialization.
- `threshold_value_type` — exactly **`Unit`** or **`Overall`**. Say them as *Per unit* and
  *Total company value*, and explain them on first use with
  [engine.md § Voice & defaults](engine.md#voice--defaults)'s PIU threshold type sentence.

**The issuer's own noun.** `issuance_init`'s `draft_set_init` section carries
`thresholdNoun` — `"threshold"` by default, `"hurdle"` on the UK growth-shares preset.
Title-case it and use it in every label and review column. Default to "threshold" when the
section is absent, and stamp it on each row as the review-only `threshold_noun`.

### Exemption

Send the `field_spec` `default_value` for `exemption`: Rule 701 for a US company, as for every
equity grant for pay, and `Non-U.S.` outside the US. A value the user or the files give wins. Say
the reason in one line of *What I drafted*: *"Exemption: Rule 701. A PIU is equity pay for an
employee or service provider. Ask your counsel if you are not sure."* With no `default_value`,
the exemption is a `needs_input` cell.

### Tax note

After the issue, for a US company, say in one line: *"Holders often file a protective [83(b)
election](<article>) within 30 days after the issue date. The holder files it, not Carta. Ask your
counsel."* It is optional.

### Board approval

**Optional, and there is no `needs_board_approval` field**: sending it fails the whole mutate.
There is **no ordering rule** against the issue date.

A board approval date the files or prompt give: send it as `YYYY-MM-DD` (accept `MM/DD/YYYY`
input). With none, [companion-surface.md § 5](companion-surface.md#5-build-the-draft-set)
decides: `field_spec` requires `board_approval_date` → the date is a gap; else **omit the key
entirely**.

Render the review's Board approval cell as `—` when absent — **never** "Pending", which
is the grant flow's state and does not exist here.

### Document set

Two slots, `purchase_agreement_doc` ("Form of Grant Agreement") and
`equity_incentive_plan_doc` ("Equity Incentive Plan"). Send `document_set_id` only; the
server resolves both from it. Never emit the doc fields or `attachments_uuid`.

The server decides from properties no read shows: the grant agreement is required when the
issuer's properties demand one, and the plan document **only for a plan-issued row**. So the
[account-setup gate](engine.md#account-setup-gate-option-grant-and-piu) is soft for PIUs.

### Vesting

Shared with the other two types — see [engine.md § Vesting
resolution](engine.md#vesting-resolution). PIU takes the posture in its row of that table, and
its `vesting_start_date` follows the rule in
[other-types.md § Per-type values](other-types.md#per-type-values). A vesting start date with no
schedule fails; never warn about a PIU with no schedule.

### Corresponding interest

**Never ask about a corresponding interest unless the user raises it.** Carta fills
`corresponding_interest` from the class on save (below). Send it only for the user's own yes/no
or explicit request; read `has_corresponding_interest` (never a feature flag) only to interpret
the read.

**An absent key means UNKNOWN, not "no"**: a trimmed or partial read drops it.

| What you see | What it means | What to do |
|---|---|---|
| `true` | The class carries the link | Don't ask; Carta turns it on on save (note in summary) |
| `false` | The class has no link | Don't ask; say so only if asked |
| **key absent** | **Unknown — a trimmed/partial read** | **Never assert "no link is configured"** |

**Which class is "the resolved unit class".** In order:

1. the row's own `share_class_prefix`,
2. a prefix the prompt named,
3. the sole class that can hold the quantity (for a percentage, the sole `PERCENT` class),
   when there is exactly one,
4. otherwise nothing — several classes and none named leaves the field unselected.

**The link belongs to the unit class.** Any `save_drafts` or `prepare_drafts` sending a class
fills `corresponding_interest` from it (linked → on, other → off) unless that save sends an
explicit value; saves without a class run no rule, and prior values aren't protected on a class
change. Later class picks (card or chat) need no question or second save. `derived` lists values
turned on, not off. Send `corresponding_interest` only for the user's answer (`true` = yes/request,
`false` = no).

After a class change, follow [companion-surface.md § 7](companion-surface.md#7-answers) for the
row's corresponding interest.

One line for the user: *"Yes also issues a matching interest in the parent LLC."* Say the
LLC's name in place of "the parent LLC" when a read gives it, as
[What to say about a corresponding interest](#what-to-say-about-a-corresponding-interest) says;
never guess it. The server then
checks permission on that company, its available units, and a same-named vesting schedule there; surface those messages verbatim.

#### What to say about a corresponding interest

For each row with a corresponding interest, the summary says that the parent LLC issues a
matching interest that this company, the ManCo, holds.

Give the signing order only as the `cap_table:get:draft_set_companion` read's
`issue_summary.steps` say it, as a numbered list, one step per line, word for word (no `steps`:
its `sentence`). They name the LLC and the holder, and put the steps in this company's order.
Never give a fixed order. The steps mean that the PIU waits until the LLC signatory signs the
matching interest and the ManCo accepts it. When the ManCo's Carta setup is not complete, nothing
waits, and the ManCo signatory signs first. Name the LLC by `issuer_name` in
`issue_summary.corresponding_interests` when the read has it. After issue, give the next step
only as the read's `next_steps.corresponding_interest_sentence` says it, when `next_steps` has one;
without that sentence, as `issue_result.detail` says it.

#### An explicit request is never silently dropped

A request from before a class change, also one this message recalls, is no request here: send
nothing ([§ Corresponding interest](#corresponding-interest)). When the user **asks for a
corresponding interest**, in this message or in an earlier one with no class change since, and the
resolved class does not
report `true`, do not drop the request. **Send `corresponding_interest: true` and let the
server rule**; quote its message.

The one case to resolve before issuing, not after: when the key is **absent** (unknown)
and the user asked for the designation, **block the review** and say what you are blocked
on — *"You asked for a corresponding interest; this cap table's share-class read does not
report whether this unit class has one. Issue without it, or check the unit class in
Carta first?"* Never issue it silently.

---

## Close

| State | Template |
|---|---|
| Issued, PIU | *"N \<unit class\> profits interest units issued on \<company\> — \<issue date\>. Open \<company\>'s profits interest ledger in Carta to see the new units."* |
