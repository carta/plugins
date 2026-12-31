---
name: carta-equity-plans
description: >-
  See and change a company's equity plans (option plans) in this chat: list the plans and the
  draft plans, show one plan's terms, pool, sub-pools, pour-overs and amendments; create a plan,
  approve a draft plan, increase or decrease the pool, amend a plan or edit an amendment, add a
  sub-pool, terminate a plan, and create, change or cancel a pour-over. Each change shows a
  preview and writes only after the admin approves. Use for "increase the option pool", "amend
  our 2021 plan", "terminate the 2014 plan", "approve the draft plan".
when_to_use: >-
  Use when the user asks about the company's equity plans themselves, or wants to change one:
  "list our equity plans", "when does the 2016 plan expire", "show the amendments to the 2021
  plan", "is there a draft plan to approve", "create a 2026 equity incentive plan", "add 750,000
  shares to the pool", "amend the plan to remove 200,000 shares", "add an advisor sub-pool",
  "pour the 2014 plan into the 2024 plan". Not for how many options are left in the pool
  (carta-cap-table); the Equity Plan report, an export or pool history from grants
  (carta-reporting); issuing grants, or a plan fix inside a running issuance (carta-issuance);
  the exercise window of options already granted (carta-manage-securities); a share class or its
  authorized shares (carta-share-classes); drafting a board consent (carta-boardroom);
  terminating a person (carta-terminate-stakeholder); pool size norms across a portfolio
  (carta-market-benchmarks).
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
  - Skill(carta-cap-table:carta-issuance)
  - Skill(carta-cap-table:carta-manage-securities)
  - Skill(carta-cap-table:carta-share-classes)
  - Skill(carta-cap-table:carta-boardroom)
  - Skill(carta-cap-table:carta-terminate-stakeholder)
  - Skill(carta-cap-table:carta-market-benchmarks)
---

<!-- carta:plugin-version -->
<carta-plugin>carta-cap-table:6.138.44</carta-plugin>

<!-- Part of the official Carta AI Agent Plugin -->

# Equity plans

Show a company's equity plans, and change them in this chat. Carta checks each change in a **preview**. Nothing changes until the admin approves the preview and you apply it.

Carta MCP calls below are written as `read_tool(...)`: make them on whichever Carta connector is present (`mcp__carta__…`, `mcp__claude_ai_Carta__…` or its UUID form). Command names use `__` as the separator. Reads and previews are `read_tool` calls. Applying a plan is the one write, and it is a **named tool**, `cap_table__mutate__apply_plan` on that same connector, never a `call_tool` command: Carta refuses `call_tool` for it. It is often deferred, so load it with `ToolSearch(query: "+apply_plan")` before you ask the question in Step 4.

Send `_instrumentation_v2: {"surface": "<surface>"}` with every Carta tool call, as a parameter
of the tool next to `name` and `arguments`, never in `arguments`. `<surface>` is the closest of
`chat`, `cowork`, `code-terminal`, `code-desktop`, `code-remote`, `excel`, `sdk-cli`,
`sdk-typescript` and `sdk-python`, else `other`. Run no shell command for this or any other
`_instrumentation_v2` field: send `session_id` only when your system prompt already shows it.

## Rules that hold for every turn

- **Load the voice rules once.** Invoke `Skill(carta-cap-table:carta-cap-table)` once per conversation, before your first answer.
- **Nothing is written without approval.** Reads and previews write nothing. The only write is `cap_table__mutate__apply_plan`, after the admin picks the action option in Step 4. Free text, or an answer to another question, is not a yes, and the host's own approval prompt never replaces that question. One approval covers one apply, of the latest preview only.
- **Never guess a value.** When the admin did not give a date, a number of shares or a name, ask with `AskUserQuestion`. Never use today's date as a default. When the admin says "today", send the date in `meta.as_of` of your last Carta read, never the date in your system prompt or in the request: Carta's today can be behind yours.
- **Only an admin changes plans.** When the plan read gives `amendments: null`, the user is a viewer, an editor or an HR admin: say that only a company admin with full access can change plans, and stop. Run no preview and ask no question.
- **Plain words.** Name plans, share classes and amendments by name and date. Never show an id, a field name or a command name.
- **Quote Carta.** Copy each failed check and each error message word for word. Do not quote a message that names a command: say what it means.
- **Hand off what is not a plan**, as `when_to_use` says: `Skill(carta-cap-table:carta-cap-table)`, `Skill(carta-cap-table:carta-reporting)`, `Skill(carta-cap-table:carta-issuance)`, `Skill(carta-cap-table:carta-manage-securities)`, `Skill(carta-cap-table:carta-share-classes)`, `Skill(carta-cap-table:carta-boardroom)`, `Skill(carta-cap-table:carta-terminate-stakeholder)`, `Skill(carta-cap-table:carta-market-benchmarks)`.
- **Some changes are not here.** No command deletes a plan, creates a draft plan or changes a draft plan: a new plan is executed when it is created. Say so, and say to do it in Carta, on the Equity plans page. Offer what this skill can do, such as a termination for a delete.
- **`Read` only** this skill's reference file, the plugin's `references/find-the-company.md`, or a result the host saved to a file.
- **A command that is not there is a stop, not a retry.** When a read or preview is unknown, say this chat cannot do it now, and the user can do it in Carta. Never try another command name.

