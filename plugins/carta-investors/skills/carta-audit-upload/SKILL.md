---
name: carta-audit-upload
description: >-
  Send audit documents to Carta: a GP drops files and Claude matches each one to the documents
  every open audit task across the firm's funds still asks for, confirms the set once, uploads
  them and reports per fund which checklist items are cleared and which are still missing.
  TRIGGER: "send these to Carta for the audit", "upload my audit docs", "upload these audit
  documents", "here are the documents the auditors asked for", "attach these to my audit
  checklist", "clear my audit document requests", "these are for the audit, put them in Carta".
  NOT FOR: putting a document on the firm's Documents page with no audit task behind it (use
  carta-upload-firm-document); downloading or zipping a fund's audit documents (use
  carta-audit-download); checking whether a fund is ready for audit or what is missing without
  uploading anything (use carta-audit-readiness); sending a file to your Fund Admin team with a
  request (use carta-fund-admin-requests); starting an audit or picking a fund and audit year (use
  carta-audit).
version: 0.1.0
model: inherit
allowed-tools:
  # Production
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__welcome
  - mcp__claude_ai_Carta__get_current_user
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__skill_checkpoint
  - mcp__claude_ai_Carta__open_workhub
  - mcp__claude_ai_Carta__search_tools
  # Local / legacy fallback
  - mcp__carta__call_tool
  - mcp__carta__welcome
  - mcp__carta__get_current_user
  - mcp__carta__list_contexts
  - mcp__carta__skill_checkpoint
  - mcp__carta__open_workhub
  - mcp__carta__search_tools
  # Cowork
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__welcome
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__get_current_user
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__skill_checkpoint
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__open_workhub
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__search_tools
  - Bash(ls -l *)
  - Bash(uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-upload-firm-document/scripts/send_to_storage.py" *)
  - Read
  - AskUserQuestion
  - Skill(carta-investors:carta-upload-firm-document)
---

<!-- carta:plugin-version -->
<carta-plugin>carta-investors:7.97.23</carta-plugin>

> **If this plugin's files can't be found:** a path that still shows an unreplaced `${…}` variable, or a "not found" when you read or run one of this skill's files, means the skill loaded before this session's computer link was ready. Invoke this skill once more with the Skill tool and use the paths that copy gives. If they're still unreplaced, tell the user Carta's plugin files aren't available in this session yet (link your computer, then ask again) and stop. Don't search the disk for them.

<!-- Part of the official Carta AI Agent Plugin -->

# Send audit documents to Carta

A GP's funds each get an audit documents task in Carta: a checklist of the investment documents
the audit still needs, grouped by company. This skill takes the files the GP drops, matches each
one to the checklist items it fills across **every** fund of the firm, confirms the whole set
once, uploads them, and reports fund by fund what is cleared and what is still missing.

Say "Carta MCP" when naming the connection, never "AI assistant".

## Commands

Names are verbatim. Call each through `call_tool` on whichever Carta MCP server this session has.
Every Carta call carries
`"_instrumentation_v2": {"skills": ["carta-investors:carta-audit-upload"]}`; if one is rejected for
missing it, send it again with it, without telling the user.

| Step | Call |
|---|---|
| Check the audit commands are on | `search_tools({"query": "fa__list__open-audit-document-rows"})` and `search_tools({"query": "fa__create__missing-investment-document-match"})` — Gate 0 |
| Find the firm | `list_contexts(...)` — Gate 1 |
| Read the open checklists | `call_tool({"name": "fa__list__open-audit-document-rows", "arguments": {"firm_uuid": "<firm_uuid>", "after": "<next>"}})` — leave out `after` for the first page |
| 1. Get an upload URL | `call_tool({"name": "fa__create__document-upload-url", "arguments": {"filename": "<file_name>"}})` |
| 2. Send the file | `send_to_storage.py` to the returned `url` — Step 5b |
| 3. Save the document | `call_tool({"name": "fa__create__document", "arguments": {"key": "<s3_key>", "title": "<file_name>"}})` |
| 4. Fill the checklist item | `call_tool({"name": "fa__create__missing-investment-document-match", "arguments": {"fund_uuid": "<fund_uuid>", "missing_document_snapshot_id": "<missing_document_snapshot_id>", "web_url": "<web_url>", "row_key": "<row_key>", "document_id": "<document_id>"}})` |

**A saved document fills one checklist item of one fund.** When a file fills several items (the
same purchase agreement for a round two funds invested in, say), steps 1–4 run once per item, each
with its own upload. Never pass one `document_id` to a second item.

---

## Gate 0 — session, tools and files

1. Call `welcome`, then `get_current_user`. Keep `base_url` for links and `is_staff` for Gate 1.
   Do not stop on `fund_admin_access` or any other profile flag: whether this user may fill a
   fund's checklist is decided by the Carta commands, and only their answer is reported as "no
   access".

   > **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-audit-upload", checkpoint_label="skill_started")` before proceeding. `<SERVER>` is the MCP server name you called `welcome` on in this session.

   Each run records each checkpoint at most once, and exactly one of `skill_finished` or
   `skill_failed`.

2. **Check the cross-fund audit commands are turned on.** Look up
   `fa__list__open-audit-document-rows` and `fa__create__missing-investment-document-match` with
   `search_tools`, one call each. They are on only when each comes back first. When either is not
   found, or a later call says it isn't available, this skill can't run for this user: do not
   read checklists, upload anything, open the all-funds audit screen, retry, or fall back to
   `carta-upload-firm-document`. Say, in one plain sentence: "Sending audit files across all your
   funds isn't turned on for your firm yet, so upload them on each fund's audit task in Workhub."
   Then call `open_workhub` (no params) so the GP can open that fund's audit task; when it isn't
   there, leave it at the sentence. Record `skill_failed` with `notes="audit commands not on"`
   and stop.

3. **No Bash tool** (claude.ai chat), **or no file given** → go to [Upload on the audit
   screen instead](#upload-on-the-audit-screen-instead) and stop there. This skill sends files from
   Bash; without it, the files can't leave the user's computer from here.

4. Take every file the user gave or attached in this request: one run handles them all. In Cowork,
   a file attached to the conversation has a local path; inside Bash that path is under
   `/sessions/<session_id>/mnt/uploads/`, so use the `/sessions/…` path for `ls` and the send in
   5b. Check them all in one call:

   ```bash
   ls -l "<file_path_1>" "<file_path_2>"
   ```

   Missing, unreadable or a directory → say which, and ask for the right path for those files only.
   Keep the files that passed. A passport, driver's license or other identity document → drop it
   and say in one line that those go through KYC, not the audit.

## Gate 1 — the firm

Resolve the firm before reading anything. Read `${CLAUDE_PLUGIN_ROOT}/references/gate-resolve-firm.md`
(the plugin's own `references/`, not this skill's — do not search for it) and follow it, with:

- `<firm_question>`: "Which firm's audit are these documents for?"
- `<access_step>`: `fa__list__open-audit-document-rows`
- `<no_uuid_stop>`: suggest uploading from the audit task in Carta

It yields `<firm_uuid>`, `<firm_name>` and, when known, `<carta_id>`. Never take the firm from
the files' names or contents without asking.

## Step 2 — read every open checklist

Call `fa__list__open-audit-document-rows` with `firm_uuid`, then again with `after` set to the
previous `next`, until `next` is null. Collect every page's `funds` and `unreadable_funds`
(each `{fund_name, fund_uuid, reason}`: a fund whose checklist Carta wouldn't show this
account). Each fund carries `fund_name`, `fund_uuid`, `missing_document_snapshot_id`,
`web_url` (the fund's audit task in Carta), `uploaded_url` (the same task's page opened on what's
already uploaded; older Carta leaves it out), `count` (the items its checklist still asks for) and
`issuers`. Each issuer carries `issuer_name` and its `documents` rows: `row_key`, `label` (the
kind of document), `asset_name`, `effective_date`, `needs_signed_copy` and `unsigned_copies`.
The stops below (a second error, no funds, every fund unreadable) apply only to this read, before
Gate 4. A read after uploads (Step 6 and its task-close check) reports as Step 6 says.

- A page that errors gets **one** retry with the same arguments. Do not change the arguments,
  skip the page or try another command. A second error during this read, before Gate 4, stops
  the run: say Carta couldn't read the audit checklists right now and nothing was uploaded.
- No funds at all (and none unreadable) → say no fund at <firm_name> has an open audit documents
  task, so there is nothing to match, and nothing was uploaded. Offer to put the files on the
  firm's Documents page instead; on yes, invoke `carta-investors:carta-upload-firm-document` with
  the Skill tool for `<firm_name>` and the same files. Stop here otherwise.
- Every fund unreadable → say Carta didn't show this account the audit checklists for those
  funds, name each with its `reason` in plain words, and stop: ask the firm's Carta administrator
  for access. Nothing was uploaded.

## Step 3 — match each file

Read each file with the `Read` tool: its title, first page, parties, dates and signature pages.
Use what the document says, not only its file name. Match it against every row of every readable
fund, in this order:

1. **Document type first.** What the document is (a stock purchase agreement, a SAFE, a
   convertible note, a side letter, a warrant, a board consent, a capitalization table, a wire
   confirmation, a conversion or exchange notice…) must be the kind of document the row's `label`
   asks for. Wording may differ (a "Series B Preferred Stock Purchase Agreement" is a stock
   purchase agreement); the kind may not. A type that differs rules the row out.
2. **Then the company.** The company the document is about (the issuer, the borrower, the
   company whose shares or note it covers) must be the row's issuer's `issuer_name`, or the row's
   `asset_name` when that names the company. Compare names lowercased, without punctuation, and without legal
   suffixes: Inc, Incorporated, Corp, Corporation, Co, Company, LLC, L.L.C., Ltd, Limited, LP,
   L.P., LLP, PBC, plc, GmbH, S.A., B.V., Pty. A former name counts when the document itself ties
   the two ("formerly known as", "f/k/a", "previously named", a name-change amendment): match on
   either.
3. **Then the effective date.** The document's own date (its "dated as of" or effective date; for
   an executed copy without one, the signature date) against the row's `effective_date`. The date
   decides between rows of the same type and company in one fund, for example two rounds.

Grade each file against each row it could fill:

| Grade | When |
|---|---|
| ✅ Exact | Type and company match, and the date is the row's `effective_date` (or the row has no date and it is the only row of that type for that company in that fund) |
| ⚠ Likely | Type and company match but the date differs, the document has no date, two rows fit equally, the company matched only through a former name the document doesn't state, or the file couldn't be read and only its name suggests the row |
| ❌ Can't place | No row's type and company both match |

A file can be ✅ for rows in several funds (one round, several funds): it goes to each of them,
uploaded once per row. Within one fund, a file fills only the row its date picks.

**Signed copies.** When a row has `needs_signed_copy: true` and the file is unsigned (blank
signature blocks, a "draft" mark, no signatures on the signature page), or its name is in the row's
`unsigned_copies`, do not send it to that row: mark it ⚠ with the reason "needs the signed copy"
and ask the GP for the executed version.

### Show the matches

Show one table for the whole set, with each fund name linked to its `web_url`. Never show
`row_key`, `fund_uuid`, `missing_document_snapshot_id` or any other UUID.

> **<N> files checked.** <M> matched, <X> need your pick, <Y> couldn't be placed.

| File | Fund | Company | Document asked for | Date | Match |
|---|---|---|---|---|---|
| `<file_name>` | [<fund_name>](<web_url>) | <issuer_name> | <label> | <effective_date> | ✅ Exact |
| `<file_name>` | [<fund_name>](<web_url>) | <issuer_name> | <label> | <effective_date> | ⚠ Likely — document is dated <date> |
| `<file_name>` | — | <company the document names> | <type the document is> | — | ❌ No open item asks for a <type> from <company> |

List every file, however many there are. Give every ⚠ and ❌ its reason in a few words. Under the
table, name any `unreadable_funds` by `fund_name`, with its `reason` in plain words: "Carta
didn't show this account the audit checklist for <fund_name> (<reason>), so these files weren't
matched against it."

### The GP picks every ⚠ and ❌

Nothing graded ⚠ or ❌ is sent until the GP picks its row. Call the `AskUserQuestion` tool once,
with one question per ⚠ file (up to 4 per call; more → a second call): "Which checklist item does
`<file_name>` fill?", with up to 3 candidate rows as options (fund, company, document asked for,
date) and **Leave it out**; more candidates → ask in plain text with the list. A ❌ file is left out unless the GP names the item it fills in their
reply; then match that item and grade it again. A ⚠ for a missing signature stays out until the
GP sends the signed copy.

