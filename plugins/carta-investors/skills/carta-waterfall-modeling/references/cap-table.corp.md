# Cap table (share-class reader) — Waterfall Modeling

Step 6a.5 detail for the cap table read by the `ownership` noun —
matched for a corporation or deal-group target. It reads `cap_table:list:ownership`. It doesn't assume which results shape follows: after the
cap table it hands off to the generic results step (`SKILL.md` §Step 6), which dispatches on
the `get_command` noun. Column/row layout is the command-matched render doc
([`references/rendering.ownership.md`](rendering.ownership.md));
number formatting is `SKILL.md` §Formatting rules.

## Commands available via this doc

These are the only cap-table-family commands in scope while this doc is active (noun
`ownership`). **Call only the commands listed here** — never one owned by another detail
doc. The list grows as new corp readers ship.

- `cap_table:list:ownership` — the share-class summary reader (this doc).
- `cap_table:get:phantom` — phantom units, auto-printed beneath the summary when the corp has phantom units (§Phantom units).
- `cap_table:get:rights_and_preferences` — the rights & preferences companion, rendered on request (§Rights & preferences).
- `cap_table_by_stakeholder` — the by-stakeholder ownership view + single-holder drill (§Ownership by stakeholder, §Holder drill).
- `cap_table:get:security` / `cap_table:get:certificate_vesting` — a drilled security's vesting schedule, rendered on request after a holder drill (§Vesting schedule).

## Several start entities

When Step 3's `root` is `null` (the run's `available_inputs` lists `ENTITY_VALUES`), there is no one
root cap table: every `ENTITY_VALUES` row is a start entity, and each has its own. Use the row's `id`
wherever this doc says `root.issuer_id` (including the pro forma lookup in the `CAP_TABLES` row with
that `id`), and the row's `label` wherever it says the root display name. Run §Fetch, §Convertibles
and §Phantom units once per row, in row order, concurrently, and render them one after the other under
a `### {row label}` subheader; the light prompt (§Chat rendering) comes once, after the last. In
`excel`, §Excel writes each as its own block. Any later fetch in this doc (explore, holder drill,
a different date) asks **which start entity** first when there is more than one, then uses that
entity's `id` as its `corporation_id`.

## Fetch once per batch, not per scenario

Keyed by `corporation_id` + the as-of date — equity value never enters it (nor does any start entity value), so a batch of same-date
runs (`SKILL.md` §Step 5) shares **one** cap table: fetch and show it once, then print only each
scenario's results. A different as-of date is its own fetch; a separately initiated run
re-fetches. The phantom units fetch (§Phantom units) shares the same batch.

## Fetch

Show the cap table the run used for the root issuer **as of the waterfall date, before any allocations
table**. Fetched by corporation + date. Call `cap_table__list__ownership` by this name, whatever
corp noun `cap_table_command` has:

```
read_tool({"name": "cap_table__list__ownership", "arguments": {
  "corporation_id": "<root cap table>",
  "size":           100,
  "as_of":          "<WATERFALL_DATE from Step 4, as YYYY-MM-DD>"
}})
→ { results[], next, summary }
```

One page holds at most 100 rows. While the answer has a non-null `next`, send it as `after` (same
other arguments) and read the next page; render only after the last page.

`as_of` is a bare date (`YYYY-MM-DD`) — no time component. `corporation_id` is the
**root cap table**: the `CAP_TABLE_ID` sent in Step 4's `CAP_TABLES` for the row whose `id` is
`root.issuer_id` (a pro forma), otherwise `root.issuer_id` from Step 3. Every fetch in this doc uses
that same id. When it's a pro forma, its `{label}` is the `label` of the root row's `choices` entry
(the `CAP_TABLES` row whose `id` is `root.issuer_id`) whose `value` is the sent id; §Chat rendering
and §Excel show it. Response shape
+ column mapping:
[`references/rendering.ownership.md`](rendering.ownership.md).

## Convertibles (auto-printed when the corp has notes)

The convertibles are the `cap_table:list:ownership` rows (§Fetch, every page) whose `kind` is
`"note_block"`: one per round. There is no other fetch.

If there are such rows, render them beneath the share-class summary — in chat, and in
`excel` as a block beneath the Cap Table block (§Excel) — per
[`references/rendering.ownership_note_blocks.md`](rendering.ownership_note_blocks.md). If there are
none (most corps have no notes), **print nothing and never mention it**, on either surface.

## Phantom units (auto-printed when the corp has phantom units)

Alongside the share-class summary and convertibles (same `corporation_id` + date, once per
batch), fetch the phantom units:

```
read_tool({"name": "cap_table__get__phantom", "arguments": {
  "corporation_id": "<root cap table>",
  "as_of_date":     "<WATERFALL_DATE, YYYY-MM-DD>"
}})
→ { rows[], total }
```

If `rows` is **non-empty**, render it beneath the convertibles (or the share-class summary when there
are none) — in chat, and in `excel` as a block beneath them (§Excel) — per
[`references/rendering.phantom.md`](rendering.phantom.md). If empty (most corps have no phantom
units), **print nothing and never mention it**, on either surface.

## Excel

