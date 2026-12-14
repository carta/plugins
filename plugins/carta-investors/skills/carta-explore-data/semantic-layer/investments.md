# Investments & Portfolio Holdings

Query investment-level data: cost basis, fair market value, unrealized gain/loss, MOIC, asset class, and investment activity by year.

> For *fund-level* performance (IRR, DPI, TVPI), use `AGGREGATE_FUND_METRICS` (see `fund-performance.md`).
> For *cap table* data (share classes, ownership %), use `SUMMARY_CAP_TABLE` (see `cap-table.md`).

## ⚠️ Common Mistakes in This Domain

| ❌ Wrong | ✅ Correct | Note |
|---|---|---|
| `INVESTMENTS` / `PORTFOLIO_COMPANIES` / `FUND_INVESTMENTS` | `AGGREGATE_INVESTMENTS` | wrong table names |
| `COST_BASIS` | `total_cost_basis` | (`AGGREGATE_INVESTMENTS` and `AGGREGATE_INVESTMENTS_HISTORY`) |
| `QUANTITY` / `SHARES` | `count_remaining_shares` | shares held now; for the shares a single purchase or sale bought or sold, use `share_quantity` on `JOURNAL_ENTRIES` (see `cash-flows.md`) |
| `COMPANY_NAME` / `LEGAL_NAME` / `CORPORATION_NAME` / `PORTFOLIO_COMPANY_NAME` / `INVESTMENT_NAME` | `issuer_name` | company name in this table; `INVESTMENT_NAME` is a valid column in the cap-table domain (`FUND_CORPORATION_OWNERSHIP`) but **does not exist** on `AGGREGATE_INVESTMENTS` |
| `SECURITY_NAME` | `asset_name` (instrument) or `issuer_name` (company) | |
| `SECURITY_TYPE` / `ASSET_CLASS` | `asset_class_type` | |
| `CURRENT_VALUE` / `FAIR_VALUE` | `remaining_value` | total FMV of remaining holdings |
| `TOTAL_NET_REALIZED` | `residual_gain_loss` (realized+unrealized combined) or `total_proceeds` (exit cash only) | `total_net_realized` does **not** exist on `AGGREGATE_INVESTMENTS` — it is a column on `AGGREGATE_FUND_METRICS` |
| `INVESTMENT_DATE` on history table | not a column — use `effective_date` range filter | `AGGREGATE_INVESTMENTS_HISTORY` only |
| `IS_ACTIVE` on history table | not a column — use `next_effective_date IS NULL` | `AGGREGATE_INVESTMENTS_HISTORY` only |
| `FUND_ID` | `fund_uuid` (VARCHAR) | |

## Common Aliases (table name aliases — use `AGGREGATE_INVESTMENTS` instead)

`PORTFOLIO_COMPANIES`, `INVESTMENTS`, `FUND_INVESTMENTS`, `PORTFOLIO`

## Table: AGGREGATE_INVESTMENTS

Each row represents one investment (fund × issuer × asset class combination). One fund can have multiple rows per portfolio company if it invested across multiple asset classes or rounds.

