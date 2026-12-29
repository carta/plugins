---
name: carta-valuation-history
description: >-
  See a company's 409A and other valuations, and when the current one expires. Covers
  valuation history and current fair market value (FMV): 409A, EMI, CSOP or share price,
  and where to order or review a 409A. Use for questions about valuations, FMV, exercise
  prices, expiry, ordering a 409A or reviewing a draft. Not for entering an outside 409A
  (carta-manage-securities) or cross-portfolio comparisons — prefer a portfolio-benchmarks skill.
when_to_use: >-
  Use when asked about the current valuation, fair market value (FMV),
  common stock exercise price, when the current valuation expires or is
  still valid, how the FMV has changed over time, what the strike
  price should be for new option grants, how to order a new 409A, whether
  one is in progress, or how to review or accept a delivered draft. Covers US 409A companies and
  companies valued under EMI, CSOP or a share-price report. For
  aggregate FMV comparisons across multiple portfolio companies, prefer
  a portfolio-benchmarks skill. To enter a 409A another firm did, or an FMV
  the board set, use carta-manage-securities.
allowed-tools:
  - mcp__carta__call_tool
  - mcp__carta__read_tool
  - mcp__carta__list_contexts
  - mcp__carta__set_context
  - mcp__carta__list_accounts
  - mcp__carta__get_current_user
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__set_context
  - mcp__claude_ai_Carta__list_accounts
  - mcp__claude_ai_Carta__get_current_user
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__set_context
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_accounts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__get_current_user
  - AskUserQuestion
  - Read
---

<!-- carta:plugin-version -->
<carta-plugin>carta-cap-table:6.138.21</carta-plugin>

<!-- Part of the official Carta AI Agent Plugin -->

# Valuation History

Fetch a company's fair market value (FMV) history.

**FMV is not always a 409A.** A 409A is the US instrument; a UK company is valued under an **EMI** or **CSOP** agreement with HMRC, and other companies use a **share-price** report. Read whichever the company actually has, and never tell a company with a valid EMI valuation that it has none.

Send `_instrumentation_v2: {"surface": "<surface>"}` with every Carta tool call, as a parameter
of the tool next to `name` and `arguments`, never in `arguments`. `<surface>` is the closest of
`chat`, `cowork`, `code-terminal`, `code-desktop`, `code-remote`, `excel`, `sdk-cli`,
`sdk-typescript` and `sdk-python`, else `other`. Run no shell command for this or any other
`_instrumentation_v2` field: send `session_id` only when your system prompt already shows it.

## When to Use

- "What's our current valuation?" / "What's the current 409A?"
- "Show me the FMV history" / "Has the FMV changed recently?"
- "When does the valuation expire?" / "Is the valuation still valid?"
- "What's the exercise price for common stock?"
- "I want to order a 409A" / "Is my 409A in progress?" / "Review and accept the draft 409A"
- Not "Add the 409A our outside firm did": that entry is `carta-manage-securities`, which
  previews it before anything is saved.

## Prerequisites

