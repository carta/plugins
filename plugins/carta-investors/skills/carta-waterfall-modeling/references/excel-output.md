# Excel output — Waterfall Modeling

Canonical spec for writing to the workbook when `<SURFACE>` is `excel` (Claude
for Excel). The run flow and strict cap-table-first order live in `SKILL.md`; the
table column/row definitions in the **command-matched** `references/rendering.<noun>.md`
(cap table by `cap_table_command`'s noun, results by `get_command`'s noun);
this file covers only the workbook write — mechanics, the metadata band, and the
two tabs (**Cap Table** and **Waterfall**), plus **Sensitivity** for a sensitivity analysis, and
**Carta formulas** when the results doc routes there.

## Write mechanics

**Step 1, before anything else: read the target tab and classify it** — empty or
Carta's own → **Carta-standard** layout (below); the user's own populated table →
**Adapt mode** (end of section). The classify read is the **first action of the write
path**; skipping it is what clobbers a user's template. **Step 2:** build + write.

**Two write paths** — which one, the page sizes, and the fetch cadence all live in the
command's results doc (`references/results.<get_command noun>.md`) §Excel — fetch & write
order; don't re-derive them here:

- **Fast path** (small) — hold the pages in context, write both tabs in one `execute_office_js`.
- **Streaming** (large) — stash pages to blobs (below), then one write.
- **On any oversize while on the fast path, switch to streaming** and re-fetch that
  entity — a wrong guess costs a retry, never a corrupt sheet.

Either way: **every row, sub-row, and tier is written verbatim** — trim only genuinely
unrendered *scalar fields*; never drop, aggregate, or sample rows or tiers. Where a
command's allocations table nests **sub-rows** under a parent row (see that command's render
spec §Sub-row — e.g. per-interest lines under a holder), keep every sub-row: dropping them
leaves a parent roll-up with nothing beneath it, the exact bug to avoid. "Trim fields" never
means rows, sub-rows, holders, or tiers. The **final write is one `execute_office_js`**,
built programmatically (loop rows; the cap table lays out per its render doc), atomic —
nothing written until every page is in hand, so a failed fetch never leaves a half-written
sheet. Round numbers to 2 dp.

**How fetched data reaches the workbook — there is exactly one way.** To write any
fetched data (breakpoints or an allocation page) you serialize it as a **JSON literal
inside the `execute_office_js` code** — that is the only mechanism. There is **no**
placeholder or template substitution (no `%%…%%`, nothing gets swapped in for you); you
**cannot** call an MCP tool or read a fetch result from the Python/`code_execution`
sandbox (Carta tools are **not** bridged there — fetching and stashing included; don't
attempt, test, or re-litigate it per page); and you
**never** re-fetch data just to write it. A large one-time literal (~35 KB for a big tier
list) is **expected and fine** — emit it once and move on. Don't deliberate this; it's the
step, not a problem to route around.

**Streaming mechanics (large path).** `blobs.setJSON`/`getJSON` persist across
`execute_office_js` calls — a blob written in one call is readable in the next:

- **Breakpoints** stash from the first results call that carries them, in the **same turn
  as that fetch, before you snip/archive any tool result** — serialize **all tiers in
  full**; **never a placeholder or partial stub to fill later** (archived results return
  only capped slices, so a stub or a snip-first both force a re-fetch). Emitting ~35 KB
  once costs tokens but is expected — **do it, don't split it, don't stub it.** Never
  re-fetch them to write.
- **Equity value by entity** stashes the kept `nodes_summary` in the same call as the root's
  breakpoints; the final write builds `equityByEntity` from it.
- **The cap table is not streamed** — it's one fetch: hold it in context and write it as
  the Cap Table block; never stash it to a blob.
- **Allocation pages** append to the entity's blob as a JSON literal — a copy, not a
  retyped grid, sub-rows intact. Too big to trim? Stash it raw and shrink `page_size` on
  the *next* fetch — never drop rows to fit.
