---
name: carta-share-classes
description: >-
  See and change a company's share classes in this chat: list each class with its prefix, par
  value, votes, authorized shares, seniority and preferences, say how many authorized shares
  are left, create a class, or change one (name, prefix, authorized shares, seniority,
  preferences, dividends), with a preview and one approval. Says when Carta does a request only
  on its site, such as converting a certificate to another class. Use when an admin says "create
  a Series B Preferred class", "increase authorized common to 20,000,000", "add 1M authorized
  shares", "rename Class B", "can we delete the Series Seed-2 class", "convert CS-12 to
  Series A Preferred".
when_to_use: >-
  Use when the user asks about the share classes themselves, or wants to add or change one:
  "list our share classes", "what is the par value of our common", "how many authorized common
  shares are left", "change the liquidation preference of Series A", "fix the unlinked
  authorized shares", "convert certificate CS-12 to Series A Preferred" (this skill says it
  cannot). Not for ownership, outstanding or fully diluted shares by class, a rights and
  preferences summary, or how many options are left in the pool (carta-cap-table); many-row
  reports or exports, such as the cap table by share class or the liquidation seniority stack
  (carta-reporting); financing rounds, round prices or the investors
  in a class (carta-round-history); issuing certificates, or a fix inside a running issuance
  (carta-issuance); an equity plan or its
  option pool (carta-equity-plans); a limited admin of a class (carta-company-users).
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
<carta-plugin>carta-cap-table:6.133.12</carta-plugin>

<!-- Part of the official Carta AI Agent Plugin -->

# Share classes

Read a company's share classes, create a class, or change one. Carta checks each change in a
**preview**; nothing changes until the user approves it and you apply it. This chat cannot
delete a class, add a new board approval date (a charter amendment), or convert holdings to
another class: for the first two, give the user what Carta says.

Carta MCP calls below are written as `read_tool(...)`: make them on whichever Carta connector is present (`mcp__carta__…`, `mcp__claude_ai_Carta__…` or its UUID form). Command names use `__` as the separator. Reads and previews are `read_tool` calls. Applying a plan is the one write, and it is a **named tool**, `cap_table__mutate__apply_plan` on that same connector, never a `call_tool` command: Carta refuses `call_tool` for it. Load the Carta tools with one `ToolSearch` (query `read_tool list_accounts`) before the first call. The apply tool is often deferred: load it with `ToolSearch(query: "+apply_plan")` before you ask the approval question.

Send `_instrumentation_v2: {"surface": "<surface>"}` with every Carta tool call, as a parameter
of the tool next to `name` and `arguments`, never in `arguments`. `<surface>` is the closest of
`chat`, `cowork`, `code-terminal`, `code-desktop`, `code-remote`, `excel`, `sdk-cli`,
`sdk-typescript` and `sdk-python`, else `other`. Run no shell command for this or any other
`_instrumentation_v2` field: send `session_id` only when your system prompt already shows it.

## Rules that hold for every turn

