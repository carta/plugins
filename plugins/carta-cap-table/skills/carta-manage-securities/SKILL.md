---
name: carta-manage-securities
description: >-
  Edit, cancel, transfer or buy back (repurchase) an issued security, previewed first: fix,
  correct, amend, partly cancel, uncancel or undo the termination of a certificate, option
  grant, SAFE, note, RSU, RSA, SAR, CBU, PIU or warrant; record an option or warrant exercise;
  change post-termination exercise periods; open, change or cancel an exercise window; approve
  or reject exercise requests; complete a linked PIU's pending request; enter an RSA's payment;
  enter an outside 409A or board-set FMV; settle RSUs; cancel a pending exercise; attach signed
  files to an issued security. Also shows
  securities in an app. For a departure (stop vesting, cancel unvested equity), use
  carta-terminate-stakeholder. Not for a holder who exercises their own options (admins record
  one here). For a one-line fact about a holder's grants, use carta-cap-table.
when_to_use: >-
  Use when asked to change a security already on the cap table, often to match the signed
  documents: "fix the dates to match the paperwork", "I need to fix something on ES-12", "buy back
  the founder's unvested shares", "attach the signed copy to ES-12", "open an exercise window so
  Jane can exercise until 06/30/2027"; or
  to see them: "show ES-54", "open Jane Doe's option grants table". A grant whose holder is
  already terminated in Carta can get a new exercise period here. "I want to exercise my
  options", from a holder, is not this skill. Not for issuing new equity (carta-issuance), an
  equity plan or its pool (carta-equity-plans), or a share class's settings
  (carta-share-classes).
owner: carta-cap-table maintainers
model: inherit
allowed-tools:
  - AskUserQuestion
  - Read
  - ToolSearch
  - mcp__carta__read_tool
  - mcp__carta__welcome
  - mcp__carta__list_accounts
  - mcp__carta__get_current_user
  - mcp__carta__view_remote
  - mcp__carta__view_remote_panel
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__welcome
  - mcp__claude_ai_Carta__list_accounts
  - mcp__claude_ai_Carta__get_current_user
  - mcp__claude_ai_Carta__view_remote
  - mcp__claude_ai_Carta__view_remote_panel
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__welcome
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_accounts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__get_current_user
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__view_remote
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__view_remote_panel
  - mcp__visualize__show_widget
---

<!-- carta:plugin-version -->
<carta-plugin>carta-cap-table:6.138.54</carta-plugin>

# Manage securities

Edit, cancel, partly cancel, uncancel, transfer or buy back an issued security, undo its termination, record an
option or warrant exercise, change post-termination exercise periods, open, change or cancel an exercise window,
approve or reject an exercise request, enter an RSA's payment details, enter a 409A done outside
Carta, cancel a pending exercise, or settle vested RSU units.
Carta checks each change in a
**preview** and saves it as a plan; nothing changes until the user approves and you apply it. To
issue new equity, use `carta-issuance`. This skill is not for a departure: when someone left and
the user wants to stop their vesting, cancel their unvested equity or set exercise deadlines, that
is a termination. Say so, send the user to `carta-terminate-stakeholder`, and do not
cancel their securities one by one here. A grant whose holder is already terminated in Carta can
get a new exercise period here.

Send `_instrumentation_v2: {"surface": "<surface>"}` with every Carta tool call, as a parameter
of the tool next to `name` and `arguments`, never in `arguments`. `<surface>` is the closest of
`chat`, `cowork`, `code-terminal`, `code-desktop`, `code-remote`, `excel`, `sdk-cli`,
`sdk-typescript` and `sdk-python`, else `other`. Run no shell command for this or any other
`_instrumentation_v2` field: send `session_id` only when your system prompt already shows it.

## Actions

| The user wants to | Preview `name` |
|---|---|
| Edit fields | `cap_table__compute__modify_securities_preview` |
| Cancel a whole security | `cap_table__compute__cancel_security_preview` |
| Cancel 2 or more certificates, RSAs or PIUs with one date and reason | `cap_table__compute__cancel_certificates_preview` |
| Cancel part of an option grant or CBU | `cap_table__compute__partial_cancel_security_preview` |
| Reverse a cancellation | `cap_table__compute__reverse_cancel_security_preview` |
| Undo a termination | `cap_table__compute__undo_termination_preview` |
| Transfer shares, an RSA or a PIU | `cap_table__compute__transfer_security_preview` |
| Transfer a warrant or a convertible note | `cap_table__compute__transfer_other_security_preview` |
| Buy back shares, an RSA or a PIU | `cap_table__compute__repurchase_security_preview` |
| Record a cash or net option exercise | `cap_table__compute__record_exercise_preview` |
| Enter a 409A done outside Carta, or an FMV the board set (US company) | `cap_table__compute__add_409a_valuation_preview` |
| Exercise a warrant | `cap_table__compute__exercise_warrant_preview` |
| Change post-termination exercise periods | `cap_table__compute__change_exercise_window_preview` |
| Open an exercise window | `cap_table__compute__add_option_exercise_window_preview` |
| Change an exercise window | `cap_table__compute__edit_option_exercise_window_preview` |
| Cancel an exercise window | `cap_table__compute__cancel_option_exercise_window_preview` |
| Approve an exercise request | `cap_table__compute__approve_exercise_request_preview` |
| Reject an exercise request | `cap_table__compute__reject_exercise_request_preview` |
| Complete a pending repurchase request | `cap_table__compute__complete_repurchase_request_preview` |
| Complete a pending termination request | `cap_table__compute__complete_termination_request_preview` |
| Enter an RSA's payment details | `cap_table__compute__record_rsa_payment_preview` |
| Cancel a pending exercise of a grant, RSU or CBU | `cap_table__compute__cancel_pending_exercise_preview` |
| Settle vested units of an RSU | `cap_table__compute__settle_rsu_preview` |

