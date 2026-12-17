---
name: carta-portfolio-analytics-app
description: >-
  Spin up an interactive local web console for firm-wide PORTFOLIO-COMPANY ANALYTICS over Carta Fund
  Admin + Data Collection data — a React app (read, plus inline KPI corrections published to Carta)
  spanning operating KPIs, valuation, cap tables, risk and benchmarking. Tabs: Overview (ranked
  investment-health table), Company KPIs (company × KPI pivot over time), Insights (quadrant,
  signals, benchmarks), Reporting health (completeness, data quality, what changed) and Custom
  formulas + covenants; each company gets a one-page Company page with a PDF tearsheet. Covers EVERY
  KPI a company reports, not a fixed list. Invoke with a firm name, e.g. "portfolio analytics for
  Acme Ventures". Offers the hosted app at analytics.carta.cloud as an alternative to the local
  build. NOT FOR: a one-off number or KPI answered in chat (carta-explore-data); scenario modeling,
  repricing or exit/reserve planning (carta-fund-modeling).
argument-hint: "<firm name or Carta firm URL — required for a local build>"
version: 0.1.0
model: inherit
allowed-tools:
  - mcp__carta__welcome
  - mcp__carta__call_tool
  - mcp__carta__read_tool
  - mcp__carta__set_context
  - mcp__carta__list_contexts
  - mcp__carta__get_current_user
  - mcp__carta__search_tools
  - mcp__carta__skill_checkpoint
  - mcp__carta_production__welcome
  - mcp__carta_production__call_tool
  - mcp__carta_production__read_tool
  - mcp__carta_production__set_context
  - mcp__carta_production__list_contexts
  - mcp__carta_production__get_current_user
  - mcp__carta_production__search_tools
  - mcp__carta_production__skill_checkpoint
  - mcp__claude_ai_Carta__welcome
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__set_context
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__get_current_user
  - mcp__claude_ai_Carta__search_tools
  - mcp__claude_ai_Carta__skill_checkpoint
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__welcome
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__set_context
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__get_current_user
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__search_tools
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__skill_checkpoint
  - Read
  - Write(~/.cache/carta-portfolio-analytics-app/**)
  - AskUserQuestion
  - Bash(uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/scripts/fm_paths.py *)
  - Bash(uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/scripts/save_query_result.py *)
  - Bash(uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/scripts/emit_stem_sql.py *)
  - Bash(uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/scripts/save_batch_result.py *)
  - Bash(uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/scripts/build_kpi_datadir.py *)
  - Bash(uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/scripts/serve.py *)
---

<!-- carta:plugin-version -->
<carta-plugin>carta-investors:7.111.31</carta-plugin>

> **If this plugin's files can't be found:** a path that still shows an unreplaced `${…}` variable, or a "not found" when you read or run one of this skill's files, means the skill loaded before this session's computer link was ready. Invoke this skill once more with the Skill tool and use the paths that copy gives. If they're still unreplaced, tell the user Carta's plugin files aren't available in this session yet (link your computer, then ask again) and stop. Don't search the disk for them.

<!-- Carta investor tooling. React app (in-browser JSX transpile) fed by Data Collection KPIs. -->

# Carta Portfolio Analytics (portfolio-company analytics console)

Builds a firm's portfolio-company dataset from Carta — operating KPIs from **Data
Collection** (`COMPANY_FINANCIALS`), plus valuation, returns, and cap-table data from
**Fund Admin** when available — writes it to a local data dir as `kpi.json`, and launches
a prebuilt React app via `serve.py`. **The browser never calls the Carta MCP** — this
skill fetches the data; the server only serves JSON + the built app.

## Gate 0 — Hosted or local (ask first)

> **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-portfolio-analytics-app", checkpoint_label="skill_started")` before proceeding. `<SERVER>` is the Carta MCP server whose `skill_checkpoint` tool this session has. If there is none, or any checkpoint call fails, carry on: checkpoints never stop a run. A run that has not recorded `skill_started` records no other checkpoint.

Each run records each checkpoint at most once, and exactly one of `skill_finished` or `skill_failed`. A step reached again later in the same run (a re-fetch after a scope failure, a chat "Refresh KPI data" after launch, a relaunch) does not checkpoint again.

Carta hosts this app at **https://analytics.carta.cloud**. The user signs in with Carta there and the app
shows only the firms their Carta login can open, so the hosted path needs no firm name, no Carta MCP beyond
the checkpoints and no local cache. Before anything else — before the firm prompt, any cache scan or any MCP call other than the `skill_started` checkpoint — ask with
`AskUserQuestion`:

> **Header:** "Where to run"
> **Question:** "Open the hosted Portfolio Analytics app, or build it locally on this machine?"
> - **"Open hosted app"** — Use it in your browser at analytics.carta.cloud: sign in with Carta, nothing
>   to install. The formulas, notes, views and favorites you make are automatically saved and viewable by
>   other members of your firm.
> - **"Build locally"** — Run it on this computer from your firm's data, pulled through your Carta
>   connection. The formulas, notes, views and favorites you save stay on this machine, visible only to
>   you.

Skip the question when the invocation already chose: "hosted", "online" or analytics.carta.cloud → hosted; "local", "build",
"refresh", or reopening a local dashboard → local. A pasted Carta firm URL chooses
neither, so ask as usual.

- **Hosted** → reply with the link, record the `skill_finished` checkpoint below, then end the turn: "Open **https://analytics.carta.cloud** in your
  browser, sign in with Carta, and pick your firm." Do **not** ask for a firm, scan caches, touch the MCP beyond the
  checkpoints or launch `serve.py`.
  A firm with more than 60,000 KPI rows loads only its latest years there (7, 5, 4, then at least 3),
  and the sidebar says "History from <date>". For the full history of such a firm, offer the local build.

  > **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-portfolio-analytics-app", checkpoint_label="skill_finished")` once the hosted link has been given.
- **Local** → continue with the firm check below and Step 0.

## No demo data — an Investment Firm Account is required
Never fabricate, synthesize, or fall back to demo data. Every dashboard runs
against **one real Carta Investment Firm Account's** Data Collection KPIs —
fetched fresh or served from a prior local cache.

**For a local build, confirm the Investment Firm Account before doing anything else.** If the
invocation does not name a firm (or names one ambiguously), do **not** auto-pick and
do **not** silently open a cache — **prompt the user with `AskUserQuestion`**:

> **Header:** "Firm account"
> **Question:** "Which Carta Investment Firm Account should I build this dashboard
> for? (firm name or Carta firm URL)"
> Offer any locally-cached firms as options (from `list-dashboards`), plus an "Other"
> free-text path for a new firm name / URL.

Only proceed once a firm is chosen. This prompt is mandatory on every local build
that doesn't unambiguously name a firm — it follows the hosted-or-local choice.

## Launch order — cache-first, MCP-lazy
Launching a warm cache needs **no MCP call except its checkpoints**. Resolve the firm name and check the local
cache before touching any MCP beyond the checkpoints; a fresh cache launches with no MCP call except its checkpoints. Only a
build/refresh identifies the MCP and resolves the firm over it.

## Step 0 — Resolve identity + check the local cache
Run silently (no step narration). A pasted Carta firm URL/UUID → parse the id and
match caches:
```bash
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/scripts/fm_paths.py" find-by-id "<parsed_id>"
```
A firm NAME → cache check (read-only; do not slugify yourself):
```bash
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/scripts/fm_paths.py" resolve "<firm name>"
```
- `snapshot_age_days=<N>` (**cache hit**) → greet, then launch (Step 4) on fresh
  (< 30 days); on stale, `AskUserQuestion` "Use cached (N days old)" vs "Re-fetch".
- `snapshot_age_days=none` with `suggested_match=` lines → did-you-mean picker.
- no hit → `list-dashboards`; if a firm was supplied and no plausible cache
  matches, go to **BUILD (Step 1)**; if none supplied and none cached, run the
  mandatory **Investment Firm Account** `AskUserQuestion` prompt (see "No demo data"
  above) and wait for a firm before doing anything else.

> **Greeting (single message):** "Welcome to Carta Portfolio Analytics. This builds a
> local web app to slice and dice your portfolio companies — operating KPIs from Data
> Collection, plus valuation, cap tables, and benchmarking from Fund Admin." Then one cache-status line: on a
> hit, "A cache for **\<Firm\>** already exists — reloading your dashboard." On a
> build, "First run for this firm — give me a minute to pull the KPI data and build
> the app."

**Authorization on cache launch:** a cache launch never re-touches Carta beyond its checkpoints; a refresh
goes through live MCP auth (the natural re-check).

## Step 1 — BUILD: identify the Carta MCP + resolve the firm
Reached only on a build/refresh. Scan for a connected `mcp__<SERVER>__*` Carta
server; use its prefix for `list_contexts`/`set_context`/`read_tool`/`call_tool`. None
connected → stop: "No Carta MCP is connected. Building needs one — connect the
carta-investors plugin's MCP. Cached dashboards still open without it."

**Classify the environment from the MCP server's name.** A name containing `test`/`sandbox`/`demo`/`preprod`/`preproduction` (case-insensitive) → `cartaEnvironment = "nonprod"`. Everything else — `carta`, `carta_production`, any other name, or an opaque UUID — → `"production"`. This is a customer-facing plugin, so the common case by volume is real production usage; an unrecognized identifier is far more likely a production connector we haven't named than a staff test session, and staff noise is filterable downstream. Carry `cartaEnvironment` to Step 3's `meta.json`.

Resolve the firm: `list_contexts {firm_name:"<typed name>"}` (always pass the name).
Parse **firm name** = leading text, **firm_uuid** = the hex UUID token. One →
use it; multiple → match/`AskUserQuestion`; zero → ask to re-enter.
`set_context {firm_id:<firm_uuid>}`. Capture the integer `#<digits>` as `firmId`
if present, else null. Then fetch `pk` per `${CLAUDE_PLUGIN_ROOT}/references/launch-user-id.md` (Build path).

Key the cache on the canonical name:
```bash
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/scripts/fm_paths.py" resolve "<canonical name>"
```
Use its printed `slug`/`raw_dir`/`dashboard_dir` as the build target.

## Step 1b — How much history? (size probe, then ask only if it's big)
Before fetching, run the **§0b size probe** — one row, no paging. Then:

- **Under 25,000 rows** → fetch the **full history**, say nothing. Most firms land
  here (a firm with a few dozen portcos is ~13k rows, where a 3-year window would
  save under 12%). Don't tax a small firm with a question that doesn't matter.
- **25,000 rows or more** → `AskUserQuestion` **before** fetching:

> **Header:** "History"
> **Question:** "\<Firm\> has **\<row_count\>** KPI data points spanning
> \<first_period\>–\<last_period\>. How much should I load?"
> - **"Last 3 years (recommended)"** — faster to build; covers year-on-year
>   comparisons, the forecast backtest and covenant LTM tests. *(state the
>   approximate kept-row count)*
> - **"Everything"** — the full history; slower, and worth it for long-run trend
>   work.
> - *(free-text "Other" lets them name a different cutoff, e.g. "since 2020")*

Pass the chosen cutoff as `period_end >= '<since>'` in **§1 and §1b** (target period
only — never filter forecasts on `as_of_date`), then to the build:
`--since <YYYY-MM-DD>`. It is recorded in `kpi.json` as `source.since` and shown in
the app's sidebar.

**Two consequences to state when a window is applied**, because they are real:
- **"Started reporting" in the Coverage tab is suppressed** — with a window you cannot
  tell a genuinely new reporter from a company whose earlier history was simply not
  fetched. The app hides that panel rather than reporting a false positive.
- Forecast-accuracy and coverage history only reach back to the cutoff.

A cached dashboard records its window; **re-run and choose "Everything" to widen it**
(a widened window needs a re-fetch — the raw cache only holds what was pulled).

### Position KPIs on the KPIs tab

The KPIs tab's KPI picker is split in two: **KPIs** (what the company reports) and
**Position KPIs** (facts about the firm's stake — ownership %, gross MOIC, deal IRR,
cost, current value, proceeds, unrealized, implied valuation, price per share, post-money,
mark vs last round). Position KPIs render in their own **Current** column, not in the
period columns, because each is a single point-in-time value with no history.

Only KPIs with real data are offered, so coverage degrades honestly:
- a fund-admin firm gets the full list;
- a firm with **cap-table portcos but no fund admin** still gets **Ownership %** and
  **Post-money**, since both come from the cap table (§ `fdshares`);
- a pure Data Collection firm gets no picker at all.

**Ownership % needs the `own_pct` columns added to the `fdshares` query.** A dashboard
built before that change simply won't offer Ownership %; re-run the fetch for that firm
to pick it up. Everything else on the list works from data already cached.

### Qualitative KPIs

A company can report a **flag**, a **date** or **free prose** as a KPI — a
fundraising-required yes/no, a predicted cash-out date, a written note. These come
back in `string_value`, and `unit_type` types them:

- **Boolean** → parsed to 1/0, shown as the reported word. Sortable and rule-testable.
- **Date** → parsed to a real date, shown as reported, plus a numeric companion KPI
  `Months to <label>` (signed; negative = already past) so a covenant can test
  *"cash-out inside 6 months"*.
- **anything else** → display-only text; excluded from charts, growth and rankings.

They sort to the **top** of every KPI list and get their own **Qualitative KPIs**
card under the KPI snapshot on the Company page. The build summary reports `qualitativeMetrics` and
`qualitativeCompanies`. Forecasts stay numeric-only.

### Cap table (a card on the Company page, not a top-level tab)

Fetch §4 (`capstack`) to enable it. One read, no sub-tabs: a banner (fully diluted,
outstanding, authorized, cash raised, and — when preferred classes and a company value exist —
the preference stack, coverage and what is left for common), one share-class table carrying
both structure and the recorded rights (OIP, multiple, participating, dividend, preference),
option pools and convertibles, the liquidation stack, then **Holdings** — the fund-admin
Schedule of Investments with each fund's fully-diluted ownership, or the per-fund ownership
split alone for a cap-table-only firm. Each block hides itself when its data is missing, so a
firm with holdings but no cap table still gets Holdings. The same card also opens inline from
an Overview row's drawer.
There is **no top-level Cap table tab**: it rendered the same components as the Company
page's card, so it was retired and old `/captable` links redirect into the Company page.

When a company has no cap table the tab says why, from its `entityKind`: a Carta customer that has not shared it, a paper company, or a general-ledger-only issuer. The Overview table offers an **Issuer type** column and filter on the same field.

The named-shareholder register (`STAKEHOLDER_CAP_TABLE`) is readable for companies that grant the
firm Detailed cap table access, but the app does not fetch it: it shows no per-holder or co-investor
breakdown, and its cap table is share-class level only. For who holds what, point the user to
`carta-co-investors` (current holders and co-investors) or `carta-explore-data`.

Two things to know when running it:

- **Holdings come only from fund administration.** A fund-admin firm shows per-asset Schedule
  of Investments lines (from `holdings.ndjson`, already cached — no extra query). A firm
  without fund administration has none, so the "our holdings" panel shows nothing for it.
- **Duplicate corporations.** Duplicate cap tables for one company are merged by company id (the entity link); two corporations with the same display name (`Acme Corp` and `Acme Corp.`) stay separate because they have different entity links, so the builder keeps the most complete cap table only when duplicates land on one company's own id and prints a NOTE naming the companies affected.

The build summary reports `capTableCompanies`, `capTableClasses` and `soiCompanies` — check
them, and expect the cap table to be far better covered than the holdings detail.

## Step 2 — Fetch the KPI data → raw query files
All 12 stems (`funds`, `financials`, `forecasts`, `holdings`, `fdshares`, `deal_irr`, `capstack`, `holdings_history`, `entity_identity`, `corporation_links`, `investment_tags`, `entity_settings` — see `references/queries.md` for what each covers and powers) filter on no hand-templated `fund_uuid` IN-list. `holdings`/`fdshares`/`deal_irr`/`holdings_history` reach fund scope through a `NOT ILIKE '%SPV%'` subquery over `MONTHLY_NAV_CALCULATIONS` (same shape as `funds`'s own query); `capstack` has no fund/firm column to filter on at all.

**Firm-scope guard — pass the firm on every emit AND every save.** `set_context` row scoping alone is not trusted: a staff user's row-access grant is one shared slot per user (not per session), and the user's other surfaces (another Claude session, fund-admin Data Explorer, the `carta dwh` CLI) can rewrite it mid-refresh — that once served another firm's entire Data Collection universe into a build. So every `emit_stem_sql.py` call below takes `--firm-uuid "<firm_uuid>"` (Step 1's firm), which pins each firm-bearing stem with `firm_id = '<firm_uuid>'` and selects `firm_id`; every `save_query_result.py` / `save_batch_result.py` call takes `--expect-firm "<firm_uuid>"`, which refuses any page whose rows carry another firm (writing `<stem>.ndjson.scope_error` and nothing else). `capstack` alone has no firm column: `save_batch_result.py` skips its row check but refuses the whole batch when any sibling stem fails, and a truncated `capstack` paged singularly is fetched in the same session moments later. On a scope failure: **do not build** — re-run `set_context {firm_id:<firm_uuid>}` and re-fetch the affected stem (or the whole batch) from offset 0; if it fails twice, stop and report it to the user (their grant is being actively rewritten by another surface).

5 of the 12 stems — `funds`, `holdings`, `fdshares`, `deal_irr`, `capstack` — are light enough to batch into one `dwh__execute__queries` call, collapsing 5 serial per-stem model turns into one with no fund-UUID list ever hand-templated or emitted. `financials`, `forecasts` and `holdings_history` are deliberately kept OUT of the batch and fetched separately (step 5 below) because they are the large, heavily-paged time-series stems (`financials` alone can run several MB on a large firm), and bundling them into the same parallel batch as the light stems risks exceeding the MCP session/exec timeout — confirmed on a large firm where a batch of all stems failed but the light-stems-only batch completed reliably in about 45s. `entity_identity` is also fetched on its own rather than in the light batch, but for a different reason: it is small, not paged, but its `--verify-complete --unique-key entity_link_id` integrity check needs to run against its own result rather than a batch response shared with four other stems.

1. **Emit the batch:**
   ```bash
   uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/scripts/emit_stem_sql.py" \
     batch --firm-uuid "<firm_uuid>" ${SINCE:+--since "$SINCE"}
   ```
   Prints a JSON array of batch objects — `{"batch":0,"format":"ndjson","limit":10000,
   "stems":[...],"queries":[...]}` — with `stems[i]` aligned to `queries[i]`. Only the 5
   light stems (`_BATCH_ORDER`) are in the batch — `financials`/`forecasts` are excluded and
   fetched separately in step 5. All 5 fit in the one batch (the cap is 10 queries per
   `dwh__execute__queries` call). `--since` has no effect on the batch (it only reaches
   `financials`/`forecasts` via their own `sql` calls in step 5); pass it when Step 1b chose
   a window regardless, so it is available for step 5.

2. **Issue it as ONE call:**
   ```
   read_tool({"name":"dwh__execute__queries","arguments":{"queries": <batch.queries>,
     "limit": 10000, "format": "ndjson", "response_mode": "inline"}})
   ```
   Pass `limit`/`format`/`response_mode` explicitly — the tool defaults to
   `limit:1000`/`format:markdown`, both wrong here, and `response_mode:auto`, which is the
   bug: for ndjson `auto` guesses whether the client accepts a binary blob from its reported
   name, and on the surfaces that guess wrong the result's `content[1]` blob is rejected
   client-side (`-32602 invalid_union`, "expected text"). The run then falls back to markdown,
   whose pipe-table parse is lossy for JSON columns. `response_mode:"inline"` forces the
   lossless single-text ndjson envelope, so the markdown fallback never triggers. The queries
   run in parallel server-side and return a positional JSON array, one element per query
   (`{index, total_rows, result}` or `{index, error}`). (The in-app refresh in
   `scripts/refresh.py` is the one place that passes `"blob"` instead: its client is always
   the Claude Code CLI, which persists the body to disk and hands the model a one-line ack,
   and it falls back to `"inline"` on its own if the blob shape is rejected.)

3. **Capture the whole batch into per-stem files — never hand-split or hand-author
   ndjson.** Two cases:
   - **Large result** → the harness persisted it and printed the absolute path in its
     result message ("Output has been saved to …") — pass that path directly.
   - **Small inline result** → Write the raw tool result verbatim to `<raw_dir>/batch.raw`,
     then pass that file.
   ```bash
   uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/scripts/save_batch_result.py" \
     <result_path> "<raw_dir>" --stems funds,holdings,fdshares,deal_irr,capstack \
     --expect-firm "<firm_uuid>"
   ```
   It writes each stem's `<raw_dir>/<stem>.ndjson` — an empty file for 0 rows or a failed
   query, so the fetch contract's "the file must exist" still holds — and prints one
   status line per stem:
   - `<stem> N row(s)` — captured.
   - `<stem> 0 rows (empty file)` — genuinely empty for one of these 5 light stems.
   - `ERROR stem=<stem>: <msg>` — that one query failed inside the batch; re-run it as a
     single `dwh__execute__query` to surface the error, then capture with
     `save_query_result.py`.
   - `TRUNCATED stem=<stem> next_offset=<N>` — that stem hit the 10k page limit and is
     incomplete; page it (next step). Don't treat `TRUNCATED` as success.

4. **Page any truncated stem — singular, not batched.** Re-emit just that stem's SQL and
   fetch the next page with a single `dwh__execute__query`:
   ```bash
   uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/scripts/emit_stem_sql.py" \
     sql <stem> --firm-uuid "<firm_uuid>" ${SINCE:+--since "$SINCE"}
   ```
   ```
   read_tool({"name":"dwh__execute__query","arguments":{"sql": <that SQL>, "limit": 10000,
     "offset": <next_offset>, "format": "ndjson", "response_mode": "inline"}})
   ```
   ```bash
   uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/scripts/save_query_result.py" \
     <result_path> "<raw_dir>/<stem>.ndjson" --append --verify-complete --unique-key "<key>" \
     --expect-firm "<firm_uuid>"
   ```
   Repeat with `offset` = the newly reported `next_offset` until no `<stem>.ndjson.truncated`
   marker remains. Use the stem's `--unique-key` from the per-stem list in the **Fallback**
   note below (`holdings` → `fund_investment_key`, etc.) so a mis-tiled or short page fails
   the fetch rather than building silently.

5. **Fetch `financials` and `forecasts` — singular paged calls, kept OUT of the batch.**
   These are the two large time-series stems (see the rationale at the top of this step);
   they are never part of the batch, so fetch each from offset 0 using the exact same
   emit/call/save/page loop as step 4, starting cold instead of reacting to a `TRUNCATED`
   status:
   ```bash
   uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/scripts/emit_stem_sql.py" \
     sql financials --firm-uuid "<firm_uuid>" ${SINCE:+--since "$SINCE"}
   ```
   ```
   read_tool({"name":"dwh__execute__query","arguments":{"sql": <that SQL>, "limit": 10000,
     "offset": 0, "format": "ndjson", "response_mode": "inline"}})
   ```
   ```bash
   uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/scripts/save_query_result.py" \
     <result_path> "<raw_dir>/financials.ndjson" \
     --verify-complete --unique-key "legal_name,general_ledger_issuer_id,corporation_id,llc_entity_id,mnemonic|name,frequency,period_end" \
     --expect-firm "<firm_uuid>"
   ```
   Then repeat with `sql <stem> --append` at each reported `next_offset`, passing the same `--verify-complete --unique-key "legal_name,general_ledger_issuer_id,corporation_id,llc_entity_id,mnemonic|name,frequency,period_end"` flags on every paged call:
   ```bash
   uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/scripts/save_query_result.py" \
     <result_path> "<raw_dir>/financials.ndjson" --append \
     --verify-complete --unique-key "legal_name,general_ledger_issuer_id,corporation_id,llc_entity_id,mnemonic|name,frequency,period_end" \
     --expect-firm "<firm_uuid>"
   ```
   until no `financials.ndjson.truncated` marker remains — same loop as step 4. `financials`
   is deduped by its own `QUALIFY` (latest `as_of_date` per
   company identity/`mnemonic`/`frequency`/`period_end`), so it pages far fewer times in
   practice than the §0b size probe's raw `row_count` suggests — that count is over
   undeduped source rows, before the dedup collapses repeat submissions of the same
   KPI/period. 0 rows is fine for `financials` in particular: it may legitimately return
   0 rows when the firm isn't in Data Collection — save the empty file, build anyway, and
   tell the user their portcos don't currently report KPIs into Carta.

   Fetch `forecasts` the same way, but its `save_query_result.py` calls pass `--verify-complete --expect-firm "<firm_uuid>"` and no `--unique-key`: forecasts keeps every vintage, so it has no unique key to check — only that the assembled row count matches the server's `total_rows`.

   Fetch `holdings_history` the same way too (paged, from offset 0), passing `--verify-complete --unique-key "_pk"` on every call — `_pk` is the table's unique row key, so the integrity check catches any mis-tiled or dropped page. It is **optional**: a firm with no fund administration returns 0 rows (save the empty file and build — the Company page's "SOI performance" card hides itself). `emit_stem_sql.py sql holdings_history --firm-uuid "<firm_uuid>"` → `dwh__execute__query` → `save_query_result.py <result_path> "<raw_dir>/holdings_history.ndjson" --verify-complete --unique-key "_pk" --expect-firm "<firm_uuid>"` (`--append` on later pages). If the query errors in an environment that lacks the table, write an empty `holdings_history.ndjson` and proceed — do not block the build on it.

   Fetch `entity_identity` the same way (singular, from offset 0), passing `--verify-complete --unique-key "entity_link_id"` — `emit_stem_sql.py sql entity_identity --firm-uuid "<firm_uuid>"` → `dwh__execute__query` → `save_query_result.py <result_path> "<raw_dir>/entity_identity.ndjson" --verify-complete --unique-key "entity_link_id" --expect-firm "<firm_uuid>"`. It is the company-identity bridge (`references/queries.md` §6): one row per portfolio company with its numeric Carta `corporation_id`, `corporation_uuid` and `is_carta_customer`. Attempt it always; 0 rows is legitimate — save the empty file and build (companies then keep typed fallback ids and `entityKind: null`). If `--unique-key entity_link_id` reports duplicates, the view returned rows with a NULL entity link; re-run the save without `--unique-key`, build, and expect `entityKind: null` for the affected rows.

   Fetch `corporation_links` the same way (singular, from offset 0), passing `--verify-complete --unique-key "general_ledger_issuer_id,corporation_id"` — `emit_stem_sql.py sql corporation_links --firm-uuid "<firm_uuid>"` → `dwh__execute__query` → `save_query_result.py <result_path> "<raw_dir>/corporation_links.ndjson" --verify-complete --unique-key "general_ledger_issuer_id,corporation_id" --expect-firm "<firm_uuid>"`. It lists every Carta corporation each GL issuer is linked to (`references/queries.md` §7), so KPIs and cap tables that report from a corporation the entity link does not name still land on that company. A firm with no rows writes an empty file — the build still runs.

   Fetch `investment_tags` the same way (singular, from offset 0), passing `--verify-complete --unique-key "_pk"` — `emit_stem_sql.py sql investment_tags --firm-uuid "<firm_uuid>"` → `dwh__execute__query` → `save_query_result.py <result_path> "<raw_dir>/investment_tags.ndjson" --verify-complete --unique-key "_pk" --expect-firm "<firm_uuid>"`. It holds the firm's company tags whether or not the firm runs its books on Carta (`references/queries.md` §8); the build joins them with the holdings tags. It is **optional**: if it errors or returns 0 rows, write an empty `investment_tags.ndjson` and build — tags then come from holdings alone.

   Fetch `entity_settings` the same way (singular, from offset 0), passing `--verify-complete --unique-key "_pk"` — `emit_stem_sql.py sql entity_settings --firm-uuid "<firm_uuid>"` → `dwh__execute__query` → `save_query_result.py <result_path> "<raw_dir>/entity_settings.ndjson" --verify-complete --unique-key "_pk" --expect-firm "<firm_uuid>"`. It carries per-company KPI display order saved in Carta (`references/queries.md` §9). It is **optional**: if it errors or returns 0 rows, write an empty `entity_settings.ndjson` and build — the Company page then uses the default KPI order.

   - If any `save_query_result.py` page prints `INTEGRITY CHECK FAILED` and exits non-zero (a `<stem>.ndjson.integrity_error` sidecar appears), the paged fetch tiled incorrectly or dropped a page. **Do not build.** Delete `<raw_dir>/<stem>.ndjson` and its markers and re-fetch the stem from offset 0; if it fails again, stop and report the mismatch to the user rather than building a partial dashboard.
   - If any `save_query_result.py` / `save_batch_result.py` call prints `SCOPE CHECK FAILED` and exits non-zero (a `<stem>.ndjson.scope_error` sidecar appears), the warehouse served another firm's rows — the session's row-access grant was switched mid-refresh by another surface of the same user. **Do not build.** Re-run `set_context {firm_id:<firm_uuid>}`, then re-fetch that stem (or the whole batch) from offset 0; if it fails a second time, stop and tell the user another of their sessions/surfaces is actively switching their firm context.

**Fallback — per-stem serial fetch.** If `dwh__execute__queries` is unavailable (`Unknown
tool` / `NotFoundError` on an older MCP), the ndjson call is rejected client-side, or
`save_batch_result.py` can't split the response (exit 2 — re-run with `--dump-shape` to
inspect the envelope), fetch the 5 light batch stems singly too, the same way step 5 already
fetches `financials`/`forecasts`: `emit_stem_sql.py sql <stem>` →
`read_tool({"name":"dwh__execute__query", "arguments": {"sql": <that SQL>, "limit": 10000,
"format": "ndjson", "response_mode": "inline"}})` → `save_query_result.py <result_path>
"<raw_dir>/<stem>.ndjson"`. Same pagination rules and the same 0-rows-is-fine-for-`financials`
guidance apply.

Pass `--verify-complete --unique-key "<key>"`, plus `--expect-firm "<firm_uuid>"` on every
stem except `capstack`, on every page of each light stem (same as
`financials`/`holdings_history` in step 5), so a saved-rows vs server `total_rows` mismatch
fails the fetch instead of silently building on a short/duplicated stem. Per-stem keys:
`holdings` → `fund_investment_key`; `fdshares` → `corporation_id,fund_id`; `deal_irr` →
`issuer_name,fund_uuid`; `capstack` → `corporation_id,security_class_id`; `funds` →
`fund_uuid`. This matters most when a stem falls back to `format:markdown`: a JSON/VARIANT
column (`holdings.tags_json`) is re-joined safely by `save_query_result.py`, and the
row-count check is the backstop if any row still mis-parses.

## Step 3 — Build the data dir (deterministic — do NOT hand-write JSON)
Write `<raw_dir>/meta.json` = `{"name":"<canonical name>","slug":"<slug from Step 1>",
"currency":"<code, optional>","mark":{"text":"<≤3 initials>","bg":"<hex>","fg":"<hex>"},
"firmId":<carta_id|null>,"firmUuid":"<firm_uuid>","cartaEnvironment":"<production|nonprod from Step 1>"}`. Then:
```bash
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/scripts/build_kpi_datadir.py" \
  --raw "<raw_dir>" --out "<dashboard_dir>" --meta "<raw_dir>/meta.json" \
  ${SINCE:+--since "$SINCE"}   # only when Step 1b chose a window
```
It writes `firms.json` + `kpi.json` and prints a one-line JSON summary
(metrics/companies/funds/periods). A firm with no Data Collection coverage yields
0 companies (a WARN, not an error) — the app opens to a clean empty state; tell the
user their portcos don't currently report KPIs into Carta.

## Step 4 — Launch
```bash
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/scripts/serve.py" \
  --data-dir "<dashboard_dir>" \
  --web-dir "${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/webapp" \
  --src-dir "${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-analytics-app/app/src" --detach
```
Append `--user-id <pk>` per `${CLAUDE_PLUGIN_ROOT}/references/launch-user-id.md` (the plugin's `references/`, not this skill's).

Run with **Bash run_in_background**; read the printed `http://127.0.0.1:<port>/?t=<token>`
(also in `<dashboard_dir>/.port` + `.token`) and give the user that URL.

The app opens on the **Overview** tab — a ranked, configurable investment-health table over
every company. The **Company page** is the deep-dive surface, in three tabs — Summary
(risk & signals, KPI snapshot with each KPI's portfolio rank and a reporting-health status
line, qualitative KPIs, investment returns, valuation & last round, credit), Cap table
(cap table + SOI performance) and Forecast — with
notes under every tab; every card and tab stays on the page, a card with no data saying what
is missing and where it comes from, and **Download PDF** prints every tab as one tearsheet.
It's a second-level page, not a sidebar tab of its own — the sidebar lists five top-level
tabs (Overview, Company KPIs, Insights, Reporting health, Custom formulas), and the Company
page opens by clicking any company name (in the Overview table, a KPI row, etc.), with the
sidebar's **Company KPIs** row highlighting while it's open. A company page is still a
shareable URL: `/firm/<slug>/company/<companyId>[/<tab>]` — the optional segment opens that
tab (`summary`, `captable`, `forecast`); a card id from an older link opens its tab and
scrolls to the card.

After the URL, add one line: "The console opens on an **Overview** ranking of every company
and spans a **KPIs** pivot, **Coverage**, a **Portfolio** board (triage + **Benchmarks**),
and **Formulas** — click any company name for its own deep-dive page with a PDF tearsheet.
Use the **Update data** button (top bar / sidebar) to check each dataset's freshness and
refresh one dataset or all of them, or just say 'refresh data'."

> **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-portfolio-analytics-app", checkpoint_label="skill_finished")` once the user has the dashboard URL and the line after it, whether the launch came from a cache hit or a build.

## Refresh / edits
There are two ways to refresh, and they share the same downstream scripts:

- **In-app Update-data button (a form).** The console's topbar/sidebar button opens a panel of dataset checkboxes — **Operating KPIs & Forecasts** as one row (the two time-series datasets run as one pull; see `scripts/datasets.py`), then Holdings & returns, Ownership & cap tables, Company tags and KPI order — each with its last-fetched time, all checked by default, and **one submit button** whose label names the run (**Refresh all** / **Refresh KPIs & Forecasts** / **Refresh N datasets**; disabled **Select a dataset** when nothing is checked). Submitting POSTs `/api/refresh` (`{}` for all, `{"datasets":[keys]}` for a subset); `serve.py` runs `refresh.py`, which spawns a **sandboxed headless `claude` subprocess** (allowed only `mcp__<prefix>__{welcome,set_context,call_tool}`, no Bash/Write, server-authored SQL) to fetch into the raw dir, streaming progress the app polls at `/api/refresh/status`. The user then clicks **Load new data** (`/api/refresh/apply`) to rebuild `kpi.json` and reload. `/api/capabilities` reports whether the button can run (a `claude` binary on PATH + a firm-id'd cache); when it can't, the panel shows freshness read-only and points at the chat fallback. Freshness is per-stem ndjson mtime, stamped into `kpi.json.source.datasets` + `source.builtAt` by the build. On an escalation (`needs_human`, e.g. a stem past 100,000 rows or an id-less cache) the panel falls back to the chat flow below. A full fetch lands in a `<stem>.ndjson.fetching` staging file and replaces the stem only once every page is in, so a fetch that stops short leaves the previous stem in place; a stem left with a `.truncated` or `.integrity_error` marker refuses to build until it is re-fetched. The refresh asks the DWH for `response_mode: "blob"`, so a 10,000-row page of `financials` (3–4 MB on a large firm) lands on disk and the model sees only an ack + path; every Carta MCP call it issues, including `welcome` and `set_context`, carries `_instrumentation_v2` (the server rejects calls without it, and the plugin hook doesn't run in the subprocess). The warehouse tables refresh every few minutes, and a refresh that lands mid-fetch shifts every later OFFSET page (on a large firm: 554 rows duplicated, 554 missed); the saver's integrity check catches that and the stem is fetched once more. The whole session is mirrored to `<raw_dir>/refresh.log` — read that first when a refresh fails.
- **The KPIs & Forecasts row can be narrowed by company and date.** Its **Narrow ›** button (rendered only when the firm has a company list and the in-app refresh is available; **Narrowed ›** once set, disabled when the row is unchecked) opens a second page inside the popover: an all-selected-by-default **company multi-select** ("All 298 selected · Clear" ↔ "2 of 298 selected · Select all"; bulk actions act on the searched rows while a search is active) and an optional **start date** ("All history · Set a date" ↔ "Jan 1, 2025 · Clear"). **Confirm** saves the draft back to the form (a summary line restates it: "Will refresh Operating KPIs & Forecasts for 2 companies since Jan 1, 2025."); **‹ Datasets** discards; the row's sub-line then carries the scope ("Updated 2h ago · 2 companies · since Jan 2025"). All-companies-selected sends **no** company filter; a subset is sent as `{"companies":{"ids":[…]}}` — `kpi.json` `companies[].id` values (name-keyed companies are not offered — they have no identity columns to filter by). Both filters narrow **Operating KPIs & Forecasts only**. `refresh.py` resolves the ids to warehouse identity values via the cached identity stems — the same mapping the builder's `company_key()` uses — and `emit_stem_sql.py` injects `AND period_end >= '<since>'` and `AND (general_ledger_issuer_id IN (…) OR corporation_id IN (…) OR llc_entity_id IN (…))` into `financials`/`forecasts` and nowhere else; no display name ever reaches SQL. Ids that don't resolve are skipped (all-unresolvable fails the run). A company-filtered fetch of a stem with a cached base takes a company-scoped merge (`merge_stem_delta.py --replace-companies`, `--since`-aware: drop only the selected companies' in-window rows, append the fresh ones) so every other company's data — and the selected companies' pre-`since` history — survives; a stem with **no** cached base falls back to an unfiltered full fetch so a narrow delta never becomes the whole cache. After any filtered run, `run_fetch` scans the merged cache and returns structured `companyWarnings` (`{id, noRows:[dataset keys]}` per selected company with nothing in the requested window — on a date-only run the population is every identity-keyed company — plus `{id, skipped:true}` per unresolvable id) with `selectedCount` and `filterSince`; the panel renders them grouped per dataset with per-company reason lines, 3 inline plus a **View all N ›** page with reason-filter pills. The filter lives exactly as long as its pull: the resolved filter file is deleted when the run ends and the whole form resets to defaults once the fetch lands. The filters are a **speed lever to pull less**; widening the window still needs a full chat "Refresh KPI data".
- **Operating KPIs and Forecasts refresh incrementally.** Both time-series stems select `instance_id` (one submission = one instance; the ids are monotonic). A refresh reads the cached stem's max `instance_id` and fetches only `instance_id > <max>` — the submissions logged since the last pull — into `<stem>.delta.ndjson`, then merges: `financials` replaces by its dedup key (`legal_name`, `general_ledger_issuer_id`, `corporation_id`, `llc_entity_id`, `mnemonic|name`, `frequency`, `period_end`) keeping the row that wins the SQL's own order (`as_of_date`, then `instance_id`), so a restated period takes the newer figure; `forecasts` appends, since every vintage is kept. Zero new rows keeps the cache and marks the dataset fresh. A cache built before `instance_id` was selected has no watermark, so its first refresh is one full pull that seeds it — no rebuild needed. Snapshot stems (`funds`, `holdings`, `fdshares`, `deal_irr`, `capstack`) and `holdings_history` stay full-replace. The history window (`source.since`) is unchanged: incremental changes how much of the window is re-fetched, not the window. What a delta cannot see: a submission edited in place or deleted upstream — the chat rebuild below refreshes those. A cache whose rows predate the identity columns (general_ledger_issuer_id, corporation_id, llc_entity_id) takes one full pull first, so old and new rows never key the same company two ways.
- **Companies are keyed by identity, not name.** `kpi.json` `companies[].id` is the company's Fund Admin `entity_link_id` (or a typed fallback `gl:` / `llc:` / `corp:` / `name:` when the `entity_identity` stem cannot place the row); `keyType` says which. Every company also carries `entityKind` (`carta-customer` / `paper` / `gl-issuer` / null), `cartaCorporationId` (numeric), `cartaCorporationUuid` and `cartaEntityLinkId`. The display name is never an identity — see `references/queries.md` §6. A company that first appears in a KPI-only refresh keys as `gl:<id>` until Holdings has been refreshed and supplies its entity link, so favourites and notes saved in that window move to the new id only if re-saved; the in-app pull refreshes every dataset, so this is a one-time window per new company.
- **Chat ("Refresh KPI data").** Re-run Steps 1–3 (overwrite JSON); the app reloads it. Still the fallback for anything the in-app button escalates.
- **In-app KPI corrections (Company KPIs tab).** A numeric KPI cell that maps to one reported reading has a pencil; editing it stages a correction in the portfolio document (`pendingEdits`) and the corrected figure shows everywhere immediately. A correction's state is a colored dot beside the value (hover it for the meaning): yellow while a draft is staged or publishing, blue once sent to Carta and awaiting the next refresh, red when Carta rejected it or the value changed upstream. The sidebar's **Publish N changes** control lists the batch (old → new per company · metric · period) and POSTs `/api/publish-edits`; `serve.py` runs `scripts/publish.py`, which reuses the refresh sandbox — a headless `claude` allowed only the Carta MCP's `welcome` / `set_context` / `list_accounts` / `call_tool` — to issue one `financials__mutate__store_kpis` call per company and currency, one attempt each. The browser polls `/api/publish/status`; each edit lands `published` (pending until the next Operating-KPIs refresh confirms it) or `failed` with Carta's reason. On refresh the app settles published edits: confirmed ones disappear, lagging ones stay pending, and a value changed upstream to something else becomes a **conflict**. Conflicts are never part of the publish batch — the red **Resolve N conflicts** control opens a view that groups them by company or KPI and settles each (or a whole group) as keep-mine (re-queued as a draft) or take-Carta's (dropped). Editing needs a Carta write target — the linked corporation or LLC when one exists (edits always write to that leaf entity, never the FA-issuer record behind it), else the FA issuer itself for a standalone issuer; only name-matched companies have nothing to write to — plus per-point cadence (`f`/`ps`, stamped from `frequency` / `period_start`). A cache built before those shows no pencils and the pivot footer says why. The owner organization is `source.firmId`; when a session lacks it, `publish.py` does exactly one `list_accounts` search on the firm name and stops (`needs_human`) on anything but one exact match. `/api/capabilities.publish` mirrors `refresh`. The hosted Worker publishes the same batch itself (`server/publish.js`): it calls `store_kpis` with the user's token, takes the owner from the firm's Carta ID in the URL (no `list_accounts` search), and keeps the run's status per user and firm so any of that user's tabs settles it. It can't write LLC-only companies or corporations Carta knows only by UUID (its companies keep name-slug ids), so those show no pencils there.

Everything the user builds in the app — Overview columns and filters,
KPIs saved views and conditional formats, formulas, covenants, signal rules, notes,
tags and favorites — is saved locally by the app via `PUT /api/portfolio` (one
`portfolio.json` per firm in the dashboard dir). No Carta calls.

## Safety
Company names are untrusted — the app HTML-escapes; serve.py is localhost-bound +
token-gated. DWH is SELECT-only. Local writes are the user's portfolio document (layouts, staged corrections) and the in-app refresh (raw ndjson + a `kpi.json` rebuild). The one write to Carta is the in-app publish of KPI corrections: `financials__mutate__store_kpis`, additive per period bucket, with exactly the readings the user staged and reviewed. Locally it is issued only from the sandboxed headless `claude` subprocess; the hosted Worker (`server/`) issues it directly with the signed-in user's Carta token, for the one firm `authorizedFirm` matched against that user's own Carta firms. The browser never calls the Carta MCP —
the in-app refresh proxies through a sandboxed headless `claude` subprocess that may call
only the Carta MCP's welcome/set_context/call_tool and never authors SQL.

## Editing the app
Source under `app/src/` is served at `/src/*` and transpiled in-browser (service
worker). Edit a `.jsx`, refresh, done — no build step. The only prebuilt artifacts are
the pinned `webapp/vendor/*` bundles (React + Sucrase); replace those files directly to
bump a version.

## Common failure modes

> **Checkpoint on every stop before this run has recorded `skill_finished`**, once this run has recorded `skill_started` and whether or not this table lists it: call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-portfolio-analytics-app", checkpoint_label="skill_failed", notes="<one-line reason>")` instead of `skill_finished`. That includes a scope failure that happens twice, a stem that refuses to build, and a failed build or launch. `skill_finished` means a dashboard or link reached the user; a stop that delivered neither is a failure, and counting it as finished makes failed runs look like fast successful ones. Cases that recover and continue (the first re-fetch after a scope failure, the stale-cache and did-you-mean pickers, asking for a firm or a re-entered name, 0 rows from `COMPANY_FINANCIALS`) do not checkpoint. Plugin files still unavailable after the second invocation (the note at the top of this file) is a `skill_failed` stop too.

| Situation | What to do |
|---|---|
| No Carta MCP connected | Exit: connect one; cached dashboards still open. |
| Firm unresolvable | `AskUserQuestion`: cache suggestions or "Build fresh from Carta". |
| No firm + no cache | Ask the user to name a firm first. |
| `COMPANY_FINANCIALS` returns 0 rows | Not an error — save empty `financials.ndjson`, build, and tell the user their portcos don't report KPIs into Carta Data Collection. |
