---
name: carta-stock-comp-expense
description: >-
  Give a company's ASC 718 stock comp (SBC) expense for a period from the expense reports
  Carta already ran, with its download links and data errors, and runs a missing report on a yes.
  Use for SBC expense, "book Q3 SBC", expense through a date, report errors or its journal entry.
  Never estimates expense from grants.
when_to_use: >-
  Use when asked for stock-based compensation or stock comp expense, ASC 718 or SBC expense,
  the latest expense report, expense through a date ("through 9/30", "for Q3"), what to book
  for SBC this quarter, the journal entry or debit/credit for stock comp, expense by department
  or cost center, errors in a stock comp report, to run or refresh a stock comp report, or to
  calculate SBC expense from grant data. Not for a grant's vesting
  schedule (carta-grant-vesting) or 409A and FMV (carta-valuation-history).
allowed-tools:
  - mcp__carta__call_tool
  - mcp__carta__read_tool
  - mcp__carta__search_tools
  - mcp__carta__list_contexts
  - mcp__carta__set_context
  - mcp__carta__list_accounts
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__search_tools
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__set_context
  - mcp__claude_ai_Carta__list_accounts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__search_tools
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__set_context
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_accounts
  - AskUserQuestion
  - Read
---

<!-- carta:plugin-version -->
<carta-plugin>carta-cap-table:6.136.10</carta-plugin>

<!-- Part of the official Carta AI Agent Plugin -->

# Stock Comp Expense

Give the ASC 718 stock-based compensation expense from the reports the company already ran in
Carta's Financial Reporting.

**Never estimate ASC 718 expense yourself.** Not from grants, vesting schedules, fair values or
any other data, and not as a "rough" or "approximate" figure. The expense depends on fair value
assumptions, forfeiture rates, attribution and modifications that only the report applies, and a
figure you work out will not match the company's books or its auditor. If no report covers the
period, say so and point to running one.

Send `_instrumentation_v2: {"surface": "<surface>"}` with every Carta tool call, as a parameter
of the tool next to `name` and `arguments`, never in `arguments`. `<surface>` is the closest of
`chat`, `cowork`, `code-terminal`, `code-desktop`, `code-remote`, `excel`, `sdk-cli`,
`sdk-typescript` and `sdk-python`, else `other`. Run no shell command for this or any other
`_instrumentation_v2` field: send `session_id` only when your system prompt already shows it.

## When to Use

- "What's our stock comp expense for Q3?" / "SBC expense through 9/30"
- "Get the latest SBC expense report"
- "Book Q3 stock-based compensation expense"
- "What's the journal entry for stock comp this quarter?"
- "Are there errors in the Q3 stock comp report?" / "Run the Q4 stock comp report"
- "Calculate this month's ASC 718 expense from our grants"

## Prerequisites