- **Key blobs by `execution_id`** (`wf:<execution_id>:bp:<node_id>`, `:alloc:<node_id>`, `:equity`)
  and clear stale `wf:*` keys on the first stash (in a batch, only the batch's first).
- The final write reads `wf:<execution_id>:*` instead of the held pages; everything else
  (verbatim rows, one atomic write) is identical to the fast path.

Each block is `{ values, colTypes, headerRows, merges }`; assemble all of them as:
```
{ captable: { values, colTypes, headerRows, merges } | null,
  equityByEntity: { values, colTypes, headerRows, merges } | null,
  entities: [ { display_name, is_root,
    bp:    { values, colTypes, headerRows, merges },
    alloc: { values, colTypes, headerRows, merges } }, … ] }
```
- `values` — 2-D array: header row(s), data rows, Total (where the render doc has one). **Every
  row the same length** (the column count) — pad section-label rows with trailing `''` (a ragged
  array throws); span a label via `merges`, not a narrow write.
- `colTypes[i]` — `currency|qty|qty2|pct|irr|moic|text` per column; drives number format + width.
- `headerRows` — `1` (equity by entity, allocations, breakpoints) or `2` (cap-table merged header).
- `merges` — `[r0,c0,r1,c1]` rects (cap-table header spans; the B2 title bar); `[]` otherwise.

- Do every workbook op through `execute_office_js` — **never** the Python/code
  sandbox. Call shape: the up-front existence check, then (large path only) one
  batch-stash call per fetch wave, then **one** final build+write. The fast path has no
  stash calls — existence check, then the single write.
- **One writer helper, reused per block.** Define **one** `write(block)` taking
  `{values, colTypes, headerRows, merges}` and reuse it for every block — **Cap
  Table first, then the Waterfall block(s)**. The cap table is **not** special:
  it's a block with `headerRows: 2` and `merges`; the same helper writes it — don't
  fork a cap-table path. Per block: `block.values` as one 2-D `range.values`, then
  `merges`, then format (number format + width, below), header fill + centering,
  borders. Never cell-by-cell. Build the range from the array —
  `sheet.getRangeByIndexes(r0, c0, block.values.length, block.values[0].length)` — so
  dimensions always match.
- **Writing onto merged ranges — order matters.** Setting `range.values` on an
  already-merged range **throws**. When a tab carries merged cells (the cap
  table's two-row header) and you re-write it, follow this order on each reused
  range: **unmerge first**, then assign `range.values`, then re-apply the merges,
  then format. Never set values while a range is still merged.
- **Load before read.** Reading any Office.js property — a sheet's `.name` /
  `.address`, a range's `.values`, a named item's `.isNullObject` — before you've
  `load()`-ed it and `context.sync()`-ed **throws `PropertyNotLoaded`**. In the
  up-front existence check, load the property first, then read it.
- **Number formats — apply in the write pass via a 1×1 broadcast, never in a
  later fix-up pass.** Per column, assign a **single 1×1 `[[fmt]]` array to the
  whole column range** — Excel broadcasts it, so no N×M grid; pick `fmt` from a
  **lookup map** keyed by `colTypes[i]` (a `{colType: fmt}` object, **not** a
  nested ternary — ternary chains keep mis-parenthesizing). Format strings by type:
  - Currency cells: accounting format in the run's currency (Step 3's `currency`). Any code →
    `_([$<symbol>-en-US]* #,##0.00_);_([$<symbol>-en-US]* (#,##0.00);_([$<symbol>-en-US]* "-"??_);_(@_)`,
    where `<symbol>` is the Excel-cell symbol of `SKILL.md` §Formatting rules. USD:
    `_([$$-en-US]* #,##0.00_);_([$$-en-US]* (#,##0.00);_([$$-en-US]* "-"??_);_(@_)`. No currency →
    `#,##0.00;(#,##0.00)`, no symbol. Never a bare `$`
    (Excel renders it as the user's locale symbol).
  - Percent cells (`pct`): `0.00"%"`; IRR cells (`irr`): `0.0"%"` (one decimal) — the API returns these **already ×100**
    (e.g. `40.98` = 40.98%), so the `%` is a **literal** (quoted); do **not**
    use `0.00%`, which multiplies by 100 again.
  - MOIC cells: `0.00"x"`. Quantity cells: `#,##0` (`qty2`: `#,##0.00`).
- **Column widths — fixed by `colType`, points; never `autofitColumns()`**
  (computed/auto widths kept producing `####`) from a lookup map:
  `{ currency:160, qty:95, qty2:110, pct:66, irr:66, moic:88, text:200 }[colType]` (currency
  over-provisioned for large breakpoint bounds like the "To" tiers; `moic` sized to
  fit the long "Return multiple" header, not just the value). **Width is per
  Excel column, not per block:** stacked tables (breakpoints + allocations) share
  columns, and the last block to set one wins — so a narrow `pct` column shrinks a
  wide currency column sharing it (the `####` "To"). **Build one width map —
  `width[colIndex] = max` of every stacked block's colType-width at that Excel column — and
  apply it once, after all blocks are written** (by column index from B); take the **max**,
  never let a block's own widths overwrite (the last write wins and shrinks the first). Set it via
  `sheet.getRangeByIndexes(0, colIndex, 1, 1).format.columnWidth = points` — there is
  no `getColumnByIndex`. `####` is never acceptable.
- **Never read the workbook back after writing**, except §Carta formulas step 5's check, which is
  that path's output. This bars *every* other post-write read: re-reading written cells, a
  "quick sanity check on the totals", confirming the data "tied out", anything.
  The engine already returned correct figures and the write IS the output, so a
  post-write read is a wasted round-trip.
- **Existing tab — the tab's current state decides the layout (auto-detect; don't
  make the user ask).** In the up-front existence read, classify the target tab:
  - **Empty / new** → write the **Carta-standard** layout (below).
  - **Carta's own** — a `CartaTab__{TabKey}` named range points at this sheet, or
    (Cap Table) `B3 == "Source: Carta — Waterfall Modeling"`. (`{TabKey}` = the tab
    name with spaces / non-`[A-Za-z0-9_]` → `_`, since named ranges reject spaces:
    `Cap Table` → `CartaTab__Cap_Table`.) → Carta-standard; clear the range of each
    `CartaTab__` name that points at this sheet (skip one whose formula holds `#REF!`:
    its rows are gone), then the block you write (never
    `getUsedRange()` or the whole sheet), and replace **in place** — don't delete +
    re-add the sheet.
  - **The user's own populated table** — not ours, but the tab has a **header row
    plus data rows** (any labels/format). Detect this **structurally** — a header
    row of column labels with value rows beneath, including group/subtotal/total
    rows — **not** by matching specific column names. → **Adapt mode** (below).
  - **Not ours and not adaptable** — unrelated content you can't map → never clobber;
    write to a new `"{TabName} (Carta)"` tab.
  - **Never-clobber floor (enforced in the write code, not just here).** Before the
    write helper clears or writes a tab, it re-checks that tab's used range; if it is
    **non-empty and not Carta's**, it must **not** overwrite — adapt onto it if its
    structure was read, else write to a new `"{TabName} (Carta)"` tab. This guard
    lives in the write code, so it holds even if the Step-1 classify was skipped: a
    skip can never destroy the user's data.
  - **Provenance marks Carta-standard tabs only (best-effort).** When you write the
    **Carta-standard** layout, point `CartaTab__{TabKey}` at the block you wrote: delete
    each `CartaTab__` name that points at this sheet (the ranges you just cleared) and any
    `CartaTab__` name whose formula holds `#REF!`, then
    `names.add` `CartaTab__{TabKey}` (if either fails, skip and continue — a
    convenience, never a gate). The marker means "Carta owns this layout," so in **Adapt mode do NOT
    register it** (the tab is in the user's format, not ours), and if the tab already
    carried a `CartaTab__{TabKey}` from a prior Carta run, **remove it** — leaving it
    would make a later run clobber their reformatted tab.
  - Address sheets by known name; load before reading (see **Load before read**).
- Reserve **rows 1–5** on every tab. The data block and the metadata band share
  the **same left edge — column B**: the band is B1–B4 and the table starts at
  **B6** (column A stays empty as a thin left margin).
- A table the run writes to the workbook by default is never printed in chat, in any reply, the closing
  one included. A follow-up view that its own section renders in chat still prints there.
- **Carta formulas tabs** follow §Carta formulas alone: written page by page in the renderer's
  formats, with its check's report printed in chat.

### Adapt mode — update values in place, don't rebuild

Everything above is the **Carta-standard** layout — used for an empty tab or Carta's
own. **Adapt mode** is entered **automatically** — never ask permission (§Carta formulas
confirms its cell map once); filling a user's existing template in their format is expected, not an imposition — when the target tab
already holds the user's own table (classified above), or when they explicitly ask to
match a layout; not on a fresh or Carta tab.

Adapt mode is **not** a re-layout. The tab already has the structure, labels, titles,
colors, and number formats the user wants (usually from a prior run). You only **drop
the new numbers into the cells that already hold them, and touch nothing else.**

- **Write cell values only — never formatting.** Set `range.values` on the specific
  cells whose numbers change; **never** write fills, fonts, borders, widths, number
  formats, the header fill, the metadata band, or any static text. Excel keeps every
  format you don't touch, so the user's colors and number formats are preserved **by
  not writing them** — the existing number format also renders your raw value
  correctly, so there's nothing to set.
- **Map each engine value to its existing cell by meaning**, using the tab's own row
  labels + column headers — **orientation doesn't matter** (you're updating cells in
  place, not laying out a matrix). The render spec is only a **data dictionary** (which
  engine field is which), never a layout. If a cell/column's meaning is **ambiguous**,
  **ask via `AskUserQuestion`** ("what does column X hold?") — don't guess.
- **Titles/labels with an embedded number** (e.g. _"Modeled exit proceeds of
  150.00M"_, in the run's currency) → **swap only the number**, keep the wording → _"…100.00M"_. Never
  rewrite the sentence or replace it with the Carta metadata band.
- **Structure delta — values change, layout follows:**
  - **Same** rows/tiers/holders as what's there (the common re-run case) → pure value
    substitution. This is the reliable path.
  - **Fewer** rows than present (e.g. fewer breakpoint tiers) → clear/delete the surplus
    rows; keep the styling on the rows that remain.
  - **More** rows than present (e.g. more breakpoint tiers) → **insert** the extra rows and
    write them; **don't ask** — the user asked to write, so write. Excel shifts anything below
    the table downward, so nothing is overwritten; state it in one line.
- Cells/columns you have no data for → leave untouched; add no columns they don't have.
- The write is **targeted value updates (plus any row inserts/deletes) in one
  `execute_office_js`** — not the Carta-standard `blocks` build, and no formatting pass.

## Cell formatting (both tabs)

- **Title:** merge the **B2** title cell across the data-block width; bold.
- **Header row(s):** bold, **black text on Carta cream fill `#FCF9F4`**, centered.
  Cap Table's two-row merged header: apply to both header rows.
- **Data rows:** white fill, no zebra striping — borders separate rows.
- **Numeric / currency / percent cells:** right-aligned.
- **Borders:** thin around the data block — Office.js `style = "Continuous"`,
  then `weight = "Thin"` (never `style: "Thin"`).

## Metadata band (all tabs)

A 4-row text band in **column B**, rows 1–4 (row 5 blank):

- **B1** — firm name; bold.
- **B2** — `"{root display name} — Cap Table"`, or `"{root display name} — Pro forma {label} — Cap Table"` when the root
  cap table is a pro forma, or `"{company} — Cap Table"` with several start entities (Cap Table) / `"{company} —
  Waterfall Results"` (Waterfall) / `"{company} — Vesting"` (Vesting) / `"{company} —
  Sensitivity Analysis"` (Sensitivity), and the same with runs from different starts.
- **B3** — Cap Table & Vesting: `"Source: Carta — Waterfall Modeling"`. Waterfall:
  `"Exit value: {EQUITY_VALUE, compact currency} | Date: {WATERFALL_DATE, ISO}"`. Sensitivity and a
  batch's one Waterfall tab:
  `"Exit values: {each EQUITY_VALUE, compact currency, comma-separated} | Date: {WATERFALL_DATE, ISO}"`.
  On both tabs, append the source cell to each workbook equity value as in the pre-run review
  (e.g. `Exit value: {symbol}1.00B (Inputs!C23) | Date: {WATERFALL_DATE, ISO}`).
  **Several start entities** (`ENTITY_VALUES`): Waterfall `"Start entity values: {label}: {value}, … |
  Total: {total} | Date: {WATERFALL_DATE, ISO}"`; Sensitivity and a batch's one Waterfall tab
  `"Total exit values: {each scenario's total, comma-separated} | Date: …"` — every value compact currency.
  **Runs from different starts:** a batch's one Waterfall tab puts each run's `Starts at` labels, without
  ` (default)`, before its value (`"Exit values: {labels}: {value}, … | Date: …"`), and a separate tab its
  run's (`"Exit value: {labels}: {value} | Date: …"`).
- **B4** — Cap Table: execution timestamp (when the run executed). Waterfall, Vesting & Sensitivity:
  retrieved timestamp (when the tab was written).

## "Cap Table" tab

- Write the **root's summary only** — fetched with the root cap table (cap-table detail doc §Fetch; see it
  for the active `cap_table_command` noun). Sub-entity / consolidated cap tables are out of scope.
  **Several start entities:** write one summary per start entity instead (cap-table detail doc §Several
  start entities), stacked in row order, each under a title row with its company's name (then
  ` — Pro forma {label}` when that cap table is a pro forma) and a blank row between; the metadata band is
  written once. **A batch of runs from different starts:** the same, for every run's start entities, each
  cap table once, in run order.
