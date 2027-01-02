---
name: carta-market-benchmarks
description: >-
  Compare deal terms across your own portfolio companies, like SAFE caps and pool
  sizes. Computes portfolio benchmarks from the companies you can see in Carta:
  median, average, typical and range. Returns aggregate numbers and percentiles, not
  raw per-company listings.
when_to_use: >-
  Use when asked what's typical for a metric across the portfolio, what's normal at a
  given stage, what the median value is, what the average comes out to, what range a
  metric falls in across the portfolio, or how a specific deal's terms stack up
  against portfolio norms. Covers option pool sizing, SAFE valuation caps, SAFE
  discount rates, round sizes by stage, and similar structural metrics. Not for
  Carta-wide market or peer data (how a valuation compares to other companies at the
  same stage), fund performance benchmarks by vintage (TVPI, DPI, IRR, MOIC), or pay
  benchmarks: for pay, prefer a compensation-benchmarks skill. For raw cross-company
  data tables without computed statistics, prefer a multi-company raw-data skill. For
  time-based risk detection across companies, prefer a portfolio-alerts skill.
allowed-tools:
  - mcp__carta__call_tool
  - mcp__carta__read_tool
  - mcp__carta__list_contexts
  - mcp__carta__set_context
  - mcp__carta__list_accounts
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__set_context
  - mcp__claude_ai_Carta__list_accounts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__set_context
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_accounts
  - AskUserQuestion
  - Read
---

<!-- carta:plugin-version -->
<carta-plugin>carta-cap-table:6.138.54</carta-plugin>

<!-- Part of the official Carta AI Agent Plugin -->

# Market Benchmarks

Compute portfolio-wide benchmarks from your own Carta data: option pool sizes, SAFE valuation caps, and round sizes. Useful for sanity-checking a new deal's terms against your existing portfolio.

> **Note:** This reflects your firm's portfolio, not Carta-wide market data. Present results as "portfolio benchmarks" not "market data."

Send `_instrumentation_v2: {"surface": "<surface>"}` with every Carta tool call, as a parameter
of the tool next to `name` and `arguments`, never in `arguments`. `<surface>` is the closest of
`chat`, `cowork`, `code-terminal`, `code-desktop`, `code-remote`, `excel`, `sdk-cli`,
`sdk-typescript` and `sdk-python`, else `other`. Run no shell command for this or any other
`_instrumentation_v2` field: send `session_id` only when your system prompt already shows it.

## Prerequisites

No inputs required — this skill loops the full portfolio automatically.

## Data Retrieval

### Portfolio Enumeration

Call `list_accounts`. Filter to `corporation_pk:` accounts. Extract up to 20 numeric corporation IDs. If more than 20 companies exist, follow `${CLAUDE_PLUGIN_ROOT}/references/portfolio-over-20.md` (the plugin's own `references/`, not this skill's; read it by that path, do not search for it).

### Per-Company Commands

For each company, the relevant commands are:

- `read_tool({"name": "cap_table__list__ownership", "arguments": {"corporation_id": corporation_id, "size": 100}})` -- option pool data (rows by share class, plan and block)
- `read_tool({"name": "cap_table__get__convertible_notes", "arguments": {"corporation_id": corporation_id}})` -- SAFE/note terms (summary includes min/max/average price_cap, avg_discount, by_type)
- `read_tool({"name": "cap_table__list__financings", "arguments": {"size": 100, "corporation_id": corporation_id}})` -- round sizes (one row per share class or note block, latest `closing_date` first)

The convertible-notes call defaults to `detail=summary`, and the other two return aggregates. The only per-instrument read is the cap-currency read below, paged, only for a company whose summary does not say its cap currencies:

- `read_tool({"name": "cap_table__get__convertible_notes", "arguments": {"corporation_id": corporation_id, "detail": "full"}})` -- one row per SAFE or note in `instruments[]`, each cap with its own currency

> **Parallel execution**: `read_tool` is read-only, so Claude Code runs parallel calls concurrently. Issue ALL calls for ALL companies in a single response — do NOT loop company-by-company. See Workflow Step 2.

## Key Fields

