# Option-grant-only fields

Read this file only when `security_type = option_grant`, resolved in [SKILL.md § Resolve
security_type](../SKILL.md#resolve-security_type). Vesting and acceleration are shared with the
other two types and stay in [engine.md § Shared resolution
helpers](engine.md#shared-resolution-helpers).

---

## Option-grant row

Fill literally, under [engine.md § Row templates](engine.md#row-templates)'s rule: every slot
holds a value before review, and a `None` or empty is a skill bug.

```python
{
    "name":                    <stakeholder.name>,                # always
    "email":                   <stakeholder.email>,               # always
    "stakeholder_id":          <stakeholder.id>,                  # always
    "stakeholder_kind":        <stakeholder.kind | "INDIVIDUAL">, # always — collected per row for
                                                                   # grants too (real Carta option
                                                                   # grants can go to a non-individual
                                                                   # holder, same as certificates);
                                                                   # resolve it the same way as the
                                                                   # certificate row
                                                                   # (certificate-fields.md)
    "issue_date_relationship": <stakeholder.event_relationship>,  # always
    "so_type":                 <user/picklist>,                   # always
    "quantity":                <user>,                            # always
    "exercise_price":          <user or "0" for ZEPO>,            # always except ZEPO; a "0" on
                                                                   # any other type goes back to
                                                                   # the user before the save
                                                                   # (engine.md § Phase 1)
    "currency":                <autofill per so_type>,            # always
    "needs_board_approval":    <bool>,                            # always — true=pending, false=approved
    "board_approval_date":     <user, YYYY-MM-DD>,                # omit when needs_board_approval=true
    "issue_date":              <file/user, else knowns_seed.today_iso, YYYY-MM-DD>,  # always — OMIT when needs_board_approval is true
    "vesting_template":        <template.id | null>,              # always — null only after explicit "No vesting"
    "vesting_start_date":      <issue_date as MM/DD/YYYY>,        # non-milestone template (CharField)
    # A pending grant has no issue date: the server refuses one before the board approves.
    "grant_expiration_date":   <plan term from issue_date, capped at the plan's own expiration, as MM/DD/YYYY>,  # always — silent default; CharField (MM/DD/YYYY only)
    "exemption":               <autofill per so_type, or omit>, # US — omit; server defaults to Rule 701
    "document_set_id":         <doc_set.id>,                      # always
    "acceleration_template":   <template.id or omit>,             # optional — only meaningful once vesting is set
    "notes":                   <user or omit>,                    # optional
    "custom_label":            <user or omit>,                    # optional — server auto-generates ES-{n}; unique per corp
    "early_exercise":          <bool or omit>,                     # optional — rejected for ZEPO
    "auto_exercise_at_vest":   <bool or omit>,                     # optional
    "is_flexible_issue_date":  <bool or omit>,                     # optional
    "is_hmrc_notified":        <bool or omit>,                     # EMI only — cleared for other so_type
    "hmrc_notified":           <user, YYYY-MM-DD or MM/DD/YYYY, or omit>,  # EMI only
    "employment_related":      <bool>,                             # REQUIRED for Unapproved on UK issuers — ask up
                                                                   # front, never leave to validation; omit otherwise
    "ato_notified":         <bool or omit>,                     # AU types only (Startup Concessions/Non-Concessional/ZEPO)
    "grant_reason":            <user or omit>,                    # optional — picklist (carta-web's own field-contract.md), not free-form
    "draft_pk":                <previous_save.draft_pk or omit>,  # retry only
}
```

`equity_plan_id` lives on the draft *set*, not the row — pass on the first mutate only.

### Review-only fields (option grant) — never sent to the mutate

Stamp these onto every resolved row for the review surfaces to render:

| Key | Value |
|---|---|
| `plan_name` | the resolved option plan's `name` ([Option-plan reconciliation](engine.md#option-plan-reconciliation-option-grant)) |
| `document_set_label` | the resolved document set's `name` ([Document-set resolution](#resolution-helpers-option-grant)) |
| `exercise_periods_text` | one line summarizing the plan's six count+period pairs, tagged `(inherited from <plan name>)` ([Exercise-periods resolution](#resolution-helpers-option-grant)) |

---

## Resolution helpers (option grant)

### Exercise-periods resolution

**Display only — never sent.** Render the plan's six count+period pairs as one line in the
review, tagged `(inherited from <plan name>)`. Never emit the termination/exercise fields.
Stamp this same line onto every row as `exercise_periods_text` ([Review-only
fields](#review-only-fields-option-grant--never-sent-to-the-mutate)) so the review surfaces
render it without recomputing it.

### Document-set resolution

A fallback, like every [shared resolution helper](engine.md#shared-resolution-helpers) — it
runs only when the collection surface didn't already resolve the field, never pre-emptively,
on either adapter. The zero-templates stop already ran in Phase 0.5's [account-setup
gate](engine.md#account-setup-gate-option-grant-and-piu), so by now the list holds at least
one entry: **don't re-check the count here, and don't re-issue `cap_table:get:document_sets`
for data the gate already holds.** Reading some *other* section's zero as this one's is the
incident behind that gate ([incidents.md § Reading server data
wrong](incidents.md#reading-server-data-wrong)).

Use the `document_sets` list the gate validated — init's section, or the gate's fallback fetch
when init named the section in `errors`. One → default silently, stamp `document_set_id`, tag
`(default — only template)`. Multiple → `AskUserQuestion` (one per set, last `"Cancel"`).
**Never emit** `form_of_option_doc` / `form_of_exercise_doc` / `equity_incentive_plan_doc` /
`attachments_uuid` — the server populates them from `document_set_id`. Also stamp the chosen
set's `name` onto every row as `document_set_label` ([Review-only
fields](#review-only-fields-option-grant--never-sent-to-the-mutate)).

### Board approval resolution

A board approval date the files or prompt give: `needs_board_approval = false` and that date.

**A signed agreement's grant date is a board approval date the files give.** With no board
consent for the grant and no other board approval date in the files or prompt, a signed option
agreement (for an RSU, a signed RSU award agreement) that gives the grant date is that date:
`needs_board_approval = false`, and `board_approval_date` and `issue_date` that grant date.
Create no board consent for these rows. Signed means it carries the signatures: each signer's
name with a signature mark or a signing date, or an e-signature stamp such as a DocuSign
envelope id. A form of agreement, a template, a blank signature line or an offer letter "subject
to approval by the Board" is not signed: the rule below applies. Say it as one line of *What I
drafted*: *"The agreement has a grant date of 03/03/2026, so I marked the grants board approved
on that date. If the board has not approved them, tell me and I will send them for approval."*
When the user says the board has not, save those rows again with `needs_board_approval = true`
and no `board_approval_date`. An option row also drops `issue_date`; an RSU row keeps it.

With none, and `field_spec` requires `board_approval_date`: `needs_board_approval = false` and
the date is a gap. With none, and not required: before the save that builds the set, on every
host, ask once for the set with one `AskUserQuestion`: "Has the board already approved these
grants?", with the options `Yes, I'll type the approval date` and `Not yet`. Put it in the same
`AskUserQuestion` as any other question before that save. It comes before the save because the
answer decides the row's shape: a pending grant has no issue date.

- A typed date: `needs_board_approval = false` and that date, with an `added_by_you` source.
  `Yes` with no date: `needs_board_approval = false` and the date is a `needs_input` cell.
- `Not yet`, or any other answer: `needs_board_approval = true` and **omit
  `board_approval_date` from the row entirely** (an empty string errors; a date contradicts
  pending). *What I drafted* says the grants wait for board approval in Carta, and offers once
  to draft a board consent for them.

Render the review's Board approval cell as `Pending — needs board approval` when `true`.

### Tax note

A US grant with `early_exercise` true: say in one line of *What I drafted* and again after the
issue, *"If <holder> exercises early, they may file an 83(b) election with the IRS within 30 days
after the exercise. The holder files it, not Carta. Ask your counsel."* It is optional.
