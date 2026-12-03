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
  - Bash(uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/form_d_lookup.py *)
  - Bash(uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/generate_form_adv_artifact.py *)
  - Bash(uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/form_adv_excel_generator.py *)
  - Bash(pwd)
  - Bash(test -d *)
  - Write(~/.cache/carta-form-adv/**)
  - Artifact
  - Read
  - AskUserQuestion
  - ToolSearch
---

<!-- carta:plugin-version -->
<carta-plugin>carta-investors:7.88.0</carta-plugin>

> **If this plugin's files can't be found:** a path that still shows an unreplaced `${…}` variable, or a "not found" when you read or run one of this skill's files, means the skill loaded before this session's computer link was ready. Invoke this skill once more with the Skill tool and use the paths that copy gives. If they're still unreplaced, tell the user Carta's plugin files aren't available in this session yet (link your computer, then ask again) and stop. Don't search the disk for them.

[PATTERN carta-writing-style v0.0.2]
[PATTERN etiquette v0.0.6]
[PATTERN text v0.0.8]
[PATTERN tables v0.0.12]
[PATTERN carta-watermark v0.0.10]
[PATTERN base v0.1.0]

# Form ADV Part 1A — Filing Data

Pulls Form ADV Part 1A data from Carta and delivers **two files**:

- **Interactive HTML filing guide** (an Actions tab listing what to enter, verify and confirm before filing, then Items 5.C.(2), 5.D and 5.F with the 5.F.(3) RAUM of funds organized outside the US and the investor look-through beside it, the firm's own funds counted once, Schedule D §7.B.(1) per fund, IARD checklist; for an exempt reporting adviser, Schedule D §7.B.(1) per fund and the checklist of items to enter by hand). Opens as an artifact in a session that has the `Artifact` tool; otherwise it is a saved file.
- **Excel filing reference** (same data, with an Actions sheet: every field to enter in IARD, verify or confirm, one row each, with a Status to set to Done). Always a saved file, because an artifact cannot be an Excel workbook.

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

  > "I'll pull your Form ADV Part 1A data from Carta and build an interactive filing guide and Excel reference. I'll use **{YYYY}-12-31** as the reporting date — tell me if you want a different one. Items requiring manual IARD entry (auditor info, fund IDs, firm-level items) will be flagged in both files."

- Accept any natural-language override ("December 2023", "end of 2022", "Dec 31, 2024") and resolve to YYYY-12-31. Do not silently use a hardcoded year.
- If this is the first query, call `list_contexts` then `set_context` to establish the firm context.
- See **Fund Scope Disambiguation** below if the user names a specific fund or fund count.

### Step 3 — Run the queries (silently)

Read `${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/references/queries.md` for the SQL. Then read `${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/references/filing-guide.md` Step 2 before Query 1: it defines `<DATA_DIR>` and how each result is saved, checked and paged. Run this once, before Query 1, so no file from an earlier run is read:

```bash
uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py clear --dir <DATA_DIR>
```

Run the queries one at a time, in order, saving each result as filing-guide.md Step 2 says before you run the next. Call each one like this:

```
read_tool({"name": "dwh__execute__query", "arguments": {"sql": "...", "limit": 10000, "format": "ndjson"}})
```

1. **Query 1** — per-fund AUM, fund detail, capital activity, point-in-time portfolio composition.

**Hard gate — no fund-accounting data.** Right after Query 1, before any other query or the adviser-type question, look at it. If it returned funds but every one of them has `net_asset_value`, `fair_market_value`, `cash`, `other_assets` and `total_gross_assets` all null, Carta holds no ledger data for the firm at the reporting date. Stop here: do not build the data file, do not run either generator, do not offer a guide with $0 figures. Say this, with the fund count and date filled in, then record `skill_failed`:

> "Carta has {N} funds for your firm, but none of them has a NAV or balance sheet as of {reporting_date}, so there is no fund-accounting data to build a filing from. Check the reporting date, and confirm with your Carta fund admin that these funds are onboarded to Carta Fund Administration with ledger data for that date."

If at least one fund has data, carry on. A fund with none shows `—` in both files and Step 5 names it. Both generators repeat this check: if it was skipped, they print the reason to stderr, exit 2 and write no file, and the user gets the message above.

**Adviser type — find the firm's SEC filing; ask only when the match is not complete.** Item 5 is filed only by registered advisers, so what the guide holds depends on whether the firm is a registered adviser or an exempt reporting adviser (ERA). The SEC's public adviser records say which, so look the firm up and use a complete match without asking; ask only when it is partial or the lookup found nothing. If the user has already said which they are, use that, skip the lookup and the questions below, and pass no prior-filing flags to the build.

1. Save the firm's fund names from Query 1 and read the firm name back (no row passes through your hands):

   ```bash
   uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py names --dir <DATA_DIR>
   ```

   It prints JSON with `firm_name`, `fund_names_file` and `fund_count`. `firm_name` comes from Query 1. If it is empty, use the name `list_contexts` gave for the firm context you set, for the lookup and for `--firm-name` in the build.

2. Run the lookup once, with those values:

   ```bash
   uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/sec_adviser_lookup.py search --name "<firm_name>" --funds <fund_names_file> --reporting-date <reporting_date>
   ```

   Only the firm name goes to the SEC's public adviser search. For each active candidate it downloads the adviser's latest public Form ADV PDF into memory and compares the private fund names in its Schedule D §7.B.(1) with the firm's own fund names, which stay on this machine. It can take a minute. It prints JSON and writes no file. A firm is `confirmed` only when enough fund names match, so a similar-sounding firm with different funds is never confirmed.

   The SEC's site shows only each adviser's **latest** Form ADV, never older ones. The result's `latest_filing_type` (`annual`, `other_than_annual`, `other` or null) and `latest_filing_date` come from that PDF's cover, and `filing_use` says what the filing can be: `last_year` (an annual amendment filed on or before the reporting date), `current_season` (a filing, annual or not, dated after it: this season's filing, which the user has already made), `other_than_annual` (an interim amendment filed on or before it) or `unknown` (the cover's type or date could not be read). Never say or imply that older annual filings are available from the SEC.

3. Read the result:

   - **`confirmed: true`, `all_funds_matched: true` and `status` is `registered` or `era`.** Every one of the firm's fund names is in this adviser's filing and no other adviser matched, so do not ask the user to confirm the firm: proceed with it. `<adviser_type>` is `registered` for `registered` and `era` for `era`. Say it plainly in the Step 5 message, in the "Matched to" line below, so the user can see it and correct it. If `other_advisers` is not empty, add one line there: "The SEC also lists {each name (CRD crd), joined with "and"} under a similar name; none of your funds appear in their filings, so I used {legal_name} (CRD {crd})." If the user says the match is wrong, handle it as the "No" answer of the partial-match question below: ask the combined question, discard the CRD, `prior_read.json` and the SEC status, run `gross-method` again, then rebuild and republish the files. If the user has already chosen the Q11 method, keep it: rebuild with that `--gross-method` and `--gross-method-confirmed`, and in Step 5 say in one line which method they use, as **Switching the method** does, instead of the Q11 assumption lines. Set `prior_filing` from `filing_use`:
     - `last_year`: source `sec_latest`, the CRD, `latest_filing_date` and `latest_filing_type`, and read it with the prior filing step below. Say plainly: "This is the latest filing the SEC shows, an Annual Amendment filed {latest_filing_date}."
     - `other_than_annual`: source `sec_latest`, with the same values, read the same way. Say plainly: "This is the latest filing the SEC shows, an Other-Than-Annual Amendment filed {latest_filing_date}. It may not have refreshed Item 5 or Schedule D."
     - `current_season`, or `unknown`: do not record it as last year's, say nothing about a file and never ask the user for one. Record source `none` with the CRD. For `current_season` also read the filing once, with the SEC command in the prior filing step below: its status is `not_last_year`, and the funds it holds let the Q11 method step recommend the method the filing shows. Pass that file to `gross-method` only, never to the build.
   - **`confirmed: true`, `all_funds_matched: false` and `status` is `registered` or `era`.** Some of the firm's fund names are not in the filing, so ask. Use `AskUserQuestion`, a yes or no and nothing else: "The SEC lists **{legal_name}** (CRD {crd}) as {a registered investment adviser | an exempt reporting adviser (ERA)}. {evidence.matched_carta_funds} of your {carta_fund_count} Carta fund names match its Form ADV. The latest Form ADV it shows is {an Annual Amendment | an Other-Than-Annual Amendment} filed {latest_filing_date}. Is this your firm? I'll set up the guide for {a registered adviser | an ERA}." Options: "Yes, this is my firm", "No, that is a different firm". On yes, set `<adviser_type>` and `prior_filing` exactly as in the complete-match row above, and give the `other_advisers` line (if any) once, after they say yes. On no, ask the combined question below and record nothing from the SEC result.

   **Last year's filing — its own question, asked at most once, never inside the yes or no question above and never as a blocker.** Ask it only when `filing_use` is `last_year` or `other_than_annual` and the filing could not be read from the SEC (the SEC lists no PDF for the firm, or the prior filing step ends in a status other than `ok` or in an exit that asks for the PDF). Use `AskUserQuestion`: "I couldn't read last year's Form ADV from the SEC. Can you share it, as a link or a PDF in this chat? You can download each filing's PDF from your own CRD or IARD filing history." Options: "I'll share it", "Skip it". A link or PDF becomes source `user` (the CRD, and the date and type if the user says them) and is read with the prior filing step below; "Skip it", or no answer, becomes source `none` with the CRD, and the run goes on. The Step 5 message says last year's values were not carried forward and that the user can share the filing later to re-run with them.
   - **`confirmed: true` and `status` is `state-only` or `unknown`.** Tell the user the SEC does not list this firm as an SEC-registered or SEC exempt reporting adviser (a state-only filer, or no longer filing), and set nothing from it. Ask the combined question below.
   - **`confirmed: false`.** Ask the combined question below. `unconfirmed_candidates` are names the search returned that did not match the firm's funds: you may list up to three in the question as possibilities so the user can recognize their CRD, and never pick one or set anything from one.
   - **The command exits non-zero** (the SEC is blocked, the network is offline, a timeout): ask the combined question below. Run the lookup once more only for exit 1; never for exit 2 or 3 (3 means the SEC blocked the request) and never a third time.

**The combined question — ask once, in one `AskUserQuestion` call.** Put everything in the one question so the user answers it in one reply. Question: "I couldn't match your firm to an SEC filing automatically, so I need three things. (1) Are you a registered investment adviser or an exempt reporting adviser (ERA)? Last year's Form ADV cover page says. (2) Do you know your firm's CRD number? (3) Do you have last year's Form ADV to share, as a link or a PDF in this chat? The SEC's site shows only a firm's latest filing, so last year's has to come from you, from your own CRD or IARD filing history." Options: "Registered investment adviser", "Exempt reporting adviser (ERA)", "Not sure". Tell the user they can type everything under Other, for example `ERA, CRD 123456, last year's Form ADV: <link>`.

- `<adviser_type>` is `registered` for the first option, `era` for the second. Never guess from the fund list or the firm name, and never use an unconfirmed candidate.
- If they give a CRD, check it once: `uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/sec_adviser_lookup.py status --crd <crd>`. Show the legal name, status and latest filing date. When they chose "Not sure" and `status` is `registered` or `era`, use it as `<adviser_type>`. When they named a type and `status` disagrees, say so in one line and keep their answer. When `found` is false, say the SEC has no such CRD and carry on without it. A failed `status` is not retried: carry on without it.
- If they share last year's Form ADV (a link or a PDF), read it with the **prior filing step** below. If they share none, record source `none` (with the CRD if they gave one).
- For "Not sure" with no verified CRD, use `registered` and say, in the Step 5 message, that the Item 5 figures apply only to registered advisers and ask the user to check last year's Form ADV cover page; if they are an ERA, run the skill again.

Keep `<adviser_type>` for the build in Step 4 (`--adviser-type`). With a read whose status is `ok`, the build takes `--prior-filing-read <DATA_DIR>/prior_read.json` and `--crd <crd>` only; leave `--crd` out when there is no CRD. The read sets the source, date and type, so never pass `--prior-filing-source`, `--prior-filing-date` or `--prior-filing-type` with it. With no read, the `prior_filing` values (`source`, `crd`, `date`, `type`) become `--prior-filing-source`, `--crd`, `--prior-filing-date` and `--prior-filing-type`.

**Prior filing step — read last year's Form ADV, once.** Last year's filing carries forward Schedule D §7.B.(1) values and lets the guide show, per item, Carta's value beside last year's with a status (same, changed, not in last year's filing), so the user reviews only what changed. Run it only when there is a source, or when `filing_use` is `current_season` (read only for the Q11 method, never compared as last year's); one read per run, never a second try with a variation (a different link, another CRD, a rewritten path) unless the user supplies it. Write the result to `<DATA_DIR>/prior_read.json`:

- **From the SEC** (the firm was matched, by a complete match or because the user said yes, and `filing_use` is `last_year`, `other_than_annual` or `current_season`):

  ```bash
  uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/prior_filing.py read --source sec --crd <crd> --reporting-date <reporting_date> --out <DATA_DIR>/prior_read.json
  ```

- **From the user's PDF** (a file in this chat; use the path the chat gives it): `prior_filing.py read --source client --pdf <pdf_path> --reporting-date <reporting_date> --out <DATA_DIR>/prior_read.json`
- **From the user's link**: `prior_filing.py read --source client --url <https_url> --reporting-date <reporting_date> --out <DATA_DIR>/prior_read.json`. Fetch only an https link the user pasted in this chat. The script refuses any other scheme, a local or private address and a redirect off https.

It prints JSON and a `status`:

- `ok`: pass `--prior-filing-read <DATA_DIR>/prior_read.json` and `--crd <crd>` to the build in Step 4, and no other `--prior-filing-*` flag: the read sets the source, date and type. Tell the user in one line which filing it read (its type and date, from the SEC or from their file). For an Other-Than-Annual Amendment add that it may not have refreshed Schedule D.
- `not_last_year`: pass no `--prior-filing-read`. For a read from the SEC say nothing about a file; keep `prior_read.json` for the Q11 method step (a `current_season` filing holds `season_funds`). For a file the user shared, say what the result's `notes` say (the filing is dated after `<reporting_date>`, so it is this season's, or its cover's type or date could not be read) and ask once for last year's filing.
- `no_text` (a scanned PDF): say the PDF is a scan with no text to read and ask the user to enter last year's values themselves; pass no `--prior-filing-read`. For a read from the SEC, ask the last year's filing question above once as well.
- `not_form_adv` or `no_private_funds`: say the file does not look like a Form ADV with Schedule D §7.B.(1) funds and ask for the right file; pass no `--prior-filing-read`.
- Exit 2 (the link was refused, or an argument or file is not usable): say why, from the message, ask the user to attach the PDF to this chat, and do not retry the link. Carry on without a read.
- Exit 1 (a download or read failure) or exit 3 (the site blocked the request): do not retry. Ask the user to attach the PDF to this chat, and carry on without a read.

Never use values from a file that is not `ok`. The read's `yes_no` says whether the PDF has form fields; no Yes/No item is read, so the guide says to enter them from last year's filing. Never guess a checkbox.

**Q11 gross asset value method — never asked up front; default to the recommended method and flag it.** Schedule D §7.B.(1) Q11 is filed two ways: gross assets plus unfunded (uncalled) commitments, or gross assets only. Run this once, here in the main conversation, after the prior filing step. Leave `--prior-read` out when no `prior_read.json` was written, leave `--crd` out when the SEC did not confirm the firm and the user gave none, and give `--prior-filing-source` the `prior_filing` source you recorded (`sec_latest`, `user` or `none`):

```bash
uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py gross-method --dir <DATA_DIR> --prior-read <DATA_DIR>/prior_read.json --prior-filing-source <sec_latest_user_or_none> --crd <crd>
```

It prints one line of JSON. Do not ask the user which method they use: pick `<gross_method>` from it and go on.

- `"ask": false` with `"reason": "no_unfunded_commitments"`: no fund has unfunded commitments, so both methods give the same figure. Use `gross_only` and say in one line in Step 5: "None of your funds has unfunded commitments, so Q11 is gross assets for every fund."
- `"ask": false` with `"reason": "no_prior_filing"`: the firm has no Form ADV before this one. Use the default `gross_plus_uncalled`. Some fund has unfunded commitments, so the files still say "default method, verify" and Step 5 explains it.
- `"ask": true`: the method changes at least one fund's figure. Use the `recommended` method: `gross_plus_uncalled` unless a filing for this season showed `gross_only` (`recommended_from` then names it). Remember `recommended_from` for Step 5.

Pass `--gross-method <gross_method>` to the build and never `--gross-method-confirmed` on the first build, unless the user chose the method before correcting the firm: both files then add "default method, verify" to the Q11 header whenever some fund has unfunded commitments, and Step 5 tells the user the method is an assumption to check. They headline each fund's Q11 by this method and show the other beside it, per currency and never added across currencies; a fund with no uncalled-commitments figure shows a dash for gross plus uncalled and its gross assets. Item 5.F.(2) regulatory AUM stays gross assets + unfunded commitments whichever is chosen.

**Switching the method.** The user chooses the method after the first output (Step 5 says how, and Response Closing offers it as an option), or tells you in the chat at any time, including after picking the other method in the guide's "Q11 method" picker (the guide's note says the Excel file was built with the first method and asks the user to tell you). Re-run the build, both generators and the in-place artifact publish from `references/filing-guide.md` Steps 2 to 5, with the same flags as the first run except `--gross-method <the other method>` and `--gross-method-confirmed`. Do not run any query again. The new files and the republished guide drop the "default method, verify" label, so every file and link the user was given shows the confirmed method. Say in one line which method they now use.

Then run the rest, in order:

2. **Query 2** — per-fund investor demographics (point-in-time membership and NAV from `PARTNER_MONTHLY_NAV_CALCULATIONS`, mutually-exclusive entity-type buckets). It also returns each fund's GP share of committed capital (`pct_gp_commitment`, Q14) and the NAV share held by investors Carta types as a fund of funds (`pct_fund_of_funds_nav`, Q15.(a)); both files show them per fund, for either adviser type, with Q2, Q3, Q6, Q8, Q23 and Q26 marked Verify or Manual.

Both adviser types also run **Query 5** after Query 2 — funds not placed: each Fund/SPV that Queries 1–4 do not place in the filing, with its `fund_uuid`, name, `entity_type_name`, `legal_structure`, `vintage_date` and a `reason`: `formed_after_reporting_date` (`vintage_date` after the reporting date) or `onboarding_status_unknown` (no onboarding status in Carta). Save it as `q5.json` like the others (`check` and `build` take `--q5`); the build keeps its rows as `funds_not_placed` and each becomes a row of the Actions list in both files. Step 5 and Fund Scope Disambiguation also name each row to the user. No rows is normal and means no fund was left out.

For `registered`, also:

3. **Query 3** — firm-level LP aggregates (Item 5.D, and the Item 5.F.(3) investor look-through). This block is **required**: the generators read the firm-wide LP record count from `firm_aggregates` instead of summing per-fund counts. Either way it is a count of LP records, one per investor per fund: Carta does not match an investor across funds, so an investor in several funds counts once in each. Call it "LP records", never "investors".
4. **Query 4** — LP NAV by fund reporting currency (the Item 5.F.(3) investor look-through). This block is **required**: funds can report in different currencies and Carta does not convert them, so partner NAV is summed only within one currency. The generators read it from `lp_nav_by_currency`.
6. **Query 6** — LP detail: one row per LP and fund reporting currency, with the investor's name, country on file, US / non-US / no-country group (per currency, and across the firm) and LP NAV. The filing guide lists these investors under the Item 5.F.(3) investor look-through tables and the Excel file gets an Investor List tab. The guide reads it from `lp_detail`; without it the guide has no investor lists. The Excel file's Investor List tab uses these rows only when Query 8 was not saved (no `lp_records`); with Query 6 alone the per-fund figures stay Carta's values and only LP NAV by currency and the firm's LP counts follow the list.

7. **Query 7** — positions that may be an investment in another fund of the firm, with the warehouse's own link (`invested_fund_uuid`) when it is one, and every position whose issuer name looks like one of the firm's funds. Registered advisers and ERAs both run it.
8. **Query 8** — LP records per fund, with name, country group, entity type, NAV and commitment. Registered advisers only. The build keeps them as `lp_records`, each marked `own_fund`, and the Excel file's Investor List tab lists them: the investor counts and LP NAV in the file are formulas over that tab.
9. **Query 9** — the two optional fund country columns (`fund_incorporation_country`, `fund_domicile_country`). Registered advisers and ERAs both run it, once, after the own-funds step and before the domicile step. **One attempt, never a variation:** if it fails for any reason (above all an error saying the column does not exist), do not run it again, do not save a file, say nothing to the user and carry on. Save the result as `q9.json` only when it succeeds.

**Count the firm's own funds once.** A position a fund holds in another of the firm's funds is counted in that fund, and an LP record named like another of the firm's funds is the firm's own fund, not an investor. Adding them up double counts Item 5.F.(2), 5.F.(3), 5.D, Q13 and Q16 (and, for an ERA, Section 2.B). Save Query 7 (and Query 8 for a registered adviser) like the others, then run (add `--adviser-type era` for an ERA):

```bash
uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py own-funds --dir <DATA_DIR>
```

It prints what the build will take out, what could not be settled, what comes out per currency, and ends with `ask: yes` or `ask: no`. The build takes it out by default, at the grain the evidence has: a fund that holds positions in other funds of the firm loses only the value of those positions from regulatory AUM, never more than its gross assets (its cash and unfunded commitments stay, and it stays in the filing and the counts); an LP record that is one of the firm's own funds leaves the investor counts, the owners and the look-through with its NAV, and its commitment still counts toward Q14. An LP name is compared as spelled first, and only a name that matches no fund is compared again with a trailing `- Class A` or `Units` dropped. A linked position with no matching name takes the one LP record whose NAV equals it (within 1%) as an unconfirmed suggestion; records are never added together, and when none or more than one fits the guide lists the position as a finding. A name that fits two funds, or a linked position with no investor record found, is listed in the guide for the user, never dropped silently. Each fund still shows its own assets. The strongest signal is the warehouse's own link, which needs no question. Q6 and Q8.(b) are prefilled as Verify for a fund the link shows holding, or held by, another fund of the firm.

- **`ask: no`**: say nothing and build with no `--feeders` or `--own-fund-lps`. Carta marks no feeder or master, so the guide labels each role by its source. An ERA always lands here: it uses the warehouse link alone, removes no LP record and is never asked.
- **`ask: yes`**: some of it rests on a name or amount match alone (an issuer or LP spelled like one of the firm's funds, or an LP record matched by the amount of a linked position). Ask once with `AskUserQuestion`, in plain words with the money effect from the `own-funds` output ("Of that, resting on a name or amount match alone"): "These look like your own funds, matched by name or amount only: {the lines under "Own funds found by name or amount only"}. Taking them out removes {the amount} from your regulatory AUM (the assets held through other funds of yours; each fund keeps its cash and unfunded commitments) and {the number} LP records from the investor counts, so they aren't counted twice." Options: "Take them out (recommended)" (`--feeders suggested --own-fund-lps suggested`), "Keep them in" (`--feeders data-only --own-fund-lps data-only`, which keeps what the warehouse link shows). The user can type fund numbers under Other for the funds that hold other funds of yours (`--feeders 2,5 --own-fund-lps suggested`; those funds lose their investments, or the position the link shows, and what the warehouse link shows stays removed). If the user says none of these are their own funds, that is "Keep them in" (`--feeders data-only --own-fund-lps data-only`): what the warehouse link shows stays removed. Never pass `none` from this question. If `AskUserQuestion` is not available or the reply is unclear, build without the flags: the findings that rest on a name or amount match are still applied and the guide marks them unconfirmed. Ask at most once.
- A fund whose name says feeder or master but that no position links to another fund is listed on its own line and removes nothing; it does not trigger the question. If the user says it holds other funds of yours, give its number to `--feeders`.
- If Query 7 or 8 cannot be run, delete the one that was saved and build without them, and say in Step 5 that the own funds were not checked.

For `era`, skip Queries 3, 4, 6 and 8: they feed only Items 5.D and 5.F.(3), which an exempt reporting adviser does not file, and nothing in the ERA guide reads them. Query 7 stays, because it takes assets held through another fund of the firm out of Section 2.B. Query 9 and the domicile step below run for both adviser types.

**Where each fund is organized — read it from the records first, ask only about what they leave open.** Item 5.F.(3) starts from the regulatory AUM of the funds organized outside the US ("RAUM of funds organized outside the US"), Item 5.C.(2) counts those funds out of all funds (for a private fund adviser each fund is the client), and Schedule D Q2 asks each fund's state or country. Carta holds fund domicile in its warehouse, but the data role these queries use cannot read it from Query 1, and Carta's own fund-country field is mostly empty and often wrong, so the build reads, in this order, and uses the first record that names a place: **the user's own answer**; Carta's incorporation address (Query 9, when it exists and is not blank); **the last Form ADV** (Schedule D 7.B.(1) Q2, matched to the Carta fund by its 805- fund ID, else by its exact name); **the public SEC Form D filing** under the fund's exact name; Carta's domicile country (Query 9, only when it names a place outside the US, because it defaults to the US); then a guess from the fund's name, currency and legal structure. A US territory counts as the US. A fund is **settled** when the records that name a place agree: it is used without asking and both files name where it came from ("From last year's Form ADV", "From the SEC Form D filing", "From Carta's incorporation address", "From Carta's fund terms"). The user is asked only about a fund no record settles, or whose records **disagree** (for example the Form ADV says Delaware and its name says Cayman, or the Form ADV and the Form D name different places).

The guess flags a fund as likely outside the US when its name has Cayman, Offshore, Ltd, BVI, British Virgin, SCSp, SICAV or S.a r.l., when it reports in a currency other than USD, when its legal structure exists only outside the US, or when the ledger shows it is a feeder of another of your funds. A US company name (Inc, Corp) is never flagged. A majority of non-US investor NAV is shown beside a flagged fund and never flags one, because an investor's country is not the fund's. A guess alone never settles a fund.

Run these in order, after Query 9 (or its skipped attempt):

1. List the funds nothing settled yet, so only those are looked up (add `--adviser-type era` for an ERA; leave `--prior-read` out when no `prior_read.json` was written):

   ```bash
   uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py domicile-names --dir <DATA_DIR> --prior-read <DATA_DIR>/prior_read.json
   ```

   It prints JSON with `form_d_names_file` and `count`. When `count` is 0, skip step 2.

2. Look the funds up in the public SEC Form D filings, once, with the file it named:

   ```bash
   uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/form_d_lookup.py search --funds <form_d_names_file> --out <DATA_DIR>/form_d_read.json
   ```

   It sends only those fund names to EDGAR's search, every one of them, including a fund that has filed no Form D (a name made only of generic words and numbers, such as "Growth Fund II", is not sent), one request per name, at most 20 per run (the first names are the funds that look offshore), and prints what it found. **At most one run, never a second try, never a variation (a different name, a smaller list, a retry after an error).** Exit 1, 2 or 3 (EDGAR failed twice in a row, an unusable file, or the site blocked the request): say nothing about Form D to the user, do not use `form_d_read.json`, and carry on to step 3 without `--form-d-read`. A fund the lookup did not reach is treated as unmatched.

3. Show what the records settled and what is open (`--form-d-read` only when step 2 exited 0; add `--adviser-type era` for an ERA; leave `--prior-read` out when there is no `prior_read.json`):

   ```bash
   uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py funds --dir <DATA_DIR> --prior-read <DATA_DIR>/prior_read.json --form-d-read <DATA_DIR>/form_d_read.json
   ```

   It prints `fund_count`, `fund_numbers_file` (every fund, numbered the way `--outside-us` reads; never shown to the user), and, when records settled some funds, `settled_count`, `settled_outside_us`, `settled_sources` (how many each source answered) and `adv_filing` (the Form ADV's filing date). Then the funds whose sources disagree (`conflict_count` and one line each: number, name, currency, what each source says), `flagged_count` and the funds no record settled that look outside the US (number, name, currency, why), `other_funds_assumed_us` and a `question:` line.

   **Say the settled count and sources in one line in Step 5; never print a line per settled fund.** Ask once with `AskUserQuestion`, about the open funds only. Never print a numbered line for every fund.

   - `question: none`: ask nothing; build with no `--outside-us`.
   - `question: exceptions`: "{Where sources disagree: put each conflict line, number and name first, so the user sees both values. }{I think these {flagged_count} funds are organized outside the US: the flagged lines. }The other {other_funds_assumed_us} funds I could not match to a filing look like US funds. Right? The data role I query with cannot read fund domicile, so please confirm." Add this sentence when `adv_filing` is printed: "The Form ADV values are the answers filed on {the date in adv_filing}, so a fund formed since is not in it; I asked about those funds." Never state Form ADV values as current. A fund the filing and the Form D lack is simply listed as open.
   - `question: count_only` (nothing disagrees or is flagged, more than 8 funds open): "I could not match {other_funds_assumed_us} of your funds to a filing, and none of them looks organized outside the US, but the data role I query with cannot read fund domicile, so please confirm. Are they all organized in the US?" No fund lines.
   - `question: list_all` (nothing disagrees or is flagged, 8 funds or fewer open): the same question with the numbered fund list `funds` printed.

   Options: "Use this split" (`suggested`: the open funds keep the guess and the first source's value, stored as a suggestion), "All organized in the US" (`none`), "All organized outside the US" (`all`) and "I'll list them": the numbers of the funds outside the US under Other, such as `1,4,7`. **The answer covers the open funds you asked about**; funds the records settled keep their source, and a number the user adds for a settled fund overrides it with their own answer. Keep the answer word or the numbers for the build in Step 4 (`--outside-us`). The question does not show every fund, so when the user names a fund that is not in it, read `fund_numbers_file` (the path `funds` printed) and take that fund's number from the file, never from memory or by counting; if the name matches no line or more than one, ask which fund once. Do not paste the file into the chat. "Use this split" is stored as a suggestion, so both files show it as "Suggestion, not confirmed" and Step 5 says so; "All organized in the US", "All organized outside the US" and the user's own list are stored as "You confirmed". Ask at most twice: if the reply still does not map to numbers, or `AskUserQuestion` is not available, build without `--outside-us`: both files then mark every fund that was not settled as a suggestion, and Step 5 says so. A prior-year run asks again.

   For `era`, an exempt reporting adviser files no Item 5.F.(3): run `funds --dir <DATA_DIR> --adviser-type era` (with the same `--prior-read` and `--form-d-read` flags as above); the same records fill Schedule D Q2, and the question is only about the funds whose sources disagree or that look offshore or feeder-like, flagged by name, reporting currency or legal structure, or because the name says feeder, blocker or master (a fund no record settles and nothing flags is left for the user to enter by hand). `question: none` means ask nothing. When it prints `question: exceptions`, ask once with `AskUserQuestion`: "{conflict lines, then} These funds look like offshore or feeder funds: {flagged lines}. Are they organized outside the US? The answer only fills Schedule D Q2 for these funds; I won't guess the others." Options: "Yes, all outside the US" (`all`), "No, all organized in the US" (`none`), and "I'll list the ones outside the US" (the fund numbers under Other, `--outside-us 2,5`; map a fund the user names that is not in the question to its number through `fund_numbers_file`, as above). Pass the answer as `--outside-us` in the build; Q2 shows "You confirmed" for those funds, and there is still no Item 5.F.(3). Never pass `suggested` for an `era`.

**Do not echo raw rows or render markdown tables** of the results.

### Step 4 — Build and deliver the filing guide and Excel file (MANDATORY)

Read `${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/references/filing-guide.md` and execute its six steps in order, every time:

1. Resolve `<WORKDIR>`, the folder the user can open.
2. Check the saved results and build `<DATA_DIR>/form_adv_data.json` with `build_form_adv_data.py`; it refuses an incomplete or unreadable result.
3. Run `generate_form_adv_artifact.py` → the HTML filing guide, written into `<WORKDIR>`.
4. Run `form_adv_excel_generator.py` → the Excel filing reference, written into `<WORKDIR>`.
5. Deliver the guide. With the `Artifact` tool, publish the HTML as an artifact and keep its link. Without it, keep the HTML file's full path.
6. Keep the Excel file's full path.

Check for the `Artifact` tool the way `${CLAUDE_PLUGIN_ROOT}/references/gate-has-artifact-tool.md` describes (the plugin's own `references/`, not this skill's; do not search for it): if it is not loaded, load it once with `ToolSearch` `select:Artifact`. This skill has its own answer when the tool is absent, so a failed check does not stop it and that file's stop message is not shown. Say nothing about the check.

If any sub-step fails, see **Error Handling** — do not silently skip.

### Step 5 — Acknowledge in chat (no figure tables)

Send a brief message. Substitute the resolved values. With the `Artifact` tool:

> Pulled your Form ADV Part 1A data for **{reporting_date}** across **{N} funds**. Two files are ready:
>
> - **Interactive filing guide** — [Open <FirmName> — Form ADV <Year>](<url the publish returned>)
> - **Excel filing reference** — saved to `<full path to the .xlsx>`
>
> **{open_actions} actions** are open: things to enter, verify or confirm before filing. They are on the Actions tab of the guide and the Actions sheet of the Excel file. Blue = Carta value. Black (Excel) = calculated from the blue values, so a change on the Investor List tab or a balance-sheet input flows through. Orange = manual IARD entry.
>
> {the `client_responsibility` line}

Without it, the guide is a saved file:

> Pulled your Form ADV Part 1A data for **{reporting_date}** across **{N} funds**. Two files are saved:
>
> - **Interactive filing guide** — `<full path to the .html>`; open it in a browser (File → Print → Save as PDF exports it)
> - **Excel filing reference** — `<full path to the .xlsx>`
>
> **{open_actions} actions** are open: things to enter, verify or confirm before filing. They are on the Actions tab of the guide and the Actions sheet of the Excel file. Blue = Carta value. Black (Excel) = calculated from the blue values, so a change on the Investor List tab or a balance-sheet input flows through. Orange = manual IARD entry.
>
> {the `client_responsibility` line}

Always give each path in full, as the script printed it — never a bare file name and never a path inside a temp folder.

**The client-responsibility line.** End the message with the `client_responsibility:` line `generate_form_adv_artifact.py` printed (after the HTML path), **word for word, including its `[DRAFT - Legal review pending]` marker**. Do not write your own disclaimer, shorten it or reword it: the text is held in `schedule_d_answers.py` and Legal edits it there. The guide and the Excel file already show the same text, and the guide opens with a "Before you file" box. Say the line again whenever the user says they are about to file. Never say a file is correct, complete or ready to file.

When the data file's `checks.warnings` is not empty, add one sentence saying how many warnings the guide's "Data checks" block (the Excel file's Data Checks sheet) holds, and name the most serious one: a composition gap against the ledger, a negative fund value, or a fund with no data. Do not list them all in chat.

**Open actions.** `{open_actions}` is the number in the build's `actions: N open (...)` line. Say the number and point at the Actions tab and Actions sheet, as the message above does. Never list the actions, a fund's answers or an amount in chat: the tab and the sheet hold them.

**Matched to.** For a firm matched to its SEC filing, say in one line which adviser and filing you used (legal name, CRD, the adviser type, and the latest filing's type and date), so the user can see it and correct it. When all of the firm's fund names matched and you did not ask, say so, counting your Carta fund names and never the SEC's vehicles: "I matched your firm to **{legal_name}** (CRD {crd}), {a registered investment adviser | an exempt reporting adviser (ERA)}, because all {carta_fund_count} of your Carta fund names are in its Form ADV (latest filing: {an Annual Amendment | an Other-Than-Annual Amendment} filed {latest_filing_date}). If that is not your firm, tell me and I'll rebuild the guide." Never present it as something the user already confirmed.

**Q11 assumption.** When the method is not confirmed (the user has not chosen it, in the chat or after an output) and some fund has unfunded commitments (every `gross-method` result except `"reason": "no_unfunded_commitments"`), so the files say "default method, verify", say in two plain lines, in the order of Step 5's other caveats: "Schedule D Q11 (gross asset value) uses **{gross assets plus unfunded (uncalled) commitments | gross assets only}** for each fund{, the method your {recommended_from} shows}. This is a default, not something you told me{: check it against last year's Form ADV; leave this clause out when the plan's `reason` is `no_prior_filing`}. Tell me to switch to {the other method} and I'll rebuild both files; Item 5.F.(2) regulatory AUM does not change." Both files label the Q11 header "default method, verify" until the method is confirmed. Once it is confirmed, give no assumption lines: say in one line which method they use.

For `era`, say in one line that the guide covers the items an exempt reporting adviser files (Schedule D §7.B.(1) per fund, and a checklist of the firm-level items to enter by hand) and has no Item 5 figures. Add that the Firm Overview shows Schedule D Section 2.B private fund assets per currency, to enter only if the firm reports under 203(m) and never a 203(l) venture capital adviser. For "Not sure", say that the Item 5 figures in the guide apply only to registered advisers, ask the user to check last year's Form ADV cover page, and add that if they are an exempt reporting adviser you can run the skill again with that answer.

After the status, surface only caveats that **apply to this specific filing** (e.g., "NAV for [fund] is not calculated for [date] — those fields show `—`"). Do not enumerate every possible caveat — full caveat list is in the Excel file's Legend sheet.

**Name every fund that is left out or needs a look, grouped by reason.** No fund is cut from the filing, or kept in it with a gap, without the user knowing. Identify each fund as `[fund] ({entity_type_name}, {legal_structure}, id {fund_uuid})` (for a Query 1 fund the entity type is `entity_type`), with the legal structure left out when it is empty. The lines below show it as `[fund]`; keep the identification wherever they say `[fund]`. Each fund goes in one group, in this order, and a group with no funds is not mentioned:

1. Left out, formed after the reporting date (Query 5 `formed_after_reporting_date`).
2. Left out, onboarding status unknown (Query 5 `onboarding_status_unknown`).
3. In the filing with no formation date (Query 1 `formation_date` is null). The reason is "no formation date" or "no formation date and no data as of {reporting_date}".
4. In the filing, an own fund left out of the firm totals. The reason is "own fund left out (Carta link)", "own fund left out (name match, unconfirmed)" or "held by another fund it also holds (check the pair)".

A group of 3 funds or fewer gets one line per fund, worded as the paragraphs below say. A group of 4 or more gets one sentence with its count and the one action it needs, then one table with a row per fund (fund, id, structure, reason), not a line per fund. End with one line saying how many of the {N} funds in the filing were named in group 3 or 4. The guide and the Excel file still show every fund. A fund that only lost an LP record stays in the filing with all its assets and gets no row; the one line below about LP records left out covers it.

For a registered adviser whose guide has a "Your own funds, counted once" section, say in one line how many funds had assets taken out and how many LP records were left out of the firm figures, and that each fund still shows its own assets and keeps its cash and unfunded commitments. Name each fund left out with its role and why (a Carta link, or a name or amount match), and say that matches the user did not answer are unconfirmed suggestions to check against the fund documents. If two funds hold each other, neither is taken out: name the pair and say to check it against the fund documents. Say in one line when the section lists a name that fits two funds or a linked position with no investor record found: the user settles each from the fund documents. Q14 includes the commitments of the LP records that are the firm's own funds; say so, and name each fund whose Q14 shows a dash because every investor record was one of the firm's own funds. If Queries 7 and 8 were not run, say the own funds were not checked.

For an ERA whose Section 2.B figure had assets taken out, say in one line how many funds were taken out and that only positions the warehouse links to another fund of the firm were removed, so a feeder Carta cannot link is still in the figure. If Query 7 was not run, say Section 2.B may count a feeder's assets twice.

Say in one line how many funds' state or country came from the records and from which source, from the build's `domicile:` line (for example "11 of 14 funds' state or country came from last year's Form ADV and 2 from SEC Form D filings"), and that Schedule D Q2 shows each value with its source for the user to check against the formation documents. When the Form ADV was a source, say its values are the answers filed on its date, so a fund formed since is not in it.

For a registered adviser, when the build ran without `--outside-us` or with `suggested` and some fund was left open, say: "Item 5.F.(3) uses a suggestion for {N} funds' domicile, shown as Suggestion, not confirmed. Confirm each fund's domicile before filing." Also say one plain sentence: most filers report the fund-domicile figure ("RAUM of funds organized outside the US") for Item 5.F.(3), so confirm it against last year's filing. The investor look-through (Q16-style estimate) sits beside it as a second view.

For a `formed_after_reporting_date` row: "Left out [fund] (formed {vintage_date}, after {reporting_date}). If it was formed on or before {reporting_date}, ask your fund admin to correct its vintage date in Carta, then run the filing again." The formation date is Carta's GL vintage date, which can differ from the legal formation date, so ask the user to check it against the formation documents; that check leads into the correction step.

For an `onboarding_status_unknown` row: "[fund] has no onboarding status in Carta, so it is not in this filing. If your firm advises it, ask your fund admin to confirm its status in Carta, then run the filing again." Add one line saying such entities are often subsidiary vehicles that roll up into a parent fund, so the user decides whether any belongs on the filing. Never add one to the filing yourself.

Also name every fund in Query 1 whose `formation_date` is null, one line per fund, because Carta cannot say when it was formed and it is kept in the filing. For one with no balance sheet, NAV or investor data (every amount `—`): "[fund] has no formation date and no data as of {reporting_date}. It is included in this filing: its Schedule D section, one of the Item 5.F accounts and one of the Item 5.D clients. If your firm does not advise it, leave its Schedule D section out and enter one fewer account in Item 5.F and one fewer client in Item 5.D." For `era`, drop the Item 5.F and 5.D parts: "It is included in this filing as one of the Schedule D sections. If your firm does not advise it, leave its Schedule D section out." For one with data: "[fund] has no formation date. Ask your fund admin to add it in Carta, then run the filing again." Form ADV asks for each private fund the firm advises, so whether an empty fund belongs in the filing is the user's and their compliance team's call. Never drop it.

Then close with the Escalation Contract reminder and Response Closing.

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

1. **User names a specific fund, no match found** → check the Query 5 list first. If the named fund is on it with reason `onboarding_status_unknown`, say so: *"[fund] has no onboarding status in Carta, so it isn't in this filing. If your firm advises it, ask your fund admin to confirm its status in Carta, then run the filing again."* If it is on it with reason `formed_after_reporting_date`, say the formation date was the cause: *"[fund] was formed {vintage_date}, after {reporting_date}, so it isn't in this filing. If it was formed on or before {reporting_date}, ask your fund admin to correct its vintage date in Carta, then run the filing again."* Otherwise use `AskUserQuestion` to present up to 4 candidate fund names. Do not expand scope until the user picks one.
2. **User states a fund count that doesn't match query results** → surface the discrepancy and wait for confirmation: *"I found [N] funds, not [user's count]. Confirm which are in scope before I run the filing."* When the user's count is higher, the likely cause is a fund formed after the reporting date, so name the funds Query 5 returned and say why each is missing: *"Funds formed after {reporting_date} aren't part of that filing. If one was formed on or before it, ask your fund admin to correct its vintage date in Carta, then run the filing again."* For an `onboarding_status_unknown` row, use the onboarding-status line from Step 5.
3. **No fund named** → include every fund in the firm context that was formed on or before the reporting date. Funds formed after it, and entities with no onboarding status, are left out of Queries 1–4 and of both files, and each one is named to the user from Query 5.

---

## Error Handling

> **Checkpoint on every stop before this run has recorded `skill_finished`**, once this run has recorded `skill_started` and whether or not this table lists it: call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-form-adv", checkpoint_label="skill_failed", notes="<one-line reason>")` instead of `skill_finished`. That includes Step 1's No Fund Admin stop, Query 1 returning no rows, the no-fund-accounting-data gate in Step 3 or a generator's exit 2 for it, a failed `set_context`, a 403, `build_form_adv_data.py` refusing twice or a query over 50,000 rows, both generators failing, and plugin files still unavailable after the second invocation. `skill_finished` means the guide's link or at least one file's full path reached the user; a stop that produced none, including Step 1's No Fund Admin message, is a failure, and counting it as finished makes failed runs look like fast successful ones. Rows that recover and continue (a null NAV or currency surfaced as a caveat, an empty Query 2, 3, 4 or 6 result when at least one fund has data, a fund count mismatch or unmatched fund name the user confirms, a corrected reporting date, one generator failing while the other file still reaches the user) do not checkpoint. Paths before `skill_started` record nothing: a `welcome` error, which leaves no Carta server to record to.

| Symptom | Likely cause | Tell the user |
|---|---|---|
| Query 1 returns no rows | `reporting_date` precedes any fund's formation date, or firm context not set | "No data found for that date. Confirm the reporting date and firm context, then try again." |
| Query 1 returns funds, but none has a NAV or balance sheet | Carta holds no ledger data for the firm at that date: wrong reporting date, funds not onboarded, or no access to their ledgers | The gate message in Step 3. Stop; build no file. |
| Query 2, 3, 4 or 6 returns no rows (the reply `Query returned no results.`) while at least one fund has data | No investors, or no LP has NAV, at that date. This is a result, not an error | Carry on. `build_form_adv_data.py build` writes the empty block (`{}` for Query 2 and 3, `[]` for Query 4 and 6), so the files show `—` and say there is no LP NAV, not that the block is missing. |
| `set_context` fails | MCP not connected or user lacks access | "I wasn't able to find your firm. Make sure the Carta MCP server is connected." |
| Permission denied (403) | User lacks Fund Administration access for this data | "I couldn't read your Form ADV data with this account. Ask your Carta admin to confirm you have Fund Administration access, or reconnect Carta in Settings → Connectors." |
| All NAV fields null for a fund | Monthly NAV calculation hasn't run for that period | "NAV not calculated for [fund] as of [date] — NAV and Net AUM will be blank. Ask your fund admin to run the NAV before filing." |
| `reporting_currency` is null for a fund | Fund admin hasn't set the currency in Carta | "Reporting currency is not set for [fund name]; its amounts are shown without a currency until your fund admin sets it." |
| `sec_adviser_lookup.py` exits non-zero (SEC blocked or unreachable, a timeout) | The SEC's public adviser site cannot be reached from this machine | Nothing about the failure beyond one plain line ("I couldn't reach the SEC's adviser records"). Ask the combined question in Step 3. Run `search` again at most once, only after exit 1, never after exit 2 or 3 (a block), and never guess the adviser type from the firm name. Not a stop: no `skill_failed` checkpoint. |
| Fund count mismatch | Excluded entity type (e.g., GP entity), or a fund formed after the reporting date | "I found [N] Fund/SPV entities formed on or before {reporting_date}. If you expected [M], a fund formed later is named in the left-out line, or it may be a different entity type — check with your Carta admin." |
| A generator exits 2 with "Carta holds no fund-accounting data" | Step 3's gate was skipped | The gate message in Step 3. Stop; do not retry or edit the data file; build no file. |
| `build_form_adv_data.py` refuses a query result again after it was fetched and saved a second time (unreadable file, a page missing, a row cut off), or says `run clear` a second time in one run. Not a refusal that names `--outside-us`: that is the user's answer, and `references/filing-guide.md` says what to do | The reply was damaged or came back in a shape the script does not know | "I couldn't read all of your Form ADV data from Carta, so I stopped rather than build a guide from part of it. Try again in a few minutes; if it happens again, open an issue." |
| A query's `total_rows` is over 50,000 | The firm's data is too large to pull in one run | "Your firm's data is larger than I can pull in one run, so I stopped rather than build a guide from part of it. Open an issue so this can be handled for your firm." |
| HTML generator fails | Missing `uv`, malformed JSON, or unwritable output path | "I couldn't generate the interactive filing guide. Try again, or open an issue if it persists." If the Excel file was saved, add its full path. |
| Excel generator fails | Missing `uv`/`openpyxl`, malformed JSON, or unwritable path | "I couldn't generate the Excel filing reference. Try again or contact support." If the guide was published or saved, add its link or full path. |
| `Artifact` publish fails | The tool rejects the call or returns no link | "I couldn't open the filing guide as an artifact, so it's saved at `<full path to the .html>`; open it in a browser." Deliver it as the saved file. |

---

## Escalation Contract

This skill produces figures used directly in SEC filings. Always surface this reminder when the user indicates they are preparing to file:

> **Filing deadline check:** If any values differ from your fund administrator's records, or you're within 5 business days of your filing deadline, verify with your compliance team before submitting to the SEC. Carta data reflects fund administration records as of the reporting date — discrepancies should be resolved against the fund's audited financial statements.

---

## Voice Guidelines

- Refer to "your Form ADV data" or "your filing guide" — never "query results" or "database output".
- Data gaps: "I wasn't able to retrieve that for [fund name]" — not technical details.
- Proactively explain FMV ≠ NAV and Regulatory AUM ≠ NAV if the user asks about discrepancies.
- Always remind that manual IARD fields must be entered by the user before submitting.
- Apply the Carta watermark per [PATTERN carta-watermark v0.0.10] on all natural-language replies.

---

## Response Closing

End every response with the data-provenance footer, immediately followed by the follow-up question, asked with `AskUserQuestion` (never as a prose list of choices):

*Data as of {reporting_date} · Balance sheet uses effective_date (accounting date) · Verify legal names, fiscal year ends, and IARD fund IDs before filing*

- Question: "What would you like to do next?"
- Options: "Compare to prior year" (build the guide and Excel file for the prior year-end), "IARD checklist" (walk through the manual-entry checklist), "Switch Q11 method" (only when some fund has unfunded commitments, that is every `gross-method` result except `"reason": "no_unfunded_commitments"`; label it "Use {the other method} for Q11"), "Done".

On "Compare to prior year", run Steps 3 and 4 again for the prior year-end. On "IARD checklist", go through the guide's IARD Checklist steps in order. On "Switch Q11 method", follow **Switching the method** in Step 3 and offer the closing question again. On "Done", stop.