From cap table (option pool), numbers as decimal strings:
- `results[]` rows with `kind` `"option_plan"`, field `authorized_shares`: shares authorized per plan
- `summary.total_fully_diluted`: total fully diluted share count
- A non-null `next` means more rows: send it as `after` and read the next page

From convertible notes (summary):
- `min_price_cap`, `max_price_cap`: lowest and highest valuation cap
- `median_price_cap`: **despite its name, this is the average (mean) cap**, not the median. It averages every instrument the company holds, whatever its status. Call it the company's average cap.
- `price_cap_currencies`: the distinct currencies the company's caps are stated in, and `price_cap_currencies_match`: `true` when there is at most one. When `price_cap_currencies_match` is `false`, the min, average and max mix currencies and mean nothing. When both fields are absent, the cap currency is unknown.
- `avg_discount`: average discount rate
- `by_type`: instrument counts keyed by type (`SAFE`, `Convertible Note`, `Convertible Equity`, `ASA`)
- `total_dollar_amount`: total invested across all instruments

From convertible notes (`detail=full`, `instruments[]`, one row per SAFE or note), read only for the cap currency:
- `price_cap`: the instrument's cap, null when it has none
- `valuation_cap_currency`: the currency its cap is stated in; `currency`: the currency of the amount invested
- `has_next`: `true` when more rows follow; `next`: the `page` and `page_size` of the next call

From financing history (`results[]`, one row per share class or note block):
- `kind`: `share_class` (a priced round) or `note_block` (SAFEs or notes)
- `name`: share class (the round)
- `closing_date`: when the round closed
- `cash_raised`: a list of `{amount, currency}`, one per currency, amounts as decimal strings — `[]` for classes that raised no cash (e.g. common stock)

## Workflow

### Step 1 — Get Portfolio

Call `list_accounts`. Filter to `corporation_pk:` accounts. Extract up to 20 numeric corporation IDs.

### Step 2 — Collect Data for All Companies (parallel)

Issue ALL calls for ALL companies **in a single response** — do NOT loop company-by-company. Each call is independent and will execute concurrently.

For example, with 5 companies and all 3 data types, issue all 15 calls at once:

```
read_tool({"name": "cap_table__list__ownership", "arguments": {"corporation_id": 1, "size": 100}})
read_tool({"name": "cap_table__get__convertible_notes", "arguments": {"corporation_id": 1}})
read_tool({"name": "cap_table__list__financings", "arguments": {"size": 100, "corporation_id": 1}})
read_tool({"name": "cap_table__list__ownership", "arguments": {"corporation_id": 2, "size": 100}})
read_tool({"name": "cap_table__get__convertible_notes", "arguments": {"corporation_id": 2}})
read_tool({"name": "cap_table__list__financings", "arguments": {"size": 100, "corporation_id": 2}})
... (all companies)
```

Then from the results:

**Cap table by share class** (for option pool %):
- From the `results[]` rows with `kind` `"option_plan"`: sum `authorized_shares` across all plans
- From `summary.total_fully_diluted`: compute option pool % = option_pool_authorized / total_fully_diluted