**If `<SURFACE>` is `excel`:** the summary goes to the **"Cap Table"** tab — no inline table —
per the command's results doc §Excel — fetch & write order and
[`references/excel-output.md`](excel-output.md) (one consolidated `execute_office_js`, Cap Table
block before the Waterfall block). **When the corp has notes, the convertibles table is written under
the Cap Table block on the Cap Table tab** (default write) — see `references/excel-output.md`
§"Cap Table" tab. **Phantom units follow the same rule, beneath the convertibles** (or the Cap Table
block when there are none). When the root cap table is a pro forma, the tab's title carries its
`{label}` (`references/excel-output.md` §Metadata band). The by-stakeholder view, the vesting
schedule, and rights & preferences are **not** written to the sheet.

## Chat rendering

**Chat** (default) — render inline. **Phrase the lead in past tense** — the run already happened
(Step 5). Render one short line, then the table:

> Here's the cap table for **{root display name}**{when the root cap table is a pro forma: ` — pro forma **{label}**`} as of **{WATERFALL_DATE}**:

With several start entities (§Several start entities), open with one line, _"Here are the cap tables for **{N}** start entities as of **{WATERFALL_DATE}**:"_, then each entity's table under its `###` subheader.

Render the summary per the share-class render doc, then the convertibles table (§Convertibles) and
the phantom units table (§Phantom units), if any.
After the tables, a **light prompt** via `AskUserQuestion` — default is to proceed to results:

> "Explore the cap table, or show the allocation results?"
> Options:
>
> - "Show the allocation results" ← recommended
> - "Download Carta's waterfall export" — **always** when Step 3 returned `export_command` and the surface is
>   `chat` (the export is offered, `SKILL.md` §Step 3)
> - "Explore the cap table" — look deeper into this cap table (§Explore the cap table)
> - "Cap table as of a different date" — re-fetch without re-running (below)

On **"Show the allocation results"** → the results fetch (`SKILL.md` §Step 6). On **"Download Carta's
waterfall export"** → read and follow `follow-up.md` §Download Carta's waterfall export, then repeat this prompt. On
**"Explore the cap table"** → the **Explore the cap table** sub-menu below, then repeat this prompt. On **"Cap table as
of a different date"** → ask for the date, re-fetch with the same `corporation_id` and the new
date (share-class + convertibles + phantom units), render again, and repeat this prompt. This
changes only the cap table, so also **suggest** in one line: _"Want me to re-run the waterfall as of
that date too, with the same options?"_ — on yes, restart from Step 5 with the new date.

## Explore the cap table

**"Explore the cap table"** opens a second `AskUserQuestion` — its leaves + `Back`:

> - "Show ownership by stakeholder" — the full by-stakeholder ownership table (§Ownership by stakeholder)
> - "Drill into a holder" — the holder list + single-holder drill (§Holder drill)
> - "Show rights & preferences" — the rights & preferences companion (§Rights & preferences)
> - "Back"

On **"Show ownership by stakeholder"** → the **Ownership by stakeholder** view below. On **"Drill into
a holder"** → the **Holder drill** flow below. On **"Show rights & preferences"** → the **Rights &
preferences** flow below. On **"Back"** → the light prompt. After any leaf renders, return to the
light prompt.

## Ownership by stakeholder (chat only)

On a **direct ask** — or when the user picks **"Show ownership by stakeholder"** from the **Explore the
cap table** sub-menu — render the full by-stakeholder ownership breakdown. **Never auto-shown**, **never
written to Excel**. Same `corporation_id` + `as_of_date`, paginated:

```
read_tool({"name": "cap_table__get__cap_table_by_stakeholder", "arguments": {
  "corporation_id":       "<root cap table>",
  "as_of_date":           "<WATERFALL_DATE, YYYY-MM-DD>",
  "detail":               "full",
  "include_non_dilutive": true,
  "page":                 1,
  "page_size":            25
}})
→ { count, total, stakeholders[] }
```

Render the flat table per
[`references/rendering.cap_table_by_stakeholder.md`](rendering.cap_table_by_stakeholder.md) §Columns /
§Rows — page 1 above, then every remaining page before rendering (see §Rows for the page loop +
oversize rules).

## Holder drill (chat by default; never written to Excel)

The corp per-holder view is a **drill** — and, unlike the LLC cap table, the corp default share-class
table carries **no holder list**, so every holder view costs a `cap_table_by_stakeholder` fetch
(`references/rendering.cap_table_by_stakeholder.md` §Discovery list / §Holder drill). Users drill by
**name**, never an id. **Keep fetches to a minimum:** every fetch below already carries securities, so
render the drill straight from the response in hand — **never re-fetch a holder you've already pulled.**

1. **Ask which holder** (no fetch) — free text: _"Which holder? Name one, or ask to see the list."_
   A name is the single-fetch path (step 2); the list (step 3) is only for browsing.