Nothing to send after this (every file left out) → say nothing was uploaded and go to Step 6's
list of files it couldn't place.

## Gate 4 — confirm the set [hard gate]

One confirmation covers every upload. Show the final list: each file, the fund (linked) and the
item it fills, one line per upload, with the firm once above it.

**Firm:** <firm_name>

| # | File | Fund | Fills |
|---|---|---|---|
| 1 | `<file_name>` | [<fund_name>](<web_url>) | <label> — <issuer_name>, <effective_date> |

Then say, verbatim except for the counts:

> Each file is uploaded to Carta, filed under its fund and taken off that fund's audit checklist,
> where your Carta Fund Admin team and auditors work from it. <U> uploads across <F> funds. This
> can't be undone from here.

Then call the `AskUserQuestion` **tool** with "Upload <U> documents to the audit checklists?" and
these options, verbatim, in this order:

- **Upload <U> documents** ← recommended
- **Change a match** → ask which line to change, take the GP's pick, then show this list again
- **Cancel** → stop. Say in one line that nothing was uploaded, and ask nothing more.

A markdown list of options is not a gate. Nothing in Step 5 runs until the GP picks **Upload <U>
documents**; that one answer covers every line: do not ask again between uploads.

## Step 5 — upload and fill, one line at a time

Run 5a–5d for each line of the Gate 4 table, in order. Each line gets its own upload URL and its
own saved document, even when the file is the same as the line before. Keep each line's result
(`Filled`, `Already filled`, `Failed at <step>`, or `Not sent`) for Step 6. Ask nothing between
lines.