- **Lay out per the `cap_table_command` noun's render doc** (rendering map, top of `SKILL.md`) —
  its column list, row order, and `colType`s. Header shape follows the doc:
  - **Flat column list** (e.g. `ownership` — share-class / warrant / option-pool
    rows + Total) → a single header row (`headerRows: 1`), no column-group merges (only the B2
    title merge).
  - **Grouped matrix** (e.g. `llc_cap_table_summary`) → the two-row **merged + centered** header
    per that doc's Excel form (`headerRows: 2` + `merges`).

  Same generic `write(block)` helper either way — the block differs only in `headerRows` / `merges`.
- **Ownership cells.** The `ownership` render doc's Ownership fields are fractions (0–1): write each
  ×100 (`"0.35691"` → `35.691`), so the `pct` format shows `35.69%`.
- **Money-list cells.** Every `currency` cell of this tab that comes from a money list
  (`{amount, currency}` entries: Capital contributed, and the convertibles' Principal, Interest,
  Amount and Cash paid) is written per entry's currency. One entry → the number, with the column's
  format when its `currency` is Step 3's `currency`, the USD accounting format when it is `USD`, else
  `#,##0.00" <currency>"` with the entry's code (`#,##0.00" EUR"`). Several entries → text: each entry formatted in its own currency, joined
  by `; ` (`500,000.00 USD; 250,000.00 EUR`). An empty list → `—`. These cells are the one exception
  to the per-column 1×1 format broadcast: after the column broadcast, set `numberFormat` on each
  single-entry cell whose `currency` is not Step 3's `currency` — on every single-entry cell when
  the run has no currency — a 1×1 range per cell.