## Actions

| The admin wants to | `read_tool` `name` | Approval option |
|---|---|---|
| List the plans, or the draft plans | `cap_table__list__equity_plans` | — |
| See one plan: terms, exercise windows, amendments, pour-overs | `cap_table__get__equity_plan` | — |
| Create a plan | `cap_table__compute__create_equity_plan_preview` | **Create plan** |
| Approve a draft plan | `cap_table__compute__approve_equity_plan_preview` | **Approve plan** |
| Add shares to the pool | `cap_table__compute__increase_equity_plan_pool_preview` | **Increase pool** |
| Decrease the pool, rename, change terms or exercise windows | `cap_table__compute__amend_equity_plan_preview` | **Amend plan** |
| Correct an amendment that exists | `cap_table__compute__update_equity_plan_amendment_preview` | **Edit amendment** |
| Add a sub-pool | `cap_table__compute__create_equity_plan_sub_pool_preview` | **Add sub-pool** |
| Terminate a plan | `cap_table__compute__terminate_equity_plan_preview` | **Terminate plan** |
| Move the unused shares of one plan into another | `cap_table__compute__create_equity_plan_pour_over_preview` | **Create pour-over** |
| Change the date or quantity of a pour-over | `cap_table__compute__update_equity_plan_pour_over_preview` | **Change pour-over** |
| Cancel a pour-over | `cap_table__compute__cancel_equity_plan_pour_over_preview` | **Cancel pour-over** |

The inputs and Carta's rules for each change are in [references/plan-changes.md](references/plan-changes.md). Read it by its path, `${CLAUDE_PLUGIN_ROOT}/skills/carta-equity-plans/references/plan-changes.md` (this skill's own `references/`; do not search for it), before the first preview.

## Step 1: find the company and the plan

The company: follow `${CLAUDE_PLUGIN_ROOT}/references/find-the-company.md` (the plugin's own `references/`, not this skill's; read it by that path, do not search for it). The first read sends the name or id the admin gave as `company`, never as `corporation_id`. Every later call sends that read's `meta.company.id` as `company`. Say the company's name once.

```
read_tool({"name": "cap_table__list__equity_plans",
           "arguments": {"company": "<company name or id>"}})
```

- The list gives executed plans. For plans that wait for board approval, send `"status": "draft"`. Send only `status` and `after`. When `next` is set, send it as `after` until it is null.
- A plan that poured its shares into another plan is not in the list. Find it in `poured_in_from` of the plan that received the shares. `available_quantity` can be more than `reserved_quantity` when other plans poured in. That is correct: show it as sent. A row with `parent_plan_id` is a sub-pool of that plan.

```
read_tool({"name": "cap_table__get__equity_plan",
           "arguments": {"company": <company>, "equity_plan_id": <equity_plan_id>}})
```

- `equity_plan_id` is the row's `equity_plan_id`. It is the only plan argument. It gives the plan's `terms` (plan term, grant term, exercise windows after termination), `amendments` (dates and reserved shares, oldest first; the first one approves the plan), `poured_in_from` and `poured_out_to`.

Match the plan the admin names to a row by its name. When several rows match, ask which one with `AskUserQuestion`. When none matches, read each plan of the list that has no `parent_plan_id`, and look for the name in its `poured_in_from`. When it is not there either, show the plan names and ask.

**A question: answer and stop.** Show `| Plan | Status | Share class | Reserved | Available | Expires |`, with each sub-pool under its parent and a terminated or expired plan marked. For one plan, add its terms, amendments and pour-overs. Write share numbers with thousands separators.

## Step 2: collect the inputs

