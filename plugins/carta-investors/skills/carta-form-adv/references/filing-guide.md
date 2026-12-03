# Form ADV — Interactive Filing Guide

After running Query 1, Query 2, Query 3, Query 4, Query 6, **Query 7 and Query 8** (Queries 1, 2 and 7 only when the adviser type is `era`) and, when it succeeded, the optional Query 9, saving each result, and once SKILL.md's no-ledger-data gate has passed and the domicile step has run (for a registered adviser, the user has said which open funds are organized outside the US), build both files. This is mandatory — the guide and the Excel file are the skill's deliverable, not a supplementary export.

Tell the user once at the start: *"Building your Form ADV interactive filing guide and Excel reference..."*

### Step 1 — Resolve the folder for the files

Both files go in `<WORKDIR>`, a folder the user can open. Never a temp directory: a Cowork host cannot see one, and its path differs per platform. Run each command below as its own Bash call, exactly as written:

1. `test -d "$HOME/mnt/outputs"` — succeeds in Cowork, where `mnt/outputs/` is the session's outputs folder, readable by the host too. `<WORKDIR>` is `$HOME/mnt/outputs/carta-form-adv`.
2. Otherwise `pwd`. `<WORKDIR>` is that directory plus `/carta-form-adv` — the user's working folder.

Write `<WORKDIR>` literally into the commands below (for the first case, `$HOME/mnt/outputs/carta-form-adv`, inside the double quotes so the shell expands it). The generators create the folder.

### Step 2 — Save the results and build the data file

A hand-copied row is a wrong row waiting to happen, and a result over about 200 KiB comes back cut short with only a header line saying so. So no row passes through your hands: you save each result exactly as the tool returned it and `build_form_adv_data.py` turns the saved files into the data file. `<DATA_DIR>` is `~/.cache/carta-form-adv/<reporting_date>`, one folder per reporting date so a prior-year run never mixes with this one. `SKILL.md` Step 3 empties it once, before Query 1, with `clear`, which also removes `prior_read.json` (the prior filing read). After a `run clear` restart, run the prior filing read again with the same command if there was one; that is the same read, not a second try.

**Save, one query at a time.** The SQL has no `LIMIT` or `OFFSET`; paging is the tool's `limit` and `offset` arguments. Call each query with `"limit": 10000` and `"format": "ndjson"`, then save the result of Queries 1, 2, 3, 4, 6, 7 and 8 for a registered adviser, or only Queries 1, 2 and 7 for an ERA (Query 5 is read from the reply, not saved):

- The reply names a file it saved (a large result): use that file as it is. Pass it to the script with `--q1`, `--q2`, `--q3`, `--q4`, `--q6`, `--q7`, `--q8` or `--q9` (the number of the query), on `check`, `build`, and `funds`, `domicile-names`, `names`, `own-funds` and `gross-method` too. Do not copy it. A reply that says the result "exceeds maximum allowed tokens" and was "saved to" a file is this normal saved-file reply, not an error: do not run the query again to shrink it.
- The reply is `Query returned no results.`: a valid result of zero rows (an empty Query 7 is common). `Write` it as it is to `<DATA_DIR>/q<N>.json`; `check` passes it and `build` reads it as no rows. Only an empty Query 1 stops the run.
- The reply came back inline: `Write` it, exactly as returned, to `<DATA_DIR>/q1.json` (`q2.json`, `q3.json`, `q4.json`, `q6.json`, `q7.json`, `q8.json`, `q9.json` for the others). Do not retype, shorten, reorder or reformat a row, and do not add a column to the SQL to force a saved file.
- The inline reply is too long to write out in one piece: run the query again with a smaller page, `"limit": 100` first, then `"offset": 100`, `"offset": 200`, and so on until a reply is complete, and `Write` the pages as `q<N>.part1.json`, `q<N>.part2.json`, …, in order.

**Size limit.** Every reply's header carries `total_rows`, the query's full row count. If it is over 50,000, stop as `SKILL.md` Error Handling says. This is one limit in rows for every path, so a smaller `limit` never changes it.

