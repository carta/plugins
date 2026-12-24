# Errors, edge cases, and what is deliberately not built


> Steps referenced here that are documented elsewhere: **Step 3** → [data-fetch.md](data-fetch.md).

Each entry below says **File** or **Don't file** — whether this failure also goes to Carta's
team via `fa:create:feedback`, per [report-feedback.md](report-feedback.md)'s contract. Filing
never changes how the failure is handled for the user; it only adds a report after that
response, following report-feedback.md's "Telling the user" section.

## Errors + edge cases

- **Don't file.** **Any script call (`manco_paths.py`, `build_manco_datadir.py`,
  `parse_budget_workbook.py`, `inspect_workbook.py`, `parse_coa_mapping.py`,
  `serve.py`) fails for an environment reason rather than a data reason** —
  a spawn error on the path (the install is stale or `${CLAUDE_PLUGIN_ROOT}`
  didn't resolve), a `uv` cache directory that isn't writable, a missing
  interpreter, anything that is about *where this is running*, not about the
  firm's data. **Retry once, silently — no text before or after the retry,
  whatever the fix turns out to be** (a corrected path, a writable cache
  directory, anything else) — but retry the *identical* command. Do not
  invent a workaround to try instead of a plain retry: no hardcoding a
  resolved or guessed absolute path in place of `${CLAUDE_PLUGIN_ROOT}`, no
  prefixing the command with your own `CLAUDE_PLUGIN_ROOT=<value>` (a bash
  prefix assignment like that doesn't even feed the `${CLAUDE_PLUGIN_ROOT}`
  expansion later in the same command — it only reaches the child process's
  environment — so it silently fails to fix anything while looking like it
  might), and no trying a second candidate path "just in case." Each of
  those is a fresh guess dressed up as a retry, not the one retry this
  contract allows. A retry that then succeeds is handled exactly as if it
  had succeeded the first time: same silence, same next step.

  If it fails the identical way twice, one narrow, non-guessed fallback
  applies before you give up — see [firm-resolution.md](firm-resolution.md)'s
  Gate 0 for the full mechanism (deriving `PLUGIN_ROOT` from the harness's
  own `Base directory for this skill:` line, never from anything else). If
  Gate 0 already resolved a `PLUGIN_ROOT` earlier in this session, reuse that
  same value here directly instead of retrying `${CLAUDE_PLUGIN_ROOT}` from
  scratch — don't repeat the whole retry-then-fallback sequence at every
  later script call. If a script call somehow hits this failure before Gate 0
  ever ran (it shouldn't — `detect-surface` always runs first), apply the
  identical procedure Gate 0 uses, in place, right there.

  Only once the fallback has also been tried (or the `Base directory for
  this skill:` line was never printed this invocation) is it worth a word,
  and even then say only what's actually wrong, in plain English, record
  `skill_failed` (SKILL.md), **and nothing else** — never the path it tried, the cache directory, the session
  or plugin-install directory, or the fact that a retry happened, never a
  list of possible fixes to pick from, and never `AskUserQuestion` to ask
  the user which workaround to try:
  *"This dashboard can't run one of its own scripts right now — try
  reinstalling or updating the carta-investors plugin, or re-running this
  skill."* That single line is the entire response. The reader can act on
  that; a plugin path or a cache-directory name is not theirs to fix, and
  which remediation to attempt is not a decision to hand them mid-run.
  Never file a bug report (`fa:create:feedback` or any other feedback call)
  for this — it's a local install problem specific to this one run, not
  something anyone reading a ticket later could act on, and the plain-English
  line above has already told the person in front of it everything they need.
- **Don't file.** **`uv` isn't installed, or the approved install fails** — this is a
  narrower case than the one above and doesn't share its fallback: see
  [firm-resolution.md](firm-resolution.md)'s Gate 0 prerequisite. Its
  install-approval question is asked at most once per run, and the user's
  answer is final: if it has already been asked, **don't ask it again** — on
  "Not now", the one-line reply is the whole response; stop. After "Install
  uv", retry the identical install command once if it fails. If it fails the same way twice — offline,
  a blocked download, no write access — that's the one case in this file
  where naming a fix is the honest answer rather than infrastructure trivia:
  say so in one plain-English line, pointing at
  https://docs.astral.sh/uv/getting-started/installation/, and stop. No
  plugin path, no cache directory, no further `AskUserQuestion` of any kind, and no `fa:create:feedback` — same reasoning as above.
- **File — `requestType: "bug"`.** **A Carta tool (`fa:*`, `dwh:*`) returns a validation or internal error outside the cases below** — a bad-argument rejection, an unexpected 5xx, a malformed response. These are developer-fixable, unlike a local install problem: file per [report-feedback.md](report-feedback.md), with the exact tool name, arguments, and error message in `context`/`flowSummary`, after handling the failure per that tool's own step (see [data-fetch.md](data-fetch.md) for Step 3's calls).
- **Don't file.** **A Carta tool returns 403/"not authorized" or a break-the-glass requirement** — this is an access decision about the user or firm, not a skill defect a developer could fix. Surface it in plain English and stop — unless Step 3's cached-actuals fallback ([data-fetch.md](data-fetch.md)) applies, which serves the data already on disk instead; don't route it to Fund Admin or anywhere else (see the plugin's own request-routing rules).
- **Don't file.** **Empty JE rows** — `build_manco_datadir.py` raises `No JE rows parsed from <raw>. Check the raw dumps.` when nothing at all was parsed from the raw dumps. Every ManCo has SOME journal entries by definition, so this is a claim worth checking before making. Step 3 already verifies context via `list_contexts` right before issuing its queries and fails fast on a mismatch (see `data-fetch.md`), so this shouldn't reach here on a normal run — but if it does anyway (Step 3 finished cleanly and the build still crashes this way), the same check applies again: confirm the MCP session's firm context is still the one Step 1 resolved before concluding anything. `dwh__execute__query` returns an empty result, with no error, when the session's active firm is not the firm whose UUID is in the SQL; `fa__list__budgets` takes `fund_uuid` as a parameter and keeps working, so a run can show budgets alongside zero journal entries and look like a data problem. Only once the context checks out: the ManCo probably isn't onboarded to Fund Admin. Surface that in plain English — this is an onboarding fact about the firm, not a skill defect, so no feedback call, even though it reaches you as a build crash exactly like the File-marked case below. `No JE rows on or before <as_of>` is a different exit; see the build-crash entry below.
- **File — `requestType: "feature_request"`.** **Query A, B or C hits its pagination cap (5 pages) with `total_rows` still uncovered** — see `data-fetch.md`. Don't fetch a 6th page. Tell the user the ledger is larger than the cap covers and stop; don't hand the partial pages to `build_manco_datadir.py` and let it fail — the honest failure happens here, before the build step. File a feature request per [report-feedback.md](report-feedback.md) (`source: "claude"`) naming the ledger size and the cap, after telling the user.
- **File — `requestType: "bug"`, except the `No JE rows parsed` exit above.** **`build_manco_datadir.py` fails** — read the stderr, quote the first line to the user, and stop there. Do not fabricate a datadir, and do not repair or work around the crash yourself: no hand-editing `budget-mapping.json`, no patching the raw fetched data, no editing the script or `app/src` to get past it. The one exception is the named re-fetch below — everything else about the crash is reported, not fixed in place. (This also catches a truncated `je-expense-page*.txt`, `je-income*.txt` or `fund-fees*.txt` pull that snuck past the cap above — its own `total_rows` guard raises with the row counts and page filename — and a `je-income.txt`/`fund-fees.txt` that `.fetched-at` says should exist but doesn't: Step 3's save call for it never ran, so the build refuses rather than show $0 as if it were a genuine result. Re-run Step 3 for the named file(s), don't retry the build as-is, and don't patch anything else to compensate. It likewise catches a `budget-*.json` that holds no budgets list: delete the named file so `needs_fetch` lists it, then re-run Step 3.) **This includes `No JE rows on or before <as_of>`** — unlike `No JE rows parsed` above, that exit only fires after real rows were parsed, so the ManCo is plainly onboarded and the firm context was right; every row is simply dated after `--as-of`, which this skill itself computed (`manco_paths.py resolve`'s `as_of`, or its `raw_as_of` when Step 3 fell back to the cached actuals) — a mismatch there is a skill defect, not a fact about the firm, so file it with the stderr and the `--as-of` value used in `flowSummary`. For every crash, once the user has the quoted error, file per [report-feedback.md](report-feedback.md) with the stderr in `flowSummary` — unless the named re-fetch above resolves it, in which case there's nothing to report.
- **Don't file.** **Port range exhausted** — tell the user which processes hold 8787–8797, stop. Do not kill anything.
- **Don't file.** **Cache is fresh but the user asked to see a different firm** — cache dirs are per-(firm, manco) so this shouldn't happen. If it somehow does, always trust the freshly resolved firm/manco.
- **File — `requestType: "bug"`.** **`.token` missing after serve.py launches** — read `<dashboard_dir>/serve.log` and surface the first error line in plain English, then file per [report-feedback.md](report-feedback.md) with that line in `flowSummary`.
- **File — `requestType: "bug"`.** **`parse_budget_workbook.py` can't read the sheet** (exit 4, `error: adapter <shape> failed: <reason>` — bad sheet name, wrong shape) — quote the first line to the user, stop. Do NOT fabricate a `budget.json` or fall through to `fa:list:budgets` silently — a stale/wrong workbook would produce wrong numbers the user can't tell are wrong. File per [report-feedback.md](report-feedback.md) with the adapter name and error in `flowSummary`.
- **Don't file.** **`parse_budget_workbook.py` refuses its own output** (exit 5, `error: parse-credibility gate refused this parse:`) — a different failure and a different response. The sheet was read; the result doesn't hold together (all-zero lines, a stated total that doesn't tie to the rows beneath it, implausibly few rows read, or an implausible magnitude — a line over 1,000,000,000 in the workbook's own currency, or opex more than 20x income). Nothing was written. Do not stop and do not carry on to the next tab: the operator usually holds the missing piece — which year is real, where their budget ends — and one answer fixes it. Work it through per [budget-workbook.md](budget-workbook.md)'s 2.75b-iii, quoting the figures rather than the check name, and record the answer in `.workbook-ref.json` so the same refusal doesn't return next run. Never pass `--skip-validation` on the user's behalf. This is the credibility gate doing its job against an ambiguous workbook, not a defect — it resolves through the conversation above, so no feedback call.
- **Don't file.** **`.workbook-ref.json` points at a file that no longer exists, and a re-parse was actually needed** (an explicit ask, or the cached parse itself is broken — see [budget-workbook.md](budget-workbook.md)'s 2.75a) — try 2.75a-0's rename search first. Only when that finds nothing: remove the stale ref, one-line note to the user (*"Prior workbook not found at `<path>`; falling back to Carta budget. Pass `--budget-workbook <new_path>` next time."*), continue with no `budget.json`. **A workbook merely missing from disk, with a valid parsed budget already sitting in `<dashboard_dir>`, is not this case** — resurfacing a dashboard reuses that cached parse silently and never checks whether the source file is still there; only an actual re-parse does.


