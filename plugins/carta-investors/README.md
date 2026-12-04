# Carta Investors

Claude Code plugin that gives Claude access to Carta Investors data.

## How it works

This plugin provides **skills** that teach Claude how to query fund metrics, regulatory reporting, performance benchmarks, and more via the Carta MCP server at `https://mcp.app.carta.com/mcp`.

## Installation

Install from the marketplace via `/plugin`, or add the Carta MCP server manually:

```bash
claude mcp add --transport http carta https://mcp.app.carta.com/mcp
claude plugin marketplace add carta/plugins
claude plugin install carta-investors
```

After installing, restart Claude Code and run `/mcp` to complete OAuth authentication.

### Try it out

- "What datasets are available in Carta?"
- "Show me NAV and TVPI for all my funds"
- "Pull our Form ADV data for 2025"
- "How does Fund I compare to its benchmark?"
- "What journal entries were posted last quarter?"
- "Build a 2026 budget for [company] from last year's actuals"
- "How are we pacing against the budget this year?"
- "Consolidating P&L for Krakatoa Ventures for March"

## Skills

### Reporting & data

| Skill | Description |
|-------|-------------|
| `carta-explore-data` | Query and explore investors data — NAV, partners, investments, accounting |
| `carta-form-adv` | Form ADV Schedule D regulatory data and firm rollup for registered advisers; Schedule D per-fund data and a manual-entry checklist for exempt reporting advisers. Both read the firm's positions in its own funds from Carta (read-only) so assets held through another of the firm's funds are counted once |
| `carta-fund-performance` | Fund performance page, and chat answers comparing a fund against peer benchmark cohorts |
| `carta-round-benchmarks` | Carta-wide round size, pre- and post-money valuation and percent-sold percentiles by stage, sector and US metro, and where a given round falls among them. Needs Data Explorer enabled for the active firm. |
| `carta-fund-forecasting` | Read-only Carta Fund Forecasting (formerly Tactyc) — list funds, fund-wide KPIs (TVPI, DPI, IRR, MOIC, NAV, reserves), performance tables, and per-investment analytics. |
| `carta-loan-dashboard` | Loan portfolio dashboard as a live Cowork artifact — KPI tiles (commitments, drawn, outstanding, scheduled payments) and every active loan, with a side panel per loan for terms, key dates, payments and draws. Refreshes from Carta each time it is opened. Invoke with "show my loans" or "loan dashboard". |
| `carta-lp-dashboard` | LP portfolio dashboard as a live Cowork artifact — fund allocations by firm, capital activity, NAV and quarterly fund performance, with TVPI, DPI and RVPI, for LPs viewing their own Carta portfolio. Its Documents tab and a document finder cover the LP's own K-1s, capital call and distribution notices, financial statements, PCAPs, subscription agreements and side letters, with an optional zip download (desktop / CLI). Refreshes from Carta each time it is opened. Invoke with "show my LP dashboard", "get my K-1s for 2023" or "show my capital call notices". |
| `carta-partner-rollforward` | Partner rollforward as a live Cowork artifact, firm-wide by default and filterable by fund or fund family — the in-app Partner Rollforward across funds, a month-by-month partners' capital walk with carried interest accrued broken out, a one-LP capital account statement by allocation bucket for audit confirmations, and a commitment / funded / unfunded rollforward for capital calls. Invoke with "partner rollforward" or "partners' capital rollforward". |
| `carta-nda-dashboard` | NDA insights dashboard — provision frequency, governing law, NDAs expiring in the next two years, expired NDAs whose confidentiality still runs, counterparties under an active non-solicit, no-contact, non-circumvention or standstill restriction, and every counterparty, in sortable, filterable tabs. Invoke with "NDA dashboard" or "who can't we solicit right now". |
| `carta-manco-reporting` | Interactive management-company reporting dashboard — a local React app over live ManCo financials with P&L drill-down, Budget vs Actuals, management fee income by fund, expense breakdowns, and journal-entry detail. Invoke with a firm name, e.g. "ManCo reporting for Demo Capital". |
| `carta-credit-card-reconciliation` | Open a fund's Credit Card Companion page beside the chat; list or summarize its credit card transactions; stage, discard or book a split across funds/accounts for one, from chat. |
| `deal-group-wf-health` | Read-only dashboard of waterfall health across a firm's deal groups (pass any firm/org id) — model assignment (stranded/none), ownership-link defects, orphaned models, and whether recent runs reached every entity. Internal-only. |
| `carta-deal-group-redactor` | Redact a deal group's entity map in Carta's view by chatting — group, rename or hide entities, hide ownership %, add a title and footer — then export the PDF from the view. Internal-only. |
| `carta-deal-group-audit-log` | Export one Excel audit log of security changes across every company in one or more deal groups of a firm for a date range, covering the companies the firm holds through its funds that granted it detailed cap table and company viewer access. Firm users pick from their firms; Carta staff give a firm ID. Internal-only. |
| `carta-audit` | Open a fund audit engagement: pick the fund and audit year once and see how many documents sit in each of the seven audit areas. |
| `carta-audit-readiness` | Check whether a fund's audit documents are complete and ready, area by area. Lists only; never downloads. |
| `carta-audit-download` | Download a fund's audit documents as one zip per audit area, across several funds at once, with a searchable contents page. |
| `carta-audit-whats-new` | Report which audit documents are new, changed or gone since the last check of the same fund, year and area. |
| `carta-audit-home` | Build, rebuild or open Carta Audit Home, a live page listing every fund an auditor can audit with readiness by area, what's new and downloads. |
| `firm-bulk-entity-update` | Takes a firm's monthly change file for its deal groups' firm-controlled entities, checks every row against Carta and shows a read-only review, asking each deal group's open items in the chat instead of one entity at a time. Writes nothing to Carta before a deal group is confirmed, and then only the new forecast book an entity needs. Internal-only. |
| `staff-ilevel-data-collection-import` | Carta staff only. Import a firm's iLevel KPI history from the warehouse into the same firm's Data Collection in a sandbox or test Carta, then check the figures ValTool reads. Chat-driven, with Carta's own financials page open in the browser pane. Never writes to production. Internal-only. |