| Column | Description |
|--------|-------------|
| `fund_name` | Name of the investing fund |
| `firm_name` | Name of the investment firm |
| `issuer_name` | Name of the portfolio company (investee) |
| `asset_name` | Specific asset description (e.g. "Series A Preferred", "SAFE") |
| `asset_class_type` | Classification: `PREFERRED_EQUITY`, `CONVERTIBLE_DEBT`, `COMMON_EQUITY`, `WARRANTS`, `FUND_INVESTMENT`, etc. |
| `investment_date` | Date the **initial** investment was made — use for "invested in [year]" queries |
| `latest_update_effective_date` | Date of most recent update to the investment record |
| `latest_fmv_effective_date` | Date of the most recent fair market value assessment |
| `fund_entity_type_name` | Fund legal structure (`Fund`, `SPV`, etc.) |
| `total_cost_basis` | Remaining cost basis of the investment |
| `total_cost` | Total capital invested (includes all follow-ons) |
| `remaining_value` | Current FMV of remaining holdings |
| `remaining_value_per_share` | Current FMV per share |
| `total_value` | Total value (realized + unrealized) |
| `total_unrealized_gain_loss` | Current unrealized gain/loss (`remaining_value − total_cost_basis`) |
| `total_proceeds` | Cash received from partial or full exits |
| `residual_gain_loss` | Total return: `total_value − total_cost` (realized + unrealized combined). **Note:** `total_net_realized` does **not** exist on this table — that column is on `AGGREGATE_FUND_METRICS`. |
| `count_remaining_shares` | Current shares/units held |
| `tags` | Comma-delimited tags assigned by the firm (e.g. "AI, SaaS") |
| `tags_json` | JSON key-value pairs of tags |
| `is_active_investment` | `TRUE` if investment is currently held |
| `has_realization` | `TRUE` if any exit proceeds have been received |
| `is_carta_customer` | `TRUE` if portfolio company is a Carta customer |
| `most_recent_journal_entry_type` | Last transaction type (`NEW_INVESTMENT`, `CONVERSION`, `VALUATION`, etc.) |
| `fund_uuid` | Fund unique identifier |
| `firm_id` | Firm unique identifier |

### Date column disambiguation

| Query intent | Column to use |
|---|---|
| "investments made in [year]" / "new investments in 2024" | `investment_date` |
| "funded in [year]" / "cash deployed in [year]" | `investment_date` (same — this is the initial cash date) |
| "as of [date]" / "current holdings" | filter `is_active_investment = TRUE` |
| "updated in [year]" / "revalued in [year]" | `latest_update_effective_date` or `latest_fmv_effective_date` |

> **"Investments in 2024" means `YEAR(investment_date) = 2024`** — not update date, not FMV date.

## Query 1 — All Active Investments with Current Value

```sql
SELECT
    fund_name,
    issuer_name,
    asset_name,
    asset_class_type,
    investment_date,
    total_cost,
    total_proceeds,
    total_cost_basis,
    remaining_value,
    total_unrealized_gain_loss,
    ROUND((remaining_value + total_proceeds) / NULLIF(total_cost_basis, 0), 2) AS moic
FROM FUND_ADMIN.AGGREGATE_INVESTMENTS
WHERE is_active_investment = TRUE
ORDER BY remaining_value DESC NULLS LAST
LIMIT 200
```

> **`is_active_investment = TRUE` scopes this to currently-held positions only.** A fund
> relationship that's been fully exited (no remaining stake) won't appear here at all, even though
> it may still have a real `total_proceeds` / realized value worth showing. If the question is
> about the complete history — "everything ever invested," "realized and unrealized," "all
> positions past and present" — drop this filter rather than reusing Query 1 as-is; every column
> needed for a full accounting (`total_cost`, `total_proceeds`, `remaining_value`,
> `total_unrealized_gain_loss`) is already in the SELECT above.

## Query 2 — New Investments by Year

```sql
SELECT
    YEAR(investment_date)  AS investment_year,
    fund_name,
    issuer_name,
    asset_class_type,
    total_cost             AS invested_amount,
    investment_date
FROM FUND_ADMIN.AGGREGATE_INVESTMENTS
WHERE YEAR(investment_date) = {year}
ORDER BY investment_date DESC
LIMIT 200
```

## Query 3 — Investment Activity Summary by Year and Fund

```sql
SELECT
    YEAR(investment_date)  AS investment_year,
    fund_name,
    COUNT(DISTINCT issuer_name) AS companies,
    SUM(total_cost)             AS total_invested,
    SUM(remaining_value)        AS current_value,
    SUM(total_proceeds)         AS total_realized
FROM FUND_ADMIN.AGGREGATE_INVESTMENTS
GROUP BY 1, 2
ORDER BY investment_year DESC, total_invested DESC NULLS LAST
LIMIT 100
```

