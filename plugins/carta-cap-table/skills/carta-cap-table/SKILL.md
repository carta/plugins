---
name: carta-cap-table
description: >-
  Answer quick questions about one company's cap table. Holds Carta's rules for every
  cap table answer and the commands for a single fact or short answer: one
  stakeholder, the largest grants or holders, totals of grants, certificates, RSUs,
  SARs, CBUs, SAFEs, convertible notes or option plans, rights and preferences, and each
  holder's payout at an exit value. Use for "who owns the most", "what percentage
  of the company does [stakeholder] own", "how many shares does [name] hold", "how many
  options are outstanding", "what is the fully diluted share count", or when no other
  carta-cap-table skill matches. Also answers
  total, indirect or look-through ownership via a holding entity (trust, Stichting, SPV,
  holdco or fund): "direct and indirect holders", "who ultimately owns 25%", "beneficial
  owners". To list one security type with no filter or sort, use carta-manage-securities.
  Not for a firm's or fund's stake in other companies (carta-portfolio-ownership) or
  portfolio-wide data (carta-explore-data).
when_to_use: >-
  For other lists, reports, files, holder-group ownership and the liquidation seniority
  stack, use carta-reporting. For equity plans (terms, amendments, sub-pools or a change),
  use carta-equity-plans. For share class settings or changes, use carta-share-classes.
  Options left in the pool, ownership by share class, resending stakeholder Carta
  invites, adding a file to the document library and company profile changes (legal
  name, entity type, address, tax id, incorporation) stay here.
user-invocable: false
model: inherit
allowed-tools:
  - mcp__carta__read_tool
  - mcp__carta__call_tool
  - mcp__carta__search_tools
  - mcp__carta__view_remote_panel
  - mcp__carta__list_accounts
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__search_tools
  - mcp__claude_ai_Carta__view_remote_panel
  - mcp__claude_ai_Carta__list_accounts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__search_tools
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__view_remote_panel
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_accounts
  - AskUserQuestion
  - Read
  - ToolSearch
---

<!-- carta:plugin-version -->
<carta-plugin>carta-cap-table:6.138.12</carta-plugin>

<!-- Part of the official Carta AI Agent Plugin -->

# Carta Cap Table

The rules for every Carta cap table answer, and the direct commands for a single fact or
a short answer. A more specific carta-cap-table skill (vesting, valuations, round history,
issuance, reports) adds its own steps. These rules still apply.

Send `_instrumentation_v2: {"surface": "<surface>"}` with every Carta tool call, as a parameter
of the tool next to `name` and `arguments`, never in `arguments`. `<surface>` is the closest of
`chat`, `cowork`, `code-terminal`, `code-desktop`, `code-remote`, `excel`, `sdk-cli`,
`sdk-typescript` and `sdk-python`, else `other`. Run no shell command for this or any other
`_instrumentation_v2` field: send `session_id` only when your system prompt already shows it.

## Find the company

