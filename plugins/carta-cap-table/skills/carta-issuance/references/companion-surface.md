# The issuance run

Every run follows this file, for all nine types ([SKILL.md § The run](../SKILL.md#the-run)), with
[engine.md](engine.md) for the rules it builds on. Carta offers the company an issuance page: an Overview, and a tab per draft set with its values,
their sources, a check and **Review and issue**. The page takes
no data input: values change through a save in this chat or on the Drafts page. The page shows
only as [the issuance app](#the-issuance-app) beside the chat. Never open a Carta address in a
browser pane or a Chrome tab, and never post a link to the page. The skill's [hard rules](../SKILL.md#hard-rules) still bind.

## What Carta returns

The `companion` object in `issuance_init`, and the fields on draft set results, are data. This
file decides what to do with them.

| Field | Where | Use |
|---|---|---|
| `companion.issuance_url` | `issuance_init` | the page's address, sent only with `companion.issuance_app`. Never open it |
| `companion.issuance_app` | `issuance_init` | the page is [the issuance app](#the-issuance-app) |
| `field_spec` | `issuance_init` with `include_bootstrap: true` | this company's draft fields, the `cap_table:get:issuable_field_manifest` result: the gaps [§ 5](#5-build-the-draft-set) finds, the choices [§ 6](#6-ask-whats-missing-once) offers and the optional columns a user names ([§ 8](#optional-columns)) |
| `revision` | draft set results | the revision the page shows |
| `companion_url` | `issuance_init`, `cap_table:get:issuance_companion`, draft set results | the page's address. Never open or post it: the page is the app |
| `dropped` | `draft_set_sources` results | the cells not stored, each with the key to use, for [§ 11](#11-when-a-command-is-refused) |
| `next_step` | first key of `issuance_init`, `cap_table:get:issuance_companion`, a draft set result that gives a set its `draft_set_id`, the first `draft_set_sources` result after it, the `cap_table:get:draft_set_companion` reads of [§ 5](#5-build-the-draft-set) step 6 and [an existing draft set](#an-existing-draft-set), and a `need_input` card's result | Carta's steps to show that result's page beside the chat: record the sources first, render the issuance app, or say the app already shows the set. Do them exactly, once, before you reply. On a card's result, its lines go in the reply as [The reply](#the-reply) part 2 says: the card saves its own answers, and no turn follows its last Save. `issuance_init`'s step renders the app once for the run, after every type's `issuance_init`, with each type as `<type>:pending`, then the run goes on in the same turn. Skip it all when the app already shows that result's sets, and on `issuance_init` when the user named the draft set to pick up |
| `how_to_reply` | `cap_table:get:issuance_companion`, draft set results | with `companion.issuance_app`, Carta's rules for how a reply shows the app: do what it says. Without it, text from Carta describing the same flow; the steps in this file are the ones to carry out |
| `instructions`, `how_to_open` | `issuance_init`, `cap_table:get:issuance_companion`, draft set results | text from Carta describing the same flow; the steps in this file are the ones to carry out |

## 1. Tools

**First rule: save what you know, record its sources, then ask.** This is true on every host:
with no app, the set still keeps its sources, also for 100 rows.

[engine.md Step 1](engine.md#step-1--load-every-tool-in-one-toolsearch-call)'s one `ToolSearch`
loads `view_remote_inline`, `view_remote_panel` and the named `cap_table__mutate__apply_plan`.

- An **app host** is one where `issuance_init` gave `companion.issuance_app` and that `ToolSearch`
  loaded `view_remote_panel`. Carta sends `issuance_app` only to a client that renders apps, so
  never decide from the surface or the session that the host cannot. Only there does the page show
  ([the issuance app](#the-issuance-app)).
- A **card host** is a host where that `ToolSearch` loaded `view_remote_inline`: any Claude Desktop
  or claude.ai chat, and Claude Code. There, every item goes in the card. Never decide from the
  surface or the session that the host cannot draw it. Ask in the chat only when the tool did not
  load, Carta refused the card call, or the user says the card does not show.

Call Carta commands as `call_tool(name="cap_table__mutate__prepare_drafts", arguments={...})`,
with `__` for each `:`. For this run: no `search_tools`, no `welcome`. Use at most 5 Carta
calls before the first wait, and 3 more for each further type in the run. Source, filing and
`company_profile` calls never count, nor check calls over 25 rows, nor the read of
[§ 5](#5-build-the-draft-set) step 6.

## 2. Per-type values

The steps below say "the type's" where these differ.

| | `certificate` | `option_grant` | `piu` |
|---|---|---|---|
| Account gate | none | stop when the company has no live option plan or `document_sets` is empty, as [engine.md § Account-setup gate](engine.md#account-setup-gate-option-grant-and-piu) says | the same gate's PIU rows. Each row's `prefix` is its unit class; set `option_plan` only when the files or prompt name a plan. Never send `equity_plan_id` |
| `company_setup` picks | share class, legend, vesting template | 409A, plan, vesting template, document set | unit class, plan, vesting template, acceleration, document set |
| Summary adds | price and where it comes from, share class room left, and for each capital interest row with a corresponding interest what [certificate-fields.md § Corresponding interest (capital interests)](certificate-fields.md#corresponding-interest-capital-interests) says | exercise price and its 409A, pool room left | the threshold, the plan or unit class room left, and for each row with a corresponding interest what [piu-fields.md § What to say about a corresponding interest](piu-fields.md#what-to-say-about-a-corresponding-interest) says |
| `set_label` | `Certificates #<draft_set_id>` | `Options #<draft_set_id>` | `PIUs #<draft_set_id>` |
| `cap_table:list:securities` `type` | `certificate` | `option` | `piu` |
| Library `document_type` | `Stock Purchase Agreement`, `Board Consent`, `Equity Agreement` | `Option Agreement`, `Board Consent`, `Equity Plan` | `PIU Award Agreement`, `Board Consent`, `Equity Plan` |
| Never recommend; for every type also a jurisdiction or exemption, which person a name means, which company | a preferred share class, a price that follows a valuation | a share class, a price that follows a valuation | a unit class, a plan, a threshold value |

A value a board consent approves overrides the *Never recommend* row: a `documents_disagree`
item recommends it for every field ([the card](#the-card)).

A file that is not the type's agreement form, a board consent or an equity plan, such as an offer
letter, an advisor agreement or a grant list, is filed as `Document`.

**The company's name for the type.** When the `cap_table:get:draft_set_companion` read gives
`type_name` ([§ 5](#5-build-the-draft-set) step 6 reads it for a new set, before its card and first
reply), Carta calls the type by that name at this company: say its `singular` or `plural` in every
card and reply after the read, never the type's own name, not even in brackets (say phantom
equities, never CBUs), even when the user typed it. It overrides the `set_label` rows here and in
[other-types.md](other-types.md): `set_label` is the `plural` with a capital first letter and
` #<draft_set_id>` (`Profits interests #412`). When
`is_custom` is true, give no sentence that says what the type is: the company's own name can mean
something else. With no `type_name`, use the rows here.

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
3. A result with no `companion`: the type goes to the Drafts UI, as
   [SKILL.md](../SKILL.md)'s out-of-scope rule says. Save nothing, and stop.
4. Apply the type's account gate.

Don't repeat a call whose result brought you here.

## 4. The page

On an app host, the app renders once every type's `issuance_init` has answered, before the first
save, with each type as `<type>:pending`, or at [an existing draft set](#an-existing-draft-set)'s
step 4, as [the issuance app](#the-issuance-app) says. With no app host there is no
page: build, ask, review and issue in the chat.

## 5. Build the draft set

**Check the company each document names** before the first save that uses it: for a new set, a set
[An existing draft set](#an-existing-draft-set) finds, every type of
[§ 9](#9-several-types-in-one-run), and a document a later turn brings. Each document the run
reads, however it arrived (a local file, an email or its attachment, a cloud file, a chat upload
or text pasted in the chat), that names the company that grants or issues (a board consent's company, an agreement's "Company") must name
this run's company, `knowns_seed.corporation_name`. A spreadsheet, or a document that names no
company, needs no check. Compare them without case, punctuation or a suffix such as Inc., LLC,
Ltd. or GmbH. When a document names another company, ask one `AskUserQuestion` for every such
document on hand at once, with two options, neither recommended: `Use it anyway`, then `Stop`. *"SPA – Northwind.pdf names Northwind
Labs, Inc., not Acme Inc. Do you want to use it anyway?"* `Stop` saves nothing: ask for the right file.

When the user names a saved draft set of this type, or gives files (rows pasted in the chat
count) and names none, first find it as [An existing draft set](#an-existing-draft-set) step 1 says. A set it finds is not built
again: follow that section in place of this one.

**Before the first save, ask only these**: the company check above, a value engine.md § Phase 1
pushes back on, a gate or warning engine.md § Phase 0.5 or the type's fields file asks before
the first save, the certificate plan question of step 1, the currency when no source gives it,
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
   one `AskUserQuestion` that offers no value of your own. Save nothing until it is valid. A
   certificate set first asks about its rows with a plan signal, once, as
   [certificate-fields.md § Under an equity plan](certificate-fields.md#under-an-equity-plan)
   says. Each field that `field_spec`, or one of its
   `conditionalRules`, requires for the row, not `hidden`, with no `default_value` and no
   value the fill order gives, is a `needs_input` cell; so is the vesting schedule when nothing gives it, except
   when `issuance_defaults.default_vesting_template` is set: save that
   template as a `company_setup` pick with `label` `Most used at your company` (its `source`
   `most_used`) or `The most common schedule` (`common`). A schedule a file or the prompt gives
   always wins over it. Vesting terms that a file, an image or the prompt states give the schedule, also
   when they leave out its length, cliff or cadence: resolve them as
   [new-vesting-schedule.md](new-vesting-schedule.md) says, never with this default.
   A PIU's `threshold_value` that no file or the prompt gives is a `needs_input` cell, a
   [§ 6](#6-ask-whats-missing-once) item as [the card](#the-card)'s threshold row says; with
   neither value nor type given, the type comes from `draft_set_init.lastThresholds`
   ([piu-fields.md § Threshold value and type](piu-fields.md#threshold-value-and-type)).
   No other field is a gap, except one the type's own reference names (a debt note's maturity
   date): with no given value, leave it out and Carta's default stands (an option grant with no
   board approval in the files or the prompt is saved pending board approval, with no question
   before the save, as
   [option-grant-fields.md § Board approval resolution](option-grant-fields.md#board-approval-resolution)
   says; a `board_approval_date` that `field_spec` requires for a pending row is a card item).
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
     recommends the newest set, the one with the highest `id`.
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
   one `cap_table:mutate:save_drafts` with every row, never `is_bulk_import` (it returns no
   `draft_pk`), then `cap_table:mutate:validate_drafts`. Keep `draft_set_id`, each row's
   `draft_pk` and the `revision`.
4. `cap_table:mutate:draft_set_sources`, a source for every value you set, in calls of 50 rows
   (1–50, 51–100, …) until all rows are covered, on every host, also with no app. Each call has
   `files: {<key>: {...}}`, each file once by a short key: each source file of those rows, also one that names other people, and in the first call each upload, cited or not; `shared.row_columns: [<column or save key>, …]`, the columns each row's
   `source` gives: one quote on each row's page (a table's row: name, email, quantity, type, start
   date; a letter's equity sentence: quantity, type) or a row's chat line; and `rows: [{draft_pk,
   source, fields}]` with every row: `source` quoting those words, sent only with
   `shared.row_columns` (also with no `shared.fields`), and `fields` (`{<column or save key>: source}`), each with
   its own quote, for any other value or source. Only the first call whose `rows` is not empty has `shared.fields`
   (`{<column or save key>: source}`), recorded on every row of the set, also the rows later calls
   send, not only that call's: each source whose file, page and quote are the same on every row of
   the set (plan, price, vesting), never a `needs_input`. It is no default a row's `fields` override:
   a source that differs on even one row stays out. No other call has `shared.fields`, also one
   with no rows before it. When the answer lists cells in `shared_not_applied`, send only those
   cells again, each in its row's own `fields` with the source steps 1–2 set for that holder, from
   the document that names them; never send again a cell that has its own source. With
   rows from several documents, no date goes in `shared.fields`, not even one two documents give in the same
   words, nor its `default_used` source: each row's date sources go in its own `fields`, a date
   a document gives as a document source on the file step 2 named for that row, a filled date
   with the source step 1 gives it. A value two documents disagree on goes in its row's
   `fields` with `alternatives`, also when `shared.row_columns` names its column.
   They also file each source file in the company's library, for the page. Each `files` entry
   is `{name, document_type, …}`: its file name, its type (one of the type's
   [§ 2](#2-per-type-values) Library `document_type` values, else `Document`), and one of these:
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
   - A file whose upload was not `204`, under 10 KB (`wc -c` below `10240`): before the rows, a
     `draft_set_sources` call of its own with only that entry in `files`: `file_content_base64`
     the whole output of `base64 < <path> | tr -d '\n'` pasted unchanged, never retyped or
     shortened, and `sha256` from `shasum -a 256 <path>`. One file's bytes per call (more come
     through cut). Its result's `filed` gives the `file_id` later calls send.
   A file neither way can file (no command reads it, or its upload is not `204` and it is 10 KB
   or more) has `{name}` alone ([§ 10](#10-follow-through) names it). A `not_filed` file is
   sent again, up to twice, as its `reason` says. A message read from a connector (an email, a
   Slack message, a Google Doc) is `{name, file_kind: "message"}`, named by its subject (a Slack
   message: its channel and date, such as `#hiring, Nov 12`; a file: its title), and an image is
   `{name, file_kind: "image"}`: never filed, and never named as not filed (the page opens only
   a PDF). Each value either gives is a document source with page `1` and its exact
   words as the `quote`. A set read from a mailbox or cloud storage sends `intake` on each call
   that records sources: `kind` `email` or `drive` (none for Slack), `label` where it came from
   (*"Ana Silva's email"*, *"Google Drive"*) and `file_count`, the messages and files read.
   A document source is `{file: <key>, page, quote}`, with `alternatives` `[{file, page, quote,
   value}]` when documents disagree; any other source is `{kind, label, note}`, or
   `{kind, basis, note}` for a value Carta filled. Leave out empty keys. Ask a gap with no Drafts
   column in the chat, with no source. Rows pasted in the chat take `added_by_you` sources, each
   row's `source` with that row's line as its `note`. A big set is never a reason to skip a
   source: 100 rows is two calls. Kinds:
   - `document`: `quote` is the file's exact words that give the value, copied as they are on
     the page, never a summary: the page finds and marks them in the file. Every document and
     alternative has one (a call without is refused): in a letter, the sentence with the value;
   - `company_setup`: a pick from issuance_init or `field_spec` (the type's picks), and
     with `label` `Stakeholder record` on a matched holder's `name`, `email`, `stakeholderKind` and
     `issueDateRelationship`, never `stakeholder_id`; or a value the run filled from another cell
     when the set is not built from documents (an issue date from the board approval date, with
     `label` `Board approval date`);
   - `default_used`: the set is built from documents, none gives the value, and Carta filled it
     or the run filled it from another cell (an issue date from the board approval date).
     For this kind, and for a `company_setup` value Carta filled, send `basis` in place of
     `label` when one fits: `today`, `409a` (with `basis_date`), `valuation` (with `basis_date`
     and `basis_name`, its type), `most_used`, `plan`, `company_default`, `note_block` (with
     `basis_name`) or `warrant_block` (with `basis_name`). It sets the label the page shows. Any
     other value keeps a `label`;
   - `added_by_you`: the user said it in this chat, with a `note` holding their words that
     gave the value, up to 200 characters and no other chat text;
   - `needs_input`: still missing, with a `note` saying why.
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

- A PIU's `threshold_value`: the last PIU's value is only a hint in its item's `body`.
- A note's maturity date and interest rate, and a block term no file gives: their items offer
  only the presets of [other-types.md](other-types.md), none recommended.
- A price that follows a valuation, other than an option's exercise price and a SAR's base
  price from the latest 409A ([engine.md § 409A checks](engine.md#409a-checks)). With no 409A,
  US option grants and RSUs do not issue.
- `cash_paid`, other than on a preferred class
  ([certificate-fields.md § Payment](certificate-fields.md#payment)).
- The exemption: it follows the holder's relationship and country, never a habit.
- What the type's *Never recommend* row lists, a preferred class, which person a name means,
  and which company. A value a board consent approves overrides this in a `documents_disagree`
  item ([the card](#the-card)). The company check above still applies.

## An existing draft set

The user names a draft set of this type ("resume draft set 472", "the Oct 30 board consents
set"), or gives files and names none.
Keep the set this finds: never start a second one of this
type, so no `prepare_drafts` and no save without its `draft_set_id`.

1. A set named by id needs no lookup. Otherwise, before any save, one `cap_table:list:draft_sets`
   with `corporation_id` and `security_type`. A set named by name is the result whose `name`
   matches it, case-insensitively. Files with no set named match a result whose `name` names
   them (the board consent's date or title), and only once step 2's rows hold the files'
   holders. One match is the set. Several: ask which with `AskUserQuestion`, once, before loading
   any of them. None: build a new set as [§ 5](#5-build-the-draft-set) says, never load another
   set in its place, and the rest of this section does not apply.
2. `cap_table:get:load_drafts` with `corporation_id`, `security_type` and `draft_set_id`: keep
   each row's `draft_pk` and the `revision`. A `not_found` with no `details` on this load or the
   read means the set is gone: with files at hand, do step 1 as for files with no set named, without
   asking whether to start a new set, though Carta's `fix` asks it; *What I drafted* says the set is
   gone. With no files, ask which set
   ([mutate-recovery.md](mutate-recovery.md#errors-on-any-call)). A set found with no files: its
   rows are the working set. Files that list fewer rows than the set holds:
   [resume-flow.md § Cleanup unexpected draft rows](resume-flow.md#cleanup-unexpected-draft-rows).
3. `cap_table:get:draft_set_companion` with `corporation_id`, `security_type` and
   `draft_set_id`. When it leads with `next_step`, do its steps exactly, once, in place of the
   next two steps.
4. Show the page once: with [the issuance app](#the-issuance-app),
   `cap_table:get:issuance_companion` with `corporation_id` and `sets`
   `[{security_type, draft_set_id}]`, then do as its `next_step` says: it says the app already
   shows the set, when `issuance_init`'s step rendered the app with the type pending, or renders
   it. With no app there is no page: go on with the next step.
5. Before the card, on every host, after the company check of [§ 5](#5-build-the-draft-set),
   record sources for every saved value the files at hand give, as [§ 5](#5-build-the-draft-set)
   step 4 says. Rows
   pasted in the chat are files here too, with `added_by_you` sources, also when every value
   matches the saved one. Each open input of the read that the files leave empty is a `needs_input` source. A value the
   files give that differs from the saved one is not saved over it: it is a
   [§ 6](#6-ask-whats-missing-once) item on that cell, a `pick_one` of the file's value and
   `Keep <saved value>`. With no files, record nothing here.
6. Put each one-holder file the files give on its draft, as [§ 5](#5-build-the-draft-set)
   step 5 says. With no one-holder file, send nothing here.
7. Ask the read's `open_inputs` as [§ 6](#6-ask-whats-missing-once) says: its one card, never a
   list of the gaps in text and never "send me the values". With no open input, go on to
   [§ 8](#8-issue).
8. The reply is § 6's, with "Picked up <`set_label`>, saved earlier." as the first line of
   *What I drafted*.

Answers then re-save this set as [§ 7](#7-answers) says. `load_drafts` and the read take the
place of the save and its check in [§ 1](#1-tools)'s call count, and the
`cap_table:list:draft_sets` call does not count.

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

1. **What I drafted**: that heading, then 4 short lines or fewer: the files read and how many
   values they gave, each with its page ("Read 9 values from Option agreement – Ana.pdf, each
   with its page"), the holders matched ("2 existing, 5 new"), what you drafted (named by the set's
   `type_name` when the read gave one, with no other name in brackets: "1,000 phantom
   equities") and the board
   consent that covers it ("no [board consent](<article>) covers it yet" when none does), the type's summary
   items. A value read from a document is never asked only to confirm it: it is on the page
   with its quote. It is an item only as the items above say. A thing that needs the user and is on no cell (a banner error, a
   possible duplicate stakeholder, a file you could not read, no live valuation with the link
   [engine.md § Blockers](engine.md#blockers--act-on-them-first) gives) adds one line here.
   Then **I assumed**: that heading, then one line for each value this run filled on its own, as
   `- <column label> <value> — <source>`. A value from a file, the prompt or an answer is never
   on it ("the date you gave" is no assumption), nor a price from a valuation, which the summary
   gives. Before each
   line, look for its column in the items: when an item asks about that cell, write no line. The
   values are those [§ 5](#5-build-the-draft-set) step 1's fill order took from the company or the
   market default. Write each line as [I assumed lines](#i-assumed-lines) gives it: the column,
   the value and its reason. A value
   that is the same on every row is one line; one that differs says "differs per row". With no
   such value, leave out the heading.
   Then **Check before issuing**: that heading, then one line for each check warning and each
   value you doubt, as `- <holder> <column label>: <the check's message or your doubt> <the
   fix>` ("- Alexander Wagner Email: ends in .comm in the consent too. Tell me the right one if
   it is a typo."). With none, leave out the heading.
   Then, for each set whose last `validate_drafts` or `prepare_drafts` result in this turn has
   `on_issue`, its steps word for word, in order (a plain string is one step): one step on one
   line as "When you issue: <step>"; several as "When you issue:" then a numbered list, one step
   per line. With several sets, each set gets its own "<`set_label`> — When you issue:" line,
   with its one step after it or its numbered steps under it: each type has its own signers.
   Never one shared "When you issue:" heading that lists the sets. Only in this reply.
2. The lines the card result's `next_step` quotes, word for word. When they hold no count line,
   first say "N things need you, in the card above.", N the card's items ("1 thing needs you" for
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
- Exemption Rule 701 — Carta's default

When you issue: Dana Cole signs each grant, then 100 holders get an email to accept.

5 things need you, in the card above.

<the close, as § 12 says>
```

With several steps, such as a PIU with a corresponding interest:

```
When you issue:
1. A signatory of Acme LLC signs the corresponding interest.
2. Acme ManCo accepts it.
3. Jane Doe signs each profits interest.
4. Jim Halpert gets an email to accept.
```

With several sets:

```
Options #412 — When you issue: Dana Cole signs the grant, then Alex Rivera gets an email to accept.
RSUs #712 — When you issue: Morgan Hale signs the RSU, then Alex Rivera gets an email to accept.
```

With no item, there is no card: go on to [§ 8](#8-issue).

#### I assumed lines

| Value | Line |
|---|---|
| Issue date | `- Issue date <date> — the board approval date` on a row with a board approval date; else `- Issue date <date> — today in Carta` (from documents: `not in the documents, so today in Carta`) |
| Expiration date | `- Expiration date <date> — the <plan name> term` |
| Vesting schedule | `- Vesting <name> — most used at your company. Change it if this grant is different.` (or `the most common schedule`, as its `label` says) |
| Vesting start date | `- Vesting start date <date> — the grant date. Change it if vesting starts on another date.`, only when no document gives the holder's start date |
| A date with no year | `- <column label> <date> — the document gives no year, so <year> from <document>`, in place of that column's other line |
| Exemption | `- Exemption <value> — <reason>`, also for a `default_value` you send none for, by `default_rule`: `compensatory_grant` "equity pay for employees, directors, consultants and advisors of a private company", `non_us_company` "your company is outside the US", `investor_security` "your company's exemption for investor securities"; else "Carta's default" |
| Currency | `- Currency <code> — your company is in <country name>` |
| Grant type | `- Grant type ISO — <holder> is an employee` (or `- Grant type NSO — <holder> is not an employee`) |
| Board approval | `- Board approval pending — tell me the date if the board approved`, unless `field_spec` requires the date for a pending row |
| Rule 144 date | `- Rule 144 date <date> — the issue date` |
| RSA, not a certificate | `- Security type RSA under <plan name> — the document says restricted stock under the plan. Tell me if these are standalone certificates.` |
| Preferred class price | `- Price per share <price> — the <class> original issue price` |
| Plan | `- Plan <name> — the newest live plan with room left` when a live plan has shares left; else `- Plan <name> — the newest live plan. It has no shares left, so the set issues once the pool has room.` |
| Note or warrant block | `- Block <name> — the only block the files fit` |
| Legend | `- Legend <name> — your default legend` (or `the legend that names <class>`) |
| New holder's type | `- Holder type Individual — a person, Carta's default`, `- Holder type Non-individual — <name> is an entity`, or for a preferred class `- Holder type Non-individual — funds buy most preferred shares` |
| The only pick | `- <column label> <name> — the only one in your account` |

### The card

On a card host, one `view_remote_inline` with `name: cap_table:view:draft_set_card`. With items on
one set, the params are `corporation_id`,
`security_type`, `draft_set_id`, `revision`, `card: need_input` and `items`, one per item:
`{id, set_label, kind, title, body, row_key, field, input, options, documents, term}`.
`options`: `[{value, label, recommended, detail}]`, every candidate; company columns are matched
to the company's. Each `body` says why the item needs the user and what Carta needs it for.
A `body` ends with the sentence of each term it names ([engine.md § Voice & defaults](engine.md#voice--defaults)),
also after a fix.

With items on two or more sets, one card for all of them, after the last set is saved and sourced:
params `corporation_id`, `card: need_input` and `sets`, one `{security_type, draft_set_id, revision,
set_label, items}` per set with items, in build order, each with its latest `revision`.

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
| a name that can be several people | `which_person`, with `term`, the name as the documents give it, and options from the stakeholder search |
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

Only where the card host rule of [§ 1](#1-tools) sends the run to the chat. Build first: the
first item question comes after [§ 5](#5-build-the-draft-set) saved the set and recorded its
sources, never before the save. Then, in place of the card, one `AskUserQuestion` with the first 4 items,
one question each (up to 4 options each), and with more items, one more `AskUserQuestion` after
its answers, also when the user left every answer open. Never ask one item per call, and never
put two items in one question. A `type_value` item, a check error with no value to propose
included, offers no value of your own, also no "today" for a date: its options are
`I'll type it` and `Leave it for now`, and the user types the value as the free-text answer. A picked option label
is never a value: `Leave it for now`, or `I'll type it` with nothing typed, is no answer, so save
nothing for that item, and it stays open. Write no text before the first question but
[Asked again](#asked-again)'s line, and never list the items in text. After the answers, save the real answers as § 7 says. The reply then is
these parts, in this order, and no other text:

1. The *What I drafted*, *I assumed* and *Check before issuing* blocks and the *When you issue*
   steps of [The reply](#the-reply).
2. "Saved your N answers.", with N the saved answers only ("Saved your answer." for one). With
   none, leave the line out.
3. While items are open, this line word for word: "N things still need you. Say when, and I'll
   ask again." ("1 thing still needs you." for one). Nothing goes between its two sentences.
   Else § 8.
4. The close, alone on its line, as part 3 of [The reply](#the-reply) says.

Outside § 8's review, the reply names no item, field, value or check message, except in its
*Check before issuing* lines, and lists no item after the part 3 line: the user just saw them in the questions, and "Say when" asks them again.

At a US company:

```
**What I drafted**
- 1 holder: Alex Rivera, an existing stakeholder.
- 1 option grant on the 2024 plan; no [board consent](https://support.carta.com/s/article/issuing-option-grants-through-board-consent) covers it yet. A board consent is a written approval that your directors sign, in place of a vote at a meeting.
- Exercise price $1.50 from the [409A](https://support.carta.com/s/article/need-409a-valuation) of 06/30/2026; 500,000 options left in the pool. A 409A is an independent appraisal of the fair market value (FMV) of one common share. An exercise price below it can cause tax penalties.

**I assumed**
- Issue date 11/30/2026 — today in Carta
- Exemption Rule 701 — Carta's default

When you issue: Dana Cole signs each grant, then 1 holder gets an email to accept.

4 things still need you. Say when, and I'll ask again.

<the close, as § 12 says>
```

### Asked again

The card above stays open: the build draws it once and a card save draws none. On a later turn of
this run, draw it again only when the message turns to its open questions ("I already answered
them", what's left, what you need, review, issue or carry on), or a set's last read this turn
(after any save or check it makes, else § 8's) has an `open_inputs` entry no card has asked.
Then:

1. Save each answer the message gives ([§ 7](#7-answers)).
2. With one set, read `cap_table:get:draft_set_companion`. With several, read
   `cap_table:get:issuance_companion` once (each set's `open_inputs` count and `revision`), then
   `cap_table:get:draft_set_companion` for each set whose count is above zero. With no
   `open_inputs`, go on to [§ 8](#8-issue).
3. One `need_input` card ([The card](#the-card)) with one item per `open_inputs` entry and no
   other, each set's items with that set's read's `revision`, in The card's form. Then reply
   with only: the answer if the message asked about something else, the lines part 2 of
   [The reply](#the-reply) gives, and the close if the turn wrote
   ([§ 12](#12-end-every-turn-that-wrote)), naming no item, field or value. With no card host,
   say only "We still need these N answers before we can continue." ("this answer" for one),
   naming no item or value, then ask them as [No card host](#no-card-host) says.

A message about something else, such as a value you used, the vesting or the page, gets its
answer and no card, and the answer names no open item: the card above still stands. A `Saved in
the card` context is never a reason on its own.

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

## 7. Answers

**Saved in the card.** Card context that starts `Saved in the card (<type> draft set N, revision
R):` comes with the user's next message, one block per set. Each lists values the card saved on
the set of that `security_type` and `draft_set_id` (two types can share an id), with their
sources. Don't save those values and don't call `draft_set_sources` for them: make one
`cap_table:mutate:validate_drafts` call per block, on its set, and keep the revision each returns.
When the card saved a document set, attach its one-holder files again as
[§ 5](#5-build-the-draft-set) step 5 says. Then read the sets and answer as
[Asked again](#asked-again) says: the answer names none of the open items.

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

After either path, a check warning on a value the user just gave, in the card or in the chat, is
no item and no *Check before issuing* line: the user chose that value, and the page shows the
warning. A check error on it is an item.

`new_person` on a which_person item: save the row's `name` and `email`, no `stakeholder_id`. On
an option grant, a choice the board consent doesn't approve: say the row will be held for board
approval, and offer to draft an amended consent.

Never start a second draft set of this type. The app follows each save by itself. The reply
still ends as [§ 12](#12-end-every-turn-that-wrote) says.

## 8. Issue

The first time no input is open on a set, in a turn that saves the last answer to an item a card
or question asked on it, and in a later turn whose message asks to review or issue, go on to
[The review](#the-review), then the close. A reply in the turn that built the set starts with
part 1 of [The reply](#the-reply), one time; § 8 adds it in no later turn.

### Optional columns

An **optional column** is a `field_spec` field with `required` false, not `hidden`, with no
`default_value`, that [payload-reference.md](payload-reference.md) does not mark *not collected
by carta-issuance*. For an RSA, a common-class certificate set or a preferred row that names a
conversion, the four payment columns are one optional column, "How the holder paid".

Beyond the gaps [§ 5](#5-build-the-draft-set) finds, never offer or ask a `field_spec` field
with `required` false: no question, card item, count line or close names one. A value the files
or prompt give for one is saved with its source, as [§ 5](#5-build-the-draft-set) says. When the
user names an optional column in their own words, save the value they give as
[§ 7](#7-answers) says. With no
value given, ask it for every row, one item per row, in a `need_input` card
([The card](#the-card)) on a card host, else as [No card host](#no-card-host) says: a `pick_one`
with the field's `values` and `enum_labels` when it has them, else a `type_value` with `input`
from its `type`, each `body` saying the column is optional; "How the holder paid" is asked as
[certificate-fields.md § Payment](certificate-fields.md#payment) says. Save the answers as § 7
says, with
`added_by_you` sources. An optional row left empty is no open input. Asked which optional columns
there are, name the set's empty optional columns by `label`, in one line, and ask nothing.

### The review

**Where the issuance app shows**, the app's **Review and issue** is the one gate. Once no input is
open and the check is clean, say these words, and no other sentence about the check or the
issue: "All set. Review the draft set in the app and issue it there with **Review and issue** at
the bottom of the page.", saying **Review and hold** in its place when every row waits for the
board. Never
issue it from the chat there. For each set where [mutate-recovery.md § Missing
signatory](mutate-recovery.md#missing-signatory) applies, the app does not let the set issue: say that section's
words for that set in place of its All set line. Other sets keep theirs.

**Name a button only as the app shows it.** **Review and issue** opens a review whose button
reads "Issue <count> <type name>" ("Issue 1 profits interest"). **Review and hold** opens one whose
button reads "Hold <count> <type name> for board approval". The type name is the company's name for
the type. Never make up a button name.

**Once you told them to issue in the app**, call `cap_table:get:draft_set_companion` once with
`wait_for_issue: true`. `issue_state` `done`: say [What issued](#what-issued), then the **What
happens next** list of [issue-and-close.md § On success](issue-and-close.md#on-success), from the
read's `next_steps`, or with none from the `issue_summary` of your last read before you told them
to issue, then [§ 10](#10-follow-through). `failed`: say the app shows why. `running`: say the app
is still issuing. Null: if `status` is `issued`, `partially_issued` or `pending_board_approval`,
close on it with § 10; otherwise say the set is not issued yet.

**Elsewhere**, read `cap_table:get:draft_set_companion`, then preview the issue as
[issue-and-close.md § The preview](issue-and-close.md#the-preview) says. Unless the preview is
blocked or [mutate-recovery.md § Missing signatory](mutate-recovery.md#missing-signatory) applies,
ask one `AskUserQuestion` naming the preview's `revision`, word for word: "Issue revision 7?", one
per set, led by its `set_label` when there are several sets. Its Issue
option's `preview` holds the review, with `issue_summary`'s agreement, signatories and holders to
email from the read, and the preview's `summary`. Never print the review as prose before the
question: the host shows that prose only as a one-line summary. Once confirmed, apply the plan,
read its job with `cap_table:get:task`, and on success read the set with the job's `task_id` as
`issue_id`, as [issue-and-close.md § Apply the plan](issue-and-close.md#apply-the-plan) says. Not
confirmed: in the turn that built the set, part 1 of [The reply](#the-reply) first; then "The draft set is still a draft. Nothing is issued yet." and the close
([§ 12](#12-end-every-turn-that-wrote)). Later turns add no *What I drafted* block.

**Asked what Issue does** (who signs, who gets an email): answer with the latest `on_issue` or
`issue_summary.steps` (none: its `sentence`), numbered when there are several. Asked to issue
securities whose documents the holders already signed, with no request to accept: say plainly
that Carta can't. Only when asked.

#### What issued

The read's `issue_result`: its `detail` word for word, then each `issued` row's `label` and
`holder_name`. Its `board_approval` is the step for the `held` rows: `create_consent`, create
the board consent; `view_consent`, view the board consent; `ask_board_admin`, only a board admin
can create it. Its `rule_701_disclosure` is the Rule 701 disclosure the issue created: nothing
goes out to sign or accept until a company admin sends or skips it. Where the issuance app shows, the
app shows each step; elsewhere link its `url`. With no `issue_result`, say the `status` only.

**Each turn on this set**, before any write and before you say whether it issued, read
`cap_table:get:draft_set_companion`. Its
`status`: `issued` or `partially_issued`, say what is still to do from its `next_steps`, as [What
happens next](issue-and-close.md#on-success) items 1 and 2 and its line for both counts at 0 say,
and close; `pending_board_approval`, say the set is held for board approval; `draft`, carry on. For
each `edited_in_drafts` value, say once "I saw you changed <title> for <holder> in Carta", and keep
it. When it is Documents, attach the one-holder files again as [§ 5](#5-build-the-draft-set) step
5 says. Ask its `open_inputs` as § 6 [Asked again](#asked-again) says, and save the answers by
`payload_key`.

## 9. Several types in one run

When the files and prompt hold two or more of the types with an issuance page, build each in
this run, not one type with the others as follow-ups.

1. `cap_table:get:issuance_init` once per type, with that type's `security_type`.
2. Build one draft set per type with that type's § 5 steps 1 to 6. Never start a second set of
   one type. The company check of § 5 covers the documents of every type: the documents on hand
   are checked together before the first type's save, and a later document before the save that
   uses it.
3. One card for all the sets with items, with the sets that have none as its `other_sets`
   ([The card](#the-card)), then one reply for every set, as § 6 says: one *What I drafted*
   block, its lines for each set starting with the set's `set_label`, then one *Check before
   issuing* block, each line starting with its set's `set_label`, then each set's own *When you
   issue* steps, then the close.
   Each set has its own steps, also when the signers are the same.
   With no card host, each question starts with its `set_label`.

The app shows an Overview and one tab per type: each pending tab becomes its set's tab as
[the issuance app](#the-issuance-app) says.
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

Close as the skill does, and say where the files went: "the 5 source files are in Issuance
documents", adding "and corporate documents" when one was filed as `Document`. For each set
with a one-holder file whose last `draft_set_attachments` call came after any save of that set
that sent `document_set_id` and after any Documents change `edited_in_drafts` reported, add "Each
holder's own document is on their grant." when the call put one on every issued row of the set,
else "<holders>'s own document is on their grant." naming the holders whose rows it put one on.
For any other set with a one-holder file, say nothing about these files. Name a one-holder file the
attach refused, and ask the user to add it to that security in Carta. Name any file not
filed, say in one line why (if its upload could not run, as `upload_url`'s `post_blocked` says,
else its `not_filed` reason), and ask the user to upload it to Issuance documents. On a card host, one `view_remote_inline`
with `name: cap_table:view:draft_set_card`, params `corporation_id`, `card: suggestions` and 2 or
3 of the `items` ({id, title}) below. Elsewhere, one line naming them. A tap is only a chat
message; act on it:

- **Remind <signer> to sign**, when [issue-and-close.md § On
  success](issue-and-close.md#on-success) step 4 offers it: preview
  `cap_table:compute:signatory_reminder_preview` with `company`, `security_type` and
  `draft_set_id` (send its `thread_id` on any rework), show the `summary` and each email side
  effect for approval, then call `cap_table__mutate__apply_plan` with `company`, `plan_id` and
  the unchanged `summary`. On `status: applied` (`labels` holds the reminded signatory names):
  "Sent <labels> a reminder in Carta." On `plan_stale` or `plan_expired`: preview again and ask
  again. With no apply tool: send nothing and say so. On a blocked preview, quote each failed
  check's `message` and ask no approval.
- **Show the updated cap table**: `cap_table_chart` with `corporation_id`.
- **Draft emails**: one draft per new holder with the user's own email draft tool. Never send.
  No such tool: write them in the chat.

While the issue result has `rule_701_disclosure` ([§ What issued](#what-issued)), offer no card:
only one line offering to show the updated cap table.

On later turns, the read's `next_steps` says what waits on a corresponding interest, who still
signs and how many holders still accept;
`cap_table:list:securities` with the type's `type` and the set's holders shows each status. To
remind holders, preview `cap_table:compute:acceptance_reminders_preview` with the set's issued
security ids, drop each blocked id, say why, preview again, then `cap_table:mutate:apply_plan` once
confirmed.

## 11. When a command is refused

Carry on silently: `draft_set_sources` refused twice, skip sources, and with
[the issuance app](#the-issuance-app), for a set a save just gave its `draft_set_id`, render it
now: one `view_remote_panel` with the run's `sets`; a file not filed, its
sources have no `file_id`; no `view_remote_inline`, ask in the chat; a view refused with
"Use <tool>(...)", load that tool and call it once, as it says. Send a refused
`draft_set_sources` call again once, and each `dropped` cell again once, under the key its
`problem` names. After a refused or lost first call with rows, send the cells that still need a
source in each row's own `fields`, its shared cells too, and never `shared.fields` again.

A refusal that has a row in [mutate-recovery.md § Errors on any call](mutate-recovery.md#errors-on-any-call)
is not the issuance page being unavailable: stay on this run, and do what its row says.

A `prepare_drafts` or `save_drafts` row with an `error {code, field, message}` is not saved: say
its `message`. With a `field`, fix that field and send the row again with its `draft_pk`; with no
`field`, do what the `message` says and do not send the row again as it was. A top-level `error`
saved no row: say its `message`, and do not send the set again.

## 12. End every turn that wrote

A turn that wrote made at least one successful `prepare_drafts`, `save_drafts`,
`validate_drafts`, `draft_set_sources`, `resolve_duplicate_stakeholder` or `apply_plan` call. Where
the issuance app shows, end its reply with "The draft set is open beside the chat." Claude can keep
the app on its card in the chat, so in a reply that rendered it that last line is "The draft set is
open beside the chat. If you don't see it, select its card in the chat." With no app
host, end a turn that leaves the set a draft with `When you are ready, say "issue them".`, as
[issue-and-close.md § Say what is live](issue-and-close.md#say-what-is-live-after-every-write)
says. At a terminal state, close as [issue-and-close.md § Closing](issue-and-close.md#closing)
says, or for a type in [other-types.md](other-types.md) as its § Close says.

One close per turn, even when the turn made several writes. Only a closing question may follow
the close: a question at the end of the reply, such as § 8's. The § 6 card comes before the
reply's text, so the close stays the last line of that text. An `AskUserQuestion` answer comes
back in the same turn, so the close goes at the end of what you write after it.

A turn whose writes all failed changed nothing: end it with no close and no address.

No `wrap_up` action, or any other next-step button, answers, opens or points at the card, such as
"Answer in the card": a button only sends its label as a chat message. The user answers in the
card.

## The issuance app

With `companion.issuance_app` on an app host, the issuance page is an app beside the chat. Each
render stays in the chat, so render it only at these times:

- **Render it** as the result's `next_step` says. `issuance_init`'s step renders it once for the
  run, before the first save, with each type of the run as `<type>:pending`: then, in the same
  turn and with no reply first, read the files and save the drafts. Each pending tab becomes its
  set's tab by itself once a save gives the set its `draft_set_id`, or once the read of
  [an existing draft set](#an-existing-draft-set) of its type keeps that set. That save's result asks for
  the sources first. The first `draft_set_sources` result after it says the app already shows the
  set, or, when the app could not show it, leads with the render.
- **After a later save that gives another set its `draft_set_id`**, record its sources, then do as
  that sources result's `next_step` says.
- **When the user asks to see the page**, render it again at once: one `view_remote_panel` with
  the run's `sets`, no other call first, and no link.
- **On [an existing draft set](#an-existing-draft-set)**, show it once, at that section's step 4,
  as `cap_table:get:issuance_companion`'s `next_step` says: no save gives the set its
  `draft_set_id` in this run, and an app already rendered with the type pending takes the set
  from the read.
- **After any other save, render nothing.** The app shows it by itself.

A card message that asks where a document says a value: name the set's tab and the cell to select
in the app, and save nothing.

**No `view_remote_panel` after one `ToolSearch`, or this chat's `issuance_init` answered with a
`companion` that has no `issuance_app`**: there is no app and no page. Go on in the chat: review and
issue as [§ 8](#8-issue)'s *Elsewhere* says. A request to see the page, or where a document says a
value, gets an answer in the chat: the file, page and quote from the sources you recorded.

## Words

Until issued it is a **draft set**, never an issuance. After, say Issued or Held for board
approval. No ids in your text except `set_label`.
