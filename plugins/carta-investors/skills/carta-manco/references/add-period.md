# Reference: add the next period (month / quarter) to an existing budget

## When to use

The sheet ends at some completed month and the user wants to extend it
forward — pull actuals for the new month and propose a budget value.

## Workflow

### 1. Detect the last completed period from existing column headers

Parse the existing period headers. This skill writes them as text
(`Jan 2026`, `Q1 2026`); other workbooks may hold date cells. Accept
both, and in a two-row header read the month from the merged top row.
Total and YTD columns are not periods. The new period is the next
month/quarter after the last one with actuals; blank cells, and zeros in
a month that has not started, are not actuals. If the new period has not
started, leave its Actual cells blank.

If it already has columns (the interleaved layout has all 12 months),
write only its Actual cells and no header. Keep the Budget values and
Variance formulas: skip the column shift in Step 2, the Budget and
Variance writes in Step 4, and Step 6. Rows that Step 5 inserts still get
their own Budget and Variance cells.

Write a new header in the same form as the existing ones:

- **Text:** set `numberFormat = [["@"]]` on the cell before writing the label.
- **Date cells:** use the **first day** of the month (April 2026 = 46113,
  not 46112 / Mar 31).

### 2. Determine the column block pattern

Inspect the prior period's block. Common shapes:

- `Actual | Budget | Variance`
- `Actual | Budget`
- `Actual` only

Use the same pattern, the same fonts/colors/number-formatting, and the
same column widths. **Shift** any year-total / Net Income columns to
the right to make room.

### 3. Pull actuals via `get-actuals.md`

`<period_start>` = first day of new period, `<period_end>` = last day
of new period.

### 4. For each existing line item

- **Actual cell.** Write the value from the DWH; 0 if no activity.
- **Budget cell.** Write `=AVERAGE(<prior_3_months_actuals_range>)` as
  a **live formula** (not a hardcoded value) so the user can audit.
- **Variance cell.** Wire the same variance formula used in prior
  months (typically `Actual − Budget`). In the interleaved layout
  (`excel-addin`), add the variance color rules from
  `add-actuals-columns.md` to the new month, replacing any already on
  those cells. If the
  sheet's other Variance columns (YTD included) color every row positive
  green and negative red, replace those rules too: months with actuals and
  YTD get the new rules, months without actuals get none. Leave any other
  formatting alone.

### 5. Insert new rows for GL accounts with new-period activity but no sheet row

- Place the row inside the correct section (Income / Expenses) using
  the section-mapping rules from `from-prior-actuals.md`.
- **Backfill prior-month actuals** from `JOURNAL_ENTRIES` for completeness so subtotals stay correct.
- Budget = trailing-3-month average (or 0 if no history).
- Let Excel auto-expand the section subtotal and year-total formulas
  by inserting rows inside the subtotal's SUM range.

### 6. Update year-total / Net Operating Income / Total Income / Total Expenses

Extend the SUM range to include the new column.

### 7. Approval gate (mandatory)

Preview as **two** tables:

**Existing rows update:**

| Line Item | Last 3-Month Avg | Proposed New Actual | Proposed New Budget | Source |
|---|---|---|---|---|

Source: `DWH actual` / `trailing-avg` / `fallback-zero`. When the period
already has columns, leave `Proposed New Budget` out of this table.

**New rows to insert:**

| Account Name | Section | Position | New Month Actual | Budget |
|---|---|---|---|---|

Wait for explicit user approval before applying.

### 8. Write

Preserve all existing column structure, formulas, and formatting in
prior columns. Don't touch them, except to replace the variance color rules
as step 4 says.

### 9. Chat summary — flag suspicious zeros

> Added April 2026 to <Sheet>. Pulled real DWH actuals for 19 lines, zero-default on 4 lines, 1 new row inserted (Recruiter Fees under Operating Expenses). Suspicious: Salary and Leased-employee guaranteed payments dropped to $0 in April — could be posting lag rather than zero spend. Confirm with your accountant before locking the column.
