---
name: carta-share-classes
description: >-
  See and change a company's share classes in this chat: list classes with their settings and
  authorized shares left, create or change a class (name, prefix, authorized shares, seniority,
  preferences, dividends), add an incorporation document with its share classes (an amended
  incorporation document or the first one), and list, remove or link unlinked authorized shares, each with a
  preview and one approval. Says when Carta does a request only on its site, such as converting a
  certificate. Use when an admin says "create a Series B Preferred class", "increase authorized
  common to 20,000,000", "rename Class B", "add our amended and restated charter", "we closed a
  Series B, here's the new COI", "remove the unlinked authorized shares", "can we delete the
  Series Seed-2 class".
when_to_use: >-
  Use for the share classes themselves: "list our share classes", "par value of our common",
  "authorized common shares left", "change the liquidation preference of Series A", "upload our
  articles of association", "clean up authorized shares with no document", "convert CS-12 to
  Series A Preferred" (this skill says it cannot). Not for ownership or fully diluted shares by
  class, a rights and preferences summary, or options left in the pool (carta-cap-table);
  reports, exports or the liquidation seniority stack (carta-reporting); rounds, round prices or
  a class's investors (carta-round-history); issuing certificates or a running issuance
  (carta-issuance); an equity plan or its pool (carta-equity-plans); a limited admin of a class
  (carta-company-users).
version: 0.1.0
model: inherit
allowed-tools:
  - mcp__carta__read_tool
  - mcp__carta__list_accounts
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__list_accounts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_accounts
  - ToolSearch
  - AskUserQuestion
  - Read
  - Skill(carta-cap-table:carta-cap-table)
  - Skill(carta-cap-table:carta-reporting)
  - Skill(carta-cap-table:carta-round-history)
  - Skill(carta-cap-table:carta-issuance)
  - Skill(carta-cap-table:carta-equity-plans)
  - Skill(carta-cap-table:carta-company-users)
---

<!-- carta:plugin-version -->
<carta-plugin>carta-cap-table:6.138.43</carta-plugin>

<!-- Part of the official Carta AI Agent Plugin -->

# Share classes