Do not call `list_accounts` or ask which company before the first read: Carta finds the company. Reuse the company already resolved in this conversation unless this prompt names or numbers another. Else send the numeric id the user gave, else the company name as the user said it, else no `company` (Carta uses the user's only company). On an error, and for later calls, follow `${CLAUDE_PLUGIN_ROOT}/references/find-the-company.md` (the plugin's own `references/`, not this skill's; read it by that path, do not search for it). Its reads are cap table reads: reuse `meta.company.id` on later calls.

## Data Retrieval

```
read_tool({"name": "cap_table__list__expense_reports", "arguments": {"company": company}})
```

One row per report, from every Financial Reporting scenario, latest period first:

```json
{
  "results": [
    {
      "id": 42,
      "name": "Q3 2026",
      "scenario_id": 7,
      "scenario_name": "Default",
      "period_start": "2026-07-01",
      "period_end": "2026-09-30",
      "status": "ready",
      "expense_recognized": {"amount": "12500.00", "currency": "USD"},
      "is_final": true
    }
  ],
  "next": null,
  "meta": {"web_url": "<the Financial Reporting page in Carta>"}
}
```

## Workflow

### Step 1 — Read the reports

Call `cap_table__list__expense_reports` first, for every question this skill covers, before any
other read. This also applies to a period in the future: Step 5 reads the scenarios only after
this read, and picks the scenario from its rows. Do not read grants, RSUs, vesting or
valuations (`cap_table__list__grants`, `cap_table__list__rsus`, `cap_table__get__security`, `cap_table__list__valuations`) to answer an expense question.

When the period asked isn't on the page and the response has a `next`, send it as `after` and
read the next page before saying no report covers it.

### Step 2 — Pick the period

- A quarter, month or year ("Q3", "September", "2026"): use the row whose `period_start` and
  `period_end` are its bounds (Q3 2026 is Jul 1 – Sep 30, 2026, unless the row Carta named for
  that period, such as "Q3 2026" or "FY2026" for a company with another fiscal year, has other
  bounds). A
  row that ends on the same date but starts on another (a monthly or year-to-date report) is
  not that period: list such rows with their own periods and follow *No row for the period
  asked* (Step 5). Never pro-rate a report.
- Only an end date ("through 9/30"): show every row ending on that date with its own period,
  and ask which one the user means. With one such row, use it and name its period.
- Always name the report's own period (`period_start` – `period_end`) with its expense.
- No period named: the latest row whose `status` is `ready`.
- Several scenarios with a row for that period: prefer the one marked final (`is_final`), and
  name the scenario. If none is final, show each scenario's row and ask which one the user books.

### Step 3 — Answer

Give `expense_recognized` with its own `currency`, the period, the scenario and whether the
report is final. Then link `meta.web_url`, where the full report is.

### Step 4 — Report files and errors

For the report you answered from, when the user wants its detail, files or errors (or after the
total, to link the files). Per-award lines, a department split or the journal entry start at
*Lines, department split and journal entry* below, with its `search_tools` call, not here:

```
read_tool({"name": "financial_reporting__get__report-review", "arguments": {"corporation_id": corporation_id, "scenario_id": scenario_id, "period_end": period_end}})
```

`corporation_id` is `meta.company.id` from the expense read; `scenario_id` comes from the report
row and `period_end` is its `period_end`. Give the download links the read returns (the Expense Details file holds the per-award lines, the cost center split and the
journal entry) and `awards_with_errors`. When the user asks which awards have errors:

```
read_tool({"name": "financial_reporting__list__report-errors", "arguments": {"corporation_id": corporation_id, "scenario_id": scenario_id, "period_end": period_end}})
```

Name the errors it returns and say the full list is in the report's Errors tab. Never fix,
exclude or recalculate awards. If a read is refused (see *A report read is refused* under
Error Handling), follow that row.

### Step 5 — No report for the period

This is the only rule for a period no report covers. When no row covers it (after reading every
page), give no figure and estimate nothing. In this order:

1. Read the company's scenarios and pick the one its existing reports come from (the scenario
   of the rows you read); if that is unclear, ask which one. If the read is refused (see *A
   report read is refused* under Error Handling), no run can be offered: follow that row.

   ```
   read_tool({"name": "financial_reporting__list__scenarios", "arguments": {"corporation_id": corporation_id}})
   ```

2. If that scenario has `run_report_disabled_reason`, say why a report can't run and stop.
   Another scenario's reason does not matter.
3. Read `financial_reporting__get__report-progress` for it. Start nothing while a report is
   `in_progress`: say it is still running and answer from Step 3 once it is done.
4. `period_end` is the last day of the period the user asked for: the end date they gave, or
   the last day of the quarter, month or year they named (Sep 30, 2026 for Q3 2026).
   `financial_reporting__execute__run-report-chain` runs every period of the scenario that has no
   report yet, up to `period_end`. Name each of those periods, with the scenario. If none of
   them is the period asked (the scenario reports by another period, or none is missing), offer
   no run: say no run produces that period, give `meta.web_url` and stop.
5. Ask the user to confirm, naming the scenario and the `period_end` date the run goes up to.
   Run nothing before a yes.
6. After a yes, run it once:

   ```
   call_tool({"name": "financial_reporting__execute__run-report-chain", "arguments": {"corporation_id": corporation_id, "scenario_id": scenario_id, "period_end": period_end}})
   ```

   Follow it with `financial_reporting__get__report-progress`, reading it again until it
   finishes, at most 20 reads; then answer from Step 3. Run no shell command (such as `sleep`)
   to wait between reads: each read takes a few seconds. After 20 reads still `in_progress`,
   say the report is still running and link `meta.web_url`. Marking a report final is not possible here: say
   it is done in Carta's Financial Reporting app.

## Lines, department split and journal entry