**Check each result before the next query.** `check` reads what you saved and says whether it is whole (it takes `--q<N> <file>` for a file the reply saved, like `build` below):

```bash
uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py check --dir <DATA_DIR> --query <N>
```

- Exit 0: the query is complete.
- Exit 3: the result was cut short. The message names the query and the `offset` of the first row not yet saved. Run that query again with `"offset"` set to it (same SQL, same `limit`), save the reply as the next page (`q<N>.part2.json`, then `q<N>.part3.json`), and run `check` again.
- Exit 2: the saved file is not usable and the message says why. Fetch that result again, save it again, and run `check` once more. If it still exits 2, stop as `SKILL.md` Error Handling says. When the message says `run clear`, run `clear` from `SKILL.md` Step 3 and start again from Query 1, once per run; that restart does not count as the one fetch again. If a `run clear` message comes again after that restart, stop as `SKILL.md` Error Handling says. If the message says `q1 has no rows`, Query 1 returned nothing: stop as `SKILL.md` Error Handling says for Query 1 with no rows.

Never edit a saved file to get past a check, and never build from a result that `check` refused.

**Build.** After every query you ran passes `check`. When the prior filing read has status `ok`, the read supplies the source, date and type, so pass `--prior-filing-read` and `--crd` and no other `--prior-filing-*` flag:

```bash
uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py build --dir <DATA_DIR> --firm-name "<firm display name>" --reporting-date <YYYY-MM-DD> --adviser-type <registered_or_era> --outside-us <answer> --gross-method <gross_method> [--gross-method-confirmed] --feeders <answer> --own-fund-lps <answer> --prior-filing-read <DATA_DIR>/prior_read.json --crd <crd> [--form-d-read <DATA_DIR>/form_d_read.json]
```

With no read (a source of `none`, or a read that was not `ok`), pass the `prior_filing` values SKILL.md Step 3 recorded instead:

```bash
uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/build_form_adv_data.py build --dir <DATA_DIR> --firm-name "<firm display name>" --reporting-date <YYYY-MM-DD> --adviser-type <registered_or_era> --outside-us <answer> --gross-method <gross_method> [--gross-method-confirmed] --prior-filing-source <sec_latest_user_or_none> --crd <crd> --prior-filing-date <YYYY-MM-DD> --prior-filing-type <annual_other_than_annual_or_other> --feeders <answer> --own-fund-lps <answer> [--form-d-read <DATA_DIR>/form_d_read.json]
```

`--adviser-type` is the `<adviser_type>` SKILL.md Step 3 recorded: `registered` or `era`. It defaults to `registered`. With `era` the script needs only Queries 1 and 2 (and reads Query 7 when it is saved, to take assets held through another fund of the firm out of Section 2.B) and leaves out `firm_aggregates`, `lp_nav_by_currency` and `lp_detail`.

In the second form, `--prior-filing-source`, `--crd`, `--prior-filing-date` and `--prior-filing-type` are the `prior_filing` values `SKILL.md` Step 3 recorded; leave out any it did not record. Their values and when the key is written are in the data file paragraph below.

