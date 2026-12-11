---
name: carta-compensation-scorecard
description: >-
  See how your employees' pay compares to market: the Carta Total Compensation scorecard,
  as a company rollup (what % of employees are below, at or above
  market) or a per-employee table (compa-ratio, percentile, market band). Use when the
  user compares their own employees' pay or equity to market or Carta benchmarks, e.g.
  "scorecard", "how is our comp positioned", "are we paying market", "who's below
  market", "which employees are below P50", "is [employee] underpaid", "compare our
  employees' pay to benchmarks", "our salaries vs Carta benchmarks by level", "gap to
  p50", "pressure-test our pay bands", "our internal pay bands vs benchmarks", "pay
  adjustment analysis". Outside Claude Code, also use it for a dashboard of employee pay
  vs market. Do NOT use for a role's market rate (use carta-compensation-benchmarks), job
  classification (use carta-compensation-rolematcher), or fund performance scorecards.
version: 0.1.0
model: sonnet
allowed-tools:
  - mcp__carta__call_tool
  - mcp__carta__read_tool
  - mcp__carta__search_tools
  - mcp__carta__list_accounts
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__search_tools
  - mcp__claude_ai_Carta__list_accounts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__search_tools
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_accounts
  - AskUserQuestion
  - Read
---

<!-- carta:plugin-version -->
<carta-plugin>carta-cap-table:6.133.10</carta-plugin>

# CTC Scorecard

Show how a corporation's compensation stacks up against market — at the corp level (band distribution rollup) or at the employee level (per-employee compa-ratio table) — using Carta Total Compensation data.

This skill calls compensation-service's scorecard endpoints (the same endpoints the CTC in-product UI uses) and renders the result in chat. By construction, the output matches what the customer sees in their CTC product surface.

> **CRITICAL — Casing rule for ALL user-facing CTC values.**
>
> Render CTC taxonomy values in **Title Case** display form, never the UPPER_SNAKE_CASE API enums. Matches the carta-compensation-rolematcher and carta-compensation-benchmarks convention so the plugin's voice is consistent across skills.
>
> | Field | Use in user-facing text | Never |
> |---|---|---|
> | Job area | the job's `label` from `compensation:get:filter_options` | the job's `value` |
> | Focus | `DevOps and Site Reliability`, `Account Executive`, `Financial Planning and Analysis` — the exact API focus value, the same in text and in the API call | `devops and site reliability`, `ACCOUNT_EXECUTIVE`, `fp&a` — wrong in text and in the API call |
> | Level | Title Case of the level's `value` (`Mid 1`, `Senior 1`, `VP 1`, `C-Level`) | the level's `value` from `compensation:get:filter_options` |
> | Track | `IC`, `Manager`, `Executive`, `Unknown` | `ic`, `manager`, `executive`, `UNKNOWN` |
> | Band | `Low`, `Mid`, `High` | `low`, `mid`, `high` |
>
> The `value` forms (UPPER_SNAKE_CASE) are **only** for machine handoff to MCP commands (the `job_filters` parameter). Switch to the labels before any value reaches the user. The `leader` parameter is a boolean.
>
> **Bands — a response `score` is `LOW`, `MID` or `HIGH`.** A band says where an employee's compa-ratio sits against the market range for their role: `LOW` is below the range, `MID` is within it, `HIGH` is above it. It is not a percentile, so a percentile-specific ask ("below P50", "above P75") is not a band ask — see *Percentile asks* in Step 4b.
>
> | Response value | Display | Maps to user phrasing |
> |---|---|---|
> | `LOW` | `Low` | "below market" |
> | `MID` | `Mid` | "at market" |
> | `HIGH` | `High` | "above market" |
>
> Parse `LOW` / `MID` / `HIGH` from response `score` fields. The values to *send* as the `score` filter come from `params.score[].value` in Step 2b. **Display the actual band (`Low` / `Mid` / `High`) in tables** — do not relabel it to "Below market". When the user *asked* for a band by market phrasing (e.g. "show me below-market employees"), echo their phrasing in the surrounding prose AND map it through `params.score`, e.g. *"Here are your below-market (Low) employees:"* — but the per-row Band column still shows `Low`.

> **Use MCP, not CLI.** Every API call in this skill goes through the carta MCP. Do not shell out to the `carta` CLI — that bypasses the formatters, the 403 handler, and the attribution requirement.
>
> **⚠️ Every compensation command goes through `read_tool` — copy the tool names exactly.**
>
> Examples below use the shorthand `read_tool({...})` — read it as `mcp__carta__read_tool({"name": ..., "arguments": {...}})`.
>
> The tool name is the command name with **colons turned into `__`. Hyphens and underscores inside a segment stay as they are.** The names are irregular, so never guess one:
>
> | Command | Tool name (pass as `name`) | ✗ Not a real tool |
> |---|---|---|
> | `compensation:get:subscription_status` | `compensation__get__subscription_status` | — |
> | `compensation:get:filter_options` | `compensation__get__filter_options` | — |
> | `compensation:get:plan` | `compensation__get__plan` | — |
> | `compensation:get:employee-scorecard` | `compensation__get__employee-scorecard` (**hyphen**) | `compensation__get__employee_scorecard` → *"Unknown tool"* |
> | `compensation:get:corporation-scorecard` | `compensation__get__corporation-scorecard` (**hyphen**) | `compensation__get__corporation_scorecard` → *"Unknown tool"* |
> | `context_tools:get:profile` | `context_tools__get__profile` | — |
> | `cap_table:list:stakeholders` | `cap_table__list__stakeholders` | — |
>
> Arguments go in **`arguments`** (not `params`), and `page_size` is **snake_case**.

> **Showing employee names is correct.**
>
> CTC customers viewing their own corporation's scorecard already see every employee's name, title, and pay in the CTC product UI. The general "never show PII" rule applies to Carta *staff* browsing customer data, not to a customer browsing their own roster. Surface employee names verbatim in tables — redacting them would be a regression from the product.

Send `_instrumentation_v2: {"surface": "<surface>"}` with every Carta tool call, as a parameter
of the tool next to `name` and `arguments`, never in `arguments`. `<surface>` is the closest of
`chat`, `cowork`, `code-terminal`, `code-desktop`, `code-remote`, `excel`, `sdk-cli`,
`sdk-typescript` and `sdk-python`, else `other`. Run no shell command for this or any other
`_instrumentation_v2` field: send `session_id` only when your system prompt already shows it.

## When to Use

### Corporation-level rollup (derive from `compensation:get:employee-scorecard` — see Step 4a)

- *"How is our compensation positioned overall?"*
- *"Show me our comp scorecard"*
- *"Are we paying market?"*
- *"What's our market posture?"*
- *"Give me the band distribution for our employees"*