The expense read gives the total for each period only. For lines per award, a split by
department or cost center, or the journal entry, use the report's contents when your tools
have them: call `search_tools({"query": "expense report lines journal entry"})` once and look
for `financial_reporting__list__expense-lines`. When it is not in the results, say these are in
the report's Expense Details download (Step 4) and link it; without the link, give
`meta.web_url`. Never build them yourself from grant data.

Both reads take the row's `scenario_id` (from Step 2) and its `period_end`; `corporation_id` is
`meta.company.id` from the expense read:

```
read_tool({"name": "financial_reporting__list__expense-lines", "arguments": {"corporation_id": corporation_id, "scenario_id": scenario_id, "period_end": period_end}})
read_tool({"name": "financial_reporting__get__journal-entry", "arguments": {"corporation_id": corporation_id, "scenario_id": scenario_id, "period_end": period_end}})
```

- **Lines** ("show all expenses from the Q3 report"): each line is one award, with its
  `period_expense` for the report's period and its `cumulative_expense` to the period's end.
  Quote `report_total` as the report's expense. Never add up lines for a total: each line is
  rounded on its own. Filter with `award_type` (as the lines name it, such as `RSU`) or
  `cost_center`. When `next_offset` is null, show every line. Otherwise show this page with
  `report_total`, say the report has more lines, and give `meta.web_url` for the full list in
  the report's Expense Details file. Read the next page (`offset` set to `next_offset`) only
  when the user asks for more.
- **By department or cost center**: quote `expense_by_cost_center`. Never quote
  `filtered_period_expense` as a department's expense: with a `cost_center` filter it counts
  each matching award's whole period expense, and an award can be charged to several.
- **Journal entry**: give its `lines` (debit and credit) as a table with `total`. The accounts
  are generic labels; say the user maps them to their own general ledger accounts.
- **404 `contents_unavailable`**: the report's details aren't stored. Say so, and give the
  download from `financial_reporting__get__report-review` (Step 4) or `meta.web_url`.

## Gates

**Required inputs**: none before the first read. The company comes from Prerequisites.

**AI computation**: No — this skill presents Carta's calculated expense, lines and journal
entry, never its own.

## Presentation

**BLUF lead**: the period's expense with its currency, e.g. "Stock comp expense for Jul 1 – Sep
30, 2026 is USD 12,500.00 (Default scenario, final)."

**Date format**: MMM d, yyyy (e.g. "Sep 30, 2026").

**Currency**: format each amount with its own `currency`. Never hardcode `$` and never default
to USD. Never add amounts in different currencies.

For several periods, a table, latest first:

| Period | Scenario | Expense | Status | Final |
|---|---|---|---|---|
| Jul 1 – Sep 30, 2026 | Default | USD 12,500.00 | Ready | Yes |

## Error Handling

| Situation | What to do |
|---|---|
| `workflow_unavailable` | The company doesn't have Financial Reporting. Say Carta's Financial Reporting calculates ASC 718 expense from the cap table, and give the link in the error's `fix`. Do not estimate the expense instead, and do not retry. |
| No row for the quarter, month or year asked, or only rows for a different period (a month, year to date) | Say no report covers exactly that period. List the reports nearest to it with their own periods and expense, never relabelled as the period asked, then follow Step 5. |
| Only an end date asked and no row ends on it | Say no report ends on that date, list the nearest reports with their own periods, then follow Step 5. |
| `status` is `running` | Say the report is still calculating and give `meta.web_url`. Do not quote a number. |
| `status` is `failed` | Say the report failed, and give `meta.web_url` to review it. |
| A report read is refused (`financial_reporting__*` answers "not enabled for this user", 403 or no access) | Do not retry and use no other tool. Keep the answer from Step 3, or Step 5's "no report covers that period". The expense read worked, so the user can see Financial Reporting: say only that the report's detail can't be read from this chat. Never say the user, their account or their role lacks access or isn't enabled, and never suggest an admin turn something on. Say the report's files (Expense Details, with the per-award lines, cost center split and journal entry) and its errors are on the Financial Reporting page in Carta, and link `meta.web_url`. Offer no run; never estimate. |
| `cap_table__list__expense_reports` answers 403 or access denied | Say the user's role can't see Financial Reporting for this company. Do not retry. |
| Company error | Follow *Company errors* in `${CLAUDE_PLUGIN_ROOT}/references/find-the-company.md`. |

## Caveats

- A report runs only after the user says yes (Step 5); recalculating one and marking it final happen in Carta.
- A report that isn't final can still change if it is recalculated. Say so when you quote it.