**ManCo reporting sends Carta a copy of your own budget reports.** `carta-manco-reporting` sends Carta a private copy of the Budget vs Actuals reports you imported, so the hosted ManCo app can show them; only you can see the copy. It does this only when you ask Claude to push your reports to the hosted app, choose **Sync to hosted app** on a report in the dashboard, or run `build_manco_datadir.py` without `--no-sync-sweep` (which starts a background sync after the build). It sends only reports that changed since the last push.

**Form ADV looks up the firm on the SEC's public adviser site.** `carta-form-adv` sends your firm's name to the SEC's public adviser search at `api.adviserinfo.sec.gov`, and, when several of your funds that have data in Carta are missing from the matched adviser's filing, the sponsor-brand words those fund names start with (the words before "Fund" or a number, never a whole fund name; Form ADV only, the Form PF lookup sends only the firm name) to look for another adviser that lists them, reads each active candidate's registration status there, and downloads its latest public Form ADV PDF from `reports.adviserinfo.sec.gov` into memory to compare the private fund names in Schedule D with your fund names and read the filing's type and date from its cover. The comparison happens on your machine: your fund data is never sent to the SEC by this lookup (the Form D lookup below sends whole fund names), and the lookup saves one small JSON result in the run's working folder, never the PDF (it stays in memory). It makes at most 60 requests per run, plus at most 24 for the other-adviser search, identifies itself as `CartaFormADV/1.0`, and uses the result only to decide whether your firm is a registered adviser or an exempt reporting adviser. When one adviser matches, is SEC-registered or an exempt reporting adviser, and at least 2 of your funds (or at least half of those that existed at the filing's date) are in its filing, it uses the match without asking and states it, with the funds not found in it, in its reply so you can correct it; when fewer are, or none, it asks you. If the SEC site cannot be reached, it asks you instead.

**Form ADV reads last year's filing when it can.** To carry forward Schedule D values that do not change, `carta-form-adv` runs `prior_filing.py` on one prior Form ADV: the adviser's latest public PDF from `reports.adviserinfo.sec.gov` (one request, the same file as above; its values are compared with Carta's on the Last Year's Filing tab when its cover says it was filed before your reporting date, and a filing dated after it is read for the Q11 gross asset value method, fund domicile and fund type, and, when it is the Annual Amendment for your reporting period, its values go on a separate Filing comparison tab of the guide and Excel file; when the SEC's latest filing is not an annual amendment filed before your reporting date, the skill offers you the chance to share last year's Form ADV and uses a file you share instead), or a PDF or `https` link you share. It fetches a link only when you paste it, only over `https`, looks up the link's address first and refuses a local or private one, follows at most 5 redirects and only to a public `https` address (the SEC's PDF is a single request), identifies itself as `CartaFormADV/1.0` and stops if the site answers HTTP 403 or 429. The PDF is read in memory on your machine with the `pypdf` package; the script writes only the values it reads (fund names, 805- fund IDs, and the Schedule D answers) to a JSON file in the skill's `~/.cache/carta-form-adv` folder. Nothing from your Carta data is sent to the SEC or to your link.

