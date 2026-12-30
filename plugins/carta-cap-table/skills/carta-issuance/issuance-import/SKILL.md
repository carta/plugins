---
name: carta-cap-table:issuance-import
description: >-
  Internal intake for carta-issuance. Reconciles one option grant from chat,
  guided answers or a spreadsheet. Reads spreadsheets, documents and images
  for all supported securities. Dispatched by Phase 0.25 only.
owner: carta-cap-table maintainers
allowed-tools: []
---

<!-- carta:plugin-version -->
<carta-plugin>carta-cap-table:6.138.42</carta-plugin>

# issuance-import

Prefill issuance rows from grant facts or a file. Follow every downstream gate in
[companion-surface.md](../references/companion-surface.md).

**Do not invoke directly.** Dispatched by `carta-issuance` [Phase 0.25](../references/engine.md#phase-025--compare-grant-inputs-and-import-files).

Files: `scripts/parse_upload.py` (deterministic parser — never hand-read a workbook) and `references/column-map.md` (header synonyms and type detection).

**Two invariants:**
1. **Unresolved is blank, never guessed.** Unmatched names (vesting schedule, share class, etc.) stay unset with an `import_notes` entry — no fuzzy matching. (Vesting prose in documents is compared term by term per [new-vesting-schedule.md](../references/new-vesting-schedule.md).)
2. **Nothing is dropped silently.** Unmapped columns, skipped rows, and uncoercible cells go in `_import_report.json` and per-row `import_notes`.

## Usage

```bash
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-issuance/issuance-import/scripts/parse_upload.py" [--file "<path>"] [--grant-input "<scratchpad>/_source.json"] [--sheet "<sheet name>"] [--security-type <type>] [--reference "<scratchpad>/_reference.json"]
```

Supply a file, [one grant’s chat facts](#one-option-grant) via `--grant-input`, or both to compare
a single spreadsheet grant with chat.

- `--sheet` — required when the workbook has >1 importable sheet (exit 2 with `CANDIDATES=[…]`).
- `--security-type` — reads only rows of one type (`option_grant`, `certificate`, `piu`, `rsu`, `rsa`, `sar`, `cbu`, `warrant`, `convertible_note`) from a multi-type sheet.
- `--reference` — `issuance_init` payload JSON; pass in Step 4 so names resolve to ids.

Outputs, in a new folder per run at the printed paths:
- `_import_knowns.json`: `{security_type, rows, equity_plan_id?, batch_errors?}`
- `_import_records.json`: `{security_type, source_file, sheet, records: [{row, cells}]}` (for RSU, RSA, SAR, CBU, warrant, convertible note sheets — see [Sheet records](#sheet-records))
- `_import_report.json`: `{mode, source_file, sheet, row_count, unmapped_columns, skipped_rows, plan_name, batch_errors, other_types, notes_by_row, proposal?}`
- `_import_text.txt`: extracted text (document mode only)

Stdout prints `KEY=value` (`IMPORT_KNOWNS`/`IMPORT_RECORDS`/`IMPORT_TEXT`, `IMPORT_REPORT`, `ROW_COUNT`, `SECURITY_TYPE`). Exit 0 = parsed; exit 2 = `ERROR:`, `MULTI_ENTITY_FILE:`, or `AMBIGUOUS:` + `CANDIDATES=`.

## One option grant

For one new option grant from chat or guided answers, collect **only stated facts**, in order,
even when two disagree. Use a separate scratchpad per grant and write a fresh
`<scratchpad>/_source.json`. Group each answer's facts under one unique `source` label; give an
explicit correction its own label, even within a message. Example after “make that 150”:

```json
[
  {"field":"name","value":"Sam Lee","source":"message 1"},
  {"field":"quantity","value":"100","source":"message 1"},
  {"field":"option_type","value":"ISO","source":"message 1"},
  {"field":"quantity","value":"150","source":"answer 2","correction":true}
]
```

Use shared and option fields from [column-map.md](references/column-map.md), plus `_equity_plan`
(plan name) and `_currency`. Supply template names, never inferred ids. Values and sources are
strings; omit missing values. Set `correction: true` only for an explicit change or conflict
answer — never from file contents.

For `which_person`, complete the roster first. If the admin picks an existing holder with a shared
or missing email, use Phase 1's direct pick. Otherwise append an `email` fact with
`correction: true`. Add `new_person: true` only when the admin explicitly chooses a new person with
a different email after seeing the namesakes (Carta cannot create a second holder with a namesake's
email); a typo fix or email conflict answer cannot confirm that. Keep the original email unmarked.

```bash
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-issuance/issuance-import/scripts/parse_upload.py" --grant-input "<scratchpad>/_source.json"
```

Run this as Step 2 for chat, Step 3 with the proposed name, then repeat with
`--reference "<scratchpad>/_reference.json"` for Step 4, and continue with Step 5 (skip file
reporting). Without script access, apply these checks in chat, tell the admin the automated check
was unavailable, and keep Step 0's file rule.

If chat adds facts to a single option-grant sheet row (no skipped rows), add `--grant-input "<scratchpad>/_source.json"`
with the original file and sheet in **both** passes. Never apply one correction to a batch. Stop on
a parser error and use only outputs from a successful run.

**Read the proposal** in `_import_report.json` before `_import_knowns.json`: it holds `evidence`,
`resolved_from`, and `decisions`. Use `evidence` for sources, check price symbols against currency
codes, and keep the report out of the draft. Follow
[Phase 1](../references/engine.md#phase-1--resolve-each-row--reconcile-share-classes) for open
decisions; rerun with full history and current roster after an answer unless Phase 1 settles it
directly, and update the existing set after saving.

## Running the phase — step by step

Work through in order and return to [Phase 0.5](../references/engine.md#phase-05--configure-the-issuance).

### Step 0 — Confirm you can run the parser

Check for `Bash` before promising an import. Images need no Bash: go to [Image mode](#image-mode).

No Bash → **do not hand-read the file.** Say:
> *"I can't read spreadsheets in this session. Two options: import it directly in Carta's Drafts UI, which takes this same template — or paste the rows here as text and I'll set them up."*

### Step 1 — Locate the file

Use the path from the prompt. Only if none was given, list likely dirs (`ls -t ~/Downloads`, `~/Desktop`, cwd — `Bash(find *)` is not granted). Zero or multiple matches → `AskUserQuestion` which one.

### Step 2 — Parse (without `--reference`)

```bash
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-issuance/issuance-import/scripts/parse_upload.py" --file "<path>"
```

- **Exit 2 `AMBIGUOUS:` + `CANDIDATES`** → `AskUserQuestion` which sheet, then re-run with `--sheet`. Never merge sheets or guess.
- **Exit 2 `MULTI_ENTITY_FILE:`** → report the message and redirect per carta-issuance's multi-entity rule. Do not fall back to the prompt-driven flow, and issue nothing from the file.
- **Exit 2 `ERROR:`** → with `--grant-input`, stop and resolve the input error. Otherwise surface the error and fall back to the prompt-driven flow. Never guess rows.

For a single option grant in a spreadsheet, apply [One option grant](#one-option-grant) before Step 3.

Reconcile `security_type` with the prompt: if they disagree, `AskUserQuestion`; file wins only if prompt was silent.

**Multi-type sheets:** `_import_report.json`'s `other_types` counts skipped rows of other types. Issue each type as its own set ([companion-surface.md § 9](../references/companion-surface.md#9-several-types-in-one-run)) by re-running with `--security-type <type>` (and the same `--sheet`) in both Step 2 and Step 4. A prompt that names one of the types reads that type first.

For `rsu`, `rsa`, `sar`, `cbu`, `warrant`, or `convertible_note` (`_import_records.json`): run Step 3, then go to [Sheet records](#sheet-records).

### Step 3 — Resolve names to ids

Run [Phase 0.5](../references/engine.md#phase-05--configure-the-issuance)'s `issuance_init` with the file's `security_type` and `stakeholder_names` covering all names in the file (never a concatenated `search=`). The [account-setup gate](../references/engine.md#account-setup-gate-option-grant-and-piu) and the [company check](../references/companion-surface.md#5-build-the-draft-set) still apply.

### Step 4 — Re-run the parser with `--reference`

```bash
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-issuance/issuance-import/scripts/parse_upload.py" --file "<path>" [--sheet "<sheet name>"] [--security-type <type>] --reference "<scratchpad>/_reference.json"
```

Write the `issuance_init` payload to `_reference.json` first. Unmatched names stay unset with an `import_notes` entry; never add fuzzy matching by hand.

### Step 5 — Hand the rows back

`_import_knowns.json`'s `rows` are the batch (file row count overrides engine rule 5's quantity-vs-headcount heuristic). Surface `batch_errors`, hold `equity_plan_id` for the first mutate only.

Each `import_notes` entry (`{field, raw_value, reason}`) is display-only: report it against the field and leave that field unanswered until the user settles it. Strip `import_notes` before any mutate (`serialize_drafts.py` strips it).

### Step 6 — Report what happened before the first save

Read `_import_report.json` and report totals in one line, **naming** skipped rows, `other_types` counts (noting each goes in its own set next), and `unmapped_columns` (e.g., *"State of Residency and Employee ID aren't fields this flow sets — add them on the stakeholder record in Carta."*). A row whose Type names no type this import reads is not counted in `other_types`: no set reads it until its Type cell is changed. Some columns — `state_exemption`, `state_of_residency`, `employee_id`, `cost_center`, `job_title`, `salary`, `convertible_note` — are dropped by design; a bare *"2 columns I couldn't map"* leaves an admin who deliberately filled one in believing it landed, so say which:

> *"Read 38 rows from Q3-grants.xlsx. State of Residency and Employee ID aren't fields this flow sets, and I couldn't match 3 values — I'll ask for those. Everything else is filled in."*

### Documents (`.pdf` / `.docx`)

Build rows per [Document mode](#document-mode-pdf--docx), then continue from Step 3 (or follow Document mode's numbered steps for the other six types).

## Spreadsheet mode

Header row scanned across first 6 rows (needs ≥3 recognized headers; row 1 in Carta's template is prose). Security type detection and value picklists follow [column-map.md § Security types](references/column-map.md#security-types) and [payload-reference.md § Picklists](../references/payload-reference.md#picklists) (with the type's fields file). Rows of other types are skipped and counted in `other_types` (never coerced). Multiple equity plans in one sheet produce a `batch_errors` entry.

## Sheet records

For RSU, RSA, SAR, CBU, warrant, or convertible note sheets (`_import_records.json`):
1. Run Step 3 with that type and the names in `records`; apply the type's account gate ([other-types.md](../references/other-types.md#per-type-values)).
2. Build one row per record from `field_spec` ([companion-surface.md § 5](../references/companion-surface.md#5-build-the-draft-set)), mapping headers via [column-map.md](references/column-map.md) or the field's label/key. Source: the file, page `1`, with the row's cells as quote.
3. Match Carta records (plan, vesting, block, share class, document set) exactly (case/punctuation-insensitively); unmatched or unreadable cells stay unset with an `import_notes` entry (Step 5 applies).
4. Unmapped headers go in Step 6. Skip Step 4, then run Steps 5 and 6.

## Document mode (`.pdf` / `.docx`)

The script extracts `_import_text.txt` and stops. Read it and build rows in the parser's row schema with **only** what the document states, keeping each value's page and exact quote for document sources ([companion-surface.md § 5](../references/companion-surface.md#5-build-the-draft-set) step 4). Do not ask to confirm clearly stated values; add `import_notes` only for unreadable or unmatched values.

**Several documents and yearless dates:** apply each document's values only to the holders it names, follow cross-document clauses, and resolve yearless dates per [companion-surface.md § 5](../references/companion-surface.md#5-build-the-draft-set) step 1 (not an `import_notes` entry).

If text is empty (scanned PDF, exit 2), read pages per [Image mode](#image-mode) (still file as PDF). Never infer values from a filename. Resolve stated vesting terms via [new-vesting-schedule.md](../references/new-vesting-schedule.md), never by template name alone.

**For RSA, RSU, SAR, CBU, warrant, or convertible note documents** (never reshape into option grants):
1. Identify `security_type` from `_import_text.txt` and reconcile with the prompt (Step 2).
2. Run Step 3 with that type and the document's names; apply [other-types.md](../references/other-types.md#per-type-values)'s account gate.
3. Build rows from `field_spec` ([companion-surface.md § 5](../references/companion-surface.md#5-build-the-draft-set)), with document sources for stated values and `needs_input` only where step 1 says so.
4. Skip Step 4; run Step 6.

## Image mode

Screenshots/photos/scans (`.png`, `.jpg`, `.jpeg`, `.webp`, `.gif`, `.heic`, or chat-attached) need no parser or Bash: read with `Read`. An image never runs the parser and never reads a parser output file.

- **A picture of a sheet (a grant list, a cap table) with more than 5 rows**: read no rows and make no Carta call. In the reply, ask for the `.xlsx`/`.csv` file, then end the turn. Up to 5 rows: read them as below. A scanned or photographed board consent, agreement or letter has no row limit, its tables included.
- **Take only what is clearly shown**; leave unreadable values unset and never infer from filename/crop.
- **Quote what you read** in one line that leads *What I drafted* (*"From your screenshot: Ana Silva, 10,000 options, grant date Nov 3."*), in place of Step 6: no text before the save, and no word on what is missing.
- **Sources**: record as `{name, file_kind: "image"}` ([companion-surface.md § 5](../references/companion-surface.md#5-build-the-draft-set) step 4).

Run Step 3 with the names shown, then build rows as in [Document mode](#document-mode-pdf--docx) (skip Step 4; set no id not matched exactly in `issuance_init`). There is no `_import_knowns.json` or `_import_report.json`: the rows you built are the batch.

## Row schema

`ROW_KEYS` in `parse_upload.py` is authoritative (a stray key is rejected server-side, so nothing outside it belongs on a row), plus `row_key` (`r0`, `r1`, …) and display-only `import_notes` (stripped by `serialize_drafts.py`). Dates in rows are always ISO (`YYYY-MM-DD`); `serialize_drafts.py` converts the three `CharField` dates to `MM/DD/YYYY` on output.