- When you write the Cap Table block, **cache `cap_table_end_row = 6 + capTableBlock.values.length`** —
  the convertibles and phantom units blocks (below) and the on-request liquidation-preference
  augmentation position themselves from this cached integer, never a sheet read.
- **Convertibles (corp cap tables) — a default block beneath the cap-table block.** When the corp's
  `cap_table:list:ownership` answer (`cap-table.corp.md` §Convertibles) has rows with `kind`
  `"note_block"`, build the block from `references/rendering.ownership_note_blocks.md` and stack it under the cap-table block on the
  **Cap Table** tab, **in the same first `execute_office_js`** — it's a default companion, not an
  on-request drill. One block with its own sub-header row (`headerRows: 1`, `merges: []`), starting at
  `cap_table_end_row + 2` (one blank row below); `colTypes` per that render doc's column list (Round
  `text`, the four money columns `currency`, written by the money-list rule above); widths come from
  the existing lookup map. Provenance range: `CartaTab__Cap_Table_Convertibles`. No `note_block` rows → write nothing.
  Corp-only — never coexists with the LLC liquidation-preference append. When you write it, **cache
  `convertibles_end_row = cap_table_end_row + 1 + convertiblesBlock.values.length`**.
- **Phantom units (corp cap tables) — a default block beneath the convertibles block.** When the corp's
  `phantom` fetch (`cap-table.corp.md` §Phantom units) returns a **non-empty** `rows`, build the block
  from `references/rendering.phantom.md` and stack it on the **Cap Table** tab, **in the same first
  `execute_office_js`**. Start at `convertibles_end_row + 2`, or `cap_table_end_row + 2` with no
  convertibles block (one blank row below): the render doc's **caption** as a full-width label row
  (padded + merged — a narrow row throws), then one block with its own sub-header row
  (`headerRows: 1`, `merges: []`); `colTypes` per that render doc's column list (Phantom `text`, the
  three quantity columns `qty2`); number formats and widths come from the existing lookup maps.
  Provenance range: `CartaTab__Cap_Table_Phantom`. Empty `rows` → write nothing. Corp-only. Titled by the render doc's rule; each row whose label differs is one more text row (padded + merged) directly below the block.
