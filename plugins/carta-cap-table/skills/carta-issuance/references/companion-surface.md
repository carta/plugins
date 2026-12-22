# The issuance run

Every run follows this file and [engine.md](engine.md) for all nine types ([SKILL.md](../SKILL.md#the-run)).
Carta's issuance page (Overview + set tabs: values, sources, check, **Review and issue**) is read-only (edit via chat or Drafts) and shows only as [the issuance app](#the-issuance-app).
Never open or link a Carta URL. [Hard rules](../SKILL.md#hard-rules) bind.

## What Carta returns

No `companion` key in `issuance_init` ends the run, also with no app host ([§ 3](#3-start) step 3).
With one, it and the fields on draft-set results are data this file acts on.

| Field | Where | Use |
|---|---|---|
| `companion.issuance_url` | `issuance_init` | Page URL (sent only with `companion.issuance_app`). Never open it |
| `companion.issuance_app` | `issuance_init` | the page is [the issuance app](#the-issuance-app) |
| `field_spec` | `issuance_init` (`include_bootstrap: true`) | `issuable_field_manifest` result: gaps ([§ 5](#5-build-the-draft-set)), choices ([§ 6](#6-ask-whats-missing-once)), optional columns ([§ 8](#optional-columns)) |
| `revision` | draft set results | Revision shown on the page |
| `companion_url` | `issuance_init`, `issuance_companion`, draft set results | Page URL; never open or post it |
| `dropped` | `draft_set_sources` results | Unstored cells + key to use ([§ 11](#11-when-a-command-is-refused)) |
| `next_step` | `issuance_init`, `issuance_companion`, `list:draft_sets`, `list:drafts`, first `draft_set_id` result, first `draft_set_sources` after it, `draft_set_companion` reads (§ 5 step 6, existing set), `need_input` card result | Carta's steps to show the page beside the chat (record sources, render app, or note app already shows set). Do them exactly, once, before replying. On a card result, include its lines in [The reply](#the-reply) part 2 (the card saves its own answers, and no turn follows its last Save). Skip when app already shows those sets, or on `issuance_init` when resuming a named set |
| `how_to_reply` | `issuance_companion`, draft set results | With `companion.issuance_app`: follow it. Without: follow this file |
| `instructions`, `how_to_open` | `issuance_init`, `issuance_companion`, draft set results | Reference text; follow this file |

## 1. Tools

**First rule: save what you know, record its sources, then ask.** True on every host, even with no app or 100 rows.

A tool in your tools is loaded, whatever a `ToolSearch` returns: Carta loads `view_remote_inline` and
`view_remote_panel` up front. Rule out a host only when its tool is not loaded after a `ToolSearch`
named it: if none did, first load the unnamed host tools in one `ToolSearch`.

- **App host**: `issuance_init` returned `companion.issuance_app`. This host renders apps: never guess otherwise from surface/session; only here does [the issuance app](#the-issuance-app) show.
- **Card host**: every host (Claude Desktop, claude.ai, Claude Code). Put every item in the card; never guess otherwise. Ask in chat only if `view_remote_inline` is not loaded after a `ToolSearch` named it, Carta refused the card call, or the user says it didn't show.

Call Carta commands as `call_tool(name="cap_table__mutate__prepare_drafts", arguments={...})`,
with `__` for each `:`. For this run: no `search_tools`, no `welcome`. Use at most 5 Carta
calls before the first wait, and 3 more for each further type in the run. Source, filing and
`company_profile` calls never count, nor check calls over 25 rows, nor the read of
[§ 5](#5-build-the-draft-set) step 6.

## 2. Per-type values

The steps below say "the type's" where these differ.

| | `certificate` | `option_grant` | `piu` |
|---|---|---|---|
| Account gate | none | stop if no live option plan ([engine.md](engine.md#account-setup-gate-option-grant-and-piu)) | PIU rows of same gate; `prefix` = unit class; set `option_plan` only if named; never send `equity_plan_id` |
| `company_setup` picks | share class, legend, vesting template | 409A, plan, vesting template, document set | unit class, plan, vesting template, acceleration, document set |
| Summary adds | price + source, share class room, capital-interest corresponding interest ([certificate-fields.md](certificate-fields.md#corresponding-interest-capital-interests)) | exercise price + 409A, pool room | threshold, plan/unit-class room, corresponding interest ([piu-fields.md](piu-fields.md#what-to-say-about-a-corresponding-interest)) |
| `set_label` | `Certificates #<draft_set_id>` | `Options #<draft_set_id>` | `PIUs #<draft_set_id>` |
| `cap_table:list:securities` `type` | `certificate` | `option` | `piu` |
| Library `document_type` | `Stock Purchase Agreement`, `Board Consent`, `Equity Agreement` | `Option Agreement`, `Board Consent`, `Equity Plan` | `PIU Award Agreement`, `Board Consent`, `Equity Plan` |
| Never recommend (+ jurisdiction/exemption, which person, which company) | preferred share class, valuation-based price | share class, valuation-based price | unit class, plan, threshold value |

A value a board consent approves overrides the *Never recommend* row: a `documents_disagree`
item recommends it for every field ([the card](#the-card)).

A file that is not the type's agreement form, a board consent or an equity plan, such as an offer
letter, an advisor agreement or a grant list, is filed as `Document`.

**The company's name for the type.** When `cap_table:get:draft_set_companion` returns `type_name`
([§ 5](#5-build-the-draft-set) step 6), **write only its `singular`/`plural` for the type in every
later card and reply: never the generic name (`CBUs`) — do not repeat what the user typed, and do
not add it in brackets** ("phantom equities", never "phantom equities (CBUs)"). It
overrides `set_label`: capitalized `plural` + ` #<draft_set_id>` (`Profits interests #412`). Never
define the type by another name; when `is_custom` is true, don't define it. Without `type_name`, use the table above.

For `convertible_note`, `rsa`, `warrant`, `rsu`, `sar` and `cbu`, also read
[other-types.md](other-types.md): its columns add to this table, its
§ No block yet comes before [§ 5](#5-build-the-draft-set) saves a note or warrant set, and its
§ Close replaces the per-type Closing template of
[issue-and-close.md](issue-and-close.md).

## 3. Start

1. `list_accounts(search="<company name>")`.
2. `cap_table:get:issuance_init` with `corporation_id`, `security_type`, `stakeholder_names`,
   `include_bootstrap: true`, `include_instructions: false` (this file is the run) and
   `issue_date` only when the user named a date other than today
   ([engine.md § Voice & defaults](engine.md#voice--defaults)). In the same message, once per run,
   `cap_table:get:company_profile` with `corporation_id`: its `country` and `legal_name`; and,
   when the user gave document files (not an image or a message) with no `file_id`, one
   `cap_table:mutate:upload_url` with their names in `filenames` (8 a call), for
   [§ 5](#5-build-the-draft-set) step 4. A file you then do not file changes nothing.
3. **No `companion` key in the `issuance_init` result → stop**: the type goes to the Drafts UI, as
   [SKILL.md](../SKILL.md)'s out-of-scope rule says. Save nothing, and stop.
4. Apply the type's account gate.

Don't repeat a call whose result brought you here.

## 4. The page

On an app host, show [the issuance app](#the-issuance-app) as that section says. Without an app
host, run everything in chat.

## 5. Build the draft set

**Before any save, `issuance_init` must have returned `companion`** ([§ 3](#3-start) step 3).

**Check the company each document names** before any save using it (new set, existing set, multi-type,
or later-turn document). Any document (file, email/attachment, cloud file, upload, or pasted text)
naming the issuing company must match `knowns_seed.corporation_name` ignoring case, punctuation, and
suffixes (Inc., LLC, Ltd., GmbH). Spreadsheets or documents naming no company need no check. On
mismatch, ask one `AskUserQuestion` for all mismatched documents at once with two unrecommended
options: `Use it anyway`, then `Stop` (*"SPA – Northwind.pdf names Northwind Labs, Inc., not Acme
Inc. Do you want to use it anyway?"*). `Stop` saves nothing; ask for the right file.

When the user names a saved draft set of this type, or gives files (rows pasted in the chat
count) and names none, first find it as [An existing draft set](#an-existing-draft-set) step 1 says. A set it finds is not built
again: follow that section in place of this one.

**Before the first save, ask only these**: the company check above, for one option grant
conflicts in chat, guided answers or a spreadsheet, invalid inputs or ambiguous recipients
(engine.md § Phase 1), other Phase 1 parsing questions, a gate or warning engine.md § Phase 0.5 or the type's fields file asks before
the first save, the certificate plan question
([certificate-fields.md § Under an equity plan](certificate-fields.md#under-an-equity-plan)), the currency when no source gives it,
and a note or warrant block ([other-types.md](other-types.md)). Put them in one
`AskUserQuestion` when you can. Each other question is a card item after the save
([§ 6](#6-ask-whats-missing-once)). Check no other value before the save, such as an ISO for a consultant: its
check error is a card item ([hard rule 4](../SKILL.md#hard-rules)).

Once each:

1. Resolve every row from the files and prompt, as [engine.md § Phase 1](engine.md) does.
   **Fill each value in this order**, and never wait for one: first the files or the prompt;
   then the company's data or habit that Carta gives (an `issuance_init` section, its
   `issuance_defaults` and `knowns_seed`, `draft_set_init.lastThresholds` and the
   `company_profile` read); then the type's market default, as this file or the type's reference
   names it. Each value that the company or the market default gives gets an
   [*I assumed*](#the-reply) line. Leave a cell empty only when no source gives it or
   [a guardrail](#what-the-fill-order-never-fills) covers the field. A new holder whose name
   ends in Trust, LLC, LP, Inc., Corp., Ltd or Fund, or whom a document names as an entity,
   takes `stakeholder_kind` `ORGANIZATION` (*Non-individual*).
   **Each row's values come from the documents that name its holder.** A board consent's date,
   price and vesting go only on the rows it lists, and an offer letter or an agreement gives
   values only to the person it is addressed to. A row no consent lists takes no
   `board_approval_date` from another consent: it follows its type's board approval rule
   ([option-grant-fields.md § Board approval resolution](option-grant-fields.md#board-approval-resolution)
   for an option grant). A clause that gives a value by reference,
   such as "per offer letter", "the recipient's start date" or "the effective date of the advisor
   agreement", takes it from the document it names for that holder, and the cell's source is a
   document source on that file, quoting the words that hold the date there. A date a document gives with no year
   ("November 9") takes the year that puts it nearest that document's own date (a consent's
   effective date, a letter's date). Ask nothing:
   save it as that document's source, its `quote` the words as written and a `note` saying where
   the year came from, with an [*I assumed* line](#i-assumed-lines).
   An `issue_date` no file or the prompt gives is never asked. On a row whose
   `board_approval_date` the files or the prompt give, it is that date, with the source
   `{kind: "company_setup", label: "Board approval date"}`, or
   `{kind: "default_used", label: "Board approval date"}` when the set is built from documents,
   with no `basis`. With no approval date it is
   `knowns_seed.today_iso` (none on an option grant pending board approval), with the source
   `{kind: "company_setup", basis: "today"}`, or `{kind: "default_used", basis: "today"}` when
   the set is built from documents. A value engine.md § Phase 1 pushes back on,
   such as a non-ZEPO `0` exercise price, goes back to the user before any save, on every host:
   one `AskUserQuestion` that offers no value of your own. Save nothing until it is valid.
   Each field that `field_spec`, or one of its
   `conditionalRules`, requires for the row, not `hidden`, with no `default_value` and no
   value the fill order gives, is a `needs_input` cell; so is the vesting schedule when nothing gives it, except
   when `issuance_defaults.default_vesting_template` is set: save that
   template as a `company_setup` pick with `label` `Most used at your company` (its `source`
   `most_used`) or `The most common schedule` (`common`). A schedule a file or the prompt gives
   always wins over it. Vesting terms that a file, an image or the prompt states give the schedule, also
   when they leave out its length, cliff or cadence: resolve them as
   [new-vesting-schedule.md](new-vesting-schedule.md) says, also when a template seems to match,
   never with this default.
   A PIU's `threshold_value` that no file or the prompt gives is a `needs_input` cell, a
   [§ 6](#6-ask-whats-missing-once) item as [the card](#the-card)'s threshold row says; with
   neither value nor type given, the type comes from `draft_set_init.lastThresholds`
   ([piu-fields.md § Threshold value and type](piu-fields.md#threshold-value-and-type)).
   No other field is a gap, except one the type's own reference names (a debt note's maturity
   date): with no given value, leave it out and Carta's default stands (an option grant:
   [option-grant-fields.md § Board approval resolution](option-grant-fields.md#board-approval-resolution)).
   `field_spec` comes from the § 3 `issuance_init` call: make no
   `cap_table:get:issuable_field_manifest` call.
   The save's check finds missing required fields first, and the fields below only on a later
   save, so a gap you miss here comes back as a second card. Before the save, find each of these
   in `field_spec` by name, for each row:
   - `document_set_id`, `legend_id`: when `required`, the one the files or prompt name, else the
     only one in its `issuance_init` section (`document_sets`, `legends`) as a `company_setup`
     pick, else for `legend_id` the legend [certificate-fields.md § Legend resolution](certificate-fields.md#legend-resolution-certificate)
     picks with no ask, as a `company_setup` pick with `label` `Default legend` (`<class> legend`
     when the class name picks it), else a `needs_input` cell. A `document_set_id` item
     recommends the newest set, the one with the highest `id`. `document_set_id` with
     `document_sets` `count` 0: leave it unset
     ([engine.md](engine.md#account-setup-gate-option-grant-and-piu)); never a `needs_input` cell
     or a card item.
   - `rule_144_date` on a certificate or an RSA: when `required` and no file or the prompt gives
     it, the row's issue date at a US company, with an *I assumed* line, else a `needs_input`
     cell.
   - `currency`, on a row the type's fields file or `so_type` autofill gives `USD` (a
     certificate, a PIU, an `ISO`, `NSO` or `INTL` grant): the currency the files or prompt give,
     else `knowns_seed.currency`, else the currency of the `company_profile` `country` (`USD` for
     `USA`, `CAD` for `CAN`), with an *I assumed* line. Ask only when neither is known (no
     `knowns_seed.currency` and the read failed): once for the run, before the save, in the same
     `AskUserQuestion` as any other question before it: "Are these <securities> in USD or
     another currency?", `USD` and `Another currency` as options, neither recommended; on
     `Another currency`, ask which currency in one more question and use the code given (such
     as `CAD`). The answer is the `currency` of every such row, with an `added_by_you` source.
   - `exemption` on a certificate: its `default_value` when it has one, as for a PIU; when
     `required` with no `default_value`, from each row's share class and holder's relationship, as [certificate-fields.md § Exemption](certificate-fields.md#exemption) says.
   - Each field, not `hidden`, with no `default_value` and no given value, whose
     `conditionalRules` `when` reads a `needs_input` cell, such as `vesting_start_date`
     (`vesting_template`) and `rule_144_difference_reason` (`rule_144_date`): a
     [§ 6](#6-ask-whats-missing-once) item of its own in the same card, after that cell's item.
     Never fold it into the other item's `body`. Its own `body` says when Carta needs it. Record
     no source for it: the other answer decides if it is a gap.
2. **Check each row's dates** before the save. For every row and each date cell
   (`board_approval_date`, `issue_date`, `vesting_start_date`, and the date
   `grant_expiration_date` is counted from), name the document that names this holder and gives
   that date, or the fill-order default it came from. A date taken from a template, from another
   holder's document or from a document that does not name this holder is wrong: fix it as
   step 1 says before the save.
3. Before the save, check each row once more against step 1's list. Up to 25 rows,
   `cap_table:mutate:prepare_drafts` with the rows in `drafts` and no `draft_set_id`. Over 25:
   one `cap_table:mutate:save_drafts` with every row and no `draft_set_id`, never `is_bulk_import` (it returns no
   `draft_pk`), then `cap_table:mutate:validate_drafts`. Keep `draft_set_id`, each row's
   `draft_pk` and the `revision`.
4. `cap_table:mutate:draft_set_sources`: record a source for every set value, and a `needs_input` source for each step 1 `needs_input` cell, in 50-row batches (1–50, 51–100, …) on every host, even with no app (never skip, and never end the turn before it). Each call has:
   - `files: {<key>: {...}}`: each source file for those rows (including files naming other people), plus every upload in the first call (cited or not).
   - `shared.row_columns: [<column or save key>, …]`: columns covered by each row's single `source` quote (table row, letter's equity sentence, or chat line).
   - `rows: [{draft_pk, source, fields}]`: `source` quotes those words (sent only with `shared.row_columns`, even without `shared.fields`); `fields` (`{<key>: source}`) holds per-cell sources with their own quotes.
   - `shared.fields` (`{<key>: source}`): never a date; **only on the first call with non-empty `rows`** (applies to every row of the set, including later batches; never `needs_input`; never a fallback overridden by `fields` — omit anything differing on even one row). Never send `shared.fields` on any other call. On `shared_not_applied`, resend only those cells in each row's `fields` from that holder's document; never send again a cell that has its own source. Each row's dates go in its own `fields` in every batch, even when all rows share one: `board_approval_date` cites the consent that lists the holder, `vesting_start_date` the file step 2 named, and an `issue_date` from the approval date is `{kind: "default_used", label: "Board approval date"}`, never `basis: "today"`. Disagreed values go in the row's `fields` with `alternatives` even if listed in `shared.row_columns`.
   - **Filing source files**: each call also files each source file in the company's library, for
     the page. Each `files` entry is `{name, document_type, …}`: its file name, its type (one of the
     type's [§ 2](#2-per-type-values) Library `document_type` values, else `Document`), and one of these:
     - A file with a `file_id`: `file_id`.
     - Every other file, before the rows: take [§ 3](#3-start)'s `upload_url` result (else one
       `cap_table:mutate:upload_url` now, with every such file's name in `filenames`, 8 a call). In
       the same message as the step 3 save, one Bash command that runs each `uploads` entry's
       `upload_command`, with the file's path in place of `<path>`, and prints each status. A file
       with no `upload_command`, or whose status is not `204`, goes to its entry's `url`, `fields`
       first:
       `curl -sS -o /dev/null -w '%{http_code}\n' --form-string '<field>=<value>' --form-string 'Content-Type=<file type>' -F 'file=@<path>' '<url>'`.
       The first rows call sends each file S3 answered `204` for, with `file_key`, its `uploads`
       entry's `key`: every such file, even one no row cites. Its result's `filed` gives the
       `file_id` later calls send.
     - A file whose upload was not `204`, under 10 KB (`wc -c < <path>` prints below `10240`):
       before the rows, a `draft_set_sources` call of its own with only that entry in `files`:
       `file_content_base64` the whole output of `base64 < <path> | tr -d '\n'` pasted unchanged,
       never retyped or shortened, and `sha256` from `shasum -a 256 <path>`. One file's bytes per
       call (more come through cut). Its result's `filed` gives the `file_id` later calls send.
     - A file neither way can file (no command reads it, or its upload is not `204` and it is 10 KB
       or more) has `{name}` alone ([§ 10](#10-follow-through) names it). Follow
       `upload_url`'s `post_blocked` only for such a file.
     - A `not_filed` file is sent again, up to twice, as its `reason` says: a `reason` that says to
       POST the file again means POST it to its `url` again and send the same `file_key`, never its
       bytes in `file_content_base64`.
     - A message read from a connector (an email, a Slack message, a Google Doc) is
       `{name, file_kind: "message"}`, named by its subject (a Slack message: its channel and date,
       such as `#hiring, Nov 12`; a file: its title), and an image is `{name, file_kind: "image"}`:
       never filed, and never named as not filed (the page opens only a PDF). Each value either
       gives is a document source with page `1` and its exact words as the `quote`.
     - A set read from a mailbox or cloud storage sends `intake` on each call that records sources:
       `kind` `email` or `drive` (none for Slack), `label` where it came from (*"Ana Silva's
       email"*, *"Google Drive"*) and `file_count`, the messages and files read.
   - **Source shapes** (omit empty keys; gaps with no Drafts column are asked in chat with no source; pasted rows use `added_by_you` with the row's line as `note`):
     - `document`: `{file: <key>, page, quote}` on the cell itself, never under a `document` key (plus `alternatives: [{file, page, quote, value}]` on disagreement). `quote` must be exact verbatim text from the page (never a summary; omitted quotes are refused).
     - `company_setup`: `{kind, label|basis, note}` — `issuance_init`/`field_spec` picks; `label: "Stakeholder record"` on matched holder's `name`/`email`/`stakeholderKind`/`issueDateRelationship` (never `stakeholder_id`); or cross-cell fills when not built from documents (e.g. `label: "Board approval date"`).
     - `default_used`: `{kind, label|basis, note}` — built from documents, none gives value, filled by Carta or another cell. For `default_used` or Carta-filled `company_setup`, send `basis` instead of `label` when applicable: `today`, `409a` (`basis_date`), `valuation` (`basis_date`, `basis_name`), `most_used`, `plan`, `company_default`, `note_block` (`basis_name`), `warrant_block` (`basis_name`); otherwise `label`.
     - `added_by_you`: user's chat words in `note` (≤ 200 chars, no extra chat text).
     - `needs_input`: a missing value the set needs before it can issue (never a pending board
       approval, unless `field_spec` requires its date), with `note` explaining why.
5. Put each one-holder file on its holder's draft: a filed file that names only one holder,
   signed or not (an offer letter, an advisor agreement, one holder's option agreement). The issue
   copies it into the security's Additional documents, which the company and the holder see. Never
   a file that names several holders (a grant list, an Exhibit A, one PDF of several letters), so
   no holder sees another's terms, and never a board consent. Send one
   `cap_table:mutate:draft_set_attachments` call with `rows: [{draft_pk, file_ids}]`: each such
   file's `file_id` from `filed`, on its holder's rows. Send it after the sources
   call, and the same call again after each later save that sends `document_set_id`, the card's
   included, and after a Documents change `edited_in_drafts` reports: that save can replace the
   draft's files with the document set's. A refused call
   changes nothing: carry on, and [§ 10](#10-follow-through) names the file.
6. Read `cap_table:get:draft_set_companion` once with `corporation_id`, `security_type` and
   `draft_set_id`, before the card and the reply: its `type_name` names the type from here on
   ([§ 2](#2-per-type-values)). Follow its `next_step` as [What Carta returns](#what-carta-returns)
   says.
7. Reply as [§ 6](#6-ask-whats-missing-once) says.

### What the fill order never fills

- PIU `threshold_value` (last PIU's value is only a hint in `body`).
- Note maturity date/interest rate, and block terms no file gives (offer only [other-types.md](other-types.md) presets, none recommended).
- Valuation-based prices other than option exercise price / SAR base price from latest 409A ([engine.md § 409A checks](engine.md#409a-checks)); without a 409A, US option grants and RSUs don't issue.
- `cash_paid`, except on preferred classes ([certificate-fields.md § Payment](certificate-fields.md#payment)).
- Exemption (follows holder relationship/country, never habit).
- Anything in the type's *Never recommend* row, preferred classes, which person, or which company (a board consent overrides this in a `documents_disagree` item; the company check still applies).

## An existing draft set

The user names a draft set of this type ("resume draft set 472", "the Oct 30 board consents
set"), or gives files and names none.
Keep the set this finds: never start a second one of this
type, so no `prepare_drafts` and no save without its `draft_set_id`.

1. If named by ID with its type known, skip lookup. Otherwise look the set up before saving: with the type known, `cap_table:list:draft_sets(corporation_id, security_type)`; with it unknown (a name or id alone), `cap_table:list:drafts(corporation_id)`, whose rows carry each open set's `type` and `id`, paging with `after: next`. Match by `name` (case-insensitive); if files have no set named, match `name` to consent date/title once step 2's rows hold the files' holders. One match → use it; several → one `AskUserQuestion` before loading any, each set told apart by the list's `draft_count` and `updated`; none → build a new set ([§ 5](#5-build-the-draft-set)) with the name the user gave as `draft_set_name` (30 characters at most), never load another set in its place, and ignore the rest of this section. On a `list:draft_sets` or `list:drafts` match or pick, when the result leads with `next_step`, do it once with that row's `app_set` to show the set in the issuance app (step 4 is done). Never send the user to the Drafts page to open it.
2. `cap_table:get:load_drafts(corporation_id, security_type, draft_set_id)`: keep each row's `draft_pk` and `revision`. On `not_found` whose `details` give a `draft_set_status`, say its `message` word for word, then do what [mutate-recovery.md](mutate-recovery.md#errors-on-any-call) says for that status. On `not_found` with no `details` (set is gone): if files are on hand, treat as step 1 with no set named without asking to start a new set (even if Carta's `fix` asks) and note in *What I drafted* that the set is gone; without files, ask which set ([mutate-recovery.md](mutate-recovery.md#errors-on-any-call)). No files → loaded rows are the working set; fewer rows in files → [resume-flow.md § Cleanup unexpected draft rows](resume-flow.md#cleanup-unexpected-draft-rows).
3. `cap_table:get:draft_set_companion(corporation_id, security_type, draft_set_id)`. When it leads with `next_step`, do its steps exactly, once, in place of the next two steps.
4. Show the page once on an app host (skip if step 1 did): `cap_table:get:issuance_companion(corporation_id, sets=[{security_type, draft_set_id}])`, then follow its `next_step`. Without an app, continue.
5. Before the card on every host (after § 5's company check), record sources for every saved value the files give ([§ 5](#5-build-the-draft-set) step 4; pasted rows count, with `added_by_you`, also when every value matches the saved one). Open inputs left empty get `needs_input`. A file value differing from the saved value is not overwritten — make a [§ 6](#6-ask-whats-missing-once) `pick_one` item (`file value` vs `Keep <saved value>`). With no files, skip.
6. Attach one-holder files ([§ 5](#5-build-the-draft-set) step 5); skip if none.
7. Ask `open_inputs` via [§ 6](#6-ask-whats-missing-once)'s one card (never in `AskUserQuestion` on a card host, and never as a text list or "send me the values"). No open inputs → [§ 8](#8-issue).
8. Reply per § 6, leading *What I drafted* with "Picked up <`set_label`>, saved earlier." Never list an open item, or the field an `open_inputs` entry asks for, in the reply text.

Answers re-save this set per [§ 7](#7-answers). `load_drafts` and the companion read replace the save/check in [§ 1](#1-tools)'s call count; `list:draft_sets` and `list:drafts` don't count.

## 6. Ask what's missing, once

The **items** are only what the set needs before it can issue, one item per cell: every
`needs_input` cell, every value two documents disagree on, and every other cell with a check
error (`validation.errors`, by `draft_pk` and column), also when the prompt or a document gave
that cell's value. A check warning (`validation.warnings`) is never an item, and nor is a value
Carta takes that you doubt (an email that ends in `.comm`): *Check before issuing* in the reply
names each, and the page shows each warning under Worth a look. After each `needs_input` item come its dependent
fields, as [§ 5](#5-build-the-draft-set) step 1 says. A check message on a cell
that is already an item (a gap, or two documents that disagree) goes in that item's `body`, and
is not a second item. A check error on a cell is never a line of text. A
`cap_table:get:draft_set_companion` read's `open_inputs` are items too: `reason` `missing` is a
`needs_input` item; `invalid` is a check error, with its `messages` in the item's `body`.

### The reply

Make the `view_remote_inline` call ([The card](#the-card)) first, with no text before it. When it
answers, the reply is these parts, in this order, and no other text:

1. **What I drafted**: that heading, then 4 short lines or fewer: the files read (no line when
   none was) and how many
   values they gave, each with its page ("Read 9 values from Option agreement – Ana.pdf, each
   with its page"), the holders matched ("2 existing, 5 new"), what you drafted (use `type_name`
   when the read gives one, in every sentence: "1,000 phantom equities", never "1,000 phantom
   equities (CBUs)", even when the user wrote CBUs; and for a SAR at an LLC the UAR name [other-types.md](other-types.md)
   gives — "8,000 UARs" — with no other name for the type, even in brackets
   ([§ 2](#2-per-type-values)), and no naming explanation) and the board
   consent that covers it ("no [board consent](<article>) covers it yet" when none does), the type's summary
   items. A value read from a document is never asked only to confirm it: it is on the page
   with its quote. It is an item only as the items above say. A thing that needs the user and is on no cell (a banner error, a
   possible duplicate stakeholder, a file you could not read, no live valuation with the link
   [engine.md § Blockers](engine.md#blockers--act-on-them-first) gives) adds one line here.
   Then **I assumed**: that heading, then one line for each value this run filled on its own, also one *What I drafted* names, as
   `- <column label> <value> — <reason>`: one value a line, each with its reason. A value directly stated in a file, the prompt or an
   answer is never on it ("the date you gave" is no assumption), nor a price from a valuation,
   which the summary gives. A date filled from another date the prompt gave (such as a vesting
   start date or Rule 144 date taken from the grant or issue date) is still an assumption: put it
   under **I assumed** and record it as `company_setup` (or `default_used` from documents), never
   `added_by_you`. Before each
   line, look for its column in the items: when an item asks about that cell, write no line. The
   values are those [§ 5](#5-build-the-draft-set) step 1's fill order took from the company or the
   market default. Write each line as [I assumed lines](#i-assumed-lines) gives it: the column,
   the value and its reason. A value
   that is the same on every row is one line; one that differs says "differs per row". With no
   such value, leave out the heading.
   Then **Check before issuing**: that heading, then one line for each check warning and each value
   you doubt, except on a value the user just gave in [§ 7](#7-answers), as
   `- <holder> <column label>: <the check's message or your doubt> <the fix>` ("- Alexander Wagner
   Email: ends in .comm in the consent too. Tell me the right one if it is a typo."). With none,
   leave out the heading.
   Then, for each set whose last `validate_drafts` or `prepare_drafts` result in this turn has
   `on_issue`, its steps copied word for word (keep "each grant" and "1 holder" also for one named holder; no other rewording), in order: one step as
   "When you issue: <step>"; several as "When you issue:" then a numbered list, one step per line.
   With several sets: a **When you issue** heading, then per set one line, `- <set_label>: <step>`,
   the label in full with its `#` number
   (`- Options #508: Lena Ortiz signs each grant, then 1 holder gets an email to accept.`, never
   `- Options: …`), or `- <set_label>:` with its numbered steps under it. Only in this reply.
2. The lines the card result's `next_step` quotes, word for word. Without a `next_step`,
   say "N things need you, in the card above.", N the card's items ("1 thing needs you" for
   one). The text names no item,
   no field of an item and no value an item asks about: the card holds them, once. When the lines
   say a set misses a signatory, they are that set's
   [mutate-recovery.md § Missing signatory](mutate-recovery.md#missing-signatory) words in this
   reply: say no other words for it.
3. The close, as [§ 12](#12-end-every-turn-that-wrote) says, alone on the last line of the reply.
   Write no other sentence about the save or the draft, such as "The draft set is saved". Where
   the issuance app shows, say once that nothing is issued yet.

At a US company (outside the US, the price line names the FMV, with the FMV sentence and no
link):

```
**What I drafted**
- Read 6 files: 5 offer letters and an Exhibit A.
- 100 holders: 2 existing, 98 new.
- 100 option grants on the 2024 plan, under the [board consent](https://support.carta.com/s/article/issuing-option-grants-through-board-consent) of 10/02/2026. A board consent is a written approval that your directors sign, in place of a vote at a meeting.
- Exercise price $1.50 from the [409A](https://support.carta.com/s/article/need-409a-valuation) of 06/30/2026; 412,000 options left in the pool. A 409A is an independent appraisal of the fair market value (FMV) of one common share. An exercise price below it can cause tax penalties.

**I assumed**
- Issue date 10/02/2026 — the board approval date
- Expiration date 10/02/2036 — the 2024 Plan term
- Exemption Rule 701 — equity pay for employees, directors, consultants and advisors of a private company

When you issue: Lena Ortiz signs each grant, then 100 holders get an email to accept.

5 things need you, in the card above.

<the close, as § 12 says>
```

With no item, there is no card: go on to [§ 8](#8-issue).

#### I assumed lines

| Value | Line |
|---|---|
| Issue date | `- Issue date <date> — the board approval date` (if board approval date present); else `- Issue date <date> — today in Carta` (from documents: `not in the documents, so today in Carta`) |
| Expiration date | `- Expiration date <date> — the <plan name> term` |
| Vesting schedule | `- Vesting <name> — most used at your company. Change it if this grant is different.` (or `the most common schedule`, per `label`) |
| Vesting start date | `- Vesting start date <date> — the grant date. Change it if vesting starts on another date.` (only if no document gives start date) |
| A date with no year | `- <column label> <date> — the document gives no year, so <year> from <document>` (replaces that column's other line) |
| Exemption | `- Exemption <value> — <reason>` (shown also when the value comes from `default_value` and you send none), by `default_rule` (when `default_rule` is set, always use its phrase and never "Carta's default"): `compensatory_grant` "equity pay for employees, directors, consultants and advisors of a private company", `non_us_company` "your company is outside the US", `investor_security` "your company's exemption for investor securities"; else "Carta's default" |
| Currency | `- Currency <code> — your company is in <country name>` |
| Grant type | `- Grant type ISO — <holder> is an employee` (or `- Grant type NSO — <holder> is not an employee`) |
| Board approval | `- Board approval pending — tell me the date if the board approved` (**omit** when an item asks the approval date: that item stands for this line) |
| Rule 144 date | `- Rule 144 date <date> — the issue date` |
| RSA, not a certificate | `- Security type RSA under <plan name> — the document says restricted stock under the plan. Tell me if these are standalone certificates.` |
| Preferred class price | `- Price per share <price> — the <class> original issue price` |
| Plan | `- Plan <name> — the newest live plan with room left` when a live plan has shares left; else `- Plan <name> — the newest live plan. It has no shares left, so the set issues once the pool has room.` |
| Note or warrant block | `- Block <name> — the only block the files fit` |
| Legend | `- Legend <name> — your default legend`, or `- Legend <name> — the legend that names <class>` |
| New holder's type | `- Holder type Individual — a person, Carta's default`, `- Holder type Non-individual — <name> is an entity`, or for preferred `- Holder type Non-individual — funds buy most preferred shares` |
| The only pick | `- <column label> <name> — the only one in your account` |

### The card

On a card host, call `view_remote_inline(name="cap_table:view:draft_set_card")`:
- **One set with items**: `corporation_id`, `security_type`, `draft_set_id`, `revision`, `card: "need_input"`, `items: [{id, set_label, kind, title, body, row_key, field, input, options, documents, term}]`. `options`: `[{value, label, recommended, detail}]`, every candidate; company columns are matched to the company's. Each `body` explains why the item needs the user and what Carta needs it for, ending with the definition of any term it names ([engine.md § Voice & defaults](engine.md#voice--defaults)), also after a fix.
- **Two or more sets with items**: one card after the last set is saved/sourced, with `corporation_id`, `card: "need_input"`, `sets: [{security_type, draft_set_id, revision, set_label, items}]` in build order with each set's latest `revision`.

When other sets of the run have no items, add `other_sets` to either form: one `{security_type,
draft_set_id, set_label}` per such set, in build order. The app shows them too, so the card's
lines count them and name each set that misses a signatory.

| Item | `kind` and `options` |
|---|---|
| a gap with `field_spec` `values` | `pick_one`, options from its `values` and `enum_labels`, the recommended one first |
| a gap with a `source` | `pick_one`, options from its `issuance_init` section, by `id` and `name` |
| another gap | by its `type`: an integer, a currency amount or a percentage is a `type_value` with `input` `number` (digits only, a percentage from 0 to 100, and the `body` names the currency of an amount); a date is `input` `date`; an email is `input` `email`; a boolean is a `pick_one` of `Yes` and `No`; an enum is a `pick_one` of its values; other text is `input` `text` |
| a PIU's missing `threshold_value` | `type_value` with `input` `number`, never an option of the last PIU's value. Its `body` gives the last PIU's value and date only as a hint and asks the value on the issue date in the unit of the row's `threshold_value_type` (per unit for `Unit`, for the whole company for `Overall`), worded as [piu-fields.md § Threshold value and type](piu-fields.md#threshold-value-and-type) says |
| a check error on a filled cell | `pick_one` on that cell with only the values you propose, no `Keep`; the `body` gives the check's message, then one sentence with the fix ([hard rule 4](../SKILL.md#hard-rules)) |
| ambiguous name outside the single option grant in § 5 | `which_person`, with `term` as given and stakeholder search options |
| two documents disagree | `documents_disagree`, with `documents` `[{name, page, value}]`, each `value` as `save_drafts` takes it for that column, and one option per value, labelled with the value. When a board consent gives one, recommend it, also for a field the type's *Never recommend* row lists, labelled `<value> · board consent` with `detail` `Board consent p.N approves it`, and label each other `<value> · needs new approval` |

Recommend the option that the fill order of [§ 5](#5-build-the-draft-set) step 1 gives: a
document or the prompt states it, the company's data or habit gives it (its `detail` names that
source, such as `Most used at your company`), it is the only candidate, or the type's reference
names it as the market default. Never recommend what the
type's *Never recommend* row lists, except a value a board consent approves in a
`documents_disagree` item: that overrides the row. A proposed fix follows the same rule: it is an option, and
recommended only when the rule allows. A check item never offers a value that no document, the
prompt, the company's data or the check's message gives: with no value to propose, a check error is a `type_value`
item on that cell.

### No card host

Only where the card host rule of [§ 1](#1-tools) sends the run to chat. Ask § 5's pre-save
questions before building. Build first: the first item question comes after
[§ 5](#5-build-the-draft-set) saves the set and records sources. Use one `AskUserQuestion` for the first 4 items
(never check warnings),
one question each (up to 4 options each), and with more items, one more `AskUserQuestion` after
its answers, also when the user left every answer open. Never ask one item per call, and never
put two items in one question. A `type_value` item, a check error with no value to propose
included, offers no value of your own and no "today" for a date: pass **only two options**,
`I'll type it` and `Leave it for now` (never a third option), and the user types the value as the
free-text answer. A picked option label
is never a value: `Leave it for now`, or `I'll type it` with nothing typed, is no answer, so save
nothing for that item, and it stays open. Write no text before the first question but
[Asked again](#asked-again)'s line, and never list the items in text. After the answers, save the real answers as § 7 says. The reply then is
these parts, in this order, and no other text:

1. The *What I drafted*, *I assumed* and *Check before issuing* blocks and the *When you issue*
   steps of [The reply](#the-reply).
2. "Saved your N answers.", with N the saved answers only ("Saved your answer." for one). With
   none, leave the line out.
3. While items are open, this line word for word: "N things still need you. Say when, and I'll
   ask again." ("1 thing still needs you." for one). Nothing goes between or after its two sentences. Nothing else goes on this line: it names no item.
   Else § 8.
4. The close, alone on its line, as part 3 of [The reply](#the-reply) says.

Outside § 8's review, the reply names no item, field, value or check message, except in its
*Check before issuing* lines. After `Leave it for now`, the part 3 line is all it says of the
open items: no "Still open" or "Still needed" list, no unanswered field name, no *I assumed* line for it and no
request for a value.

### Asked again

The card above stays open: the build draws it once and a card save draws none. On a later turn of
this run, draw it again only when the message turns to its open questions ("I already answered
them", what's left, what you need, review, issue or carry on), or a set's last read this turn
(after any save or check it makes, else § 8's) has an `open_inputs` entry no card has asked.
Then:

1. Save any answers the message gives ([§ 7](#7-answers)).
2. One set: `cap_table:get:draft_set_companion`. Several sets: `cap_table:get:issuance_companion`, then `draft_set_companion` for each set with `open_inputs > 0`. None open → [§ 8](#8-issue).
3. One `need_input` card ([The card](#the-card)) with one item per `open_inputs` entry and no other, each set's items with that set's read's `revision`, in The card's form. Reply with only: the answer to a question that is not about the open items or the issue, [The reply](#the-reply) part 2 lines, and the [§ 12](#12-end-every-turn-that-wrote) close if the turn wrote. Name no item, holder, field or value. No card host: say only "We still need these N answers before we can continue." ("this answer" for 1), naming no item/value, then ask per [No card host](#no-card-host).

Any other message (value, vesting, page) gets its answer and no card, naming/counting no open item (no "N things still need you"): the card stands. `Saved in the card` alone never triggers a card.

After the turn's last save or check, read each set of the run again before you reply. For an unasked
`open_inputs` entry, such as one a change in Carta made, answer the message as the paragraph above
says, then draw the card and add its lines as step 3 says.

### Possible duplicate stakeholders

A check whose `duplicates` has `has_duplicates` true, or a **Possible duplicate stakeholders**
block on the page, means a row may be a holder already on the cap table. The set does not issue
until each such row is resolved, and no Carta page resolves it: only this chat can. In the same
turn as the items, after the card or the questions, ask it in the chat, never in the card, with
the matches from `duplicates`, and resolve it as
[mutate-recovery.md § Duplicate resolution](mutate-recovery.md#duplicate-resolution) says, on the
same `draft_set_id`. Never pick for the user. A row not resolved is an open input, so § 8 waits
for it.

Skip re-asking when the admin already confirmed `new_person` for those matches: resolve with
`stakeholder_id: null` and validate.

## 7. Answers

**Saved in the card.** Card context that starts `Saved in the card (<type> draft set N, revision
R):` comes with the user's next message, one block per set. Each lists values the card saved on
the set of that `security_type` and `draft_set_id` (two types can share an id), with their
sources. Don't save those values and don't call `draft_set_sources` for them: make one
`cap_table:mutate:validate_drafts` call per block, on its set, and keep the revision each returns.
When the card saved a document set, attach its one-holder files again as
[§ 5](#5-build-the-draft-set) step 5 says. A block that changes a class on a row whose
corresponding interest the user answered or asked for: read `load_drafts` and say what
[Carta fills dependents](#7-answers) below says. Then read the sets and answer as
[Asked again](#asked-again) says, with no *What I drafted*.
While an input is open and no new card is drawn, the reply is the answer and the close, and no
count, list or name of an open item: the card above still shows them.

**Any other answer re-saves the set it is on**: an answer in the chat, or a card message that lists
values the card did not save, one line per value with its row, column key and save key. Card items
post one by one, so the revision such a message names can be older than your last save: apply it
anyway. A card message's first line, `Sent from the Carta card (<type> draft set N, revision R):`,
names its set (`security_type` and `draft_set_id`). A chat answer goes on the set of its row. With
several sets, steps 1 to 4 run once per set. An answer that brings a document (a file, an
upload or text pasted in the chat) gets the company check of [§ 5](#5-build-the-draft-set)
first. Then:

1. One `cap_table:mutate:save_drafts` on the same `draft_set_id`, rows by `draft_pk`. A save
   that sets a row's `vesting_template` or `issue_date` also sets each field that depends on
   it, such as `vesting_start_date`, filled in [§ 5](#5-build-the-draft-set) step 1's fill
   order.
2. `cap_table:mutate:validate_drafts`.
3. `cap_table:mutate:draft_set_sources` for changed values, in [§ 5](#5-build-the-draft-set)
   step 4's calls of 50 rows, each value in its row's `fields` as `added_by_you`, with no
   `shared` and no row `source`, each `note` the user's words for it.
4. When the save sent `document_set_id`, attach the one-holder files again as
   [§ 5](#5-build-the-draft-set) step 5 says.

**After either path, skip any check warning on a value the user just gave** (in the card or in the
chat): it is no item, no card, and no *Check before issuing* line. The user chose that value, and the page shows the
warning. A check error on it is an item.

**Carta fills dependents from a class, plan, or holder.** Saves with a class, plan, or
`stakeholder_id` fill Drafts-page dependents (plan → class, holder → name/email, class →
corresponding interest; [piu-fields.md](piu-fields.md#corresponding-interest)). `derived` lists
sourced fills (`key`, `label`, `note`; off omitted). Don't ask or re-save; record your save's
`derived` as `company_setup` by `key` (e.g. `corresponding_interest` / `correspondingInterest`) in
[§ 5](#5-build-the-draft-set) step 4 (card records its own). After any class change (card or chat) on a row whose corresponding interest the user answered or
asked for, read `load_drafts`. When its `corresponding_interest` differs from that, say in the
final reply (even after a declined review) that Carta turned corresponding interest off because the
class has no link, or on again because the class is linked. Ask nothing about it (no question and
no option), also when the user asked for it before the change, and re-send `true`/`false` only if the user asks again after the change.

`new_person` on `which_person`: distinct email required; save `name` and `email`, no
`stakeholder_id` (resolve rejected matches with `stakeholder_id: null`). On an option grant
omitted by the consent, say it holds for board approval and offer an amended consent.

Never start another draft set of this type; the app updates itself. End per [§ 12](#12-end-every-turn-that-wrote).

## 8. Issue

Go to [The review](#the-review), then the close, the first time no input is open on a set (a
pending board approval alone is not one; in the
turn that built it with no item, or that saves the last answer to a card or question item) and in
any later turn whose message asks to review or issue. Only the turn that built the set starts with part 1 of [The reply](#the-reply) (where the
issuance app shows, The review's words are its part 2).

### Optional columns

An **optional column** is a `field_spec` field with `required: false`, not `hidden`, no
`default_value`, and not marked *not collected by carta-issuance* in [payload-reference.md](payload-reference.md).
For an RSA, common-class certificate set, or preferred row naming a conversion, the four payment
columns are one optional column: "How the holder paid".

Never proactively offer or ask a `required: false` field beyond [§ 5](#5-build-the-draft-set) gaps
(no question, card item, count line, or close names one). Save any file/prompt value with its source.
If the user names an optional column: save their value per [§ 7](#7-answers); if no value is given,
ask it for every row (one item/row in a `need_input` card or [No card host](#no-card-host), using
`pick_one` for `values`/`enum_labels`, else `type_value`, noting in `body` that it's optional;
"How the holder paid" follows [certificate-fields.md § Payment](certificate-fields.md#payment)),
recording `added_by_you` sources. An empty optional row is no open input. If asked which optional
columns exist, list empty ones by `label` in one line and ask nothing.

### The review

**Where the issuance app shows**, the app's **Review and issue** is the one gate. Once no input is
open and the check is clean, say these words, and no other sentence about the check or the
issue: "All set. Review the draft set in the app and issue it there with **Review and issue** at
the bottom of the page." When every row waits for the board, say in its place: "All set. Review
the draft set in the app and hold it there for board approval with **Review and hold** at the
bottom of the page." Never issue it from the chat there. For each set where [mutate-recovery.md § Missing
signatory](mutate-recovery.md#missing-signatory) applies, the app does not let the set issue: say that section's
words for that set in place of its All set line. Other sets keep theirs.

**Name a button only as the app shows it.** **Review and issue** opens a review whose button
reads "Issue <count> <type name>" ("Issue 1 profits interest"). **Review and hold** opens one whose
button reads "Hold <count> <type name> for board approval". The type name is the company's name for
the type. Never make up a button name.

**After telling them to issue in the app**, call `cap_table:get:draft_set_companion(wait_for_issue=true)`
once:
- `issue_state: "done"`: say [What issued](#what-issued), then **What happens next** ([issue-and-close.md § On success](issue-and-close.md#on-success)) from `next_steps` (or prior `issue_summary`), then [§ 10](#10-follow-through).
- `failed`: say the app shows why. `running`: say the app is still issuing.
- `null`: if `status` is `issued`/`partially_issued`/`pending_board_approval`, close with § 10; else say it's not issued yet.

**Elsewhere**, Read [issue-and-close.md](issue-and-close.md), read `cap_table:get:draft_set_companion`, then preview with its `version` ([§ The preview](issue-and-close.md#the-preview)).
Unless blocked or [Missing signatory](mutate-recovery.md#missing-signatory) applies, ask one
`AskUserQuestion` naming the preview's `revision` verbatim: "Issue revision 7?" (one per set,
prefixed with `set_label` when multiple sets). Put the review in the Issue option's `preview`
(`issue_summary` agreement, signatories, holders to email, and preview `summary` — never print the
review as prose before the question). Once confirmed, call `apply_plan`, read `cap_table:get:task`,
and on success read with `issue_id = task_id` ([issue-and-close.md § Apply the plan](issue-and-close.md#apply-the-plan)).
If not confirmed: on the build turn, give all of part 1 of [The reply](#the-reply), When you issue lines too, word for word; then
each sentence the turn owes (such as [§ 7](#7-answers)'s corresponding interest one), "The draft
set is still a draft. Nothing is issued yet." and the close ([§ 12](#12-end-every-turn-that-wrote)). Later turns add no *What I drafted* block.

**Asked what Issue does** (signers, emails): answer from latest `on_issue` or `issue_summary.steps`
(or `sentence`), numbered if multiple. Asked to issue pre-signed documents with no acceptance email:
say plainly Carta can't. Only when asked.

#### What issued

From `issue_result`: quote its `detail` word for word ("Issued 1 option grant."), then each `issued` row's `label` and `holder_name`.
`board_approval` for `held` rows: `create_consent` (create consent), `view_consent` (view consent),
`ask_board_admin` (only a board admin can create it). `rule_701_disclosure`: nothing goes out to sign
or accept until an admin sends or skips it. Where the app shows, it displays each step; elsewhere link
its `url`. Without `issue_result`, state `status` only.

**Each turn on this set**, before writing or reporting status, read `cap_table:get:draft_set_companion`:
- `issued`/`partially_issued`: state remaining steps from `next_steps` ([What happens next](issue-and-close.md#on-success) items 1–2 or both-zero line) and close.
- `pending_board_approval`: say it's held for board approval.
- `draft`: carry on. For each `edited_in_drafts` value, say once "I saw you changed <title> for <holder> in Carta" and keep it (if `Documents`, re-attach one-holder files per § 5 step 5). Ask `open_inputs` per § 6 [Asked again](#asked-again) and save by `payload_key`.

## 9. Several types in one run

When files/prompt cover two or more supported types, build all of them in this run:

1. `cap_table:get:issuance_init` once per type.
2. Build one draft set per type (§ 5 steps 1–6; never a second set of one type). § 5's company check covers all types' documents together before the first save.
3. One card for all sets with items (`other_sets` for sets with none), then one reply: one *What I drafted* block (each set's lines prefixed with `set_label`), one *Check before issuing* block (prefixed with `set_label`), the When you issue lines as [§ 6](#the-reply) gives them, even if signers match, then the close. No card host: prefix each question with `set_label`.

The app shows an Overview and one tab per type.
The admin issues each set from its own tab, in any order, once its inputs are answered and its
check is clean. Name the set's tab when you say it is ready. After each set issues, call
`cap_table:get:issuance_companion` with `corporation_id` and `sets`, one
`{security_type, draft_set_id}` per set in the order you built them:

- `suggested_next` names a set: say "Next: <that set's `label` in `sets`> is ready to issue on
  its tab.", unless [mutate-recovery.md § Missing signatory](mutate-recovery.md#missing-signatory)
  applies to that set: then say that section's words for it.
- `suggested_next` is null and a set has `open_inputs`: ask for them, as above.
- Every set's `state` is `issued` or `pending_board`: close once for the run.

With no app host, confirm and issue one set at a time, each with its own revision.

## 10. Follow-through

Close as the skill does and say where files went: *"the N source files are in Issuance documents"*
(adding *"and corporate documents"* if any was filed as `Document`). For each set with a one-holder
file whose last `draft_set_attachments` ran after any `document_set_id` save and any `edited_in_drafts`
Documents change: add *"Each holder's own document is on their grant."* (all rows) or
*"<holders>'s own document is on their grant."* (subset); otherwise omit. Name any refused one-holder
file (ask user to add it in Carta) and any unfiled file with its reason (`upload_url`'s `post_blocked`
or `not_filed`, asking user to upload to Issuance documents).

On a card host, render `view_remote_inline(name="cap_table:view:draft_set_card", corporation_id=..., card="suggestions")` with 2–3 `items` (`{id, title}`) below (else one line naming them). A tap is only a chat message; act on it:
- **Remind <signer> to sign** (when [issue-and-close.md § On success](issue-and-close.md#on-success) step 4 offers it): preview `cap_table:compute:signatory_reminder_preview` with `company`, `security_type` and `draft_set_id` (send its `thread_id` on any rework), show the `summary` and each email side effect for approval, then call `cap_table__mutate__apply_plan` with `company`, `plan_id` and the unchanged `summary`. On `status: applied` (`labels` holds the reminded signatory names): "Sent <labels> a reminder in Carta." On `plan_stale` or `plan_expired`: preview again and ask again. With no apply tool: send nothing and say so. On a blocked preview, quote each failed check's `message` and ask no approval.
- **Show the updated cap table**: `cap_table_chart(corporation_id)`.
- **Draft emails**: one draft per new holder via email draft tool (never send; if none, write in chat).

While the issue result has `rule_701_disclosure` ([§ What issued](#what-issued)), offer no card:
only one line offering to show the updated cap table.

On later turns, `cap_table:list:securities` shows per-security status. To remind holders: preview
`cap_table:compute:acceptance_reminders_preview` with issued security IDs, drop blocked IDs (say why),
re-preview, then `cap_table:mutate:apply_plan` once confirmed.

## 11. When a command is refused

Carry on silently: `draft_set_sources` refused twice → skip sources (after a new `draft_set_id` on
an app host, render `view_remote_panel` with `sets`); unfiled file → omit `file_id`;
no `view_remote_inline` → ask in chat; `"Use <tool>(...)"` refusal → load and call once.
Retry refused `draft_set_sources` once, and each `dropped` cell once under `problem`'s key. After a
refused/lost first rows call, send remaining cells (shared too) in each row's `fields`, never `shared.fields` again.

A refusal that has a row in [mutate-recovery.md § Errors on any call](mutate-recovery.md#errors-on-any-call)
is not the issuance page being unavailable: stay on this run, and do what its row says.

A `prepare_drafts` or `save_drafts` row with an `error {code, field, message}` is not saved: say
its `message`. With a `field`, fix that field and send the row again with its `draft_pk`; with no
`field`, do what the `message` says and do not send the row again as it was. A top-level `error`
saved no row: say its `message`, and do not send the set again.

## 12. End every turn that wrote

A turn that wrote made at least one successful `prepare_drafts`, `save_drafts`,
`validate_drafts`, `draft_set_sources`, `resolve_duplicate_stakeholder` or `apply_plan` call. Where
the issuance app shows, end its reply with "The draft set is open beside the chat." (in a reply that
rendered it: "The draft set is open beside the chat. If you don't see it, select its card in the
chat."). Without an app host, end a draft turn with `When you are ready, say "issue them".` word for
word, and no text after it
([issue-and-close.md § Say what is live](issue-and-close.md#say-what-is-live-after-every-write));
at a terminal state, close per [issue-and-close.md § Closing](issue-and-close.md#closing) or
[other-types.md § Close](other-types.md#close).

One close per turn; only a closing question (e.g. § 8) may follow. The § 6 card precedes text so
the close stays last; `AskUserQuestion` returns in-turn before the close. If all writes failed, emit no close.

No `wrap_up` action or button points at the card ("Answer in the card"): buttons only send chat text.

## The issuance app

With `companion.issuance_app` on an app host, render the app only at these times:

- **Render it** per `next_step`: `issuance_init`'s step renders once before the first save with each
  type as `<type>:pending`, then reads files and saves in the same turn. Each pending tab becomes its
  set's tab after save or existing-set read. Record sources first; follow the sources result's `next_step`.
- **Later new `draft_set_id`**: record sources, then follow its `next_step`.
- **User asks to see the page**: render `view_remote_panel` once with `sets`, no other call or link.
- **Existing draft set**: show once at step 4 per `issuance_companion`'s `next_step`.
- **Any other save**: render nothing (the app updates itself).

A card message asking where a document says a value: name the set's tab and cell, save nothing.

**No `view_remote_panel` loaded after `ToolSearch` named it, or `companion` lacks `issuance_app`**:
no app or page. Review and issue in chat ([§ 8](#8-issue) *Elsewhere*); answer page/source
questions in chat with file, page, and quote.

## Words

Before issue, it's a **draft set**, never an issuance; after, Issued or Held for board approval.