## Not clickable in the beta (deferred)

- In-app firm/ManCo switcher — for now, users close the tab and re-invoke `/carta-manco-reporting` for a different firm.
- Refresh button in-dashboard — for now, re-invoke `/carta-manco-reporting <firm> refresh` to force a fresh fetch.
- In-app workbook upload button (POST to serve.py) — Phase 3. For now the workbook is supplied in the chat: dragged in, pasted as a path, or passed as `--budget-workbook <path>`.
- Further shape adapters — multi-year quarterly time-series, and monthly sheets with per-fund or per-portfolio-company row groups (the single-entity, no-department-axis monthly case is now handled by `monthly-crosstab` — see `shapes/monthly_crosstab.py`, not yet validated against a real customer workbook).
- Category-level Carta-GL rollup for combined workbook categories (e.g. "Payroll Taxes (Employer) + Workers Comp" as a single mapped bucket). v1 handles the dept-alias + multi-GL cases; combined-category rollup is a follow-up.
- Deriving a department/reporting-tag correspondence from the firm's own Carta data with no supplied mapping. GL-account matching by name is native now — a mapping tab detected in the workbook (`inspect_workbook.py`'s content-based `coa-mapping` detection — any pairing of Carta's GL code or account name against the firm's own code, category words, tag, sub-account, or vendor), the workbook's own formulas, and a line's own stated GL code are all combined before Step 4.7 asks about what's left (see [budget-workbook.md](budget-workbook.md)'s 2.75e and [budget-unresolved.md](budget-unresolved.md)'s Step 4.6). Department names remain the harder half without a mapping tab or file: a workbook heading and its Carta tag often share nothing lexically, so a firm with neither still gets asked about department/tag correspondence rather than a guess.
- Scenario modeling — Phase 2.
- A post-build window-adjustment control on the `by-line-item` (outline) Budget vs Actuals view. `by-account` and `by-tag-crosstab` both have one — `BudgetPeriodControls`'s live range picker, and the "Compare through today instead" toggle, respectively (see [budget-workbook.md](budget-workbook.md)'s 2.75b-i) — the outline view still has neither.
- Formula-derived mapping evidence (`scripts/shapes/formula_infer.py`) resolves a `SUM`/plain-reference formula (same-sheet or cross-sheet) against a referenced row's GL identity, and a `SUMIF`/`SUMIFS` against a literal GL code, but only once the referenced row's own identity has settled — `tag_crosstab.py` and `pnl_outline.py` capture the raw formula at parse time (`source_formula`/`row_ix`); `manco_gl_matching.py`'s `resolve_formula_gl_evidence()` does the actual resolution afterward, once autolink/native-code/mapping-file passes have run. A referenced row still left with no GL identity of its own (typically because it lives on a sheet this build never parsed as a budget) gets one further, optional try: `resolve_formula_gl_evidence()` reads that row's own raw label straight off `.workbook-ref.json`'s source workbook — one column left of the referenced cell, the label convention this plugin's own shapes already assume — and matches it against Carta's chart of accounts, only ever on an unambiguous single match (`_label_gl_codes_if_unambiguous`, reusing `suggest_gl_accounts`'s existing name-matching). A row that still resolves neither way (no autolink, no mapping, no native code, no unambiguous label) drops out of the union rather than blocking it — the same "propose what's real, ask about the rest" rule as everywhere else in Step 4.7. `monthly_crosstab.py` doesn't capture `source_formula` at all yet. A `SUMIF`/`SUMIFS` criteria that is itself a cell reference (rather than a literal) stays unresolved — this pass reads already-parsed budget JSON, not the live workbook, so there's no cell to read a criteria value from (the raw-label fallback above is specific to summed rows, not `SUMIF`/`SUMIFS` criteria). A `SUMIF`/`SUMIFS` whose criteria matches on a row's own *label* rather than a GL code (common in the wild — a workbook computing its own Actual by summing a ledger export filtered on the row's own category name) is not mapping evidence at all and is correctly left alone: the label is exactly what name-matching already tries, and the formula adds no signal beyond it.
