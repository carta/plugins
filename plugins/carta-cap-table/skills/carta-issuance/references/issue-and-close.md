# Issue and close

The issue with no app, and every terminal message. Read this when
[companion-surface.md § 8](companion-surface.md#the-review)'s *Elsewhere* previews and applies the
issue, or at a close.

`mcp__carta__` below is the same placeholder it is everywhere else — substitute the session's
real Carta prefix ([engine.md Step
2](engine.md#step-2--command-names-and-base_url)).

---

## The preview

```
mcp__carta__read_tool({"name": "cap_table__compute__issue_draft_set_preview", "arguments": {
  "company": <corporation_id>, "security_type": "<security_type>",
  "draft_set_id": <draft_set_id>, "version": <version>}})
```

Send `"version"` from your last `cap_table:get:draft_set_companion` read: copy it, and leave it
out only when the read has none. A save after the preview makes the plan stale: preview and
confirm again.

Add `"publish_board_consent": true` only on option grants, and only when the user asked Carta to
create the board consent and send it to the board. Without it, grants that need board approval
stay drafts until a board consent approves them, and the preview's `summary` says so.

| Preview | Do |
|---|---|
| `status: draft` | Keep `plan_id` and `summary`. Put in the confirm's review the `summary`, every `side_effects` label and the `message` of each check whose `state` is not `ok`, word for word. Name each side effect that can't be undone, such as an email to a holder |
| `status: blocked` (no `plan_id`) | A check with `key: signatory`: follow [mutate-recovery.md § Missing signatory](mutate-recovery.md#missing-signatory), and quote each other failed check's `message` word for word. Otherwise quote each `checks[].message` word for word, ask no approval, fix the rows per [mutate-recovery.md](mutate-recovery.md), then check and preview again. *"The draft set is already issued"*, *"An issue of this draft set is in progress"* or *"waits for its board consent"*: issue nothing, and say what it says |
| 403 or `role_required` | [mutate-recovery.md § 403](mutate-recovery.md#403) |

### Say what confirming does

One rule for every type. Keep `issue_summary` from the `cap_table:get:draft_set_companion` read
this review uses, the read before the apply: after the issue Carta counts only the rows left, so a
later read's `issue_summary` never replaces it. Quote its `steps` word for word in the
confirm's review, numbered when there are several (no `steps`: its `sentence`). When
[mutate-recovery.md § Missing signatory](mutate-recovery.md#missing-signatory) applies, follow it
instead of asking.

---

## Apply the plan

```
mcp__carta__cap_table__mutate__apply_plan({"company": <corporation_id>,
  "plan_id": "<plan_id>", "summary": "<summary, unchanged>"})
```

The named tool only: `call_tool` and `mutate` refuse `apply_plan`. Send the `plan_id` and
`summary` of the **latest** preview the user approved, and no rows. When `ToolSearch` found no
apply tool, apply nothing: *"Carta's apply tool isn't available in this chat, so nothing was
issued. Reconnect Carta and ask again."*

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

Call it again after `poll_after_seconds` until `done` is true, at most 3 times. The draft set read
does not show the job state, so never read the set in its place. Then:

| Job | Do |
|---|---|
| `succeeded` | Issued — [On success](#on-success) |
| `failed` or `partially_failed` | [mutate-recovery.md § Issue job failed](mutate-recovery.md#issue-job-failed) |
| `running` after 3 reads | Say these words: *"The issue is still running in Carta."* Never apply again |
| `not_found` | Another issue held the draft set, so this one started nothing. Preview again: the preview says when the other issue is done |

Keep `draft_set_id` and each `draft_pk` for any later save (SKILL.md hard rule 3).

### On success

Read `cap_table:get:draft_set_companion` one time with `issue_id`, the job's `task_id`. Start
with that read's [What issued](companion-surface.md#what-issued), then go on as below.

Then **What happens next**, a numbered list. Items 1 and 2 come from the read's `next_steps`,
what is still to do as Carta has it after the issue. When `next_steps` is null (an older Carta),
they come from the `issue_summary` you kept at the review
([§ Say what confirming does](#say-what-confirming-does)), never from the read after the issue.
With neither, write no list and name no gap, such as a signatory you could not read: say only
who Carta notified, as the issue result says, then link the ledger.
With `issue_result.rule_701_disclosure` ([What issued](companion-surface.md#what-issued)),
items 1 and 2 happen only after the disclosure, and item 4 offers no signatory reminder.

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
3. **Board approval:** when `held_for_board_rows` is above 0, those rows are drafts held for a
   board consent, not issued: say so, and say Carta sent the consent to the board only when you
   sent `publish_board_consent: true`.
4. **Reminder and ledger:** offer `cap_table:mutate:signatory_reminder` to email the signatories
   who have not signed; with `next_steps`, only when its `signatory_names` is not empty. It answers
   `not_issued_from_page` when the set was not issued from its page: then point to the remind
   action on the type's ledger. Link the ledger, as below.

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
confirmation, and there is no read that would add to it —
the only per-security lookups are `cap_table__get__piu`, `cap_table__get__certificate` and
`cap_table__get__option_grant`, each of which needs a label or id you don't have. They are
**single-security** lookups: `corporation_id` **plus exactly one** of `label` or
`security_id`, and neither (or both) is rejected with *"Provide exactly one of security_id or
label"*. None of them is a lister, and there is no PIU lister at all — the only listers are
`cap_table__list__certificates` and `cap_table__list__grants`, both `search=<holder name>`.
So a read-back for a PIU has nowhere to go; report the job's own result instead. And never
lift a command name out of a log or a tool-name dump: the name resolves, the arguments don't,
and the failed call is the only thing the user sees for it.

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
**Never invent a different path** — `corporations/<corporation_id>/equity/options/` looks
plausible and is not a real route. **Never hardcode a host either:** a demo or test issuance
linked to `app.carta.com` sends the admin to a production company that doesn't hold the
securities they just issued. There is no verified URL for a specific plan's detail page, so
name the plan in plain text, not as a second link. Then close per [Closing](#closing).

## Cleanup unexpected draft rows

Extra or duplicate rows surfaced by `load_drafts` on resume:
[resume-flow.md § Cleanup unexpected draft rows](resume-flow.md#cleanup-unexpected-draft-rows).

---

## Closing

At a terminal state, lead with a one-line domain summary — company, count, type, and for an
issue, the issue date in long form (`Month D, YYYY`).

| State | Template |
|---|---|
| Issued, certificate | *"N \<share class\> certificates issued on \<company\> — \<issue date\>. Open \<company\>'s securities ledger in Carta — link text *\<company\>'s securities ledger*, href `\<BASE_URL\>/\<VIEW_URL_PATH\>` — to see the new certificates."* |
| Issued, grant (uniform) | *"N \<so_type\> option grants issued on \<company\> — \<issue date\>. Open \<company\>'s securities ledger in Carta — link text *\<company\>'s securities ledger*, href `\<BASE_URL\>/\<VIEW_URL_PATH\>` — to see the new grants, or find them under the \<plan name\> plan."* |
| Issued, grant (mixed) | as above, but *"N option grants (X ISOs, Y NSOs) issued on …"* |
| Issued, PIU | *"N \<unit class\> profits interest units issued on \<company\> — \<issue date\>. Open \<company\>'s profits interest ledger in Carta — link text *\<company\>'s profits interest ledger*, href `\<BASE_URL\>/\<VIEW_URL_PATH\>` — to see the new units."* |

After the issued line, add the type's tax notes, one line each: the 83(b) note for a US early
exercise grant ([option-grant-fields.md § Tax note](option-grant-fields.md#tax-note)), for
certificates with vesting and the UK SH01 note ([certificate-fields.md § Tax
notes](certificate-fields.md#tax-notes)), and the protective 83(b) note for PIUs
([piu-fields.md § Tax note](piu-fields.md#tax-note)). RSAs: [other-types.md](other-types.md).

Every link above builds on `BASE_URL` — the `base_url` from `get_current_user`, recorded in
[Step 2](engine.md#step-2--command-names-and-base_url) — so a demo, sandbox or
test session links into the environment it actually wrote to.

To **correct** or cancel an issued security afterward, that's
`carta-manage-securities`.

## Say what is live after every write

After each save or issue, tell the user in plain words:

- **What changed in Carta.** For example: "Saved 3 option grant drafts" or "Issued 3 option grants".
- **What is still a draft.** A draft is not on the cap table. After a save only, say "Nothing is
  issued yet.", except in the reply of [companion-surface.md § 6](companion-surface.md#the-reply):
  there its part 3 says where.
- **Who Carta notified, after an issue only.** Name only the people in the issue result, in the
  read's `next_steps` ([§ On success](#on-success)), or in the `issue_summary` kept from the read
  before the issue.
  After a save, Carta has notified nobody: say nothing about notifications, except the *When you
  issue* line of [companion-surface.md § The reply](companion-surface.md#the-reply), which says
  who Issue will notify.
- **The next step, after a save only.** Where the issuance app shows, tell the user to issue
  in the app with the button [companion-surface.md § The review](companion-surface.md#the-review)
  names. With no app, say one line: `When you are ready, say "issue
  them".` The [confirmation gate](../SKILL.md#hard-rules) still applies.
