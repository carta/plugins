# Rendering — phantom units (`phantom` shape)

Column/row spec for `cap_table:get:phantom` — phantom units issued, the remaining quantity (titled by
the response), and outstanding. **Auto-printed beneath the corp cap table when the corp has phantom units** (see
`references/cap-table.corp.md` §Phantom units). Number formatting is `SKILL.md` §Formatting rules;
Excel form in `references/excel-output.md` §"Cap Table" tab.

**Render straight through** — one row per `rows[]` entry, then a Total row. Quantities → two decimals
with thousands separators (`1,464,983.50`); null → `—`.

## Response shape

```
{ rows: [ { share_class_label, equity_plan_label, remaining_quantity_label, issued,
            issued_not_canceled, outstanding } ],
  total: { issued, issued_not_canceled, outstanding } }
```

## Caption (one line above the table)

`Non-dilutive — not included in outstanding, fully diluted, or ownership %.`

## Print — one table (chat)

| Column | Source | colType |
| --- | --- | --- |
| Phantom | `rows[].share_class_label` | text |
| Issued | `rows[].issued` | qty2 |
| the remaining title (below) | `rows[].issued_not_canceled` | qty2 |
| Outstanding | `rows[].outstanding` | qty2 |

**Total (bold), from `total`:** Issued `issued`, the remaining column `issued_not_canceled`,
Outstanding `outstanding`.

**Remaining column title:** title the column with the `remaining_quantity_label` that most rows
share, as sent ("Remaining units" or "Issued not canceled"); use "Issued not canceled" only when the
field is absent. Never title it yourself: what the figure means depends on the company. For each row
whose label differs from the title, add one line under the table: `<share_class_label>:
<remaining_quantity_label>`. In the Excel block that line is one more text row below the block
(`references/excel-output.md` §"Cap Table" tab).

`equity_plan_label` is not shown. No ownership column — never compute a %.