The inputs of the transfer, buyback, exercise, exercise request, RSA payment, 409A entry, pending exercise cancel and RSU settlement previews are in
[references/transfer-buyback-exercise.md](references/transfer-buyback-exercise.md). Read it also
before you answer for a forfeiture, which is a buyback or a cancel, so you ask which one in one
`AskUserQuestion`; and for an RSU settlement that withholds units for tax, which you ask about
before the bootstrap. The inputs of the exercise period change are in [references/exercise-periods.md](references/exercise-periods.md).
An exercise window is not a post-termination exercise period: read
[references/exercise-windows.md](references/exercise-windows.md) to tell them apart and for the window inputs.
A cancel, buyback or request of a PIU linked to a PIU at another company follows [§ Linked PIUs](#linked-pius).

Run only the actions in this table. An edit can add signed files to one security, as
[change-flow.md § Documents](references/change-flow.md#documents) says. Any other document change,
such as a replaced or removed stock purchase agreement, is not one of them: make no bootstrap, no
preview and no upload. The bootstrap can offer other
actions, such as a CBU settlement: make no preview for them, and never find their tools with
`search_tools`. Say in one line that this skill does not make that change and that it is made in
the Carta web app, and offer the fields the bootstrap marks `eligible`. Then stop.

`security_type` is one of `certificate`, `option_grant`, `convertible_note`, `rsu`, `rsa`, `sar`,
`cbu`, `piu` or `warrant`. The action narrows it: a transfer or buyback of shares is
`certificate`, `rsa` or `piu`, a warrant or note transfer is `warrant` or `convertible_note`, a
recorded exercise is `option_grant`, a cancel of 2 or more securities is `certificate`, `rsa` or `piu`, a warrant exercise is `warrant`, an RSA payment is `rsa`, an
RSU settlement is `rsu`, an
exercise period change is `option_grant`, `rsu`, `sar` or `cbu`, and a cancel of a pending exercise is
`option_grant`, `rsu` or `cbu`. Offer only those types for that action. Take it from the
user's words first: "RSU" or "restricted stock unit" is
`rsu`, "RSA" or "restricted stock award" is `rsa`, "SAR", "UAR" or "stock appreciation right" is
`sar`, "CBU", "cash bonus unit" or "phantom equity" is `cbu`, "PIU", "profits interest" or
"incentive unit" is `piu`, "warrant" is `warrant`, and "certificate", "share certificate" or
"stock certificate" is `certificate`, and so are "shares" or "stock" when they name the security
itself (as in "ES-123 (Shares)"), never as a count ("100 shares") or inside another type's name
("stock option", "restricted stock unit"). "Units" alone is not a type word. A singular type word gives
the type of only the label after it: in "certificate CS-1 and ES-12", ES-12 gets its type from
its prefix. A plural type word gives the type of every label in the list after it: in "RSUs
RSU-01 and ES-228", both are `rsu`. With no
type word, a `CN-` or `SAFE-` label is a `convertible_note`, an `RSU-` label is an `rsu`, a `PIU-`
label is a `piu`, a `SAR-` or `UAR-` label is a `sar`, a `CBU-` label is a `cbu` and an `ES-` label
is an `option_grant`. A prefix is only a first guess, not a type the user named: `CBU-3` starts as
`cbu`. Other types share these prefixes: `ES-` (RSU, SAR, CBU, certificate), `SAR-` (CBU), `UAR-`
(PIU, CBU) and `CBU-` (PIU, certificate). When the type came only from a prefix and the bootstrap answers
`not_found`, ask once which type it is, with the types listed for that prefix, then call the
bootstrap again with that type. For a prefix with no other types listed (`CN-`, `SAFE-`, `RSU-`,
`PIU-`), or when the user named the type, quote the `not_found` and stop: never offer the type its `did_you_mean` names.
When neither a type word nor one of these prefixes gives the type (for example `CC-5`, or only a
holder), ask once with `AskUserQuestion`. Never guess. For "units", offer `certificate` (an LLC's
common or preferred units), `piu`, `cbu` and `rsu`. Send only the type the user picks, also after a
`not_found`: never try the other types.

## Gates

**Required inputs**: the security (label, id or holder), the exercise request, the exercise
window or the 409A's values, and the action. Carta finds the company, and when to ask for it, as [§ Calls](#calls) says. Each
action's own inputs are in [§ Flow](#flow) step 3. Ask only for what is missing. With no
security named, show the table of the type, as [§ Show securities](#show-securities) says,
except for a 409A entry, which has no security.

**AI computation**: Carta computes every before and after value in the preview; you do only
the arithmetic named here. For an edit, you choose only the `reason` and write the note from the user's words, and you show both.
For a buyback priced per share, you work out `cost` as
[transfer-buyback-exercise.md § Buy back](references/transfer-buyback-exercise.md#buy-back-shares-an-rsa-or-a-piu)
says. For a new last day to exercise, you count the exercise period in days as
[exercise-periods.md § Last day to exercise](references/exercise-periods.md#last-day-to-exercise)
says. You pick no other value.

**Confirmation**: see [Hard rule 1](#hard-rules).

## Hard rules

1. **Preview, then approval, then apply.** Never apply without the user's approval of the
   **latest** preview. Apply only the `plan_id` of the latest preview.
2. **Ids only.** Previews take security ids, never labels. Get each id from the bootstrap, or from
   `cap_table__get__security` / `cap_table__list__securities`. Never send a label to a preview.
3. **The server decides.** Offer only actions, securities and fields the bootstrap marks as
   available, selectable or eligible. For anything else, quote its `why_not.message`. A
   `single_security_only` field still changes, one security per change
   ([change-flow.md § Several securities](references/change-flow.md#several-securities)). An action
   whose section makes no bootstrap, such as the exercise requests and
   [transfer-buyback-exercise.md § Enter a 409A valuation](references/transfer-buyback-exercise.md#enter-a-409a-valuation),
   follows the rules of its section instead.
4. **Quote Carta's messages word for word**: blockers, failed checks and errors.
5. **Follow the result.** When a result has `next_step` or `how_to_reply`, do what it says.
   Render the Change page app only as
   [change-flow.md § The Change page app](references/change-flow.md#the-change-page-app) says.
   Post a Carta link only from a `cap_table__get__*_link` result. Skip any other step that opens
   a Carta page in a browser or posts its link, also when `how_to_reply` says to share
   a page link. Never build a Carta URL.
6. **No shell, no local files.** Never call Bash, and write no files. The one exception is the file upload in
   [transfer-buyback-exercise.md § Agreements](references/transfer-buyback-exercise.md#agreements) for a transfer, an exercise or
   added documents, after the user gave the file. Read this skill's references with `Read`, never with a Bash `grep`, `sed` or
   `cat`. When the host saves a large result to a file, read that file with `Read`. Take today's date from the bootstrap's
   `today`. It is the date in the company's `time_zone`, so it can be one day before or after the date on your clock: use it as it
   is, and never check it.
7. **Never hand this skill to a background agent.** It needs the user at each approval.
8. **Plain words.** No ids in the text. Show dates as `MM/DD/YYYY`. Show each amount with the
   currency Carta returns for its security, never a bare number, and never add amounts in
   different currencies. Give a one-line reason for each value you chose, and the full text of
   a legend that changes.

## Calls

Pick the Carta server first. One server: use it. More than one: the name gives the
environment. `carta` and `claude_ai_Carta` are production; `carta_<env>` and
`claude_ai_Carta_<Env>` are `<env>`. For a UUID prefix or another name that gives no environment,
run the `select:` below with that prefix and call its `get_current_user` alone, before
`list_accounts` or any read. Different environments: use the one the request names, or ask
which, once. Never move to production silently. Same environment only: use the connector, a
UUID or `claude_ai_` prefix (either connector if two), not `carta`, `carta_<env>` or
`plugin_…`, because the apps load no data through those. Say nothing about this pick. A server
switch reruns the `select:` and `get_current_user` under the new prefix.

Load the Carta tools in one `ToolSearch` before the first Carta call
(`select:mcp__carta__read_tool,mcp__carta__list_accounts,mcp__carta__get_current_user,mcp__carta__view_remote_panel`).
`mcp__carta__` is a placeholder: use the prefix you picked. The names
after the prefix do not change. Zero matches on the `mcp__carta__` names means the wrong prefix,
not a lost connection: run the `select:` again with the prefix you picked. A
host with no app lists no `view_remote_panel`: that is not a connection failure. The apply tool is
often deferred: load it with `ToolSearch` (`+apply_plan`) before the approval. The keys are `name`
and `arguments`.

| Step | Tool | `name` |
|---|---|---|
| Bootstrap | `read_tool` | `cap_table__get__security_change_bootstrap` |
| Exercise requests | `read_tool` | `cap_table__list__company_exercise_requests` |
| Pending repurchase requests | `read_tool` | `cap_table__list__pending_repurchase_requests` |
| Pending termination requests | `read_tool` | `cap_table__list__pending_termination_requests` |
| Exercise windows | `read_tool` | `cap_table__list__option_exercise_windows` |
| Preview | `read_tool` | the preview in [§ Actions](#actions) |
| Change page app | `view_remote_panel` | `cap_table:view:change_page` |
| Securities table app | `view_remote_panel` | `cap_table:view:securities` |
| Security details app | `view_remote_panel` | `cap_table:view:security` |
| Apply | the **named** `cap_table__mutate__apply_plan` tool | — |
| Job | `read_tool` | `cap_table__get__task` |

The company: follow `${CLAUDE_PLUGIN_ROOT}/references/find-the-company.md` (the plugin's own
`references/`, not this skill's; read it by that path, do not search for it). Its § Reads applies, never the `list_accounts` of its § Writes: the approval names the company Carta found. The first read
(the bootstrap, the exercise requests, the pending requests, the windows or a securities read) sends the id or name the user gave
as `company`, or no `company`. Each later read, preview and apply sends that read's
`meta.company.id`; the approval question names `meta.company.name`, or the company `label` the
user picked when that name is empty. With neither, call `list_accounts` once and take the `name`
of the row whose `id` is `corporation_pk:<meta.company.id>`. With no name, ask the user to name
the company, and ask no approval.

With no Carta tool, stop: *"I can't reach Carta. Connect Carta in your connector settings, then try again."*

## Show securities

Show securities in an app, not in a table in the chat:

- **A list** ("list the option grants", "show Kira's option grants"): one `view_remote_panel`
  with `name: cap_table:view:securities` and params `corporation_id` (the `company`), `type` (a
  `security_type` from [§ Actions](#actions), such as `option_grant` or `certificate`) and only
  the other filters the user named: `status`, `holder` (a list), `label` (a list) and `linked`
  (`true` for "which PIUs are linked"; only for `certificate`, `rsa` and `piu`). The table
  shows one type at a time. When the user named no type, ask which one in one `AskUserQuestion`,
  then render that type. For another type, render again.
- **One security** ("show me ES-54", "what are the terms of ES-54", "something looks wrong on
  ES-54, show me first"): one `view_remote_panel` with `name: cap_table:view:security`, params
  `corporation_id` and `security` (its label or id), and `type` only when the label matches more
  than one type.
- **A change with no security named** ("I want to update an option grant"): render the table
  of that type as **A list** says, then ask in your last message, in one line, which security to
  change and what to change on it: *"Acme Corp's option grants are open beside the chat (if you don't
  see them, select their card in the chat). Which one do you want to change, and what should
  change?"* The table is the list to pick from: make no
  bootstrap and no `AskUserQuestion` with securities to pick. When the user names a security
  ("update ES-9"), go to [§ Flow](#flow) step 1 with it. Only then does the Change page app open.

The app opens in the side panel by itself, or shows a card in the chat that opens it there. It
reads the rows itself, pages them, and opens a security's details from its label: read nothing
first. The one exception: the app takes only a numeric company id. With no id from the user or
from an earlier read, first read with the `company` the user gave (or none):
`cap_table__list__securities` with `type` and `size: 1` for a list, `cap_table__get__security`
with `security` for one. Send its `meta.company.id` as `corporation_id`. Keep the chat to one line, such as *"Acme Corp's option grants are open beside the chat (if you
don't see them, select their card in the chat)."*
Render no app for a read that only finds an id for a preview. Never call the bootstrap to show
securities: send it only the securities the user wants to change.

There is no app as
[change-flow.md § The Change page app](references/change-flow.md#the-change-page-app) says (no
`view_remote_panel`, or `_terminal_fallback`). Then read `cap_table__list__securities` for the
`type` the user named, asked as above when they named none, or `cap_table__get__security` for one
security, and show one table in the chat.

**What a status waits for.** When the user asks why a security is not accepted yet, or a reply
names its acceptance status, say what that status waits for, in the same words for every type:

- **Awaiting officer signature:** the company's signatories must sign, by name when Carta names
  them. When the user is one of them, they sign from their own Carta tasks. When another
  signatory is named too, the status stays "Awaiting officer signature" after the user signs
  until that person signs, and that wait never shows in the user's own tasks: name who it waits on.
- **Awaiting holder, witness, spouse or cosigner signature:** that person must sign. The holder
  accepts from the email Carta sent them.
- **Accepted:** nothing is left to sign.

## Linked PIUs

A PIU can be linked to a PIU at another company (a corresponding interest: a ManCo PIU and its
OpCo PIU). A security read gives the link in `linked_security`, or null.

- **Cancel or buy back a linked PIU.** Make one preview, on the PIU the user named. Carta acts on
  the linked PIU too, and its `summary` says how in a sentence about the linked PIU. Show that
  sentence of the `summary` word for word with the preview, also under a cancel's table, and name
  the other company in the approval. Never make a second preview for the linked PIU. When it stays
  as it is, never offer to edit, cancel or buy back the linked PIU by hand to match. A reverse
  cancel and an undo termination reverse the linked PIU too.
  - **Cancel:** Carta cancels both PIUs in one transaction, so do not read the linked PIU back
    after the apply. When the user cannot change the other company, Carta refuses the whole
    cancel: the preview comes back blocked. Quote its message and say nothing was canceled. A
    cancel never leaves a request for the other company's admin.
  - **Buy back:** a linked PIU is bought back only offline: no money moves in Carta. When the
    user asks for a bank payment, say so, and never give the `repurchase_link` page, which
    refuses a linked PIU. The sentence says the linked PIU is bought back too (and names any
    balance PIU there), stays as it is and why, or waits as a request for an admin of the other
    company (when the user cannot change that company).
- **Complete a pending request.** At the company that holds the linked PIU, read
  `cap_table__list__pending_repurchase_requests` or `cap_table__list__pending_termination_requests`.
  Show each row (its PIU, quantity, date and, for a buyback, cost), then make one preview per
  request the user picks, with `company` and `request_id` (the row's `id`) only. Skip a row with
  `is_stale: true`: say it would change nothing. Show the preview's `summary` word for word, then
  follow [§ Flow](#flow) steps 6 to 8. Only company editors and HR admins of that company can
  complete a request.

## Flow

1. **Bootstrap.**
   - **An exercise request:** read the requests instead
     ([transfer-buyback-exercise.md § Exercise requests](references/transfer-buyback-exercise.md#exercise-requests)).
   - **A pending repurchase or termination request:** read the requests instead
     ([§ Linked PIUs](#linked-pius)).
   - **An exercise window:** read the windows instead
     ([exercise-windows.md](references/exercise-windows.md)).
   - **An RSU settlement that withholds units for tax:** no bootstrap before the answer: follow
     [transfer-buyback-exercise.md § Settle an RSU](references/transfer-buyback-exercise.md#settle-an-rsu).
   - **A 409A entry:** no security, no bootstrap and no table: follow
     [transfer-buyback-exercise.md § Enter a 409A valuation](references/transfer-buyback-exercise.md#enter-a-409a-valuation).
   - **No security and no holder named:** show the table first as
     [§ Show securities](#show-securities) says.
   - **A security or a holder named:** call the bootstrap once per change and type (twice only for the label retry in [§ Actions](#actions)), after any earlier apply, with `company`, `security_type` and `label` (a list), `security` (ids) or `holder` (the name exactly as the user wrote it).
     When the user names a holder and no labels or ids, send `holder` straight to the bootstrap — do not call `cap_table__list__securities` first to find their labels or ids — except to reverse a cancellation or undo a termination (below).
     Send only the securities the user named, never every security of a list, unless the user named a group for an exercise period change ([exercise-periods.md § Inputs](references/exercise-periods.md#inputs)).
     To reverse a cancellation or undo a termination, send `label` or `security`: `holder` finds only securities held now.
   - **An edit:** always send `look_first: true` on the first type's bootstrap, so the Change page opens before the first preview. With no field named, bootstrap each type first, then ask which field in one `AskUserQuestion`, with one question for each type, also for a broad request such as "fix something on ES-12" ([change-flow.md § Open the page first](references/change-flow.md#open-the-page-first)), never in text.
     When an edit spans several types with one reason, bootstrap every type before calling `modify_securities_preview` (`look_first: true` on the first type only), then send all rows together in one preview with `changes` — never preview one type alone before bootstrapping the rest.

   Which preview takes this bootstrap's `thread_id` is in step 4.
2. **Read the bootstrap.**
   - `blockers`: for `hard_stop`, quote `message` and `fix`, then stop. Ask about each
     `needs_decision`. Say each `informational` once.
   - `sections.actions`: an action with `available: false` cannot run. The `preview` value
     `preview_<name>` is the `cap_table__compute__<name>_preview` call.
   - `sections.securities`: never offer a row with `selectable: false`. When the user named a
     person and 2+ rows are selectable, ask which ones in one `AskUserQuestion`.
3. **Collect the inputs** for the action. Use the user's words; ask only for what is missing,
   once, in one `AskUserQuestion` with up to 4 questions, merged with step 1's field question when
   it is open too. Ask no second round of inputs: any input that is still missing goes to the
   preview, which names it as a blocker. The one exception is the cancel reason: its first card
   is in this round, and its next cards, or the card asked again after a typed answer, come after
   it, as the **Cancel** input below says. The type question comes before the bootstrap
   ([§ Actions](#actions)), never in this round. When the request has several changes, start the first question with the split
   sentence in [§ Several changes](#several-changes). Edits of several securities with one reason
   are one change, also when the types are different. Do not say the split sentence for them. Send dates as `YYYY-MM-DD`. Turn a relative date ("last Friday") into a date from
   the bootstrap's `today`, and show it; an exercise window takes dates only as
   [exercise-windows.md § Inputs](references/exercise-windows.md#inputs) says. Every preview takes
   `company`. The modify, cancel, cancel of many, partial cancel, reverse cancel, undo termination,
   `transfer_other_security_preview`, `change_exercise_window_preview` and
   `cancel_pending_exercise_preview` previews also take
   `security_type`, the same as the
   bootstrap that found the security. The other previews refuse it. A preview with `changes` sends
   `security_type` in each item instead.
   - **Edit:** `securities` (a list of ids; the other previews take `security`), or `changes` for
     securities with different values or of several types
     ([change-flow.md § Several securities](references/change-flow.md#several-securities)).
     Send the new values in `fields`, each under the field's `name` from the bootstrap. A `threshold_value`
     with no type follows [field-contract.md § Threshold pair](references/field-contract.md#rules-users-trip-on)
     in this round, before the preview. The field formats and rules are in
     [references/field-contract.md](references/field-contract.md); fields, reason, note, Rule 144 and the Change
     page in [references/change-flow.md](references/change-flow.md); files in [change-flow.md § Documents](references/change-flow.md#documents).
   - **Cancel:** `security`, `cancel_date` (not in the future) and `cancel_reason`, and the optional `cancel_amount` (the realized
     value: the cash the company got from the cancel, a decimal string with no currency sign) and `notes`. Carta Web's cancel form
     asks for all four, so when the user did not give the realized value or the notes, ask for each in the input round, before the
     first cancel preview. Give each question two options, `None` and one that asks the user to type the value: `AskUserQuestion`
     refuses a question with one option, and the user never sees it. This holds when the user gave every required input: a cancel
     goes to the preview only once the user has given or declined both. When the questions would be more than 4, ask for the
     realized value and the notes in one question. Required inputs (`cancel_date`, `cancel_reason`, `return_shares`) come first.
     When the user gave no date, ask for `cancel_date` with the first option `Today (<the bootstrap's today>)`, and send the
     bootstrap's `today` when the user picks or types today; never call Bash for the date.
     Send `relationship` when the reason is `Relationship change`. For a certificate, RSA or PIU from an equity plan, ask whether the shares go back
     to the plan pool (`return_shares`). When the user says the security was recorded wrong (the wrong type, the wrong plan, or it should not exist),
     send `Clerical error`. With the preview table (step 5), say that the company's total cash raised then excludes this security's cash paid. When
     the type or the plan was wrong, also say there that the correct security is a new issue, made with `carta-issuance`. Never swap a refused reason
     for another. Only when Carta refuses `Clerical error`, read all of `change-flow.md` with `Read` and follow its
     [§ Recorded in error](references/change-flow.md#recorded-in-error). The reasons are the bootstrap's `fields.cancel_reason` options, the list that
     the Carta cancel form shows for the security. Offer and send no other reason. Before you ask for it, read
     `${CLAUDE_PLUGIN_ROOT}/references/pick-from-carta-list.md` (the plugin's own `references/`,
     not this skill's; do not search for it) and ask as it says: each reason is its own option,
     labelled as Carta spells it; never merge reasons into one option or ask the user to type
     one; never leave a reason out: with more than 4 reasons, a card shows 3 of them and a
     **More reasons** option that opens the next card (3 and **More reasons** again while more
     than 4 are left, else all that are left); send a typed answer only when it names one listed
     reason, else ask again. When the bootstrap has no
     `fields.cancel_reason`, send the reason that the user gives: the preview names the reasons
     that the security takes.
   - **Cancel 2 or more certificates, RSAs or PIUs:** the cancel inputs above, with `securities`
     (a list of up to 20 ids, all of one `security_type`) in place of `security`. They share one
     `cancel_date`, `cancel_reason`, `cancel_amount`, `notes` and `return_shares`. For more than 20, or for
     different dates or reasons, make one preview per group, each its own approval, as
     [§ Several changes](#several-changes) says.
   - **Partial cancel:** `security`, `effective_date` and `quantity`. The last tranches go first.
   - **Reverse cancel:** `security` and `reason`. `notes` is required when the reason is
     `Other - describe below`.
   - **Undo termination:** `security` only.
   - **Transfer, buy back, record an option or warrant exercise, an exercise request, an RSA
     payment, a 409A entry, a pending exercise to cancel, or an RSU settlement:** see
     [references/transfer-buyback-exercise.md](references/transfer-buyback-exercise.md).
   - **Change exercise periods:** see [references/exercise-periods.md](references/exercise-periods.md).
   - **Open, change or cancel an exercise window:** see
     [references/exercise-windows.md](references/exercise-windows.md).
4. **Preview.** Every change goes through the preview in [§ Actions](#actions). Send the bootstrap's
   `thread_id` only to `modify_securities_preview`. Every other preview sends no `thread_id` on
   its first call, then the `thread_id` its own preview returned. A rework is one new preview on
   the same thread. That holds after the cap table changed under a preview too (the page says
   so, or apply answers `plan_stale`): preview again with the same `thread_id`, never a new
   bootstrap, so the page shows the next revision.
   `status: blocked` (no `plan_id`): quote each failed check, ask for the fix, ask no approval.
5. **Show the preview.** For an edit, render the Change page app when
   [change-flow.md § The Change page app](references/change-flow.md#the-change-page-app) says so.
   While the app shows the edit's thread, keep the chat to one line: the count, the fields, the
   reason, any problem, the full text of a legend that changes, and each side effect that cannot
   be undone, such as an email to a holder. Else show a table with the header
   `| Security | Field | Before | After |`
   (for a partial cancel, the tranches; for an exercise period change, the preview's `grants`; for
   the actions in transfer-buyback-exercise.md, the preview's `summary` word for word).

   **Where the preview goes.** Put the table in the `preview` of the **Apply** option in step 7, never in the question and never as text before the question: the host shows text
   between tool calls only as a one-line summary, so the user never sees a table there. Never put
   the table in the option's `description`. While the Change page app shows the edit's thread,
   that `preview` holds the one line above instead (the app has no **Apply**). When step 7 shows
   the approval card, put the table in your last message, after `view_remote`. With no app, the
   chat is the only place that shows the change. Post no link to the Change page.
6. **List the side effects.** Show every `side_effects` label with the table, before the approval.
   Name each one that cannot be undone, such as an email to a holder.
7. **Approval.** For an edit, when the email side effect counts more emails than holders, first ask **"Send these N
   emails?"** as [change-flow.md § Several securities](references/change-flow.md#several-securities)
   **Emails** says, also before the approval question or an approval card. An **Apply** sent
   before the answer waits for it: on **"Send"**, apply that plan when
   its `plan_id` is still the latest preview's; on **"No emails"**, the new preview is a new
   revision, so ask for the approval of that revision. Then ask one `AskUserQuestion`: **"Apply
   this change on <company name>?"** (for an edit, name the latest preview's `revision`: **"Apply
   this change on <company name> (revision N)?"**), with the company name of [§ Calls](#calls),
   options **"Apply"** (first) and **"Not now"**. When it is the first question
   of several changes, the split sentence of [§ Several changes](#several-changes) comes first
   and the approval after it, never the other way round: *"These are two changes, an edit of
   certificate PA-24 and a cancel of option grant ES-220. I'll apply them one at a time, starting
   with PA-24. Apply this change on Acme Corp (revision 1)?"*
   The Apply option's `preview` holds what step 5's **Where the preview goes** says. When
   `how_to_reply` names an approval card and no Change page app shows the thread, show that card
   with `view_remote` instead.

   On "Not now", apply nothing and say so.
8. **Apply.** Call the named `cap_table__mutate__apply_plan` tool with `company`, the latest
   `plan_id` and its `summary` unchanged. If `ToolSearch` found no apply tool, apply nothing:
   *"Carta's apply tool isn't available in this chat, so nothing was changed. Reconnect Carta
   and ask again."*
   - A `task` comes back: read `cap_table__get__task` until `done` is true, at most 3 times.
     Then say the job is still running in Carta.
   - An error, or a task that ends `failed` or `partially_failed`: follow
     [§ Error Handling](#error-handling).
   - When this chat showed a securities table or security details app before the change, show it
     again after the apply with the same `view_remote_panel` call: an open app does not refresh
     by itself. Never say it may show old values until the user refreshes.

## Error Handling

Quote Carta's `message` word for word in each case ([Hard rule 4](#hard-rules)).

| Situation | What to do |
|---|---|
| Company error | Follow *Company errors* in `${CLAUDE_PLUGIN_ROOT}/references/find-the-company.md`. |
| 403, `role_required` or access denied | Say the user's role on this company cannot make this change. Do not retry. |
| `scope_required` | Ask the user to grant access as its `fix` says. Call again only after they confirm. |
| `workflow_unavailable` | Say to make this change in the Carta web app. Stop. Do not retry. |
| `out_of_scope` | Say the user's access does not reach these securities or their plan. Stop. Do not retry. |
| `not_found` on `thread_id` | Preview again with no `thread_id`. That opens a new thread: render the Change page app again with the new `thread_id`. With no app, show the new preview in the chat as [§ Flow](#flow) step 5 says. |
| `not_found` on `security` or `securities` | Call the bootstrap again to get the ids. Never guess an id. |
| `not_found` on `recipients[N].stakeholder` | Say this person is not a stakeholder of the company. End your last message with: *"Add <name> as a stakeholder in Carta first. If <name> is already there, send me the name or email as Carta shows it."* |
| `invalid_argument` on a file key | Never write a key. Upload the file as [transfer-buyback-exercise.md § Agreements](references/transfer-buyback-exercise.md#agreements) says, then preview again once. |
| Bootstrap `not_found` on `label` | Make sure `label` is a list, one label per item. Then follow [§ Actions](#actions). |
| Bootstrap "Unknown field in `fields`" | `fields` picks bootstrap sections, not the fields to edit. Leave it out. |
| Preview `unknown_param` or `reason_why` too long | Do what its `fix` says (for example `notes` → `note`, `reason_why` at most 140 characters), then preview again once. |
| `invalid_argument` | Do what its `fix` says (for example, get ids from the bootstrap, or send `changes` alone). Ask the user only for a value that only the user knows, such as a quantity, a date or a name. Never pick a value yourself. Then preview again once. |
| `summary_mismatch` | Call the apply tool again once, with the `summary` of the latest preview copied with no change. |
| `too_large` on `security` | Split the securities into parts of the size Carta's `message` names, one change per part ([change-flow.md § Several securities](references/change-flow.md#several-securities) step 4). |
| `too_large`: "The response is larger than the token budget" | Read again with fewer securities or fewer `fields`. |
| `throttled` | Say Carta is busy. Wait, then call again once. If it fails again, stop. |
| `cap_table_updating` on apply | Say Carta is processing this record. Wait a minute, then call the apply tool again once with the same `plan_id` and `summary`. If it fails again, stop. |
| `internal_error` on apply | Call the apply tool again once with the same `plan_id` and `summary`: a plan applies only once, and a second call returns the stored result. If it fails again, say Carta has a temporary problem and the change may or may not have been applied. Read the securities before any new preview. |
| `internal_error` on a read or preview | Follow the error's `fix`. If it has no `fix`, call again once. If it fails again, say Carta has a temporary problem. Stop. |
| `plan_stale`: "The cap table changed after the preview." | Say a security changed in Carta after the preview. Preview again on the same `thread_id`, then ask for approval of the new preview as [§ Flow](#flow) step 7 says. |
| `plan_stale`: "Revision N of this preview replaced this plan." | A newer preview on the thread replaced this plan. Apply nothing. Show the summary of revision N, then apply its `plan_id` only after the user approves it. If you do not hold revision N's `plan_id` and `summary`, preview again on the same `thread_id` and ask for approval of that preview as [§ Flow](#flow) step 7 says. |
| `plan_expired` | Preview again on the same `thread_id`, then ask for approval again as [§ Flow](#flow) step 7 says. |
| Task `failed` or `partially_failed` | Name each security that did not change and quote its row `error`. Do not apply the same plan again. Offer a new preview of only those securities, after the user fixes what the error names. |

## Several changes

One approval applies one change: one action and one reason. An edit can change securities of
several types, each with its own values, in one preview with `changes`, up to
`limits.max_securities` securities
([change-flow.md § Several securities](references/change-flow.md#several-securities)). A cancel
of certificates, RSAs or PIUs of one type with one date and reason is one change of up to 20
securities. Other cancels,
partial cancels, reverse cancels, undone terminations, transfers, buybacks, RSA payments, RSU settlements and option
and warrant exercises take one security each, and an approval, a rejection or a cancel of a pending
exercise one exercise request. An exercise
period change takes grants of one type, up to the cap in
[exercise-periods.md § Inputs](references/exercise-periods.md#inputs). An exercise window change
takes one window. Different
reasons are separate changes. Run each change as its own pass through steps 1 to 8, and say the
split first, with the type of each security: *"These are two changes, an edit of certificate CS-1
and a cancel of option grant ES-12. I'll apply them one at a time, starting with CS-1."* Put this
sentence at the start of the run's first `AskUserQuestion` question, whatever that question asks
(a missing input, a type or the approval), or of your message when there is no question: text
before a tool call is hidden, so a split said there does not count. Say it also when a bootstrap
or a preview blocks one of the changes, before the block: *"These are two changes, a transfer of
certificate PA-24 and a transfer of certificate CS-24. CS-24 can't be transferred: ..."*. Each pass
has its own bootstrap and its own thread, as [§ Flow](#flow) step 4 says, never an earlier
pass's. Each exercise request is its own pass too, from the same list. On "Not now" for one
change, ask in one `AskUserQuestion` whether to go on with the next change.

## Closing

End the run with one short message and nothing after it. It never names the reason given for the
change (such as *Clerical error*), your note for it or the audit log: the preview, the Change page
and Carta show them. A security's own notes field gets a before → after bullet like any other field.
It never repeats the request or what Carta reported, nor offers more. It has only these parts:

- One line: what was done and on which company. For several changes, start with their count,
  such as *"Two changes on Acme Corp: 1 applied, 1 not applied."*
- One bullet per security that changed: label, field, before → after. For a transfer, buyback
  or exercise: label, what happened and the quantity, for example `CS-12 · 100 shares
  transferred to the Smith Family Trust`. For an exercise period change: label, termination
  reason, before → after, for example `ES-12 · Voluntary termination 3 months → 12 months`. For an
  exercise window: its name and dates, before → after, or canceled, for example `Q4 2026 exercise
  window · 10/01/2026–12/31/2026 → 10/01/2026–01/31/2027`. For an exercise request: the holder, the grant label
  and approved, rejected or canceled. For an RSA payment: label and the payment date, for example
  `RSA-3 · payment recorded on 03/02/2026`. For a 409A entry: its effective date and each class's
  FMV, for example `409A · effective 12/01/2026 · Common USD 1.25`.
- One bullet per change that was not applied.
- One line only for something that cannot be undone or is still running, such as an email to a
  holder, a job still in progress, or the material events a 409A entry deleted when its summary
  named them.

```
2 option grants updated on Acme Corp.
- ES-218 · Board approval date 08/01/2022 → 06/15/2024
- ES-219 · Board approval date 08/01/2022 → 06/15/2024
```