- **The deeper holder view is chat-only, never written to the workbook by default** — it renders in
  chat; write it to the sheet only if the user explicitly asks.

## On-request drill-writes — shared rules (liquidation preferences & vesting)

The two augmentations below each run **after** their chat render as a **second `execute_office_js`** — never
part of the default write, never auto-written. This is the only place a tab is written a second time; it
stays non-brittle by obeying these rules — **all mandatory**. Each section below adds only its own specifics.

- **Additive only.** Write only the block you own; never touch cells another write produced.
- **Never read the workbook back to *verify*** — no post-write "did it tie out" pass (same rule as the first
  write). This bars verification reads, **not** the up-front locate/classify read the write path performs.
- **Idempotent via a `CartaTab__…` provenance named range.** Mark the block on first write; a re-request
  **unmerges + overwrites that block in place** (clear only the block you write) — never a duplicate write.
- **User's own tab → Adapt (per §Adapt mode above), else the section's fallback; never clobber the user's
  data.** Each section names its adapt-condition, its render doc (the data dictionary), and its fallback.
- **Reuse `write(block)` verbatim** — same `{values, colTypes, headerRows, merges}` shape and the same
  number-format / column-width lookup maps.

## Liquidation preferences (Cap Table tab, on request)

Reached when the user accepts the Excel offer in `cap-table.llc.md` §Liquidation preferences — appends the
liq-pref block(s) below the cap-table block. Obeys the **shared drill-write rules** above; specifics:

