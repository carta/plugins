# Rendering — `cap_table_by_stakeholder`

Column/row spec for `cap_table:get:cap_table_by_stakeholder` (`detail=full`). Number formatting:
`SKILL.md` §Formatting rules. **Chat only — never written to Excel.**

**Render straight through.** Flat, one row per stakeholder, pre-summed. Ownership fields arrive as
fractions (0–1): multiply by 100 before appending `%`. Quantities → integers with thousands
separators; phantom quantities → two decimals. Money → currency. Null/absent → `—`.

## Caption (one line above each table — only when phantom units are present)

`Non-dilutive — not included in outstanding, fully diluted, or ownership %.`

## Columns

| Column | Key | colType |
|---|---|---|
| Stakeholder | `stakeholder_group_name` | text |
| Outstanding | `outstanding_shares` | qty |
| Outstanding ownership | `outstanding_ownership` | pct |
| Fully diluted | `fully_diluted_shares` | qty |
| Fully diluted ownership | `fully_diluted_ownership` | pct |
| Capital contributed | `cash_raised` | currency |
| Phantom (outstanding) | `phantom_summary.outstanding` | qty2 |

Phantom (outstanding) only when any row carries `phantom_summary`; `—` on rows without it. A holder of
only phantom units shows `0` / `0.00%` in the other columns, as returned.

## Rows

One row per entry in `stakeholders[]`, in returned order (server sorts by fully-diluted ownership
descending). `stakeholder_group_name` is a display name and is **not unique** — the same name may
appear on multiple rows; render each row as-is, don't merge.

**Every page, before rendering** (this view is paginated). Fetch
page 1, then the remaining pages `2…ceil(total / page_size)` with the same other arguments.
**Fetch pages concurrently, never one at a time.** Render only once every page is in hand.

```
for page in 2 .. ceil(total / page_size):
  call cap_table__get__cap_table_by_stakeholder with page=page, page_size=page_size,
       same other arguments
  accumulate response.stakeholders
```

`page_size` starts at 25. The response carries `count` (rows in this page) and `total`
(stakeholders across all pages). A page cut to fit the response comes back with `meta.truncated:
true` and a `next`: re-page from page 1 at its `next.page_size`, discarding partials, and again
whenever another page is cut. **Never drop data to fit** — shrinking `page_size` is the only answer;
if one stakeholder alone doesn't fit, say the by-stakeholder view isn't available.

## Drill fields — individuals & securities (opt-in)

With `include_securities: true`, each stakeholder row additionally carries its **individuals** and
their **securities** — the backing for the holder drill (`references/cap-table.corp.md` §Holder
drill):

```
stakeholders[]: { stakeholder_group_name, outstanding_shares, outstanding_ownership,
                  fully_diluted_shares, fully_diluted_ownership, cash_raised,
                  invested_capital_share_classes: [ { id, name, remaining_invested_capital } ],
                  phantom_summary: { issued, issued_not_canceled, outstanding },
                  individuals: [ { stakeholder_id, stakeholder_name,
                      securities: [ { id, security_type, certificate_subtype,
                                      share_class_id, label, share_class_name, quantity,
                                      custom_fields: [ { name, value } ] } ],
                      phantom_summary: { issued, issued_not_canceled, outstanding },
                      phantom_securities: [ same shape as securities[] ] } ] }
```

Without `include_securities`, rows carry only the group-level fields above (no `individuals`).
`phantom_summary` / `phantom_securities` come with `include_non_dilutive: true`, only on holders with
phantom units.

## Discovery list (drill entry — chat only)

When the user picks **Drill into a holder**, render this command as the holder list instead of the
flat table: fetch page 1 with `include_securities: true` and read `total`. If the list is genuinely
large (`total` > ~40), ask which group first (or "type a name"), fetch with that as `search`, page
through every remaining page of that search (§Rows — `total` is per-search, not the unscoped total),
and list that subset; if it matches nothing, say so in one line and list all of them. Otherwise fetch
every remaining page (§Rows) and print a **compact list grouped by `stakeholder_group_name`** — all of them,
one line per group, `individuals[].stakeholder_name` comma-separated. Do **not** print securities here —
but they back the drill (§Holder drill), so a holder already listed needs **no** second fetch. Show a
name's group beside it only when two individuals share a name.

## Holder drill (chat only — never written to Excel)

Render the drilled holder as an **additional table** with two row markers, mirroring the LLC holder
drill — built from that holder's `stakeholders[]` entry, whether it came from a scoped `search` or the
already-fetched list (`references/cap-table.corp.md` §Holder drill governs when to fetch vs reuse):

- **Holder row:** `↳ {stakeholder_group_name}` — fill **Outstanding** `outstanding_shares`, **FD**
  `fully_diluted_shares`, **Capital contributed** `cash_raised` from the group row; the per-security
  columns blank.
- **Security row**, one per security across the row's `individuals[].securities[]`: `↳↳ {label}` —
  **Type** derived from `security_type` (+ `certificate_subtype`), **Share class** `share_class_name`,
  **Quantity** `quantity`; the aggregate columns blank.
- **Phantom row**, one per entry in `individuals[].phantom_securities[]`, after the security rows: same
  as a security row, with **Type** `Phantom`.

Columns (markdown): `Holder / security | Type | Share class | Quantity | Outstanding | FD | Capital contributed`.

The ↳ totals are at the **group** level: for a single-stakeholder holder they are that holder's; for a
multi-person group (an org / firm) they span the whole group while the ↳↳ rows show the drilled
holder's securities — say so in one line (_"Totals are for the {group} group."_) when the row carries
more than one individual. **Strike / threshold / vesting / invested-capital are not on these rows** —
they appear in the per-security vesting drill (`references/rendering.corp_vesting_schedule.md`),
reached by dispatching each security by `(security_type, id)` (ids are unique only within a type).

## Answering on-demand questions (the drill returns more than it prints)

The rollup carries more than the drill prints. On a direct ask, read the key off the already-fetched
response (no re-fetch):

| Ask (natural language) | Key |
|---|---|
| remaining / unreturned invested capital for a holder | `stakeholders[].invested_capital_share_classes[]` — `remaining_invested_capital` per share class `name`; a holder total is their sum |
| a security's share-class id | `individuals[].securities[].share_class_id` |
| a security's certificate subtype | `individuals[].securities[].certificate_subtype` |
| total capital contributed across holders | sum of `stakeholders[].cash_raised` across all holders |
| a holder's phantom units issued / issued (not canceled) | `stakeholders[].phantom_summary.issued`, `.issued_not_canceled` |
| a custom field, asked by its name (e.g. "MOIC Hurdle") | `individuals[].securities[].custom_fields[]` — match the ask to `name`, answer its `value` |

The total row needs every holder from a fetch without `search` (§Rows); if the response in hand is
`search`-scoped, re-fetch without it first.

Format per `SKILL.md` §Formatting rules; null-dropped — never fabricate.
