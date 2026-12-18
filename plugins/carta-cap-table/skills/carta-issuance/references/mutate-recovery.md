# Mutate recovery

What to do when a save, a validation, the issue preview or the issue job comes back refused.
Read this when [companion-surface.md](companion-surface.md) or
[issue-and-close.md](issue-and-close.md) sends you here — not on a clean success.

These rules govern every branch below:

- **Quote server messages word for word, then add the fix, as [hard rule
  4](../SKILL.md#hard-rules) says.** Don't mirror or paraphrase its validation.
- **Every re-call carries `draft_set_id` and each row's `draft_pk`** ([hard rule
  3](../SKILL.md#hard-rules)). Omitting `draft_set_id` mints a second draft set; omitting
  `draft_pk` inserts a new row instead of updating. `save_drafts` patches: a row of `draft_pk`
  and the changed fields keeps the rest. Check the response's `cleared_fields` for anything a
  save emptied.
- **Send only the rows you changed.** Resending the others re-opens the divergence [hard rule
  6](../SKILL.md#hard-rules) exists to close. Once the set is clean, and with no app, preview
  the issue again ([issue-and-close.md § The preview](issue-and-close.md#the-preview)).

---

## Error recovery

Find the missing value in this order, and stop at the first that applies:

1. The documented default from the row template — tag it `(default — applied after server
   flagged it missing)`.
2. Re-run `list:stakeholders` (`stakeholder`/`search`, no `detail`) and re-stamp `issue_date_relationship`,
   `email`, `stakeholder_kind`, `stakeholder_id` from the record.
3. `AskUserQuestion` for that field.

Never scrape a value from another grant or certificate ([engine rule
3](engine.md#engine-hard-rules)). Then save the changed rows with the same `draft_set_id` and
each `draft_pk`, validate, and preview the issue again.

**Canonical rewrite.** The server's *"Email may be from the company's domain"* becomes:
*"Heads-up: this email uses the company's domain. Review the Carta best practices for
stakeholder email addresses before continuing."*

---

## Duplicate resolution

There is no Carta UI for this — it only happens here.

`AskUserQuestion`: `"Map all to existing stakeholders"` / `"Create all as new stakeholders"` /
`"Resolve individually"`. Batch the answer into **one** call:

```
mcp__carta__call_tool({"name": "cap_table__mutate__resolve_duplicate_stakeholder", "arguments": {
  "corporation_id": <corporation_id>, "security_type": "<the set's security_type>",
  "draft_set_id": <draft_set_id>,
  "drafts": [{"id": <draft_pk>, "stakeholder_id": <stakeholder_id>},   # merge into existing
             {"id": <draft_pk>, "stakeholder_id": null}]}})             # create as new
```

Then validate again. With no app, then preview the issue.

---

## Option-grant specific errors

| Server message | Action |
|---|---|
| *"Fair market value is required for …"* | Surface verbatim, then follow [§ Fix it in this chat](#fix-it-in-this-chat): its first row says which companies get the 409A offer. |
| Custom label clash | Re-render the row; ask for a new label or clear it (the server auto-generates one). Re-call with `draft_pk`. |
| *"Vesting start date is required"* | Collect `MM/DD/YYYY`, re-call with `draft_pk`. |
| *"Custom vesting must sum to total quantity"* | Route to the app: *"Custom vesting was set outside the skill. Finish in the Drafts UI."* |

Quantity and option-pool overflows are surfaced verbatim, like every other server message. For
an option-pool overflow, offer [the pool increase](#fix-it-in-this-chat); for a share class with
too few authorized shares, offer [the authorized shares change](#fix-it-in-this-chat).

---

## Missing setup: the page that adds it

A stop because the company has no record of a kind the type needs (no equity plan, only expired
plans, no unit class), or a set saved with no document template, ends with the page where the user
adds one.
`issuance_defaults.setup_urls` names it: the same page the issuance app links to.

| Missing | Key | With a link | With `null` |
|---|---|---|---|
| No equity plan, or every plan expired | `equity_plan` | *"You need an equity plan to issue \<type plural\>. You can add one in Carta: \<link\>. Or I can create it here with you. Which do you want?"* | *"You need an equity plan to issue \<type plural\>. Contact your company admin or Carta Support for help."* |
| A unit class (PIU) | `share_class` | *"This company has no unit class yet. Create one in Carta: \<link\>. Then tell me to continue."* | *"This company has no unit class yet. To add one, contact your company admin or Carta Support."* |
| A document template (option grant, RSU, SAR) | `document_set`; with no such key, the link is \<BASE_URL\>/corporations/\<CORP_ID\>/templates/#js-document-sets | *"This company has no document template for \<type plural\>, so the set can't issue yet. Add one in Carta: \<link\>. Then tell me to continue."* | *"This company has no document template for \<type plural\>, so the set can't issue yet. To add one, contact your company admin or Carta Support."* |

- Say the reason first when the stop has one the line does not say (the blocker's `message`, or
  the expired plan and its date), then the line. The line takes the place of the stop's "in the
  Carta app" sentence.
- Give the link exactly as Carta sends it; never build one but the `document_set` row's.
- `null` means the user cannot use that page. Never tell them to add the record themselves.
- The `equity_plan` line with a link is the offer to create the plan in this chat. On "create it
  here", follow [§ Fix it in this chat](#fix-it-in-this-chat).
- For a stop with no `setup_urls` (an older Carta, or the `issuance_defaults` section failed),
  keep the stop's own message and say the fix is in the Carta app.
- Save nothing. On the user's word that the record is added, or once the plan create in this
  chat succeeds, read `issuance_init` again and run the gates again.
- `document_set` alone saves the rows. On the user's word that the template is added, read
  `cap_table:get:document_sets`, save the new `id` as `document_set_id` on every row of the set,
  each with its `draft_pk`, and validate, then attach the one-holder files again as
  [companion-surface.md § 5](companion-surface.md#5-build-the-draft-set) step 5 says. Render
  nothing: the app refreshes by itself.

---

## Fix it in this chat

These blockers have a fix Carta can make in this chat, and an RSU set with no 409A, or an expired one, has the first. Offer it once, in one line, and do the fix
only when the user says yes:

| Blocker | Offer | Preview |
|---|---|---|
| No live FMV (`valuation.no_active_fmv`, an expired 409A, *"Fair market value is required for …"*, or *"There is no fair market value on file for share class …"* on an option grant or RSU), on a US company ([engine.md](engine.md#option-grant-resolve-the-fmv-and-the-jurisdiction)); or an RSU set whose `issuance_defaults.latest_409a` is null, once the user says the company has no 409A ([engine.md § 409A checks](engine.md#409a-checks)). Every other company gets no offer: follow [engine.md § Blockers](engine.md#blockers--act-on-them-first) | *"Enter the company's 409A valuation here? To order a new one from Carta, go to 409A Valuations at \<BASE_URL\>/corporations/\<CORP_ID\>/409A/."* | `cap_table:compute:add_409a_valuation_preview` |
| The plan's pool is too small for the grants | *"Add shares to the \<plan name\> pool here?"* | `cap_table:compute:increase_equity_plan_pool_preview` |
| *"There are not enough authorized shares in the share class"* on a certificate | *"Change the authorized shares of \<share class\> here?"* | `cap_table:compute:update_share_class_preview` with `authorized_quantity` |
| The company has no equity plan, or every plan expired, and `issuance_defaults.setup_urls.equity_plan` is a link ([§ Missing setup](#missing-setup-the-page-that-adds-it)). With `null`, or no `setup_urls`, make no offer | The `equity_plan` line of [§ Missing setup](#missing-setup-the-page-that-adds-it): *"…Or I can create it here with you. Which do you want?"* | `cap_table:compute:create_equity_plan_preview` |

Ask the user for each value the preview's help names; never pick a value yourself. The fix is
its own change: preview, one `AskUserQuestion` with its `summary` and `side_effects`, the named
`cap_table__mutate__apply_plan`, then `cap_table__get__task`, as in [issue-and-close.md § Apply
the plan](issue-and-close.md#apply-the-plan). Then read `issuance_init` again for a new FMV,
save the changed rows, validate, and preview the issue again. On "no", or a `role_required`
refusal, say the fix is in the Carta app.

After the plan create, read `issuance_init` again and run the gates again, as
[§ Missing setup](#missing-setup-the-page-that-adds-it) says; nothing was saved,
so there are no rows to save again.

---

## Issue job failed

`cap_table:get:task` ended `failed` or `partially_failed`. Quote the job's `error` and each
failed row's `error` word for word. Never apply the same plan again.

- **`failed`** — no row issued. Fix the cause per [Error recovery](#error-recovery), then
  preview the issue again. For an option-pool overflow, offer [the pool
  increase](#fix-it-in-this-chat).
- **`partially_failed`** — some rows issued, so the preview refuses the set. Name the rows that
  did not issue, and send the user to the Drafts page in Carta to issue them.

---

## Missing signatory

This applies to a set when, in this turn, its issue preview blocks with a `signatory` check, its
check result (`prepare_drafts`, `validate_drafts`) gives `signatories_url`, or its
`cap_table:get:draft_set_companion` read says `issue_summary.missing_signatory` is true. A result
from an earlier turn does not count: setting a signatory changes no row, so an old check result
still gives the link. Before you say a set is ready to issue in a turn that has none of these
results for it, read its `cap_table:get:draft_set_companion` once; that read decides. The company
has no signatory for the set's type, so Carta issues nothing. No row change fixes it. Change no
row and ask no approval, then:

1. **With no app, preview the issue once now**, unless this set's issue preview already ran
   ([issue-and-close.md § The preview](issue-and-close.md#the-preview)). Its `signatory` check
   holds Carta's message. Whatever it answers, ask no approval.
2. **Say these words**, led by the set's `set_label` when there are several sets, with each
   `signatory` check's `message` copied word for word, in its quotes, in place of `<message>`.
   With no such check, leave out the "Carta says" sentence:

   > *"Nothing was issued. Carta says: "<message>". A company admin sets the signatory on the
   > Signatories tab in Carta: <signatories_url>. Then ask me to issue the draft set again."*

Take `signatories_url` from this turn's check result or `cap_table:get:draft_set_companion` read.
When neither has one, say "on the Signatories tab in Carta" with no link. Once the user says it is
set, give the review again as [companion-surface.md § The review](companion-surface.md#the-review)
says; its new read and preview decide.

---

## 403

> *"This account can draft but not issue. Have someone with Full access on \<company\> run the
> issue step."*

---

## Errors on any call

| Situation | What to do |
|---|---|
| Company error | Follow *Company errors* in `${CLAUDE_PLUGIN_ROOT}/references/find-the-company.md`. |
| 403, `role_required` or access denied | Say the user's role on this company cannot draft or issue. Do not retry. On the issue preview or apply, use [§ 403](#403). |
| "Nothing was saved" with `Unknown draft field` | For a type this run does not serve (see [§ Resolve `security_type`](../SKILL.md#resolve-security_type)), route to the Drafts UI. Else rename each field as the message says and save again with the same `draft_set_id`. |
| "Draft set not found", or `not_found` on `draft_set_id` | Say its `message`. `details.draft_set_status` `issued`: ask if the user wants to see the securities or start a new set. `partially_issued` or `pending_board_approval`: send the user to the set's board consent in Carta, and start no new set for those holders. No `details`: the set is discarded or the id is wrong. With files at hand, do [companion-surface.md § An existing draft set](companion-surface.md#an-existing-draft-set) step 1 as for files with no set named, as its step 2 says: an open set that matches the files is the set, several are asked as its step 1 says, and with none, build a new set without asking whether to start one (only § 5's questions before the first save come before its save). With no files, call `cap_table:list:draft_sets` with `security_type` once and ask which set. Either way, the reply says the set is gone. |
| "requires security_type" | Send the run's `security_type` for this set and call again once. |
| `unauthenticated` ("The Carta session is not valid") | The Carta sign-in of this chat ended. This is Carta's answer, not a connection check. Say: *"Your Carta session ended. Reconnect Carta (Settings → Connectors, or `/mcp` in Claude Code), then say 'continue'."* Make no other Carta call in this turn. After the user replies, make the same call once more, with the same `draft_set_id` and each `draft_pk` ([hard rule 3](../SKILL.md#hard-rules)): what is saved stays saved. |
| Any other `invalid_argument`, `unknown_param` or `ambiguous` | Carta refused a value you sent, not the run. Fix what its `message`, `field` and `did_you_mean` name; ask the user with `AskUserQuestion` when only they know the value. Then make the same call once more, with the same `draft_set_id` and each `draft_pk` when it has them. Stay on this run. |
| "response too large" on `issuance_init` | Do not change the call to retry. Say Carta could not load it for this company, and send the user to the Drafts page in Carta. |
| "response too large" on `load_drafts` | Call `load_drafts` again as its message says: with `fields` naming only the row keys you need, or with `page` to read whole rows. Then read every page: with `page`, each page up to `pages`; whenever a response has a `next` (a page with `page_note` holds fewer rows than you asked for), send that `next` as `after` with the same `page_size`, until a response has no `next`. The rows of every page together are the set. If the retry is still too large, say Carta could not load the set for this company, and send the user to the Drafts page in Carta. |