- **Position — append below, with a locate fallback.** The block starts at `cap_table_end_row + 2`. Resolve
  that row in order: (1) the integer **cached this session** when the cap-table block was written — no read;
  (2) if `CartaTab__Cap_Table_LiqPref` exists, it's a re-request → overwrite that block **in place**;
  (3) otherwise **locate** the cap table's end — the `CartaTab__Cap_Table` named-range address, else the
  tab's used range — and append below. **Never** overwrite/delete existing rows to make room, and **never
  add columns to the share-class rows** (locating each class row, joining by name, rewriting the merged
  header is the brittle path — forbidden). Provenance range: `CartaTab__Cap_Table_LiqPref`.
- **User's own Cap Table tab → adapt if it has liq-pref columns** (match classes by
  `interestTypeId`→`typeName`), **else append below** as above. Either way liq-pref reaches the sheet; a
  second adapt pass on a tab you already filled is fine (different columns).

Build the block(s) from `references/rendering.llc_liquidation_preferences.md` — the same two tables the
chat render uses (Economics, then Dividends). Each is one block with its own sub-header row
(`headerRows: 1`, `merges: []`); stack them under the cap-table block, the second one blank row below
the first. `colTypes` per that render doc's column list; currency / percent formats and widths come from
the existing lookup maps. Don't re-write the tab's metadata band — it's already there from the initial
write. After writing, state **one line** citing the block (e.g. _"Added liquidation preferences below
the cap table — `<citation:Cap Table!A…>`."_).

## Vesting schedule ("Vesting" tab, on request)

Reached when the user accepts the Excel offer in `cap-table.llc.md` §Vesting schedule (after a holder drill
— the `interestId` comes from `holderRows[].interests[]`). Obeys the **shared drill-write rules** above;
specifics:

- **Own new tab.** Vesting never touches the Cap Table or Waterfall tabs. Provenance range:
  `CartaTab__Vesting`, holding **one** block = every interest added this session, stacked; a later "add"
  **rewrites the whole block in place** (re-emitting all sections from held data) — never append by reading
  the sheet.
- **User's own "Vesting" tab → adapt only when exactly ONE interest goes to that tab**, else a new
  `"Vesting (Carta)"` tab. The Carta-standard layout stacks one section per interest, so mapping a second
  interest onto the first's rows is ambiguous — for multiple interests, `AskUserQuestion` (adapt which one /
  keep the Carta-standard multi-section tab).