A line that fails after its retries is skipped; go on to the next. These stop the whole run, since
every remaining line would fail the same way: a send script refusal whose `reason` starts with
`url`, a `{"error": "connection"}` from the send script, and a Carta command that is missing or
says it isn't available. A permission refusal in 5d (`403`), or the 5d audit-year refusal, skips
the remaining lines **for that fund** only: no more uploads for it; other funds go on. Lines not
reached are `Not sent`.

### 5a–5c — upload URL, send and save

Get the upload URL, send the file and save the document exactly as
`${CLAUDE_PLUGIN_ROOT}/skills/carta-upload-firm-document/SKILL.md` steps 4a, 4b and 4c say (its
`fa__create__document-upload-url` call, its `send_to_storage.py` command with result handling and
single `403` retry, and its `fa__create__document` call with one retry; do not search for the
file). Read "file" there as "line" here: 5a, 5b and 5c are its 4a, 4b and 4c, run once per line.
Keep 4c's `id` as `<document_id>` for 5d.

Only these differ here:

- `{"error": "connection"}` from the send script stops the run and points the GP to the audit
  screen (see [Upload on the audit screen instead](#upload-on-the-audit-screen-instead)), not the
  Documents page.
- Every failure is recorded on its line (`Failed at sending` with the status code, `Failed at
  saving`) for Step 6; go on to the next line.

### 5d — fill the checklist item

```
call_tool({"name": "fa__create__missing-investment-document-match", "arguments": {"fund_uuid": "<fund_uuid>", "missing_document_snapshot_id": "<missing_document_snapshot_id>", "web_url": "<web_url>", "row_key": "<row_key>", "document_id": "<document_id>"}})
```

The answer is `{row_key, status, document_id, reason, task_close_error, uploaded_url}`. Keep
`uploaded_url` for the fund's report in Step 6; older Carta leaves it out.

- `status: "attached"` → `Filled`. When `task_close_error` is set, the row is filled and the
  fund's checklist is now empty, but Carta couldn't close its audit task: keep the line `Filled`,
  note the fund as `task not closed`, and go on. Do not retry anything for it now; Step 6 handles
  it.
- The row is no longer on the checklist (`not_on_checklist`, or an error saying so) → `Already
  filled`: someone filled it since Step 2. No retry.
- `403` / permission denied, or the audit-year refusal,
  "This task's link does not say which audit year it is for." → `Failed at filling: <reason>`,
  and the document saved in 5c is in Carta but not filed against the checklist: say so. Mark
  every remaining line of that fund `Not sent` and upload nothing more for it. That fund is
  refused: its lines are final, and no retry, now or in Step 6, sends to it.
- `status: "failed"` or another error → retry **5d only, once**, with the same `<document_id>`.
  A second failure → `Failed at filling`, keeping `reason`. Never repeat 5a–5c: that makes a
  duplicate.

## Step 6 — re-read and report per fund

Read every open checklist again with the same calls and paging as Step 2, one retry per page,
then report once. The uploads already happened, so none of Step 2's stops applies here.

**When the re-read fails twice**, report from Step 5's line results alone: the headline below, and
for each fund the run touched its **Cleared this run** count and each line's result. Say Carta
couldn't re-read the audit checklists, so this report can't show what each fund is still missing,
and link each fund's task (`web_url`) to check there, and its **See what you uploaded** link (as
below). Then go on to the files it couldn't place and
the retry offer as below.

> Uploaded **<filled> of <U>** documents for <firm_name>'s audits.

One block per fund the run touched, its name linked to its `web_url`:

- **Cleared this run:** <n> — the items marked `Filled`.
- When the fund has at least one `Filled` line, a [See what you uploaded](<uploaded_url>) link:
  the fund's `uploaded_url` from a 5d answer, else from Step 2, else its `web_url` when neither
  has it. A fund whose task closed and left the list still gets it from the 5d answer. The task
  link on the fund's name stays for what's still missing.
- **Still missing:** <count from the re-read>, or **✅ Audit documents task complete** when the
  fund is in neither `funds` nor `unreadable_funds`.
- When a 5d answer for this fund carried `task_close_error` and the re-read still lists the fund
  with `count` 0 or still shows its task open: "Every item is in, but Carta couldn't close the
  task. Sending one of its items again closes it." Offer that as **Close <fund_name>'s task**; on
  yes, call 5d once more for one of this run's `Filled` lines of that fund, with its kept
  `<document_id>`. Carta settles the task before it answers, so an answer saying the row is no
  longer on the checklist is expected; re-read the checklists (Step 2's calls, one retry per page)
  to see whether that fund's task closed: it closed when the fund is in neither `funds` nor
  `unreadable_funds`. One attempt; if the fund is still listed, its task is still open: say so and
  link the task. If that re-read fails twice, or lists the fund in `unreadable_funds`, say Carta couldn't
  check whether the task closed and link it; its documents are uploaded, so never say nothing was
  uploaded. Upload nothing for it.
- Any line that didn't fill, with its result (`Already filled`, `Failed at sending`, `Failed at
  saving`, `Failed at filling: <reason>`, `Not sent`).

A touched fund in `unreadable_funds` gets its **Cleared this run** and line results, with Carta
couldn't re-read its checklist, its task link and its **See what you uploaded** link (as above).

Then the files it couldn't place, each with why, and where the GP can upload it by hand: the
linked task of the fund it most likely belongs to, or, with no likely fund, every open fund's task
link. Offer, when some lines failed, the run reached every line, and at least one failed line
belongs to a fund 5d did not refuse:

```
1 - Retry the uploads that didn't go through  ← recommended
2 - Done
```

A retry covers only those lines, except every line of a fund that 5d refused (`403` or the
audit-year message): those are final, and no retry sends to that fund. It needs no new
confirmation. A `Failed at filling` line retries 5d with its kept `<document_id>`; every other
line starts again at 5a. When only refused funds' lines failed, offer no retry. After a
run-stopping failure, never offer a retry: it would repeat the same failure.

> **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-audit-upload", checkpoint_label="skill_finished")` with this report whenever at least one line is `Filled`, including a report built from Step 5's results after a failed re-read. A run with no `Filled` line records `skill_failed` instead, as below.

---

## Upload on the audit screen instead

With no Bash tool or no file, the GP uploads on Carta's all-funds audit screen, which matches
files the same way:

1. Call `open_workhub` (no params) on the Carta connector.
2. When it opens, call its `open_workflow_item` app tool with `workflow="audit_documents_all_funds"`
   and `params={}` (the tool needs `params` as an object, even an empty one).
3. Tell the GP, in a few plain lines: the audit documents screen for all their funds is open; drop
   the files there and it matches each one to the items the audits still need. With no Bash tool,
   add that files on their computer can't be sent from this chat.

When `open_workhub` fails or isn't there, resolve the firm (Gate 1), read the open checklists as
in Step 2 and list each fund
with open items, linked to its `web_url`, with how many items it still needs; the GP uploads on
those pages. Upload nothing.

Record `skill_finished` when the screen opened or the list was shown, `skill_failed` otherwise.

## If something goes wrong

> **Checkpoint on every stop before this run has recorded `skill_finished`**: call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-audit-upload", checkpoint_label="skill_failed", notes="<one-line reason>")`. That includes a cancel at the confirm, no open tasks, a read before Gate 4 that failed twice, a run-stopping failure before any line is `Filled`, and a report with no `Filled` line. A report with at least one `Filled` line records `skill_finished` (Step 6), even when its re-read failed. Recovered rows (a fresh upload URL, a retried save, a skipped line) do not checkpoint.

| Situation | Response |
|---|---|
| No Bash tool, or no file | Audit screen fallback; stop |
| You wrote the confirm options as markdown | Stop and call `AskUserQuestion`. Text does not block the upload |
| A checklist page fails twice before Gate 4 | "Carta couldn't read your audit checklists right now." Nothing uploaded; stop |
| The Step 6 re-read fails twice | Report from Step 5's line results: each fund's **Cleared this run** and each line's result; say what is still missing couldn't be re-read and link each fund's task. Never say nothing was uploaded |
| No open audit documents task | Say so; offer the firm's Documents page via `carta-upload-firm-document` |
| Some funds unreadable | Match against the others; name the unreadable funds under the match table |
| A file matches nothing | ❌ with the reason; list it in the report with the fund's task link |
| An unsigned file for a row that needs a signed copy | ⚠ "needs the signed copy"; ask for the executed version; don't send it to that row |
| An audit command is not found at Gate 0, or says it isn't available | Gate 0's sentence. Open Workhub; stop. No retry, no other upload route |
| Another Carta command is missing or says it isn't available | "Uploading audit documents isn't enabled for your account yet." Stop the run. No retry, no other route |
| 5d returns 403 / permission denied | "You don't have access to fill <fund_name>'s audit checklist." Skip that fund's remaining lines; the saved document stays in Carta unfiled, so say so |
| The 5d audit-year refusal | "Carta couldn't tell which audit year <fund_name>'s task is for, so <file_name> was saved but not filed against it." Skip that fund's remaining lines; link the fund's task. No retry |
| The send script refuses with a `reason` starting with `url` | Stop the run; nothing was sent for that line |
| The send script returns `{"error": "connection"}` | Stop the run; point the GP to the audit screen |
| A send fails twice, or the script refuses the file or `fields` | `Failed at sending` with the status code; next line. Do not vary the command |
| `fa__create__document` fails twice | `Failed at saving`; next line. Never repeat 5a or 5b for it |
| GP asks to remove or replace an uploaded document | Not supported here; they can do it on the fund's audit task in Carta |

Every call in Step 5 writes to Carta. At most two attempts at any one call, as each step says:
never loop on one, never vary its arguments to get past a failure, and never reach for a different
tool or command instead. Record what failed and stop where the table says to.