`--gross-method` is the `<gross_method>` SKILL.md Step 3 picked: `gross_plus_uncalled` or `gross_only`. It defaults to `gross_plus_uncalled`, and a data file without `gross_method` is read as that too. Both files headline each fund's Q11 gross asset value by that method and show the other beside it; Item 5.F.(2) regulatory AUM is gross assets + unfunded commitments either way. The guide's Firm Overview has a "Q11 method" picker that starts on this method: picking one there marks that column as the user's answer, drops the "default method, verify" label, replaces the Q11 section's "Carta fills"/"Verify" badges with "You chose" (an exempt reporting adviser's combined §7.B.(1) section keeps its badges, which also cover Q13, Q14 and Q16), and builds the "Copy Q11 answers" text, all in the open page only (nothing is stored, and the Excel file is not changed). `--gross-method-confirmed` is passed only when the user chose the method (`SKILL.md` Step 3); the data file then has `gross_method_confirmed: true`, and without it both files add "default method, verify" to the headline Q11 header whenever some fund has unfunded commitments. To switch the method, re-run Steps 2 to 5 with the other `--gross-method` and `--gross-method-confirmed` (everything else as before, no query again): the build, both generators and the in-place artifact publish, so every file and link the user was given shows the confirmed method.

`--feeders` and `--own-fund-lps` carry the user's answer to the one own-funds question in `SKILL.md` Step 3: `suggested`, `data-only` or `none` (`--feeders` also takes fund numbers, which add those funds as funds that hold other funds of yours on top of what the warehouse link shows; an answer drops or confirms only the findings that rest on a name or amount match, except `none`, which takes nothing out). Leave both out when no question was asked (`ask: no`) or the user could not be asked: the build still takes the own funds out and marks the findings that rest on a name or amount match unconfirmed. `era` takes neither: an ERA with Query 7 saved has only the assets a fund holds through another fund of the firm, where the warehouse links the position, taken out of its Section 2.B figure, and no LP record is removed. With Queries 7 and 8 saved, the build corrects `funds` (adds `raum_excluded`, `raum_excluded_outside_us`, `role`, `role_source`, `own_fund_holds` and `own_fund_held_by` to the funds that need them, and `own_fund_lp_removed` and `q13_note` to a fund that lost LP records), `investor_demographics` (adds `own_fund_committed`, `own_fund_records` and `committed_before_removal`, the inputs of Q14), `firm_aggregates`, `lp_nav_by_currency` and `lp_detail`, and writes an `own_funds` block (before and after RAUM per currency, each fund's role, source and reason, each LP record left out, and `findings`: names that fit two funds and linked positions with no investor record found); without them no key is added and the build says so. Nothing is invented: Carta has no feeder or master field, and the fund-of-funds parent link the warehouse keeps elsewhere is not readable by this role.

**What an own fund takes out, in one place.** A fund that holds positions in other funds of the firm loses the value of those positions from regulatory AUM (`raum_excluded`), never more than its gross assets; its cash and unfunded commitments stay, and the fund stays in the filing, in Item 5.D's client count and in Item 5.F's accounts. Per currency the balance sheet adds: gross assets + unfunded commitments − held through your other funds = regulatory AUM, and the Own Funds sheet and the Firm Overview start from the same "before" figure. The roles are worded "Holds other funds of yours" and "Is held by another fund of yours" (`own_funds.ROLE_LABELS`). A fund the user names under `--feeders` that has no link loses its investments, not its cash or unfunded commitments.

`--form-d-read` is passed only when `form_d_lookup.py search` exited 0 (SKILL.md Step 3); the build then uses the Form D filings for the funds no other record settled. With `--prior-filing-read` (status ok) the build also uses the Q2 answers in last year's Form ADV, and with `q9.json` saved it reads Carta's two country columns.

`<answer>` for `--outside-us` is the user's reply from `SKILL.md` Step 3, and it covers only the funds `funds` asked about (a fund a filing or Carta record settled keeps its source unless its number is listed): `suggested` ("Use this split": the open funds keep their suggestion, stored as a suggestion), `none`, `all`, or the fund numbers in `fund_numbers_file` (the path `funds` prints: every fund, numbered the way `--outside-us` reads, which the question itself does not show; `1,4,7`); the last three are the user's own answer. Map a fund the user names to its number through that file only. For `era` the answer is `all`, `none` or fund numbers, given only when `funds --adviser-type era` asked, never `suggested`; leave `--outside-us` out for `era` when nothing was asked. For `registered`, leave it out only when the user could not be asked; every fund no record settled then keeps the suggestion, and both files mark it "Suggestion, not confirmed".

If `build` exits 2 naming `--outside-us`, the answer did not map to fund numbers: turn it into numbers from `fund_numbers_file` (expand ranges) or ask the domicile question again once (SKILL.md Step 3); if it still does not map, build without `--outside-us`.