The **Carta-standard** layout (empty / Carta's own tab):

- **Metadata band** per §Metadata band (Vesting variant); the table starts at **B6** (rows 1–5 reserved,
  column A a thin margin — as on the other tabs).
- **One section per drilled interest added to the tab**, in root/drill order (mirrors the Waterfall
  tab's per-entity sections). Each section is the render doc's **caption** as a full-width label row
  (padded + merged — a narrow row throws), then the per-tranche table block from
  `references/rendering.llc_interest_vesting_schedule.md`
  (`headerRows: 1`; `colTypes` per that doc's columns — `qty` for Nominal / Vested / Unvested, `text` for
  the rest, incl. the ISO-date Service start / end columns). Stack sections one blank row apart; a single
  interest still gets its caption.
- After writing, state **one line** citing the tab (e.g. _"Wrote the vesting schedule to the **Vesting**
  tab — `<citation:Vesting!A1>`."_).

## "Waterfall" tab

- **Run inputs** (`inputs.md` §Run inputs) first, once per run. In the Carta-standard layout, write
  the title at **B6**, then one `write(block)` at **B7** (`Input`, `Value used`, `Source`, all
  `text`, `headerRows: 1`, `merges: []`) in the same write. Format the cells as text before assigning
  values, wrap long text and leave one blank row before the first entity. The tab's
  `CartaTab__{TabKey}` covers it with the sections below.
- **Equity value by entity** (`references/rendering.<get_command noun>.md` §Equity value by entity),
  when it applies: in the Carta-standard layout, one `write(equityByEntity)` between Run inputs and
  the first entity, one blank row on each side, in the same write. Only the entities being written,
  in their order.
- One self-contained section per entity in `ordered` (root-first) — a single-node
  command (e.g. `core_results`) has one section — in order:
  1. the **breakpoints** table (`references/rendering.<get_command noun>.md`
     §Breakpoints table) — that entity's own, cached from its own first read. A `niagara_results`
     entity you are writing whose bootstrap was not sent → send it (`results.niagara_results.md`
     §Step 6b) and wait for it before the write: this tab is the only place its breakpoints show;
  2. the **BY_HOLDER allocations** table below it
     (`references/rendering.<get_command noun>.md` §Allocations table — rows +
     Total, per that doc's layout).
- Single-entity / single-node omits the section label.
- **A batch** (`SKILL.md` §Running several scenarios at once) stacks one block per run on this tab, in
  run order, one blank row apart: a title row `"Exit value: {EQUITY_VALUE, compact currency}"`
  (`"Total exit value: {total}"` with several start entities; with runs from different starts, preceded by
  `"{labels} — "`, its labels as in B3) as a full-width label row (padded +
  merged — a narrow row throws), then that run's Run inputs (its title on the next row, not at B6)
  and tables as above. The first exit value title row is at **B6**; `CartaTab__Waterfall` covers
  every block. A run that fails and is not retried gets no block (no tab, with separate tabs) and
  no value in B3: write the others, and name the missing exit value in the line below.
  **User's own Waterfall tab → adapt only for a single run**, else a new `"Waterfall (Carta)"` tab.
  **Separate tabs only when the user asks for them:** each run that finished gets its own tab
  `"Waterfall {EQUITY_VALUE, compact currency}"` (`"Waterfall {total}"` with several start entities),
  written as a single run's Waterfall tab (its B3, Run inputs title at B6) with its own
  `CartaTab__{TabKey}`. When the user names the tabs, use their names. If an earlier run already
  has that name, add ` 2`, ` 3`, … to it. A user's own tab of that name is never adapted: write
  `"{TabName} (Carta)"`. The line below cites every tab written.
- Don't write BY_TYPE or firm-filtered cuts — those stay inline
  (`references/follow-up.md`).
- In Adapt mode, include each workbook equity value and its source cell in the line below.
- After writing, state **one line** citing the tab (e.g. _"Wrote the waterfall
  to the **Waterfall** tab — `<citation:Waterfall!A1>`."_) — no inline tables, no
  BLUF lead, and **no analytical wrap-up** (no "top of the stack", no MOIC/IRR
  commentary, no ranking — that prose is what makes the model skip the menu).
  Then call `AskUserQuestion` for the Follow-up prompt with the **excel** option set
  of [`references/follow-up.md`](follow-up.md) (it already omits "Show breakpoints",
  since they're on the Waterfall tab). If you have not read `follow-up.md` in this run,
  read it first, by path from this `references/` folder (do not search for it): its labels
  and its order are the menu, so never make up a menu. Never ask in prose.

## "Sensitivity" tab

Reached from `sensitivity.<get_command noun>.md`, after the last run's write. Its own tab — it
never touches the Cap Table or Waterfall tabs; classify and write it per §Write mechanics. Provenance
range: `CartaTab__Sensitivity`.

- One self-contained section per entity in `ordered` (root-first), as on the Waterfall tab, in order:
  1. the **Breakpoints by exit value** table;
  2. the **Payout by exit value** table below it
  (`references/sensitivity.<get_command noun>.md` §Sensitivity tables) — from the runs already held,
  no extra fetch.
- After writing, state **one line** citing the tab (e.g. _"Wrote the sensitivity analysis to the
  **Sensitivity** tab — `<citation:Sensitivity!A1>`."_), then the follow-up prompt as on the
  Waterfall tab.

## Carta formulas

Reached from the results doc's §Excel — Carta formulas. These tabs replace the **Cap Table** and
**Waterfall** tabs, and only this section's steps apply to them. Never compose, edit or simplify a
formula — the renderer places each template.

**The renderer.** Read this skill's `scripts/formula_renderer.js` once, as you read its
`references/*.md` (do not search for it), and paste its whole content, verbatim, at the top of every
`execute_office_js` code below. Call `holderCount`, `layout`, `cellsToWrite`, `checks`,
`writePage`, `verify`, `report` and `explain` as below; never re-implement them. Any error it throws →
stop and report it, never guess a cell.

1. **Stash every page, then write.** One `execute_office_js` per page as it is read:
   `blobs.setJSON('wf:<execution_id>:spec:<page>', <the page as a JSON literal>)`; the first stash
   clears stale `wf:*` keys (in a batch, only on the batch's first stash). Every later call rebuilds
   `pages = [1, …, <pages>].map((n) => blobs.getJSON('wf:<execution_id>:spec:' + n))`. The last stash
   returns `holderCount(pages)`.
2. **Above 5,000 holder rows**, ask once via `AskUserQuestion`: _"This waterfall has {n} holder rows
   across {pages} pages. Write every holder row, or the class and breakpoint figures only?"_ — options
   "Write every holder row" / "Figures only". Figures only → pass `figuresOnly: true` to `layout`.
3. **Pick the layout.** Classify the workbook per §Write mechanics:
   - **Carta tabs** (empty, or the spec's sheets are Carta's own) → `layout(pages)`, or
     `layout(pages, {source: "<its source cell, as in the pre-run review>"})` when the equity value came
     from a workbook: one sheet per spec
     `sheet`, named as the spec names it.
   - **The user's own sheets** (Adapt mode) → read their used ranges, then build one cell map, spec
     name → the user's cell, for each input and figure the sheets hold: `block[row].column` →
     `'Sheet!C12'`, and `block[*].column` → the holder range, `'Sheet!C5:C40'`. Every cell of a
     holder row maps only as `block[*].column`, never one row at a time; that column receives
     Carta's holder rows, so its range has exactly one row per holder row of the block. Show it as a table
     (spec block title, row label and column heading → cell) and confirm via `AskUserQuestion`
     ("Use this mapping" / "Change a cell"). Then `layout(pages, {sheet: 'Carta inputs', cells: <the
     confirmed cell map>})`; anything unmapped goes to the `Carta inputs` sheet in the Carta layout.
   `blobs.setJSON('wf:<execution_id>:spec:binding', binding)`. In the same call, run
   `cellsToWrite(binding, pages, <page>)` for every page and `checks(binding, pages)`, and return
   only the count of writes: any error → write nothing, keep the workbook as it is, and report the
   error.
4. **Write page 1, then each further page** — one `execute_office_js` per page, in order, reading the
   binding and page blobs: `return await writePage(context, binding, pages, <page>)`. A non-empty
   `refused` (page 1 only; nothing was written) → redo step 3 with the same options, their `sheets`
   updated with `refused` as it is. A page
   whose call fails → skip step 5, and tell the user which pages were not written and that the Carta
   tabs are incomplete.
5. **Check.** One `execute_office_js`: `return report(await verify(context, binding, pages), pages[0].currency)`.
   Output the markdown it returns as is, cite the sheets in one line (e.g. _"Wrote Carta's formulas to
   the **Waterfall** and **Cap Table** tabs — `<citation:Waterfall!A1>`."_). When the equity value came
   from a workbook cell, include the value and its source cell in that line. Then go to the follow-up
   prompt as on the Waterfall tab.