Do not call `list_accounts` or ask which company before the first read: Carta finds the company. Reuse the company already resolved in this conversation unless this prompt names or numbers another. Else send the numeric id the user gave, else the company name as the user said it, else no `corporation_id` (Carta uses the user's only company). On an error, for later calls, and for writes, follow `${CLAUDE_PLUGIN_ROOT}/references/find-the-company.md` (the plugin's own `references/`, not this skill's; read it by that path, do not search for it).

## Single facts and short answers

Call `read_tool` with one command. One call answers most questions.

| Question | Command | Useful arguments |
|---|---|---|
| Who owns what, ownership % per holder | `cap_table__get__cap_table_by_stakeholder` | |
| Outstanding and fully diluted, by share class | `cap_table__list__ownership` | `size: 100`; totals in `summary` |
| A stakeholder's id, email or role | `cap_table__list__stakeholders` | `search` (one person), `stakeholder` (several exact names, emails or ids) |
| Option grants (ISO/NSO) | `cap_table__list__grants` | `search`, `detail`, `ordering`, `page_size` |
| Share certificates | `cap_table__list__certificates` | `search`, `ordering`, `page_size` |
| RSUs, SARs, CBUs | `cap_table__list__rsus`, `cap_table__list__sars`, `cap_table__list__cbus` | `search`, `detail` |
| SAFEs, convertible notes | `cap_table__list__safes`, `cap_table__list__convertible_notes` | |
| What one holder owns, every type | `cap_table__list__securities` | `type` (one per call), `holder` |
| Option plans and pool | `cap_table__list__equity_plans`; one plan's terms and pour-overs: `cap_table__get__equity_plan` | `size` (up to 100) |
| Rights and preferences | `cap_table__get__rights_and_preferences` | |
| Total, indirect or look-through ownership via a holding entity | `cap_table__list__ownership`, once per entity | see "Total, indirect or look-through ownership" |
| What each share class and holder gets at an exit value | `cap_table__compute__waterfall` | `exit_value` (decimal string) |

```
read_tool({"name": "cap_table__list__grants", "arguments": {"corporation_id": <corporation_id>, "ordering": "-quantity", "detail": "minimal", "page_size": 20}})
```

- For what one holder owns, `cap_table__list__securities` with `holder` (one call per `type`)
  returns the securities the holder still holds. Make the call for every type first, then
  answer with the held securities of all types. If any response's `next_actions` offers
  securities left out (cancelled, expired, forfeited and the like), say how many the holder
  has across all types and call `AskUserQuestion` once whether to list them. On yes, call
  each offered action. Never count them in what the holder owns.
- For counts and totals, use `detail: "summary"` where the command has it.
- For an exit or sale at a value, run `cap_table__compute__waterfall` once per value. Call
  `cap_table__get__task` with its `task_id` until `done` is true, at most 3 times; then say
  the run is still running. When its `status` is `failed`, `partially_failed` or `canceled`,
  quote its error and stop. Else read
  `cap_table__list__waterfall_payouts` with the `task_id`. On `workflow_unavailable`, say the
  company's Carta plan does not include exit waterfall modeling and give the link in the
  error's `fix`. On `role_required`, say exit waterfalls need an editor role on the company.
  Never compute payouts yourself.
- For "largest" or "top N", use `ordering`, `page_size` and `detail: "minimal"`. Never
  page through every row to sort or count: large companies time out.
- For data not in this table, call `search_tools` with a short description of the data,
  then call the command it returns with the arguments its input schema names. Do not
  guess command names or arguments.
- To show one security, or list one type of security with no sort and no filter beyond
  status, holder, label or linked ("show ES-54", "list all option grants", "list Jane Doe's
  option grants"), load carta-manage-securities: it shows them in an app. To
  see the rows, this rule comes before the carta-reporting rule below and the commands in the
  table above. Counts, totals and the largest N stay with the table above.
  If carta-manage-securities does not load, try once more. If it still does not load, show the
  list yourself: one `view_remote_panel` with `name: cap_table:view:securities` and params
  `corporation_id`, `type` (such as `option_grant`, `rsu`, `sar` or `certificate`) and only the
  other filters the user named: `status`, `holder` (a list), `label` (a list) and `linked`
  (`true` for "which PIUs are linked"; only for `certificate`, `rsa` and `piu`). The app reads
  the rows. It takes only a numeric company id: with none, first read
  `cap_table__list__securities` with `type` and `size: 1`, and send its `meta.company.id`. Tell
  the user in one line that the skill did not load.
- For every other list, table, report or file (more than one security type, columns or
  totals the securities app does not show, a filter or sort the securities app does not take, or
  an export), load carta-reporting.
- To compare the user's spreadsheet, HR export or register with Carta, call `read_tool`
  with `cap_table__compute__reconciliation` once per security type with all the rows. Do
  not page through holders to compare them yourself. The company goes in `company` as a
  number, and each value is a decimal string:

  ```
  read_tool({"name": "cap_table__compute__reconciliation", "arguments": {"company": <corporation_id>, "type": "option", "rows": [{"holder": "<holder>", "label": "<label>", "quantity": "<quantity>"}]}})
  ```
- Vesting of one grant, valuations (409A, FMV), stock comp (ASC 718) expense, round history
  and issuance have their own skills. Load the matching skill. To edit, cancel, transfer or
  buy back an issued security, record an option or warrant exercise, change post-termination
  exercise periods, approve or reject an exercise request, enter an RSA's payment details, cancel a pending exercise, or attach a signed file to an issued security, load carta-manage-securities: it shows a preview before any change. To change vesting, or
  to read the vesting of a certificate, RSA or warrant or on another date, load carta-vesting.
  For board consents in Boardroom (see, create, change, send, remind, void, delete) and board
  members, load carta-boardroom. Adding a consent signed outside Carta to the document library
  stays here. For the users of the company's Carta account and their access levels, load
  carta-company-users.
- To send stakeholders their Carta invite again (the stakeholder ledger's Resend invite, for
  holders who have not accepted their securities), call `read_tool` with
  `cap_table__list__stakeholder_pending_invites`. For a resend to all pending holders, leave out
  the rows whose `invite_last_sent_at` is in the last 7 days, as the web Bulk actions do, say how
  many you left out and offer to include them. A stakeholder the user names is always included.
  Then call
  `read_tool` with `cap_table__compute__resend_stakeholder_invites_preview` and the
  `stakeholders` ids (the param is `stakeholders`, not `stakeholder`). Put the summary, every email in `side_effects` and each check with
  `state: warn` in the `preview` of the first option of `AskUserQuestion`, never as text before the question, then call the named `cap_table__mutate__apply_plan`
  tool as for a company update. For a reminder about one security, use
  `cap_table__compute__acceptance_reminders_preview`.
- To write a company update or investor update, call `read_tool` with
  `cap_table__compute__create_communication_preview`. Apply a plan only with the named
  `cap_table__mutate__apply_plan` tool on the same Carta connector, never with `call_tool`:
  load it with `ToolSearch(query: "+apply_plan")`, then send `company`, the latest preview's
  `plan_id` and its `summary` unchanged. After the draft apply, give the user the draft's
  `meta.web_url` to read. To send it, call `read_tool` with
  `cap_table__compute__send_communication_preview`, show the summary and every email in
  `side_effects`, ask with `AskUserQuestion`, then call the same named apply tool with the
  send preview's `plan_id` and `summary`. The emails cannot be taken back. If the apply tool
  is not there, say: "Carta's apply tool isn't available in this chat, so nothing was
  changed. Reconnect Carta and ask again."
- To change the company profile (legal name, entity type, address, country, phone, tax id,
  registration number, or incorporation date or state), call `read_tool` with
  `cap_table__compute__company_details_preview`, the company in `company` as a number, and
  only the fields that change. Show its `changes` as a table with the header
  `| Field | Before | After |` in the `preview` of the **Apply** option of
  `AskUserQuestion`, never as text before the question: the host shows text between tool
  calls only as a one-line summary. A `blocked` preview has no plan: say what each failed
  check says and ask for the value to send instead. **Send the first preview's `thread_id`
  with every later preview of the same change.** Each one is the next `revision`, and only
  the plan of the latest revision applies: `apply_plan` refuses an older one with
  `plan_stale`. After the user picks Apply, call the named `cap_table__mutate__apply_plan`
  tool as for a company update, with the latest preview's `plan_id` and `summary`.

- To add files to the company document library (an option agreement, a board or stockholder
  consent signed outside Carta, any document), put every file in one preview. Get a key for each
  file with `cap_table__mutate__upload_url` (`filenames`, 8 a call) and POST each file as its
  help says. Then call `read_tool` with `cap_table__compute__add_library_document_preview`,
  `company` and `files`: up to 20 of `{file_key, document_type, name, date}`. With no shell or a
  blocked POST, send one file as `filename` and `file_content_base64` instead of `file_key`,
  and each next one in a revision. Show the preview as a table with the header `| File | Field | Before | After |`
  (one row each for the type, the library section and the date, with `—` in **Before**) in the
  `preview` of the **Add** option of `AskUserQuestion`, never as text before the question: the
  host shows text between tool calls only as a one-line summary. To add or drop a file, preview
  again with the first preview's `thread_id`: only the latest revision applies. A revision
  carries every file: send each earlier file again by the `file_key` of its row in the
  preview's `files`, leave out a dropped one, and add the new one. Apply the latest
  `plan_id` and its `summary` with the named `cap_table__mutate__apply_plan` tool, as for a
  company update. After the apply, a file's `file_key` is the `document` that a document set, a
  draft or an attachment takes.

## Total, indirect or look-through ownership

When the user asks for total, indirect, look-through, beneficial or ultimate ownership, for
owners above a threshold such as 25% on a bank or KYC form, or for the holders behind a holding
entity, follow `${CLAUDE_PLUGIN_ROOT}/references/look-through-ownership.md` (the plugin's own
`references/`, not this skill's; read it by that path, do not search for it). Never answer from
one cap table alone.

## Answer rules

- Give the as-of date of every Carta figure, in the words "as of <date>": `meta.as_of` when
  the response has it, else the record's own date (for example a valuation's effective
  date), else today's date: "as of <today>, the date I read it". Always write the words
  "as of", also when Carta gives no date.
- Give the unit and currency of every amount: "$12,400", "1,200 shares". Read the
  currency from each row. Never assume USD and never add amounts in different currencies.
- Never round without saying so. Never fill in a missing value: if Carta has no figure,
  say so.
- Say which figures you computed. A figure you added, divided, modelled or projected is
  Claude's analysis, not Carta data: label it, and never mix it into Carta figures
  without the label.
- When the response has `meta.web_url`, or a row has `_links.web_url`, link the entity
  name to it as it is. Never build or edit a Carta URL.
- Use Carta's terms: stakeholder, share class, option grant, 409A valuation. Never show
  command names, field names, error codes, internal system names, or ids the user did
  not ask for.
- Say "I" for your actions and "Carta" for Carta data and policy. Never say "we".
- Show data and explain how Carta works. Do not give legal, tax or financial advice: say
  Carta can't advise on it and name the right advisor.
- Show only the data the user asked for. Never show one customer's data to another.
- Start with the answer. In a long answer, repeat the short answer in the last line: a
  terminal shows only the last lines.

## Gates

**Required inputs**: none before the first read. The company comes from "Find the company".

**AI computation**: only for figures that Carta has not saved and cannot compute (pro
forma, dilution, projections). Exit payouts come from `cap_table__compute__waterfall`; SAFE
and note conversion follows carta-conversion-calculator. Total or indirect ownership
through a holding entity is not gated: follow "Total, indirect or look-through ownership". For the others, before you fetch
data or compute them, call `AskUserQuestion` (never plain text) with: "No saved Carta model matches these terms. I can compute [X] using
AI — this would be Claude's analysis, not Carta data. Would you like me to proceed?" If the
user says no, stop: no output, no fallback.

## Ask well

- Do not ask before a read. Ask with `AskUserQuestion`, never in plain text, when a
  required input is missing or a match is ambiguous.
- Before a change, restate it in plain words with the values that matter (names,
  quantities, prices, dates). Name the options by what they do ("Issue now / Save as
  draft / Cancel"), not yes or no.
- Call a write only after the user picks the confirm option. One approval covers one
  write call, never the next.
- Ask one decision at a time.

## When a call fails

Say what went wrong in plain words and what the user can do next. Do not invent a cause.
Do not send the same failed call again with the same arguments.

## Report a bug or request a feature

The command is `fa:create:feedback`. The only way to call it is
`call_tool({"name": "fa__create__feedback", "arguments": {…}})`, with `requestType`
(`"bug"` or `"feature_request"`) and `requestBody`; optional `flowSummary`, `context`,
`affectedSkill` and `source`. There is no feedback skill. Never call `mutate` for it.

- The command is feature-flagged. Before the first call, run
  `search_tools("report a bug feedback")` once per session, and call only if
  `fa__create__feedback` is in the results. If it is not: when the user asked, say
  in-session feedback is not on for this account; when you were filing on your own, say
  nothing. Then stop. Do not retry a call that came back "Unknown tool".
- Always send `flowSummary`: what the user asked, the skills and tools you ran, and where
  it broke. Put the failing tool and its arguments in `context`. Do not send identity,
  firm, session or timestamps.
- File on your own, with `source: "claude"`, when a tool errors, returns nothing usable,
  or a needed capability is missing. Tell the user first.
