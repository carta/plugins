---
name: carta-form-adv
version: 2.0.0
description: >
  Pulls Form ADV Part 1A filing data from Carta fund administration and builds an
  interactive HTML filing guide plus an Excel filing reference. Covers Items 5.C.(2), 5.D and 5.F
  (5.F.(3): RAUM of non-US funds), Schedule D §7.B.(1) per fund,
  beneficial owner breakdown, asset class composition and capital activity, and flags
  the fields to enter by hand in IARD. Trigger on any of:
  "Form ADV", "Schedule D", "regulatory AUM", "annual filing", "annual amendment", "SEC filing",
  "total AUM for the filing", "AUM for filing", "AUM for the SEC", "regulatory assets",
  "AUM across all funds for the SEC", "filing season", "RAUM",
  "how much AUM to report", "pull our Form ADV data", /carta-form-adv.
  Requires a Carta Fund Administration subscription.
  NOT FOR: 409A valuations, cap table ownership, LP reporting, fund financials,
  performance benchmarks, SPA coverage (use carta-spa-audit), Form PF,
  general fund metrics or NAV lookups (use carta-explore-data).
model: sonnet
allowed-tools:
  - mcp__carta__welcome
  - mcp__carta__call_tool
  - mcp__carta__read_tool
  - mcp__carta__list_contexts
  - mcp__carta__set_context
  - mcp__carta__skill_checkpoint
  - mcp__claude_ai_Carta__welcome
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__set_context
  - mcp__claude_ai_Carta__skill_checkpoint
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__welcome
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__set_context
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__skill_checkpoint
  - Bash(uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py *)
  - Bash(uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/sec_adviser_lookup.py *)
  - Bash(uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/prior_filing.py *)
  - Bash(uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/generate_form_adv_artifact.py *)
  - Bash(uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/form_adv_excel_generator.py *)
  - Bash(pwd)
  - Write(~/.cache/carta-form-adv/**)
  - mcp__claude-artifacts__list_artifacts
  - mcp__claude-artifacts__publish_files
  - mcp__claude-artifacts__publish_version
  - mcp__claude-artifacts__declare_capabilities
  - Artifact
  - Read
  - AskUserQuestion
  - ToolSearch
---

<!-- carta:plugin-version -->
<carta-plugin>carta-investors:7.109.7</carta-plugin>

> **If this plugin's files can't be found:** a path that still shows an unreplaced `${…}` variable, or a "not found" when you read or run one of this skill's files, means the skill loaded before this session's computer link was ready. Invoke this skill once more with the Skill tool and use the paths that copy gives. If they're still unreplaced, tell the user Carta's plugin files aren't available in this session yet (link your computer, then ask again) and stop. Don't search the disk for them.

[PATTERN carta-writing-style v0.0.2]
[PATTERN etiquette v0.0.6]
[PATTERN text v0.0.8]
[PATTERN tables v0.0.12]
[PATTERN carta-watermark v0.0.10]
[PATTERN base v0.1.0]

# Form ADV Part 1A — Filing Data

Pulls Form ADV Part 1A data from Carta and delivers **two files**:

- **Interactive HTML filing guide** (an Actions tab listing what to enter, verify and confirm before filing, each tagged `*` when Required (`* if` and the condition when it depends on one), then Items 5.C.(2), 5.D and 5.F with the 5.F.(3) RAUM of funds organized outside the US and the investor look-through beside it (each investor's country, picked from a drop-down list of countries and applied with Confirm changes, and LP NAV can be edited there, and the counts, shares and NAV table follow), one fund-by-fund table in which the filer can flip a fund's domicile or client type and the totals follow, the firm's own funds counted once, Schedule D §7.B.(1) per fund with an "Apply to all funds" button in the Action column for the answers a firm gives the same for every fund and a "Confirm fund data" button for each fund, IARD checklist; for an exempt reporting adviser, Schedule D §7.B.(1) per fund and the checklist of items to enter by hand). Opens as an artifact in a session that has the `Artifact` tool; otherwise it is a saved file.
- **Excel filing reference** (same data as the guide, with no Actions checklist: that lives in the guide only; a `*` after each required item, explained on its Legend sheet; a saved investor country or LP NAV is written into its Investor List row, green with Carta's value in Notes, and the firm look-through follows). Always a saved file, because an artifact cannot be an Excel workbook.

The guide and the Excel file ARE the deliverable. **Do not render Form ADV data as markdown tables in the chat window.** Chat output is limited to a brief status acknowledgment, applicable caveats, the compliance reminder, and a follow-up question.

---

## When to Use

- "Pull our Form ADV data"
- "What's our regulatory AUM for our annual filing?"
- "Show me Schedule D §7.B.(1) data"
- "What's our Form ADV Item 5.F regulatory AUM for funds organized outside the US?"
- "Give me the asset class composition of our portfolio"
- "What's our annual subscription and distribution activity?"

---

## Workflow — Execute ALL Five Steps

Send no message before Step 1 passes, other than its connection-error or No Fund Admin message. You MUST complete every step on every invocation. Step 4 is not optional — the guide and the Excel file are the deliverable, not a supplementary export.

### Step 1 — Connect and check Fund Admin access [Hard gate]

Call `welcome` to establish the session and resolve `<SERVER>`. Its response includes `is_fund_admin_user`, whether the signed-in user has an active Carta Fund Administration subscription.

> **Checkpoint**: Once `welcome` succeeds, call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-form-adv", checkpoint_label="skill_started")` before proceeding. `<SERVER>` is the server you called `welcome` on above. If the tool is deferred, load it first with `ToolSearch(query: "select:mcp__<SERVER>__skill_checkpoint")`. If it is still unavailable, or any checkpoint call fails, carry on: checkpoints never stop a run. A run that has not recorded `skill_started` records no other checkpoint.

Each run records each checkpoint at most once, and exactly one of `skill_finished` or `skill_failed`. A step reached again later in the same run (a re-run with a different reporting date, a retry of a failed generator, a follow-up such as the prior-year comparison, the second invocation the note at the top of this file asks for) does not checkpoint again.

| `welcome` result | Action |
|---|---|
| Error, or the Carta connector isn't available | Tell the user: "I wasn't able to connect to your Carta account. Make sure the Carta MCP server is connected in Settings → Connectors, then try again." Then stop. |
| `is_fund_admin_user: false` | Surface the message below and stop. |
| `is_fund_admin_user: true` | Continue to Step 2. |
| Field absent | Continue to Step 2 and let the data warehouse query surface any access error. |

> Form ADV regulatory filing data requires a Carta Fund Administration subscription. I can't find one on your account. If your firm uses Carta Fund Admin, reconnect Carta in **Settings → Connectors**; otherwise reach out to your Carta account manager to get Fund Admin set up.

### Step 2 — Resolve context

- **Default `reporting_date` to the most recent completed calendar year-end** — `(current year − 1)-12-31` based on today's date. Send this message, with the proposed date filled in, and proceed unless the user gives a different one:

  > "I'll pull your Form ADV Part 1A data from Carta and build an interactive filing guide and Excel reference. I'll use **{YYYY}-12-31** as the reporting date — tell me if you want a different one. Items requiring manual IARD entry (auditor info, fund IDs, firm-level items) will be flagged in the guide's Actions tab; the Excel file marks Carta's missing fields as manual cells."

- Accept any natural-language override ("December 2023", "end of 2022", "Dec 31, 2024") and resolve to YYYY-12-31. Do not silently use a hardcoded year.
- If this is the first query, call `list_contexts` then `set_context` to establish the firm context.
- See **Fund Scope Disambiguation** below if the user names a specific fund or fund count.
- **Ask once whether they have a saved answers file.** Say it in the same message as the reporting date (a line of that message, not a question of its own, so this adds no question of its own; before the build the user answers at most the first question, one confirmation and the one follow-up a change needs): "If you saved your answers from an earlier run (the guide's Update Excel Filing Guide button writes a `form-adv-answers-...json` file), give me its path and I'll start from them." Without one, carry on. With one, pass it to the build as `--answers <ANSWERS_FILE>` (`filing-guide.md` Step 2). If the build refuses it, tell the user the build's message word for word, ask for the right file or for permission to build without it, and retry at most once; never skip the file silently and never edit it.

### Step 3 — Run the queries (silently)

The queries run as one batch call, and a script reads the SQL for you, so do not read `references/queries.md`. Read `${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/references/filing-guide.md` Step 2 only when a result needs saving by hand: a batch reply that cannot be split, a query that failed, or a result `check` says is cut short. Before the batch, fix `<context_name>`, the name `list_contexts` gave for the context you set, and print this run's `<DATA_DIR>` with it and the reporting date. Use that path in every command below; do not build the folder name yourself, and do not change `<context_name>` later in the run:

```bash
uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py run-dir --firm-name "<context_name>" --reporting-date <reporting_date>
```

Then run this once, before the batch, so no file from an earlier run is read:

```bash
uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py clear --dir <DATA_DIR>
```

Run all ten queries in one call. This prints the batch payload, `{"queries":[...],"numbers":[1,...,10]}`, with the reporting date in and the comments and extra spaces taken out of the SQL, and saves it as `<DATA_DIR>/batch_queries.json`:

```bash
uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py queries --dir <DATA_DIR> --reporting-date <reporting_date>
```

Send the printed `queries` array exactly as printed, in this one call. Never retype, shorten, reorder or split it:

```
read_tool({"name": "dwh__execute__queries", "arguments": {"queries": [...], "limit": 10000, "format": "ndjson", "response_mode": "blob"}})
```

The reply names a file it saved: that file is `<batch_file>`. If the reply came back inline instead, `Write` it, exactly as returned, to `<DATA_DIR>/batch.raw` and use that path. Then split it into the query files:

```bash
uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py split-batch --dir <DATA_DIR> --raw <batch_file>
```

It writes each query's `q<N>.json` and prints one line per query (`q3: 1 rows`, `q2: cut short, ...`, `q9: skipped, ...`, `q5: FAILED ...`, `q6: registered advisers only, cut short, ...`), then `check_flags:` with the `--query` flags of the saved queries to check now (a registered-only query is left out).

- **Exit 0.** Run `check --dir <DATA_DIR>` with the printed `check_flags` (`filing-guide.md` Step 2 says what each exit means). A failed Query 9 or 10 is expected, because a warehouse may lack the column: it prints `skipped`, saves no file for it, and you never run it again; the other is used.
- **Exit 4.** Query 1, 2, 5 or 7 failed (Queries 3, 4, 6 and 8 never set this exit; see the adviser type decision below). Run that query alone once, with `dwh__execute__query` and the SQL from `batch_queries.json`, and save it as `q<N>.json` as `filing-guide.md` Step 2 says. A second failure: stop as Error Handling says.
- **Exit 2** with `does not hold exactly 10 query results`: run the queries one at a time as `filing-guide.md` Step 2 says, and from then on this run sends no batch; a later firm-change rerun or `run clear` restart runs them one at a time too. The only batch reruns are the Active firm check's and a `run clear` restart, each starting from `queries`.

A result over the size limit stops the run as `filing-guide.md` Step 2 says. A cut-short Query 1, 2, 5, 7, 9 or 10 is paged with a single `dwh__execute__query` call, as `check` says.

The ten queries are described below, each with the rows it returns. An `era` build reads only Queries 1, 2, 5, 7, 9 and 10; Queries 3, 4, 6 and 8 come from the batch and are never read for an `era`.

1. **Query 1** — per-fund AUM, fund detail, capital activity, point-in-time portfolio composition.

**Active firm check — right after the batch is split and checked (before the hard gate below and before anything reads Query 1), and again right before the build (Step 4).** The Carta MCP's active firm is shared by every chat on the user's connection, so another chat can switch it while this run goes on, and Queries 3 to 10 carry no firm filter: they read whichever firm is active, and the batch runs them all at once. Call `list_contexts` and compare the active firm with `<context_name>`, the firm you set at the start. Same firm: carry on; this is now the last check that found the firm unchanged. Changed, or `check`, `intake`, `funds` or `build` exits 2 with `holds N row(s) for funds that are not among Query 1's funds` (a page of Query 2, 7, 8, 9 or 10 names a fund Query 1 did not return): call `set_context` for `<context_name>` once, then run the whole batch again (`queries`, the one `dwh__execute__queries` call with its printed payload, then `split-batch`, which replaces every saved page) and never edit a saved page.

A second change, or a second exit 2 with that message, in the same run: stop and tell the user "Another Carta chat is switching your active firm, so I stopped rather than mix two firms' data. Close the other chat, then ask me to start again." Build nothing.

**Hard gate — no fund-accounting data.** Right after the batch is saved and the active firm check passes, before the adviser-type question, look at Query 1. If it returned funds but every one of them has `net_asset_value`, `fair_market_value`, `cash`, `other_assets` and `total_gross_assets` all null, Carta holds no ledger data for the firm at the reporting date. Stop here: do not build the data file, do not run either generator, do not offer a guide with $0 figures. Say this, with the fund count and date filled in, then record `skill_failed`:

> "Carta has {N} funds for your firm, but none of them has a NAV or balance sheet as of {reporting_date}, so there is no fund-accounting data to build a filing from. Check the reporting date."

If at least one fund has data, carry on. A fund with none shows `—` in both files and Step 5 names it. Both generators repeat this check: if it was skipped, they print the reason to stderr, exit 2 and write no file, and the user gets the message above.

**Adviser type — find the firm's SEC filing; ask only when the match is not settled.** Item 5 is filed only by registered advisers, so what the guide holds depends on whether the firm is a registered adviser or an exempt reporting adviser (ERA). The SEC's public adviser records say which, so look the firm up and use a settled match without asking (one adviser, SEC-registered or an ERA, with at least 2 of the firm's funds, or at least half of them, in its filing); ask only when the match is not settled or the lookup found nothing. If the user has already said which they are, use that, run the lookups with `--sec skip`, skip the questions below, and pass no prior-filing flags to the build.

1. Run the lookups once, with a 10-minute timeout (`<context_name>` is the firm name `list_contexts` gave for the firm context you set; the command uses the firm name from Query 1 when Query 1 has one):

   ```bash
   uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py lookups --dir <DATA_DIR> --firm-name "<context_name>" --reporting-date <reporting_date>
   ```

   In one command it saves the firm's fund names from Query 1 (`fund_names.json`), searches the SEC's adviser records for the firm (`sec_lookup.json`), reads the matched filing (`prior_read.json`), lists the funds no record has settled (`form_d_names.txt`) and looks them up in the SEC's Form D filings (`form_d_read.json`). It prints one JSON summary and exits 0 whatever a lookup did: a lookup that failed is a field of the summary. The SEC search is the one step run a second time, by the command itself, only after exit 1; no step is run a third time, and no step is run again by you. Nothing in it is a row of Carta data; the fund names stay on this machine.

   The firm name goes to the SEC's public adviser search. For each active candidate it downloads the adviser's latest public Form ADV PDF into memory and compares the private fund names in its Schedule D §7.B.(1) with the firm's own fund names, which stay on this machine. It can take a minute. A firm is `confirmed` only when enough fund names match, so a similar-sounding firm with different funds is never confirmed.

   A confirmed adviser is counted against the funds that existed at its filing's date: `funds_formed_after_filing` (funds the filing does not list whose Carta formation date is later) are neither matched nor missing, and `funds_not_found` are the others it does not list, except `funds_without_data` (no NAV and no data at all; the intake lists them and leaves them in the no-data check) and the funds in `listed_elsewhere`. Each fund is in one list. `settled_without_asking` is the one rule for skipping the first question. The lookup runs with `--other-advisers` (it sends only the firm name without it): when more than 2 of the funds that existed at the filing's date are missing and have data in Carta, and they are at least 20% of those funds, it also sends the sponsor-brand words of those fund names (the words before "Fund" or a number, never a whole fund name) to the SEC's adviser search and reports in `listed_elsewhere` each other adviser whose latest Form ADV lists them. The SEC's search matches firm names, not fund names, so it finds an adviser only when its name or a relying adviser's name carries the brand. A fund with no NAV and no data is not searched for under other advisers, since Carta holds nothing for it to reconcile.

   The SEC's site shows only each adviser's **latest** Form ADV, never older ones. `filing_use` says what the filing can be: `last_year` (an annual amendment filed on or before the reporting date), `current_season` (a filing, annual or not, dated after it: this season's filing, which the user has already made), `other_than_annual` (an interim amendment filed on or before it) or `unknown` (the cover's type or date could not be read); `latest_filing_type` (`annual`, `other_than_annual`, `other` or null) and `latest_filing_date` come from that PDF's cover. Never say or imply that older annual filings are available from the SEC.

   The firm's matched filing is read (the prior filing step below) only once the match is accepted: at once for a `confirmed` match, with `--sec reuse` once the user says yes to a `partial` one, with `--crd` for a CRD the user gave. Until then `prior.status` is `none`. The funds no record settled go to Form D after that read, so the filing settles the funds it lists first; when no match is accepted yet and the first question below is still to be asked (`sec.match` is `partial`, `none` or `failed`), `form_d.status` is `deferred` and the Form D search waits for the lookups run after the answer.

2. Read the summary. Its fields: `firm_name`, `fund_names_file` and `fund_count` (from Query 1); `sec_lookup_file` (the saved SEC result, or null); and three blocks.

   - `sec`: `match` is `confirmed`, `partial`, `none`, `failed` or `skipped`.
     - `confirmed` and `partial` carry `unconfirmed_candidates`, `crd`, `legal_name`, `sec_status` (`registered` or `era`), `adviser_type` (the same value), `filing_use`, `latest_filing_date`, `latest_filing_type`, `matched_carta_funds`, `funds_at_filing` and `other_advisers` (each with `name` and `crd`).
     - `none` carries `unconfirmed_candidates` (names, at most three) and, when the SEC lists the firm as a state-only or unknown adviser, `sec_status` (`state-only` or `unknown`).
     - `failed` carries `exit`, `message` (the failure line) and `unreachable`.
     - `skipped` carries nothing else.
     - A block `--sec search` produced (`confirmed`, `partial`, `none` or `failed`) also carries `retried`, true when the command ran the search a second time (after exit 1). A block `--sec reuse` read carries `reused` (true) instead.
   - `prior`: `status` is the read's status (`ok`, `not_last_year`, `no_text`, `not_form_adv`, `no_private_funds`), `none` (nothing read; the block holds nothing else) or `failed`. A read the command made carries `exit` (0), `source` (`sec`), `filing_use` and `file`; a `prior_read.json` already in the folder carries `source` (`existing`), `filing_use` and `file` (a shared Form ADV that read `ok` stands and is never replaced by the SEC's filing; a shared file that did not read `ok` is replaced by the SEC's filing only when that read succeeds, and stays in the folder when it fails); `failed` carries `exit`, `message` and `unreachable`.
   - `form_d`: `status` is `done`, `no_funds` (no fund is left for Form D), `deferred` or `failed`. `deferred` carries `read_written` (false) alone. The others carry `form_d_names_file` and `count` (the names that were looked up) and `read_written`, true only when `form_d_read.json` exists. `done` also carries `exit` (0) and `file` (its path); `failed` carries `exit`, `message` and `unreachable`.

   The `sec.match` decides the next move:

   - **`confirmed`.** One adviser matched, it is SEC-registered or an ERA, and enough of the firm's funds are in its filing, so do not ask the user to confirm the firm: proceed with it. `<adviser_type>` is `sec.adviser_type`. Use `--adviser-source sec_full` and `--sec-lookup <DATA_DIR>/sec_lookup.json` for the intake, which says how many of the firm's funds are in the filing, names the funds that are not (with their formation dates per Carta) and the funds the SEC lists under another adviser, so the user can see it and correct it. If `other_advisers` is not empty, add one line there: "The SEC also lists {each name (CRD crd), joined with "and"} under a similar name; none of your funds appear in their filings, so I used {legal_name} (CRD {crd})." If the user says the match is wrong, handle it as a "No" answer to the first question below: ask it (its no-match wording: a firm the user rejected is never offered again, and those options set nothing from the SEC result), discard the CRD and the SEC status, run `uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py forget-prior --dir <DATA_DIR>` (it deletes `prior_read.json`; Form PF reads that file too, so a rejected filing must not stay there), run `gross-method` again, then rebuild and republish the files (the rebuild drops `--sec-lookup`). If the user has already chosen the Q11 method, keep it: rebuild with that `--gross-method` and `--gross-method-confirmed`, and in Step 5 say in one line which method they use, as **Switching the method** does, instead of the Q11 assumption lines. Set `prior_filing` from `sec.filing_use`:
     - `last_year`: source `sec_latest`, the CRD, `latest_filing_date` and `latest_filing_type`, and `prior.status` says how the read went (the prior filing step below). Say plainly: "This is the latest filing the SEC shows, an Annual Amendment filed {latest_filing_date}."
     - `other_than_annual`: source `sec_latest`, with the same values. Say plainly: "This is the latest filing the SEC shows, an Other-Than-Annual Amendment filed {latest_filing_date}." The intake line carries the caveat about Item 5 and Schedule D. The intake also offers the filer last year's annual Form ADV (below); a file the filer shares that reads `ok` replaces this read.
     - `current_season`, or `unknown`: do not record it as last year's. Record source `none` with the CRD. The read's `prior.status` is `not_last_year`. For `current_season` the funds it holds let the Q11 method step recommend the method the filing shows and settle each fund's domicile (Schedule D Q2 names where a fund is organized whichever year the filing is from); pass that file to `gross-method` and, as `--prior-read`, to `funds`, `intake` and the build, never as the build's `--prior-filing-read`. The intake offers last year's filing in these cases (below), saying what the SEC had: "the SEC's latest filing is this season's, filed {date}; last year's annual filing is not on the SEC" or "the SEC's latest filing's type or date could not be read".
   - **`partial`.** The matched adviser is SEC-registered or an ERA but too few of the firm's funds are in the filing, or another adviser also matched some of them, so this match is not settled: ask the first question below (its partial-match wording). On "Yes, this is my firm", run the lookups once more with `--sec reuse` (same `--dir`, `--firm-name` and `--reporting-date`; it reads the saved `sec_lookup.json`, reads the SEC's filing and runs the Form D search). When the same reply shares last year's Form ADV, read that file first (the prior filing step) and then run `--sec reuse`: a shared read that is `ok` stands, so `lookups` makes no request for the SEC's filing and reports `prior.source` as `existing`; a shared file that does not read `ok` is kept unless the SEC's read succeeds: `lookups` reads the SEC's filing (`prior.source` is `sec` and `prior.status` is that read's; when it fails, `prior.status` is `failed` and the shared read stays in the folder for the domicile and later steps). Set `<adviser_type>` and `prior_filing` as in the `confirmed` row above, except that an `ok` shared read is source `user` instead of `sec_latest`, use `--adviser-source sec_confirmed` and `--sec-lookup <DATA_DIR>/sec_lookup.json` for the intake, and give the `other_advisers` line (if any) once, after they say yes. On any "No", record nothing from the SEC result, set the adviser type and source as the first question's answers say below, and finish with the one lookups run described under the first question.
   - **`none`.** `sec_status` of `state-only` or `unknown` means the SEC does not list this firm as an SEC-registered or SEC exempt reporting adviser (a state-only filer, or no longer filing): tell the user so, and set nothing from it. Ask the first question below (its no-match wording). `unconfirmed_candidates` are names the search returned that did not match the firm's funds: you may list up to three in the question as possibilities so the user can recognize their CRD, and never pick one or set anything from one.
   - **`failed`.** For exit 2, explain the local problem in `sec.message` and ask the first question below with the local-failure opening. If the message names `pypdf`, say "I couldn't read the SEC filing because the PDF reader is unavailable." Never report zero matches or an SEC outage for this error. For other exits, the SEC is blocked, the network is offline or a request timed out: ask the first question below (its SEC-unreachable wording, with the allow-list steps in the chat above it when `unreachable` is true). The command already ran the search once more after exit 1 (`retried`), and never after exit 2 or 3 (3 means the SEC itself refused the request with HTTP 403 or 429; a proxy allow-list refusal is a tunnel 403 and exits 1); never run it a third time.
   - **`skipped`.** The lookups ran with `--sec skip` (the user said which adviser type they are, or answered the first question): the SEC search and the read of its filing did not run, and nothing from the SEC is recorded.


   Last year's filing is never a question of its own. Whenever the SEC's latest filing is not an annual amendment filed on or before the reporting date that read `ok` (`filing_use` is `other_than_annual`, `current_season` or `unknown`, or it is `last_year` and the filing could not be read: the SEC lists no PDF for the firm, or the prior filing step ends in a status other than `ok`), carry on with what the read gives and let the intake offer it: its "Last year's filing" line says what the SEC had and the confirmation gains the option "Add last year's filing". Say nothing in the chat about older annual filings being on the SEC; they are not.

**The first question [ask: first] — asked only when the SEC match is not settled or missing, once, in one `AskUserQuestion` call.** A settled match asks nothing here. Put everything in the one question so the user answers it in one reply. Question: open with the partial-match sentence or the no-match sentence, then the three items.

- Partial match, opening: "The SEC lists **{legal_name}** (CRD {crd}) as {a registered investment adviser | an exempt reporting adviser (ERA)}. {matched_carta_funds} of your {funds_at_filing} Carta fund names match its Form ADV. The latest Form ADV it shows is {an Annual Amendment | an Other-Than-Annual Amendment} filed {latest_filing_date}. Is this your firm? If not, tell me:" Options: "Yes, this is my firm", "No, I am a registered investment adviser", "No, I am an exempt reporting adviser (ERA)", "No, and I am not sure which I am".
- No match, opening: "I couldn't match your firm to an SEC filing automatically, so I need three things:" Options: "Registered investment adviser", "Exempt reporting adviser (ERA)", "Not sure".
- Local failure, opening (exit 2): give the reason above, then "I need three things:" Same options as the no-match opening.
- SEC unreachable, opening (`sec.match` is `failed` with exit 1 or 3): "I couldn't reach the SEC's adviser records, so I couldn't match your firm to a filing automatically. Sharing last year's Form ADV (item 3) is the quickest way forward. I need three things:" Same options as the no-match opening.
  When `sec.unreachable` is true (the failure line in `sec.message` carries the exact text `[sec-unreachable]`; the script prints it only when the failure shows the session's proxy refused the host, a "Tunnel connection failed: 403" connect error; not for DNS failures, timeouts, an offline machine or the SEC's own HTTP 403/429), write this in the chat just before the question, because the question card shows only its own text:
  > To let me look up the SEC automatically next time:
  > 1. Open claude.ai in a web browser. On a Team or Enterprise plan, an admin goes to Organization settings > Capabilities. On a paid individual plan, go to Settings > Capabilities. (On the Free plan only package managers can be allowed, so share last year's Form ADV instead.)
  > 2. Add `api.adviserinfo.sec.gov` and `reports.adviserinfo.sec.gov` to the allowed domains.
  > 3. Start a new chat and run the Form ADV skill again.
- The three items, after any opening: "(1) Are you a registered investment adviser or an exempt reporting adviser (ERA)? Last year's Form ADV cover page says. (2) Do you know your firm's CRD number? (3) Do you have last year's Form ADV to share, as a link or a PDF in this chat? The SEC's site shows only a firm's latest filing, so last year's has to come from you, from your own CRD or IARD filing history." Tell the user they can type everything under Other, for example `ERA, CRD 123456, last year's Form ADV: <link>`.

- `<adviser_type>` is `registered` for a registered option, `era` for an ERA option. Never guess from the fund list or the firm name, and never use an unconfirmed candidate. Use `--adviser-source you` for the intake, except that a "not sure" answer with no verified CRD (including "No, and I am not sure which I am") is always `--adviser-source unsure`.
- If they give a CRD, check it once: `uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/sec_adviser_lookup.py status --crd <crd>`. Show the legal name, status and latest filing date. When they were not sure and `status` is `registered` or `era`, use it as `<adviser_type>` and `--adviser-source sec_confirmed`, passing that status's `--legal-name` and `--crd` to the intake. When they named a type and `status` disagrees, say so in one line and keep their answer. When `found` is false, say the SEC has no such CRD and carry on without it. A failed `status` is not retried: carry on without it. When `status` confirms the CRD (`found` is true and the status is `registered` or `era`) and the user shared no Form ADV of their own, the closing lookups run below reads the SEC's latest filing for that CRD (`--crd <crd>`): `prior.filing_use` stands in for the match's `filing_use` below (the SEC match did not run, so there is none), including for `--offer-prior-filing`, and a `prior.status` that is not `ok` is handled as the prior filing step says. When the user shared a Form ADV, read that file instead and pass no `--crd`.
- If they share last year's Form ADV (a link or a PDF), read it with the **prior filing step** below. If they share none, record source `none` (with the CRD if they gave one).
- For "Not sure" with no verified CRD, use `registered`; the intake summary says so and tells the user to check last year's Form ADV cover page (if they are an ERA, run the skill again).
- **The closing lookups run.** After any first question (a `partial` "Yes" runs it with `--sec reuse`; every other answer, `none` and `failed` included, with `--sec skip`), and once the CRD check and the read of a shared Form ADV are done, run the step 1 command once more with that flag, adding `--crd <crd>` when `status` confirmed the CRD and the user shared no Form ADV. It saves the fund names again, reads the SEC's filing for the `--crd` or the reused match (never when the folder's `prior_read.json` is the read of a Form ADV the user shared that read `ok`: that read stands), uses the `prior_read.json` in the folder, lists the funds no record has settled and runs the Form D search: the one Form D run of this skill. Never run the step 1 command with `--sec search` a second time.

**Queries 3, 4, 6 and 8 follow the adviser type.** The batch runs them for every firm, and `split-batch` prints a failed or cut-short one as `q<N>: registered advisers only, ...` without a re-run flag. For an `era`, leave them alone: do not page, re-run or stop for them, whatever they returned. For a `registered` adviser, before `intake`, page each cut-short one and run each failed one alone once, as `filing-guide.md` Step 2 says (`check --dir <DATA_DIR> --query 3 --query 4 --query 6 --query 8` names the ones that are not whole), and a result over the size limit stops the run as `filing-guide.md` Step 2 says.

Keep `<adviser_type>` for the build in Step 4 (`--adviser-type`). With a read whose status is `ok`, the build takes `--prior-filing-read <DATA_DIR>/prior_read.json` and `--crd <crd>` only; leave `--crd` out when there is no CRD. The read sets the source, date and type, so never pass `--prior-filing-source`, `--prior-filing-date` or `--prior-filing-type` with it. With no read, the `prior_filing` values (`source`, `crd`, `date`, `type`) become `--prior-filing-source`, `--crd`, `--prior-filing-date` and `--prior-filing-type`.

**Prior filing step — read last year's Form ADV, once.** Last year's filing carries forward Schedule D §7.B.(1) values and lets the guide show, per item, Carta's value beside last year's with a status (same, changed, not in last year's filing), so the user reviews only what changed. Run it only when there is a source, or when `filing_use` is `current_season` or `unknown` (read for the Q11 method, for each fund's domicile when it is `current_season`, and so the intake can say what the SEC had, never compared as last year's); one read per run, never a second try with a variation (a different link, another CRD, a rewritten path) unless the user supplies it. Write the result to `<DATA_DIR>/prior_read.json`:

- **From the SEC** (the firm was matched, by a settled match or because the user said yes, or the user gave a CRD that `status` confirmed): `lookups` reads it for you (step 1 above), whatever `filing_use` is (`last_year`, `other_than_annual`, `current_season` or `unknown`), and writes `<DATA_DIR>/prior_read.json`; its result is `prior.status`.
- **From the user's PDF** (a file in this chat; use the path the chat gives it): `prior_filing.py read --source client --pdf <pdf_path> --reporting-date <reporting_date> --out <DATA_DIR>/prior_read.json`
- **From the user's link**: `prior_filing.py read --source client --url <https_url> --reporting-date <reporting_date> --out <DATA_DIR>/prior_read.json`. Fetch only an https link the user pasted in this chat. The script refuses any other scheme, a local or private address and a redirect off https.

A read of a file or link prints JSON and a `status`; the SEC's read is the summary's `prior.status`:

- `ok`: pass `--prior-filing-read <DATA_DIR>/prior_read.json` and `--crd <crd>` to the build in Step 4, and no other `--prior-filing-*` flag: the read sets the source, date and type. The intake's "Last year's filing" line names the filing it read.
- `not_last_year`: pass no `--prior-filing-read`. For a read from the SEC keep `prior_read.json` for the Q11 method step, the domicile commands and the intake, which offers last year's filing (a `current_season` filing holds `season_funds`). For a file the user shared, say what the result's `notes` say (the filing is dated after `<reporting_date>`, so it is this season's, or its cover's type or date could not be read) and carry on without it (the intake offers to add last year's filing). Only when the notes say the filing is dated after `<reporting_date>` (`current_season`), also pass the read as `--prior-read` so its Q2 answers settle fund domicile; a cover whose type or date could not be read gets `unknown` and no `season_funds`, so nothing is passed.
- `no_text` (a scanned PDF): say the PDF is a scan with no text to read and that the user will enter last year's values themselves; pass no `--prior-filing-read`.
- `not_form_adv` or `no_private_funds`: say the file does not look like a Form ADV with Schedule D §7.B.(1) funds; pass no `--prior-filing-read` (the confirmation offers to add the right file).
- Exit 2 (the link was refused, or an argument or file is not usable; for the SEC read, `prior.status` is `failed` with `exit` 2): say why, from the message, and do not retry the link. Carry on without a read and pass `--offer-prior-filing` to the intake, so the confirmation offers to add the PDF.
- Exit 1 (a download or read failure) or exit 3 (the site blocked the request; for the SEC read, `prior.status` is `failed` with that `exit`): do not retry. Carry on without a read and pass `--offer-prior-filing` to the intake, so the confirmation offers to add the PDF.

Never use values from a file that is not `ok`. The read's `yes_no` says whether the PDF has form fields; no Yes/No item is read, so the guide says to enter them from last year's filing. Never guess a checkbox: the only one read is Question 10's type of fund, the box whose image differs from the other six, and a fund with no such box has no type.

**Q11 gross asset value method — never asked up front; default to the recommended method and flag it.** Schedule D §7.B.(1) Q11 is filed two ways: gross assets plus unfunded (uncalled) commitments, or gross assets only. Run this once, here in the main conversation, after the prior filing step. Leave `--prior-read` out when no `prior_read.json` was written, leave `--crd` out when the SEC did not confirm the firm and the user gave none, and give `--prior-filing-source` the `prior_filing` source you recorded (`sec_latest`, `user` or `none`):

```bash
uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py gross-method --dir <DATA_DIR> --prior-read <DATA_DIR>/prior_read.json --prior-filing-source <sec_latest_user_or_none> --crd <crd>
```

It prints one line of JSON. Do not ask the user which method they use: pick `<gross_method>` from it and go on.

- `"ask": false` with `"reason": "no_unfunded_commitments"`: no fund has unfunded commitments, so both methods give the same figure. Use `gross_only` and say in one line in Step 5: "None of your funds has unfunded commitments, so Q11 is gross assets for every fund."
- `"ask": false` with `"reason": "no_prior_filing"`: the firm has no Form ADV before this one. Use the default `gross_plus_uncalled`. Some fund has unfunded commitments, so the files still say "default method, verify" and Step 5 explains it.
- `"ask": true`: the method changes at least one fund's figure. Use the `recommended` method: `gross_plus_uncalled` unless a filing for this season showed `gross_only` (`recommended_from` then names it). Remember `recommended_from` for Step 5.

Pass `--gross-method <gross_method>` to the build and never `--gross-method-confirmed` on the first build, unless the user chose the method before correcting the firm: both files then add "default method, verify" to the Q11 header whenever some fund has unfunded commitments, and Step 5 tells the user the method is an assumption to check. They headline each fund's Q11 by this method and show the other beside it, per currency and never added across currencies; a fund with no uncalled-commitments figure shows a dash for gross plus uncalled and its gross assets. Item 5.F.(2) regulatory AUM stays gross assets + unfunded commitments whichever is chosen.

**Switching the method.** The user tells you in the chat at any time (Step 5's Q11 assumption lines say how), including after picking the other method in the guide's "Q11 method" picker (once the pick differs from the build, the guide's note says the Excel file was built with the first method and asks the user to tell you). Re-run the build, both generators and the in-place artifact publish from `references/filing-guide.md` Steps 2 to 5, with the same flags as the first run except `--gross-method <the other method>` and `--gross-method-confirmed`. Do not run any query again. The new files and the republished guide drop the "default method, verify" label, so every file and link the user was given shows the confirmed method. Say in one line which method they now use.

The rest of the batch's queries:

2. **Query 2** — per-fund investor demographics (point-in-time membership and NAV from `PARTNER_MONTHLY_NAV_CALCULATIONS`, mutually-exclusive entity-type buckets). It also returns each fund's GP share of committed capital (`pct_gp_commitment`, Q14) and the NAV share held by investors Carta types as a fund of funds (`pct_fund_of_funds_nav`, Q15.(a)); both files show them per fund, for either adviser type, with Q2, Q3, Q6, Q8, Q23 and Q26 marked Verify or Manual.

Both adviser types use **Query 5** — funds not placed: each Fund/SPV that Queries 1–4 do not place in the filing, with its `fund_uuid`, name, `entity_type_name`, `legal_structure`, `vintage_date` and a `reason`: `formed_after_reporting_date` (`vintage_date` after the reporting date) or `onboarding_status_unknown` (no onboarding status in Carta). Save it as `q5.json` like the others (`check` and `build` take `--q5`); the build keeps its rows as `funds_not_placed` and each becomes a row of the Actions list in the guide. Step 5 and Fund Scope Disambiguation also name each row to the user. No rows is normal and means no fund was left out.

Only a registered adviser reads these:

3. **Query 3** — firm-level LP aggregates (Item 5.D, and the Item 5.F.(3) investor look-through). This block is **required**: the generators read the firm-wide LP record count from `firm_aggregates` instead of summing per-fund counts. Either way it is a count of LP records, one per investor per fund: Carta does not match an investor across funds, so an investor in several funds counts once in each. Call it "LP records", never "investors".
4. **Query 4** — LP NAV by fund reporting currency (the Item 5.F.(3) investor look-through). This block is **required**: funds can report in different currencies and Carta does not convert them, so partner NAV is summed only within one currency. The generators read it from `lp_nav_by_currency`.
6. **Query 6** — LP detail: one row per LP and fund reporting currency, with the investor's name, country on file, US / non-US / no-country group (per currency, and across the firm) and LP NAV. The filing guide lists these investors under the Item 5.F.(3) investor look-through tables and the Excel file gets an Investor List tab. The build keeps the counted rows as `lp_detail` and the left-out rows as `lp_detail_left_out`, with `lp_left_out_investors` naming each left-out investor once. The guide reads them; without them the guide has no investor lists. The filer can set an investor's country (a listed country; the US territories count as the US) and LP NAV in those lists; the edits are saved by Update Excel Filing Guide as `lp_country:<partner_id>` and `lp_nav:<partner_id>:<currency code>` and `build --answers` applies them to the Excel file's Investor List (green cell, Carta's value in Notes) and to the firm look-through. The Excel file's Investor List tab uses these rows only when Query 8 was not saved (no `lp_records`); with Query 6 alone the per-fund figures stay Carta's values and only LP NAV by currency and the firm's LP counts follow the list.

7. **Query 7** — positions that may be an investment in another fund of the firm, with the warehouse's own link (`invested_fund_uuid`) when it is one, and every position whose issuer name looks like one of the firm's funds. Registered advisers and ERAs both run it.
8. **Query 8** — LP records per fund, with name, country group, entity type, NAV and commitment. Registered advisers only. The build keeps the counted ones as `lp_records`, each marked `own_fund`, and the left-out ones as `lp_records_left_out`; the Excel file's Investor List tab lists both (a Counted Yes/No column marks the left-out ones No): the investor counts and LP NAV in the file are formulas over that tab.
9. **Query 9** — the optional incorporation country (`fund_incorporation_country`), the country of the fund's Tax page incorporation address.
10. **Query 10** — the optional domicile country (`fund_domicile_country`), the domicile country from the fund's terms. Carta defaults it to the US, so the build uses it only when it names a place outside the US.

Registered advisers and ERAs both read Queries 9 and 10. **One attempt each, never a variation:** the batch is their one attempt, or the single call each gets when the run goes one query at a time after an Exit 2. A slice that failed for any reason (above all an error saying the column does not exist) is skipped by `split-batch`: do not run it again, do not save a file for it, and use the other: a failure of one does not stop the other. The intake says once that Carta's fund country could not be read only when neither was saved.

LP records with no commitment and no NAV are not counted (`LEFT_OUT_LP_RECORD` in `references/queries.md` is the rule and says how the filer adds them back).

**Count the firm's own funds once.** A position a fund holds in another of the firm's funds is counted in that fund, and an LP record named like another of the firm's funds is the firm's own fund, not an investor. Adding them up double counts Item 5.F.(2), 5.F.(3), 5.D, Q13 and Q16 (and, for an ERA, Section 2.B). Save Query 7 (and Query 8 for a registered adviser) like the others. Nothing is asked here: the intake step below prints what the build will take out and whether any of it rests on a name or amount match alone.

The build takes the own funds out by default, at the grain the evidence has: a fund that holds positions in other funds of the firm loses only the value of those positions from regulatory AUM, never more than its gross assets (its cash and unfunded commitments stay, and it stays in the filing and the counts); an LP record that is one of the firm's own funds leaves the investor counts and the owners, and its commitment still counts toward Q14; where its NAV counts in Q16 is `own_funds.Q16_RULE`. An LP name is compared as spelled first, and only a name that matches no fund is compared again with a trailing class, series or unit label dropped (the list is the comment above `_CLASS_SUFFIX` in `own_funds.py`). A name with no legal form that fits a fund with a US form and one with a non-US form (`SCSp`, `SCS`, `SARL`, `SICAV`) is listed as fitting both funds, while a name that carries its own legal form matches that fund alone, and a name-only match to a fund that reports in another currency is listed for the user to check. A linked position with no matching name takes the one LP record whose NAV equals it (within 1%) as an unconfirmed suggestion; records are never added together, and when none or more than one fits the guide lists the position as a finding. A name that fits two funds, or a linked position with no investor record found, is listed in the guide for the user, never dropped silently. Each fund still shows its own assets. The strongest signal is the warehouse's own link, which needs no question. Q6 and Q8.(b) are prefilled as Verify for a fund the link shows holding, or held by, another fund of the firm.

- Carta marks no feeder or master, so each fund's Q6 comes from the links this check finds, each labelled by its source. `schedule_d_answers._q6` holds the rule, in this order: (1) a link: "Feeder" when the fund holds at least `HELD_THROUGH_OWN_FUNDS_SHARE` (90%) of its gross assets through another fund of the firm, otherwise "Holds other funds of yours"; "Master (held by <those funds>)" when another fund holds it, plain "Master" when only its LP records include one of the firm's funds; a name or amount match is a suggestion. (2) A name that says feeder, blocker or master and nothing else: a suggestion, whether or not the queries ran. (3) "No" from Carta data when Queries 7 and 8 ran (not for an ERA), the fund is not parallel, and the check found no link of any kind for it, applied or not. (4) Otherwise Manual: the queries did not run and the name says nothing, an ERA with no warehouse link, a parallel fund, a fund an own-fund finding or LP record names, a pair of funds that hold each other, or a link that removes nothing (zero or negative regulatory AUM). The SEC file number is never filled. An ERA uses the warehouse link alone and removes no LP record, so its own funds are never asked about.
- A fund whose name says feeder or master but that no position links to another fund removes nothing and never triggers the confirmation. If the user says it holds other funds of yours, give its number to `--feeders`.
- If Query 7 or 8 cannot be saved (its slice failed and the one run on its own failed too), remove the saved pages of the one that was saved with `uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py forget-query --dir <DATA_DIR> --query <7_or_8>` (the build reads every saved page in the folder, so a page left there is used) and build without them; the intake says the own funds were not checked, and Step 5 repeats it.

For `era`, ignore Queries 3, 4, 6 and 8: they feed only Items 5.D and 5.F.(3), which an exempt reporting adviser does not file, and nothing in the ERA guide reads them. Query 7 stays in use, because it takes assets held through another fund of the firm out of Section 2.B. Queries 9 and 10 and the domicile step below apply to both adviser types.

**Where each fund is organized — read it from the records first, ask only about what they leave open.** Item 5.F.(3) starts from the regulatory AUM of the funds organized outside the US ("RAUM of funds organized outside the US"), Item 5.C.(2) counts those funds out of all funds (for a private fund adviser each fund is the client), and Schedule D Q2 asks each fund's state or country. Query 1 does not return where a fund is organized, and Carta's own fund-country fields are mostly empty and often wrong, so the build reads, in this order, and uses the first record that names a place: **the user's own answer**; Carta's incorporation address (Query 9, when it was saved and is not blank); **the Form ADV the SEC or the user supplied** (last year's annual, an other-than-annual amendment or a filing dated after the reporting date, never a fund the read flagged as repeating another fund's values; Schedule D 7.B.(1) Q2, matched to the Carta fund by its 805- fund ID, else by its name with the same legal form and series letter; each record names the filing's type and date, such as "Form ADV Other-Than-Annual Amendment filed 2026-07-16 says Delaware"); **the public SEC Form D filing** under the fund's name with the same legal form and series letter; Carta's domicile country (Query 10, only when it names a place outside the US, because it defaults to the US); then a guess from the fund's name, currency and legal structure. A name that differs only by legal form or series letter ("Oakmere Fund I Ltd" or "Oakmere Fund I-A" for "Oakmere Fund I LP") is a different entity: it never settles the fund, it is shown beside the fund's name as a suggestion, not confirmed, and the fund is asked about, when no record for the fund's own name settles it. A US territory counts as the US. A fund is **settled** when the records that name a place agree: it is used without asking and both files name where it came from ("Form ADV", "SEC Form D", "Carta incorporation address", "Carta fund terms"). The user is asked only about a fund no record settles, or whose records **disagree** (for example the Form ADV says Delaware and its name says Cayman, or the Form ADV and the Form D name different places).

The guess flags a fund as likely outside the US when its name has Cayman, Offshore, Ltd, BVI, British Virgin, SCSp, SCS, SICAV or S.a r.l., when it reports in a currency other than USD, or when its legal structure exists only outside the US. A feeder, blocker or master is domiciled where its own records say, so that role never flags a fund. A US company name (Inc, Corp) is never flagged. A majority of non-US investor NAV is shown beside a flagged fund and never flags one, because an investor's country is not the fund's. A guess alone never settles a fund.

The funds nothing settled yet, so only those are looked up, go to the SEC's public Form D filings in the lookups run (`form_d_names.txt`, `form_d.count`). It sends only those fund names to EDGAR's search, every one of them, including a fund that has filed no Form D (a name made only of generic words and numbers, such as "Growth Fund II", is not sent), one request per name (a name is sent without what `sec_adviser_lookup.drop_company_tag` leaves out: a trailing company tag in parentheses, a former name such as "(FKA ...)" or ", f/k/a ...", "and Subsidiary", or a ", a series of <Parent>" that follows a name that names one fund by itself; funds whose names then read the same share one request), at most 150 per run and 240 seconds in all, funds past either are skipped (the first names are the funds that look offshore). **At most one run, never a second try, never a variation (a different name, a smaller list, a retry after an error).** When `form_d.status` is `failed` (`exit` 1, 2 or 3: EDGAR failed twice in a row, an unusable file, or the site blocked the request): say nothing about Form D to the user, do not use `form_d_read.json` (it was not written) and carry on without `--form-d-read`. A fund the lookup did not reach is treated as unmatched. A `form_d.status` of `deferred` means the closing lookups run (first question) has not happened yet: run it before the intake.

Show the user what was decided, in one place. Run the intake command (`--adviser-source` is `sec_full`, `sec_confirmed`, `you` or `unsure`, as the adviser type step says; leave `--legal-name` and `--crd` out when there is no SEC match or CRD; add `--offer-prior-filing` only when no `prior_read.json` was written and either the SEC matched the firm (the SEC lists no PDF, or the read exited non-zero) or a file the user shared exited non-zero, because a run with a `prior_read.json` decides the offer from the read itself: the filing is `other_than_annual`, `current_season` or `unknown`, or a read that is not `ok`; add `--adviser-type era` for an ERA; leave `--prior-read` out when there is no `prior_read.json`; `--sec-lookup` only when the lookup confirmed the firm and the adviser source is `sec_full` or `sec_confirmed` (the build gets it exactly when the intake did, and never after the user rejects the match); `--form-d-read` only when `form_d.read_written` is true):

   ```bash
   uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py intake --dir <DATA_DIR> --adviser-source <sec_full_sec_confirmed_you_or_unsure> --sec-lookup <DATA_DIR>/sec_lookup.json --legal-name "<legal_name>" --crd <crd> --offer-prior-filing --prior-read <DATA_DIR>/prior_read.json --form-d-read <DATA_DIR>/form_d_read.json
   ```

   It prints the decisions in plain words, from the same functions the build uses, so what the user reads is what the build does: the adviser type and where it came from, how many fund names carry a company tag, a former name, "and Subsidiary" or ", a series of ..." that matching leaves out, which funds' state or country the records settled, each by name with what its record says (and the funds they disagree on or that look offshore, each taken as a suggestion), the own funds taken out with the money that moves per currency, and whether last year's filing was read (when the SEC's latest filing is not an annual amendment filed on or before the reporting date that read `ok`, the line says what the SEC had, for example "the SEC shows only an Other-Than-Annual Amendment filed {date}", and offers last year's annual filing; "not found" is for a file that could not be read or has no read). It ends with `ask:` (`none` or `confirm`; `confirm` also when last year's filing is offered) and `build_flags:` (the answers "Build with these" stands for, or `none`). It also writes `fund_numbers.txt` in `<DATA_DIR>` (every fund, numbered the way `--outside-us` reads; never shown to the user). `adviser_type:`, `Fund count:`, `ask:` and `build_flags:` are for you, not the user; every other line is a decision line.

   - **`ask: none`**: ask nothing. Build with the printed `build_flags` (none). Step 5 gives the decision lines once, after the guide is built.
   - **`ask: confirm`**: ask the one confirmation question below, then build. Domicile conflicts are never settled without the user seeing them: they are in the question, and the answer is stored as a suggestion, not a confirmation.

   **The confirmation [ask: confirm] — one `AskUserQuestion` call, at most one confirmation before the build.** Keep the full decision lines for Step 5. Never paste the intake into the question or option descriptions. For a registered adviser, ask "Build the registered adviser guide with {open suggestions}?" Name only what accepting will do. For example, "Build the registered adviser guide with 3 funds tentatively marked US?" If only the filing offer is open, ask "Build the registered adviser guide now or add last year's filing first?" If the type was unsure, label it an assumption. Registered adviser, options: "Build with these (recommended)" (the printed `build_flags`), "Change the adviser type", "Change the offshore funds or the own-fund treatment", "Add last year's filing" (only when the intake's last-year's-filing line offers it, ending "and I will add it" or "use it instead"). Leave out an option that does not apply (no funds to place, no own funds taken out, no filing offered); "Build with these" and "Change the adviser type" always stay, so the question has at least two options and never more than four. "Build with these" stores the domicile split as a suggestion, so both files show it as "Suggestion, not confirmed" and Step 5 says so; an own-fund match by name or amount is applied and marked unconfirmed. Ask this confirmation whenever the question tool is available and the user has not said to run without questions. When they have said so, in this chat or in the instruction that resumed the run, do not ask and do not deliberate: build at once with the printed `build_flags`, and Step 5 says what was applied without asking and what was left open. A context summary that says nothing about the question is not that instruction: only the user's explicit words not to ask count. If the question tool is not available or the reply is unclear, build with the printed `build_flags`.

   **What to show before building.** Aim for one sentence plus the exceptions below. Count tentative US and offshore placements separately. Show each conflict once with its fund number, name, conflicting sources and proposed placement if any. Keep numbered offshore flags visible. For suggested own-fund exclusions, show the unconfirmed name or amount matches and their impact by currency. Never trim these exceptions to meet a length target. Omit the match history, settled funds, excluded empty LP records and filing dates. The intake prints a numbered line only for a fund it names. Keep those numbers. When only one of those two fund decisions is open, shorten the combined option to "Change offshore funds" or "Change own-fund treatment" and use its follow-up below. Keep option descriptions to one short line each, without repeating the question. When relevant, use the build option's line for "Review suggestions in Actions" or the Other shortcut `US funds in <state>`. For an interim filing, keep the intake's caveat on what can carry forward.

   For `era` (no Item 5.F.(3), no own-fund question): the confirmation is the offshore question for the funds whose sources disagree or that look offshore (flagged by name, reporting currency or legal structure; a fund no record settles and nothing flags is left for the user to enter by hand). Show only the numbered conflicts and flags once. Ask "Are they organized outside the US?" Explain "This fills only Schedule D Q2 for the listed funds." Options: "Yes, all outside the US" (`--outside-us all`), "No, all organized in the US" (`--outside-us none`), "Change the adviser type" (an ERA answer of "Change the adviser type" follows the adviser-type change below, and nothing is built from the offshore question), and under Other the numbers of the ones outside the US (`--outside-us 2,5`, and a link to last year's Form ADV or its PDF when the intake offers it, which is read as in **Last year's filing** below; map a fund the user names that is not in the question to its number through `fund_numbers_file`, as below). Q2 shows "You confirmed" for those funds, and there is still no Item 5.F.(3). Never pass `suggested` for an `era`. If the reply is unclear, build with no `--outside-us`: Schedule D Q2 for those funds stays for the user to enter by hand, and Step 5 says so. An ERA `ask: confirm` asks the offshore question when some fund disagrees or is flagged and otherwise asks the offer-only question. When no fund disagrees or is flagged and the intake offers last year's filing, ask "Build the exempt reporting adviser guide now or add last year's filing first?", with options "Build with these (recommended)", "Add last year's filing" and "Change the adviser type"; there is no offshore question.

   **A state typed at the confirmation or in a later request.** `US funds in <state>` sets the state of every fund taken as in the US with no state on record, so Q2 starts with it instead of empty; it does not confirm that those funds are in the US. Pass it on this build and every rebuild. Add `--us-state "<state>"` to the build (a US state, district or territory; the build refuses anything else and says so), and never ask for the state when the user did not type it: the intake line only tells them they can.

**A change asks only the one follow-up it needs, once, in one `AskUserQuestion` call [ask: follow-up], then builds. The confirmation is not shown again.** The one option with two possible follow-ups is "Change the offshore funds or the own-fund treatment": the call then holds up to two questions, the offshore question first and the own-fund question second, and each is included only when it is open. The offshore question is open unless `funds` prints `question: none`; the own-fund question is open when `own-funds` lists a match by name or amount. When `funds` prints `question: none` because only an own-fund match caused the confirmation, ask only the own-fund question, and when no own-fund match is open ask only the offshore question. When neither is open, say in one line that nothing there is left to change and build with the printed `build_flags`. Only an adviser-type change runs `intake` again (below): the flags and decision lines a build uses always come from an `intake` run with that build's `--adviser-type`. The other changes pass the user's answer to the build.

   - **Adviser type.** The change is to the other type, so nothing is asked to find it: set `<adviser_type>` to it and use `--adviser-source you`. Queries 3, 4, 6 and 8 come from the batch, so switching from an ERA to a registered adviser runs a query only to page or re-run whichever of them is incomplete, as the adviser type step says. Run `intake` again with the new `--adviser-type` and `--adviser-source you`, and build with that run's `build_flags` and no `--sec-lookup` (the intake had none). If it prints `ask: confirm` for an ERA, the ERA confirmation above is the one follow-up (it has its own options). For a registered adviser nothing more is asked, because a question that could offer only one option cannot be asked and a second option would need another question: post only the new run's open suggestions and exceptions in chat, then build with its `build_flags`. Conflicts and name-only matches are shown before the build and stored as "Suggestion, not confirmed"; any change after that goes through "tell me and I'll rebuild".
   - **Offshore funds.** Run `uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py funds --dir <DATA_DIR> --prior-read <DATA_DIR>/prior_read.json --form-d-read <DATA_DIR>/form_d_read.json` (`funds` accepts only `--dir`, the saved query pages `--q1` to `--q10`, `--adviser-type`, `--prior-read` and `--form-d-read`; it rejects the intake's `--adviser-source`, `--legal-name`, `--crd` and `--offer-prior-filing`; add `--adviser-type era` for an ERA; leave `--prior-read` out when there is no `prior_read.json`, including after `forget-prior`, and pass `--form-d-read` only when `form_d.read_written` is true, as for the intake). It prints `fund_count`, `fund_numbers_file` (every fund, numbered the way `--outside-us` reads; never shown to the user), `settled_count`, `settled_outside_us`, `settled_sources`, `adv_filing`, then the funds whose sources disagree (`conflict_count` and one line each), `flagged_count` and the flagged funds, `other_funds_assumed_us` and a `question:` line. Ask the user which funds are outside the US, in the words of `question:` (`none`: nothing is open; `exceptions`: "{each conflict line, number and name first, so the user sees both values. }{I think these {flagged_count} funds are organized outside the US: the flagged lines. }The other {other_funds_assumed_us} funds I could not match to a filing look like US funds. Right? Carta's fund country is often empty or wrong, so please confirm."; `count_only` (nothing disagrees or is flagged, more than 8 funds open): "I could not match {other_funds_assumed_us} of your funds to a filing, and none of them looks organized outside the US, but Carta's fund country is often empty or wrong, so please confirm. Are they all organized in the US?" No fund lines. `list_all` (8 funds or fewer open): the same with the numbered list printed). Add, when `adv_filing` is printed: "The Form ADV values are the answers filed on {the date in adv_filing}, so a fund formed since is not in it; I asked about those funds." Never state Form ADV values as current. Options: "Use this split" (`suggested`), "All organized in the US" (`none`), "All organized outside the US" (`all`) and "I'll list them": the numbers of the funds outside the US under Other, such as `1,4,7`. **The answer covers the open funds**; funds the records settled keep their source, and a number the user adds for a settled fund overrides it with their own answer. Keep the answer word or the numbers for the build (`--outside-us`). When the user names a fund that is not in the question, read `fund_numbers_file` (the path `funds` printed) and take that fund's number from the file, never from memory or by counting; if the name matches no line or more than one, ask which fund once. Do not paste the file into the chat. "Use this split" is stored as a suggestion, so both files show it as "Suggestion, not confirmed" and Step 5 says so; "All organized in the US", "All organized outside the US" and the user's own list are stored as "You confirmed". If the reply still does not map to numbers, build with `--outside-us suggested`. A prior-year run asks again.
   - **Own-fund treatment.** Some of it rests on a name or amount match alone (an issuer or LP spelled like one of the firm's funds, or an LP record matched by the amount of a linked position). Run `uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py own-funds --dir <DATA_DIR>` (add `--adviser-type era` for an ERA) for the full lines, then ask which to keep: "Take them out (recommended)" (`--feeders suggested --own-fund-lps suggested`) or "Keep them in" (`--feeders data-only --own-fund-lps data-only`, which keeps what the warehouse link shows). The user can type fund numbers under Other for the funds that hold other funds of yours (`--feeders 2,5 --own-fund-lps suggested`). If the user says none of these are their own funds, that is "Keep them in": what the warehouse link shows stays removed. Never pass `none` from this question.
   - **Last year's filing.** Ask for it as a link or a PDF in this chat, with the options "I'll share it" and "Skip it" (the link or PDF goes under Other); read it with the prior filing step above (once), adding `--replace-only-if-ok` to the `prior_filing.py read` command, so a file that cannot be used leaves the SEC's read in `prior_read.json`. A file that cannot be used (any status other than `ok`, or a non-zero exit) changes nothing, whatever the status bullets above say: build from `prior_read.json` exactly as before the follow-up, so an Other-Than-Annual read that was `ok` still goes to the build with `--prior-filing-read <DATA_DIR>/prior_read.json` and `--crd <crd>`; say why the shared file could not be used, from its status. A file that reads `ok` replaces the SEC's read (an Other-Than-Annual Amendment's values are not used then); record source `user` and pass `--prior-filing-read <DATA_DIR>/prior_read.json` and `--crd <crd>` to the build. A reply with no link or file keeps what the read gave: an Other-Than-Annual Amendment's read still feeds the guide, and a `current_season` or `unknown` read stays source `none`.

**Do not echo raw rows or render markdown tables** of the results.

### Step 4 — Build and deliver the filing guide and Excel file (MANDATORY)

Read `${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/references/filing-guide.md` and execute its six steps in order, every time:

1. Resolve `<WORKDIR>`, the session's working folder (`$HOME/mnt/outputs/carta-form-adv` only in Cowork).
2. Check the saved results and build `<DATA_DIR>/form_adv_data.json` with `build_form_adv_data.py`; it refuses an incomplete or unreadable result. Give it `--sec-lookup <DATA_DIR>/sec_lookup.json` exactly when the intake had it.
3. Run `generate_form_adv_artifact.py` → the HTML filing guide, written into `<WORKDIR>`.
4. Run `form_adv_excel_generator.py` → the Excel filing reference, written into `<WORKDIR>`.
5. Deliver the guide, publishing it from `<WORKDIR>` with the first tool the session has: the `claude-artifacts` tools (`publish_files`, or `publish_version` for a rebuild of the same guide, with the `downloads` capability declared through `declare_capabilities` so the guide's Update Excel Filing Guide button can save its file; `references/filing-guide.md` Step 5 has the order and the republish when the server warns), else the `Artifact` tool (with `capabilities: { downloads: true }`, the same grant), else keep the HTML file's full path.
6. Keep the Excel file's full path.

Check for the `claude-artifacts` tools first: if they are not loaded, load them once with `ToolSearch` `select:mcp__claude-artifacts__list_artifacts,mcp__claude-artifacts__publish_files,mcp__claude-artifacts__publish_version,mcp__claude-artifacts__declare_capabilities`. When they are not there, check for the `Artifact` tool the way `${CLAUDE_PLUGIN_ROOT}/references/gate-has-artifact-tool.md` describes (the plugin's own `references/`, not this skill's; do not search for it): if it is not loaded, load it once with `ToolSearch` `select:Artifact`. This skill has its own answer when no publishing tool is there, so a failed check does not stop it. Say nothing about the check.

If any sub-step fails, see **Error Handling** — do not silently skip.

### Step 5 — Acknowledge in chat (no figure tables)

Send a brief message. Substitute the resolved values.

Publishing the guide is the delivery, not an option: never ask whether to publish the guide, never offer to keep it local and never end on a question about the artifact, because where a publishing tool exists the guide is published and its link is in the acknowledgment, and without one the saved path is.

With a publishing tool (the `claude-artifacts` tools or `Artifact`):

> Pulled your Form ADV Part 1A data for **{reporting_date}** across **{N} funds**. Two files are ready:
>
> - **Interactive filing guide** — [Open <FirmName> — Form ADV <Year>](<url the publish returned>)
> - **Excel filing reference** — `<full path to the .xlsx>`
>
> {the `fill_in_either_note` line}
>
> **{open_actions} actions** are open: things to enter, verify or confirm before filing. They are on the Actions tab of the guide.
>
> {the `guide_excel_note` line}
>
> {the build's `skill:` line}
>
> {the `client_responsibility` line}

Without one, the guide is a saved file:

> Pulled your Form ADV Part 1A data for **{reporting_date}** across **{N} funds**. Two files are saved:
>
> - **Interactive filing guide** — `<full path to the .html>`; open it in a browser (File → Print → Save as PDF exports it)
> - **Excel filing reference** — `<full path to the .xlsx>`
>
> {the `fill_in_either_note` line}
>
> **{open_actions} actions** are open: things to enter, verify or confirm before filing. They are on the Actions tab of the guide.
>
> {the `guide_excel_note` line}
>
> {the build's `skill:` line}
>
> {the `client_responsibility` line}

Always give each path in full, as the script printed it — never a bare file name and never a path inside a temp folder.

**The fill-in-either line.** Put the `fill_in_either_note:` line `generate_form_adv_artifact.py` printed right after the two file bullets and before the open-actions count, word for word. Both files stay in the same message as bullets of the same style, and the Excel file is never "also saved". When the Excel generator failed, the Error Handling row's message stands in for the Excel bullet and this line is left out.

**The guide-and-Excel line.** Put the `guide_excel_note:` line `generate_form_adv_artifact.py` printed (it prints just before the `client_responsibility:` line) before the client-responsibility line, word for word. Do not reword it, add sync promises or offer to sync the two files.

**When the user attaches the file the guide's Update Excel Filing Guide button saved (or gives its path, or pastes its text).** For pasted text, write it unchanged to a new file under `~/.cache/carta-form-adv/` first. Pass the file as `--answers <ANSWERS_FILE>` (in place of any file given at intake) with every other flag exactly as the first build had it, and run `filing-guide.md` Steps 2 to 6 again on the saved query results (no new queries): rebuild the data file, regenerate the guide and the Excel file, and publish the guide again. Acknowledge in one line that the Excel file was updated, with the new Excel path and guide link, then say the `client_responsibility:` line again. If the build refuses the file, tell the user the build's message word for word and ask for the right file; never edit it.

**The client-responsibility line.** End the message with the `client_responsibility:` line `generate_form_adv_artifact.py` printed (after the HTML path), **word for word**. Do not write your own disclaimer, shorten it or reword it: the text is held in `schedule_d_answers.py` and Legal edits it there. The guide and the Excel file already show the same text, and the guide opens with a "Before you file" box. Say the line again whenever the user says they are about to file. Never say a file is correct, complete or ready to file.

When the data file's `checks.warnings` is not empty, add one sentence saying how many warnings the guide's "Data checks" block (the Excel file's Data Checks sheet) holds, and name the most serious one: a composition gap against the ledger, a negative fund value, a fund with no data, or a difference from the SEC filing the build read. When the build printed a `filing comparison:` line (only when the filing read is the Annual Amendment for the run's reporting period), say it in one sentence (how many funds were compared, how many cannot be compared and how many findings, and "most funds cannot be compared" when the line says so); the guide's "Filing comparison" tab and the Excel file's "Filing comparison" sheet hold the tables and lists. Without that line there is no comparison and nothing to say about one. Do not list the findings in chat.

**Open actions.** `{open_actions}` is the number in the build's `actions: N open (...)` line. It already leaves out what a saved answers file closed, so it matches the guide's progress bar. Say the number and point at the Actions tab, as the message above does. Never list the actions, a fund's answers or an amount in chat: the tab holds them. When the build read a saved file, say the `saved answers:` line it printed instead of listing anything.

**What I decided.** Right after the files, give the decision lines the intake printed, verbatim and in order, then one line: "Change any of it on the guide's Actions tab, or tell me and I'll rebuild." When `ask: confirm` was not asked because the user said to run without questions, add one line after it naming what was skipped: "You asked me not to ask, so {I applied these without asking: the decision lines that are suggestions or unconfirmed matches, by fund}{I left Schedule D Q2 for these funds for you to enter: the funds flagged as offshore}{I did not add last year's filing; tell me if you want it}." Give only the parts that apply: the first for a registered adviser's domicile suggestions and own-fund matches taken out by name or amount, the second for an `era` whose flagged funds were left without `--outside-us`, the third when the intake offered last year's filing. Never name a domicile as applied for an `era`, and leave the line out when nothing was skipped. The caveat lines below about domicile suggestions and own-fund matches still apply. When a confirmation was asked, include the decision lines as above. Replace any proposal the user overrode with their actual choice and say what changed before the closing line. After an adviser-type change, use only the new run's lines. The adviser line names the SEC filing used when all of the firm's fund names matched, so the user can see it and correct it; never present it as something the user already confirmed. If `other_advisers` is not empty, add one line: "The SEC also lists {each name (CRD crd), joined with "and"} under a similar name; none of your funds appear in their filings, so I used {legal_name} (CRD {crd}). If that is not your firm, tell me and I'll rebuild the guide."

**Which copy ran.** Put the build's `skill:` line, verbatim (plugin version and install folder), after the guide-and-Excel line and directly above the client-responsibility line, as the templates do, so a tester who reports a problem can say which copy and version produced it. Never infer from it whether the copy is internal or public.

**Q11 assumption.** When the method is not confirmed (the user has not chosen it, in the chat or after an output) and some fund has unfunded commitments (every `gross-method` result except `"reason": "no_unfunded_commitments"`), so the files say "default method, verify", say in two plain lines, in the order of Step 5's other caveats: "Schedule D Q11 (gross asset value) uses **{gross assets plus unfunded (uncalled) commitments | gross assets only}** for each fund{, the method your {recommended_from} shows}. This is a default, not something you told me{: check it against last year's Form ADV; leave this clause out when the plan's `reason` is `no_prior_filing`}. Tell me to switch to {the other method} and I'll rebuild both files; Item 5.F.(2) regulatory AUM does not change." Both files label the Q11 header "default method, verify" until the method is confirmed. Once it is confirmed, give no assumption lines: say in one line which method they use.

For `era`, say in one line that the guide covers the items an exempt reporting adviser files (Schedule D §7.B.(1) per fund, and a checklist of the firm-level items to enter by hand) and has no Item 5 figures. Add that the Firm Overview shows Schedule D Section 2.B private fund assets per currency, to enter only if the firm reports under 203(m) and never a 203(l) venture capital adviser. For "Not sure", say that the Item 5 figures in the guide apply only to registered advisers, ask the user to check last year's Form ADV cover page, and add that if they are an exempt reporting adviser you can run the skill again with that answer.

**Caveats: at most three short lines.** After the status, say only warnings that keep a wrong number out of this filing, one short line each, at most three, most serious first (the fund groups below are actions, not caveats). Never explain how Carta computed a figure, never tell the user to check a value against their records, documents or fund administrator, and never repeat a source the files already tag. Everything else is in the guide and the Excel file.

**Name every fund that is left out or needs a look, grouped by reason.** No fund is cut from the filing, or kept in it with a gap, without the user knowing. Identify each fund as `[fund] ({entity_type_name}, {legal_structure}, id {fund_uuid})` (for a Query 1 fund the entity type is `entity_type`), with the legal structure left out when it is empty. The lines below show it as `[fund]`; keep the identification wherever they say `[fund]`. Each fund goes in one group, in this order, and a group with no funds is not mentioned:

1. Left out, formed after the reporting date (Query 5 `formed_after_reporting_date`).
2. Left out, onboarding status unknown (Query 5 `onboarding_status_unknown`).
3. In the filing with no formation date (Query 1 `formation_date` is null). The reason is "no formation date" or "no formation date and no data as of {reporting_date}".
4. In the filing, an own fund left out of the firm totals. The reason is "own fund left out (Carta link)", "own fund left out (name match, unconfirmed)" or "held by another fund it also holds (check the pair)".

A group of 3 funds or fewer gets one line per fund, worded as the paragraphs below say. A group of 4 or more gets one sentence with its count and the one action it needs, then one table with a row per fund (fund, id, structure, reason), not a line per fund. End with one line saying how many of the {N} funds in the filing were named in group 3 or 4. The guide and the Excel file still show every fund. A fund that only lost an LP record stays in the filing with all its assets and gets no row; the one line below about LP records left out covers it.

For a registered adviser, when two funds hold each other say: "Assets may be counted twice: [fund] and [fund] hold each other." When Queries 7 and 8 were not run, say: "Your own funds were not checked, so assets may be counted twice."

For an ERA, when Query 7 was not run, say: "Section 2.B may count a feeder's assets twice."

For a registered adviser, when the build ran without `--outside-us` or with `suggested` and some fund was left open, say: "Item 5.F.(3) uses a suggestion for {N} funds' domicile, shown as Suggestion, not confirmed. Confirm each fund's domicile before filing."

For a `formed_after_reporting_date` row: "Left out [fund] (formed {vintage_date}, after {reporting_date}). If it was formed on or before {reporting_date}, correct its vintage date in Carta, then run the filing again."

For an `onboarding_status_unknown` row: "[fund] has no onboarding status in Carta, so it is not in this filing. If your firm advises it, confirm its status in Carta, then run the filing again." Never add one to the filing yourself.

Also name every fund in Query 1 whose `formation_date` is null, one line per fund, because Carta cannot say when it was formed and it is kept in the filing. For one with no balance sheet, NAV or investor data (every amount `—`): "[fund] has no formation date and no data as of {reporting_date}. It is included in this filing: its Schedule D section, one of the Item 5.F accounts and one of the Item 5.D clients." For `era`, drop the Item 5.F and 5.D parts: "It is included in this filing as one of the Schedule D sections." For one with data: "[fund] has no formation date. Add it in Carta, then run the filing again." Never drop it.

Then close with the Response Closing.

> **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-form-adv", checkpoint_label="skill_finished")` once this acknowledgment, with the guide's link or at least one file's full path, has reached the user.

---

## Out of scope

| Topic | Suggestion |
|---|---|
| 409A valuations | A separate cap table valuation product. Suggest the user reach out to their Carta account manager or use the 409A valuation process directly. |
| Cap table, option grants, share classes | Not handled here. Suggest the cap table tools in Carta. |
| SPA coverage, missing or unexecuted SPAs | `carta-investors:carta-spa-audit` |
| Schedule of investments, fund holdings | `/carta-soi` |
| LP quarterly reports, AGM decks | `carta-investors:carta-agm-deck-builder` |
| Tear sheets | `carta-investors:carta-explore-data` for a custom report; `carta-investors:carta-fund-forecasting` for funds in Fund Forecasting |
| Fund financials, NAV, trial balance | Consolidating financials skills |
| Performance benchmarks, IRR, TVPI, peer percentile | `/carta-fund-performance` |
| Co-investor analysis | `carta-co-investors` |
| Form PF fields (Sections 1–4) | Not produced by this skill. Do not send the user elsewhere: treat it as a new Form PF request in this conversation, which routes to the Form PF workflow; if no Form PF workflow is available, say so. For NAV or fund metrics only, use carta-investors:carta-explore-data. |
| Wants Carta's Fund Admin team to *do* something | `carta-workhub-build` |

---

## Fund Scope Disambiguation

1. **User names a specific fund, no match found** → check the Query 5 list first. If the named fund is on it with reason `onboarding_status_unknown`, say so: *"[fund] has no onboarding status in Carta, so it isn't in this filing. If your firm advises it, confirm its status in Carta, then run the filing again."* If it is on it with reason `formed_after_reporting_date`, say the formation date was the cause: *"[fund] was formed {vintage_date}, after {reporting_date}, so it isn't in this filing. If it was formed on or before {reporting_date}, correct its vintage date in Carta, then run the filing again."* Otherwise use `AskUserQuestion` [ask: fund-scope] to present two to four candidate fund names as options (with one candidate, ask yes or no with the options "Yes, that fund" and "No, a different one"). Do not expand scope until the user picks one.
2. **User states a fund count that doesn't match query results** → surface the discrepancy and wait for confirmation: *"I found [N] funds, not [user's count]. Confirm which are in scope before I run the filing."* When the user's count is higher, the likely cause is a fund formed after the reporting date, so name the funds Query 5 returned and say why each is missing: *"Funds formed after {reporting_date} aren't part of that filing. If one was formed on or before it, correct its vintage date in Carta, then run the filing again."* For an `onboarding_status_unknown` row, use the onboarding-status line from Step 5.
3. **No fund named** → include every fund in the firm context that was formed on or before the reporting date. Funds formed after it, and entities with no onboarding status, are left out of Queries 1–4 and of both files, and each one is named to the user from Query 5.

---

## Error Handling

> **Checkpoint on every stop before this run has recorded `skill_finished`**, once this run has recorded `skill_started` and whether or not this table lists it: call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-form-adv", checkpoint_label="skill_failed", notes="<one-line reason>")` instead of `skill_finished`. That includes Step 1's No Fund Admin stop, Query 1 returning no rows, the no-fund-accounting-data gate in Step 3 or a generator's exit 2 for it, a failed `set_context`, a 403, `build_form_adv_data.py` refusing twice or a query over the size limit, both generators failing, and plugin files still unavailable after the second invocation. `skill_finished` means the guide's link or at least one file's full path reached the user; a stop that produced none, including Step 1's No Fund Admin message, is a failure, and counting it as finished makes failed runs look like fast successful ones. Rows that recover and continue (a null NAV or currency surfaced as a caveat, an empty Query 2, 3, 4 or 6 result when at least one fund has data, a fund count mismatch or unmatched fund name the user confirms, a corrected reporting date, one generator failing while the other file still reaches the user) do not checkpoint. Paths before `skill_started` record nothing: a `welcome` error, which leaves no Carta server to record to.

| Symptom | Likely cause | Tell the user |
|---|---|---|
| Query 1 returns no rows | `reporting_date` precedes any fund's formation date, or firm context not set | "No data found for that date. Confirm the reporting date and firm context, then try again." |
| Query 1 returns funds, but none has a NAV or balance sheet | Carta holds no ledger data for the firm at that date: wrong reporting date, funds not onboarded, or no access to their ledgers | The gate message in Step 3. Stop; build no file. |
| Query 2, 3, 4 or 6 returns no rows (the reply `Query returned no results.`) while at least one fund has data | No investors, or no LP has NAV, at that date. This is a result, not an error | Carry on. `build_form_adv_data.py build` writes the empty block (`{}` for Query 2 and 3, `[]` for Query 4 and 6), so the files show `—` and say there is no LP NAV, not that the block is missing. |
| `set_context` fails | MCP not connected or user lacks access | "I wasn't able to find your firm. Make sure the Carta MCP server is connected." |
| Permission denied (403) | User lacks Fund Administration access for this data | "I couldn't read your Form ADV data with this account. Ask your Carta admin to confirm you have Fund Administration access, or reconnect Carta in Settings → Connectors." |
| All NAV fields null for a fund | Monthly NAV calculation hasn't run for that period | "NAV not calculated for [fund] as of [date] — NAV and Net AUM will be blank. Run the NAV before filing." |
| `reporting_currency` is null for a fund | Fund admin hasn't set the currency in Carta | "Reporting currency is not set for [fund name]; its amounts are shown without a currency." |
| `lookups` reports `sec.match` of `failed` with exit 1 or 3 (SEC blocked or unreachable, a timeout) | The SEC's public adviser site cannot be reached from this machine | Nothing about the failure beyond one plain line ("I couldn't reach the SEC's adviser records") and, when `sec.unreachable` is true (the failure line carries `[sec-unreachable]`, only when a proxy refused the host, not for DNS failures, timeouts, offline or the SEC's own 403/429), the allow-list steps. Ask the first question in Step 3 (its SEC-unreachable wording, which puts sharing last year's Form ADV first, and the allow-list steps in the chat above it when `sec.unreachable` is true). The command runs `search` a second time at most, only after exit 1, never after exit 2 or 3 (a refused request); never run it yourself, and never guess the adviser type from the firm name. Not a stop: no `skill_failed` checkpoint. |
| Fund count mismatch | Excluded entity type (e.g., GP entity), or a fund formed after the reporting date | "I found [N] Fund/SPV entities formed on or before {reporting_date}. If you expected [M], a fund formed later is named in the left-out line, or it may be a different entity type — check with your Carta admin." |
| A generator exits 2 with "Carta holds no fund-accounting data" | Step 3's gate was skipped | The gate message in Step 3. Stop; do not retry or edit the data file; build no file. |
| `build_form_adv_data.py` refuses a query result again after it was fetched and saved a second time (unreadable file, a page missing, a row cut off), or says `run clear` a second time in one run. Not a refusal that names `--outside-us`: that is the user's answer, and `references/filing-guide.md` says what to do | The reply was damaged or came back in a shape the script does not know | "I couldn't read all of your Form ADV data from Carta, so I stopped rather than build a guide from part of it. Try again in a few minutes; if it happens again, open an issue." |
| A query's `total_rows` is over 50,000 (Queries 3, 4, 6 and 8 only for a registered adviser) | The firm's data is too large to pull in one run | "Your firm's data is larger than I can pull in one run, so I stopped rather than build a guide from part of it. Open an issue so this can be handled for your firm." |
| HTML generator fails | Missing `uv`, malformed JSON, or unwritable output path | "I couldn't generate the interactive filing guide. Try again, or open an issue if it persists." If the Excel file was saved, add its full path. |
| Excel generator fails | Missing `uv`/`openpyxl`, malformed JSON, or unwritable path | "I couldn't generate the Excel filing reference. Try again or contact support." If the guide was published or saved, add its link or full path. |
| Publish fails (`publish_files`, `publish_version` or `Artifact`) | The tool rejects the call or returns no link | "I couldn't open the filing guide as an artifact, so it's saved at `<full path to the .html>`; open it in a browser." Deliver it as the saved file. |

---

## Escalation Contract

When the user says they are about to file, say the `client_responsibility:` line again, word for word.

---

## Voice Guidelines

- Refer to "your Form ADV data" or "your filing guide" — never "query results" or "database output".
- Data gaps: "I wasn't able to retrieve that for [fund name]" — not technical details.
- Proactively explain FMV ≠ NAV and Regulatory AUM ≠ NAV if the user asks about discrepancies.
- Always remind that manual IARD fields must be entered by the user before submitting.
- Apply the Carta watermark per [PATTERN carta-watermark v0.0.10] on all natural-language replies.

---

## Response Closing

End every response with the data-provenance footer:

*Data as of {reporting_date} · Balance sheet uses effective_date (accounting date) · Verify legal names, fiscal year ends, and IARD fund IDs before filing*

End the delivery message without a follow-up question: the user asks in the chat for a prior-year comparison (run Steps 3 and 4 again for the prior year-end), the IARD checklist (go through the guide's IARD Checklist steps in order) or the other Q11 method (follow **Switching the method** in Step 3).
