# Certificate-only fields

Read this file only when `security_type = certificate`, resolved in [SKILL.md § Resolve
security_type](../SKILL.md#resolve-security_type). Vesting and acceleration are shared with the
other two types and stay in [engine.md § Shared resolution
helpers](engine.md#shared-resolution-helpers).

---

## Under an equity plan

A holder who signed a plan's restricted stock purchase agreement holds an RSA under that plan, not
a standalone certificate. Before the first save of a certificate set, look for a **plan signal**
on each row:

- a vesting schedule;
- an `issue_date_relationship` of `Employee`, `Consultant` or `Advisor`;
- a source that says "RSPA", "restricted stock" or "stock incentive plan".

With no signal, ask nothing. With one, find the company's live equity plans: the `option_plans`
rows whose `is_expired` is false. A certificate's `issuance_init` has no `option_plans` section,
so read `cap_table:list:equity_plans` once, as
[engine.md § Phase 0.5](engine.md#phase-05--configure-the-issuance)'s fallback table names it.
With no live plan, ask nothing. When a document says "RSPA", or "restricted stock" under a plan,
and that plan is the one live plan or a live plan the document names, ask nothing: those rows
are an RSA under that plan, as **Yes** below says, with the *I assumed* line `- Security type
RSA under <plan name> — the document says restricted stock under the plan. Tell me if these are
standalone certificates.` Else ask once for the set, never per row, in one
`AskUserQuestion` before the save that names only the holders whose rows carry a signal, with
the plan the source names, else each live plan:

> *"Were the shares of \<holders with a plan signal\> issued under \<plan name\>? If so they're
> an RSA under the plan, not a standalone certificate."*

- **Yes:** only the rows with a plan signal move: they are `rsa`. Start the RSA run for them with
  `issuance_init` and `security_type` `rsa`, under that plan, as
  [other-types.md](other-types.md) says. Rows with no signal stay in the certificate set and
  save as usual; with none left, save no certificate draft.
- **No:** go on with the certificate set, every row as it is.

---

## Share-class reconciliation (certificate)

Use the `certificate_share_classes` section from the Phase 0.5 `issuance_init` payload — no
separate call (fall back to
`mcp__carta__read_tool({"name": "cap_table__get__certificate_share_classes", "arguments": {"corporation_id": <id>}})`
only if init named it in `errors`).

Each result has `id`, `name`, `prefix`, `authorized`, `outstanding`, `available`
(server-computed — **never recompute client-side**, it accounts for warrants + the option
pool), `is_common`, `closing_date` (when the class's primary financing closed),
`original_issue_price`, `par_value`, and `dividend` (`"Non-cash"`/`"Cash"`/`"No dividend"`/`null`). Match names
case-insensitively; capture `prefix` for the payload and `dividend` to drive the
[Dividend accrual start date resolution](#dividend-accrual-start-date-resolution). For
unmatched names, build one table (User-supplied / Suggested match / Confidence) and ask
**once**: `"Accept suggested mappings"` / `"Map manually"` / `"Skip unmatched rows"` —
never per-row.

**No class named or implied → use the class only when the corp has exactly one** (for a
quantity given as a percentage, exactly one `PERCENT` class; see
[payload-reference.md § PBO quantity](payload-reference.md#pbo-quantity)). With two or more classes, ask; never
pre-select: which class a holder lands in sets their liquidation preference, their price and
their economics. The question may recommend one class: the newest common class (`is_common`
true) by `closing_date`, with `detail` `Newest common class`. Never recommend a preferred class,
and never rank by the response order, which is not dependable: Metal corporation 7 returns its
eight classes in neither `id` nor `created` order, so the last entry there is `PC` (Series C,
created 2016) while the newest class is `PSB` (2019). With no `closing_date` on the common
classes, recommend none.

Carry a share-class prefix into the surface only when the prompt actually named or implied a class.
Omitting it is what leaves the control unselected; never pick a class yourself and pass it as
if the user had asked for it.

**A PIU follows the same rule, with no recommendation,** under the name "unit class" — see [piu-fields.md §
Unit-class reconciliation](piu-fields.md#unit-class-reconciliation).

---

## Price, holder type and Rule 144 date (certificate)

Read these from Phase 0.5's `issuance_init`, each only when Carta sends it, and only for a value
the files and prompt do not give:

- **Price per share** (`law_firm_price`):
  - a preferred class (`is_common` false): fill its `original_issue_price` (most preferred
    shares are issued at it), with the *I assumed* line `- Price per share <price> — the <class>
    original issue price`;
  - a common class: a choice of its `par_value` and the `issuance_defaults.latest_409a` price,
    each labelled with its source, none recommended.
- **Outside the US, a price below the class's `par_value`** is a check before the save: *"Shares
  cannot be issued below their nominal value of <par_value>."* Ask for another price.
- **Holder type** (`stakeholder_kind`) of a new holder of a preferred class: fill
  `ORGANIZATION` (*"Non-individual"*) with no question before the save, since funds buy most
  preferred shares, with the *I assumed* line
  `- Holder type Non-individual — funds buy most preferred shares`. A new holder named
  as an entity takes it as [companion-surface.md § 5](companion-surface.md#5-build-the-draft-set)
  step 1 says. A matched holder keeps their record's kind.
- **Rule 144 date**, when `field_spec` requires it, on a certificate or an RSA at a US company:
  fill the row's issue date (most US shares use it), as `MM/DD/YYYY`, with the *I assumed* line
  `- Rule 144 date <date> — the issue date`. The same date needs no difference reason.

## Legend resolution (certificate)

Use the `legends` section from the Phase 0.5 `issuance_init` payload (if init named it in
`errors`, use its fallback in [engine.md § Phase 0.5](engine.md#phase-05--configure-the-issuance)). Use the
first step that applies: (1) one legend → use it; (2) a preferred class, and legends whose name
names its class or series → the one such legend, or with several an item in the one ask that
offers only them and recommends none; (3) the one legend with `default` true → use it; (4) else an
item in the one ask. Name the legend that step 2 or 3 picks, with its source, in
*I assumed* ([companion-surface.md § 6](companion-surface.md#the-reply)). Stamp the chosen `id` as `legend_id`; **never send `legend` body** (the
server resolves it). **Also stamp the chosen legend's full body text onto the row as
`legend_body`** ([review-only field](#review-only-fields-certificate--never-sent-to-the-mutate)
— never sent to the mutate) — the review's "View legend" modal renders this field verbatim,
and the user is attesting to it, so a row that skips this stamp opens an empty modal.

---

## Dividend accrual start date resolution

Certificate only. Read the resolved share class's `dividend` field:

- `"Non-cash"` → the date the files or the prompt give, else the row's issue date, with the
  *I assumed* line `- Dividend accrual start date <date> — the issue date`. Stamp
  `dividend_accrual_start_date` on every row carrying that class. Ask nothing.
- `"Cash"` / `"No dividend"` / `null` → do not prompt, do not include the field (the server rejects it).
  `"No dividend"` is a class that pays no dividend at all; nothing accrues on it.

---

## Rule 144 difference reason

Certificate only; only when `rule_144_date` ≠ `issue_date`: ask it only when the files, the
prompt or the user give a Rule 144 date that is not the issue date. When `rule_144_date` is a
`needs_input` cell, ask it as [companion-surface.md § 5](companion-surface.md#5-build-the-draft-set)
step 1 says for a field that depends on it. One option per enum (label →
value): "Has determined 144 date" →
`has_determined_144_date`; "Non-restricted 144" → `non_restricted_144`; "Relevance provision"
→ `relevance_provision`; "Affiliates" → `affiliates`; "Non-affiliates" → `non_affiliates`.

---

## Exemption

When `field_spec` requires `exemption` and gives no `default_value` (a private US company), fill
each row's from its share class first, then its holder's relationship (`issue_date_relationship`,
matched case-insensitively), and only with a value `field_spec` `values` lists. Rule 701 covers
only equity given for work, so it is never filled on a purchase of preferred shares:

| Class and relationship | `exemption` |
|---|---|
| a preferred class (`is_common` false), any relationship | `Section 4(a)(2)` |
| a common class, `Investor` or `Founder` | `Section 4(a)(2)` |
| a common class, `Employee`, `Executive`, `Officer`, `Consultant`, `Advisor` or `Board member` | `Rule 701` |
| a common class, any other relationship or none | a `needs_input` cell, with no option recommended |

Its source is `company_setup`, its `note` the reason (*"Ana is an employee"*, *"a purchase of
preferred shares"*). A value the user
or the files give wins. Say it in one line of *What I drafted*, for each exemption the set uses:
*"Exemption: Rule 701. Ana is an employee. Investors and founders take Section 4(a)(2). Ask your
counsel if you are not sure."* Each row follows its own class and holder, so two rows can get different exemptions: name
both. With a `default_value` (outside the US, `Non-U.S.`), send it unless the user or the files
give another: a row saved blank takes `Section 4(a)(2)`. With no `exemption` in `field_spec`,
send none.

---

## Payment

The payment columns (`cash_paid`, `value_of_ip_transferred`, `other_consideration`,
`debt_canceled`) are optional. Fill the ones the files or prompt give. Then:

- **Preferred class** (`is_common` false), with a price and a quantity and no payment given: fill
  `cash_paid` with price × quantity, rounded to cents, as a `company_setup` source, and say so in
  one line of *What I drafted*: *"Cash paid: <currency> <amount>, the price × the quantity. If
  <holder> converted a SAFE or a note, tell me and I will record it as debt canceled."* The
  currency is the row's `currency`. When the files or prompt name a SAFE, a note or a conversion,
  fill nothing.
- **Common class**, an RSA ([other-types.md](other-types.md)), and a preferred row that names a
  conversion, with no payment given: fill nothing and ask nothing, as
  [companion-surface.md § Optional columns](companion-surface.md#optional-columns) says. When the
  user asks to record how the holder paid, ask one question
  per row: *"How did <holder> pay for the shares: cash, a converted SAFE or note, services, IP or
  something else?"*, then ask only the matching amount: cash, `cash_paid` (offer price × quantity
  when both are known); a converted SAFE or note, `debt_canceled`; IP, `value_of_ip_transferred`;
  something else, `other_consideration`. Services needs no amount. Each amount you show or ask
  for is in the row's `currency`: write it as `<currency> <amount>`.

---

## Tax notes

For a US company, say each in one line, in *What I drafted* and again after the issue:

- A row with a vesting schedule: *"<Holder> may file an [83(b) election](<article>) with the IRS within 30
  days after the issue date. The holder files it, not Carta. Ask your counsel."* It is optional.

For a UK company, after the issue: *"File form SH01 at Companies House within one month after the
allotment."*

---

## Certificate row

Fill literally, under [engine.md § Row templates](engine.md#row-templates)'s rule: every slot
holds a value before review, and a `None` or empty is a skill bug.

```python
{
    "name":                    <stakeholder.name>,                # always
    "email":                   <stakeholder.email>,               # always
    "stakeholder_id":          <stakeholder.id>,                  # always — bypasses dup detection
    "stakeholder_kind":        <stakeholder.kind | "INDIVIDUAL">, # always
    "issue_date_relationship": <stakeholder.event_relationship>,  # always
    "currency":                <"USD", or outside the US companion-surface.md § 5>,  # always
    "prefix":                  <share_class.prefix>,              # always — NOT share_class
    "quantity":                <user>,                            # a percentage on a PERCENT class; omitted on INVESTED_CAPITAL (payload-reference.md § PBO quantity)
    "law_firm_price":          <user>,                            # paid issuances; 0 only for LLC corps; offers: § Price
    "board_approval_date":     <user, YYYY-MM-DD>,                # always
    "issue_date":              <file/user, else board_approval_date, else knowns_seed.today_iso, YYYY-MM-DD>,  # always
    "rule_144_date":           <user, else the issue date, as MM/DD/YYYY>,  # US restricted (CharField — MM/DD/YYYY only); § Price, holder type and Rule 144 date
    "legend_id":               <legend.id>,                       # US — NEVER body
    "exemption":               <field_spec default_value, else from the class and relationship, or omit>,  # § Exemption
    "dividend_accrual_start_date": <user, else the issue date>,  # only when share class has non-cash dividends
    "rule_144_difference_reason": <user, only when rule_144_date != issue_date>,
    "notes":                   <user or omit>,                    # optional
    "vesting_template":        <template.id or omit>,             # default_vesting_template, else opt-in — unlike grants, omit entirely on "No vesting"
    "vesting_start_date":      <issue_date as MM/DD/YYYY or omit>, # only when vesting_template is set (non-milestone)
    "acceleration_template":   <template.id or omit>,             # optional — only meaningful once vesting is set
    "prefix_number":           <user or omit>,                    # optional — server auto-numbers if omitted
    "cash_paid":                <user, price × quantity on a preferred class with no conversion named, or omit>,  # optional — § Payment
    "corresponding_interest":  <true or omit>,                    # INVESTED_CAPITAL class only — § Corresponding interest (capital interests)
    "debt_canceled":           <user, a converted SAFE or note, or omit>,  # optional — § Payment
    "draft_pk":                <previous_save.draft_pk or omit>,  # retry only
}
```

### Review-only fields (certificate) — never sent to the mutate

Stamp this onto every resolved row for the review surface to render:

| Key | Value |
|---|---|
| `legend_body` | the resolved legend's full text ([Legend resolution](#legend-resolution-certificate)) — the review's "View legend" modal renders this verbatim; without it, the modal opens empty. `legend_id` is what's sent to the mutate; `legend_body` is what the user reads before attesting to it |

---

## Corresponding interest (capital interests)

Only a **capital interest** takes one: a row whose class reports `quantity_semantics`
`INVESTED_CAPITAL`. Any other certificate class is refused by the server. The rules for reading
`has_corresponding_interest` and for an explicit request are those of a PIU, in
[piu-fields.md § Corresponding interest](piu-fields.md#corresponding-interest): an absent key means
unknown, never "no", and a request the user made is sent as `true` so the server rules on it.

- Unasked, send `corresponding_interest: true` when the row's class reports
  `has_corresponding_interest` true and the `field_spec` lists `corresponding_interest`, unless the
  user says no. When the user did not ask and the `field_spec` omits the field, send nothing and say
  nothing. A request the user made is never dropped: it follows [piu-fields.md § An explicit
  request is never silently dropped](piu-fields.md#an-explicit-request-is-never-silently-dropped).
- The cash paid copies to the parent LLC, which then holds the same invested capital. Say so in
  *What I drafted*: *"Also issues the matching capital interest in the parent LLC, with the same
  cash paid."* Say the LLC's name in its place only when a read gave it. Give the signing order and
  the next step after issue as [piu-fields.md § What to say about a corresponding
  interest](piu-fields.md#what-to-say-about-a-corresponding-interest) says.
- The holder there is the managing entity, and it signs and accepts as the holder of a PIU does.
  The server reports any permission or setup problem at the parent LLC; show it verbatim.

