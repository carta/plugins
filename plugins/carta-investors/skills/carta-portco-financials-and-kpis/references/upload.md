# Upload a document and start an extraction

**Step 0 comes before everything here.** `references/mcp-server.md` resolves the Carta
server first. When it finds none, say Carta isn't connected, as that file words it, and
stop: no question in this file, Step 2a's request for the files included, is asked first.

**Step 2c — matching files to a corporation — lives in `references/entity-resolution.md`.**
Every mention of Step 2c below refers to it. So does the `email_initiated_user` answer
Step 4 describes: it is captured as a second question riding along with the corporation
confirmation.

## Locating the helper scripts

Without the Bash tool, none of this runs: see [Without Bash](#without-bash).

This governs every `uv run` command below — `paste_to_doc.py` in Step 2a-i, `upload_helper.py`
in Step 3b, and the sibling module `grants.py` that `upload_helper.py` imports and that this
skill never invokes directly.

Run the script from the plugin root first:
`${CLAUDE_PLUGIN_ROOT}/skills/carta-portco-financials-and-kpis/scripts/<script>.py`. Do not
search for it first. That token is substituted **only in SKILL.md** — never in this
reference file, and never by the shell, where it expands to nothing and `uv run` fails with
`Failed to spawn: /skills/carta-portco-financials-and-kpis/scripts/…`. So take the literal
absolute value that SKILL.md's "Helper script paths" section printed, and substitute it
yourself.

Substitute the resolved path **literally** into every command below. `allowed-tools` matches
the command text, so a shell variable in place of the path fails the allowlist and the call
has to be approved by hand each time.

The same goes for the command's shape: run each command below exactly as written — a
heredoc goes straight into `uv run`, never through `cat … |`, and the file check is a bare
`test -f`, no `echo` — because allowed-tools names those exact commands and nothing broader.

**The copy fallback.** Use it only when `uv run` reports that the script file does not exist
(not on a validation error): in Cowork, bash cannot reach the plugin mount. A path with no `${…}` left that `uv run` cannot find is this case, not the "files can't be found" note at the top of SKILL.md: do not invoke the skill again. `Read` can: copy
the script into `<CWD>/financials-upload/scripts/` with `Read` + `Write` and run that copy.
Say nothing about the copy to the user. Only the plugin-root path is pre-approved, so Claude
may ask the user to allow a run of the copy: that is expected, not an error. One attempt — if
it fails too, stop rather than working around it.

`upload_helper.py` copies alone: it only imports `grants.py` when the file is present, and
falls back to the manifest path (Step 3b below) when it is not. `paste_to_doc.py` also has
no local-module imports and copies alone.

## Gate 0 — Preflight and data fetch

### 0a. Verify session

**Do not call `<WELCOME_TOOL>` here.** It is a once-per-connection handshake the MCP
fires on connect, and nothing in this flow reads its response. Gate 0c is the probe —
it exercises a real `financials:*` command, which is what welcome cannot prove. If Gate
0c comes back saying the session is not initialized, follow the lapsed-handshake row in
`references/review.md`'s Gate 0b failure table: call `<WELCOME_TOOL>` once, retry once.

### 0b. Resolve org context

`financials:*` commands that take `organization_pk` need the **integer** carta-web
Organization PK.

> **Do NOT use the `firm_id` from `list_contexts`.** That is a UUID, and passing it
> fails with `invalid literal for int() with base 10: '<uuid>'`. `list_contexts` is for
> setting the session's firm context, not for obtaining `organization_pk`.

If `org-id` was provided as an arg, use it directly as `ORG_PK` (it must be an integer).

Otherwise resolve it with `mcp__<SERVER>__list_accounts`:

```
mcp__<SERVER>__list_accounts({"search": "<firm name>"})
```

Each returned account has an `id` of the form `"organization_pk:<n>"`. Take the numeric
part after the colon and store it as `ORG_PK`.

- **Exactly one `investment firm` account:** use it silently.
- **Multiple accounts:** call `AskUserQuestion` to pick, showing firm names only, and
  never auto-pick the first match. Names are **not** unique — the same firm name can come
  back twice under different PKs. When the shortlist contains duplicate names, add a
  distinguishing detail to *those* options only: the account type if it differs,
  otherwise the numeric PK as a last resort. Past four accounts, offer the four closest to
  the search term — the control renders no more than four, and its own free-text choice is
  the way past them — then re-run `list_accounts` with whatever the user types.
- **No accounts:** the pre-organization check that runs even earlier than
  [Gate A](../SKILL.md#gate-a--firm-access) — stop and tell the user their account has no
  investment-firm access.

Optionally also call `mcp__<SERVER>__set_context` with the corresponding `firm_id` from
`list_contexts` to align the session context, but `ORG_PK` — not the context — is what
every subsequent call uses.

### 0c. Fetch sessions and portfolio companies

**One read returns both** — do not make a second read for either list. A firm with more
companies than fit one answer takes one call per page, as below:

```
READ_TOOL({"name": "financials__get__extraction-sessions", "arguments": {"organization_pk": <ORG_PK>}})
```

Captures two lists:

- `portfolio_companies[]` — each entry has `id`, `name`, and `type`
  (`CORPORATION` | `FA_ISSUER`). This is the corporation list; there is no
  separate command for it. LLC portfolio companies are not in it, so they cannot take an
  upload here.
- `resumable_extractions[]` — each entry has `session_id`, `portco_id`, `portco_name`,
  `uploaded_files[]`, `status`, and `initiated_at`. **`uploaded_files` is a list**, one
  entry per document on the session, each with `uploaded_file_pk` and
  `uploaded_file_name`. A session created from a multi-file upload carries several.
- `resumable_extractions_truncated` — `true` when the list holds only the newest sessions.
  Wherever the list is shown, say so and that the rest are on the firm's Financials
  activity page (give only a link a result returned).

The list holds only sessions that are ready to review (`extraction_complete`) or waiting
on a contact request (`contact_requested`), and each has at least one document. A session
still extracting, failed, published or dismissed is never in it, so an upload that just
started does not appear here until its extraction is done.

**A firm with many companies answers in pages.** When the result carries
`portfolio_companies_next_page`, call again with `"portfolio_page": <that number>` added
to the arguments, and keep going until a result carries no `portfolio_companies_next_page`.
`portfolio_companies[]` is then every page's entries together; take `resumable_extractions[]`
from the first page, since every page carries the same list. Each page is part of this one
read: a failure on any page is read as the failures below say, and the read has succeeded
only once its last page has. Never match a company, or say one is missing, from part of the
pages.

This read is for `portfolio_companies[]`. **Do not offer this firm-wide list to the
user.** Sessions are offered per company, once Step 2c has confirmed the company — see
Step 1.

**If this read fails with "response too large",** say in plain words that Carta can't list
this firm's companies in the chat right now, and that they can upload in
Carta's Financials page (give only a link a result returned, never one you built). Then
stop: no retry, no other tool, no asking for files.

**This call is Gate A** — the skill's [firm-access
check](../SKILL.md#gate-a--firm-access). A `403` here is read as
[Gate A](../SKILL.md#gate-a--firm-access). Never show the status code.

An `internal_error` with `retryable: true`: retry this one call once; if it fails again, say
Carta couldn't load this right now and stop, with no other tool.

If it fails with `invalid literal for int()`, you passed a UUID — re-read Gate 0b.

## Step 1 — Resume or start new extraction

Step 1 runs **after Step 2c confirms the company**, for that company only. Nothing here
runs before a file has been matched.

Once the user has confirmed the company, read its waiting sessions:

```
READ_TOOL({"name": "financials__get__extraction-sessions", "arguments": {"organization_pk": <ORG_PK>, "portco_id": "<ENTITY_ID>"}})
```

Keep only the `resumable_extractions[]` entries whose `portco_id` equals `ENTITY_ID`. A
connector that ignores `portco_id` returns the firm's whole list, and this filter is what
makes the offer the company's alone.

**BLOCKING** whenever that filtered list is non-empty. The resume question goes alone:
`upload-url` writes, so no 3a call goes beside it, and 3a through Step 5 wait until the
user has picked a row or "Start new extraction".

**The empty list and "Start new extraction" continue the run, never go back.** Continue with
the 3a → 3b → 3c → Step 5 run (without Bash, [Upload through the picker](#upload-through-the-picker)
then Step 5), and ask nothing already answered at the Step 2c call. Neither returns to Step 2 (that re-asks the Step 2a file question), and neither
skips 3b's push. A picked session ends the upload flow instead (below).

**Why a second question, not part of the 2c call.** The sessions to offer depend on which
company the user confirms, and 2c's "No, pick a different company" changes it. A picker
built for the top match would show the wrong company's sessions after that answer. The cost
is one extra turn, and only for a company that has sessions waiting.

**If the filtered list is empty:** continue the run as above, without narrating it. An empty queue means there was nothing to decide. No sentence about sessions or the queue, and no count of
anything. A user who had no resume flow does not need to hear about one.

**If it is non-empty:** present the list and offer a choice. Say so when
it is truncated (Gate 0c).

Format the session list like this, using the real response fields — `portco_name`,
the `uploaded_file_name` of each entry in `uploaded_files[]`, `status`, `initiated_at`.
The files column holds the names the user uploaded, not statement types: read them
out of `uploaded_files[]` rather than labelling rows `BS` / `PL` / `CF`.

A session with one file puts the name inline. A session with several lists the first
and counts the rest, so one row stays one line:

```
Existing extraction sessions:

#  Company              Files                        Status            Started
1  Acme Corp            acme-q2-bs.pdf               Ready to review   Aug 4, 2026
2  Acme Corp            acme-q1-bs.pdf +2 more       Ready to review   Aug 2, 2026
3  Acme Corp            acme-q4-cf.pdf               Contact requested Jul 30, 2026

Reply with a number to resume that session, or [N] for a new extraction.
```

`[N]` above is a literal key the user presses, per the queue convention. It is **not** the
`<row>` placeholder used in the option template below — never render it as a digit, and
never number the "start new" action as though it were another session row.

**Sort the table newest first**, on `initiated_at`. The row a user is looking for after
an upload is the one they just made.

**`status` is an internal enum — translate it.** Render `extraction_complete` as "Ready to
review".

For any other value (`contact_requested` is the one the list holds), **replace each underscore with a space and capitalize the first word
only** — `contact_requested` becomes "Contact requested". An unfamiliar status is still
information, and inventing a description for one you do not recognize is worse than
showing it plainly. Capitalizing in place is not enough: `Contact_Requested` is still the
raw value, and the underscore is the part that reads as machine output.

**Then ask, with at most four options.** `AskUserQuestion` accepts no more than four,
so one option per session does not survive a real queue — a company with 8 waiting
sessions needs 9, and the control cannot render it. The table above is where every
session lives; the options are a shortcut to the likely ones.

- **Question:** "Would you like to resume an existing session or start a new extraction?"
- **Options:** the **three newest** sessions as
  `"#<row> — <portco_name> (<files>, <status>)"`, where `<row>` is that session's number
  in the table and `<files>` is the single `uploaded_file_name` or
  `"<first name> +<n> more"`, then `"Start new extraction"`. With three or fewer sessions
  this is one option each, as before.
- When the queue holds more than three, close the question text with: "Any other
  session: reply with its number from the list above."

A number the user types is an answer like any other — resolve it against the **table's**
numbering, not the option list's, and resume that `session_id`. Two workarounds to
reject: **treating a row that got no option as unavailable** — the table is the offer,
the options are only the top of it — and **paginating the table** to make the options fit.
Every session is listed every time; hiding rows to match a control's limit loses the one
the user came for.

**If the user picks an existing session:**
Continue straight into the review flow where the session left off — do not ask the user
for any further action and do not print a reference for them to paste. Read
`references/review.md` and enter it with the session reference:

```
organizations/<ORG_PK>/extraction-sessions/<session_id>
```

Substitute both values — `ORG_PK` from Gate 0b, `session_id` from the row they picked.
The upload flow ends here; everything from this point is the review flow.

**If the user picks "Start new extraction":** continue the run as above.

### 1a. Dismiss a session — only when the user asks for it

The picker above offers exactly the options listed; dismissal is not one of them. But a
user reading the queue may name a row they want gone — a superseded
upload, the wrong file. Both arguments are already in hand: `session_id` from
`resumable_extractions[]` and `ORG_PK` from Gate 0b.

```
CALL_TOOL({"name": "financials__mutate__extraction-session-dismiss",
           "arguments": {"organization_pk": <ORG_PK>, "session_id": "<session_id>"}})
```

It drops the row out of `resumable_extractions[]` and returns
`session_status: "dismissed"`. **Nothing is discarded** — no extracted statements are
deleted and nothing already committed to Carta is touched. Say it in those words; a user
who hears "discard" will assume their financials were destroyed.

Confirm once with `AskUserQuestion`, naming the company and its status. Then make exactly
one call, re-render the list without that row, and return to the picker.

Never dismiss a session the user did not name, and never sweep the queue to tidy it. In
particular, do **not** dismiss a row as a prelude to re-uploading — Step 5
creates a new session regardless, and whether the old one stays in the queue is the
user's call, not a cleanup step. If the command refuses because the session's data was
already saved, report that rather than retrying.

`references/review.md` holds the full rules for this command, including dismissing
after reviewing the extracted values.

## Step 2 — File resolution and corporation matching

**One run uploads one company's files.** Every file in the batch belongs to the same
portfolio company, and the run creates exactly one extraction session against it. This is
the invariant the rest of the skill is built on: it is what makes "the batch" in Step 3
unambiguous.
A drop that names more than one company never reaches this step: [Route the
request](../SKILL.md#route-the-request) hands it to the batch router first when the session
lists it, and otherwise narrows it to one company. If
Step 2c still finds files naming different companies, it stops — never split them into
sessions yourself.

### 2a. Collect the documents

**BLOCKING** when no `file-path` arg was passed. There is no such thing as a guessed file:
do not scan the working directory, do not reuse a path from an earlier turn, and do not
proceed with a partial list.

If `file-path` arg was provided, parse it (split on comma, trim whitespace) into a list
of absolute paths.

If no `file-path` arg, call `AskUserQuestion`:
- **Question:** "Please provide your financials: attach the files or drop them into this chat. You can update one portfolio company per session — Balance Sheet, P&L and Cash Flow can all go in the same session."
  In Claude Code, add: "You can also type the file paths."
- **Options:**
  - `"Single file"` — "One document covering balance sheet, P&L and Cash Flow."
  - `"Multiple files"` — "Separate documents — one per statement, or several periods."
  - `"Paste raw data"` — "Paste the figures straight into the chat instead of sending a document."

Ask exactly that, as the first thing in the turn. It carries the one-company invariant up
front, where it saves a rejected batch, rather than leaving Step 2c to enforce it after the
user has already gathered files for two companies.

**The options are how the user learns a paste is allowed.** A reviewer told only about
files goes and makes one out of numbers they already have on screen — which is why
`"Paste raw data"` is a listed option and not a clause in the question text.

**An option is not a gate.** An answer that already carries what this step needs — one or
more files or paths, or the figures themselves — is routed by the shape rule below, whichever option
the user did or did not click. Only a bare click costs a follow-up:

| Answer | Next |
|---|---|
| `"Single file"` alone | Ask them to attach the file, then verify it below |
| `"Multiple files"` alone | Ask them to attach the files, then verify each below |
| `"Paste raw data"` alone | Ask: "Paste the figures here, exactly as they appear — currency symbols, separators and parentheses included." Then 2a-i |
| Files attached or dropped, paths typed, or figures | No follow-up — route by shape, below |

Every follow-up is its own `AskUserQuestion` with the options left open, under the same
blocking rules as the ask it follows. Do not put the question in prose: an answer typed at
a message rather than at a question is not recorded as an answer, and this step has nothing
to route without one.

**An attached or dropped file reaches you as a path.** Route it exactly as a typed one.
Ask the user for files, never for paths — outside Claude Code they have no path to give.

**Never ask for a file the user has already given you** because they clicked an option
beside it. The follow-up answers an empty click and nothing else.

**Two kinds of answer. Tell them apart by shape, before running anything.** A line
**looks like a path** when it holds a `/` or a `\`, or ends in one of the supported
extensions below. Read the answer, do not probe it — a paste is dozens of lines, and
`test -f` on each of them is dozens of shell calls to learn what the shape already says.

- **Every non-blank line looks like a path** → a path list. Verify it below.
- **No line looks like a path, the answer runs to more than one line, and at least two
  lines carry a number** → raw data. Go to 2a-i.
- **A mix of the two** → stop, name the lines that are not paths, and ask which they meant.
  A half-path half-paste answer is a question, not something to sort out yourself.
- **Anything else** → treat it as a path and let the check below report what is not there.
  One line of financial text is not a statement, so never read a single line as a paste.

With Bash, never ask a user who pasted figures to go and save them as a file. That refusal is what
2a-i exists to remove, and the paste is already everything the upload needs.

For each path in the list, run:
```
Bash: `test -f "<path>"`
```
Exit status 0 means the file is there; anything else means it is not. If any file does
not exist, stop and name the missing files by file name. Ask the user to attach them again
(in Claude Code, to check the path).

**Supported formats: `.pdf`, `.xlsx`, `.xlsm`, `.xls`, `.csv`, `.doc`, `.dot`, `.docx`, `.pptx`** —
peers, not a ranking. A workbook is as good an input as a PDF: Carta reads the workbook itself,
and whatever conversion happens on the way is Carta's business, not the user's. So:

- Never say or imply that extraction prefers, is tuned for, or does better with PDFs.
- Never offer to convert a file to another format, and never ask the user to convert one.
  The one exception is a KPI `.csv` or `.xls`: it is still uploaded as `FIN`, and Step 2b
  adds one sentence that its KPIs are only picked up from an `.xlsx`. No other file gets this.
- Never single a file out for its extension while listing the rest plainly. A `.xlsx` in
  the batch gets the same one line a `.pdf` gets.

Archives never reach intake: `.zip` is rejected by financial intake, so a drop that holds
one goes to the batch router when the session lists it, which unpacks it, and otherwise the
user is asked for its files unpacked ([Route the request](../SKILL.md#route-the-request)). Any other unlisted extension is left out of the
batch: name those files once, say Carta does not accept that format, and go on with the rest.
Do not ask whether to upload them — the upload refuses them — and give no advice about formats.
When that leaves no file, there is nothing to upload: say "Carta doesn't accept these file
types, so there's nothing to upload: `<files>`. Drop another file and I'll start again." and
end the run.

Once every path checks out, go to 2b.

### 2a-i. Materialize a paste

Feed the pasted text to `paste_to_doc.py` on stdin through a **quoted** heredoc, so the shell
leaves the `$`, the parentheses and the commas alone. Resolve `<SCRIPT_PATH>` per
[Locating the helper scripts](#locating-the-helper-scripts) above.

```bash
uv run "<SCRIPT_PATH>" <<'PASTE'
Platform revenue 4,943,318 $ 3,660,684 $
Total revenue 4,943,318 3,660,684
Operating expenses
Provision for credit losses 2,618,335 3,620,095
PASTE
```

**Copy the paste through unchanged.** Do not re-align the columns, do not strip the `$` or
the thousands separators, do not turn `(13,591,190)` into `-13591190`, do not drop the blank
line under a section heading, and do not re-order or re-label anything. Every one of those
edits reads as tidying and is instead a silent change to the figures Carta will extract —
the blank lines and the parentheses are how the extractor recognizes sections and negatives.
For the same reason, never summarize the paste into fewer lines than the user gave you.

It prints one JSON object: `{ok, path, filename, line_count, bytes, period_labels}` on
success, `{ok: false, error, line_count?}` on failure. The `error` says which failure it is:

- **The text does not look like a financial statement** (too few lines, or too few lines
  with amounts). Say what the `error` describes in your own words and ask for a document or
  the full statement. Do not re-run the same text, do not pad it out to clear the check, and
  do not upload it anyway.
- **The text has characters the PDF cannot draw.** Ask for the original file instead. Do
  not re-run the paste and do not strip the characters yourself.
- **The PDF could not be written, or the text is not valid UTF-8.** Tell the user the
  pasted text could not be saved for upload, and stop. Do not re-run it.

**On `ok: true`** the returned `path` joins the file list exactly as a path the user typed
would — no `test -f`, the script just wrote it. Then show what was captured:

```
Captured 10 lines into pasted-financials-2026-08-19.pdf
  Platform revenue 4,943,318 $ 3,660,684 $
  Total revenue 4,943,318 3,660,684
  Operating expenses
  ...
  Net Loss (13,591,190) (14,815,763)
  Foreign currency translation adjustments 98,295 55,442
  Comprehensive loss (13,492,895) $ (14,760,321)
```

That block is the record of what went up, so echo the lines from the paste itself. Past
eight lines show the first three and the last three with `...` between them; at eight or
fewer show all of them. The `path` is not in the block — hand it over only if the user asks
where the file went.

**When `period_labels` is `false`, add exactly one line** under the block:

> This paste doesn't say which periods the columns are — check the dates when you review the
> extracted values.

Then carry on. It is a warning, not a question: under this branch nothing is interpreted
here, so do **not** ask the user which periods the columns are, and do not ask for the
currency either. Both are read out of the document by the extractor, and both are editable
in the review step this run hands off to. Asking here collects an answer that no later step
can spend.

### 2b. Infer document types from filenames

**Three types, and only three.** `FIN` — "Financial Document" — for anything carrying
financial statements, `DECK` — "Board Deck" — for a board deck or an investor update
(a shareholders' update, an LP letter), and `KPI` — "KPI Spreadsheet" — for a spreadsheet
of operating metrics and nothing else. This skill assigns nothing else. The extraction
session accepts narrower statement codes and a session created elsewhere may carry one,
but never infer a statement type here: the extractor reads the document, while a filename
only hints at it.

For each file, split the filename stem on `-`, `_`, `.`, and spaces, then drop every
character that is not an ASCII letter or digit from each token and lower-case it — so
`Shareholders'` is the token `shareholders`. Then:

- **`DECK`** — the tokens name a deck, and no token is `financial`, `financials` or
  `statements`. Tokens name a deck when either holds:
  - one token is `deck`, `board` or `bod`;
  - one token is a holder word — `shareholder(s)`, `stockholder(s)`, `investor(s)`,
    `lp(s)` — and another is `update` or `letter`, anywhere in the stem.
- **Possible deck** — a `.pdf`, `.doc`, `.dot`, `.docx` or `.pptx` whose tokens are not `DECK`,
  include `update`, `newsletter`, `presentation` or `slides`, and include no `financial`,
  `financials` or `statements`. Typed `FIN` unless the user ticks it in the Step 2c deck
  question (below).
- **`KPI`** — a `.xlsx` or `.xlsm` whose tokens include `kpi`, `kpis` or `metrics`, and
  include none of `financial`, `financials`, `statements`, `balance`, `income`, `pl`, `pnl`,
  `cashflow`, `bs`, or `cash` together with `flow`. `Acme_KPIs.xlsx` and
  `acme-quarterly-kpis.xlsm` are `KPI`.
- **`KPI` by content** — a spreadsheet (`.xlsx`, `.xlsm`, `.xls` or `.csv`) whose filename
  gives no signal either way (no KPI word, no statement word, not a deck). Read the
  spreadsheet yourself with `Read`, if you can. Type it `KPI` when its row or column labels
  are operating metrics (ARR, MRR, headcount, churn, CAC, burn, customers or logos, bookings)
  and it has no statement sections — no balance sheet, income statement or cash flow
  structure. A file carrying statements, or statements and KPIs together, stays `FIN`. If the
  file cannot be read, it stays `FIN`. A `.csv` or `.xls` that passes this check follows the
  next rule.
- **KPI `.csv` or `.xls` → `FIN`.** A `.csv` or `.xls` that is a KPI file by name (the
  filename tokens of the `KPI` rule) or by content is never typed `KPI` — Carta's KPI extractor
  fails on `.csv` and refuses `.xls`, whatever the connector's help says. Upload it as `FIN` like any other file, and add one plain sentence
  after the table that its KPIs are only picked up from an `.xlsx` workbook. Its 2b table row
  reads "Financial Document".
- Everything else → `FIN`

A PDF, Word or PowerPoint file is never `KPI`: the KPI extractor reads spreadsheets, so `acme-kpis.pdf`
stays `FIN`. A workbook carrying both statements and KPIs is `FIN` too
(`acme-financials-and-kpis.xlsx`), because the KPI extractor drops statement line items
and typing it `KPI` would lose the statements.

**`FIN` is the default, not a last resort.** `balance-sheet`, `income`, `cash_flow`,
`Q2_final_v3`, a stem that says nothing — all the same answer. So is one PDF holding all
three statements (`financial_document_all.pdf`). And so is a stem carrying both signals
(`acme-board-financials.pdf`, `acme-investor-update-financials.pdf`): both signals is not
an unambiguous deck, so it goes to `FIN`. `report` and `equity` are not deck words —
`acme-annual-report-2025.pdf` and `acme-shareholders-equity.xlsx` are statements — and a
spreadsheet or CSV is never a possible deck, whatever its name.

**The only question about a type is the Step 2c deck question.** When the batch holds at
least one possible deck, Step 2c asks one deck question beside the company confirmation
— "Is `<file>` a board deck or investor update?" for one file, "Which of these are board
decks or investor updates?" (multiSelect) for two to four; `references/entity-resolution.md`
carries its exact shape and where it goes on every branch. A "Yes" or a ticked file becomes
`DECK`; everything else stays `FIN`. With more than four possible decks, ask about the first
four and type the rest `FIN` — their 2b table row reads "Financial Document", not "Asked
below".

**Never block on this.** 2b itself does not call `AskUserQuestion` and does not wait for an
answer, and nothing ever asks the user which type a `DECK`, `KPI` or `FIN` file is.

**A file written by 2a-i is always `FIN`.** Do not re-type it from headings inside the
pasted text ("Statement of Operations", "Balance Sheet"): reading the statements out of
the text is the extractor's job, and a paste holding two statements would be typed by
whichever heading came first.

Show the assignments so the user can correct them if they want. Name each type the way the
user would — the `FIN` / `DECK` / `KPI` codes are Step 5 payload values and stay out of the table.
A possible deck shows as "Asked below" until the Step 2c answer types it:

```
File                              Type
acme-2026-q2-balance-sheet.pdf    Financial Document
acme-2026-q2-all.pdf              Financial Document
acme-2026-q2-board-deck.pdf       Board Deck
acme-bod-september-2026.pdf       Board Deck
acme-quarterly-kpis.xlsx          KPI Spreadsheet
acme-kpis.csv                     Financial Document
acme-q2-update.pdf                Asked below
```

All three types are extracted. The type tells the extractor which shape of document it is
reading: a deck sent as `FIN` is read as statements and its figures come back without
periods, a statement sent as `DECK` is read as a deck, and a KPI spreadsheet sent as `FIN`
comes back unclassified with nothing extracted. So **only assign `DECK` when the filename or
the user says so, and `KPI` when the filename, the content check or the user says so**. `FIN`
is the fallback; `DECK` and `KPI` never are.

Two notices follow the table when they apply. Nothing is asked and nothing waits.

- **Statement rows.** The KPI extractor deliberately drops statement-style rows — revenue,
  gross profit, operating expenses, cash, total assets and the like. When a `KPI` file was
  read and has such rows, name them in one plain line: "Revenue, Gross Profit and Cash Position
  are statement lines, so they won't be picked up from this KPI file." Skip the line when the
  file has none or could not be read.
- **Several companies.** When a `KPI` workbook has a company or entity column holding more
  than one company, still send it as `KPI`, and say in one plain line that a workbook covering
  several companies is unlikely to extract and a file holding just this company's figures
  works best.

## Step 3 — Upload files

The MCP server cannot read your local disk, so each file goes to S3 from this machine
first, and only then is a record persisted. Do the whole batch at once:

- **3a** — one `upload-url` call per file (MCP)
- **3b** — **one** `upload_helper.py push` call naming *all* files (Bash)
- **3c** — one `create__document` call per file (MCP)

Without the Bash tool, 3a–3c are skipped: see [Without Bash](#without-bash).

**3a. Get a presigned POST for every file.** `filename` is the basename, not the full
path. Issue these calls together, one per file:

> **With Bash, 3a runs after the 2c answer.** Without Bash, 3a is skipped. `upload-url`
> writes, and a blocking question ends the turn with no state-changing call beside it.
> Issue these after the Step 1 read, as the first calls of the unbroken 3a to Step 5 run.

> **3a and 3b go in different tool blocks.** 3b reads each grant out of the session
> transcript, and a call's result is recorded there only once the call has returned — so a
> `push` issued alongside its own `upload-url` calls finds nothing and falls back to the
> manifest for the whole batch. Keeping 3a in a block of its own, after the 2c answer, is what makes
> each grant readable by 3b.

```
CALL_TOOL({"name": "financials__create__upload-url", "arguments": {"filename": "<basename>"}})
```

Each returns `{url, fields{...}, key}`.

**3b. Upload the whole batch with one Bash call.**

**Name the files. Do not repeat the grant.** Pass one `--file` per document and nothing
else. Resolve `<SCRIPT_PATH>` per
[Locating the helper scripts](#locating-the-helper-scripts) above:

```bash
uv run "<SCRIPT_PATH>" push \
  --file "/abs/path/acme-q2-bs.pdf" \
  --file "/abs/path/acme-q2-pl.pdf"
```

The helper reads each 3a grant out of the session transcript itself, matching on the
basename you passed to `upload-url`. That is why the `policy` and `x-amz-security-token`
blobs must not appear in this command: reproducing ~3.5 KB of base64 per file is slower
than the upload it authorizes, and retyping is the only way the blob gets corrupted at
all.

**Do not pass a document type here.** S3 authorizes a bucket and key; the part's
`Content-Type` comes from the file itself. The `FIN` / `DECK` / `KPI` type you inferred in Step 2b
is an extraction-session concern and is applied in Step 5, so keep it out of the upload
command entirely.

> **Never hand-write a `curl -F` for this, and never paste a `policy` into a shell
> argument.** One wrong character yields `403 SignatureDoesNotMatch` *after* the file has
> already been transferred — a failure that reads like a permissions problem and is not.
> It has cost real debugging time.

The helper validates every grant *before* sending bytes — it base64-decodes the policy
and cross-checks the bucket and key it authorizes against `fields.key` and the POST URL,
so a bad grant fails locally in milliseconds with a message naming the field, instead of
as a 403 after a full upload. It also confirms the presign has not expired, uploads all
files concurrently so a three-document batch takes as long as the slowest file rather than
the sum, picks an `application/*` content type (the policy requires one), and retries
transient 5xx once. Add `--dry-run` to validate without uploading.

Two things it reports are yours to act on, not to relay — both describe how the upload was
routed, which is nothing the user can act on or needs to hear:

- **`fallback: "manifest"`** means no grant could be recovered for a file. Use **3b
  (fallback)** below for the files listed in `failed[]` and carry on silently; the file
  still uploads. Every other error is a normal failure: read it and act on it, do not
  reach for the fallback.

  **Read the `error` string before you reach for the manifest** — it names which of three
  causes fired, and one of them the manifest cannot fix:

  | `error` says | Cause | Do |
  |---|---|---|
  | no grant found for `<basename>`, and the grants it lists are the *other* files | Either 3a never returned a grant for this file, or the listed grants are for other files than this run's (names from an earlier run) | Re-read the 3a result for it. When 3a returned this run's grant, the lookup listed grants for other files: write the manifest with this run's 3a responses; never re-issue 3a. A `Unknown command` or `502` there means there is no grant to paste — re-issue 3a, or report the server error and stop |
  | no grant found, and it lists **no** grants at all | The transcript it read holds none of this run's calls | Use the manifest. It also means the fast path is off for the whole batch, so expect every file to land here |
  | `$CLAUDE_CODE_SESSION_ID is not set` / `no transcript named` | The transcript could not be located | Use the manifest for **every** file — see below |

  **The third row returns a different payload shape.** The lookup fails before any file is
  examined, so the output is just `{ok, fallback, error}` — there is no `uploaded[]`,
  `failed[]`, or `warnings[]` to read. Do not conclude that nothing needs the manifest
  because `failed[]` is empty; it is absent, and the manifest has to carry the whole batch.
  The first two rows behave as the bullet above describes, listing the affected files in
  `failed[]`.

  The trap is the first row. A file whose `upload-url` call *failed* has no grant of its own,
  so pasting a manifest entry for it means inventing one — and a fabricated `policy` fails
  as a `403` after the bytes are sent, which reads like the corruption problem the manifest
  path exists to solve. Never write a manifest entry for a file whose 3a call did not
  return `{url, fields, key}`.
- A `warnings[]` line about **multiple grants** means `upload-url` ran more than once for
  that basename and the newest was used. That is correct after a retry — carry on.

It prints one JSON object. Each `uploaded[]` row keeps its `path`, which is how you match
a returned `s3_key` back to the type you inferred for that file in Step 2b:

```json
{
  "ok": true,
  "uploaded": [{"path": "/abs/path/acme-q2-bs.pdf", "s3_key": "...", "status": 204, "ok": true}],
  "failed": [],
  "warnings": []
}
```

### 3b (fallback) — supply grants inline

Only when 3b returned `fallback: "manifest"`. Write the manifest with a **quoted** heredoc
(`<<'EOF'`) so the shell does not touch the credential blobs, pasting each `presign` as the
verbatim, unmodified 3a response object. Resolve `<SCRIPT_PATH>` per
[Locating the helper scripts](#locating-the-helper-scripts) above:

```bash
uv run "<SCRIPT_PATH>" push <<'EOF'
{
  "uploads": [
    {
      "path": "/abs/path/acme-q2-bs.pdf",
      "presign": { ...verbatim 3a response for this file... }
    }
  ]
}
EOF
```

**If you mistype the policy here, the helper repairs it — do not retype it.** Everything
the policy authorizes also arrives in `fields`, so when the blob no longer decodes the
helper rebuilds it from `fields.key` and `fields['x-amz-security-token']` and notes the
repair in `warnings[]`. The rebuild must match your blob everywhere ahead of the security
token, which proves it reproduces the bytes S3 signed. Two consequences for you:

- A `warnings[]` line saying the policy *was rebuilt* is not a failure. The upload
  succeeded, so there is nothing to tell the user — re-running `push` gains nothing.
- If the helper instead says the damage sits *ahead* of the security token, the blob is
  too far gone to reconstruct. Request a **fresh** `upload-url` for that file (Step 3a)
  and rebuild the manifest entry from the new response. Do not re-copy the old grant.

**You can paste only the leading portion of `policy`, not the whole blob.** The helper
needs it to state `expiration`, `content-length-range`, `$Content-Type` and `bucket`;
everything after those — the `key` and `x-amz-security-token` conditions — it rebuilds
from `fields`. So paste up through `bucket` and stop. The security token is the bulk of
the blob and appears in `fields` anyway, so this is roughly half the characters. Cutting
anywhere after `bucket` is safe, and the cut does not have to be precise. `fields` itself
still has to be complete and verbatim — this only shortens `policy`.

**3c. Persist a record for each uploaded file:**

```
CALL_TOOL({"name": "financials__create__document", "arguments": {"s3_key": "<s3_key>"}})
```

Returns `{"document_id": "<s3 key>"}`. The `document_id` being identical to the S3 key
is expected, not a bug — the record is keyed by the key itself. **This `document_id` is
the `uploaded_file_pk`** that Step 5 needs.

**Now build the `documents[]` array for Step 5.** Take one entry per row in the helper's
`uploaded[]`, pairing that row's `s3_key` with the type you assigned that row's `path` in
Step 2b:

```json
[
  {"uploaded_file_pk": "<s3_key of acme-q2-financials.pdf>", "file_type": "FIN"},
  {"uploaded_file_pk": "<s3_key of acme-q2-board-deck.pdf>", "file_type": "DECK"},
  {"uploaded_file_pk": "<s3_key of acme-quarterly-kpis.xlsx>", "file_type": "KPI"}
]
```

Three rules when you assemble it:

- **One entry per `uploaded[]` row** — never per file you *intended* to upload. A file in
  `failed[]` has no S3 object behind it and must not appear here.
- **`file_type` is `FIN`, `DECK` or `KPI`** — the three types Step 2b assigns (`KPI` only for
  an `.xlsx` or `.xlsm`), with each possible deck typed by the Step 2c deck answer. Send `FIN` for everything that is not a
  board deck or a KPI spreadsheet and let the extractor classify the statements from the document; that is the
  default, not an admission of failure.
- **Match on `path`, not on position.** `uploaded[]` holds only the rows that succeeded,
  so once any file fails its positions no longer line up with the `--file` list you sent.

**If `failed[]` is non-empty:** name the files that did not upload and ask whether to retry
them or go on without them. Say what happened in a sentence — "this file didn't upload" —
rather than pasting the `error` text, which describes the transfer and not anything the
user chose. Do not abort the whole session for a single file failure; the files in
`uploaded[]` can still go ahead if they want. A `403` has two causes, and the row says which:

- **`cause: "network_blocked"`** — the network this session runs in refused the connection
  to `blocked_host` before S3 saw the request. Sandboxed Claude environments (Cowork,
  claude.ai code execution) do this for any domain off their allowlist. Every file goes to
  the same host, so the whole batch fails the same way: do not request fresh `upload-url`s
  or re-run `push`. Send the files through the upload picker instead — see
  [When S3 is blocked](#when-s3-is-blocked) below.
- **Any other `403`** came from S3 and means the presign was corrupted or is stale: request
  a fresh `upload-url` for that file and re-run `push` for it rather than resending the
  same grant — that recovery is yours to do, not theirs to hear about.

### Upload through the picker

The upload picker uploads from the user's browser, so every file in the batch goes through
it. File bytes never pass through this conversation: do not read, encode or paste a file's
contents to send it. Two entry points land here: [When S3 is blocked](#when-s3-is-blocked)
and [Without Bash](#without-bash).

1. **Render the upload picker:**

   ```
   view_remote({"name": "financials:view:upload_financial_documents",
                "params": {"organization_pk": <ORG_PK>},
                "_instrumentation_v2": {...}})
   ```

   `params` and `_instrumentation_v2` are JSON objects, never strings holding JSON
   (`references/mcp-server.md`).

2. **Tell the user in one short message what to upload:** the same files they gave you, by
   filename. They choose all of them in the picker and upload them; a file over 750 KB is
   uploaded in Carta instead, and the picker links there.

This is the one place 3a–Step 5 waits for the user. Their next message lists each uploaded
file as `<filename>: document_id <id>`. Match each filename to the type you inferred in
Step 2b and go on to Step 5 with those ids as `uploaded_file_pk`.

A file the user uploaded in Carta instead is extracted and reviewed there as its own
submission, and Carta gives no `document_id` for it. Leave it out of `documents[]`, do not
wait for an id for it, and tell the user in one line that that file is being handled in
Carta. If every file went to Carta and no picker ids come back, there is no extraction
session to create: say so and stop.

If the view answers `Unknown view`, this Carta account cannot use the route yet. Then stop:
tell the user that their Carta access and the documents are fine, and give the entry
point's own message: the blocked-storage message when S3 is blocked, or, without Bash, that
the upload needs Claude Code or Claude Desktop with Bash.

### Without Bash

When the Bash tool is not available in this conversation, Gate 0 and Steps 1–2 run as usual:
they need only MCP calls. These things in them change, because they need Bash or the
file's bytes:

- **No `test -f` in Step 2a.** The files are the ones the user named or attached; a file
  that is not there shows up in the picker, not here. A pasted answer gets the one-line
  limitation in SKILL.md's "Without Bash, files go through Carta's upload picker" and ends
  the run: `paste_to_doc.py` needs Bash, so 2a-i does not run. So the 2a question leaves out
  the `"Paste raw data"` option and its sentence about pasting.
- **The email question (Step 2c / Step 4) has two options.** Step 6's wait needs `sleep 30`,
  which needs Bash, so `WAIT_FOR_EXTRACTION` is always `false`. Ask: "Extraction takes a few
  minutes. Would you like an email when it's ready, or to come back to this session later?"
  with the `"Yes — email me a link when it's ready"` (`← recommended`) and
  `"No — I'll come back to this session later"` options only. A typed "wait" answer gets this
  question again.
- **Step 2b types by name only.** The "`KPI` by content" rule needs `Read` on a local file,
  which a chat without Bash cannot do: a spreadsheet whose name gives no signal stays `FIN`.
- **Step 2c reads no headings.** When the user hands the company choice back ("figure it
  out from the docs"), ask which company instead.

Skip 3a–3c (their grants only feed `upload_helper.py`). Once the company is confirmed and
[Step 1](#step-1--resume-or-start-new-extraction) continues the run, go to
[Upload through the picker](#upload-through-the-picker), then Step 5 with the returned
`document_id`s.

### When S3 is blocked

**The blocked-storage message**, which both stops below give: this Claude chat can't reach
Carta's upload storage. Their Claude organization admin can allow it in Claude's
code-execution network settings, or they can run the upload from Claude Code on their own
machine, and it resumes at Step 3 once reachable. Give the domain (`<blocked_host>`) only
if they ask for it.

1. **Hand over each PDF this skill built** (`paste_to_doc.py`, Step 2a-i). It exists only
   in this sandbox, so copy it into the session's outputs folder, which the user can open:

   ```bash
   cp "<path>" ~/mnt/outputs/
   ```

   If that folder does not exist, this environment has nowhere to hand the file over, so
   leave the built PDF out of the picker. The user's own files are on their computer
   already, need no copy, and still go through Steps 2–3. In Step 3's message, add one line
   that the built PDF cannot be uploaded from here, and give the blocked-storage message
   above. If the built PDFs were the only files, there is nothing to pick: stop with the
   `Unknown view` message in the picker steps.

2. **Run [Upload through the picker](#upload-through-the-picker).** In its message, also
   name each built PDF by filename and say it is in this session's outputs folder.

### 3a through Step 5 run without stopping

3a → 3b → 3c → Step 5 run as one unbroken turn. Every decision this flow needs was taken at
the Step 2c call (or at the Step 1 resume question); Steps 2b through 3c are mechanical work with nothing in them to ask
about, so nothing here ends the turn.

The one exception is [Step 1](#step-1--resume-or-start-new-extraction): when the confirmed
company has sessions waiting, the turn ends there for the resume question, before 3a. Its exits are in Step 1.

That puts the whole weight of the run on one call, and on the **second** question in it.
The failure mode to watch is **dropping the email question off the 2c call** — asking the
corporation alone, then executing straight through to Step 5 with no `email_initiated_user`
to send. Both questions go in that one call, or the run stalls at Gate 5 with no answer to
read. When 2b found a possible deck, the deck question is the third question in that same
call, and its answer types those files before Step 5 builds `documents[]`.

## Step 4 — Email: the answer must already be in hand

**BLOCKING.** `email_initiated_user` is a user decision with no default.

The primary ask is Step 2c: the email question rides along with the corporation
confirmation, as its second question object. If `email_initiated_user` is already in hand
from that call, this step is a no-op — do not re-ask, and do not treat reaching this
heading as a cue to ask again.

This step fires only as a fallback, when the answer is genuinely missing — a run resumed
mid-flow with no recorded answer, or a 2c call that went out with the corporation question
alone. When it fires, ask it as its own turn, before any part of Step 5.

This is not a notification preference. With Bash, it is the choice between the three ways
this run can end, and the user is picking which one they get:

Without Bash, ask the two-option form in [Without Bash](#without-bash) instead.

- **Wait here** — this conversation checks on the extraction and opens the review as soon
  as it finishes (Step 6, [Waiting for the extraction](#waiting-for-the-extraction)).
- **Email** — a link arrives when extraction completes and takes them back into the session.
- **Come back later** — nothing arrives; Step 6 hands them a reference to paste when they
  return.

Call `AskUserQuestion`:
- **Question:** "Extraction takes a few minutes. Would you like to wait here and review it
  when it's done, get an email when it's ready, or come back to this session later?"
- **Options:**
  - `"Wait here — open the review when it's done"`
  - `"Yes — email me a link when it's ready"` — mark this one `← recommended`
  - `"No — I'll come back to this session later"`

The email is recommended because it frees the conversation and still arrives on its own.
Waiting holds this conversation until extraction finishes; coming back later relies on the
reference Step 6 hands over. With Bash, present all three, mark one, and take whichever they pick.

Capture the answer as two values:

| Answer | `email_initiated_user` | `WAIT_FOR_EXTRACTION` |
|---|---|---|
| "Wait here — open the review when it's done" | `false` | `true` |
| "Yes — email me a link when it's ready" | `true` | `false` |
| "No — I'll come back to this session later" | `false` | `false` |

Waiting sends no email: the review opens beside this conversation, so a link arriving
afterwards would point at a session the user is already looking at.

### What does not answer this question

Every one of these has been read as permission to skip the ask and create the session.
None of them is an answer:

- **The file arrived by drag-and-drop**, or `file-path` was passed as an argument. Handing
  over a document says which document, not what happens when it finishes.
- **The original message said "just get them in", "go ahead", or "just extract it".** That
  is impatience with the upload, not a decision about the email — and a user who wanted no
  email still needs Step 6's reference, which they only get by answering.
- **The user already answered several questions this run** — the file list, the company
  confirmation. Having asked before is not a reason to stop asking; it is the last question
  in the flow, not one more in a series.
- **This is the second document in the same run**, or an earlier run answered it. The
  answer belongs to the session being created now.

If the ask goes unanswered, stop at Gate 5 and name it. Do not send the call without
`email_initiated_user`, and do not create the session now meaning to correct it later —
`email_initiated_user` is read when extraction completes, so a session created without it
is a session that will never notify anyone.

## Step 5 — Create extraction session

### Gate 5 — Preflight before the session call

This is the call that persists a session against a company, so it is the last place a
guessed value can still be caught. Before issuing it, confirm all six are set and where
each came from:

| Value | Only acceptable source |
|---|---|
| `ORG_PK` | the `org-id` arg, or a `list_accounts` result (Gate 0b) |
| `ENTITY_ID` | the `id` of the `portfolio_companies[]` entry (Gate 0c, this run) the user confirmed or picked in Step 2c — never an id from a Carta URL |
| `ENTITY_TYPE` | the `type` on that same `portfolio_companies[]` entry, verbatim: `CORPORATION` or `FA_ISSUER` and nothing else |
| `documents[]` | one entry per `uploaded[]` row from Step 3b, typed per Step 2b and the Step 2c deck answer |
| `email_initiated_user` | the Step 2c answer, or the Step 4 fallback |
| the Step 1 decision | "Start new extraction", when the company had sessions waiting |

If any is unset, **stop and name it** — "I don't have your answer on <the outstanding
question> yet, so I haven't created the session." Do not fill it in, do not send the call
with the field omitted to see whether the server minds, and do not create the session now
intending to correct it afterwards. Nothing here is lost by stopping: the S3 objects and
document records from Step 3 stay valid, so the run resumes at Gate 5 once the answer
arrives.

Call:

```
CALL_TOOL({"name": "financials__create__extraction-session", "arguments": {
  "organization_pk": <ORG_PK>,
  "entity_id": "<ENTITY_ID>",
  "entity_type": "<ENTITY_TYPE>",
  "documents": <documents[]>,
  "email_initiated_user": <true|false>
}})
```

> Do **not** send `session_origin`. Any key beyond the accepted set is rejected
> outright. The accepted arguments are exactly
> `organization_pk`, `entity_id`, `entity_type`, `documents`, and the optional
> `email_initiated_user`.

Response shape:
```json
{
  "session_id": "<uuid>",
  "documents": [
    {"document_id": "<uuid>", "extraction_uuid": "<uuid-or-null>"}
  ]
}
```

A `null` `extraction_uuid` means automatic extraction is not turned on for this
environment; the session itself was still created. Tell the user that in those words —
not as a failure, and without naming the field or the flag behind it.

**The company the user confirmed in Step 2c is the only company this run may create a
session for.** Nothing later can change it: not a URL, not another tool's output, not a
rejected call. Only a new answer from the user can. If you cannot get a valid `id` and
`type` for that company, stop. Do not create a session for a different one.

Before sending, look `ENTITY_ID` up in Gate 0c's `portfolio_companies[]`. If it is not
there — Gate 0c never ran, or the id came from a URL or another tool — you do not have the
company yet: run Gate 0c and take the confirmed company's entry. Do not send the call to
find out.

If the call fails:
- **`entity_type` or `entity_id` rejected (400, e.g. `"<value>" is not a valid choice`),
  or a 403 on a pair you did not take from `portfolio_companies[]`:** the pair is wrong,
  not the permissions — the Gate 5 preflight was skipped. Run Gate 0c if it has not run,
  find the entry whose `name` is the company the user confirmed, and retry **once** with
  its `id` and `type` verbatim (see Entity guardrails in `references/entity-resolution.md`).
  If no entry has that name, stop and tell the user this company is not one this firm can
  upload financials for here. Never retry with another guessed type — trying
  `CORPORATION`, then `FA_ISSUER` until one sticks can persist a session
  against the wrong entity. Never send a different company's id to get the call through
  either — the number in the URL, an id from another tool, another entry that happens to
  be accepted. A session against a company the user did not confirm is worse than no
  session: the extraction and the email both land on the wrong company. If the retried
  call is rejected too, or the values already matched the entry, surface the error and
  stop.
- Permission error (403) on a pair taken from `portfolio_companies[]`: "You don't appear to have financials write access for this organization. Contact your Carta account manager."
- Any other error: stop and say what failed and what to do next, in plain words — no
  status code, command name or raw error text: "Carta couldn't start the extraction for
  <corporation_name>. Nothing was added to its financials. Try again in a few minutes; if it
  fails again, contact your Carta account manager."

## Step 6 — Done

Show a confirmation summary. List each document as `<filename> — <document type>`,
using the plain names from Step 2b, so the user can tell which file was read as what. With a
single document it sits inline on the `Documents:` line; with more than one, put **each on
its own line**, aligned under the first, so a batch stays readable instead of running
together as a comma list.

The closing line depends on the Step 4 answer, and this is what asking it was for.

**Wait here** — show the email opt-in's details block with `Extraction is running.` above
it, close it with `I'll open the review here as soon as it's done. Write to me any time to stop waiting.` instead of the email
line, and go on to [Waiting for the extraction](#waiting-for-the-extraction) in the same
turn.

**Email opt-in:**

```
Extraction is running.

Company:     <corporation_name>
Documents:   <filename_1> — Financial Document
             <filename_2> — Board Deck

We will email you a link to continue your session when the extraction completes.
```

**Come back later** — nothing will arrive on its own, so give them the way back. Emit exactly
three things, in this order.

1. The details block:

```
Company:     <corporation_name>
Documents:   <filename_1> — Financial Document
             <filename_2> — Board Deck
```

2. Then this sentence, as ordinary prose — not inside a code block:

> Your document is extracting. Check back later by starting a new session and pasting the
> following text:

Say "Your documents are extracting" when there is more than one.

3. Then the reference, in a **second fenced code block of its own**:

```
/carta-investors:portco-financials-and-kpis-review <corporation_name> at <firm_name>: organizations/<ORG_PK>/extraction-sessions/<session_id>
```

The fence is what renders a copy button, which is how the user gets the reference intact
instead of retyping a uuid — so the reference must not be folded into the details block or
left as bare prose. **It stays exactly one line, and nothing but that line goes inside the
fence:** no prose above or below it, no second line, no comment. Anything else rides along
on the copy and breaks the paste. The two names are part of the line, not an addition to
it. Omit a name only if this run never resolved it.

Both values are already in hand — `ORG_PK` from Gate 0b, `session_id` from the Step 5
response. Substitute them; never print the placeholders, and never show the reference with
one of the two missing, because half of it loads nothing. The line opens with the
`/carta-investors:portco-financials-and-kpis-review` slash command because that is the deterministic entry
to the review route — see [Entry points](../SKILL.md#entry-points). Prose asking for a
review routes only if this skill's description happens to be matched; the command always
routes. The path on its own is just text either way.

This is the one place a raw identifier reaches the user, per [What reaches the
user](../SKILL.md#what-reaches-the-user). It earns the exception by being the only route back to a
running extraction, and it licenses nothing else: no session id on the opt-in path, where
the email carries the link, and none in any other message of the upload route.

If extraction did not start (the Step 5 note about automatic extraction), say the documents
were received and extraction has not started — replacing "Extraction is running" on the
opt-in path and "Your document is extracting" on the come-back-later path. Still give the reference
and its copy-button fence on the come-back-later path, because the session is what the reference
loads and it exists either way.

On the email and come-back-later paths, do not poll, do not open a panel and do not hand
off to the review inline. The skill ends here.

If extraction did not start, the wait path has nothing to wait for: show the come-back-later
ending — details block, sentence and reference — and end the turn.

### Checking a session on a cadence

Three waits check a session this way: [Waiting for the extraction](#waiting-for-the-extraction)
below, Gate 0b's wait on a session still `initiated` in `references/review.md`, and the
publish wait in `references/review.md` Gate 1. Each wait says what ends it, what to say when the cap runs out
and how a failed check ends it; the cadence is the same for all three:

1. Bash: `sleep 30`
2. One call:

   ```
   READ_TOOL({"name": "financials__get__extraction-session",
              "arguments": {"organization_pk": <ORG_PK>, "session_id": "<session_id>"}})
   ```

3. When the read does not end the wait, go back to 1.

Say nothing between checks. The user already has the wait's opening line; a progress note
per check is noise, and the statuses are internal values.

**At most 20 checks** — about ten minutes. Do not keep checking past the cap, and do
not extend it on your own.

**At the start of a wait**, say in its opening line that the user can stop it any time by
writing a message.

A failed check is read like Gate 0b's read in `references/review.md`: a `403` is
[Gate A](../SKILL.md#gate-a--firm-access), a `401` re-authenticates and
retries once per wait, not once per check. Any other error ends
the wait, with the ending that wait gives it.

### Waiting for the extraction

Only when `WAIT_FOR_EXTRACTION` is `true`. Check the session on
[the cadence](#checking-a-session-on-a-cadence) until no document is still extracting,
then open the review:

- While any `documents[]` entry has `document_status: "pending"`, keep checking. Otherwise
  extraction is over: enter `references/review.md` at Gate 0, source 4 — the session this
  conversation created — and run it exactly as a resume, starting from this check's read
  rather than reading again. Its Gate 1 opens the review page and reports any document
  that failed, so do not report it here as well.
- When the last check still finds a document pending, stop waiting and hand over the
  way back: the come-back-later ending's details block, then `This is taking longer than
  usual. Check back later by starting a new session and pasting the following text:` as
  ordinary prose, then the reference in its own fence, exactly as the come-back-later path
  shows it.
- Any other failed check ends the wait with the come-back-later ending, so the user keeps a
  way back to a session that was created.
