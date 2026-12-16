# PIU-only fields

Read this file only when `security_type = piu`, resolved in [SKILL.md § Resolve
security_type](../SKILL.md#resolve-security_type). Vesting and acceleration are shared with the
other two types and stay in [engine.md § Shared resolution
helpers](engine.md#shared-resolution-helpers).

A PIU is a **profits interest**: the holder shares only in value **above a threshold**.
That threshold is the security's economic term, so a PIU has **no price of any kind** — no
exercise price, no price per share. It also has no legend and no Rule 144 date.

---

## PIU row

Fill literally, under [engine.md § Row templates](engine.md#row-templates)'s rule: every slot
holds a value before review, and a `None` or empty is a skill bug.

```python
{
    "name":                    <stakeholder.name>,                # always
    "email":                   <stakeholder.email>,               # always
    "stakeholder_id":          <stakeholder.id>,                  # always
    "stakeholder_kind":        <stakeholder.kind | "INDIVIDUAL">, # always
    "issue_date_relationship": <stakeholder.event_relationship>,  # always
    "prefix":                  <unit_class.prefix>,               # always — NOT share_class
    "quantity":                <user>,                            # a percentage on a PERCENT class; omitted on INVESTED_CAPITAL (payload-reference.md § PBO quantity)
    "currency":                <"USD", or outside the US companion-surface.md § 5>,  # always
    "threshold_value":         <user>,                            # always — never the last PIU's; see § Threshold value and type
    "threshold_value_type":    "Unit" | "Overall",                # always — user, else the last PIU's
    "issue_date":              <file/user, else board_approval_date, else knowns_seed.today_iso, YYYY-MM-DD>,  # always
    "exemption":               <field_spec default_value>,        # always — Rule 701, or Non-U.S. outside the US; see § Exemption
    "option_plan":             <plan.id as str or OMIT>,          # optional — omit = off the unit class
    "board_approval_date":     <user, YYYY-MM-DD, or omit>,       # optional — no pending state
    "document_set_id":         <doc_set.id or omit>,              # see Document set below
    "vesting_template":        <template.id or omit>,             # default_vesting_template, else opt-in
    "vesting_start_date":      <MM/DD/YYYY>,                      # only with a non-milestone template (CharField); see § Vesting
    "acceleration_template":   <template.id or omit>,             # optional — only once vesting is set
    "corresponding_interest":  <true, false or omit>,             # only the user's own answer
    "prefix_number":           <digits or omit>,                  # optional — server auto-numbers
    "cash_paid":               <user or omit>,                    # optional — UK growth shares only
    "dividend_accrual_start_date": <user, else omit>,           # optional; only when the unit class has non-cash dividends
    "is_flexible_issue_date":  <bool or omit>,                    # optional
    "notes":                   <user or omit>,                    # optional
    "draft_pk":                <previous_save.draft_pk or omit>,  # retry only
}
```

**`equity_plan_id` is never sent for a PIU.** Unlike an option grant, the plan is a *row*
field (`option_plan`), not a set field — `CreateDraftSetView` takes only a name. Passing
`equity_plan_id` on the first mutate is a copy-paste from the grant path.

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

Use the `certificate_share_classes` section from the Phase 0.5 `issuance_init` payload.
**Read it as the unit classes** — a PIU uses the same share-class endpoint and the same
response shape as a certificate, so the section keeps that name (and with it its
`cap_table:get:certificate_share_classes` — wire
`cap_table__get__certificate_share_classes` — per-section fallback).

Match a user-supplied class name case-insensitively; capture the **`prefix`**, which is
what the payload carries. The unmatched-name and ambiguous-match handling is identical to
[certificate-fields.md § Share-class
reconciliation](certificate-fields.md#share-class-reconciliation-certificate) — with two
differences:

- **Label it "Unit class" everywhere the user sees it**, never "Share class".
- **Read `dividend` as for a certificate.** A date the user gives goes on the row only on a
  `"Non-cash"` unit class; never ask for one ([certificate-fields.md § Dividend accrual start
  date resolution](certificate-fields.md#dividend-accrual-start-date-resolution)).

The default rule is the same one, and deliberately so: use the class only when there is one;
with two or more, ask for `a unit class` and never pre-select. An explicitly named class is still honoured, row-level or via
the prefix the prompt named, except where a percentage meets a class or plan class that is
not `PERCENT` ([payload-reference.md § PBO quantity](payload-reference.md#pbo-quantity));
carry one in **only when the prompt actually named one.**
A defaulted class still leaves the plan empty.

### Equity-plan reconciliation — per row, optional, prefix-matched

The one helper with no analogue anywhere else in this skill. Three rules, each load-bearing:

1. **Empty is a real answer.** A PIU issued with no plan draws on the **unit class's own
   authorized total**; one issued from a plan draws on the **plan's pool**. Which ceiling
   carta-web checks is decided by this field alone.
2. **Never default a plan.** Every other picker in this skill defaults when there is
   exactly one option. Do **not** apply the option-grant rule *"one non-expired plan →
   default silently"* here: attaching a pool to a PIU that was meant to come straight off
   the unit class moves real numbers on a real cap table, and nothing downstream catches
   it. The default is **no plan**; the surface offers the list.
3. **The plan's unit class must match the row's.** `DraftOptionPlanFieldValidator` rejects
   a mismatch with *"Equity plan share class must match the selected share class"*. Follow
   the Drafts grid: a chosen plan sets the unit class to its `common_share_class_prefix`
   and locks it; a chosen class with no plan narrows the picker to that class's plans.
   A plan row with no prefix falls back to a `common_share_class_name` only one class
   carries; with neither, do not pre-validate (SKILL.md hard rule 4) and surface the
   server's message verbatim on rejection.

`option_plan` carries the plan's **primary key as a string**, not its name, even though
the underlying field is a `CharField`. Skip expired plans (`is_expired: true`) and never
recompute `available_quantity`.

> **A plan that vanishes from a reloaded draft was not the issuer's.** `save_drafts`
> silently blanks an `option_plan` the corporation does not own
> (`SaveDraftTaskRunnerV2._validate_option_plan_ownership`) rather than erroring. If
> `load_drafts` comes back with the field empty after a save that set it, the plan
> belonged to another corporation — say so rather than re-sending it.

### Threshold value and type

**The user gives the value. The last PIU's value is only a hint.** The threshold is a term of the
grant: it must be at least the company's value on the issue date, or the grant can be taxable.
The last PIU's threshold was set on another day, so it is often stale.

- A value and type the user or the files give always win. When they give only one of the two,
  ask for the other; never fill it from the last PIU.
- When they give neither, read `issuance_init`'s `draft_set_init.lastThresholds`: one row per
  unit class, the newest issued PIU that has a threshold, newest first. Take the row whose
  `shareClassPrefix` is the row's unit class, else the first row.
  - Its `thresholdValueType` fills the type, a `company_setup` source named for that PIU.
  - The value is a `needs_input` cell, asked in the unit of that type, so the number the user
    gives matches the type saved beside it. Its question gives the last value only as a hint:
    - `Overall`: *"Your last PIU used a <noun> of <currency> <value> for the whole company on
      <issueDate>. What is the company value on the issue date? The <noun> must be at least that
      value, or the grant can be taxable."*
    - `Unit`: *"Your last PIU used a <noun> of <currency> <value> per unit on <issueDate>. What is
      the value per unit on the issue date? The <noun> must be at least that value, or the grant
      can be taxable."*

    The noun is `thresholdNoun`; the currency is the row's `currency` (leave it out when the row
    has none). Never offer the last value as an option to keep: on the card the item is a
    `type_value` with no `options`. On the companion page,
    the card's threshold item asks it ([companion-surface.md § The card](companion-surface.md#the-card)).
- No row, or no `lastThresholds`: ask the value and the type, as for any required field.

- `threshold_value` — a decimal, `>= 0`, at most 12 decimal places. A genuine `0` is
  valid (the unit shares in value from the first dollar) and must survive serialization.
- `threshold_value_type` — exactly **`Unit`** or **`Overall`**. Say them as *Per unit* and
  *Total company value*, and explain them on first use with
  [engine.md § Voice & defaults](engine.md#voice--defaults)'s PIU threshold type sentence.

> **Two contradictory vocabularies exist in carta-web.** The *field manifest*
> (`eshares/issuables/field_manifest/field_metadata/certificate.py`) declares this field as
> `FAIR_MARKET_VALUE` / `OTHER`. That is a different, CLI-facing surface. The drafts path
> this skill uses accepts only `Unit` / `Overall` —
> `DraftThresholdValueTypeFieldValidator` rejects anything else with *"X is not a valid
> threshold value type"*. Never "reconcile" the skill to the manifest.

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

**Optional, and there is no `needs_board_approval` field** — that field does not exist on
`DraftPIU`, and sending it fails the whole mutate. There is also deliberately **no
ordering rule** against the issue date (`DraftPIUApprovalDateFieldValidator`; LLC board
processes differ from a C-corp's).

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

Two conditional server rules, neither of them predictable from here — the corporation
properties behind them are not readable through any MCP command, so the server is
authoritative (SKILL.md hard rule 4):

- the grant agreement is required when the issuer's properties demand one;
- the equity incentive plan document is required **only for a plan-issued row**.

That is why the [account-setup gate](engine.md#account-setup-gate-option-grant-and-piu)
is soft for PIUs: a corp with no PIU document set may still be able to issue.

### Vesting

Shared with the other two types — see [engine.md § Vesting
resolution](engine.md#vesting-resolution). PIU takes the posture in its row of that table, and
its `vesting_start_date` follows the rule in
[other-types.md § Per-type values](other-types.md#per-type-values). The field manifest does not mark `vesting_template` required
for a PIU, and the import template calls it *"Required, if applicable"*; the only
server-side rule is that a vesting start date with no schedule fails. Warn on neither.

### Corresponding interest

**Never ask about a corresponding interest unless the user raises it.** Carta fills
`corresponding_interest` from the class on save (below). Send it only for the user's own yes/no
or explicit request; read `has_corresponding_interest` (never a feature flag) only to interpret
the read.

**An absent key means UNKNOWN, not "no".** A trimmed or partial share-class read drops
the field, so *"this class has no link"* and *"this read could not see links at all"*
arrive as the same missing key. The read cannot tell them apart, and neither can you.
Absence must never raise, and must never be reported as fact.

| What you see | What it means | What to do |
|---|---|---|
| `true` | The class carries the link | Don't ask; Carta turns it on on save (note in summary) |
| `false` | The class has no link | Don't ask; say so only if asked |
| **key absent** | **Unknown — a trimmed/partial read** | **Never assert "no link is configured"** |

**Never state a configuration fact you inferred from an absent key.** Saying *"Carta shows
no corresponding-interest link for this unit class"* on the strength of a missing field is
an assertion the evidence does not support — it was reported to a user once, on a corp
whose manage-share-classes page showed the link plainly.

**Which class is "the resolved unit class".** In order:

1. the row's own `share_class_prefix`,
2. a prefix the prompt named,
3. the sole class that can hold the quantity (for a percentage, the sole `PERCENT` class),
   when there is exactly one,
4. otherwise nothing — several classes and none named leaves the field unselected.

Step 3 is load-bearing: the skill carries no prefix in unless the prompt named
a unit class, so for the ordinary request (*"issue a PIU to X for 112 units"*) the first two
are empty.

Step 4 is deliberate. The class sets the holder's liquidation preference, price and
economics, so a default picked for them hides the decision the field exists to ask. When
several classes exist the gate reads "unresolved" and the user chooses.

**The link belongs to the unit class.** Any `save_drafts` or `prepare_drafts` sending a class
fills `corresponding_interest` from it (linked → on, other → off) unless that save sends an
explicit value; saves without a class run no rule, and prior values aren't protected on a class
change. Later class picks (card or chat) need no question or second save. `derived` lists values
turned on, not off. Send `corresponding_interest` only for the user's answer (`true` = yes/request,
`false` = no).

If a class change reverses their answer (yes → off, or no → on), read `load_drafts`, note the
change in the reply, and re-send only if they repeat it.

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

When the prompt **asks for a corresponding interest** and the resolved class does not
report `true`, the read is not the authority — the server is. Do not drop the request and
issue anyway: that ships a one-sided grant, a PIU in the ManCo with no matching interest
in the parent LLC, and nothing on screen says so.

**Send `corresponding_interest: true` and let the server rule.**
`DraftCorrespondingInterestValidator` accepts it or rejects it with a precise message
(*"This unit class has no per-interest corresponding-interest link…"*), which is a fact,
unlike anything inferrable from the read. Surface that message verbatim.
If a class change turns off a request, note it (§ Corresponding interest) and re-send `true` only
if repeated.

The one case to resolve before issuing, not after: when the key is **absent** (unknown)
and the user asked for the designation, **block the review** and say what you are blocked
on — *"You asked for a corresponding interest; this cap table's share-class read does not
report whether this unit class has one. Issue without it, or check the unit class in
Carta first?"* Issuing silently is the one thing that is never acceptable, because the
result is a grant that reads as complete and is not.
