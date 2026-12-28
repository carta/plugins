# Reference: sheet-wide pacing overview

## When to use

Open prompts like:

- "How are we pacing this year?"
- "Compare YTD to budget."
- "Are we on track?"
- "What's our variance?"

## Workflow

### 1. Read the existing budget from the workbook

- Identify the budget tab (ask if ambiguous).
- Parse line items, sections, monthly columns, annual total column.

### 2. Pull YTD actuals — `get-actuals.md`

`<period_start>` = first day of budget year, `<period_end>` = last
completed month (ask if the year hasn't ended).

### 3. Match line items to GL accounts

Name first, GL code as tiebreaker — same logic as `refresh-existing.md`.

### 4. Compute pacing metrics (per line)

```
actual_ytd       = SUM(monthly_actuals from Jan to <period_end>)
budget_ytd       = SUM(monthly_budget from Jan to <period_end>)
variance         = actual_ytd - budget_ytd
pct_consumed     = actual_ytd / annual_budget        (blank if annual_budget == 0)
pct_year         = months_elapsed / 12
run_rate         = actual_ytd / months_elapsed * 12
projected_var    = run_rate - annual_budget
flag             = "New activity" if annual_budget == 0 and actual_ytd > 0
                   "OK" if annual_budget == 0
                   "Over" if pct_consumed > pct_year + 0.10
                   "Under" if pct_consumed < pct_year - 0.10
                   "OK" otherwise
```

Check the flag rules in order; the first match wins. The 10% threshold is
in percentage points of the annual budget: at 6 of 12 months, `Over` is
above 60% consumed and `Under` is below 40%.

### 5. Output — depends on Step 1's spreadsheet-state answer

**"New tab"** — write a `Budget vs Actuals` tab with columns:

| Section | Line Item | Annual Budget | YTD Budget | YTD Actual | Variance | % Consumed | % Year Elapsed | Run-Rate | Projected Variance | Flag |
|---|---|---|---|---|---|---|---|---|---|---|

All numerical columns as live formulas where possible (so the user
can rerun by editing source data).

**"Alongside existing tab"** — append columns `YTD Actual | Variance | % Consumed | Flag` to the right of the existing structure.

**"Chat only"** — render the same table inline; don't write.

#### Color coding — Variance column (excel-addin only)

Color by whether the line did better or worse than budget, not by sign
alone. `Variance` is `actual_ytd - budget_ytd`, so the same sign means
opposite things for income and expenses:

| Row is in | Positive variance | Negative variance |
|---|---|---|
| Income, and Net Operating Income | green `#0A8A4A` (favorable) | red `#C0392B` (unfavorable) |
| Expenses | red `#C0392B` (unfavorable) | green `#0A8A4A` (favorable) |

Zero or blank keeps the default color.

Use conditional formatting so the color follows the value if the user edits source data — never hard-code colors per cell.

- **Excel add-in (`<RUNTIME>` = `excel-addin`):** add two `cellValue` conditional-format rules (`greaterThan` / `lessThan`, `formula1: "0"`, setting `format.font.color` from the table) on the Variance cells of each section separately — never one rule pair across the whole column.
- **Local file (`<RUNTIME>` = `local-file`):** `write_workbook.py` has no conditional-format op, so skip the variance coloring and leave the Variance cells in the default color.

Apply the same table to the `Projected Variance` column if it's written — it is also actual minus budget.

#### Color coding — Flag column (excel-addin only)

Apply a background fill to the `Flag` column based on the value so users can scan pacing health at a glance. **This is a fill rule** — the Flag column carries text, not numbers, so font color (used for Variance) wouldn't add signal.

- **`Over`** → red `#F8D7DA`
- **`Under`** → yellow `#FFF3CD`
- **`New activity`** → blue `#D1ECF1`
- **`OK`** → no fill (default)

Use conditional formatting so the fill follows the cell value when the user edits the underlying data — never hard-code the fill per cell.

- **Excel add-in (`<RUNTIME>` = `excel-addin`):** add three `cellValue` conditional-format rules on the Flag column range, each with `operator: "equalTo"`, `formula1: "\"Over\""` / `"\"Under\""` / `"\"New activity\""`, and `format.fill.color = "#F8D7DA"` / `"#FFF3CD"` / `"#D1ECF1"` respectively.
- **Local file (`<RUNTIME>` = `local-file`):** `write_workbook.py` has no conditional-format op, so skip the Flag fill and leave the Flag cells unfilled.

### 6. Key tie-outs

Always surface a small **Key tie-outs** block after the table:

- **Total income — YTD Actual vs YTD Budget.**
- **Total expenses — YTD Actual vs YTD Budget.**
- **Projected full-year Net Operating Income** vs budgeted NOI.
- **N lines over pace, M lines under pace, K new activity.**

### 7. Chat summary

One or two sentences with the worst-pacing line(s) named, plus the
projected full-year NOI delta. Pointer to the analysis tab.