The corp-level band distribution is derived from the employee endpoint (matching the CTC product). Use `compensation:get:corporation-scorecard` **only** to compare a draft plan against the active plan — see Step 4a.

### Per-employee scorecard (use `compensation:get:employee-scorecard`)

- *"Show me which employees are below P50"* (a percentile ask — see *Percentile asks* in Step 4b)
- *"Who's below market?"*
- *"Show me the roster scorecard"*
- *"Which engineers are below market?"* (job-filtered roster)
- *"Show me the compa-ratios for our managers"* (leader-filtered)
- *"List employees at market"* (band-filtered)
- *"Compare our employees' salaries to Carta benchmarks by level"* (the word "benchmarks" does not send it to `carta-compensation-benchmarks`: the user's own employees are the subject)

### Dashboard asks outside Claude Code

A request for an interactive pay dashboard of the user's employees comes here when the host is not Claude Code. Give the rollup and the per-employee table in chat. Say once that the live, filterable console (`carta-compensation-app`) needs Claude Code.

### Ambiguous

If the question is just *"show me our scorecard"* with no further qualifier, **default to the corporation-level rollup** (cheaper, faster, summary-shaped). Offer a follow-up:

> *Ask me to "show employees" or "show employees below market" if you want the per-person table.*

## Prerequisites

1. A corporation — Carta finds it on the Step 2 subscription call. Never call `list_accounts` for it (see Step 1).
2. An active CTC subscription with HRIS-synced employees. If the corp has no subscription, the skill stops with a plain-English message (see Subscription gating).

## Workflow

### Step 1 — The company (no lookup call)

> **Do not call `list_accounts`.** The Step 2 subscription check resolves the company: follow *Resolve the company on this call* in `${CLAUDE_PLUGIN_ROOT}/references/gate-ctc-subscription.md` (the plugin's own `references/`, not this skill's; read it by that path, do not search for it). Reuse the company already resolved in this conversation unless this prompt names or numbers another. Else send the numeric id the user gave, else the company name as the user said it, else no `corporation_id` (Carta uses the user's only company). Make no other compensation call until you have a confirmed `corporation_id`.

This skill's parts:
- Question when several companies match: *"Which company's scorecard should I show?"* Do **not** show the user a raw JSON dump.
- For `[Company Name]` in the output, use the `label` of the pick, else the name the user gave, else "your company".
- No company at all: send the "your firm" message in *Subscription gating* below (the one for an empty `corporations[]`).

> **HARD STOP — user dismissed the question:**
>
> If the user closed the prompt, said "cancel", "never mind", or otherwise did not select an option — **STOP**. Do not guess a corp. Do not call any compensation endpoint. Reply:
>
> > *"No problem — let me know which corporation's scorecard to look up (name or numeric ID) when you're ready. If there's something else I can help with in the meantime, just ask."*

### Step 2 — Verify CTC subscription (REQUIRED)

```
read_tool({"name": "compensation__get__subscription_status",
           "arguments": {"corporation_id": <corporation_pk>}})
```

`corporation_id` is the id, the name or left out, as Step 1 says. It returns `{corporation_id, has_ctc_access, is_subscribed}`:
- `has_ctc_access: false` → the caller holds no CTC role on this corp. Stop and send the no-access message (see **Subscription gating** below). `is_subscribed` is `null` here, so don't infer the corp's subscription state.
- `has_ctc_access: true`, `is_subscribed: false` → stop and surface the subscription message (see **Subscription gating** below). Do not call any scorecard endpoint — they will return empty data and waste a round-trip.
- `has_ctc_access: true`, `is_subscribed: true` → continue.

### Step 2b — Load the filter options (REQUIRED — HARD GATE)

> **Call this once, right after `is_subscribed: true`, before any scorecard call that takes a filter.** It returns the exact values `compensation:get:employee-scorecard` accepts, read from compensation-service. This skill does not list them, so there is nothing else to read them from.

```
read_tool({"name": "compensation__get__filter_options",
           "arguments": {"corporation_id": <corporation_pk>}})
```

Keep the response for the rest of the conversation. It returns:
- `params` — per filter param (`job`, `level`, `score`, `sort_field`), the values it accepts. `job` and `level` entries carry a `value` to send and the names to show. Each `job` lists the `levels` it supports; each `level` carries its `rank` (low to high, for ordering only), its role codes (`ic_label` such as `IC 4`, `manager_label` such as `MGR 4`) and an `executive` flag. `score` entries carry a `value` and a `label`; `sort_field` is a list of accepted values.
- `coverage` — per job area in the corp's benchmark version, the industries it has data for and its focuses.
- `benchmark_version` — the version these options describe: the corp's active plan version.

Rules — every scorecard call in this skill follows them:
1. **Every filter value you send is a `value` copied verbatim from this response.** Never type one from memory, from an example in this file, or from a display label.
2. **Map the user's wording to a value through the names**: job `label`; for a level, the Title Case of its `value` (`Senior 1` ↔ `SENIOR1`, `C-Level` ↔ `C_LEVEL`), or its `ic_label` / `manager_label` when the user gives a role code (`IC 4`, `MGR 4`); score `label`. If the wording matches no entry, ask with `AskUserQuestion` offering those names — do not pick the nearest-looking value.
3. **A different benchmark version needs its own options**: when you query a version other than the active plan's (the draft-plan comparison in Step 4a), call this again with `"benchmark_version_id": <that id>`.
4. **If this call fails, stop.** HTTP 403 → follow *Subscription gating*. HTTP 404 → the corp has no active CTC plan; say so. `Unknown tool` → the connected Carta MCP is too old for this skill; tell the user and stop. In every case, do NOT fall back to typed values and do NOT call a scorecard command with a filter.

### Step 3 — Decide which lens to query

Pick exactly one based on the user's intent:

| User intent | Lens | Continue to |
|---|---|---|
| Corp-level question (positioning, posture, distribution) | Corporation rollup | Step 4a |
| Employee-level question (who, list, roster, individual compa-ratios) | Per-employee | Step 4b |
| Ambiguous "show me the scorecard" | Default to corporation rollup | Step 4a |

Both lenses read from the employee endpoint; the difference is whether you present a band **rollup** (Step 4a) or the **per-employee table** (Step 4b). If you've already fetched the roster for one and the user asks for the other, reuse the rows you have rather than re-fetching.

### Step 4a — Corporation-level rollup

> **The active-plan rollup is derived from the employee endpoint — NOT from `corporation-scorecard`.** The `corporation-scorecard` endpoint is **comparison-only** (draft plan vs. active plan) and rejects the active plan id with *"Cannot compare active plan to itself"* — so it is the wrong tool for a plain "how are we positioned" question. Use `corporation-scorecard` only for the draft-comparison case (note at the end of this step).

First fetch the active plan (for the data citation footer), then pick a derivation path based on what the user actually asked for:

```
read_tool({"name": "compensation__get__plan",
           "arguments": {"corporation_id": <corporation_pk>}})
```

Capture `plan.id` and `benchmark_version` metadata (for the citation later).

> **CRITICAL — the employee endpoint oversizes.** A full-roster fetch fails: `compensation:get:employee-scorecard` returns *"response too large (limit 40000 chars)"* at `page_size` ≥ ~25. Only `page_size` ≈ 10 reliably fits. Do **not** request `page_size: 500` or try to pull the whole roster in one call. Pagination also returns **overlapping rows** across pages — always dedupe by `ids.external_id` before counting. Never estimate or extrapolate a distribution from a partial sweep — that fabricates financial data. Either complete the sweep or use the counts path below.

#### Path 1 — Counts only (the user wants the distribution / positioning)

For *"how are we positioned"*, *"what's the band distribution"*, *"are we paying market"* — where the user wants **counts, not a per-person table** — get the overall-band counts directly with three filtered calls, one per entry in Step 2b's `params.score`. Read only `total_results` from each (you don't need the rows):

```
read_tool({"name": "compensation__get__employee-scorecard",
           "arguments": {"corporation_id": <corporation_pk>, "score": <the LOW value>,  "page_size": 1}})   → total_results = Low count
read_tool({"name": "compensation__get__employee-scorecard",
           "arguments": {"corporation_id": <corporation_pk>, "score": <the MID value>,  "page_size": 1}})   → total_results = Mid count
read_tool({"name": "compensation__get__employee-scorecard",
           "arguments": {"corporation_id": <corporation_pk>, "score": <the HIGH value>, "page_size": 1}})   → total_results = High count
```

Plus one unfiltered call (`page_size: 1`) to read the roster `total_results`, for reconciliation.

> **MANDATORY reconciliation — the `score` filter keys on the OVERALL `benchmark.score`, which is nullable.** Employees with a null overall band are excluded from ALL three filtered counts, so `Low + Mid + High` is often **less than** the roster total. (Verified on a real corp: Low 66 + Mid 20 + High 0 = 86, but roster total = 134 → 48 employees had no overall band, and HIGH was 0 even though many were `salary_rating.score: HIGH`.) You MUST:
> - Report this as the **overall** band distribution, explicitly labeled as such.
> - State the uncounted remainder: e.g. *"86 of 134 employees have an overall band; 48 aren't yet scored on the combined measure."* Never present the three counts as if they cover the whole roster.
> - **Do NOT label Path-1 counts as a salary / equity / total-cash breakdown.** The overall band is a combined measure and routinely differs from every per-metric band (an employee can be overall Low while Mid on salary and High on equity). For a per-metric breakdown the user must use Path 2.

This path is cheap (4 calls, no paging) and exact for the overall band. Continue to Step 5a (counts rendering).

#### Path 2 — Per-metric details (the user wants the breakdown or the table)

For *"give me the salary / equity / total-cash breakdown"*, or whenever you also need the per-person rows, sweep the roster at the safe page size and count each metric's own band:

```
read_tool({"name": "compensation__get__employee-scorecard",
           "arguments": {"corporation_id": <corporation_pk>, "page_size": 10, "page": 1}})
# fetch successive pages 2,3,… until you have collected total_results unique rows
```

1. **Dedupe** collected rows by `ids.external_id` before counting.
2. **Gate the render:** only produce the distribution once `unique_rows == total_results`. If the sweep can't complete, do not render a partial distribution (see the hard page cap below).
3. Count each metric by its own per-metric band (these are populated even when the overall `benchmark.score` is null):
   - **Salary** → `salary_rating.score`
   - **Equity (NTM)** → `ntm_equity_rating.score`
   - **Total cash** → `total_cash_rating.score`

You are **reading** the band the API already returns per row — never recompute a ratio. Continue to Step 5a (per-metric rendering).

> **🛑 HARD PAGE CAP — at most 25 page fetches per sweep. This is a ceiling you may not exceed.**
>
> At `page_size: 10`, 25 pages covers 250 employees — larger than any expected CTC roster. If you reach **25 page fetches** and still have not collected `total_results` unique rows, **STOP. Do not fetch page 26.** Do not render a partial or estimated distribution. Tell the user the roster is too large to sweep through chat and offer to narrow with a filter (job area / level / `leader`), then stop and wait for their reply.
>
> Do **not** try to slip past this cap. Specifically forbidden: raising `page_size` above ~10 to cover more per call (it oversizes and 400s), "just a few more pages" past 25, restarting the sweep from page 1 to reset the counter, or switching to a different command to grab the rest. Each of those is the same unbounded loop wearing a disguise. The cap counts **total** page fetches for this sweep, including retries of a failed page.
>
> A single page that errors (oversize / transport) counts as one attempt against the cap — retry that page at most **once**, then if it still fails, STOP and surface the failure with the partial count collected so far; do not keep hammering it.

**Optional filters (either path)** — pass through verbatim if the user specified them:
- `job_filters`: narrow by job area and/or level — a list of comma-delimited strings `"JobArea,Level,LimitingLevel"`, built from Step 2b's values. See the `job_filters` format box in Step 4b for the exact encoding — it's the #1 thing agents get wrong.
- `leader`: `true` for managers/executives only, `false` for ICs only
- Only the params in **Accepted params** (Step 4b) exist.

> **When to use `corporation-scorecard` instead.** Only when the user is comparing a **draft / in-flight plan** against the active plan ("how would our positioning change under the new plan?"). It requires the **draft** plan's `plan_id` (a non-active plan), never the active plan's id:
>
> ```
> read_tool({"name": "compensation__get__corporation-scorecard",
>            "arguments": {"corporation_id": <corporation_pk>,
>                          "plan_id":        <DRAFT_plan.id>}})
> ```
>
> The draft plan can sit on a different benchmark version, so first call `compensation__get__filter_options` again with `"benchmark_version_id": <the draft plan's benchmark_version_id>` (Step 2b, rule 3); the comparison call itself takes no filters.
>
> It returns `{active_plan_counts_per_band, current_plan_counts_per_band}` for the side-by-side comparison in Step 5a. If you only have the active plan (no draft is being modeled), this endpoint is the wrong tool — use the employee-derived rollup above. If you pass the active id and get *"Cannot compare active plan to itself"*, do not surface that error — fall back to Path 1.

### Step 4b — Per-employee scorecard

```
read_tool({"name": "compensation__get__employee-scorecard",
           "arguments": {"corporation_id": <corporation_pk>,
                         "page_size": 10}})
```

> The param is `page_size` (snake_case) — camelCase `pageSize` is silently dropped by the tool layer, leaving you on the default page size. And keep `page_size` small (~10): the endpoint returns *"response too large"* at `page_size` ≥ ~25 on larger rosters.

> **Accepted params — nothing else.** Besides `corporation_id`, the command takes only `stakeholder_id`, `score`, `job_filters`, `leader`, `current`, `sort_field`, `page` and `page_size`. Any other param fails the whole call with `unknown_param` (*"does not accept …"*). In particular there is:
> - **no `reverse_sort`** (or any other sort-direction param) and **no `name` / `employee_id`** — sort direction is handled on the collected rows, and one person is read with `stakeholder_id` (see **Sorting a list** and **Single-employee lookup** below);
> - **no top-level `level`** — level is reachable only through the `job_filters` CSV;
> - **no `location`** — location cannot be filtered server-side. If the user asks to filter by location (e.g. "show me below-market employees in Austin"), fetch the roster, filter client-side on `location.home_location` / `location.work_location`, and tell the user you filtered locally.
> - **no `focus`** — focus cannot be filtered server-side, and `job_filters` (`"JobArea,Level,LimitingLevel"`) has no slot for it. If a focus is given, narrow `job_filters` to its job area, sweep per **Path 2** (Path 1's `score` counts cannot be narrowed by focus), keep only rows whose `title.role.focus` equals it exactly, and tell the user you filtered locally. Dedupe and the render gate still apply to the full sweep, before the focus filter.

Optional filters (pass through verbatim — translate user phrasing to the values in Step 2b):

| User phrasing | Param | Value |
|---|---|---|
| "below market" (overall) | `score` | the `params.score` entry for the Low band |
| "at market" (overall) | `score` | the `params.score` entry for the Mid band |
| "above market" (overall) | `score` | the `params.score` entry for the High band |
| a job area ("engineers", "the sales team") | `job_filters` | `["<job value>"]` |
| a job area at one level | `job_filters` | `["<job value>,<level value>"]` |
| one level across every job | `job_filters` | `[",<level value>,"]` |
| "managers", "leaders", "people managers" | `leader` | `true` |
| "ICs", "individual contributors" | `leader` | `false` |

Use the labels in narration even when passing the raw value to the API. Example: *"Pulling the Engineering roster scorecard for Acme — filtering to Below market employees."*

> **`job_filters` format — read this; it's the #1 thing agents get wrong.** Each element is a **comma-delimited STRING** `"JobArea,Level,LimitingLevel"`, NOT an object and NOT colon-delimited. The whole param is a **list of such strings**.
>
> | Intent | Pass | ✗ Do not pass |
> |---|---|---|
> | A job area (any level) | `["<job value>"]` | ❌ `[{"job":"<job value>"}]` ❌ `"<job value>"` (bare, unwrapped) |
> | A job area at exactly one level | `["<job value>,<level value>"]` | ❌ `["<job value>:<level value>"]` ❌ `[{"job":...,"level":...}]` |
> | Anyone at exactly one level | `[",<level value>,"]` | — |
> | Anyone at or below a level (3rd slot = limiting level) | `[",,<level value>"]` | — |
> | Multiple job areas | `["<job value>", "<other job value>"]` | — |
>
> The 2nd CSV slot is the exact level; the 3rd is a "≤ this level" cap. `<job value>` is a `params.job[].value`; `<level value>` is a `params.level[].value` that appears in that job's `levels`. Passing an object or `job:level` with a colon returns HTTP 400.
>
> **Mapping a level the user named.** Match their wording to the Title Case of a level's `value` (`Senior 1` ↔ `SENIOR1`), or to its `ic_label` / `manager_label` when they give a role code (`IC 4`, `MGR 4`). For "up to VP 2" or "below Staff", take the `rank` of the named level and use the cap slot, or list the levels of that job with a lower `rank`. Use `executive` to recognise executive levels — never a hardcoded rank cutoff. If the named level is not in the chosen job's `levels`, tell the user that job has no such level and ask.
>
> **Send the `value`, never the label or a free-text role** (`"Engineering"`, `"Senior 1"`, `"Software Engineer"` are not API values and 400 in `job_filters`). **There is no `compensation:list:job_types` / `list:jobs` / `list:levels` command — do not invent one; it returns `Unknown tool`.** The only source of filter values is `compensation:get:filter_options` (Step 2b).
>
> **On HTTP 400** (its fix text points to `compensation:get:filter_options`): compare every value you sent with Step 2b's `params` and resend the listed `value`. Retry at most once; if it 400s again, stop and report the error.

> **CRITICAL — the `score` filter keys on the OVERALL band only, and it is nullable.**
>
> The `score` filter param matches against `benchmark.score` (the combined equity+salary overall band) — **not** `salary_rating.score` or any per-metric band. Two consequences:
>
> 1. **It does not answer metric-specific questions.** For *"who's below market **on salary**"* / *"above market on equity"*, the `score` filter is the wrong tool — it filters the overall band, not the salary or equity band.
> 2. **Employees with a null overall `score` are silently excluded.** Any `score=...` filter only returns rows whose overall band is non-null. An employee can have `salary_rating.score: HIGH` but a null `benchmark.score` — they will be **invisible** to `score=HIGH`. This is why band-filtered counts can fall short of the unfiltered total.
>
> **To answer a metric-specific band question:** do **not** pass the `score` filter. Sweep the roster using the **capped procedure in Step 4a → Path 2** (page at `page_size` ≈ 10, dedupe by `ids.external_id`, **hard cap of 25 page fetches**, then STOP and offer to narrow), and read the relevant per-metric band client-side — `salary_rating.score` for salary, `ntm_equity_rating.score` for equity, `total_cash_rating.score` for total cash. You are *reading a field that is already in each response* — you are **not** recomputing the ratio. The compa-ratio and band are returned by the API; never recompute them from salary ÷ target.

**Percentile asks.** A band is not a percentile: `Low` means below the market range, not below P50. When the user asks for a specific percentile ("below P50", "above P75"), do not map it to a band filter. Sweep the roster per Step 4a → Path 2 and read each row's `percentile` from the rating they asked about (`salary_rating.percentile`, `total_cash_rating.percentile`, `ntm_equity_rating.percentile`), then keep the rows on the requested side of that percentile and say you filtered locally. If they only said "below market", use the band.

**Sorting a list.** When the user asks for an *ordered* roster ("worst compa-ratios first", "sort by name"), pass `sort_field` with a value from Step 2b's `params.sort_field`. The endpoint always sorts that field **ascending** (A→Z, lowest first) and has no direction param (see **Accepted params** in Step 4b). For a **descending** ask ("highest paid first", "best compa-ratio first", "Z→A"), or when no `sort_field` value fits, sweep the roster per Step 4a → Path 2 (capped), sort the deduped rows locally in the order asked — rows with no value for that field go last in either direction — and say you sorted locally. Sorting orders a list the user wants to see — it is never a substitute for finding a specific person (see Single-employee lookup).

#### Single-employee lookup

To answer *"show me [person]'s scorecard"* or *"what is [person]'s compensation"*, read that one person's row with `stakeholder_id`. It is the integer id of the person's cap table stakeholder — never a name, and never the scorecard's `ids.external_id`. An individual's compa-ratio and percentile are still scored against the whole roster; the filter only narrows the rows returned.

1. Find the stakeholder:
   ```
   read_tool({"name": "cap_table__list__stakeholders",
              "arguments": {"corporation_id": <corporation_pk>, "search": "<person name>"}})
   ```
   - **Exactly one match** → take its `id`.
   - **Several matches** → list them and ask which one with `AskUserQuestion`; do not assume the first.
   - **No match** → go to step 3.
2. Read the row:
   ```
   read_tool({"name": "compensation__get__employee-scorecard",
              "arguments": {"corporation_id": <corporation_pk>, "stakeholder_id": <stakeholder_id>}})
   ```
   - **One row** → render it (the per-employee table with one row, or the fields inline).
   - **No rows and a `task_status`** → the scorecard is not ready. Do what the `task_status` row of **Error handling** says. Do not say the person has no compensation data.
   - **No rows and no `task_status`** → no current CTC employee is linked to that stakeholder. Go to step 3.
3. Fall back to a roster sweep, because a CTC employee is not always linked to a cap table stakeholder:
   1. If the user gave the person's job area or level, narrow with `job_filters` (Step 2b values); otherwise use no filter.
   2. Sweep per Step 4a → Path 2 — same `page_size` ≈ 10, dedupe by `ids.external_id`, same **25-page hard cap**.
   3. Match locally: the name against `personal_info.full_name` / `first_name` / `last_name` (case-insensitive substring), or an employee id against the values in `ids`.

After a sweep:
- **Exactly one match** → render that single row.
- **Multiple matches** (common with a partial/common name) → list the matches and ask which one with `AskUserQuestion`; do not assume the first.
- **Zero matches after a complete sweep** (`unique_rows == total_results`) → *"No employee named '[name]' is in this corporation's scorecard. Check the spelling, or ask for the full roster."* — **only when no filter narrowed the search**. If any did — a server param (`job_filters`, `score`, `leader`) or a local filter (focus, location) — name the filters that applied, say the person isn't among the employees they keep, and offer to search the whole roster. A row a filter dropped is still on the roster. `score` is the trap: it also hides every employee with a null overall band.
- **Zero matches, sweep stopped at the 25-page cap** → do not say the person is absent; follow the **HARD PAGE CAP** rule in Step 4a → Path 2 (say the roster was too large to search in full, offer to narrow, and wait).

> **Anti-pattern — never sort-and-pick to answer an individual question.** Do NOT pull one page sorted by `NAME` and read off the top row — that returns whoever sorts first alphabetically (e.g. "A Robot"), not the person asked about. Always match the person's name or id against every collected row. `sort_field` is for ordering a *list* the user asked to see, not for locating one person.

Also fetch the active plan once (for the citation footer):

```
read_tool({"name": "compensation__get__plan",
           "arguments": {"corporation_id": <corporation_pk>}})
```

Continue to Step 5b to render.

### Step 5a — Render the corporation-level rollup

**Path 1 — overall-band counts (from the three filtered calls).** Render a single overall-band row, and always disclose the uncounted remainder:

```
## Compensation Scorecard: [Company Name]

Overall band (combined salary + equity):

| Band | Employees | Share of scored |
|------|-----------|-----------------|
| Low  | 66 | 77% |
| Mid  | 20 | 23% |
| High |  0 |  0% |

86 of 134 employees have an overall band; 48 aren't yet scored on the combined measure.
Want the salary / equity / total-cash breakdown, or the per-person table? Just ask.

---
*Data source: Companies with [peer_group_dimension_phrase] [peer_group_label]. Benchmarks released [Month YYYY].*
```

Percentages on this path are a share of the **scored** population (Low+Mid+High), not the full roster — say so. Never imply the three counts cover everyone.

**Path 2 — per-metric breakdown (from the deduped roster sweep).** Render one row per metric:

```
## Compensation Scorecard: [Company Name]

| Rating          | Low      | Mid       | High      | Total |
|-----------------|----------|-----------|-----------|-------|
| Salary          | 12 (24%) | 28 (56%)  | 10 (20%)  | 50    |
| Equity (NTM)    |  5 (10%) | 35 (70%)  | 10 (20%)  | 50    |
| Total cash      |  8 (16%) | 30 (60%)  | 12 (24%)  | 50    |

50 employees in scope. 12 employees are Low (below market) on salary.

Ask me to "show employees below market" if you want the per-person table.

---
*Data source: Companies with [peer_group_dimension_phrase] [peer_group_label]. Benchmarks released [Month YYYY].*
```

The per-metric total is the number of rows with a non-null band for that metric — it can differ slightly per metric. Compute each percentage as `count / total * 100` rounded to the nearest integer; if `total == 0`, render `—` instead of `0%`.

**Draft-vs-active comparison (only when you called `corporation-scorecard` with a draft plan id).** That endpoint returns:

```
{
  "active_plan_counts_per_band": {
    "salary":     {"LOW": N, "MID": N, "HIGH": N},
    "ntm_equity": {"LOW": N, "MID": N, "HIGH": N},
    "total_cash": {"LOW": N, "MID": N, "HIGH": N}
  },
  "current_plan_counts_per_band": { ... same shape, the draft plan ... }
}
```

Show both blocks side by side with "Current plan" (the draft) and "Active plan" labels, plus a one-line note: *"Current plan reflects in-flight modeling; active plan is what's in force today."*

### Step 5b — Render the per-employee scorecard

Response shape per employee:

```
{
  "ids": {"external_id": "0e5177ee-..."},          // dedupe key for paging
  "personal_info": {"first_name": "...", "last_name": "...", "full_name": "..."},
  "title": {"role": {"level": "MID2", "job": "ENGINEER",
                     "leader": false, "focus": "DevOps and Site Reliability"},
            "official_title": "Software Engineer, Business Systems",
            "external_id": "..."},
  "salary":     {"pay_unit": "YEARLY", "amount": "114645.00", "currency": "USD"},
  "total_cash": {"pay_unit": "YEARLY", "amount": "114645.00", "currency": "USD"},
  "equity_v2":  { "initial_grant": {...}, "total_grant": {...}, "vested": {...},
                  "annualized_ntm": {...}, "next_12_months": {...} },   // may be absent
  "target_variable": {"target_bonus": "10.0000", "target_bonus_type": "PERCENTAGE_OF_BASE",
                      "resolved_target_bonus": "11464.50",
                      "target_commission": "5000.00", "target_commission_type": "FLAT",
                      "resolved_target_commission": "5000.00",
                      "currency": "USD"},                               // may be absent
  "variable_compensation_programs": [{"name": "Sales kicker",
                                      "program_type": "PERCENTAGE_OF_BASE",
                                      "value": "20000.00"}],          // may be absent
  "location": {"home_location": {"city": "Tulsa", "state": "OK", "country": "US"},
               "work_location": {"city": "Austin", "state": "TX", "country": "USA"}},
  "tenure": {"start_date": "2018-12-31", "end_date": null},
  "benchmark": {
    "score": "LOW",                                // OVERALL — nullable AND may be absent entirely
    "salary_rating": {"percentile": "43.00", "compa_ratio": "0.96",
                      "score": "MID",
                      "target": {"yearly_amount": "119000.00"},
                      "difference_from_mid": {"yearly_amount": "-4355.00", "percentage": "-3.66"},
                      "currency_code": "USD"},
    "total_cash_rating":          { ... same shape, total-cash target ... },
    "ntm_equity_rating":          { ... equity target, fully_diluted_percentage/shares ... },  // may be absent
    "total_equity_rating":        { ... equity ... },                                          // may be absent
    "unvested_equity_rating":     { ... equity ... },                                          // may be absent
    "paybands_salary_rating":     { ... payband salary target ... },
    "paybands_ntm_equity_rating": { ... payband equity target ... }   // may be absent
  }
}
```

> **Variable pay.** `target_variable` holds the target bonus and commission. When a `*_type` is `PERCENTAGE_OF_BASE`, the `target_*` value is a percent of base salary (`10.0000` = 10%) and `resolved_target_*` is the amount; render both, e.g. *"Target bonus: 10% of base ($11,465)"*. When it is `FLAT`, `target_*` and `resolved_target_*` are the same amount. Each `variable_compensation_programs` entry is one variable pay program; its `value` is the amount in the salary currency, whatever its `program_type`. Show every amount with its currency (`target_variable.currency`, or `salary.currency` for programs), and never add amounts in different currencies.
>
> **Equity is totals only.** `equity_v2` holds the employee's equity totals. The per-grant next-12-months rows that the product's Compensation tab lists are not returned. If the user asks for them, say so; do not split the total across grants.

> **The response shape varies per employee.** Not every row carries every field. Observed on real data: some rows have **no top-level `benchmark.score`** at all, and equity ratings (`ntm_equity_rating`, `total_equity_rating`, `unvested_equity_rating`, `paybands_ntm_equity_rating`) are present only when the employee has equity data. Read defensively — treat a missing rating the same as a null one. Identity is under `personal_info`; classification is under `title.role.{level, job, leader, focus}` with the human title in `title.official_title`.

> **CRITICAL — there is no single "the score". There are SIX distinct ratings, and they are independent.**
>
> | Field | What it means | Compares against |
> |---|---|---|
> | `score` | **Overall** quick-glance band — a combined view of how the employee is doing on **equity *and* salary** together. **Nullable.** | (rollup of the below) |
> | `salary_rating` | **Market Salary ratio** — salary vs market | benchmark |
> | `total_cash_rating` | **Total Cash ratio** — total cash comp vs market | benchmark |
> | `ntm_equity_rating` | **Market Equity ratio** — equity vs market | benchmark |
> | `paybands_salary_rating` | **Payband Salary ratio** — salary vs the corp's own payband | payband |
> | `paybands_ntm_equity_rating` | **Payband Equity ratio** — equity vs the corp's own payband | payband |
>
> Each rating has its own `score` (band), `compa_ratio`, and `percentile`. **`benchmark.score` (overall) is NOT the same as `salary_rating.score`** — an employee can be `salary_rating.score: HIGH` while `benchmark.score` is `null` or a different band. Never treat one as a proxy for the other. Always tell the user *which* source a number came from (e.g. "Market Salary ratio" vs "Payband Salary ratio" vs "overall score").

**Classification.** Read the saved classification from `title.role.{level, job, focus, leader}`, and the human-readable title from `title.official_title`. Render the job with its `label` from Step 2b, and the level in Title Case per the casing rule (`MID2` → `Mid 2`). Never show the raw `value`.

**Table format** — six columns, per Carta UX rules:

```
## Roster Scorecard: [Company Name] [— filtered to Low / Engineering / Managers]

| # | Name             | Title                        | Level     | Salary compa-ratio | Band  |
|---|------------------|------------------------------|-----------|--------------------|-------|
| 1 | Ada Lovelace     | Senior Software Engineer     | Senior 1  | 0.81               | Low   |
| 2 | Grace Hopper     | Staff Software Engineer      | Staff 1   | 0.94               | Mid   |
| 3 | …                | …                            | …         | …                  | …     |

**50** employees checked. **12** Low, **28** Mid, **10** High.

---
*Data source: Companies with [peer_group_dimension_phrase] [peer_group_label]. Benchmarks released [Month YYYY].*
```

**Which band to show for a bare "who's below/above market?" (no metric named).** Prefer the **overall `score`** when it's available — it's the combined equity+salary quick-glance band. Label it explicitly as the overall score, and offer a follow-up to drill into a specific ratio:

> *Banding by overall score (combined salary + equity). Want me to break this out by Market Salary ratio, Market Equity ratio, or Total Cash instead?*

If `benchmark.score` is **null** for an employee (overall not computed), fall back to the most relevant per-metric band — `salary_rating.score` for a pay question — and **say so in that row's source**, rather than dropping the employee or showing a blank. Never silently mix overall-banded and salary-banded employees in one column without flagging which is which.

**Compa-ratio formatting.** The API returns it as a decimal string (e.g. `"0.81"`). Render with two decimals, no `%` sign. A compa-ratio of `1.00` means at-target; below 1.0 is below-target, above is above-target.

**Gap formatting.** Whenever you show a "Gap" column — Salary Gap or TCC Gap — always render BOTH the currency amount AND the percentage together, from that rating's `difference_from_mid`:

```
{sign}{currency_symbol}{abs(yearly_amount)} ({percentage}%)
```

`yearly_amount` is already signed (e.g. `"-4355.00"`) — the sign goes **in front of** the currency symbol, not between the symbol and the digits. Extract the sign first (empty string for positive/zero, `-` for negative), then render the symbol, then the absolute value. Do NOT put `{currency_symbol}` before an unmodified signed `yearly_amount` — that produces `$-4355.00`, which is wrong; the correct form is `-$4,355`.

Format the absolute value with locale comma separators and no decimal places (drop the `.00`): `"4355.00"` → `4,355`, not `4355.00` or `4,355.00`. `percentage` is already two-decimal-place (e.g. `"-3.66"`) — render it as-is with a trailing `%`, keeping its own sign.

`difference_from_mid` has no currency of its own — derive `{currency_symbol}` from the **parent rating's** `currency_code` (e.g. `salary_rating.currency_code`), mapped to a symbol (`USD`→`$`, `EUR`→`€`, `GBP`→`£`, `CAD`→`C$`, etc.). Never hardcode `$` — international corps report in EUR, GBP, and other currencies, and assuming USD misrepresents their pay.

e.g. `-$4,355 (-3.66%)` for a USD salary gap; `-€4,355 (-3.66%)` for a EUR salary gap.

- Salary Gap ← amount/percentage from `salary_rating.difference_from_mid.{yearly_amount, percentage}`, symbol from `salary_rating.currency_code`
- TCC Gap ← amount/percentage from `total_cash_rating.difference_from_mid.{yearly_amount, percentage}`, symbol from `total_cash_rating.currency_code`

`total_cash_rating` has the same shape as `salary_rating`, so the percentage is always available — never drop it for TCC. Salary Gap and TCC Gap must use the identical `{sign}{currency_symbol}{amount} (±%)` format; showing the amount alone for one but not the other is inconsistent and wrong. If `difference_from_mid` is absent for that rating, render `—` for the whole Gap cell rather than a partial value.

**Pagination — fetching is NOT the same as displaying. Don't make the user "next page" through a list you already have.**

`page_size` ≈ 10 is a **fetch-side** constraint (the API oversizes at larger sizes) — it is **not** how much to show the user. Once you've collected the rows for the result the user asked for, **render all of them in one table.** A 19-row below-market list is one table of 19 rows, not "showing 1–10, ask for the next page." Mirroring the fetch page size into the display is a bug.

- **Collected ≤ 50 rows → show them all.** Page the *fetches* under the hood (dedupe by `ids.external_id`, respect the 25-page cap), then render the full collected set as a single table. Do not split it across "pages" in chat.
- **More than ~50 rows in the result** → this is too long to dump in chat. Do **not** offer manual "next page" paging through dozens of fetches. Instead show the first 50 and tell the user to **narrow with a filter** (job area / level / `leader` / band):

  > *Showing 50 of 87. That's a lot to scroll — narrow with a filter (e.g. by job area, level, or band) and I'll show the focused list.*

- The 25-page **fetch** cap (Step 4a) still governs how far you sweep; it is unrelated to how many rows you display.

**Equity / total-cash columns.** The default table shows salary compa-ratio because that's the most common scorecard lens. If the user explicitly asked about equity ("equity compa-ratios", "show equity scorecard"), swap the column for `ntm_equity_rating.compa_ratio` and rename the column header to "Equity compa-ratio (NTM)". Same for total cash: column header "Total cash compa-ratio". If the user asked for **Gap** instead of compa-ratio ("total cash gap", "TCC gap"), swap in "TCC Gap" using the same `{sign}{currency_symbol}{amount} (±%)` format as Salary Gap — see **Gap formatting** above; never render TCC Gap as an amount-only value when Salary Gap shows both, and never hardcode `$` for either column. Don't try to fit all three rating types in one table — it blows the 6-column limit and reads as noise.

**Empty roster.** If `count == 0` but `total_results == 0` for the corp, surface:

> *No employees in scope for this scorecard. This usually means HRIS sync hasn't yet imported employees for this corporation — check the Carta CTC product UI or contact the CTC team.*

**Empty filter result.** If `count == 0` because a filter excluded everyone (e.g. `score=LOW` returned nothing):

> *No employees match that filter. Try a different band, or drop the filter to see the full roster.*

**Band-filter undercount (null overall score).** If a `score=...` filtered query returns **fewer** employees than the unfiltered roster total, do not report the filtered count as complete. Some employees likely have a null overall `benchmark.score` and are excluded by any `score` filter (see the CRITICAL note in Step 4b). If the user's question is metric-specific (salary / equity / total cash), re-fetch the roster **without** the `score` filter and read the per-metric band per employee instead. Only the overall-`score` filter has this null-exclusion behavior; the per-metric bands inside each row are always present when that metric was benchmarked.

## Data citation

Every response that includes scorecard data MUST end with the citation footer in italics below a horizontal rule:

```
---
*Data source: Companies with [peer_group_dimension_phrase] [peer_group_label]. Benchmarks released [Month YYYY].*
```

- `peer_group_dimension_phrase`: from `compensation:get:plan` → `peer_group.dimension`. Three exact phrasings — do **NOT** hardcode `post money valuations between` regardless of the corp:
  - `post_money` → *"post money valuations between"*
  - `capital_raised` → *"capital raised between"*
  - `headcount` → *"headcount of"*
- `peer_group_label`: from `compensation:get:plan` → `peer_group.label` (e.g. `"$50M-$100M"`).
- `Month YYYY`: derived from `benchmark_version.created` ISO timestamp (e.g. `"2026-05-06T..."` → `"May 2026"`). Not a version number.

This is the same citation contract as carta-compensation-benchmarks — keep it consistent across the plugin.

## Subscription gating

If `compensation:get:subscription_status` returns `has_ctc_access: false`, OR a scorecard call returns HTTP 403, OR `compensation:get:plan` returns 403, the caller lacks a CTC role on this corp. Stop and reply with the no-access message, verbatim — no demo link, since the user needs a role grant, not a sales conversation:

> *"Your account doesn't have a CTC role for this corporation, contact a company admin for access"*

If `compensation:get:subscription_status` returns `has_ctc_access: true` and `is_subscribed: false`, stop and reply with one of the two subscription messages below, verbatim. Keep "your company" or "your firm": do not put the corporation name or id in its place.

Choose between them by whether the user has cap table access: `read_tool({"name": "context_tools__get__profile", "arguments": {}})` and check whether `corporations[]` is non-empty. Treat a **non-empty** list as "has cap table access" — the endpoint already excludes `NO_ACCESS` roles, so presence is the signal. Do **not** match on the `role` label: those strings are raw and unnormalized (`'Admin'` and `'Administrator'` both occur), so an allowlist would misclassify real admins. Do **not** test whether *this specific corp* is in the list — the list is capped server-side, so a large-portfolio admin can be a false negative.

This call runs only on this failure path, after the gate has already decided to stop — it costs nothing on the happy path. If it errors or returns an unreadable response, use the **"your firm"** variant (it promises nothing you can't deliver) and do not retry.

If `corporations[]` is **non-empty**:

> *"That's a Carta Total Compensation (CTC) question — CTC runs on Carta's private market salary and equity data. The data can be segmented by level, function, stage, and geography, directly in Claude. It's not active for your company yet. Reach out to your account team or [request a demo](https://carta.com/demo/total-comp/?&utm_medium=product&utm_source=carta-web&utm_campaign=ctc-plugin-inq-amer-q2-26) to unlock it.*
>
> *I can pull cap table data — grants, vesting, round history — in the meantime."*

If `corporations[]` is **empty** — a Fund-Admin-only user, or the corp came from a hand-typed numeric ID that they hold no cap-table role on:

> *"That's a Carta Total Compensation (CTC) question — CTC runs on Carta's private market salary and equity data. The data can be segmented by level, function, stage, and geography, directly in Claude. It's not active for your firm yet. Reach out to your account team or [request a demo](https://carta.com/demo/total-comp/?&utm_medium=product&utm_source=carta-web&utm_campaign=ctc-plugin-inq-amer-q2-26) to unlock it."*

Do not retry. Do not surface the raw HTTP status, stack trace, or error body. Do not list workarounds — there are none at the MCP layer; this is a billing/subscription gate.

## Error handling

| Condition | What to do |
|---|---|
| `compensation:get:plan` returns no active plan | *"No active CTC plan for this corporation. The scorecard needs an active plan to compute against — ask the corp's CTC admin to activate one in the product UI."* |
| `corporation-scorecard` errors with *"Cannot compare active plan to itself"* | You passed the **active** plan id to a comparison-only endpoint. Expected — don't surface it to the user. Fall back to the employee-derived rollup (Step 4a, Path 1). Only use `corporation-scorecard` with a **draft** plan id. |
| No rows and a `task_status` (`{total_results: 0, task_status: {status, message}}`) | The scorecard is not ready. Do not report an empty roster, a missing employee or a missing stakeholder link, and never call again without asking the user. `NOT_STARTED` or `RUNNING`: *"The scorecard for [Company Name] is still being computed."* Offer to check again in a minute. `FAILED`: *"The last scorecard run for [Company Name] failed."* A new read starts a new run, so offer to check again in a few minutes. If it is `FAILED` again, say the scorecard could not be computed and to contact Carta support, and stop. |
| Unknown band value (not in `params.score`) | Render verbatim in chat; don't substitute. The set of bands may have grown. |
| `unknown_param` (*"does not accept …"*) or `invalid_argument` on `employee-scorecard` | You sent a param outside **Accepted params** (Step 4b). Drop it, or rename it to a param the error's `allowed_params` / `did_you_mean` lists, resend once, and do what **Accepted params** says for that param instead. Never resend the same call, and do not guess other variants of the param. |
| HTTP 400 on a `job_filters`, `score` or `sort_field` value | Compare the values you sent with Step 2b's `params`, resend the listed `value` once, then stop and report. Do not guess a variation. |
| `compensation:get:filter_options` fails | Stop (Step 2b, rule 4): 403 → no-access message, 404 → no active CTC plan, `Unknown tool` → the connected Carta MCP is too old. Do not fall back to typed values. |
| *"Unknown tool"* or *"No such tool available"* on a compensation call | The tool name is wrong. Scorecard tool names keep their hyphen: `compensation__get__employee-scorecard`, not `…employee_scorecard`. Use the exact name from the tool-name table at the top of this skill, through `read_tool`, and retry once. Do not guess name variations. |
| Network/transport error | One retry. If it fails again, surface: *"Couldn't reach compensation-service. Try again in a moment — if this keeps happening, contact Carta support."* |
| Response too large (*"response too large (limit 40000 chars)"*) | Drop `page_size` to ~10 and page through. Never estimate a distribution from a partial sweep — complete it or tell the user it couldn't be completed. |

## Anti-patterns

- ❌ Calling `corporation-scorecard` with the **active** plan id to get a plain rollup — it's a comparison-only endpoint and rejects the active plan with *"Cannot compare active plan to itself."* Derive the rollup from the employee endpoint (Step 4a); reserve `corporation-scorecard` for draft-vs-active comparisons.
- ❌ **Estimating or extrapolating a band distribution from a partial roster sweep** ("~55% Low", "roughly half"). If you can't collect every row (oversize/transport errors), say so — never fabricate a distribution. Use Path 1 (filtered counts) or complete the Path 2 sweep.
- ❌ Counting paged rows without deduping by `ids.external_id` — pages overlap, so a naive count double-counts. Always dedupe first.
- ❌ Paging past the **25-page hard cap** on a Path 2 sweep — raising `page_size`, fetching "just a few more" pages, restarting from page 1, or switching commands to grab the rest are all the same unbounded loop in disguise. At 25 fetches, STOP and offer to narrow with a filter.
- ❌ Showing both salary AND equity AND total cash compa-ratio columns in the same table — exceeds 6 columns and reads as noise. Default to salary; let the user ask for a different lens.
- ❌ Hiding employee names — customers see them in the CTC product already.
- ❌ Re-classifying titles via the rolematcher — the scorecard endpoint already reads the corp's saved classifications. Don't second-guess them.
- ❌ Using `pageSize` (camelCase) or a large `page_size` (≥25) — camelCase is silently dropped, and ≥25 oversizes. Use `page_size` ≈ 10 and page.
- ❌ Mirroring the fetch `page_size` into the **display** — e.g. showing "1–10 of 19, ask for the next page" when you've already collected all 19 rows. `page_size` ≈ 10 is a fetch constraint, not a display limit. Render the full collected set (≤ 50 rows) in one table; only for >50 rows show the first 50 and ask the user to narrow.
- ❌ Treating `benchmark.score` (overall) and `salary_rating.score` as interchangeable — they are independent fields. The overall is a combined equity+salary band and is nullable; the salary band is metric-specific.
- ❌ Using the `score=...` filter to answer a metric-specific question ("below market on salary") — it keys on the nullable overall band and silently drops employees with a null overall score. Fetch the roster and read the per-metric band instead.
- ❌ Reporting a band-filtered count as the full answer when it's lower than the unfiltered total — the gap is usually null-overall-score employees the filter excluded. Re-fetch unfiltered for metric-specific questions.
- ❌ Recomputing a compa-ratio or band from salary ÷ target — the API already returns `compa_ratio` and `score` per rating. Read them; never compute them.

## What this skill does NOT cover

Two categories here — read carefully, they behave differently at the routing layer:

**Route to a different skill** (the router should pick these up, not this one):
- **Market-rate lookups for a hypothetical role** (e.g. "what's the market rate for a Senior 1 engineer?") — that's `carta-compensation-benchmarks`.
- **Job classification** for a free-text title — use `carta-compensation-rolematcher`.

If the user asks for either of those, route them to the right skill in one sentence and stop.

**In-scope by routing intent, but not yet implemented** (this skill IS the right skill; it just tells the user the feature isn't ready):
- **Fresh-CSV roster scoring** (e.g. "score these 200 employees from this spreadsheet") — not supported in Phase 0. Coming in a later phase.
- **Adjustment-range suggestions** ("to reach P50, increase by $X") — not in Phase 0.

For these, load the skill, acknowledge the ask, explain the Phase 0 limit, and offer the closest supported alternative (e.g. per-employee scorecard for an existing HRIS-synced roster). Do NOT bounce them to a different skill — nothing else covers roster-level pay positioning.