2. **Named a holder → fetch scoped to them** — one call, `search` + `include_securities`:

   ```
   read_tool({"name": "cap_table__get__cap_table_by_stakeholder", "arguments": {
     "corporation_id":       "<root cap table>",
     "as_of_date":           "<WATERFALL_DATE, YYYY-MM-DD>",
     "search":               "<holder name>",
     "detail":               "full",
     "include_securities":   true,
     "include_non_dilutive": true,
     "page":                 1,
     "page_size":            25
   }})
   → { count, total, stakeholders[] }
   ```

   Render the holder drill table (↳ / ↳↳) per the render doc §Holder drill **straight from this
   response** — no second call. If `search` comes back **ambiguous** (many matches), page through every
   remaining page of that search (render doc §Rows), list the result per the render doc §Discovery list,
   and drill the pick from that data — no second call. If it comes back **empty**, say so in one line and
   fall back to the list (step 3).
3. **Wants to browse, or search missed → fetch the discovery list** — page 1 with securities, then render
   the **compact grouped names** per the render doc §Discovery list (which governs the large-list subset):

   ```
   read_tool({"name": "cap_table__get__cap_table_by_stakeholder", "arguments": {
     "corporation_id":       "<root cap table>",
     "as_of_date":           "<WATERFALL_DATE, YYYY-MM-DD>",
     "detail":               "full",
     "include_securities":   true,
     "include_non_dilutive": true,
     "page":                 1,
     "page_size":            25
   }})
   → { count, total, stakeholders[] }
   ```

   When the user picks a holder from the list, **render the drill from that data — do not re-fetch.**
4. **After the drill renders, gate the vesting offer** on each drilled security's type — dispatch by
   `(security_type, id)`: **Option / Phantom** → `get:security`; **Certificate / RSA / PIU** →
   `certificate_vesting`; **RSU** → no schedule via this drill.
   - **Any drilled security has a schedule** → **offer the vesting schedule** via `AskUserQuestion`
     (`Show vesting schedule` · `Back to menu`) — see **§Vesting schedule** below.
   - **None do** (e.g. Common) → say so in one line (e.g. _"CS-101 is Common — no vesting schedule."_) —
     never skip silently.
   This is the only place vesting is offered (both drill entry points reach it here), then continue as the
   caller directed (repeat the light prompt, or return to the follow-up menu).

## Vesting schedule (on request — after a holder drill)

Normally reached from the **Holder drill** step 4 offer above. If the user asks for a vesting schedule
**directly** without having drilled yet, run the holder drill first (steps 1–3) to get the security —
a named holder is the single-fetch `search` path — then skip step 4's offer.

**Pick the security — only ones with a schedule.** Offer the drilled securities that have one; a Common
certificate has none, so never offer it (note it in one line if that drops any). One security → skip the
picker; **more than 4** → list them compactly and take a **free-text** name matched against the
`↳↳ {label}` rows. **Dispatch by `(security_type, id)`** and read
[`references/rendering.corp_vesting_schedule.md`](rendering.corp_vesting_schedule.md) first, then fetch:

```
// Option / Phantom
read_tool({"name": "cap_table__get__security", "arguments": {
  "corporation_id": "<root cap table>",
  "security":       "<securities[].label for an Option, phantom_securities[].label for a Phantom>"
}})
```
```
// Certificate / RSA / PIU
read_tool({"name": "cap_table__get__certificate_vesting", "arguments": {
  "corporation_id": "<root cap table>",
  "certificate_id": "<securities[].id for a Certificate / RSA / PIU>"
}})
```

- Ids are unique only within a type, so the `(security_type, id)` pair picks the command. For a
  Certificate / RSA / PIU, send the **drilled security's** `securities[].id`. For an Option or a Phantom,
  send its **label** (`securities[].label`, or `phantom_securities[].label`), not its id: the drill's
  `security_type` (`OptionGrant`) does not say whether the grant is an option, a SAR or a CBU, so
  `cap_table__get__security` cannot be given a type, and a label names one security.
- The caption's security label comes from that same drilled security (`securities[].label`, or
  `phantom_securities[].label`).
- Render the tranche table + caption per the render doc, in chat. Return to the menu after.

Errors: `403` / `404` / any → one line that the vesting schedule isn't available; never block results.

## Rights & preferences (on request)

On a **direct ask** — or when the user picks **"Show rights & preferences"** from the **Explore the
cap table** sub-menu — fetch the per-share-class configuration and render it as a companion beside the cap table.
Never render it unless the user asks. Read
[`references/rendering.rights_and_preferences.md`](rendering.rights_and_preferences.md) first, then:

```
read_tool({"name": "cap_table__get__rights_and_preferences", "arguments": {
  "corporation_id": "<root cap table>"
}})
→ { count, by_type, classes[] }
```

- `corporation_id` is the **root cap table** (§Fetch). It takes an optional `as_of_date`: a class created after
  that date (today by default) is left out. Leave it out here.
- Render the two tables per the render doc, in chat, beside the cap table.

Errors: `403` / `404` / any → one line that rights & preferences aren't available; never block results.

## Error handling (never block results on the cap table)

- "still running" / not-ready → offer to retry the same fetch; if declined, proceed to the results fetch.
- `403` → say the user can't view this company's cap table; `404` / any other error → one line
  that the cap table isn't available. Either way, proceed to the results fetch — its failure must not stop
  results.