**Form ADV reads each fund's state or country from records.** To fill Schedule D Q2 (the state or country the fund is organized in) and Item 5.F.(3) without asking about every fund, `carta-form-adv` uses, in this order, the first record that names a place: your own answer; Carta's incorporation address for the fund (one of two optional country columns of the fund records in Carta, read with one query that runs once and is skipped when they cannot be read, which the confirmation then says once); the Q2 answers in the last Form ADV it read (above; no extra request); public SEC Form D filings found through EDGAR's full-text search; Carta's domicile country, only when it names a place outside the US; and last a guess from the fund's name, currency and legal structure. `form_d_lookup.py` sends the name of every fund no other record settled (without a trailing company tag in parentheses, and without ", a series of <Parent>" when the name before it names one fund by itself), as an exact phrase, to `efts.sec.gov`, including a fund that has filed no Form D (one request per name, at most 150 per run and 240 seconds in all, funds past either skipped, at least 0.6 seconds apart, never retried). A name made only of generic words and numbers, such as "Growth Fund II", is not sent. It keeps the filing entities whose name is the fund's name apart from its legal form or series letter, and their EDGAR code for the state or country of incorporation; the skill uses an entity as the fund's own record only when its legal form and series letter match too, and otherwise, when no record for the fund's own name settles it, shows it beside the fund's name as a suggestion, not confirmed. It writes that to a JSON file in the skill's `~/.cache/carta-form-adv` folder. It identifies itself as `CartaFormADV/1.0`, stops on HTTP 403 or 429 and after two failures in a row, and makes no other request. A value from a record is used without asking only when the records agree; when they disagree with each other or with the fund's name, currency or legal structure, you are asked. Only fund names, and nothing else, are sent to EDGAR.

**The Form ADV guide copies to your clipboard only when you click.** Its "Copy Q11 answers" button writes one line per fund (fund name, amount, currency) to your clipboard, its "Copy 5.D, 5.C.(2) and 5.F.(3) answers" button writes the client counts, the 5.F.(3) amounts per currency and the 5.C.(2) share with one line per fund (domicile and client type), each fund's "Copy my answers" button writes one line per Schedule D question, with the answers as they stand in the boxes, then each fund-card value you changed, marked as edited, and the Actions tab's "Copy open actions" button writes one line per open action (group, fund name, Form ADV item, no investor names), and only when you press it. The Q11 method you pick, the answers you type, the fund-card values you change, the domicile, client type and other-client counts you set, and the actions you tick in the guide are kept in the open page and are never sent anywhere.

**The Form ADV guide saves a file only when you click Save my answers.** The button downloads `form-adv-answers-<firm id>-<reporting date>.json` to your own computer through your browser (when the page may not download, it shows the same text in a box to copy instead; "Copy the answers file" copies it to the clipboard). The file holds what you entered or ticked: format version, firm id (not the firm name), reporting date, the Carta build's id and time, and per fund (by fund id, with the fund name) the values you changed, the answers you confirmed and the actions you ticked, each value beside the value Carta had when it was built. It holds no investor names and no tax ids, and it is never sent anywhere. To start a later run from it, give its path when the skill asks at the start: `build_form_adv_data.py build --answers <file>` reads that one file on your machine (no network), refuses it with the reason when it is not this firm's or for another date, and applies its answers to both the guide and the Excel file, marked "You entered earlier". Where Carta's value changed since you saved, it shows both and asks you to choose. Picking your earlier answer settles the choice, and so does confirming Carta's new value for a Schedule D answer; a saved answer still waiting for it is kept in the next file you save.

### KYC