It writes `<DATA_DIR>/form_adv_data.json` and prints its path and how many rows each block holds. Add `--q6 <file> <file>` (and so on for any query) to name the files of a query yourself, pages in order, when a reply saved a file for you. The script lowercases every column name and joins the pages. Query 1 must return rows. Queries 2, 3, 4 and 6 may be empty, because a firm can have no investors or no LP with NAV at that date: the script then writes the block as `{}` (Queries 2 and 3) or `[]` (Queries 4 and 6), and you never add it yourself. Query 3 never returns more than one row. It refuses to write the file while any result is incomplete or unreadable.

The data file has these keys. The script fills them from the queries; you do not write any of them:

```json
{
  "firm_name": "<firm display name>",
  "reporting_date": "<YYYY-MM-DD>",
  "funds": [ "<one object per row of Query 1, plus organized_outside_us (true or false), domicile_source (user, warehouse_incorporation, adv, formd, warehouse_domicile or hint), domicile_label (that source in words), and domicile_value and domicile_from (the state or country and the filing or record it came from) when a record gave one>" ],
  "investor_demographics": { "<fund_uuid>": "<the Query 2 row for that fund>" },
  "firm_aggregates": "<the one row of Query 3>",
  "lp_nav_by_currency": [ "<one object per row of Query 4: reporting_currency, total_lp_nav, us_lp_nav, non_us_lp_nav, no_country_lp_nav, pct_non_us_lp_nav>" ],
  "lp_detail": [ "<one object per row of Query 6: reporting_currency, partner_id, partner_name, partner_country, residency, firm_partner_country, firm_residency, lp_nav>" ],
  "own_funds": { "<written only when Queries 7 and 8 were saved (Query 7 for an ERA): detected, raum_by_currency (before, excluded, after), unconfirmed_funds, unconfirmed_lp_records, circular (funds that hold each other, left alone), findings (plain sentences for the user), funds (role, role_label, role_source, role_confirmed, basis_label, raum_excluded, raum_excluded_outside_us, reason), lp_records (with match and basis_label), lp_excluded_by_currency>": "..." },
  "adviser_type": "registered | era",
  "prior_filing": { "source": "sec_latest | user | none", "crd": "<CRD number or null>", "date": "<YYYY-MM-DD of the Form ADV or null>", "type": "annual | other_than_annual | other | null", "read": "<only with --prior-filing-read: the prior_filing.py read result>", "comparison": "<only with a read: Carta's values beside last year's>" },
  "gross_method": "gross_plus_uncalled | gross_only",
  "gross_method_confirmed": "true when the user chose the Q11 method, else false",
  "schedule_d_answers": { "by_fund": { "<fund_uuid>": "<rows for Q2, Q3, Q6, Q8, Q14, Q15, Q23, Q26>" }, "q14_by_fund": { "<fund_uuid>": "<Q14 once: value, display, status, source, note, extra_note>" }, "private_fund_assets": "<an ERA only: Section 2.B, one total per currency, with each row's uncalled_unknown count, flag and limit_line (the total against the 203(m) limit)>" },
  "pooled_positions": [ "<written when Query 7 was saved (with Query 8 for a registered adviser): one object per row of Query 7 with fund_uuid, issuer_name, position_value and fund_link; Q8(a) reads the issuer names>" ],
  "checks": { "warnings": "<one entry per warning: code, fund_uuid, fund_name, currency, headline, detail>", "composition": "<per fund and per currency: positions FMV against the ledger FMV, the gap, and what is held through the firm's own funds>" }
}
```