## Query 4 — Top Investments by MOIC

```sql
SELECT
    fund_name,
    issuer_name,
    asset_class_type,
    investment_date,
    total_cost_basis,
    remaining_value,
    total_proceeds,
    ROUND((remaining_value + total_proceeds) / NULLIF(total_cost_basis, 0), 2) AS moic,
    total_unrealized_gain_loss
FROM FUND_ADMIN.AGGREGATE_INVESTMENTS
WHERE is_active_investment = TRUE
  AND total_cost_basis > 0
ORDER BY moic DESC NULLS LAST
LIMIT 50
```

## Table: AGGREGATE_INVESTMENTS_HISTORY

Point-in-time history of investment holdings. Use this — **not** `AGGREGATE_INVESTMENTS` — for "as of [past date]" / "what did the portfolio look like at year-end" / historical valuation-and-cost questions. Each row is a holding state effective over a date range.

> **This table is NOT a clone of `AGGREGATE_INVESTMENTS`.** It has **no `is_active_investment`, no `investment_date`, no `cost_basis`, no `tags`, and no `most_recent_journal_entry_type`** column — copying those filters over is the #1 source of errors. "Active as of date X" is expressed with the effective-date range below, not an `is_active_investment` flag. Use `IS_ACTIVE_INVESTMENT` → `next_effective_date IS NULL` as the equivalent active-holding filter on this table.

### Point-in-time filter (required pattern)

To get the holding state as of a date `X`:

```sql
WHERE effective_date <= 'X'
  AND (next_effective_date IS NULL OR next_effective_date > 'X')
```

`next_effective_date IS NULL` is the current/open state. Omit the date predicate entirely only when you want the full history.

| Column | Description |
|--------|-------------|
| `fund_name` / `fund_uuid` | Investing fund |
| `issuer_name` | Portfolio company (investee) — filter company by this |
| `asset_name` | Specific asset (e.g. "Series A Preferred") |
| `asset_class_type` | Asset classification |
| `effective_date` | Date this holding state became effective |
| `next_effective_date` | Date the next state begins; `NULL` = current/open state |
| `event_types` | Transaction type(s) for the state change (e.g. proceeds, valuation) |
| `total_cost` | Total capital invested |
| `total_cost_basis` | Remaining cost basis (note: `total_cost_basis`, **not** `cost_basis`) |
| `total_proceeds` | Cash from exits |
| `remaining_value` | FMV of remaining holdings at this state |
| `total_unrealized_gain_loss` | Unrealized gain/loss at this state |
| `total_value` | Total value (realized + unrealized) |
| `count_remaining_shares` | Shares/units held at this state |

### Query 5 — Portfolio holdings as of a past date

```sql
SELECT
    fund_name,
    issuer_name,
    asset_class_type,
    total_cost,
    total_cost_basis,
    remaining_value,
    total_unrealized_gain_loss,
    ROUND(total_value / NULLIF(total_cost, 0), 2) AS gross_moic
FROM FUND_ADMIN.AGGREGATE_INVESTMENTS_HISTORY
WHERE effective_date <= '{as_of_date}'
  AND (next_effective_date IS NULL OR next_effective_date > '{as_of_date}')
ORDER BY remaining_value DESC NULLS LAST
LIMIT 200
```

## Presentation

1. **Lead with a summary** — "Your firm has N active investments across M portfolio companies with a combined value of $X"
2. **Currency** — `$X,XXX`; MOIC — `X.XXx`; gain/loss — positive in green framing, negative in parentheses
3. **Group by fund** when multiple funds are in scope
4. **Flag unrealized losses** — highlight when `total_unrealized_gain_loss < 0`
5. **Use Carta voice** — "your investments", "your portfolio", not "query results"
