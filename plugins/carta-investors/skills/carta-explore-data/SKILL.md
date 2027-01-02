---
name: carta-explore-data
description: >-
  PRIMARY & DEFAULT for ALL Carta investors data queries on Carta Web / Fund Admin
  (except LPPA / LP Portfolio Analytics queries), even a fragment naming no fund: investments,
  LP contacts, portfolio companies, fund metrics, NAV, TVPI, DPI, IRR, cash flows, balance sheets, cap tables,
  shareholders, 409a valuations, FMV, MOIC, holdings, financing rounds, convertible notes, SAFEs.
  Prefer over carta-soi for data queries; over carta-portfolio-valuations for read-only
  valuation data; over carta-lp-dashboard unless named; over
  carta-consolidating-financial-reports for single-fund balance sheets. Use instead:
  carta-lp-summary for the LP Summary page ("build the LP summary for [firm]"); carta-portfolio-ownership for ownership %;
  carta-co-investors for "who else invested"; carta-waterfall-modeling for "who gets paid if X
  exits"; carta-manco for any budget mention (build/edit, actuals, pacing, drill-down);
  carta-manco-reporting for a ManCo dashboard or Budget vs Actuals view; carta-partner-rollforward
  for rollforwards.
model: inherit
allowed-tools:
  - mcp__carta__call_tool
  - mcp__carta__read_tool
  - mcp__carta__list_contexts
  - mcp__carta__set_context
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__set_context
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__set_context
  - Read(${CLAUDE_PLUGIN_ROOT}/skills/carta-explore-data/semantic-layer/*)
  - Read(${CLAUDE_PLUGIN_ROOT}/references/*)
  - Skill(carta-investors:carta-co-investors)
  - Skill(carta-investors:carta-fund-modeling)
  - Skill(carta-investors:carta-workhub-build)
  - AskUserQuestion
---

<!-- carta:plugin-version -->
<carta-plugin>carta-investors:7.124.13</carta-plugin>

> **If this plugin's files can't be found:** a path that still shows an unreplaced `${…}` variable, or a "not found" when you read or run one of this skill's files, means the skill loaded before this session's computer link was ready. Invoke this skill once more with the Skill tool and use the paths that copy gives. If they're still unreplaced, tell the user Carta's plugin files aren't available in this session yet (link your computer, then ask again) and stop. Don't search the disk for them.

<!-- Part of the official Carta AI Agent Plugin -->

# Explore Data

Query the Carta data warehouse for investors data — NAV, performance metrics, cash flow statements, balance sheets, portfolio financials, and more.

> **Not for questions that name LPPA or LP Portfolio Analytics, in this message or earlier in the conversation.** Run none of this skill's steps for one; call `lppa_search_tools` with the question.

> **If `AskUserQuestion` is unavailable:** wherever this skill says to use it, ask the same question in chat instead — a short numbered list of the options — then stop and wait for the user's answer. Do not guess an answer or keep querying.

> **Schema-first rule for raw SQL:** Whenever you fall through to `dwh__execute__query` directly — bypassing `execute:question` and the semantic-layer steps — you MUST call `dwh__list__tables` (omit `schema` to enumerate all schemas) and then `dwh__get__table_schema` to confirm the exact table path and every column name before composing the query. Never infer or guess column names from context or semantics; the live schema is the only source of truth. One preflight eliminates the two leading error classes: `invalid identifier` (wrong column name) and `Object does not exist` (wrong table name) on the first attempt.

## When to Use

This is the skill for **Carta Web / Fund Admin** data work — the data warehouse. Note that **Carta Fund Forecasting (formerly Tactyc)** is a separate domain with its own funds and data; when a fund performance question could belong to either system, the `fund-performance.md` semantic layer will automatically check Fund Forecasting first before running DWH queries.

* **Always use** when the user context is set to a `Firm` and the request involves any Carta Web / Fund Admin data query, financial metric, or reporting question
* **Do NOT use** for funds that live in **Carta Fund Forecasting (formerly Tactyc)** — that is a separate domain with its own data; use `carta-fund-forecasting` for performance metrics (TVPI/DPI/IRR/MOIC/NAV/reserves) of those funds. When the fund system is unknown for a performance query, `fund-performance.md` probes Fund Forecasting automatically and redirects if the fund is found there
* **Do NOT use** for the firm's or a fund's ownership of its portfolio companies (ownership %, FD%, shares held, "how much do we own of X", ownership by company and fund): use `carta-portfolio-ownership`, unless the question also asks for invested amounts or cost. A company's full cap table, share classes or shareholder list stays here.
* **Do NOT use** for a partner rollforward report — the rollforward across funds or a fund family, a partners' capital walk, an LP capital account statement, or a capital call commitment / funded / unfunded rollforward: use `carta-partner-rollforward`. A single partner number (one quarter's contributions, an LP's balance, an LP count) stays here.
* **Always use** for portfolio queries, holdings questions, fund breakdowns, or "what is [firm/fund] invested in" phrasing — even though those phrases appear in `carta-soi`'s trigger list; `carta-soi` is for building persistent Cowork artifacts, not answering data questions inline
* **Always use** for read-only valuation data (409a history, FMV, MOIC, investment metrics) — even though "valuations" and "portfolio companies" appear in `carta-portfolio-valuations`; that skill is for running and updating valuation projects, not reading data
* **Do NOT use** for co-investor questions — "who else invested in [Company]", "other investors in [Company]", "who are our co-investors", the syndicate on a company's round. Do not run Steps 0–4: invoke `Skill(carta-investors:carta-co-investors)` and follow it, even when the question is one line about one company. A request for a company's own shareholder list or cap table ("who owns [Company]", "show me the cap table") stays here, and so do single round facts ("who led Acme's Series B") and the firm's own syndicate SPVs ("list our syndicate SPVs")
* **Do NOT use** for KYC (AML) dashboard questions — an LP's KYC status, which KYC dashboard investors are individuals or institutions and their entity types, or who or what a PEP, sanctions or adverse-media screening hit matched. The warehouse lags the dashboard and does not hold what each investor filled in on their KYC form, so never answer these from `PARTNER_ENTITY_TYPE` or guess them from screening data: use the live KYC commands (`fa:list:lp_kyc_status`, `fa:compute:kyc_investor_types`, `fa:get:lp_kyc_screening_details`). A partner's entity type in the fund's partner records, with no mention of KYC, stays here
* When the user asks to model a what-if on marks, a projected carry, a reserves plan to model, or projected IRR/TVPI across the firm, answer what the warehouse holds (current marks, planned reserves, realised IRR/TVPI) and do not compute a projection yourself. Then, unless the funds in question live in Fund Forecasting (Tactyc), offer Fund Modeling in one line ("Fund Modeling can run this as a scenario across your whole firm — want me to start one?") and, only if the user says yes, invoke `Skill(carta-investors:carta-fund-modeling)`, which models it on the firm's Fund Modeling page in Carta. Do not launch it unasked. Questions about recorded figures ("how much carry have we accrued?", "what reserves are planned for Fund II?") are answered from the warehouse with no offer
* Also use when **no context is set** and the user asks an ambiguous investment or data question — this skill will guide them through context setup via `list_contexts` / `set_context`
* **Ask who acts when no one is named.** When the user only reports a problem or states a need, with no verb saying who acts ("looks wrong", "isn't right", "is off", "doesn't tie", "we need X", "can you deal with X", "something's up with X"), call `AskUserQuestion` with "Do you want me to look into this, or ask your Carta team to fix it?" and **Look into it**, **Ask Carta to fix it** and **Both**. A need for data ("we need the Q3 NAV for Fund II") is a query: answer it without asking. Skip the question when the user already answered it for this problem (another skill asked it and sent them here: answer here and hand nothing off), when the message names the hand-off ("ask Carta to", "have my fund admin", "send this to", "can Carta do this") or when it gives an imperative verb and an object ("restate the August accrual", "split the Q3 call", "re-paper the LPA"). On **Look into it**, answer here; on **Ask Carta to fix it**, invoke `Skill(carta-investors:carta-workhub-build)` with "Ask Carta to fix: <the problem>"; on **Both**, answer here first, then invoke it the same way.
* **An action is not a query.** When the user wants an action done (create, change, send, restate, reconcile, fix) that no skill or Carta command covers, do not answer with a warehouse query: invoke `Skill(carta-investors:carta-workhub-build)`, which sends it to Carta's Fund Admin team.

| Common Questions | Semantic File |
|---|---|
| "What companies do we have in our portfolio?"<br>"List our investments"<br>"Show me all our portfolio companies" | *(use `fa:list:portfolio_companies`)* |
| "List all our SPVs"<br>"Which numbered SPVs / series do we have?"<br>"What entities does the firm have?"<br>"Show me our syndicate SPVs" | *(use `fa:list:entities` — see "Listing the firm's entities" under Step 0; always pass `entity_types`)* |
| "Show me the logo for [Company]"<br>"What are the logos for our portfolio companies?"<br>"Get a zip of all our portco logos" | *(use `fa:list:portco_logos` for per-company logo URLs, or `fa:get:portco_logo_zip` for a bulk zip download)* |
| "What's the current NAV for [Fund]?"<br>"Show me TVPI and DPI for all funds"<br>"Show me total contributions and distributions for each LP" | `nav.md` |
| "What's the IRR for [Fund]?"<br>"Show me fund performance metrics"<br>"What are the fund metrics as of Q4 2024?"<br>"List my funds."<br>"What's the current Net IRR and TVPI of [Fund]?"<br>"How many planned reserves are left to deploy in [Fund]?"<br>"Show called capital per quarter for [Fund] over the last 3 years." | `fund-performance.md` |
| "What journal entries were posted for [Fund] last quarter?"<br>"Show me all cash flows this quarter"<br>"What were our LP contributions and distributions last year?" | `cash-flows.md` |
| "List all LP investors in [Fund] with their commitments"<br>"Show each LP's capital-account balance"<br>"How many LPs does [Fund] have?" | `partner-data.md` |
| "Build a balance sheet for Fund III as of December 31"<br>"Show me assets, liabilities, and partners' capital for our funds" | `balance-sheet.md` |
| "Show me the cap table for [Company]"<br>"What share classes does [Company] have?"<br>"List shareholders for [Company]"<br>"Who are the shareholders of [Company]?"<br>"Show me the shareholder list"<br>"Who owns [Company]?"<br>"Show me the financing rounds for [Company]"<br>"How much has [Company] raised / what's its post-money?"<br>"Show me the portfolio event history for [Company]"<br>"What certificate activity has [Company] had?"<br>"Has [Company] had any warrant exercises or share class conversions?" | `cap-table.md` |
| "Show me 409a valuation history for [Company]"<br>"What's the fair market value / FMV for [Company]?" | `valuations.md` |
| "Show me new investments made in [year]"<br>"Which investments have the highest MOIC?"<br>"Which portfolio companies have the highest MOIC?"<br>"Which portfolio companies in [Fund] have the highest MOIC?"<br>"Break down [Fund]'s investments by entry round." | `investments.md` |
| "Show me revenue and KPIs for [portfolio company]"<br>"What are the financials for [portfolio company]?"<br>"Get burn, headcount and revenue for all my portcos"<br>"Which companies haven't reported Q2?" | `company-financials.md` — read `portfolio_holding__list__metrics` first, as it says, before Step 1 or any SQL |

## Prerequisites

The user must have the Carta MCP server connected. If this is the first query in the session:

1. Call `list_contexts` to see which firms are accessible and which one is active
2. If no firm is active, or the question is about a firm other than the active one, follow **Switching firm** below
3. For **cap table queries** — confirm the corporation ID before running. If the user names a portfolio company, resolve its `CORPORATION_ID` from `CORPORATION_BASIC_INFO_V2` first (see Step 2 table below)

> **Named-entity queries do NOT need `list_contexts`.** `list_contexts` only enumerates the Carta client **firms** the user has admin access to — never call it to search for a person, LP, or portfolio-company name. Once firm context is already set and the user names an entity that isn't the active firm (e.g. "Armstrong Capital Partners' capital activity inception to date"), that name is almost always an **LP/investor within the current firm**, not a request to switch firms — keep the current firm and follow the routing rules below for that name. Only call `list_contexts` again when the user asks to switch to a different firm or the question is clearly about one; then follow **Switching firm** below.

**Switching firm.** Whenever a question, first or later, is about a firm other than the active one, or no firm is active, the warehouse can't answer it until that firm is active, and the switch changes the firm in every chat the user has open. So ask first, and never switch before the user agrees. Find the firm with **Look the firm up** in `${CLAUDE_PLUGIN_ROOT}/references/gate-resolve-firm.md` (the plugin's own `references/`, not this skill's; do not search for it), with `<firm_question>` "Which firm's data should I answer from?", `<access_step>` the first query for that firm, and `<no_uuid_stop>` ask for the firm's UUID from its Carta page. Then, right before that query, follow **When the skill's command reads the active firm** in the same file, with `<switch_reason>` `"Answering from that firm's data"` and `<on_decline>`: answer for the active firm if that still answers the question, and name that firm as the source of the answer; otherwise say in one sentence that you can only answer for the active firm and name it, or, when no firm is active, that you need a firm to answer. A name the note above treats as an LP or investor in the current firm is not another firm. Loans are the exception for customers: a customer's `LOAN_OPS` rows don't depend on the active firm (see **LOAN_OPS scoping** below), so answer those without switching. Carta staff see only the Loan Operations firm linked to the active firm, so for them a question about another firm's loans still switches as above.

> **Tool priority (firm context):** `fa:*` and `portfolio_holding:*` MCP commands (portfolio company KPIs and financials: `portfolio_holding__list__metrics`, read before Step 1, see `company-financials.md`; its fallback is that file's SQL, never Step 1) → `dwh__execute__question` → semantic-layer SQL (Steps 2–4) → raw `dwh__execute__query`. Whatever path answers, the firm's custom schemas (Step 1b) can enrich the result. Never call `cap_table:*` or `cap_table_chart` in firm context — those require a direct tenant role unavailable to investor-portal portcos; use the DWH queries in `cap-table.md` instead.

**Partner and contact lookups across funds override the priorities above.** When someone asks which LPs, funds or SPVs a person represents, or where a partner appears across the firm, skip Steps 0 and 1. Treat a partner contact search by name or email with no fund specified as firm-wide. Follow the schema-first rule above, then use `dwh__execute__query` across the active firm's accessible funds. Never loop over `fa__list__closing_contacts` or unpaid balances for this lookup. Reserve closing contacts for a specific fund's closing.

- For a person, query `FUND_ADMIN.PARTNER_CONTACTS`. Match email exactly ignoring case, or match name parts independently in `CONTACT_FULL_NAME` so a middle initial doesn't block a match. Return matching contacts with their LP and fund names from that table. Flag ambiguous matches and distinguish contact relationships from ownership.
- For an LP entity, search `PARTNER_NAME` in `FUND_ADMIN.PARTNER_DATA`. Return every matching fund, including those where the LP has no contact on file.

## Step 0 — Fetch portfolio companies (MANDATORY GATE)

**After setting context**, skip this step for cross-fund partner and contact lookups. Otherwise fetch the list of portfolio companies the user has access to:

```
read_tool({"name": "fa__list__portfolio_companies", "arguments": {}})
```

Required even for specific-company queries — establishes accessible companies and resolves `corporation_id` values needed for cap table queries.

- If the result is empty, tell the user their firm context may not be set correctly and call `list_contexts` to diagnose.
- If the user asked about a specific company, use the result to resolve the exact `corporation_id` for that company before continuing to Step 1.

### Listing the firm's entities (funds, SPVs, GP entities, ManCos)

`fa__list__portfolio_companies` returns the **companies the firm invests in**, not the firm's own entities, and `dwh__execute__question` only sees entities that have fund-admin data in the warehouse. When the user asks which SPVs, numbered series, funds or management companies the firm has, call `fa__list__entities` before concluding they are missing:

```
read_tool({"name": "fa__list__entities", "arguments": {"entity_types": "spv,syndicate_spv"}})
```

- `entity_types` accepts names — `fund`, `gp_entity`, `spv`, `syndicate_spv`, `management_co`, `elimination` — comma-separated. To list the firm's entities, follow `${CLAUDE_PLUGIN_ROOT}/references/list-firm-entities.md` (the plugin's own `references/`, not this skill's — do not search for it) instead of reporting the entities missing.
- Each row carries `id` (the integer entity key other `fa:*` commands take as `entity_ids`), `uuid`, `entity_type_string`, `currency`, `is_churned` and `_links.web_url`. Churned and inactive entities are included, so check `is_churned` rather than assuming absence means the entity is gone.
- To map SPVs to their underlying investments, take the entities from this call and query `AGGREGATE_INVESTMENTS` (`investments.md`), which has `fund_name` and `fund_uuid` per investment, for those funds.
- If the call succeeds and returns no SPVs, say so: the firm's SPVs are not administered on Carta Fund Admin (or are not visible with the user's permissions). Do not infer them from the fund entities that `dwh__execute__question` happened to return.

## Step 1 — Try execute:question (PRIMARY query path)

> **Cross-fund partner and contact lookups skip Step 1.** Use the direct warehouse lookup above Step 0.

> **Structural questions ("what tables exist?", "what columns does X have?") skip Steps 1–3 entirely.** Go directly to `dwh__list__tables` (omit `schema` to list all) or `dwh__get__table_schema`. Do not run `execute:question` for schema discovery — it has no visibility into raw table structure and will hallucinate.

> **Portfolio company KPI and financials questions skip Step 1.** Read `portfolio_holding__list__metrics` as `semantic-layer/company-financials.md` says, even though that file is a semantic layer. When one of that file's fallbacks applies (`Unknown tool`, every company fails, or warehouse-only fields), run its `COMPANY_FINANCIALS` SQL (Steps 3–4); do not return to Step 1, which would answer "who hasn't reported" from the companies that did report, leaving out the ones asked about.

Before loading any semantic layer, call the plain-English query interface with the user's question verbatim (or lightly rephrased for clarity):

```
read_tool({"name": "dwh__execute__question", "arguments": {"question": "<user's question>"}})
```

**If the call succeeds and returns meaningful rows** → format and present the results using the General Presentation Rules below. Stop here — do not continue to Steps 2–4.

**Fall through to Step 2 when any of the following occur:**
- The tool returns an error or exception
- The result set is empty and the user's question implies data should exist
- The returned columns don't match what the user asked for (e.g. wrong metric, wrong granularity)
- The tool indicates it cannot interpret the question or lacks the required data

Do NOT retry `execute:question` with a rephrased question — fall through immediately.

## Step 1b — Check the firm's custom schemas

`dwh__execute__question` covers Carta's standard schemas (`FUND_ADMIN`, `LOAN_OPS`, `LPPA`). Many firms also load their own data into the warehouse — portfolio monitoring, CRM, deal-flow or accounting integrations — in **custom schemas** only that firm has. That data can enrich a Step 1 answer, or answer a question the standard schemas cannot.

Once per session, after Step 1, discover them (reuse the result for later questions):

```
read_tool({"name": "dwh__list__tables", "arguments": {}})
```

Omit `schema`. When the firm has custom schemas, the output opens with a `Custom schemas (N): <SCHEMA_A>, <SCHEMA_B> — this firm's own data` line; with a `schema` argument, the listing's `Schema type:` line reads `custom` or `standard`. No `Custom schemas` line means there is no custom data — skip the rest of this step.

Use a custom schema when:
- **Step 1 answered, and a custom table holds related columns** the user would want alongside it (e.g. KPIs, CRM fields or notes per portfolio company) — add them to the answer.
- **Step 1 fell through, and the question is about data outside the Step 2 domains** — look for it in the custom tables before loading a semantic layer.
- **The user asks about their own or integration data** by source name or by a table listed under a custom schema.

How:
1. `dwh__get__table_schema` with the custom `schema` to confirm every column, as in Step 4.
2. `dwh__execute__query` with the table fully qualified as `<CUSTOM_SCHEMA>.<TABLE>`.
3. Join to Carta data only on a key both schemas show (a company name, UUID or other ID confirmed in the live schemas) — never guess one. With no clean key, present the two results side by side.

When presenting, name the custom schema each added column or row came from. Never replace a Carta value with a custom one: show both and flag any difference.

Custom schemas supplement `execute:question` only when Step 1 applies. Keep the direct routes for cross-fund partner and contact lookups and portfolio company KPI and financials questions. A question about which custom or integration data exists is structural: skip Step 1 and go straight to `dwh__list__tables`.

## Step 2 — Identify the Query Domain

Use this table to pick the right context file before running any query:

| User is asking about                                                                                                                                                                                       | Context file to read                              | Primary table / tool                                                      |
|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------|---------------------------------------------------------------------------|
| **Available investments or list of portfolio companies**                                                                                                                                                   | —                                                 | `read_tool({"name": "fa__list__portfolio_companies", "arguments": {}})` (already run in Step 0)        |
| **Portfolio company logos** (individual URLs or a bulk zip download)                                                                                                                                       | —                                                 | `read_tool({"name": "fa__list__portco_logos", "arguments": {}})` (or `fa__get__portco_logo_zip` for a bulk zip) |
| Current NAV, TVPI, DPI, MOIC, cumulative LP contributions/distributions                                                                                                                                    | `nav.md`                                          | `MONTHLY_NAV_CALCULATIONS`                                                |
| Fund performance — IRR, DPI, TVPI, dry powder, expense breakdown                                                                                                                                           | `fund-performance.md`                             | `AGGREGATE_FUND_METRICS` (latest), `TEMPORAL_FUND_COHORT_BENCHMARKS` (as of a past date/quarter-end) |
| Cash flows in a period (contributions, distributions, fees, expenses)                                                                                                                                      | `cash-flows.md`                                   | `JOURNAL_ENTRIES` grouped by `event_type`                                 |
| Balance sheet (assets, liabilities, partners' capital)                                                                                                                                                     | `balance-sheet.md`                                | `JOURNAL_ENTRIES` summed by `account_type`                                |
| Cap table — share classes, shareholders / stakeholders / who-owns prompts                                                                           | `cap-table.md`                                    | `SUMMARY_CAP_TABLE`, `FUND_CORPORATION_OWNERSHIP`, `STAKEHOLDER_CAP_TABLE` (firm context required) |
| Portfolio events — certificate issuance/transfer, conversions, warrant exercises                                                                                                                           | `cap-table.md`                                    | `PORTFOLIO_EVENTS` (firm context required)                                        |
| 409a valuations, fair market value, FMV, common stock price                                                                                                                                                | `valuations.md`                                   | `IRC409A_VALUE`                                                           |
| Investments — cost basis, FMV, MOIC, activity by year, unrealized gain/loss                                                                                                                                | `investments.md`                                  | `AGGREGATE_INVESTMENTS`, `AGGREGATE_INVESTMENTS_HISTORY` (point-in-time)  |
| Per-LP/GP data — commitments, contributions, capital accounts, LP count                                                                                                                                    | `partner-data.md`                                 | `PARTNER_DATA`, `PARTNER_MONTHLY_NAV_CALCULATIONS`                        |
| Portfolio company financials — revenue, ARR, headcount, KPIs                                                                                                                                               | `company-financials.md`                           | `portfolio_holding__list__metrics`, then `COMPANY_FINANCIALS`                                                      |
| Benchmark percentile rankings vs peers                                                                                                                                                                     | Use `carta-investors:carta-fund-performance` | `TEMPORAL_FUND_COHORT_BENCHMARKS`                                         |
| **The firm's own entities** — list of funds, SPVs, syndicate SPVs, GP entities, management companies (names, entity type, links)                                                                         | —                                                 | `fa__list__entities` — see "Listing the firm's entities" under Step 0 (set `entity_types` to the types asked about) |
| Fund list with metrics, or entity type as a column of a DWH result                                                                                                                                                                       | Query `ALLOCATIONS` directly                      | `ALLOCATIONS`                                                             |
| Loans, Loan Ops (loans, lender positions)                                                                                                                                                                  | Query `LOAN_OPS.LOAN` / `LOAN_OPS.LENDER_POSITION` directly — read the scoping note below              | `LOAN_OPS.LOAN`, `LOAN_OPS.LENDER_POSITION`                               |

> **LOAN_OPS scoping:** Row access filters every `LOAN_OPS` table. A customer sees the loans of the Loan Operations firms they have access to, whichever firm context is active, so `set_context` does not narrow `LOAN_OPS` for them. Carta staff see the Loan Operations firm linked to the active firm, and a firm with none returns 0 rows. Rows can therefore belong to a firm other than the active one: name the firm from `LENDING_FIRM_NAME` in your answer, and when the rows carry more than one `LENDING_FIRM_NAME`, group by it or filter to the firm the user asked about. Never total amounts across firms. Note: `dwh__list__tables` does not enumerate `LOAN_OPS`; probe a table by name with `SELECT * FROM LOAN_OPS.<TABLE> LIMIT 1` instead.

## Step 3 — Load the Context File

Read the matching file from `${CLAUDE_PLUGIN_ROOT}/skills/carta-explore-data/semantic-layer/<domain>.md`:

The file contains the SQL query, column reference, and presentation rules for that domain. Follow them exactly.

> **Cap table prerequisite check** — before loading `cap-table.md`, verify:
> 1. The MCP context is set to a **firm** (not a fund or LP). Call `list_contexts` if unsure.
> 2. A `CORPORATION_UUID` is available. If the user named a company, resolve it from `CORPORATION_BASIC_INFO_V2` — match by name, UUID, or integer ID depending on what the user supplied:
>    ```sql
>    -- CORPORATION_BASIC_INFO_V2.CORPORATION_ID is INTEGER. SUMMARY_CAP_TABLE / FUND_CORPORATION_OWNERSHIP
>    -- match on UUID (TEXT). Pass CORPORATION_UUID — never CORPORATION_ID — to cap-table.md queries.
>    SELECT DISTINCT CORPORATION_ID AS corporation_integer_id, CORPORATION_UUID, CORPORATION_NAME
>    FROM FUND_ADMIN.CORPORATION_BASIC_INFO_V2
>    WHERE LOWER(CORPORATION_NAME) LIKE '%<user-supplied name>%'
>       OR CORPORATION_UUID = '<user-supplied uuid>'
>       OR CORPORATION_ID = <user-supplied integer id>
>    LIMIT 10
>    ```
>    If multiple matches are found, use `AskUserQuestion` to confirm which one before continuing.

* IMPORTANT: if a specific semantic layer was not found, check for Saved Questions by running `read_tool({"name": "fa__list__saved_queries", "arguments": {}})` to get a list of existing questions and descriptions saved on the Data Warehouse. Use `read_tool({"name": "fa__get__saved_query", "arguments": {"name": "<query_name>"}})` to retrieve the SQL of a matching saved query, where `<query_name>` is the `name` field returned by `fa__list__saved_queries`.

## Step 4 — Execute the Query

> **MANDATORY pre-query checklist — run for every query, no exceptions:**
>
> 1. **Determine the schema** from the domain routing table in Step 2: if the table is listed with an explicit schema prefix (e.g. `LOAN_OPS.LOAN`), use that schema. When the data lives in one of the firm's custom schemas (Step 1b), use that schema. Otherwise `FUND_ADMIN` is the default and most common schema.
> 2. **Verify the table exists**: `read_tool({"name": "dwh__list__tables", "arguments": {"schema": "<SCHEMA>"}})` — use the schema from step 2. If the target table does not appear in the result, it does not exist — check the wrong→right table name reference in `## SQL Compilation Safety Rules` before continuing. Do **not** query a table that is not listed.
> 3. **Verify column names**: `read_tool({"name": "dwh__get__table_schema", "arguments": {"table_name": "<TABLE>", "schema": "<SCHEMA>"}})` — use the schema from step 2. Confirm every column you plan to SELECT or filter on appears in the schema with its **exact** name. Check the wrong→right column name reference in `## SQL Compilation Safety Rules` if a column is missing.
>
> **Then resolve any remaining uncertainty:**
>
> 1. **Unclear intent — ask immediately.** If the user's request contains a term that doesn't map to any known domain, table, or Carta concept in the Step 2 table, immediately call `AskUserQuestion` with focused options. Do **not** respond in prose first — go straight to `AskUserQuestion`.
> 2. **Ask up to 2 clarifying questions.** If, after checking saved queries (Step 3) and schema inspection, you still cannot identify the right table or domain, use `AskUserQuestion` to ask the user **at most 2 focused questions** — e.g. fund-level vs company-level, metric type, entity name. After receiving answers, re-run Steps 2–3 before querying.
>
> **Never assume a table or column name.** Every wrong guess produces a Snowflake compilation error visible in production logs.

Use the MCP commands in sequence, substituting `<SCHEMA>` with the schema determined in the checklist above:

1. **Browse tables:** `read_tool({"name": "dwh__list__tables", "arguments": {"schema": "<SCHEMA>"}})`
2. **Inspect schema:** `read_tool({"name": "dwh__get__table_schema", "arguments": {"table_name": "<TABLE>", "schema": "<SCHEMA>"}})`
3. **Run the query:** `read_tool({"name": "dwh__execute__query", "arguments": {"sql": "..."}})`

**Output format:** Present results as a markdown table. Use fund or company names as row headers — never raw UUIDs. Currency values use `$X,XXX` format with commas; percentages use `X.XX%`. Bold totals and summary rows.

## General Query Rules

- **Always include LIMIT** — default `LIMIT 200`; use 50–500 for aggregations
- **Only SELECT** — no INSERT, UPDATE, DELETE, or DDL
- **One statement per call; `UNION` / `UNION ALL` are allowed** — the tool runs a single read-only SELECT (set operations included). `SHOW TABLES LIKE '%...'` and other `SHOW *` commands return `Only a single SELECT statement is allowed`. Use `read_tool({"name": "dwh__list__tables", ...})` for table discovery.
- **Do not query `INFORMATION_SCHEMA`** — it is not supported in this data warehouse and returns a hard `ValueError: Querying INFORMATION_SCHEMA is not allowed`. Use `read_tool({"name": "dwh__list__tables", ...})` to list tables and `read_tool({"name": "dwh__get__table_schema", ...})` to inspect columns. These MCP tools are the only valid schema-discovery path.
- **`LATERAL FLATTEN` is allowed; a correlated `LATERAL (subquery)` is not** — it returns `LATERAL subqueries are not permitted in query execution`. To read keys in a VARIANT/ARRAY column, use `LATERAL FLATTEN(INPUT => t.col)` or JSON path notation (`col:key::STRING`).
- **No inline literal rows, and every SELECT needs a FROM** — these fail with `Values is not permitted in query execution`, `Generator is not permitted…`, `TableFromRows is not permitted…` (from `TABLE(GENERATOR(...))` / `TABLE(FLATTEN(...))`) or `Queries must reference a table`. Do not build a date or value list with `VALUES`, `SELECT 1`, `TABLE(GENERATOR(...))` or `TABLE(FLATTEN(...))`; query the real table with the literals in the filter and group by them, e.g. `WHERE DATE(AS_OF_DATE) IN ('2026-03-31','2026-06-30') GROUP BY DATE(AS_OF_DATE)` (`DATE()` keeps it working when `AS_OF_DATE` is a TIMESTAMP) returns one row per listed date that has data; a date with no rows is absent, so report it as missing. Use `CASE` for a literal mapping.
- **Also blocked:** `RESULT_SCAN`, `GET_DDL`, `LAST_QUERY_ID`, `GET_QUERY_OPERATOR_STATS`, `SYSTEM$*` and `CURRENT_USER/ROLE/ACCOUNT/WAREHOUSE/DATABASE/SCHEMA/SESSION/AVAILABLE_ROLES()` functions, `$var` session variables and `$$` quoted strings. Do not retry them; they are guardrails, not data problems.
- **Date fields** — `effective_date` for `JOURNAL_ENTRIES`; `month_end_date` for `MONTHLY_NAV_CALCULATIONS`; `investment_date` for `AGGREGATE_INVESTMENTS`
- **Deduplication** — for `MONTHLY_NAV_CALCULATIONS` and `AGGREGATE_FUND_METRICS`, use `QUALIFY ROW_NUMBER() OVER (PARTITION BY fund_uuid ORDER BY last_refreshed_at DESC) = 1`
- **ALLOCATIONS has multiple rows per fund** — always `GROUP BY fund_uuid` with `MAX(fund_name)` when using it for fund metadata

## SQL Compilation Safety Rules

- **Always schema-qualify tables**: `FUND_ADMIN.TABLE_NAME` (or `LOAN_OPS.TABLE_NAME` for loans, `<CUSTOM_SCHEMA>.TABLE_NAME` for the firm's custom data). A bare name defaults to `PUBLIC` where no customer tables exist.
- **Only query schemas visible in `dwh__list__tables`**: never query a schema that does not appear in that tool's output — unrecognized schemas are either internal-only or non-existent and will always fail.
- **`dwh__execute__query` does NOT accept a `schema` argument** — the schema is encoded directly in the SQL as `SCHEMA.TABLE_NAME`. Never pass `"schema"` inside the `arguments` dict.
- **`set_context` takes `firm_id` as a UUID string** — pass the UUID value returned by `list_contexts`, not a bare integer.
- **Use `fund_uuid` (VARCHAR), not `fund_id`** — the integer `fund_id` is internal-only and not available in customer-facing views.
- **Snowflake syntax only**: `LIMIT N` not `FETCH FIRST N ROWS ONLY`; `LIKE`/`RLIKE` not `SIMILAR TO`; `ROW_NUMBER() OVER (...)` not bare `ROW()`; `DATE_TRUNC` not `ROUND` on dates; UUID values are strings (`fund_uuid = '<uuid>'`).
- **Searching every column for a name**: a `*` inside a function, as in `OBJECT_CONSTRUCT(*)`, is only allowed in a `SELECT` list; in `WHERE` it fails with `Use of * as a function argument is only allowed in the SELECT clause`. Build the row text in a subquery and filter outside it: `SELECT * EXCLUDE (row_text) FROM (SELECT *, TO_VARCHAR(ARRAY_CONSTRUCT_COMPACT(*)) AS row_text FROM FUND_ADMIN.<TABLE_NAME>) WHERE row_text ILIKE '%<name>%' LIMIT 200`. Keep `ARRAY_CONSTRUCT_COMPACT`: it leaves out empty cells and column names, so neither counts as a match.
- **Wrong → right table names** — if the user or context uses any name on the left, use the right instead:

| ❌ Do NOT query | ✅ Use instead |
|---|---|
| `FUND_NAV` / `NAV_HISTORY` | `MONTHLY_NAV_CALCULATIONS` |
| `FUND_METRICS` / `FUND_PERFORMANCE_SUMMARY` / `FUND_PERFORMANCE_METRICS` / `FUND_PERFORMANCE` | `AGGREGATE_FUND_METRICS` |
| `CAPITAL_CALLS` / `FUND_CAPITAL_CALLS` | `CAPITAL_ACTIVITIES` |
| `INVESTMENTS` (bare) | `AGGREGATE_INVESTMENTS` |
| `PORTFOLIO_COMPANIES` | `read_tool({"name": "fa__list__portfolio_companies"})` — not a queryable table |
| `FINANCIAL_STATEMENTS` / `FINANCIALS` / `PROFIT_AND_LOSS` / `KPIS` / `PORTFOLIO_KPIS` | `COMPANY_FINANCIALS` (KPIs) or `JOURNAL_ENTRIES` (P&L) |
| `INVESTORS_PARTNER` | `PARTNER_DATA` |
| `FUNDADMIN_DATASHARE_*` (with full dbt prefix) | Use short name: e.g. `MONTHLY_NAV_CALCULATIONS` |

- **Wrong column names**: Domain-specific corrections are in each semantic layer file's `⚠️ Common Mistakes` section. Always run `dwh__get__table_schema` to verify column names before querying. Cross-domain shortcuts that frequently produce `invalid identifier` errors:

| ❌ Do NOT use | ✅ Use instead | Table |
|---|---|---|
| `NET_IRR` / `IRR` | `net_lp_irr` (LP net) or `deal_irr` (gross) | `AGGREGATE_FUND_METRICS` |
| `PRICE_PER_SHARE` | `ORIGINAL_ISSUE_PRICE` | `FINANCING_HISTORY` |
| `AMOUNT_RAISED` | `ESTIMATED_CASH_RAISED` or `CALCULATED_CASH_RAISED` | `FINANCING_HISTORY` |
| `HEADQUARTERS_CITY` / `HEADQUARTERS_STATE` / `HEADQUARTERS_COUNTRY` | `CITY` / `STATE` / `COUNTRY` | `CORPORATION_BASIC_INFO_V2` |
| `LEGAL_NAME` / `NAME` / `COMPANY_NAME` | `CORPORATION_NAME` | `CORPORATION_BASIC_INFO_V2` |
| `TRANSACTION_DATE` / `POSTING_DATE` / `ENTRY_DATE` | `effective_date` | `JOURNAL_ENTRIES` |
| `OWNERSHIP_PERCENTAGE` / `OWNERSHIP_PCT` | `PERCENTAGE` (TEXT or NUMBER — cast with `TRY_TO_DECIMAL(TO_VARCHAR(PERCENTAGE), 38, 10)`) | `FUND_CORPORATION_OWNERSHIP` |
| `OUTSTANDING_QUANTITY` | `OUTSTANDING_SHARES` | `SUMMARY_CAP_TABLE` |
| `BOOL_OR(col)` | `BOOLOR_AGG(col)` | *(any table)* — Snowflake has no `BOOL_OR` |
| `SHARE_CLASS_NAME` | `SHARECLASS_NAME` | `FINANCING_HISTORY` — one word, no underscore between SHARE and CLASS |
| `rows` / `ROWS` (as a column alias) | any other alias (e.g. `row_count`, `cnt`) | *(any table)* — `ROWS` is a Snowflake reserved word; using it as a column alias causes `syntax error unexpected 'ROWS'` |

## DWH Tool Invocations — Exact Forms Required

Use `read_tool` with these exact double-underscore names. Any other form (colon syntax, single underscores, direct tool invocations) returns `NotFoundError: Unknown tool`.

| Task | Exact invocation |
|---|---|
| Run SQL | `read_tool({"name": "dwh__execute__query", "arguments": {"sql": "SELECT ..."}})` |
| Natural-language question | `read_tool({"name": "dwh__execute__question", "arguments": {"question": "..."}})` |
| List tables in a schema | `read_tool({"name": "dwh__list__tables", "arguments": {"schema": "FUND_ADMIN"}})` |
| Get a table's columns | `read_tool({"name": "dwh__get__table_schema", "arguments": {"table_name": "TABLE_NAME", "schema": "FUND_ADMIN"}})` |

- `dwh__execute__query` key is `sql` (not `query`).
- `dwh__execute__question` keys: `question` (required). Do not pass `sql`, `fund_uuid`, `firm_uuid`, `format`, or any other key.
- **JSON keys with spaces in VARIANT columns** — `col:'Key With Spaces'` and `col["Key With Spaces"]` both fail with `SQL compilation error`. For keys containing spaces, use escaped inner quotes: `col:'"Key With Spaces"'::STRING`. This applies to `AGGREGATE_INVESTMENTS.TAGS_JSON` and any other VARIANT column with spaced key names.
- **`ORDER BY` with `SELECT DISTINCT`** — columns used in `ORDER BY` must also appear in the `SELECT` list when using `DISTINCT`; otherwise Snowflake raises `is not a valid order by expression`.

## Deep Links

`include_links: true` required when users wants a direct link to the app. It adds a `_links` entry to each row for supported entity UUID columns:

`include_links` adds a `_links` entry to each row for supported entity UUID columns. Supported fields and their requirements:

| Column | Links to | Requires |
|---|---|---|
| `journal_entry_gluuid` | Journal entry page | `fund_uuid` column in result |
| `journal_entry_line_id` | Journal tab | `fund_uuid` column in result |
| `asset_id` | Investments tab | `fund_uuid` column in result |
| `partner_interest_group_id` | Partners tab | `fund_uuid` column in result |
| `entity_link_id` | Portfolio company page | `fund_uuid` or `firm_carta_id` column in result |
| `issuer_entity_link_id` | Portfolio company page | `fund_uuid` or `firm_carta_id` column in result |

**Always include the resolver column(s) in every SELECT** — `_links` is silently empty without them:
- Include `fund_uuid` whenever the result contains `journal_entry_gluuid`, `journal_entry_line_id`, `asset_id`, or `partner_interest_group_id`
- Include `fund_uuid` or `firm_carta_id` whenever the result contains `entity_link_id` or `issuer_entity_link_id`
- Include these columns even when you don't display them to the user

**Using `_links`:** when a row has a `_links` entry, hyperlink the entity's display name (fund name, company name, LP name) to `row["_links"][field]["web_url"]`. Use the value verbatim — never reconstruct or guess URLs.

## General Presentation Rules

Each semantic file's `## Presentation` section is the source of truth for its domain. When a semantic file does not specify, fall back to these defaults:

- **Render results as a markdown table** with clear column headers
- **Use names, never raw UUIDs** as row identifiers — fund name, company name, LP name
- **Currency** — `$X,XXX` with commas; negatives/outflows in parentheses `($X,XXX)`; bold totals `**$X,XXX**`
- **Percentages** — `X.XX%`
- **Multiples** — `X.XXx` (e.g. MOIC, TVPI, DPI)
- **Missing values** — show `—` rather than `0` or `null` to avoid implying a real zero
- **Use Carta voice** — "your fund's NAV", "your portfolio", not "query results"
- **State what the query returned, not why** — give no cause, reason or interpretation the rows do not carry: why a month has no entries, why a figure is negative, why two sources differ, what an account's entries "probably" are. For a missing or surprising result, state the fact ("no entries dated October or November") and stop, or offer the read that would explain it.
- **Keep the source's name for a figure** — when two sources give different figures for the same thing, show both with their sources; never relabel one (for example, calling one source's cost a value).

## Terms

| Acronym | Definition |
|---------|------------|
| NAV | Net Asset Value |
| TVPI | Total Value to Paid-In |
| DPI | Distributions to Paid-In |
| IRR | Internal Rate of Return |
| MOIC | Multiple on Invested Capital |
| FMV | Fair Market Value |