`schedule_d_answers` is written by `build_form_adv_data.py` (rules and wording in `schedule_d_answers.py`); do not write it. Each row has a `status` (`Verify`: a Carta value to check; `Manual`: Carta has none, and the `note` says why), an `id` (the question, such as `Q14` or `Q15.(b)`, which the guide keeps the user's edits under), a `prefill` (what the answer box starts with: the `display` of a Verify row that has a value that can be filed, empty for a Manual row, for a Q8.(a) Carta cannot answer yes or no, and for Q2 when no record named a state or country: its `display` then only says in the US or outside it and becomes Q2's `placeholder`; a state or country a record named is Q2's `display` and `prefill`), a `hint` (the one line the guide prints under the answer box: the `note` of a Verify row unless the row has its own shorter line (Q2, Q26.(a), Q26.(b)), empty for a Manual row unless the note tells the user what to enter) and a `placeholder` (what an empty box says), a `source` (`data`, `hint` or `user`) and the text both files show as it is. The Excel file reads `display` and `note`. Q14 is the share owned by the adviser and its related persons: the GP's commitments plus the commitments of LP records that are the firm's own funds, over the fund's commitments before those records were removed (`prior_filing.q14_figure` holds the arithmetic and `q14_by_fund` the words every file shows; other related persons are not identified). It is a dash when the fund has no commitments or every investor record was one of the firm's own funds, and Verify as a suggestion, not Carta data, when the GP holds NAV but has no commitment on record; Q15.(a) is the NAV share of investors Carta types as a fund of funds; Q26 names Carta only for a fund Carta marks as administered by it; Q2 is the state or country a record named, labelled by that record (`From last year's Form ADV`, `From the SEC Form D filing`, `From Carta's incorporation address`, `From Carta's fund terms`), or, when no record named one, the in-US or outside-US answer, labelled `You confirmed` (the user's own `none`, `all` or list of funds in `--outside-us`) or `Suggestion, not confirmed` (the suggestion, whether the user accepted it with `suggested` or was not asked). For an ERA, Q2 is Verify when a record named a state or country, or `You confirmed` for the funds the ERA question asked about, and Manual for every other fund. Q3, Q15.(b), Q23 and Q26.(c)-(f) are always manual: Carta holds no field for them. Q6 and Q8.(b) are Verify when the own-fund check found the fund holding, or held by, another fund of the firm, and manual otherwise. Section 2.B adds each fund's gross assets plus uncalled commitments within one currency, less what the fund holds through another fund of the firm when Query 7 ran (the row says how many funds were taken out); a fund with no uncalled-commitments figure adds its gross assets alone and the row says how many funds do.

`checks` is written by `build_form_adv_data.py` (rules and wording in `data_checks.py`); do not write it. The guide shows its warnings in one "Data checks" block on the Firm Overview tab, with a banner on the fund a warning belongs to, and the Excel file lists the same rows on the Data Checks sheet. The checks are: a fund value below zero (regulatory AUM, gross assets, other assets, NAV, LP NAV, GP NAV, total active FMV), a NAV of about zero for a fund with investors, a crypto-strategy fund with no digital assets, a fund with no data that still counts, LP records named like the firm (not flagged as related persons), the asset categories adding up to more than the total, and asset composition against the ledger. The composition check adds each fund's positions (Query 1 `total_active_fmv`) and the ledger FMV (cost plus unrealized gain or loss, `fair_market_value`) within one currency and warns for a fund whose positions are under 90% of the ledger value (`POSITIONS_VS_LEDGER_MIN`), naming the funds with the biggest gaps. Amounts stay in their fund's currency and are never added across currencies. A fund that holds positions in the firm's other funds gets the line "Includes X held through your own funds": Query 7 does not say which asset category those positions fall in, so they are labelled and not taken out of a category.

Query 1 counts each active position in one asset category, the first that applies: pooled vehicle, digital asset, option or warrant, exchange-traded, private equity (ownership interests and unflagged venture positions), then other alternatives. "Not in a category" is therefore zero and is never shown below zero.

Q8(a) answers per fund: a fund whose whole gross assets the own-fund check took out as held through another fund of the firm shows Verify ("check the form's feeder treatment"); a fund with Carta's fund-of-funds strategy code answers Yes; a fund with no gross assets is Manual; pooled holdings under 10% of gross assets answer No; at 10% or more it answers Yes only when the pooled holdings are issued by funds (the warehouse links the position to another fund of the firm, or the issuer's name reads like a fund: `data_checks.looks_like_fund`, L.P., LLC series, Fund, Partners, SPV and the like), otherwise Verify with a note, or Verify "not checked" when `pooled_positions` is absent.

`adviser_type` is `registered` or `era` (an exempt reporting adviser, who does not complete Item 5). A file without it is read as `registered`. `prior_filing` records where last year's Form ADV came from: `source` is `sec_latest` (the latest filing on the SEC's public adviser site, which shows no older ones), `user` (the user shared it) or `none`; `crd`, `date` (`YYYY-MM-DD`) and `type` (the filing's cover type: `annual`, `other_than_annual` or `other`) are filled when known, and `date` and `type` need source `sec_latest` or `user`. It is written when the build is given any of `--prior-filing-read`, `--prior-filing-source`, `--crd`, `--prior-filing-date` or `--prior-filing-type`, and a rebuild without them keeps the one already in the data file. A file without it means no lookup ran, and neither generator reads it. When it is there, the generators read only `prior_filing.comparison`. For `era` the guide and the Excel file drop the Item 5 content (regulatory AUM, 5.D, 5.F, 5.F.(3), asset composition) and show Schedule D §7.B.(1) per fund with Q11 (by `gross_method`: `total_gross_assets` + `unfunded_commitments` by default, or `total_gross_assets` alone, with the other beside it), Q13 (`total_beneficial_owners`), Q14 (`schedule_d_answers.q14_by_fund`, a dash when absent) and Q16 (`pct_non_us_lp_nav`); the three keys an ERA run does not fill are absent and are not read.

**Last year's filing.** `read` is the result of `prior_filing.py read`: `source` (`sec` or `client`, shown as `sec_latest` or `user` above), the cover's `filing_type` and `filing_date`, `funds` (each with `name`, the private fund ID `fund_id` (805-...), and Schedule D §7.B.(1) `q11` gross asset value in US dollars, `q13` beneficial owners, `q14`, `q15a` and `q16` in percent) and `yes_no`. `comparison` is built from it on every build, and holds the words both files show: `status_label` on each item, and `source_label`, `filing_label` (the filing's type and date) and `review_labels` (the statuses to review, every one except `same`) on the comparison, all written by `prior_filing.py` (`STATUS_LABELS`, `SOURCE_LABELS`, `TYPE_LABELS`). Each Carta fund is matched to a fund of last year's filing by private fund ID when its Query 1 row carries `private_fund_id` (Carta does not store the ID), otherwise by the same strict fund-name rule the firm lookup uses; a fund that matches two, or that two Carta funds match, is left unmatched. Per fund and item (Q11, Q13, Q14, Q15(a), Q16) it holds Carta's value, last year's value and a `status`: `same` (equal as filed: whole dollars, owners and percents), `changed`, `not_in_last_year` (the fund or the value is missing from last year's filing), `carry_forward` (Q15(a): Carta has no figure for the fund, so last year's answer is shown to confirm) or `not_comparable` (Carta has no figure, or the fund reports in a currency other than USD, which last year's Q11 is not comparable with). The guide shows it as the Last Year's Filing tab and the Excel file as the Last Year's Filing sheet; neither appears without a comparison. Yes/No items are not read. `read.yes_no.status` says why: `no_form_fields` (the PDF carries no form fields, so there is no checkbox state in it) or `not_read` (it carries form fields, but no Yes/No item is read from them); `message` tells the filer to enter them from last year's filing.

An empty block means the query found no rows; in a registered file only an absent key means the block is missing, and only then do the files warn (an ERA file leaves all three keys out and neither output warns). The script writes `{}` for an empty Query 2 or 3 and `[]` for an empty Query 4 or 6.

> **Fund domicile (Item 5.F.(3) and 5.C.(2)).** Both files start Item 5.F.(3) from "RAUM of funds organized outside the US": each fund's `regulatory_aum` where `organized_outside_us` is true, added within one reporting currency and never across currencies. Item 5.C.(2) is the funds organized outside the US out of all funds. `domicile_source` is `user` when the filer gave their own answer for the fund; `warehouse_incorporation`, `adv`, `formd` or `warehouse_domicile` when a record settled it (`schedule_d_answers.DOMICILE_PRECEDENCE` is the one list of sources, in the order the first record that names a place wins, and `fund_domicile.py` reads them); and `hint` when it is only the suggestion, including a suggestion the filer accepted with `suggested`. Both files warn about every `hint` fund and label it "Suggestion, not confirmed"; a fund a record settled shows where it came from ("From last year's Form ADV", "From the SEC Form D filing") with its state or country. The guess comes from `domicile_reasons` in `build_form_adv_data.py`, the last source: the fund's name, currency, legal structure and feeders found in the ledger. A fund with no `organized_outside_us` shows `—` for both figures. Carta does not mark feeders or funds that hold other funds of the same firm, so when Queries 7 and 8 were not saved both files say the figure may count some assets twice; when they were, the own-fund check has taken them out and both files point to the "Your own funds, counted once" section instead. In the 5.F.(3) figure an amount held through another fund leaves only when the fund it leaves and the fund that counts it are both organized outside the US (`raum_excluded_outside_us` on each fund, the part of `raum_excluded` held in funds also organized outside the US); an offshore feeder in a US master keeps its amount. The investor look-through below it (Query 4) is labelled "Investor look-through (Q16-style estimate)", the Schedule D Question 16 view per fund.

> **Currency.** Query 1 returns a `reporting_currency` column on every fund row; keep it in the `funds` array (the script keeps every column). Carta does not convert currencies, so both generators handle it the same way:
>
> - Every fund's amounts use that fund's own `reporting_currency`. The HTML guide formats them with the currency symbol; the Excel file prefixes the ISO code (`EUR 1,234,567`). A fund with no currency set shows a plain number.
> - Firm-level amounts (Item 5.F, balance sheet components, asset composition) are subtotals per currency. When every fund shares one currency there is one set. When funds report in more than one currency (a fund with no currency set counts as its own group), there is no grand total: each currency gets its own subtotal, with the mixed-currency note both files show.
> - Fund counts and LP record counts are not amounts and stay firm-wide.
> - Item 5.F.(3) RAUM of funds organized outside the US is one amount per currency. The investor look-through LP NAV comes from `lp_nav_by_currency` (Query 4), one row set per currency. `lp_nav_by_currency` is an array of `{reporting_currency, total_lp_nav, us_lp_nav, non_us_lp_nav, no_country_lp_nav, pct_non_us_lp_nav}`; a NULL `reporting_currency` stays NULL. `us_lp_nav`, `non_us_lp_nav` and the share count only LPs with a country on file, so the two shares add to 100%; `no_country_lp_nav` is the NAV of the LPs with none, shown on its own row and left out of both shares; when none has a country the share is NULL and both files show `—`, never 0%. If the key is missing, the NAV cells show `—` with a missing-block warning, and per-fund NAV is never summed across currencies. If the list is empty (no investor has NAV), the cells show `—` with a note saying so. The non-US share of LP NAV is one percentage per currency, and shares in different currencies cannot be combined without converting the amounts behind them. When the firm has more than one NAV row or more than one fund currency, both files label each NAV share with its currency, and the HTML checklist step for Item 5.F.(3) tells the user to convert before filing. The Excel Item 5.F.(3) table shows a single labelled share when there is one NAV row and points to the per-currency NAV table when there are several.

> **`lp_detail`** (Query 6) feeds the investor lists under the guide's Item 5.F.(3) tables (each US, non-US and no-country row opens to show who is in it) and the Excel file's Investor List tab. `residency` (per currency, as Query 4 groups the NAV) and `firm_residency` (across the firm, as Query 3 counts) are each `us`, `non_us` or `no_country`. The guide's count table lists each investor under its `firm_residency` and `firm_partner_country`; its NAV table and the Excel tab, which has one row per currency, use `residency`. If the key is missing, the rows are plain labels with no lists and the Excel file has no Investor List tab. If the list is empty, the rows are plain labels and the Investor List tab has no investors. It is not summed across currencies: an LP in funds of two currencies has one row per currency.

> **Fund type (Schedule D §7.B.(1) Q10).** `fund_type_classification` comes from Carta's strategy code, which is only a hint, so tell the filer to confirm Q10 themselves. A fund with no NAV and no journal entries has a null label and shows a dash in the guide and the Excel file.

> **Why `firm_aggregates` is required in a registered file:** The generators read firm-level LP record counts (Items 5.D, 5.F.(3)) directly from this block. Without the key, both generators fall back to summing per-fund counts, which double-counts any LP committed to multiple funds. An empty `{}` (Query 3 returned no rows) is not missing: the counts are 0. In a registered file, if the `firm_aggregates` key is absent, both files emit a visible "⚠ Counts may be inflated (LPs committed to multiple funds are double-counted)" banner.

### Step 3 — Generate the filing guide

```bash
uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/generate_form_adv_artifact.py --data <DATA_DIR>/form_adv_data.json --title "<FirmName> — Form ADV <Year>" --out "<WORKDIR>/FormADV_<FirmName>_<Year>.html"
```

In `<FirmName>` for the file name, replace spaces with underscores and drop other punctuation. The script prints the HTML file's absolute path; use that path from here on.

The HTML is one self-contained file: the data, styles and script are inline and it loads nothing from the network. Never edit it by hand; re-run the script.

In the guide each Schedule D 7.B.(1) answer, and each fund's Q11 amount, is a text box the user can change. A box starts with something that can be filed: a Verify row with a value starts with Carta's value (`prefill`), a Manual row starts empty, and Q2 starts with the state or country a record named, or empty (its placeholder says in the US or outside it) when no record named one, and a row says "Carta's answer", "Reviewed" (the user ticked "Looks right") or "You entered". "Copy my answers" copies the user's answers, not Carta's. Edits stay on the page while it is open, and a rebuild or reload starts again from Carta's values: tell the user so if they ask to keep them, and that saving them for the next build is not available yet. Do not offer a button for it.

### Step 4 — Generate the Excel filing reference

Run immediately after Step 3 (reuses the same JSON data file):

```bash
uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-form-adv/scripts/form_adv_excel_generator.py --data <DATA_DIR>/form_adv_data.json --title "<FirmName> — Form ADV <Year>" --out "<WORKDIR>/FormADV_<FirmName>_<Year>.xlsx"
```

It prints the Excel file's absolute path. An Excel workbook cannot be an artifact, so it is always delivered as this saved file.

### Step 5 — Deliver the filing guide

**With the `Artifact` tool** (loaded, or loaded with `ToolSearch` `select:Artifact` as `SKILL.md` Step 4 says): publish the HTML from Step 3 as an artifact. First look for an existing one:

```
Artifact({action: "list", scope: "mine"})
```

If an artifact titled `<FirmName> — Form ADV <Year>` is already published, keep its `url`. Then publish — one call either way, `url` being the only difference:

```
Artifact({
  file_path: "<absolute path Step 3 printed>",
  url: "<url from the list — omit entirely on a first publish>",
  title: "<FirmName> — Form ADV <Year>",
  description: "<FirmName> — Form ADV Part 1A filing guide as of <reporting_date>",
  favicon: "📋"
})
```

The data is baked into the page and it makes no calls to Carta, so the call carries no `capabilities`. Keep `title` and `favicon` the same on every re-run so the same artifact updates in place. Keep the `url` the publish returned for the acknowledgment.

If the publish fails, deliver the saved file as below and say so (see the `Artifact` publish row of Error Handling in `SKILL.md`).

**Without the `Artifact` tool**: the HTML saved in Step 3 is the deliverable. Keep its full path for the acknowledgment, and tell the user to open it in a browser and that File → Print → Save as PDF exports it.

### Step 6 — Keep the Excel path

Keep the full path Step 4 printed for the acknowledgment.

`SKILL.md` Step 5 sends the one acknowledgment, with the artifact link or the HTML path and the Excel path. Do not send a separate message for each file.