- **Load the voice rules once.** Invoke `Skill(carta-cap-table:carta-cap-table)` once per conversation, before your first answer.
- **Preview, approval, apply.** Reads and previews write nothing. The only write is `cap_table__mutate__apply_plan`, after the user picks the action in the approval question. Free text, or an answer to another question, is not a yes, and the host's own approval prompt never replaces that question. One approval covers one apply, of the latest preview only.
- **Never guess a value.** When the user did not give a value that the change needs, ask with `AskUserQuestion`. Never pick a name, prefix, share count, price or date yourself.
- **Plain words.** Name the classes and the company. Never show an id, a field name or a command name. Say each setting as [references/share-class-fields.md](references/share-class-fields.md) says.
- **Quote Carta word for word**: the checks and the summary of a preview, and the text of a link read. An error can name a command or a field: say its problem in plain words.
- **A command that is not there is a stop, not a retry.** Use only the commands in [§ Actions](#actions). Never try another command name.
- **No conversion here.** When the user wants to move a certificate or other holding to another class, say *"This chat cannot convert holdings to another share class. You can do it in Carta."* Send no preview.
- **`Read` only** this skill's reference file, the plugin's file named in [§ Calls](#calls), or a result the host saved to a file.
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
| Add a new board approval date (a charter amendment) | `cap_table__get__charter_amendment_link` |
| Fix authorized shares that are not linked to a document | `cap_table__get__unlinked_authorized_shares_link` |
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

Send only the settings the user gave, as [references/share-class-fields.md](references/share-class-fields.md) says. A link read and the left-in-class read take only `company`.

## Flow

1. **Read the classes** with `cap_table__list__share_classes`, before each answer and each change.
2. **Answer a question and stop.** For one fact, such as "the par value of our common", give only that fact. For more, show `| Class | Prefix | Type | Authorized | Par value | Votes |`, and add a column only for a setting the user asks about. Show money with its currency. For a setting the reads do not show ([references/share-class-fields.md](references/share-class-fields.md#settings-the-reads-do-not-show)), say Carta's read does not show it, and never guess it.
   - **Authorized shares left:** read `cap_table__get__certificate_share_classes` and give only the class's `available`, as Carta's number. Never subtract the outstanding shares from the authorized shares yourself, and do not show the outstanding shares or a difference: Carta already takes out the option pool and the warrants. A class that this read does not list has no available count: say so.
3. **Delete, a new board approval date, or unlinked authorized shares.** Read the link command from [§ Actions](#actions). Give its `in_carta` text word for word, and its `web_url` as a link when it has one. Send no preview.
4. **Collect the inputs.** Use the user's words. Ask only for what is missing, with up to 4 questions in one `AskUserQuestion`.
   - **Create:** the name, prefix, stock type and authorized shares; for Preferred stock also the original issue price and the seniority. Send other settings only when the user gives them: Carta keeps its defaults for the rest, and the summary lists them.
   - **Change:** the class, from the list. When more than one class matches (such as two common classes), ask which one. Send only the settings that change.
   - **Authorized shares** are the new total, not an amount to add. When the user gives an amount to add or take away ("add 1M"), take the current total from the list, calculate the new total, and show both totals in the approval question.
   - **Seniority** in words ("senior to Series A", "rank with Series A"): work out the number as the reference's *Seniority* says. Never change the seniority of another class unless the user asks.
   - **Board approval date:** send the date the user names. When the user names none, send none: Carta uses the latest date that has the class (for a create, the latest date).
5. **Preview.** When `status` is `blocked` (no `plan_id`), quote each check with `state: fail` word for word, and ask no approval. Ask what to change, with the quoted checks in that question. Never send the same preview again unchanged. On an error, do as [§ Errors](#errors) says.
6. **Ask for approval.** One `AskUserQuestion` that names the action, the class and the company, such as **"Change Common at Acme Robotics?"**, with two options: **"Create class"** or **"Change class"** first, then **"Not now"**. Put the preview's `summary` word for word, each `side_effects` label and each check with `state: warn` in the `preview` of the first option, never as text before the question. When the user named no date, add one line there: the date the change applies at, from the summary, and that a new board approval date (a charter amendment) is added in Carta. On **"Not now"**, apply nothing and say that nothing changed.
7. **Apply.** Call the named tool with the latest preview's `plan_id` and its `summary` unchanged:

   ```
   cap_table__mutate__apply_plan({"company": <company>, "plan_id": "<plan_id>", "summary": <the preview's summary, unchanged>})
   ```

   If `ToolSearch` found no apply tool, apply nothing and never fall back to `call_tool`: say "Carta's apply tool isn't available in this chat, so nothing was changed. Reconnect Carta and ask again."
   When the result has a `task`, read `cap_table__get__task` with `company` and its `task_id` at once. While `done` is false, read it again: at most 3 reads, with no shell command to wait. Then say the change is still running. When it ends `failed`, `partially_failed` or `canceled`, quote its `error`, and never apply the plan again.
8. **Read back.** Read the class with `cap_table__get__share_class` (`company`, `share_class_id`) and show each changed setting as Carta has it now. A new class: read the list again. For a setting that the reads do not show (step 2), give it from the applied `summary`.

Do one class at a time, steps 4 to 8, in the order the user gave: one preview and one approval for each class.

## Errors

| Situation | What to do |
|---|---|
| Company error | Follow *Company errors* in `${CLAUDE_PLUGIN_ROOT}/references/find-the-company.md`. |
| `role_required` or 403 on a read | Say the user's role in this company cannot see what that read gives (such as the shares left), and which roles can, from the message, in plain words. Do not retry. Stop. |
| `role_required` on a preview | Say only a company admin can change share classes. Do not retry. Stop. |
| `workflow_unavailable` | Quote the message, and give the Carta page from its `fix` as a link. Stop. Do not preview again. |
| `not_found` on the board approval date | The date is new: a charter amendment. Give the dates that Carta's message lists, read `cap_table__get__charter_amendment_link` and give it (step 3). Preview again only when the user picks a listed date. |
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

End with one line per class (what changed, on which company) and one per change not applied.
Do not repeat the request or offer more.
