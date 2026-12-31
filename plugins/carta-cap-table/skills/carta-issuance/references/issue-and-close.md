# Issue and close

The issue with no app, and every terminal message. With `companion` but no app, read this
as soon as `issuance_init` answers ([SKILL.md § The run](../SKILL.md#the-run)); with the app, at a close.

---

## The preview

```
mcp__carta__read_tool({"name": "cap_table__compute__issue_draft_set_preview", "arguments": {
  "company": <corporation_id>, "security_type": "<security_type>",
  "draft_set_id": <draft_set_id>, "version": "<version>"}})
```

Send `"version"` from your last `cap_table:get:draft_set_companion` read: copy it, and leave it
out only when the read has none. A save after the preview makes the plan stale: preview and
confirm again. Option grants: [option-grant-fields.md § The preview](option-grant-fields.md#the-preview).

| Preview | Do |
|---|---|
| `status: draft` | Keep `plan_id` and `summary`. Put in the Issue option's `preview` the `summary`, every `side_effects` label and the `message` of each check whose `state` is not `ok`, word for word. Name each side effect that can't be undone, such as an email to a holder |
| `status: blocked` (no `plan_id`) | A check with `key: signatory`: follow [mutate-recovery.md § Missing signatory](mutate-recovery.md#missing-signatory), and quote each other failed check's `message` word for word. Otherwise quote each `checks[].message` word for word, ask no approval, fix the rows per [mutate-recovery.md](mutate-recovery.md), then check and preview again. *"The draft set is already issued"*, *"An issue of this draft set is in progress"* or *"waits for its board consent"*: issue nothing, and say what it says |
| 403 or `role_required` | [mutate-recovery.md § 403](mutate-recovery.md#403) |

### Say what confirming does

One rule for every type. Keep `issue_summary` from the `cap_table:get:draft_set_companion` read
this review uses, the read before the apply: after the issue Carta counts only the rows left, so a
later read's `issue_summary` never replaces it. Quote its `steps` word for word in the
Issue option's `preview`, numbered when there are several (no `steps`: its `sentence`). When
[mutate-recovery.md § Missing signatory](mutate-recovery.md#missing-signatory) applies, follow it
instead of asking, its one preview included.
On the turn that built the set, the Issue option's `preview` also has the
*What I drafted*, *I assumed* and *Check before issuing* blocks: after the issue, the reply does
not list them again ([§ On success](#on-success)).

---

## Stays a draft

With no app, [companion-surface.md § 8](companion-surface.md#the-review) ends here on a turn that built
a set, issued none and has no open input. **Never write this block before § 8's own steps.** After the
save or the last answer, a `Not yet` to the board approval question included, read each set, then
for each do the first of these that applies:

1. **No signatory** (the read's `missing_signatory`, or a check result's `signatories_url`): Read
   [Missing signatory](mutate-recovery.md#missing-signatory) and run its one preview now. Only that
   preview has the message this block quotes.
2. **Option grants held for the board**: the choice of
   [option-grant-fields.md § The preview](option-grant-fields.md#the-preview), which says if a preview follows.
3. **Else**: the preview and, unless blocked, its Issue question.

The whole reply is then this block, with no text before it. The Issue question's `preview` never
replaces it.

```
**What I drafted**
- <each line>

**I assumed**
- <each line>

**Check before issuing**
- <each line>

<the When you issue lines, laid out as part 1 says; for a set with no signatory, in their place: its Missing signatory words, with their Carta says sentence when that preview has a signatory check>

<each other sentence the turn owes, such as "Saved your N answers.", a blocked check's message, or that Carta can't send a board consent for these grants>

The draft set is still a draft. Nothing is issued yet.

When you are ready, say "issue them".
```

[companion-surface.md § The reply](companion-surface.md#the-reply) part 1 gives each line, and says
when to leave one out. If the turn issued another set, reply as [§ On success](#on-success) says.

---

## Apply the plan

```
mcp__carta__cap_table__mutate__apply_plan({"company": <corporation_id>,
  "plan_id": "<plan_id>", "summary": "<summary, unchanged>"})
```

The named tool only: `call_tool` and `mutate` refuse `apply_plan`. Send the `plan_id` and
`summary` of the **latest** preview the user approved, and no rows. When the apply tool is not
loaded after `ToolSearch`, apply nothing: *"Carta's apply tool isn't available in this chat, so
nothing was issued. Reconnect Carta and ask again."*

| Apply answer | Do |
|---|---|
| `task` comes back | Read the job (below) |
| `plan_stale` or `plan_expired` | The draft set changed, or the plan is too old. Apply nothing; preview again and ask the approval again with the new `summary` |
| `summary_mismatch` | Apply once more with the latest preview's `summary` copied with no change |
| Any other error | Quote its `message`; [mutate-recovery.md § Errors on any call](mutate-recovery.md#errors-on-any-call) |

**Read the job:**

```
mcp__carta__read_tool({"name": "cap_table__get__task", "arguments": {
  "company": <corporation_id>, "task_id": "<task.task_id>"}})
```

Read it again after `poll_after_seconds` until `done` is true, but read the job at most 3 times
in all. The draft set read does not show the job state, so never read the set in its place. Then:

| Job | Do |
|---|---|
| `succeeded` | Issued — [On success](#on-success) |
| `failed` or `partially_failed` | [mutate-recovery.md § Issue job failed](mutate-recovery.md#issue-job-failed) |
| `running` after 3 reads | Say these words: *"The issue is still running in Carta."* Never apply again |
| `not_found` | Another issue held the draft set, so this one started nothing. Preview again: the preview says when the other issue is done |

### On success

After a successful issue, the issued reply is this block, in this order, and no other text:

```
Issued 1 option grant.
<each issued label and its holder>

| <the type's row columns, below> |
|---|
| <one row per issued security> |

<each tax note Closing names>

**What happens next**
<items 1 to 4 below that apply, or the line that nothing is left>
<the Rule 701 step with its link, when issue_result has one>

<the type's § Close line, with its ledger link>
<"<set_label> is still a draft." for each set the turn kept as a draft>
<the § Follow-through lines, each refused or unfiled file, and any other sentence the turn owes, never one on a value you filled>
```

- Each part's words follow the rules below and in [Closing](#closing) and [Follow-through](#follow-through); only this block sets their order.
- The table, the held rows and the close give their values. Never say that you filled, chose or
  assumed one, or why: no *What I drafted*, no *I assumed* or other list of values you filled, no
  "check them", and no *When you issue* line, under any heading. Part 1 or the Issue preview
  already showed them, also a fallback a rule says to tell (a 10-year term).

Read `cap_table:get:draft_set_companion` one time with `issue_id`, the job's `task_id`. Start
with that read's [What issued](#what-issued), then go on as below.

Then **What happens next**, a numbered list. Items 1 and 2 come from the read's `next_steps`,
what is still to do as Carta has it after the issue. When `next_steps` is null (an older Carta),
they come from the `issue_summary` you kept at the review
([§ Say what confirming does](#say-what-confirming-does)), never from the read after the issue.
With neither, write no list and name no gap, such as a signatory you could not read: say only
who Carta notified, as the issue result says, then link the ledger.
With `issue_result.rule_701_disclosure` ([What issued](#what-issued)),
items 1 and 2 happen only after the disclosure, and item 4 offers no signatory reminder and says nothing about one (it still links the ledger). That read's `next_step` is for you: never repeat its words to the user.

1. **Who signs:** with `next_steps`, when its `waiting_for_corresponding_interests` is above 0,
   first give its `corresponding_interest_sentence` as it is: those securities go to sign only
   after that step, so name no signatory for them and offer no reminder for them. Then, only
   when its `awaiting_signature` is above 0: the user
   when `user_signs`, and each of its `signatory_names`, by name. With `issue_summary`, each of
   its `signatory_names`, by name. The user signs from their own Carta tasks only when they are
   a signer (`user_signs`, or with `issue_summary` the signed-in user from `get_current_user` is
   one of its `signatory_names`). When the user signs and another signatory is named too, the
   status stays "Awaiting officer signature" after the user signs until that person signs, and
   that wait never shows in the user's own tasks: name who it waits on. With `issue_summary`, for
   a row with a corresponding interest, give the signing order as [piu-fields.md § What to say
   about a corresponding interest](piu-fields.md#what-to-say-about-a-corresponding-interest) says.
2. **Then the holders:** with `next_steps`, only when its `holders_to_accept` is above 0: that
   many holders still accept, with its `no_email_reason` when set. With `issue_summary`,
   `holders_to_email` holders get an email to accept; with no email, quote the reason the
   `steps` or `sentence` give. Each security shows accepted once its holder does.
3. **Board approval:** for each `issue_result.held` row, write this line, also when `detail`
   already says the row is held: *"\<holder_name\>'s \<quantity\> \<securities\> are not issued.
   They stay drafts until the board approves them."* Then give the `board_approval` step with its
   link ([What issued](#what-issued)). With no `issue_result`, when the kept `issue_summary` has
   `held_for_board_rows` above 0, write the line with that count in place of the holder and
   quantity. Say Carta sent the consent to the board only when you sent
   `publish_board_consent: true` and the preview's `summary` said Carta sends it.
4. **Reminder and ledger:** offer to remind the signatories who have not signed, following
   [§ Follow-through](#follow-through); with `next_steps`, only
   when its `signatory_names` is not empty. Link the ledger, as below.

With `next_steps` and its `waiting_for_corresponding_interests`, `awaiting_signature` and
`holders_to_accept` all at 0, say nothing is left to sign or accept, unless
`issue_result.rule_701_disclosure` holds both, or the set is RSUs with no `issue_result`: then say
the signature requests and holder emails go out once any Rule 701 disclosure is sent or skipped.

Prefer the apply's `meta.web_url` over the ledger link built below.

Render a short table of the reviewed rows, with the type's row columns in the table below, using
`MM/DD/YYYY`. A security's label comes only from
the read's `issue_result`, as What issued says: the apply and the job don't give one per
security, and a guessed grant number is worse than none. The apply's `labels` name the draft set; never show them as security labels.

**Don't read the securities back to confirm the issue.** A `succeeded` job *is* the
confirmation: report the job's own result.

| Type | Row columns | Ledger `VIEW_URL_PATH` |
|---|---|---|
| Certificate | Stakeholder · Share class · Quantity · Issue date | `certificates/list/<CORP_ID>/` |
| Option grant | Stakeholder · Plan · Option type · Quantity · Exercise price · Issue date | `options/list/<CORP_ID>/` |
| PIU | Holder · Unit class · Quantity · Threshold value · Issue date | `options/piu/list/<CORP_ID>/` |
| Convertible note | Holder · Principal · Issue date | `debt/list/<CORP_ID>/` |
| RSA | Holder · Quantity · Issue date | `options/rsa/list/<CORP_ID>/` |
| Warrant | Holder · Quantity · Issue date | `warrants/list/<CORP_ID>/` |
| RSU | Holder · Quantity · Issue date | `options/list/rsus/<CORP_ID>/` |
| SAR | Holder · Quantity · Issue date | `options/list/sars/<CORP_ID>/` |
| CBU | Holder · Quantity · Issue date | `options/list/cbus/<CORP_ID>/` |

Link to the ledger at `<BASE_URL>/<VIEW_URL_PATH>`, where `BASE_URL` is the host recorded in
[Step 2](engine.md#step-2--command-names-and-base_url) and `VIEW_URL_PATH` is the type's row above.
Every close has this link, also when an issued row has its own `url`.
**Never invent a different path, and never hardcode a host** such as `app.carta.com`: a demo
or test issuance links into the environment it wrote to. Name a plan in plain text, not as a
second link. Then close per [Closing](#closing).

---

## Closing

At a terminal state, lead with a one-line domain summary — company, count, type, and for an
issue, the issue date in long form (`Month D, YYYY`).

The template is in the type's fields file, § Close (other-types.md for the six others).

Link each ledger name: link text *\<company\>'s … ledger*, href `\<BASE_URL\>/\<VIEW_URL_PATH\>`.

After the issued line, add the type's tax notes, one line each: the 83(b) note for a US early
exercise grant ([option-grant-fields.md § Tax note](option-grant-fields.md#tax-note)), for
certificates with vesting and the UK SH01 note ([certificate-fields.md § Tax
notes](certificate-fields.md#tax-notes)), and the protective 83(b) note for PIUs
([piu-fields.md § Tax note](piu-fields.md#tax-note)). RSAs: [other-types.md](other-types.md).

To **correct** or cancel an issued security afterward, that's
`carta-manage-securities`.

## Say what is live after every write

If you saved drafts without issuing any set and inputs remain open,
[companion-surface.md § 6](companion-surface.md#the-reply) and [§ 7](companion-surface.md#7-answers)
give the entire reply. Otherwise cover these points, even if another set needs answers:

- **What changed in Carta.** For example: "Saved 3 option grant drafts" or "Issued 3 option grants".
- **What is still a draft.** After a save only, say one time "Nothing is issued yet."
- **Who Carta notified, after an issue only.** Name only the people in the issue result, in the
  read's `next_steps` ([§ On success](#on-success)), or in the `issue_summary` kept from the read
  before the issue.
  After a save, Carta has notified nobody: say nothing about notifications, except in the *When you
  issue* line.
- **The next step, after a save only.** Where the issuance app shows, tell the user to issue
  in the app with the button [companion-surface.md § The review](companion-surface.md#the-review)
  names. With no app, say `When you are ready, say "issue them".` (a build turn with no item asks
  [companion-surface.md § 8](companion-surface.md#8-issue)'s Issue question first).

## What issued

From `issue_result`: quote its `detail` word for word ("Issued 1 option grant."), then each `issued` row's `label` and `holder_name`.
`board_approval` for `held` rows: `create_consent` (create consent), `view_consent` (view consent),
`ask_board_admin` (only a board admin can create it). `rule_701_disclosure`: nothing goes out to sign
or accept until an admin sends or skips it. Where the app shows, it displays each step; elsewhere link
its `url`. Without `issue_result`, state `status` only.

## Follow-through

Close as the skill does and say where files went: *"the N source files are in Issuance documents"*
(adding *"and corporate documents"* if any was filed as `Document`). For each set with a one-holder
file whose last `draft_set_attachments` ran after any `document_set_id` save and any `edited_in_drafts`
Documents change: add *"Each holder's own document is on their grant."* (all rows) or
*"<holders>'s own document is on their grant."* (subset); otherwise omit.

On a card host, render `view_remote_inline(name="cap_table:view:draft_set_card", corporation_id=..., card="suggestions")` with 2–3 `items` (`{id, title}`) below (else one line naming them). A tap is only a chat message; act on it:
- **Remind <signer> to sign** (when [§ On success](#on-success) step 4 offers it): preview `cap_table:compute:signatory_reminder_preview` with `company`, `security_type` and `draft_set_id` (send its `thread_id` on any rework), show the `summary` and each email side effect for approval, then call `cap_table__mutate__apply_plan` with `company`, `plan_id` and the unchanged `summary`. On `status: applied` (`labels` holds the reminded signatory names): "Sent <labels> a reminder in Carta." On `plan_stale` or `plan_expired`: preview again and ask again. With no apply tool: send nothing and say so. On a blocked preview, quote each failed check's `message` and ask no approval.
- **Show the updated cap table**: `cap_table_chart(corporation_id)`.
- **Draft emails**: one draft per new holder via email draft tool (never send; if none, write in chat).

While the issue result has `rule_701_disclosure` ([§ What issued](#what-issued)), offer no card:
only one line offering to show the updated cap table.

Later turns: [§ Later turns](#later-turns).

## Later turns

`cap_table:list:securities` shows per-security status. To remind holders: preview
`cap_table:compute:acceptance_reminders_preview` with issued security IDs, drop blocked IDs (say why),
re-preview, then `cap_table:mutate:apply_plan` once confirmed.