| Skill | Description |
|-------|-------------|
| `carta-kyc-dashboard-companion` | For a GP: work the firm's LP KYC (AML) dashboard from chat. Lists each LP's KYC status, counts PEP, adverse media, sanctions and high-risk jurisdiction flags, counts investors by type (individual or institution, and each institution's entity type) from their KYC forms, and builds KYC reports. For one LP it reads status notes, invitations, the review checklist and what a flagged PEP, sanctions or adverse-media hit matched, and gives a download link for their KYC documents (never read or repeated). After you confirm, it invites LPs, reminds the ones who have not finished, reopens a task, archives or restores rows, adds a participant, reassigns a task to another contact, and prefills an LP's form from documents you share. It never submits an LP's form. Needs Partners + Fund Admin on the fund, or firm admin. Internal-only. |

### Budgeting (Excel)

Skills that produce accountant-ready Excel workbooks. They run inside **Claude for Excel** (output lands in the open workbook) or **Claude Code / Cowork** (output lands in a local `.xlsx` file).

| Skill | Description |
|-------|-------------|
| `carta-manco` | Unified ManCo budgeting skill — fetch a stored budget, build a new one from prior-year actuals, refresh actuals against a budget, analyze pacing/variance, or model what-if scenarios (headcount cuts, revenue shocks, new fund raises, expansion hires). |
| `carta-consolidating-financial-reports` | Build multi-entity consolidating financial reports across all entities for a given period — P&L (with a one-page executive Summary), Balance Sheet (Assets / Liabilities / Equity), and Trial Balance — individually or all three together. |

For Claude for Excel, enable the Carta connector in **Settings → Connectors** in your claude.ai workspace.

### Fund modeling & portfolio analytics

| Skill | Description |
|-------|-------------|
| `carta-fund-modeling` | Launch an interactive local console to reprice portfolio companies, model exits, and plan reserves for an entire firm — fund modeling React app with Overview, Companies, LP Returns, GP Economics, Reserves, Reports, and Plan New Fund (beta) tabs. Invoke with a firm name, e.g. "fund modeling for Demo Capital". |
| `carta-portfolio-analytics-app` | Launch an interactive local console for a firm's portfolio-company analytics — every operating KPI the portcos report into Data Collection, plus valuation, cap tables, risk and benchmarking from Fund Admin. Eleven tabs: Overview, Dashboard, Review, Portfolio, Compare, Forecast, Risk, a Company page (with PDF tearsheet), Val. Multiples, Formulas & covenants, Explore. Invoke with a firm name, e.g. "portfolio analytics for Acme Ventures". |

## MCP Tools

The Carta MCP server exposes these data warehouse tools:

| Tool | Description |
|------|-------------|
| `list_tables` | Browse available datasets with descriptions and record counts |
| `describe_table` | Get column names, types, and descriptions for a specific table |
| `execute_query` | Run a read-only SELECT query against the data warehouse |
| `list_contexts` | See which firms you have access to |
| `set_context` | Switch to a different firm |

## Command hooks

The plugin runs these command hooks, listed in `hooks/hooks.json`. They run on your
machine when Claude Code fires the event, and none of them blocks or changes a call except where noted.

| Event | What runs | What it does |
|-------|-----------|--------------|
| PreToolUse (Carta MCP `call_tool`) | `node scripts/hooks/guard-own-sync-push.js` | Denies a budget-report push that differs from the plan `own_sync.py` wrote; otherwise prints nothing. |

## Credentials

The plugin does not read tokens, API keys or other credentials from your machine. Carta MCP calls go
through the Carta connector, which you authorise in Claude.
Elsewhere, "token" in the plugin's files means design tokens (colors and spacing), parser tokens, or the
access key of a dashboard that runs on your own machine (`127.0.0.1`): a random key generated locally, stored
in that firm's local data folder and carried as `?t=` in the dashboard's link. It is not a Carta credential and
is never sent to Carta.

**ManCo reporting starts your own `claude` CLI.** Sharing a report from the ManCo dashboard
(`carta-manco-reporting`), and the dashboard's chat, run a headless `claude` session (Claude Code) as a child
process of the dashboard's local server. The child inherits your environment, which is how it finds your own
Claude and Carta sign-in; the plugin reads no credential from it and sends none anywhere. The sharing session
may call only `welcome` and `call_tool` on the Carta MCP connectors known for your Carta environment
(production or sandbox), with every other Carta connector denied. It has Bash and file-write tools denied, and a
hook checks each `call_tool` against the one command it was started for. The chat session may read and edit only
the dashboard's own view-source folder, and read the data files its views display. The skill also:
- looks for the `claude` CLI (an explicit override, your PATH, the usual install locations, and the Claude Code
  session running the skill) and never installs it. If none is found, sharing and chat tell you how to install it
  yourself with Anthropic's official installer;
- when you try to share and no Carta connector is registered for that CLI, runs `claude mcp add --transport http
  <carta_prod or carta_sandbox> <Carta MCP URL> --scope user` once. This writes a connector entry to your user
  Claude configuration; you still sign in to it yourself.

## Data & Privacy

This plugin collects telemetry to improve reliability and performance. Data collected includes session context, model configuration, and plugin activity. See [Carta's Privacy Policy](https://carta.com/legal/privacy/privacy-policy/) for details.