**SAFE / convertible note terms** (summary):
- Use each company's `median_price_cap` as its **average** cap, and `min_price_cap` / `max_price_cap` for the range
- When a company's summary has neither `price_cap_currencies` nor `price_cap_currencies_match`, its cap currency is unknown: never assume the company's currency. Issue the `detail: "full"` read for every such company in one response, in parallel, as in Step 2's first batch. While a company's response has `has_next`, call it again with the `page` and `page_size` from `next`. From all its rows with a `price_cap`, take the distinct cap currencies (each row's `valuation_cap_currency`, else its `currency`). One distinct currency is that company's cap currency; more than one is treated as `price_cap_currencies_match` `false`
- Leave out of the cap benchmark every company whose `price_cap_currencies_match` is `false`, and show none of their cap figures. Name them all in one caveat line below the tables, word for word: `- **Left out:** <company>, <company>. Their valuation caps are stated in more than one currency.` For one company, write `Its` in place of `Their`. When you leave out no company for this reason, omit the line
- A company's cap currency is the one entry of `price_cap_currencies`, else the one currency of its capped rows
- Use `avg_discount` for discount benchmarks
- Use `by_type` to count instruments by type per company

**Financing history**:
- Last priced round = the `share_class` row with the latest `closing_date` whose `cash_raised` is not empty
- Its size = that row's `cash_raised` amount

### Step 3 — Compute Summary Statistics

For each metric, compute across companies that have data:
- **Median**, **min**, **max**
- Skip companies with no data for a given metric (don't count as zero)
- Benchmark each money metric (SAFE caps, round sizes) within one currency only, the most common one across the portfolio, and name the companies left out because their figures are in another currency — never convert an amount, and never add or compare amounts across currencies

Metrics:
- Option pool % (fully diluted)
- SAFE valuation cap — the portfolio median of each company's average cap
- Last priced round size

### Step 4 — Present Results

See Presentation section.

If the user asks about a specific company ("how does Acme's option pool compare?"), show that company's value alongside the portfolio median.

## Gates

**Required inputs**: None — portfolio enumeration is automatic.

**AI computation**: Yes — portfolio benchmark statistics (median, min, max for option pool sizes, SAFE caps, round sizes) are AI-derived from aggregated cap table data.
Before you fetch data or compute, call `AskUserQuestion` (never plain text) with: "No saved Carta model matches these terms. I can compute portfolio benchmarks using AI — this would be Claude's analysis, not Carta data. Would you like me to proceed?" If the user says no, stop: no output, no fallback. If the user says yes, start the computed output with:

> ⚠️ **Claude's analysis** — computed from cap table data, not from a saved Carta model. Verify with counsel before relying on these numbers.

**Subagent prohibition**: Not applicable.

## Presentation

**Format**: Benchmark tables grouped by metric

**BLUF lead**: Lead with the number of companies analyzed and the most notable finding (e.g., "median option pool is 12.5% across 14 of your portfolio companies").

**Heading**: Put the heading `**Portfolio Benchmarks (N companies)**` word for word above the tables, also when you show one metric or a sample of the portfolio.

**Sort order**: By metric name (Option Pool, SAFE Caps, Round Sizes).

**Currency**: EUR in the example stands for the currency each benchmark is computed in. Read it from the data, and write its ISO code before every amount, as the example does (`EUR 8,000,000`, `EUR 3M`): never a symbol such as `$` alone, and never the code only in a heading.

**Portfolio Benchmarks (N companies)**

**Option Pool Size (% Fully Diluted)**
| Metric | Value |
|--------|-------|
| Median | 12.5% |
| Range  | 8% – 20% |
| Companies with data | 14 |

**SAFE Valuation Caps**
| Metric | Value |
|--------|-------|
| Median of company average caps | EUR 8,000,000 |
| Range  | EUR 3M – EUR 25M |
| Companies with SAFEs or notes | 9 |

**Last Priced Round Size**
| Metric | Value |
|--------|-------|
| Median | EUR 5,000,000 |
| Range  | EUR 500K – EUR 30M |
| Companies with priced rounds | 10 |

- **Left out:** <company>, <company>. Their valuation caps are stated in more than one currency.

## Error Handling

| Situation | What to do |
|---|---|
| A call fails for one company (403, `role_required` or any other error) | Count that company as "no data" for that metric and carry on. Do not retry it, and do not look for another tool to fill the gap. List the skipped companies in the caveats. |
| 403, `role_required` or access denied on every company | Say the user's role can't see cap table data for these companies. Stop. |
| `list_accounts` returns one company | Say a portfolio benchmark needs more than one company. Show that company's own values only. |
| Response too large | Do not send `detail: "full"` or `raw`, except the paged cap-currency reads for a company whose summary does not say its cap currencies. The default summary has every other field this skill uses. |
| The user asks for Carta-wide market data, peer companies, or fund returns by vintage | Say this skill compares only the user's own portfolio companies, and offer that. For pay, use carta-compensation-benchmarks. Never present portfolio numbers as market data. |

## Caveats

- Portfolio data reflects point-in-time API calls, not a single atomic snapshot
- Companies with restricted permissions may have incomplete data — name the companies skipped for a failed call
- SAFE caps are per-company averages across every convertible instrument, not per-SAFE medians
- Rate limit: maximum 20 companies per invocation
- This reflects your firm's portfolio, not Carta-wide market data — present results as "portfolio benchmarks" not "market data"