Do not call `list_accounts` or ask which company before the first read: Carta finds the company. Reuse the company already resolved in this conversation unless this prompt names or numbers another. Else send the numeric id the user gave, else the company name as the user said it, else no `corporation_id` (Carta uses the user's only company). On an error, and for later calls, follow `${CLAUDE_PLUGIN_ROOT}/references/find-the-company.md` (the plugin's own `references/`, not this skill's; read it by that path, do not search for it). Its reads are cap table reads: reuse `meta.company.id` on later calls. On `ambiguous`, or `not_found` with companies in `did_you_mean`, ask with `AskUserQuestion` as its § Company errors says, never in plain text.

## Data Retrieval

```
read_tool({"name": "cap_table__list__valuations", "arguments": {"corporation_id": corporation_id, "size": 100}})
```

Do not send `type` or `status`: the point of this read is every source and every row at once. When `has_next` is true, call again with `after` set to `next` for the older rows.

## Key Fields

The rows are in `results`, newest `effective_date` first. Each row has:

- `price`: `{amount, currency}`. `amount` is the FMV per share, a decimal string (e.g. `"0.500000000000"`): parse it and trim trailing zeros before display. `currency` is the ISO code for **this row**: read it per row, never assume
- `source`: the instrument the row came from: `409a`, `emi`, `csop` or `share_price`
- `price_type`: `fmv` (409A), `amv` or `umv` (an HMRC EMI or CSOP report), `share_price` or `asc718`. An `asc718` row is an expense-accounting value: never give it as an exercise (strike) price
- `effective_date` / `expiration_date`: ISO `YYYY-MM-DD`
- `status`: `active` or `expired`, computed server-side. A row is still `active` on its `expiration_date`
- `share_class_name`: e.g. "Common", "Ordinary". A 409A report is one row, its common FMV; the other common classes it prices are in `other_share_class_names`

**AMV and UMV.** A single HMRC valuation produces **two** prices, both live at once: **AMV** (actual market value, discounted for restrictions on the shares) and **UMV** (unrestricted market value). They are not duplicates and one is not "the real one". Show both, labelled. If asked which applies to a specific grant, say that depends on the grant's terms and point the user to their equity advisor — the data does not record it, and the two carry different tax outcomes.

## Workflow

### Step 1 — Fetch Valuations

Call `cap_table__list__valuations` as in Data Retrieval.

### Step 2 — Identify the Current Valuation

Use the rows with `status: "active"`. Do **not** re-derive live-vs-expired from dates: the server applies per-source rules (a share-price report has its own state; a null expiration means open-ended) that a date comparison gets wrong. Where you do sort, sort on **parsed dates**, never raw strings.

If more than one row is active, they are all current — an AMV/UMV pair, or several share classes. Present them all rather than picking one. If no row is active, say there is no current valuation, and lead with the latest expired row, flagged as expired.

### Step 3 — Check Expiration

- Within 90 days of today — **flag as a time-sensitive action item**, not just a data point: bold it, give the exact days remaining, and recommend starting renewal now (especially if a financing round is in progress, since closing will likely push past the expiry date).
- Already past — flag as expired, and say it must not be used to price new grants.
- No `expiration_date` — say it does not expire on a fixed date rather than inferring one.

Then present the results as in Presentation.

## Ordering, status and reviewing a 409A

These asks are about a 409A the company orders from Carta, not about the valuations already on
file. Ordering and reviewing happen on two pages in Carta; this skill reads and links, and never
orders, accepts, previews or saves.

Read the company's open requests first:

```
read_tool({"name": "cap_table__list__valuation_requests", "arguments": {"corporation_id": corporation_id}})
```

`results` has one row per open request (ordered or in progress) with its `status`. An empty list
means no open request. Take the Carta address from the scheme and host of the read's
`meta.web_url`; with none, call `get_current_user` and use its `base_url`. Never hardcode a host. The
company id is `corporation_id` from the read (or `meta.company.id`), never typed from memory. The
**dashboard** is `<base>/corporations/<corporation_id>/409A/` and the **order form** is
`<base>/corporations/<corporation_id>/409A/request/`.

| The user | Do |
|---|---|
| Wants to order a 409A, and `results` is not empty (request open) | Say a 409A request is already open, give its `status`, and link only the dashboard. Do not include the `/409A/request/` URL anywhere in your reply — not for later, and not for an old or stalled request. |
| Wants to order a 409A, and `results` is empty (no open request) | Say no 409A request is open, link the order form, and say a company editor is needed to place the order. |
| Asks where a 409A stands | Give each open request's `status` as the read returned it, or say none is open, and link the dashboard. Never guess a status. |
| Has a delivered draft to review or accept | Link the dashboard: "Review 409A report" and the accept step are there. Say the review and acceptance happen in Carta. |

A company without a 409A subscription is sent to the subscribe page when it opens the dashboard:
say so when the read or the user shows it has none.

## Gates

**Required inputs**: none before the first read. The company comes from Prerequisites (omitted, a name, or `meta.company.id`).

**AI computation**: No — this skill presents Carta data directly.

## Presentation

**Format**: Table + trend summary

**BLUF lead**: Lead with the current FMV per share — with its currency and source — and its effective/expiration dates, before showing the history table.

**Sort order**: By `effective_date` descending (most recent first).

**Date format**: MMM d, yyyy (e.g. "Jan 15, 2026").

**Currency**: format `price` with **the row's own `currency`**. Never default to USD — a GBP valuation shown as dollars is a reporting error, not a cosmetic one. Put the ISO code before every amount (`USD 23.71`), in the table and in the prose, also when all rows are in USD. Do not use a currency symbol such as `$` or `£`.

| Effective | Expires | FMV/Share | Type | Source | Share Class | Status |
|-----------|---------|-----------|------|--------|-------------|--------|
| Jan 15, 2026 | Jan 14, 2027 | GBP 0.50 | AMV | EMI | Ordinary | Current |
| Jan 15, 2026 | Jan 14, 2027 | GBP 0.75 | UMV | EMI | Ordinary | Current |
| Apr 25, 2024 | Apr 24, 2025 | USD 12.61 | FMV | 409A | Common | Expired |

Drop the Type and Source columns when every row shares the same values (a US-only company gets back its familiar 409A table). If multiple share classes exist, group by share class name.

Do not make a chart, also when the user asks for one: no text bars, no script and no file. FMV values in mature companies cluster near the maximum, so every bar looks the same. When the user asks for a chart, show the table and say in one sentence that this skill shows FMV history as a table. After the table, add a one-line trend summary:
> FMV has grown **Nx since YYYY**, with [acceleration/steady growth] since [year].

**Only compare like with like.** A growth multiple across two currencies, or one that mixes an AMV with a UMV, is meaningless. Compute the trend within a single currency *and* a single `price_type`; if the series spans more than one, give a line for each or omit the trend.

## Error Handling

| Situation | What to do |
|---|---|
| 403, `role_required` or access denied | Say the user's role can't see this company's valuations. Do not retry. |
| Response too large on a grants, notes or data warehouse read | This skill needs only the valuations command. For a list of grants or notes, use carta-reporting. |
| Company error | Follow *Company errors* in `${CLAUDE_PLUGIN_ROOT}/references/find-the-company.md`. |

## Caveats

- Valuations are point-in-time snapshots — a material event (e.g. a new financing round) can invalidate a current valuation before its expiration date.
- This skill reads valuations; it cannot create or update one. A US 409A done outside Carta, or an FMV the board set, is entered with `carta-manage-securities`, which previews it first. Ordering a 409A from Carta uses the order form above. A non-US valuation is added on the international valuations dashboard in Carta, not the 409A ledger.