1. Before a change to a plan, read the plan (Step 1), even when the admin gave every input. When that read gives `amendments: null`, stop here, as the rule *Only an admin changes plans* says: null means the user cannot change plans; an empty list is a draft plan, so go on. Before a new plan, read the share classes:

   ```
   read_tool({"name": "cap_table__list__share_classes",
              "arguments": {"company": <company>}})
   ```

2. Use the admin's words. Ask only for what is missing, in one `AskUserQuestion` with up to 4 questions. Send dates as `YYYY-MM-DD`, and share numbers as strings with no commas (`"1750000"`). For documents, do as [§ Documents](#documents) says.
3. For an increase or an amendment, `reserved_quantity` is the plan's **total after the change**: the reserved shares now plus the shares to add, or minus the shares to remove. For an amendment edit, it is that amendment's own reserved shares (from `amendments` of the plan read) after the correction. Show this calculation in one line. For a new plan it is the plan's size, and for a sub-pool the sub-pool's own size. A pour-over `quantity` is the number of shares that move.

## Step 3: preview

Preview only when the plan read gave a list in `amendments` (or for a new plan). Do not check Carta's date or pool rules yourself. Send the preview with the admin's values, with "today" as `meta.as_of` (see the rules above), and let Carta check them.

Call the preview of the action, with `company` and the inputs from Step 2 only. For example:

```
read_tool({"name": "cap_table__compute__increase_equity_plan_pool_preview",
           "arguments": {"company": <company>, "equity_plan_id": <equity_plan_id>, "reserved_quantity": "<total after>", "board_approval_date": "<YYYY-MM-DD>"}})
```

A preview returns `plan_id`, `status` (`draft` or `blocked`), `summary`, `side_effects` (each with a `label`), `checks` (each with `state` and `message`) and `expires_at`.

- When `status` is `blocked` (no `plan_id`), quote each check with `state: fail` word for word, and ask no approval. Say what the admin can change. Then stop: ask no other question. Never send the same preview again unchanged.
- **An error:** do as [references/plan-changes.md § Errors](references/plan-changes.md#errors) says, and ask no approval.

## Step 4: ask for approval

Ask one `AskUserQuestion` that names the action, the plan and the company, such as **"Increase the pool of 2021 Equity Incentive Plan at Acme Robotics?"**. For a pour-over, name the giving plan and the receiving plan: **"Change the pour-over of 2014 Stock Plan into 2024 Equity Incentive Plan at Acme Robotics?"**. It has two options: the action's approval option from [§ Actions](#actions) first, then **"Not now"**.

Put the preview's `summary` word for word, each `side_effects` label and each check with `state: warn` in the `preview` of the first option, never as text before the question. For a new pour-over (**Create pour-over**), say that the giving plan's draft sets move to the receiving plan and that a cancel does not move them back. On **"Not now"**, apply nothing and say that nothing changed.

## Step 5: apply

Only after the admin picks the action option, and only for the latest preview's plan:

```
cap_table__mutate__apply_plan({"company": <company>, "plan_id": "<plan_id>", "summary": <the preview's summary, unchanged>})
```

If `ToolSearch` found no apply tool, apply nothing and never fall back to `call_tool`: say "Carta's apply tool isn't available in this chat, so nothing was changed. Reconnect Carta and ask again."

When the result has a `task`, read `cap_table__get__task` with `company` and its `task_id` at once. While `done` is false, read it again: at most 3 reads, with no shell command to wait. Then say the change is still running. When it ends `failed`, `partially_failed` or `canceled`, quote its `error`, and never apply the plan again.

When the apply fails, do as [references/plan-changes.md § Errors](references/plan-changes.md#errors) says. When Carta says the plan expired or is stale, someone changed the plan: read the plan again (Step 1), and calculate a new total again from that read. Preview again with the same request, and ask for approval of the new preview: an earlier approval never covers a new plan.

## Step 6: read back

Read the plan again (Step 1); for a new plan or sub-pool, read the list. Show what Carta has now. Show a value as saved only when that read returns it. End with one line per change: what changed, on which plan and company.

## Documents

A new plan, an amendment and an amendment edit can take the plan document and the signed board and stockholder consents. This skill sends no file: an upload needs a shell, and this skill runs no shell command.

1. Never ask for a file, and never send a `plan_document_file_key`, `board_consent_file_key` or `stockholder_consent_file_key`. Preview without them.
2. When the admin gives or names a file, say that this chat cannot attach it: after the apply, they can add it on the plan's page in Carta.
3. When Carta's check asks for a document, quote it and ask no approval, as [Step 3](#step-3-preview) says. Then say where to finish in Carta: for a new plan, create the plan with its document there; for an amendment or an edit, add the document on the plan's page in Carta, then ask again.