Read a company's share classes, create a class, change one, add an incorporation document with its
share classes (a new board approval date, or the company's first document), and list, remove or
link unlinked authorized shares. Carta checks each change in a **preview**; nothing changes until
the user approves it and you apply it. This chat cannot delete a class (give the user what Carta
says) or convert holdings to another class.

Carta MCP calls below are written as `read_tool(...)`: make them on whichever Carta connector is present (`mcp__carta__…`, `mcp__claude_ai_Carta__…` or its UUID form). Command names use `__` as the separator. Reads and previews are `read_tool` calls. Applying a plan is the one write, and it is a **named tool**, `cap_table__mutate__apply_plan` on that same connector, never a `call_tool` command: Carta refuses `call_tool` for it. Load the Carta tools with one `ToolSearch` (query `read_tool list_accounts`) before the first call. The apply tool is often deferred: load it with `ToolSearch(query: "+apply_plan")` before you ask the approval question.

Send `_instrumentation_v2: {"surface": "<surface>"}` with every Carta tool call, as a parameter
of the tool next to `name` and `arguments`, never in `arguments`. `<surface>` is the closest of
`chat`, `cowork`, `code-terminal`, `code-desktop`, `code-remote`, `excel`, `sdk-cli`,
`sdk-typescript` and `sdk-python`, else `other`. Run no shell command for this or any other
`_instrumentation_v2` field: send `session_id` only when your system prompt already shows it.

## Rules that hold for every turn

- **Load the voice rules once.** Invoke `Skill(carta-cap-table:carta-cap-table)` once per conversation, before your first answer.
- **Preview, approval, apply.** Reads and previews write nothing. The only write is `cap_table__mutate__apply_plan`, after the user picks the action in the approval question. Free text, or an answer to another question, is not a yes, and the host's own approval prompt never replaces that question. One approval covers one apply, of the latest preview only. Uploading the user's document with `cap_table__mutate__upload_url` and its shell command saves only the file, not a change to the cap table: do it before the preview, with no approval question.
- **Never guess a value.** When the user did not give a value that the change needs, ask with `AskUserQuestion`. Never pick a name, prefix, share count, price or date yourself. The terms an incorporation document's read gives are not picks, nor is the date step 6 of [§ Incorporation document](#incorporation-document) sends.
- **The company's own word for its document.** The document read, the version preview and the unlinked list's `summary` give `incorporation_document_word`, the company's name for its incorporation document ("Incorporation document", "Articles of association", "Operating agreement"). Say that word, in lower case mid-sentence, wherever you name the document, even when the user said "charter" or "COI": never "charter", "certificate of incorporation" or another word for it. Before one of those answers, say "the document" or its file name. This covers file names too: never say a file name that has "charter" in it; call that file "the document" until the read gives the word, and still send its real name in `filename`.
- **Plain words.** Name the classes and the company. Never show an id, a field name or a command name. Say each setting as [references/share-class-fields.md](references/share-class-fields.md) says.
- **Quote Carta word for word**: the checks and the summary of a preview, and the text of a link read. An error can name a command or a field: say its problem in plain words.
- **A command that is not there is a stop, not a retry.** Use only the commands in [§ Actions](#actions). Never try another command name.
- **No conversion here.** When the user wants to move a certificate or other holding to another class, say *"This chat cannot convert holdings to another share class. You can do it in Carta."* Send no preview.
- **`Read` only** this skill's reference file, the plugin's file named in [§ Calls](#calls), the document file the user gave, or a result the host saved to a file. Read them with `Read`. The upload is the only shell command: never `ls`, `test`, `stat`, `file`, `grep`, `sed` or `cat` a file. Read the user's document whole, with no `pages`: a page range needs a PDF renderer the host may not have. Only when `Read` refuses it for its length, read it in ranges of at most 20 `pages`. When that fails too, say the document could not be read here and stop; for a blank count only (step 5 of the document flow), treat the count as any other blank term instead. Never fetch a document from a link (`WebFetch` or any other way): some file hosts are blocked.
- **Hand off what this skill does not own.** Ownership, outstanding or fully diluted shares by class, a rights and preferences summary, or the options left in the pool: `Skill(carta-cap-table:carta-cap-table)`. A report of many rows, an export, or the liquidation seniority stack: `Skill(carta-cap-table:carta-reporting)`. Financing rounds, round prices or the investors in a class: `Skill(carta-cap-table:carta-round-history)`. Issuing certificates, or a fix inside a running issuance: `Skill(carta-cap-table:carta-issuance)`. An equity plan or its option pool: `Skill(carta-cap-table:carta-equity-plans)`. A limited admin of a class: `Skill(carta-cap-table:carta-company-users)`.

## Actions

| The user wants to | `read_tool` `name` |
|---|---|
| See the classes and their settings | `cap_table__list__share_classes` |
| See one class again after a change | `cap_table__get__share_class` |
| Know how many authorized shares are left in a class | `cap_table__get__certificate_share_classes` |
| Create a class | `cap_table__compute__create_share_class_preview` |
| Change a class | `cap_table__compute__update_share_class_preview` |
| Delete a class | `cap_table__get__share_class_delete_support` |
| Add an incorporation document with its share classes: a new board approval date (an amended incorporation document), the company's first document, or the document of unlinked authorized shares | [§ Incorporation document](#incorporation-document): `cap_table__mutate__upload_url`, `cap_table__compute__start_share_class_document_read`, `cap_table__get__share_class_document_read`, `cap_table__compute__create_share_class_version_preview` |
| See authorized shares with no document (unlinked) | `cap_table__list__unlinked_authorized_shares` |
| Remove unlinked authorized shares | `cap_table__compute__remove_unlinked_authorized_shares_preview` |
| Follow an applied change that is still running | `cap_table__get__task` |

## Calls

The company: follow `${CLAUDE_PLUGIN_ROOT}/references/find-the-company.md` (the plugin's own `references/`, not this skill's; read it by that path, do not search for it). The first read sends the id or name the user gave as `company`. Every later call sends that read's `meta.company.id` as `company`. Take the company name from that first read's `meta.company.name`: a read that gets an id can give an empty name.

```
read_tool({"name": "cap_table__list__share_classes",
           "arguments": {"company": "<company name or id>"}})
```

When `next` is set, send it as `after` until it is null. Each row has the class `id`: the previews take it as `share_class_id`.

```
read_tool({"name": "cap_table__compute__create_share_class_preview",
           "arguments": {"company": <company>, "name": "<name>", "prefix": "<prefix>", "stock_type": "<Common or Preferred>", "authorized_quantity": "<shares>"}})
```

```
read_tool({"name": "cap_table__compute__update_share_class_preview",
           "arguments": {"company": <company>, "share_class_id": <share_class_id>, "authorized_quantity": "<new total>"}})
```

Send only the settings the user gave, as [references/share-class-fields.md](references/share-class-fields.md) says. The delete support read, the left-in-class read and the unlinked list take only `company`.

## Flow

1. **Read the classes** with `cap_table__list__share_classes`, before each answer and each change.
2. **Answer a question and stop.** For one fact, such as "the par value of our common", give only that fact. For more, show `| Class | Prefix | Type | Authorized | Par value | Votes |`, and add a column only for a setting the user asks about. Show money with its currency. For a setting the reads do not show ([references/share-class-fields.md](references/share-class-fields.md#settings-the-reads-do-not-show)), say Carta's read does not show it, and never guess it.
   - **Authorized shares left:** read `cap_table__get__certificate_share_classes` and give only the class's `available`, as Carta's number. Never subtract the outstanding shares from the authorized shares yourself, and do not show the outstanding shares or a difference: Carta already takes out the option pool and the warrants. A class that this read does not list has no available count: say so.
3. **Delete.** Read `cap_table__get__share_class_delete_support`. Give its `in_carta` text word for word. Send no preview. **An incorporation document** or **unlinked authorized shares:** follow their sections below.
4. **Collect the inputs.** Use the user's words. Ask only for what is missing, with up to 4 questions in one `AskUserQuestion`.
   - **Create:** the name, prefix, stock type and authorized shares; for Preferred stock also the original issue price and the seniority. Send other settings only when the user gives them: Carta keeps its defaults for the rest, and the summary lists them.
   - **Change:** the class, from the list. When more than one class matches (such as two common classes), ask which one. Send only the settings that change.
   - **Authorized shares** are the new total, not an amount to add. When the user gives an amount to add or take away ("add 1M"), take the current total from the list, calculate the new total, and show both totals in the approval question.
   - **Seniority** in words ("senior to Series A", "rank with Series A"): work out the number as the reference's *Seniority* says. Never change the seniority of another class unless the user asks.
   - **Board approval date:** send the date the user names. When the user names none, send none: Carta uses the latest date that has the class (for a create, the latest date). A date Carta does not have is a new incorporation document: [§ Incorporation document](#incorporation-document).
5. **Preview.** When `status` is `blocked` (no `plan_id`), quote each check with `state: fail` word for word, and ask no approval. Ask what to change, with the quoted checks in that question. Never send the same preview again unchanged. On an error, do as [§ Errors](#errors) says.
6. **Ask for approval.** One `AskUserQuestion` call for one class, that names the action, the class and the company, such as **"Change Common at Acme Robotics?"**, with two options: **"Create class"** or **"Change class"** first, then **"Not now"**. Put the preview's `summary` word for word, each `side_effects` label and each check with `state: warn` in the `preview` field of the first option, never in its `description` (one short line) and never as text before the question. When the user named no date, add one line there: the date the change applies at, from the summary. On **"Not now"**, apply nothing and say that nothing changed.
7. **Apply.** Call the named tool with the latest preview's `plan_id` and its `summary` unchanged:

   ```
   cap_table__mutate__apply_plan({"company": <company>, "plan_id": "<plan_id>", "summary": <the preview's summary, unchanged>})
   ```

   If `ToolSearch` found no apply tool, apply nothing and never fall back to `call_tool`: say "Carta's apply tool isn't available in this chat, so nothing was changed. Reconnect Carta and ask again."
   When the result has a `task`, read `cap_table__get__task` with `company` and its `task_id` at once. While `done` is false, read it again: at most 3 reads, with no shell command to wait. Then say the change is still running. When it ends `failed`, `partially_failed` or `canceled`, quote its `error`, and never apply the plan again.
8. **Read back.** Read the class with `cap_table__get__share_class` (`company`, `share_class_id`) and show each changed setting as Carta has it now. A new class: read the list again. For a setting that the reads do not show (step 2), give it from the applied `summary`.

Do one class at a time, steps 4 to 8, in the order the user gave: one preview and one approval for each class. Preview the next class only after the user answered the approval of the one before and its apply is done, since an applied change can make a later plan stale. Never put the approvals of two classes in one `AskUserQuestion` call.

## Incorporation document

A new board approval date (an amended incorporation document, a new series) and a company's first document are one flow: the document with every share class as of its date, in one preview. Read the classes first ([§ Flow](#flow) step 1): that read gives the company. The document read gives the company's word for the document, which you say from then on.

1. **The file.** Take the document the user gave (a PDF in the chat, or a path). With none, ask for it in plain text and stop. One document per preview.
2. **Upload.** `read_tool` `cap_table__mutate__upload_url` with `corporation_id` and the file's `filename`. Send the file in one shell command, and run no other: never check, list, type or time the file in a shell first. That command is its `upload_command` with the file's path for `<path>`. With no `upload_command`, put every item of `fields` first with `--form-string`, then `Content-Type` with the file's real type, from its extension (`.pdf` is `application/pdf`), then the file: `curl -sS -o /dev/null -w '%{http_code}' --form-string '<field>=<value>' --form-string 'Content-Type=<file type>' -F 'file=@<path>' '<url>'`. A `204` means it is in Carta: its `key` is the document's `document_file_key`. Any other answer, or no shell: say the upload failed, with `post_blocked` in plain words when it is there, and stop: Carta saves no version without its document.
3. **Carta reads it.** `read_tool` `cap_table__compute__start_share_class_document_read` with `company` and `document_file_key`, once. Then `cap_table__get__share_class_document_read` with the same two. Carta waits inside the call; while `status` is `pending`, call it again at once, at most 3 reads. Never wait in a shell (no `sleep`), even when the answer gives `poll_after_seconds`: the next call waits. Tell the user Carta is reading the document. When it ends `success`, its rows are the terms: read the file yourself only for a blank `authorized_quantity` (step 5), and never ask again for a term it gives (its `prefix` too). A row's `dividend` with no `citations` entry was filled in by Carta's rules: for a class Carta already has (a `share_class_id`), send the row without `dividend`, `dividend_rate`, `dividend_type`, `dividend_accrual` and `interest_compounding_period`, so the class keeps its saved dividend; a guessed dividend would clash with it and block the preview.
4. **Claude reads it when Carta cannot.** When the read ends `failure` or `skipped`, or is still `pending` after 3 reads, read the user's file yourself with `Read`, as [§ Rules](#rules-that-hold-for-every-turn) says: never `WebFetch` or a shell command (such as `pdftotext`), and never start a second read. Build the same rows from the document: `share_class_id` (from the list for a class Carta has, else none), `name`, `prefix`, `stock_type`, `authorized_quantity`, `par_value`, `original_issue_price`, `liquidation_preference_multiple`, `participating`, `seniority`, and the date it was filed or approved. A class already in Carta keeps its name and prefix from the list. The document's order of payment gives `seniority` for each class it ranks, a class Carta has too: the first paid is 1, and classes paid pro rata share a number. That is a term the document gives, not a move of another class, so do not ask for it. Send `terms_read_by: "claude"` with the preview.
5. **Missing terms.** A blank `authorized_quantity` is the one blank the document may still answer, since Carta's read can miss a count: read the user's file with `Read` for that count only, as [§ Rules](#rules-that-hold-for-every-turn) says, send what it states, and show it as **"read by Claude"** in the approval. A document that states none: treat it as any other blank term. Any other blank (null) term is one the document does not state. A class Carta has keeps its own value for it: send the row as it is. A new class needs its name, prefix, stock type and authorized shares, and Preferred stock also its original issue price and liquidation preference: ask for a blank one with `AskUserQuestion`, up to 4 in one, and never guess. Ask for the date too when there is none. Send the user's answer in that row.
6. **Preview.** `board_approval_date` is required, the first of: when linking unlinked authorized shares, that row's `effective_date`; the date the user names; else the read's `filing_date`, which the approval asks the user to confirm. Send `version_name` only when the user names the document: Carta names it after the file. `share_classes` are the read's rows (`share_class_id` for a class Carta has; `name` and `prefix` for a new one), less any dividend fields step 3 leaves out, with the count you read (step 5) and the user's answers; a class you leave out keeps its values. A `blocked` preview, an error or a refusal: as step 5 of [§ Flow](#flow) and [§ Errors](#errors).

   ```
   read_tool({"name": "cap_table__compute__create_share_class_version_preview",
              "arguments": {"company": <company>, "document_file_key": "<key>", "board_approval_date": "<YYYY-MM-DD>", "share_classes": [<rows>], "terms_read_by": "<carta or claude>"}})
   ```

7. **Approval.** One `AskUserQuestion`, such as **"Add the incorporation document at Acme Robotics?"**, with **"Add document"** first, then **"Not now"**. In the `preview` field of the first option, never in its `description`: the `summary` word for word, then one line per class and term you send, each with its source: **"from page N"** from the row's `citations` (each a `field` and its `page`), **"read by Claude"** for a term you read, or **"from you"** for an answer. A term with no citation was filled in by Carta's rules: give no page for it. Then the date and where it comes from, asking the user to confirm it, each `side_effects` label and each `warn` check. On **"Not now"**, apply nothing and say *"I didn't add the <the read's word, in lower case>. Nothing changed at <company>."* Apply as step 7 of [§ Flow](#flow). Then read the list again and show the classes the document changed.

## Unlinked authorized shares

Rows of authorized shares with no document behind them.

1. **List.** `read_tool` `cap_table__list__unlinked_authorized_shares` with `company`: latest date first, rows with no date last. Give each row in plain words: the class, the shares and the date (or "no date"). None: say there are none. Send no preview for a question.
2. **Remove.** Take the rows the user names from the list; when more than one matches, ask which. A dated row is removed with every other row at its date: send all of their ids, and put the line **"Every unlinked entry at <date> is removed together."** in the approval's `preview`, after the summary, with `<date>` written as the preview's summary writes it. A row with no date is removed on its own, one preview each. Rows at different dates take one preview and one approval per date: Carta checks one date at a time. Preview with their ids:

   ```
   read_tool({"name": "cap_table__compute__remove_unlinked_authorized_shares_preview",
              "arguments": {"company": <company>, "authorized_shares_ids": [<authorized_shares_id>]}})
   ```

   Ask with one `AskUserQuestion`, such as **"Remove unlinked authorized shares at Acme Robotics?"**, with **"Remove"** first, then **"Not now"**. Its `preview` holds the summary and each `side_effects` label word for word, and says this cannot be undone. Apply only on **"Remove"**. On **"Not now"**, apply nothing and say that nothing changed. Apply as step 7 of [§ Flow](#flow).
3. **Link a document.** Never remove a row the user asked to link. A row is linked by adding its document at the row's date: [§ Incorporation document](#incorporation-document), whose step 6 sends that date. A row with no date cannot be linked here: say the user can remove it, or link it in Carta. Send no version preview for it.

## Errors

| Situation | What to do |
|---|---|
| Company error | Follow *Company errors* in `${CLAUDE_PLUGIN_ROOT}/references/find-the-company.md`. |
| `role_required` or 403 on a list or get read, other than a document read | Say the user's role in this company cannot see what that read gives (such as the shares left), and which roles can, from the message, in plain words. Do not retry. Stop. |
| `role_required` or 403 on a preview, or on starting or getting a document read | Say *"Only a company admin can change share classes."* Do not retry. Stop. |
| `workflow_unavailable` on a class create or change | The company has no incorporation document yet. Say Carta's message in plain words, and offer to add the document: [§ Incorporation document](#incorporation-document). Do not preview the class change again. |
| `workflow_unavailable` in [§ Incorporation document](#incorporation-document) | Say Carta's message in plain words. Stop. Do not upload, read or preview again. |
| `not_found` on the board approval date | The date is new: it comes with its incorporation document. Give the dates that Carta's message lists, and ask for the document of the new date ([§ Incorporation document](#incorporation-document)), or a listed date. |
| `not_found` on the share class | Read the list again once. When the class is there, preview again once. If not, say the class is not in Carta. |
| `invalid_argument` | Say the problem in plain words. When the user's own value is wrong, ask for it and preview again once. |
| `cap_table_updating` | Say Carta is still updating the cap table, and to ask again in a few minutes. Stop. |
| `scope_required` | Ask the user to grant access as its `fix` says. Call again only after they confirm. |
| `summary_mismatch` | Apply once more with the same `plan_id` and the latest preview's `summary`, unchanged. |
| `plan_expired` or `plan_stale` | Someone changed the cap table: read the list again (calculate a new total again from the new list). Preview again with the same request, and ask for approval of the new preview: an earlier approval never covers a new plan. |
| `internal_error` on apply | Apply once more with the same `plan_id` and `summary`: a plan applies only once. When it fails again, say the change may or may not be made, and read the class before a new preview. |
| `internal_error` on a read or preview, or `throttled` | Call again once. When it fails again, say Carta has a temporary problem, and stop. |
| An unknown command | Say this chat cannot do it now, and the user can do it in Carta. Stop. |

## Closing

End with one line per class (what changed, on which company) and one per change not applied. Name the document with the company's word here too, never with the user's word for it.
Do not repeat the request or offer more.
