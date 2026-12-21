# Form ADV — Source Tables, Field Mappings & SQL Queries

---

### Source Tables

| Table | Purpose |
|---|---|
| `FUND_ADMIN.FUNDS` | Fund metadata: entity type, legal structure, vintage/formation date, investment strategy, fund size, firm. Query 1 does not return where a fund is organized: Query 9 reads the optional incorporation country and Query 10 the optional domicile country, each when the warehouse has the column; where they are missing or blank, a filing or the user's own answer says where a fund is organized (SKILL.md Step 3). Funds formed after the reporting date, and entities with no onboarding status, are not placed; Query 5 lists them. |
| `FUND_ADMIN.JOURNAL_ENTRIES` | Balance sheet: cash, cost of investment, unrealized G/L, other assets, borrowings (all account types) |
| `FUND_ADMIN.MONTHLY_NAV_CALCULATIONS` | Fund-level NAV (LP/GP split), cumulative and annual contributions/distributions, and the fund-level unfunded commitments that stand in for a fund with no investor rows |
| `FUND_ADMIN.PARTNER_MONTHLY_NAV_CALCULATIONS` | **Partner-level point-in-time** NAV and active membership per fund at month-end. Use this for any reporting-date investor count or NAV breakdown, and for unfunded commitments (each investor's cumulative commitment less contributions, never below zero). |
| `FUND_ADMIN.AGGREGATE_FUND_METRICS` | LP and GP investor counts (current snapshot — fallback only) |
| `FUND_ADMIN.AGGREGATE_INVESTMENTS` | Active portfolio companies snapshot (current state). |
| `FUND_ADMIN.AGGREGATE_INVESTMENTS_HISTORY` | Point-in-time portfolio holdings — use with `EFFECTIVE_DATE <= reporting_date` for historical Form ADV filings. |
| `FUND_ADMIN.PARTNER_DATA` | Investor demographics (current snapshot): country (US/non-US), entity type, commitment size. Used for classification, not for point-in-time NAV. |

### Key Fields Mapping

| Output Field | Source | Account Type / Column | Form ADV Use |
|---|---|---|---|
| Cash | JOURNAL_ENTRIES | account_type 1000–1099 | Sched D §7.B.(1): gross assets |
| Cost of Investment | JOURNAL_ENTRIES | account_type 1100 | Sched D §7.B.(1): FMV (cost basis) |
| Unrealized G/L | JOURNAL_ENTRIES | account_type 1101 | Sched D §7.B.(1): FMV (unrealized) |
| Other Assets | JOURNAL_ENTRIES | account_type 1102–1899 (includes receivables and any netting or contra-asset accounts, which carry negative balances) | Sched D §7.B.(1): gross assets |
| Total Borrowings | JOURNAL_ENTRIES | account_type 2000–2099 (negated) — debt only | Sched D §7.B.(1): borrowings outstanding |
| Other Liabilities | JOURNAL_ENTRIES | account_type 2100–2999 (negated) | Surfaced for review; not part of borrowings |
| Unfunded Commitments | PARTNER_MONTHLY_NAV_CALCULATIONS (fund-level MONTHLY_NAV_CALCULATIONS when a fund has no investor rows that month) | Sum over investors of GREATEST(commitment − contributions, 0), a missing amount being zero: an overpaid investor owes nothing and does not offset the others | Regulatory AUM addback |
| Regulatory AUM | Computed | Gross Assets + Unfunded Commitments | Item 5.D, 5.F |
| Gross asset value (Q11) | Computed by the generators, not in Query 1 | Gross Assets + Unfunded Commitments (`gross_plus_uncalled`, the default) or Gross Assets alone (`gross_only`); no figure for the first when Unfunded Commitments is NULL | Sched D §7.B.(1) Q11 |
| Net Asset Value | MONTHLY_NAV_CALCULATIONS | ending_total_nav | Sched D §7.B.(1): NAV; Form PF |
| # Beneficial Owners (per fund) | PARTNER_MONTHLY_NAV_CALCULATIONS | distinct partner_id at month_end_date | Sched D §7.B.(1) Q.13 |
| # LP records (firm) | Query 3 firm_aggregates | distinct partner_id across funds; an investor in several funds usually has a different partner_id in each, so this is an upper bound on distinct investors | Item 5.D, 5.F.(3) — firm-level LP count |
| RAUM of funds organized outside the US (per currency) | Query 1 `regulatory_aum` of the funds the user confirmed as organized outside the US (`organized_outside_us`), summed within one `reporting_currency` | Item 5.F.(3), the figure to start from. Feeders and funds of funds are counted once when Queries 7 and 8 are saved (the own-fund check); without them they may be counted twice, because Carta does not mark them |
| Funds organized outside the US, out of all funds | Count of funds with `organized_outside_us` over all funds in Query 1 (the guide divides clients outside the US by the clients Item 5.D shows, each fund being one client) | Item 5.C.(2) |
| % Non-US (firm) | Query 3 firm_aggregates | partner_country bucketed, distinct partner_id | Item 5.F.(3) investor look-through (Q16-style estimate) |
| LP NAV, US LP NAV, non-US LP NAV, % non-US LP NAV (per currency) | Query 4 lp_nav_by_currency | partner NAV summed only within one fund reporting currency | Item 5.F.(3) investor look-through (Q16-style estimate) |
| Fund Formation Date | FUNDS | vintage_date | Sched D §7.B.(1) Q.6 |
| Funds not placed (name, formation date, reason) | Query 5 | vintage_date after the reporting date, or empty is_onboarding | Named to the user and listed in the guide's Actions tab; not in the filing figures |
| Legal Structure | FUNDS | legal_structure | Sched D §7.B.(1) organizational form |
| Administered by Carta | FUNDS | is_administered_by_carta | Sched D §7.B.(1) Q26 (administrator); investments-only access sets it too |
| % owned by funds of funds | Query 2 | `pct_fund_of_funds_nav`: NAV of LPs whose `partner_entity_type` is `fund_of_funds` over the NAV of all partners | Sched D §7.B.(1) Q15.(a) |
| % owned by the adviser (GP share) | Query 2 | `pct_gp_commitment`: GP partners' committed capital over all partners' | Sched D §7.B.(1) Q14: GP commitments, plus (registered advisers) the commitments of LP records that are the firm's own funds, over all commitments before those records leave; other related persons are not identified |
| Asset composition (six categories) | Query 1 `portfolio_pit.asset_category` | Each active position (defined under "Point-in-Time vs. Snapshot") is in one category, the first that applies: pooled vehicle, digital asset, option or warrant, exchange-traded, private equity, other alternatives | Sched D §5.K.(1); compared with the ledger FMV (cost plus unrealized) by `data_checks.py`, which warns when positions are under 90% of it |
| Fund Type | FUNDS | investment_strategy_code (a hint; null when the fund has no NAV and no journal entries) | Sched D §7.B.(1) Q10 fund type classification |

### Important: Date Field

Use `effective_date` (accounting date) from `JOURNAL_ENTRIES`. The datashare table already filters to posted, non-deleted entries — **do not** add an additional `posted_date <= reporting_date` filter, as it will exclude valid backdated entries and misalign with the Carta balance sheet.

### Fund Universe — Funds in the Filing, Funds Left Out, Funds Not Placed

Every query reads `Fund` and `SPV` entities from `FUND_ADMIN.FUNDS`, and they fall into three groups:

1. **In the filing** (Queries 1–4): `is_onboarding = FALSE` and `vintage_date` is empty or on or before the reporting date. A fund formed after the reporting date appears in none of their results: not as a Schedule D §7.B.(1) row, not in the fund count, and not in the firm-level LP counts or LP NAV. Run as of 2025-12-31, a fund formed in 2026 is left out.
2. **Left out for its date** (Query 5, `formed_after_reporting_date`): `is_onboarding = FALSE` and `vintage_date` after the reporting date.
3. **Not placed because its onboarding status is empty** (Query 5, `onboarding_status_unknown`): `is_onboarding` is `NULL`. Queries 1–4 skip these. Such entities are often wholly-owned subsidiary vehicles that roll up into a parent fund and are not on the filing, so the skill never adds them; it names each one and the user decides.

An entity flagged as onboarding (`is_onboarding = TRUE`) is in none of the groups and is never listed.

`vintage_date` is the formation date shown as "Formation date" in the outputs. A fund with no `vintage_date` is kept, because Carta cannot say it was formed after the reporting date, and its formation date shows as `—`. The skill names every such fund to the user, with or without data, says it is counted in the filing, and leaves the decision to them: Form ADV asks for each private fund the firm advises, with no exception for a fund that has no investment activity. For a registered adviser, the fund is counted as its Schedule D section, one Item 5.F account and one Item 5.D client; an ERA does not file Item 5, so the fund counts only as its Schedule D section. Keep the predicate identical across Queries 1–4 so they describe the same set of funds.

**The user is told about every row Query 5 returns.** The skill names each one when it delivers the filing. `vintage_date` is the GL vintage date, which can be later than the fund's legal formation, so a fund left out for its date may belong in the filing. If one belongs in the filing, its vintage date in Carta must be corrected and the filing run again.

### Point-in-Time vs. Snapshot — Rule of Thumb

For any filing-date Form ADV value (investor counts, US/non-US %, asset composition, NAV by partner), use a **point-in-time** source filtered to `reporting_date`:

- Partner membership / counts → `PARTNER_MONTHLY_NAV_CALCULATIONS` at `month_end_date = reporting_date`.
- Per-partner NAV at reporting date → `PARTNER_MONTHLY_NAV_CALCULATIONS.ending_total_nav`.
- Portfolio holdings at reporting date → `AGGREGATE_INVESTMENTS_HISTORY` with `EFFECTIVE_DATE <= reporting_date` + QUALIFY most-recent-per-position. **A position is one asset of one issuer in one fund**: the QUALIFY partitions by `fund_uuid, general_ledger_issuer_id, general_ledger_asset_id`. An issuer with several assets (common and preferred stock, several notes or warrants) keeps one row per asset, so the positions add up to the ledger's cost plus unrealized gain or loss.

`AGGREGATE_INVESTMENTS`, `AGGREGATE_FUND_METRICS`, and `PARTNER_DATA` are **current snapshots** and are only used as fallbacks (e.g. classification fields where point-in-time isn't required) or when a fund has no NAV calc for the reporting month.

---

### LP Records Left Out of the Counts

An LP record with no commitment and no NAV is not an investor in any real sense, so it is left out of every count. A record with a commitment but no NAV (committed, not yet funded) and a record with NAV but no commitment are counted. GP records are never left out. Queries 1 to 4, 6 and 8 each read this one condition, written the same way in each (`pd` is `PARTNER_DATA`, `pmn` is `PARTNER_MONTHLY_NAV_CALCULATIONS`; a missing commitment or NAV is zero):

```text
LEFT_OUT_LP_RECORD: COALESCE(pd.is_limited_partner, FALSE) AND COALESCE(pd.total_capital_commitment_amount_current, 0) = 0 AND COALESCE(pmn.ending_total_nav, 0) = 0
```

Queries 1 to 4 drop these records from their counts (Query 1 also returns how many as `lp_records_left_out`, per fund). Queries 6 and 8 still return them, with `is_counted` false, so the guide and the workbook can list them; the build keeps them out of every count. The filer adds them back by typing a higher Q13 number, or by switching a row's Counted cell on the workbook's Investor List to Yes; the guide lists the LP records Query 3 does not count (each `partner_id` once) in the last group of its investor look-through. A record counted in one currency and left out in another is counted and not listed there. A fund with no partner calculation at the reporting month-end falls back to Carta's current investor counts, which cannot leave records out.

---

### Query 1 — Regulatory AUM, Fund Detail, and Capital Activity

Produces per-fund Schedule D §7.B.(1) rows. Substitute `{reporting_date}` with the user's reporting date (YYYY-MM-DD) before executing.

```sql
WITH
constants AS (
    SELECT LAST_DAY('{reporting_date}'::DATE) AS reporting_date
),

funds AS (
    SELECT
        f.fund_uuid,
        f.fund_name,
        f.entity_type_name,
        f.legal_structure,
        f.vintage_date,
        f.vintage_year,
        f.investment_strategy_code,
        f.is_administered_by_carta,
        f.fund_size                    AS total_fund_commitment,
        f.fund_family_name,
        f.firm_name,
        f.firm_id,
        f.reporting_currency,
        f.is_parallel_entity,
        c.reporting_date
    FROM FUND_ADMIN.FUNDS f
    CROSS JOIN constants c
    WHERE f.entity_type_name IN ('Fund', 'SPV')
      AND f.is_onboarding = FALSE
      AND (f.vintage_date IS NULL OR f.vintage_date <= c.reporting_date)
),

je_balances AS (
    -- Borrowings narrowed to debt accounts (2000-2099 typically: LOC, term loans) — payables,
    -- accrued expenses, and due-to-broker are not "borrowings outstanding" under Form ADV §7.B.(1).
    -- other_liabilities is surfaced separately for review but is NOT part of regulatory AUM.
    SELECT
        j.fund_uuid,
        SUM(CASE WHEN j.account_type BETWEEN 1000 AND 1099 THEN j.amount ELSE 0 END)  AS cash,
        SUM(CASE WHEN j.account_type = 1100                THEN j.amount ELSE 0 END)  AS cost_of_investment,
        SUM(CASE WHEN j.account_type = 1101                THEN j.amount ELSE 0 END)  AS unrealized_gl,
        SUM(CASE WHEN j.account_type BETWEEN 1102 AND 1899 THEN j.amount ELSE 0 END)  AS other_assets,
       -SUM(CASE WHEN j.account_type BETWEEN 2000 AND 2099 THEN j.amount ELSE 0 END)  AS total_borrowings,
       -SUM(CASE WHEN j.account_type BETWEEN 2100 AND 2999 THEN j.amount ELSE 0 END)  AS other_liabilities
    FROM FUND_ADMIN.JOURNAL_ENTRIES j
    INNER JOIN funds f ON j.fund_uuid = f.fund_uuid
    WHERE j.effective_date <= f.reporting_date
    GROUP BY j.fund_uuid
),

-- Uncalled commitment is owed investor by investor: one that paid past its commitment owes nothing, and its
-- overpayment must not shrink what the others still owe. A missing commitment or contribution on an investor row
-- is zero, as in LEFT_OUT_LP_RECORD. A fund with no investor rows that month keeps the fund-level figure in nav_data.
partner_unfunded AS (
    SELECT
        pmn.fund_id AS fund_uuid,
        SUM(GREATEST(COALESCE(pmn.cumulative_total_commitment, 0) - COALESCE(pmn.cumulative_total_contributions, 0), 0)) AS unfunded_commitments
    FROM FUND_ADMIN.PARTNER_MONTHLY_NAV_CALCULATIONS pmn
    INNER JOIN funds f ON pmn.fund_id = f.fund_uuid
    WHERE pmn.month_end_date = f.reporting_date
    GROUP BY pmn.fund_id
),

nav_data AS (
    SELECT
        n.fund_uuid,
        n.ending_total_nav,
        n.ending_lp_nav,
        n.ending_gp_nav,
        n.cumulative_commitment_amount,
        n.cumulative_total_contributions,
        n.cumulative_lp_contributions,
        n.cumulative_gp_contributions,
        n.cumulative_total_distributions,
        n.cumulative_lp_distributions,
        n.cumulative_gp_distributions,
        COALESCE(pu.unfunded_commitments,
                 GREATEST(n.cumulative_commitment_amount - n.cumulative_total_contributions, 0)) AS unfunded_commitments
    FROM FUND_ADMIN.MONTHLY_NAV_CALCULATIONS n
    INNER JOIN funds f ON n.fund_uuid = f.fund_uuid
    LEFT JOIN partner_unfunded pu ON pu.fund_uuid = n.fund_uuid
    WHERE n.is_firm_rollup = FALSE
      AND n.month_end_date = f.reporting_date
    -- No ordering column: the client route's MONTHLY_NAV_CALCULATIONS has no LAST_REFRESHED_AT (see client_route_schemas.json).
),

annual_activity AS (
    SELECT
        n.fund_uuid,
        SUM(n.total_contributions)  AS annual_subscriptions,
        SUM(n.total_distributions)  AS annual_distributions,
        SUM(n.lp_contributions)     AS annual_lp_subscriptions,
        SUM(n.lp_distributions)     AS annual_lp_distributions,
        SUM(n.gp_contributions)     AS annual_gp_subscriptions,
        SUM(n.gp_distributions)     AS annual_gp_distributions
    FROM FUND_ADMIN.MONTHLY_NAV_CALCULATIONS n
    INNER JOIN funds f ON n.fund_uuid = f.fund_uuid
    WHERE n.is_firm_rollup = FALSE
      AND n.month_end_date BETWEEN DATE_TRUNC('year', f.reporting_date) AND f.reporting_date
    GROUP BY n.fund_uuid
),

-- Point-in-time investor counts: join PARTNER_MONTHLY_NAV_CALCULATIONS (point-in-time membership)
-- to PARTNER_DATA (LP/GP classification). Partners present in the monthly calc at the exact
-- reporting month-end are counted as active at that date.
-- Falls back to AGGREGATE_FUND_METRICS (current snapshot) for funds with no NAV calc that month.
investor_counts_pit AS (
    SELECT
        pmn.fund_id AS fund_uuid,
        COUNT(DISTINCT CASE WHEN pd.is_limited_partner AND NOT (COALESCE(pd.is_limited_partner, FALSE) AND COALESCE(pd.total_capital_commitment_amount_current, 0) = 0 AND COALESCE(pmn.ending_total_nav, 0) = 0) THEN pmn.partner_id END) AS count_lps,
        COUNT(DISTINCT CASE WHEN COALESCE(pd.is_limited_partner, FALSE) AND COALESCE(pd.total_capital_commitment_amount_current, 0) = 0 AND COALESCE(pmn.ending_total_nav, 0) = 0 THEN pmn.partner_id END) AS count_lps_left_out,
        COUNT(DISTINCT CASE WHEN pd.is_general_partner THEN pmn.partner_id END) AS count_gps,
        TRUE                                                                 AS is_point_in_time
    FROM FUND_ADMIN.PARTNER_MONTHLY_NAV_CALCULATIONS pmn
    INNER JOIN funds f  ON pmn.fund_id = f.fund_uuid
    LEFT  JOIN FUND_ADMIN.PARTNER_DATA pd
           ON pmn.fund_id    = pd.fund_uuid
          AND pmn.partner_id = pd.partner_id
    WHERE pmn.month_end_date = f.reporting_date
    GROUP BY pmn.fund_id
),

investor_counts_snapshot AS (
    SELECT
        m.fund_uuid,
        m.count_lps,
        0 AS count_lps_left_out,
        m.count_gps,
        FALSE AS is_point_in_time
    FROM FUND_ADMIN.AGGREGATE_FUND_METRICS m
    INNER JOIN funds f ON m.fund_uuid = f.fund_uuid
    -- The client route has no LAST_REFRESHED_AT, and its _pk column is not confirmed for AGGREGATE_FUND_METRICS, so
    -- order by columns the repo documents for it: newest month_end_date, then the larger counts.
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY m.fund_uuid
        ORDER BY m.month_end_date DESC, m.count_lps DESC, m.count_gps DESC
    ) = 1
),

investor_counts AS (
    -- LEFT JOIN replaces UNION ALL (DWH endpoint rejects set operations in CTEs).
    -- Priority: point-in-time over snapshot; is_point_in_time=TRUE when pit row exists.
    SELECT
        f.fund_uuid,
        COALESCE(pit.count_lps,  snap.count_lps,  0) AS count_lps,
        COALESCE(pit.count_lps_left_out, 0)            AS count_lps_left_out,
        COALESCE(pit.count_gps,  snap.count_gps,  0) AS count_gps,
        (pit.fund_uuid IS NOT NULL)                    AS is_point_in_time
    FROM funds f
    LEFT JOIN investor_counts_pit      pit  ON f.fund_uuid = pit.fund_uuid
    LEFT JOIN investor_counts_snapshot snap ON f.fund_uuid = snap.fund_uuid
),

-- Point-in-time portfolio holdings: use AGGREGATE_INVESTMENTS_HISTORY filtered to
-- EFFECTIVE_DATE <= reporting_date, take the most recent record per position (the key is defined under
-- "Point-in-Time vs. Snapshot"), so Schedule D §5.K.(1) and the asset-composition tiles reflect reporting_date,
-- not today's portfolio.
portfolio_pit AS (
    SELECT
        aih.fund_uuid,
        aih.general_ledger_issuer_id,
        aih.general_ledger_asset_id,
        -- AGGREGATE_INVESTMENTS_HISTORY has NO is_active_investment column (that flag
        -- exists only on the current-snapshot AGGREGATE_INVESTMENTS). On the history
        -- table "still held as of reporting_date" is derived: the point-in-time state
        -- picked by the QUALIFY below has a non-zero remaining value. Referencing the
        -- non-existent column threw a DataWarehouseError (invalid identifier).
        (aih.remaining_value <> 0)  AS is_active_investment,
        aih.remaining_value,
        -- One category per position, the first that applies, so a position flagged twice (a pooled
        -- vehicle that is also crypto, a listed token) is counted once and the categories add up to
        -- the total. Precedence: pooled vehicle, digital asset, option or warrant, exchange-traded,
        -- then ownership interests and unflagged venture positions (preferred stock, SAFEs, notes)
        -- as private equity, and last the other alternatives. A NULL flag counts as FALSE.
        CASE
            WHEN COALESCE(aih.is_investment_in_fund, FALSE)         THEN 'pooled'
            WHEN COALESCE(aih.is_crypto_asset, FALSE)               THEN 'digital'
            WHEN COALESCE(aih.is_option_or_warrant_asset, FALSE)    THEN 'options'
            WHEN COALESCE(aih.is_public_asset, FALSE)               THEN 'exchange'
            WHEN COALESCE(aih.is_ownership_interest_asset, FALSE)   THEN 'private_equity'
            WHEN COALESCE(aih.is_alternative_or_other_asset, FALSE) THEN 'other_alt'
            ELSE 'private_equity'
        END                         AS asset_category
    FROM FUND_ADMIN.AGGREGATE_INVESTMENTS_HISTORY aih
    INNER JOIN funds f ON aih.fund_uuid = f.fund_uuid
    WHERE aih.effective_date <= f.reporting_date
    -- Latest record per position as of reporting_date. The client route has no LAST_REFRESHED_AT, so _pk DESC
    -- breaks effective_date ties deterministically and the Schedule D 5.K.(1) FMV does not flip between runs.
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY aih.fund_uuid, aih.general_ledger_issuer_id, aih.general_ledger_asset_id
        ORDER BY aih.effective_date DESC, aih._pk DESC
    ) = 1
),

portfolio_summary AS (
    SELECT
        p.fund_uuid,
        COUNT(DISTINCT CASE WHEN p.is_active_investment THEN p.general_ledger_issuer_id END)  AS active_portfolio_companies,
        -- Asset type composition for Schedule D §5.K.(1) SMA reporting; each active position is in one category.
        SUM(CASE WHEN p.is_active_investment AND p.asset_category = 'exchange'
            THEN p.remaining_value ELSE 0 END)                                                AS fmv_exchange_traded_equity,
        SUM(CASE WHEN p.is_active_investment AND p.asset_category = 'private_equity'
            THEN p.remaining_value ELSE 0 END)                                                AS fmv_private_equity,
        SUM(CASE WHEN p.is_active_investment AND p.asset_category = 'pooled'
            THEN p.remaining_value ELSE 0 END)                                                AS fmv_pooled_investment_vehicles,
        SUM(CASE WHEN p.is_active_investment AND p.asset_category = 'digital'
            THEN p.remaining_value ELSE 0 END)                                                AS fmv_digital_assets,
        SUM(CASE WHEN p.is_active_investment AND p.asset_category = 'options'
            THEN p.remaining_value ELSE 0 END)                                                AS fmv_options_and_warrants,
        SUM(CASE WHEN p.is_active_investment AND p.asset_category = 'other_alt'
            THEN p.remaining_value ELSE 0 END)                                                AS fmv_other_alternatives,
        SUM(CASE WHEN p.is_active_investment
            THEN p.remaining_value ELSE 0 END)                                                AS total_active_fmv
    FROM portfolio_pit p
    GROUP BY p.fund_uuid
),

fund_detail AS (
    SELECT
        '7.B.(1) Fund Detail'                                                           AS form_adv_section,
        -- The generators match each fund to its Query 2 row by this id.
        f.fund_uuid,
        f.fund_name,
        -- The firm's name: `build_form_adv_data.py lookups` reads it from here, so the SEC lookup has it.
        f.firm_name,
        -- The firm's id: a saved answers file is matched to the firm by it (`saved_answers.py`), never by the name.
        f.firm_id,
        -- Per-fund reporting currency. Every amount in this row is denominated in it.
        -- NULL means the fund admin hasn't set a currency in Carta — surface as-is so
        -- the LLM can prompt the user to set it rather than silently labeling it USD.
        -- Do not COALESCE to 'USD': never hardcode or default to USD.
        f.reporting_currency                                                             AS reporting_currency,
        f.entity_type_name                                                              AS entity_type,
        f.legal_structure,
        -- Carta's own flag for a parallel vehicle (a role signal for own-fund detection, Queries 7 and 8).
        f.is_parallel_entity,
        f.vintage_date                                                                  AS formation_date,
        f.vintage_year,
        f.fund_family_name,
        f.investment_strategy_code,
        -- Sched D 7.B.(1) Q26: Carta marks a fund it administers (full fund administration or investments-only access).
        f.is_administered_by_carta,
        -- The strategy code is a hint, not the filer's answer to Q10. A fund with neither NAV nor
        -- journal entries (an empty SPV, a wire-instruction entity, a feeder) gets NULL, not the
        -- warehouse default DIRECT_VENTURE, so the guide and Excel show a dash.
        CASE
            WHEN nav.fund_uuid IS NULL AND je.fund_uuid IS NULL THEN NULL
            WHEN f.investment_strategy_code IN ('DIRECT_VENTURE', 'VENTURE_CAPITAL') THEN 'Venture Capital Fund'
            WHEN f.investment_strategy_code = 'DIRECT_PE'      THEN 'Private Equity Fund'
            WHEN f.investment_strategy_code = 'REAL_ESTATE'    THEN 'Real Estate Fund'
            WHEN f.investment_strategy_code = 'FUND_OF_FUNDS'  THEN 'Other Private Fund (Fund of Funds)'
            ELSE 'Other Private Fund'
        END                                                                             AS fund_type_classification,
        -- Balance sheet / gross assets
        ROUND(je.cost_of_investment + je.unrealized_gl, 2)                              AS fair_market_value,
        ROUND(je.cash, 2)                                                               AS cash,
        ROUND(je.other_assets, 2)                                                       AS other_assets,
        ROUND(je.cost_of_investment + je.unrealized_gl + je.cash + je.other_assets, 2) AS total_gross_assets,
        ROUND(je.total_borrowings, 2)                                                   AS total_borrowings_outstanding,
        ROUND(je.other_liabilities, 2)                                                  AS other_liabilities,
        -- Regulatory AUM
        -- Unfunded stays NULL when the fund has no NAV row for the date, so the files show — and
        -- not $0. Regulatory AUM below still adds it as 0, so a missing NAV calc doesn't null out
        -- a fund that has a balance sheet.
        ROUND(nav.unfunded_commitments, 2)                                              AS unfunded_commitments,
        ROUND(
            je.cost_of_investment + je.unrealized_gl + je.cash + je.other_assets
            + COALESCE(nav.unfunded_commitments, 0), 2)                                 AS regulatory_aum,
        -- NAV (Form PF and ADV §7.B.(1))
        ROUND(nav.ending_total_nav, 2)                                                  AS net_asset_value,
        ROUND(nav.ending_lp_nav, 2)                                                     AS lp_nav,
        ROUND(nav.ending_gp_nav, 2)                                                     AS gp_nav,
        ROUND(COALESCE(nav.ending_total_nav, 0) + COALESCE(nav.unfunded_commitments, 0), 2) AS net_aum_form_pf,
        -- Capital activity — annual (Sched D §7.B.(1))
        ROUND(act.annual_subscriptions, 2)                                              AS annual_subscriptions,
        ROUND(act.annual_distributions, 2)                                              AS annual_distributions,
        ROUND(act.annual_lp_subscriptions, 2)                                           AS annual_lp_subscriptions,
        ROUND(act.annual_lp_distributions, 2)                                           AS annual_lp_distributions,
        ROUND(act.annual_gp_subscriptions, 2)                                           AS annual_gp_subscriptions,
        ROUND(act.annual_gp_distributions, 2)                                           AS annual_gp_distributions,
        -- Capital activity — inception-to-date
        ROUND(nav.cumulative_commitment_amount, 2)                                      AS total_committed_capital,
        ROUND(nav.cumulative_total_contributions, 2)                                    AS contributions_since_inception,
        ROUND(nav.cumulative_lp_contributions, 2)                                       AS lp_contributions_since_inception,
        ROUND(nav.cumulative_gp_contributions, 2)                                       AS gp_contributions_since_inception,
        ROUND(nav.cumulative_total_distributions, 2)                                    AS distributions_since_inception,
        ROUND(nav.cumulative_lp_distributions, 2)                                       AS lp_distributions_since_inception,
        -- Investor counts (Sched D §7.B.(1) Q.13: # beneficial owners)
        -- is_point_in_time = TRUE means count is as of reporting_date; FALSE = current snapshot fallback
        COALESCE(lp.count_lps, 0)                                                       AS beneficial_owners_lp,
        COALESCE(lp.count_lps_left_out, 0)                                              AS lp_records_left_out,
        COALESCE(lp.count_gps, 0)                                                       AS beneficial_owners_gp,
        COALESCE(lp.count_lps, 0) + COALESCE(lp.count_gps, 0)                          AS total_beneficial_owners,
        COALESCE(lp.is_point_in_time, FALSE)                                            AS investor_count_is_point_in_time,
        -- Portfolio composition
        COALESCE(ps.active_portfolio_companies, 0)                                      AS active_portfolio_companies,
        ROUND(ps.fmv_exchange_traded_equity, 2)                                         AS fmv_exchange_traded_equity,
        ROUND(ps.fmv_private_equity, 2)                                                 AS fmv_private_equity,
        ROUND(ps.fmv_pooled_investment_vehicles, 2)                                     AS fmv_pooled_investment_vehicles,
        ROUND(ps.fmv_digital_assets, 2)                                                 AS fmv_digital_assets,
        ROUND(ps.fmv_options_and_warrants, 2)                                           AS fmv_options_and_warrants,
        ROUND(ps.fmv_other_alternatives, 2)                                             AS fmv_other_alternatives,
        ROUND(ps.total_active_fmv, 2)                                                   AS total_active_fmv
    FROM funds f
    LEFT JOIN je_balances       je  ON f.fund_uuid = je.fund_uuid
    LEFT JOIN nav_data          nav ON f.fund_uuid = nav.fund_uuid
    LEFT JOIN annual_activity   act ON f.fund_uuid = act.fund_uuid
    LEFT JOIN investor_counts   lp  ON f.fund_uuid = lp.fund_uuid
    LEFT JOIN portfolio_summary ps  ON f.fund_uuid = ps.fund_uuid
)

SELECT * FROM fund_detail
ORDER BY fund_name, fund_uuid
```

---

### Query 2 — Per-Fund Investor Demographics (US / Non-US Breakdown)

Produces **per-fund** investor counts, US vs. non-US breakdown, and owner-type distribution for Schedule D §7.B.(1) Questions 14–16.

> **Point-in-time:** This rewrite uses `PARTNER_MONTHLY_NAV_CALCULATIONS` to determine which partners were active as of `reporting_date`, instead of the current-snapshot `PARTNER_DATA.is_active` flag. Per-partner NAV is also pulled from PMN (`ending_total_nav`) at reporting date, not from `PARTNER_DATA.total_net_asset_balance` which is current.
>
> **Entity-type buckets are mutually exclusive and count LPs only.** Each LP falls into exactly one bucket from Carta's `partner_entity_type` code (a code that is not listed, or none, is `uncategorized`, and both files show that bucket so the buckets add up to the LP count). GPs are not counted in any bucket. This prevents the percentages in Schedule D §7.B.(1) Q.16 from summing to >100%. Individuals include joint accounts, IRAs, estates and trusts of individuals, including Australian family, bare and testamentary trusts (Form ADV Item 5.D counts them as individuals); the buckets are an approximation for the filer to verify.
>
> **Country detection caveat:** `partner_country` is user-entered. Always spot-check before filing. Partners with no country on file are surfaced separately. The US list covers the US territories (Puerto Rico, Guam, American Samoa, Northern Mariana Islands, the US Virgin Islands) by code and by name, because Form ADV's "United States person" follows rule 203(m)-1 and Regulation S, which count the territories and possessions as the United States. A bare `VIRGIN ISLANDS` is left as non-US: it can mean the British Virgin Islands, so only a `U.S.`/`US` spelling or the code `VI` counts.
>
> **NAV by country:** `us_lp_nav`, `non_us_lp_nav` and `no_country_lp_nav` are amounts of `total_lp_nav` (US and non-US count only LPs with a country on file) and add up to it exactly. `pct_non_us_lp_nav` is rounded to one decimal, so the guide reads the three amounts, never rebuilds them from the share.

```sql
WITH
constants AS (
    SELECT LAST_DAY('{reporting_date}'::DATE) AS reporting_date
),

funds AS (
    SELECT f.fund_uuid, f.fund_name, f.firm_id
    FROM FUND_ADMIN.FUNDS f
    CROSS JOIN constants c
    WHERE f.entity_type_name IN ('Fund', 'SPV')
      AND f.is_onboarding = FALSE
      AND (f.vintage_date IS NULL OR f.vintage_date <= c.reporting_date)
),

-- Point-in-time partner membership at reporting_date.
-- One row per (fund_uuid, partner_id) for partners present in the monthly calc.
partner_pit AS (
    SELECT
        pmn.fund_id    AS fund_uuid,
        pmn.partner_id,
        pmn.ending_total_nav
    FROM FUND_ADMIN.PARTNER_MONTHLY_NAV_CALCULATIONS pmn
    INNER JOIN funds f ON pmn.fund_id = f.fund_uuid
    LEFT JOIN FUND_ADMIN.PARTNER_DATA pd
           ON pmn.fund_id    = pd.fund_uuid
          AND pmn.partner_id = pd.partner_id
    CROSS JOIN constants c
    WHERE pmn.month_end_date = c.reporting_date
      AND NOT (COALESCE(pd.is_limited_partner, FALSE) AND COALESCE(pd.total_capital_commitment_amount_current, 0) = 0 AND COALESCE(pmn.ending_total_nav, 0) = 0)
),

-- Join classification (LP/GP, country, entity type) from PARTNER_DATA.
-- PARTNER_DATA is a current snapshot, but classification rarely changes.
partner_classified AS (
    SELECT
        pp.fund_uuid,
        pp.partner_id,
        pp.ending_total_nav,
        pd.is_limited_partner,
        pd.is_general_partner,
        pd.partner_country,
        pd.partner_entity_type,
        pd.total_capital_commitment_amount_current,
        -- Q15.(a): only the entity type 'fund_of_funds' counts; unit trusts and managed schemes do not.
        COALESCE(LOWER(TRIM(pd.partner_entity_type)) = 'fund_of_funds', FALSE) AS is_fund_of_funds,
        -- Mutually-exclusive entity bucket from Carta's partner_entity_type codes (Form ADV Item 5.D counts
        -- joint accounts, IRAs, estates and trusts of individuals as individuals). A code not listed, or no
        -- code, is 'uncategorized'.
        CASE
            WHEN LOWER(TRIM(pd.partner_entity_type)) IN (
                'employee_benefit_plan_trustee_directed', 'employee_benefit_plan_self_directed',
                'au_superannuation_fund', 'au_govt_super_fund')                    THEN 'pension_plan'
            WHEN LOWER(TRIM(pd.partner_entity_type)) IN (
                'individual', 'joint_spouses', 'joint_other', 'estate', 'individual_retirement_account',
                'personal_trust_taxable_to_grantor', 'personal_trust_other', 'personal_trust_non_grantor_trust',
                'au_family_trust', 'au_bare_trust', 'au_testamentary_trust')       THEN 'individual'
            WHEN LOWER(TRIM(pd.partner_entity_type)) IN (
                'private_tax_exempt_foundation', 'tax_exempt_endowment', 'charitable_trust',
                'other_tax_exempt_organization')                                   THEN 'trust_foundation'
            WHEN LOWER(TRIM(pd.partner_entity_type)) IN (
                'fund_of_funds', 'au_unit_trust', 'au_wholesale_scheme', 'au_registered_scheme')
                                                                                   THEN 'other_fund'
            WHEN LOWER(TRIM(pd.partner_entity_type)) IN (
                'corporation_c', 'corporation_s', 'llc_single_member', 'llc_single_member_natural_person',
                'llc_single_member_entity_member', 'llc_taxed_as_partnership', 'llc_taxed_as_s_corporation',
                'llc_taxed_as_c_corporation', 'business_entity_other', 'partnership',
                'family_partnership_partnership_or_llc', 'au_proprietary_company',
                'au_public_company')                                               THEN 'corporate'
            ELSE 'uncategorized'
        END AS entity_bucket
    FROM partner_pit pp
    LEFT JOIN FUND_ADMIN.PARTNER_DATA pd
           ON pp.fund_uuid  = pd.fund_uuid
          AND pp.partner_id = pd.partner_id
)

SELECT
    f.fund_name,
    f.fund_uuid,

    -- Total active investors at reporting_date
    COUNT(DISTINCT CASE WHEN pc.is_limited_partner  THEN pc.partner_id END) AS lp_investors,
    COUNT(DISTINCT CASE WHEN pc.is_general_partner THEN pc.partner_id END) AS gp_investors,
    COUNT(DISTINCT pc.partner_id)                                          AS total_active_investors,

    -- US vs. Non-US investor counts
    COUNT(DISTINCT CASE WHEN pc.is_limited_partner
        AND UPPER(TRIM(pc.partner_country)) IN (
            'US', 'USA', 'UNITED STATES', 'UNITED STATES OF AMERICA',
            'U.S.', 'U.S.A.', 'UNITED STATES OF AMERICA (USA)',
            'PR', 'PUERTO RICO', 'GU', 'GUAM', 'AS', 'AMERICAN SAMOA', 'MP', 'NORTHERN MARIANA ISLANDS',
            'VI', 'U.S. VIRGIN ISLANDS', 'US VIRGIN ISLANDS', 'UNITED STATES VIRGIN ISLANDS',
            'VIRGIN ISLANDS (U.S.)', 'VIRGIN ISLANDS (US)')
        THEN pc.partner_id END)                                            AS us_lp_investors,
    COUNT(DISTINCT CASE WHEN pc.is_limited_partner
        AND UPPER(TRIM(pc.partner_country)) NOT IN (
            'US', 'USA', 'UNITED STATES', 'UNITED STATES OF AMERICA',
            'U.S.', 'U.S.A.', 'UNITED STATES OF AMERICA (USA)',
            'PR', 'PUERTO RICO', 'GU', 'GUAM', 'AS', 'AMERICAN SAMOA', 'MP', 'NORTHERN MARIANA ISLANDS',
            'VI', 'U.S. VIRGIN ISLANDS', 'US VIRGIN ISLANDS', 'UNITED STATES VIRGIN ISLANDS',
            'VIRGIN ISLANDS (U.S.)', 'VIRGIN ISLANDS (US)')
        AND pc.partner_country IS NOT NULL
        THEN pc.partner_id END)                                            AS non_us_lp_investors,
    COUNT(DISTINCT CASE WHEN pc.is_limited_partner
        AND pc.partner_country IS NULL
        THEN pc.partner_id END)                                            AS lp_investors_no_country_on_file,

    -- US vs. Non-US as % of known-country LP count
    ROUND(
        COUNT(DISTINCT CASE WHEN pc.is_limited_partner
            AND UPPER(TRIM(pc.partner_country)) NOT IN (
                'US', 'USA', 'UNITED STATES', 'UNITED STATES OF AMERICA',
                'U.S.', 'U.S.A.', 'UNITED STATES OF AMERICA (USA)',
                'PR', 'PUERTO RICO', 'GU', 'GUAM', 'AS', 'AMERICAN SAMOA', 'MP', 'NORTHERN MARIANA ISLANDS',
                'VI', 'U.S. VIRGIN ISLANDS', 'US VIRGIN ISLANDS', 'UNITED STATES VIRGIN ISLANDS',
                'VIRGIN ISLANDS (U.S.)', 'VIRGIN ISLANDS (US)')
            AND pc.partner_country IS NOT NULL
            THEN pc.partner_id END)
        * 100.0
        / NULLIF(COUNT(DISTINCT CASE WHEN pc.is_limited_partner
            AND pc.partner_country IS NOT NULL
            THEN pc.partner_id END), 0),
    1)                                                                     AS pct_non_us_lp_investors,

    -- Point-in-time NAV by US vs. Non-US (Item 5.F.(3) input)
    ROUND(SUM(CASE
        WHEN pc.is_limited_partner
            AND UPPER(TRIM(pc.partner_country)) NOT IN (
                'US', 'USA', 'UNITED STATES', 'UNITED STATES OF AMERICA',
                'U.S.', 'U.S.A.', 'UNITED STATES OF AMERICA (USA)',
                'PR', 'PUERTO RICO', 'GU', 'GUAM', 'AS', 'AMERICAN SAMOA', 'MP', 'NORTHERN MARIANA ISLANDS',
                'VI', 'U.S. VIRGIN ISLANDS', 'US VIRGIN ISLANDS', 'UNITED STATES VIRGIN ISLANDS',
                'VIRGIN ISLANDS (U.S.)', 'VIRGIN ISLANDS (US)')
            AND pc.partner_country IS NOT NULL
        THEN pc.ending_total_nav ELSE 0 END), 2)                           AS non_us_lp_nav,
    ROUND(SUM(CASE
        WHEN pc.is_limited_partner
        THEN pc.ending_total_nav ELSE 0 END), 2)                           AS total_lp_nav,
    ROUND(SUM(CASE
        WHEN pc.is_limited_partner
            AND pc.partner_country IS NOT NULL
            AND UPPER(TRIM(pc.partner_country)) IN (
                'US', 'USA', 'UNITED STATES', 'UNITED STATES OF AMERICA',
                'U.S.', 'U.S.A.', 'UNITED STATES OF AMERICA (USA)',
                'PR', 'PUERTO RICO', 'GU', 'GUAM', 'AS', 'AMERICAN SAMOA', 'MP', 'NORTHERN MARIANA ISLANDS',
                'VI', 'U.S. VIRGIN ISLANDS', 'US VIRGIN ISLANDS', 'UNITED STATES VIRGIN ISLANDS',
                'VIRGIN ISLANDS (U.S.)', 'VIRGIN ISLANDS (US)')
        THEN pc.ending_total_nav ELSE 0 END), 2)                           AS us_lp_nav,
    ROUND(SUM(CASE
        WHEN pc.is_limited_partner
            AND pc.partner_country IS NULL
        THEN pc.ending_total_nav ELSE 0 END), 2)                           AS no_country_lp_nav,
    ROUND(
        SUM(CASE
            WHEN pc.is_limited_partner
                AND UPPER(TRIM(pc.partner_country)) NOT IN (
                    'US', 'USA', 'UNITED STATES', 'UNITED STATES OF AMERICA',
                    'U.S.', 'U.S.A.', 'UNITED STATES OF AMERICA (USA)',
                    'PR', 'PUERTO RICO', 'GU', 'GUAM', 'AS', 'AMERICAN SAMOA', 'MP', 'NORTHERN MARIANA ISLANDS',
                    'VI', 'U.S. VIRGIN ISLANDS', 'US VIRGIN ISLANDS', 'UNITED STATES VIRGIN ISLANDS',
                    'VIRGIN ISLANDS (U.S.)', 'VIRGIN ISLANDS (US)')
                AND pc.partner_country IS NOT NULL
            THEN pc.ending_total_nav ELSE 0 END)
        * 100.0
        / NULLIF(SUM(CASE
            WHEN pc.is_limited_partner
                AND pc.partner_country IS NOT NULL
            THEN pc.ending_total_nav ELSE 0 END), 0),
    1)                                                                     AS pct_non_us_lp_nav,

    -- Mutually-exclusive entity type buckets (each LP counted once)
    COUNT(DISTINCT CASE WHEN pc.is_limited_partner AND pc.entity_bucket = 'individual'       THEN pc.partner_id END) AS individual_investors,
    COUNT(DISTINCT CASE WHEN pc.is_limited_partner AND pc.entity_bucket = 'trust_foundation' THEN pc.partner_id END) AS trust_foundation_investors,
    COUNT(DISTINCT CASE WHEN pc.is_limited_partner AND pc.entity_bucket = 'corporate'        THEN pc.partner_id END) AS corporate_investors,
    COUNT(DISTINCT CASE WHEN pc.is_limited_partner AND pc.entity_bucket = 'pension_plan'     THEN pc.partner_id END) AS pension_plan_investors,
    COUNT(DISTINCT CASE WHEN pc.is_limited_partner AND pc.entity_bucket = 'other_fund'       THEN pc.partner_id END) AS fund_investors,
    COUNT(DISTINCT CASE WHEN pc.is_limited_partner AND pc.entity_bucket = 'uncategorized'    THEN pc.partner_id END) AS uncategorized_investors,

    -- Capital commitment totals (snapshot — committed amount does not vary point-in-time)
    ROUND(SUM(CASE WHEN pc.is_limited_partner
        THEN pc.total_capital_commitment_amount_current ELSE 0 END), 2)    AS total_lp_committed,
    ROUND(SUM(CASE WHEN pc.is_general_partner
        THEN pc.total_capital_commitment_amount_current ELSE 0 END), 2)    AS total_gp_committed,
    ROUND(SUM(pc.total_capital_commitment_amount_current), 2)              AS total_committed_all_partners,

    ROUND(
        SUM(CASE WHEN pc.is_general_partner
            THEN pc.total_capital_commitment_amount_current ELSE 0 END)
        * 100.0
        / NULLIF(SUM(pc.total_capital_commitment_amount_current), 0),
    1)                                                                     AS pct_gp_commitment,

    -- Q15.(a): LPs Carta types as a fund of funds, by NAV at reporting_date over the NAV of all partners (LP and GP)
    COUNT(DISTINCT CASE WHEN pc.is_limited_partner AND pc.is_fund_of_funds THEN pc.partner_id END) AS fund_of_funds_investors,
    ROUND(SUM(CASE WHEN pc.is_limited_partner AND pc.is_fund_of_funds
        THEN pc.ending_total_nav ELSE 0 END), 2)                           AS fund_of_funds_nav,
    ROUND(
        SUM(CASE WHEN pc.is_limited_partner AND pc.is_fund_of_funds
            THEN pc.ending_total_nav ELSE 0 END)
        * 100.0
        / NULLIF(SUM(pc.ending_total_nav), 0),
    1)                                                                     AS pct_fund_of_funds_nav

FROM funds f
LEFT JOIN partner_classified pc ON f.fund_uuid = pc.fund_uuid
GROUP BY f.fund_name, f.fund_uuid
ORDER BY f.fund_name, f.fund_uuid
```

---

### Query 3 — Firm-Level Aggregates (LP Record Count, US/Non-US)

Returns **one row** of firm-wide partner-record counts for Items 5.D and 5.F.(3). The artifact generators must read these values from `firm_aggregates` in the JSON data file rather than summing per-fund counts, which counts a partner committed to multiple funds once per fund.

This query returns counts only. Partner NAV is an amount, and funds report in different currencies, so NAV is never summed across funds here — Query 4 returns it per currency.

> **Point-in-time:** Same as Query 2 — membership is pulled from `PARTNER_MONTHLY_NAV_CALCULATIONS` at `reporting_date`.
>
> **Counts are partner records, not investors.** In real-firm test runs `partner_id` belonged to a single fund at six of seven firms, so the same investor in two funds is two partner records and the counts are an upper bound on distinct investors (by 4% to 45% in those runs). The guide and the Excel file label them as LP records.
>
> **Country deduplication:** A partner committed to multiple funds appears once per fund in PMN. For firm-level counts we collapse to one row per `partner_id` using `MAX(partner_country)` (firms generally have consistent country data per partner; if not, the value reviewed should be flagged).

```sql
WITH
constants AS (
    SELECT LAST_DAY('{reporting_date}'::DATE) AS reporting_date
),

funds AS (
    SELECT f.fund_uuid, f.firm_id
    FROM FUND_ADMIN.FUNDS f
    CROSS JOIN constants c
    WHERE f.entity_type_name IN ('Fund', 'SPV')
      AND f.is_onboarding = FALSE
      AND (f.vintage_date IS NULL OR f.vintage_date <= c.reporting_date)
),

-- Collapse to one row per LP at the firm level (partner_country: MAX gives a
-- deterministic single value).
--
-- LEFT JOIN to PARTNER_DATA (not INNER) so a partner present in PMN at reporting_date
-- without a PARTNER_DATA row isn't silently dropped from the universe. We exclude them
-- from LP totals via COALESCE(is_limited_partner, FALSE) — matches Query 2's structure
-- (LEFT JOIN + filter via CASE WHEN is_limited_partner). Conservative: only count rows
-- we positively know are LPs.
firm_lp_universe AS (
    SELECT
        pmn.partner_id,
        MAX(pd.partner_country)                              AS partner_country,
        BOOLOR_AGG(COALESCE(pd.is_limited_partner, FALSE))   AS is_limited_partner
    FROM FUND_ADMIN.PARTNER_MONTHLY_NAV_CALCULATIONS pmn
    INNER JOIN funds f
           ON pmn.fund_id = f.fund_uuid
    LEFT JOIN FUND_ADMIN.PARTNER_DATA pd
           ON pmn.fund_id    = pd.fund_uuid
          AND pmn.partner_id = pd.partner_id
    CROSS JOIN constants c
    WHERE pmn.month_end_date = c.reporting_date
      AND NOT (COALESCE(pd.is_limited_partner, FALSE) AND COALESCE(pd.total_capital_commitment_amount_current, 0) = 0 AND COALESCE(pmn.ending_total_nav, 0) = 0)
    GROUP BY pmn.partner_id
)

SELECT
    -- LP record counts: one per partner_id across the funds in scope
    COUNT(DISTINCT partner_id)                                                 AS total_lp_investors,
    COUNT(DISTINCT CASE
        WHEN UPPER(TRIM(partner_country)) IN (
            'US', 'USA', 'UNITED STATES', 'UNITED STATES OF AMERICA',
            'U.S.', 'U.S.A.', 'UNITED STATES OF AMERICA (USA)',
            'PR', 'PUERTO RICO', 'GU', 'GUAM', 'AS', 'AMERICAN SAMOA', 'MP', 'NORTHERN MARIANA ISLANDS',
            'VI', 'U.S. VIRGIN ISLANDS', 'US VIRGIN ISLANDS', 'UNITED STATES VIRGIN ISLANDS',
            'VIRGIN ISLANDS (U.S.)', 'VIRGIN ISLANDS (US)')
        THEN partner_id END)                                                   AS us_lp_investors,
    COUNT(DISTINCT CASE
        WHEN UPPER(TRIM(partner_country)) NOT IN (
            'US', 'USA', 'UNITED STATES', 'UNITED STATES OF AMERICA',
            'U.S.', 'U.S.A.', 'UNITED STATES OF AMERICA (USA)',
            'PR', 'PUERTO RICO', 'GU', 'GUAM', 'AS', 'AMERICAN SAMOA', 'MP', 'NORTHERN MARIANA ISLANDS',
            'VI', 'U.S. VIRGIN ISLANDS', 'US VIRGIN ISLANDS', 'UNITED STATES VIRGIN ISLANDS',
            'VIRGIN ISLANDS (U.S.)', 'VIRGIN ISLANDS (US)')
            AND partner_country IS NOT NULL
        THEN partner_id END)                                                   AS non_us_lp_investors,
    COUNT(DISTINCT CASE
        WHEN partner_country IS NULL THEN partner_id END)                      AS lp_investors_no_country_on_file,

    ROUND(
        COUNT(DISTINCT CASE
            WHEN UPPER(TRIM(partner_country)) NOT IN (
                'US', 'USA', 'UNITED STATES', 'UNITED STATES OF AMERICA',
                'U.S.', 'U.S.A.', 'UNITED STATES OF AMERICA (USA)',
                'PR', 'PUERTO RICO', 'GU', 'GUAM', 'AS', 'AMERICAN SAMOA', 'MP', 'NORTHERN MARIANA ISLANDS',
                'VI', 'U.S. VIRGIN ISLANDS', 'US VIRGIN ISLANDS', 'UNITED STATES VIRGIN ISLANDS',
                'VIRGIN ISLANDS (U.S.)', 'VIRGIN ISLANDS (US)')
                AND partner_country IS NOT NULL
            THEN partner_id END)
        * 100.0
        / NULLIF(COUNT(DISTINCT CASE
            WHEN partner_country IS NOT NULL THEN partner_id END), 0),
    1)                                                                         AS pct_non_us_lp_investors

FROM firm_lp_universe
WHERE is_limited_partner  -- orphan PMN rows (no PARTNER_DATA match) and confirmed non-LPs excluded
```

---

### Query 4 — LP NAV by Currency (Item 5.F.(3) investor look-through)

Returns **one row per fund reporting currency** with LP NAV, US, non-US and no-country LP NAV, and the non-US share of LP NAV, the Item 5.F.(3) investor look-through (Q16-style estimate). Run after Query 3. Funds can report in different currencies and Carta does not convert them, so partner NAV is summed **only within one currency**, never across currencies. The generators read the rows from `lp_nav_by_currency` in the JSON data file.

> **Shares Query 3's logic.** Point-in-time membership, the LEFT JOIN to `PARTNER_DATA`, the `MAX(partner_country)` collapse, the US country list and the `is_limited_partner` filter match Query 3. Query 4 adds the `reporting_currency` column on `funds` and groups by it, so a partner's NAV is summed across the funds that share one currency.
>
> **Country on file:** `us_lp_nav` and `non_us_lp_nav` count only LPs with a country on file, and `pct_non_us_lp_nav` is `non_us_lp_nav` over those two amounts together, so the US and non-US shares add to 100%. `no_country_lp_nav` is the NAV of LPs with no country on file; it is left out of that share, and `us_lp_nav` + `non_us_lp_nav` + `no_country_lp_nav` = `total_lp_nav`. When no LP in a currency has a country on file, `pct_non_us_lp_nav` is NULL and the artifacts show `—`.
>
> **NULL currency:** a fund with no `reporting_currency` set forms its own row with `reporting_currency` NULL. Keep that row in the JSON as-is.

```sql
WITH
constants AS (
    SELECT LAST_DAY('{reporting_date}'::DATE) AS reporting_date
),

funds AS (
    SELECT f.fund_uuid, f.firm_id, f.reporting_currency
    FROM FUND_ADMIN.FUNDS f
    CROSS JOIN constants c
    WHERE f.entity_type_name IN ('Fund', 'SPV')
      AND f.is_onboarding = FALSE
      AND (f.vintage_date IS NULL OR f.vintage_date <= c.reporting_date)
),

-- One row per (currency, LP). partner_total_nav sums only funds that share the currency.
currency_lp_universe AS (
    SELECT
        f.reporting_currency,
        pmn.partner_id,
        MAX(pd.partner_country)                              AS partner_country,
        -- Classified once per partner; both aggregates below read this flag.
        COALESCE(UPPER(TRIM(MAX(pd.partner_country))) NOT IN (
            'US', 'USA', 'UNITED STATES', 'UNITED STATES OF AMERICA',
            'U.S.', 'U.S.A.', 'UNITED STATES OF AMERICA (USA)',
            'PR', 'PUERTO RICO', 'GU', 'GUAM', 'AS', 'AMERICAN SAMOA', 'MP', 'NORTHERN MARIANA ISLANDS',
            'VI', 'U.S. VIRGIN ISLANDS', 'US VIRGIN ISLANDS', 'UNITED STATES VIRGIN ISLANDS',
            'VIRGIN ISLANDS (U.S.)', 'VIRGIN ISLANDS (US)'), FALSE)
                                                             AS is_non_us,
        SUM(pmn.ending_total_nav)                            AS partner_total_nav,
        BOOLOR_AGG(COALESCE(pd.is_limited_partner, FALSE))   AS is_limited_partner
    FROM FUND_ADMIN.PARTNER_MONTHLY_NAV_CALCULATIONS pmn
    INNER JOIN funds f
           ON pmn.fund_id = f.fund_uuid
    LEFT JOIN FUND_ADMIN.PARTNER_DATA pd
           ON pmn.fund_id    = pd.fund_uuid
          AND pmn.partner_id = pd.partner_id
    CROSS JOIN constants c
    WHERE pmn.month_end_date = c.reporting_date
      AND NOT (COALESCE(pd.is_limited_partner, FALSE) AND COALESCE(pd.total_capital_commitment_amount_current, 0) = 0 AND COALESCE(pmn.ending_total_nav, 0) = 0)
    GROUP BY f.reporting_currency, pmn.partner_id
)

SELECT
    reporting_currency,

    ROUND(SUM(partner_total_nav), 2)                                           AS total_lp_nav,
    ROUND(SUM(CASE WHEN is_non_us THEN partner_total_nav ELSE 0 END), 2)       AS non_us_lp_nav,
    ROUND(SUM(CASE WHEN partner_country IS NOT NULL AND NOT is_non_us
        THEN partner_total_nav ELSE 0 END), 2)                                 AS us_lp_nav,
    ROUND(SUM(CASE WHEN partner_country IS NULL
        THEN partner_total_nav ELSE 0 END), 2)                                 AS no_country_lp_nav,

    ROUND(
        SUM(CASE WHEN is_non_us THEN partner_total_nav ELSE 0 END)
        * 100.0
        / NULLIF(SUM(CASE
            WHEN partner_country IS NOT NULL THEN partner_total_nav ELSE 0 END), 0),
    1)                                                                         AS pct_non_us_lp_nav

FROM currency_lp_universe
WHERE is_limited_partner  -- orphan PMN rows (no PARTNER_DATA match) and confirmed non-LPs excluded
GROUP BY reporting_currency
ORDER BY reporting_currency
```

---

### Query 5 — Funds Not Placed (Formed After the Reporting Date, or Onboarding Status Empty)

Returns **one row per Fund/SPV entity** that Queries 1–4 do not place in the filing, with its `fund_uuid`, name, `entity_type_name`, `legal_structure`, `vintage_date` and a `reason`. The id, entity type and legal structure are what let the user tell two similarly named funds apart. Both adviser types use it (SKILL.md Step 3). It uses the same `Fund`/`SPV` filter as their `funds` CTE and has two kinds of row:

- `formed_after_reporting_date`: `is_onboarding` is `FALSE` and `vintage_date` is after the reporting date, the date test reversed from Queries 1–4.
- `onboarding_status_unknown`: `is_onboarding` is empty (`NULL`), whatever the `vintage_date`. Queries 1–4 test `is_onboarding = FALSE`, which a `NULL` never meets, so they skip these entities. They are often wholly-owned subsidiary vehicles that roll up into a parent fund, so they may not belong on the filing; the user decides.

A fund with `is_onboarding = FALSE` and no `vintage_date` is never returned: Queries 1–4 keep it. An entity flagged as onboarding (`is_onboarding = TRUE`) is never listed. No rows is the normal case. These rows are not part of the data file; the skill names them to the user in chat.

The `OR` and `CASE` below stand in for a `UNION`: the data warehouse rejects set operations in CTEs (see Query 1).

```sql
WITH
constants AS (
    SELECT LAST_DAY('{reporting_date}'::DATE) AS reporting_date
)

SELECT
    f.fund_uuid,
    f.fund_name,
    f.entity_type_name,
    f.legal_structure,
    f.vintage_date,
    CASE
        WHEN f.is_onboarding IS NULL THEN 'onboarding_status_unknown'
        ELSE 'formed_after_reporting_date'
    END AS reason
FROM FUND_ADMIN.FUNDS f
CROSS JOIN constants c
WHERE f.entity_type_name IN ('Fund', 'SPV')
  AND (
        f.is_onboarding IS NULL
        OR (f.is_onboarding = FALSE AND f.vintage_date > c.reporting_date)
      )
ORDER BY reason, f.vintage_date, f.fund_name
```

---

### Query 6 — LP Detail (Who Is Behind the US, Non-US and No-Country Figures)

Returns **one row per LP per fund reporting currency**: the investor's name, the country on file, its Item 5.F.(3) group in that currency (`residency`, which matches Query 4) and across the whole firm (`firm_residency`, which matches Query 3), its LP NAV in that currency, and `is_counted` (false when every record behind the row is left out). `partner_country` is the country of the counted records, so `residency` matches Query 4 even when a left-out record names another country. The filing guide lists these rows under the Item 5.F.(3) count and NAV tables so the filer can see which investors make up each figure. Run after Query 4. The generators read the rows from `lp_detail` in the JSON data file.

> **Shares Query 3's and Query 4's logic.** Same fund set, point-in-time membership, `MAX(partner_country)` collapse, US country list and `is_limited_partner` filter. `residency` settles the country within one currency, so for each currency the rows add up to Query 4's `us_lp_nav`, `non_us_lp_nav` and `no_country_lp_nav`. `firm_residency` settles it once across every fund in scope, like Query 3, so counting each investor once by `firm_residency` gives Query 3's `us_lp_investors`, `non_us_lp_investors` and `lp_investors_no_country_on_file`. An investor whose country on file differs between funds in different currencies can have a different `residency` in each currency but has one `firm_residency`.
>
> **NAV is per currency.** An LP in funds that report in different currencies has one row per currency; the guide never adds those amounts together.

```sql
WITH
constants AS (
    SELECT LAST_DAY('{reporting_date}'::DATE) AS reporting_date
),

funds AS (
    SELECT f.fund_uuid, f.firm_id, f.reporting_currency
    FROM FUND_ADMIN.FUNDS f
    CROSS JOIN constants c
    WHERE f.entity_type_name IN ('Fund', 'SPV')
      AND f.is_onboarding = FALSE
      AND (f.vintage_date IS NULL OR f.vintage_date <= c.reporting_date)
),

currency_lp_universe AS (
    SELECT
        f.reporting_currency,
        pmn.partner_id,
        MAX(pd.partner_name)                                 AS partner_name,
        -- The country of the counted records, as Query 4 settles it; an investor with none counted shows its left-out records' country.
        CASE WHEN BOOLOR_AGG(NOT (COALESCE(pd.is_limited_partner, FALSE) AND COALESCE(pd.total_capital_commitment_amount_current, 0) = 0 AND COALESCE(pmn.ending_total_nav, 0) = 0)) THEN MAX(CASE WHEN NOT (COALESCE(pd.is_limited_partner, FALSE) AND COALESCE(pd.total_capital_commitment_amount_current, 0) = 0 AND COALESCE(pmn.ending_total_nav, 0) = 0) THEN pd.partner_country END) ELSE MAX(pd.partner_country) END AS partner_country,
        COALESCE(UPPER(TRIM(CASE WHEN BOOLOR_AGG(NOT (COALESCE(pd.is_limited_partner, FALSE) AND COALESCE(pd.total_capital_commitment_amount_current, 0) = 0 AND COALESCE(pmn.ending_total_nav, 0) = 0)) THEN MAX(CASE WHEN NOT (COALESCE(pd.is_limited_partner, FALSE) AND COALESCE(pd.total_capital_commitment_amount_current, 0) = 0 AND COALESCE(pmn.ending_total_nav, 0) = 0) THEN pd.partner_country END) ELSE MAX(pd.partner_country) END)) NOT IN (
            'US', 'USA', 'UNITED STATES', 'UNITED STATES OF AMERICA',
            'U.S.', 'U.S.A.', 'UNITED STATES OF AMERICA (USA)',
            'PR', 'PUERTO RICO', 'GU', 'GUAM', 'AS', 'AMERICAN SAMOA', 'MP', 'NORTHERN MARIANA ISLANDS',
            'VI', 'U.S. VIRGIN ISLANDS', 'US VIRGIN ISLANDS', 'UNITED STATES VIRGIN ISLANDS',
            'VIRGIN ISLANDS (U.S.)', 'VIRGIN ISLANDS (US)'), FALSE)
                                                             AS is_non_us,
        -- The country across every fund in scope, as Query 3 settles it. The window runs
        -- before the outer WHERE, so it covers the same rows as Query 3's MAX.
        MAX(MAX(CASE WHEN NOT (COALESCE(pd.is_limited_partner, FALSE) AND COALESCE(pd.total_capital_commitment_amount_current, 0) = 0 AND COALESCE(pmn.ending_total_nav, 0) = 0) THEN pd.partner_country END)) OVER (PARTITION BY pmn.partner_id)
                                                             AS firm_partner_country,
        COALESCE(UPPER(TRIM(MAX(MAX(CASE WHEN NOT (COALESCE(pd.is_limited_partner, FALSE) AND COALESCE(pd.total_capital_commitment_amount_current, 0) = 0 AND COALESCE(pmn.ending_total_nav, 0) = 0) THEN pd.partner_country END)) OVER (PARTITION BY pmn.partner_id))) NOT IN (
            'US', 'USA', 'UNITED STATES', 'UNITED STATES OF AMERICA',
            'U.S.', 'U.S.A.', 'UNITED STATES OF AMERICA (USA)',
            'PR', 'PUERTO RICO', 'GU', 'GUAM', 'AS', 'AMERICAN SAMOA', 'MP', 'NORTHERN MARIANA ISLANDS',
            'VI', 'U.S. VIRGIN ISLANDS', 'US VIRGIN ISLANDS', 'UNITED STATES VIRGIN ISLANDS',
            'VIRGIN ISLANDS (U.S.)', 'VIRGIN ISLANDS (US)'), FALSE)
                                                             AS firm_is_non_us,
        SUM(pmn.ending_total_nav)                            AS partner_total_nav,
        BOOLOR_AGG(COALESCE(pd.is_limited_partner, FALSE))   AS is_limited_partner,
        BOOLOR_AGG(NOT (COALESCE(pd.is_limited_partner, FALSE) AND COALESCE(pd.total_capital_commitment_amount_current, 0) = 0 AND COALESCE(pmn.ending_total_nav, 0) = 0))   AS is_counted
    FROM FUND_ADMIN.PARTNER_MONTHLY_NAV_CALCULATIONS pmn
    INNER JOIN funds f
           ON pmn.fund_id = f.fund_uuid
    LEFT JOIN FUND_ADMIN.PARTNER_DATA pd
           ON pmn.fund_id    = pd.fund_uuid
          AND pmn.partner_id = pd.partner_id
    CROSS JOIN constants c
    WHERE pmn.month_end_date = c.reporting_date
    GROUP BY f.reporting_currency, pmn.partner_id
)

SELECT
    reporting_currency,
    partner_id,
    partner_name,
    partner_country,
    CASE
        WHEN partner_country IS NULL THEN 'no_country'
        WHEN is_non_us               THEN 'non_us'
        ELSE 'us'
    END                                                      AS residency,
    firm_partner_country,
    CASE
        WHEN firm_partner_country IS NULL THEN 'no_country'
        WHEN firm_is_non_us               THEN 'non_us'
        ELSE 'us'
    END                                                      AS firm_residency,
    ROUND(partner_total_nav, 2)                              AS lp_nav,
    is_counted
FROM currency_lp_universe
WHERE is_limited_partner
ORDER BY reporting_currency, residency, lp_nav DESC, partner_name, partner_id
```

---

### Query 7 — Positions in Pooled Vehicles (Funds the Firm Holds Through Its Own Funds)

Returns **one row per active position that may be an investment in another fund of the firm**, for the funds in the filing. Registered advisers and exempt reporting advisers (ERAs) both run it; an ERA runs it after Query 2 and skips Query 8. `build_form_adv_data.py` reads it (with Query 8 for a registered adviser) to find the assets Items 5.F, 5.D, Schedule D §7.B.(1) and, for an ERA, Section 2.B would count twice. It is saved as `q7.json` like any other result. The reply header may say `sorted: false`: the tool does not apply the `ORDER BY` below, and the build reads no row order, so ignore it. A firm with no pooled positions gets `Query returned no results.`, which is a valid empty result.

A position comes back when any of these holds, so a position the warehouse did not flag as a fund investment is still checked by name:

- `is_investment_in_fund` is set, or `invested_fund_uuid` is the warehouse's own link from the position to another Fund or SPV in the same firm. The link is set only when that fund is one of the funds in this filing (the `CASE` below); a position in a fund this run does not place comes back with it empty. **A hard link, not a guess.**
- `issuer_name`, with case, spaces and punctuation taken out, contains or is contained in another fund's name the same way (both at least 6 characters). This is a wide net on purpose: the build keeps a position only when the two names are equal once case, punctuation, legal suffixes (`LP`, `L.P.`, `LLC`) are ignored; a name that matches no fund is also tried with a trailing class, series or unit label dropped (see `_CLASS_SUFFIX` in `own_funds.py`). A name that adds `Blocker`, `Feeder`, `Parallel`, `co-invest` or `offshore` is a different vehicle and never matches by substring. A name match never points at the fund the position sits in, and when two of the firm's funds normalise to the same name the position is listed for the user as a finding, never guessed. A match is applied as a **hint**, marked unconfirmed until the user answers (a registered adviser only; an ERA uses the warehouse link alone).

A pooled position whose issuer is a fund outside the firm (a third-party fund) matches neither and is never removed: that is a fund-of-funds holding, not a double count.

Same point-in-time rule as Query 1's `portfolio_pit`: the latest history row per position on or before the reporting date, active when `remaining_value` is not zero. The amount is in the investing fund's reporting currency.

```sql
WITH
constants AS (
    SELECT LAST_DAY('{reporting_date}'::DATE) AS reporting_date
),

funds AS (
    SELECT f.fund_uuid, f.fund_name, f.firm_id, c.reporting_date
    FROM FUND_ADMIN.FUNDS f
    CROSS JOIN constants c
    WHERE f.entity_type_name IN ('Fund', 'SPV')
      AND f.is_onboarding = FALSE
      AND (f.vintage_date IS NULL OR f.vintage_date <= c.reporting_date)
),

-- A name with case, spaces and punctuation taken out, for the wide first pass below.
fund_keys AS (
    SELECT fund_uuid,
           REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(
               LOWER(fund_name), ' ', ''), ',', ''), '.', ''), '-', ''), '&', ''), '(', ''), ')', ''), '/', ''), '_', '') AS name_key
    FROM funds
    WHERE fund_name IS NOT NULL
),

positions AS (
    SELECT
        aih.fund_uuid,
        aih.general_ledger_issuer_id,
        aih.general_ledger_asset_id,
        aih.issuer_name,
        aih.invested_fund_uuid,
        aih.is_investment_in_fund,
        aih.remaining_value,
        REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(
            LOWER(aih.issuer_name), ' ', ''), ',', ''), '.', ''), '-', ''), '&', ''), '(', ''), ')', ''), '/', ''), '_', '') AS issuer_key
    FROM FUND_ADMIN.AGGREGATE_INVESTMENTS_HISTORY aih
    INNER JOIN funds f ON aih.fund_uuid = f.fund_uuid
    WHERE aih.effective_date <= f.reporting_date
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY aih.fund_uuid, aih.general_ledger_issuer_id, aih.general_ledger_asset_id
        ORDER BY aih.effective_date DESC, aih._pk DESC
    ) = 1
),

-- Whether the issuer's name looks like another fund of the firm (never the fund the position sits in).
named AS (
    SELECT
        p.*,
        COUNT(k.fund_uuid) OVER (PARTITION BY p.fund_uuid, p.general_ledger_issuer_id) > 0 AS looks_like_own_fund,
        ROW_NUMBER() OVER (PARTITION BY p.fund_uuid, p.general_ledger_issuer_id, p.general_ledger_asset_id ORDER BY k.fund_uuid) AS pick
    FROM positions p
    LEFT JOIN fund_keys k
           ON k.fund_uuid <> p.fund_uuid
          AND LENGTH(p.issuer_key) >= 6
          AND LENGTH(k.name_key) >= 6
          AND (CONTAINS(p.issuer_key, k.name_key) OR CONTAINS(k.name_key, p.issuer_key))
)

SELECT
    p.fund_uuid,
    p.issuer_name,
    -- Empty unless the invested fund is one of the funds in this filing.
    CASE WHEN g.fund_uuid IS NOT NULL THEN p.invested_fund_uuid END  AS invested_fund_uuid,
    ROUND(p.remaining_value, 2)                                      AS position_value
FROM named p
LEFT JOIN funds g ON g.fund_uuid = p.invested_fund_uuid
WHERE p.pick = 1
  AND p.remaining_value <> 0
  AND (p.is_investment_in_fund OR p.invested_fund_uuid IS NOT NULL OR p.looks_like_own_fund)
ORDER BY p.fund_uuid, p.issuer_name, p.general_ledger_issuer_id, p.general_ledger_asset_id
```

---

### Query 8 — LP Records per Fund (Which Ones Are the Firm's Own Funds)

Returns **one row per LP record per fund** at the reporting date, with the name, country group, entity bucket, NAV and commitment. Registered advisers run it after Query 7; an ERA skips it (its LP records stay in Q13 and Q16). `build_form_adv_data.py` matches each `partner_name` with the firm's own fund names (equal once case, punctuation, and legal suffixes are ignored, and never the fund the record sits in; a name that matches no fund is also tried with a trailing class, series or unit label dropped, see `_CLASS_SUFFIX` in `own_funds.py`) and takes a match out of that fund's owner counts and the firm's LP counts, record by record, listing what it removed; the record's NAV counts in Q16 as `own_funds.Q16_RULE` says. A match with a position link from Query 7 is applied as data; a name match alone is applied as a hint and marked unconfirmed. When Query 7 links a position to the fund but no record carries the holding fund's name, the one record whose NAV equals the position within 1% is taken as a hint (records are never added together); when none or more than one fits, the guide says "linked position, investor record not identified". A holding (a fund's Query 7 rows added up: per fund the issuer name ties to when it ties to one, otherwise per issuer name) with no warehouse link is matched to the one record in another fund of the firm whose NAV is within 1 of it in the funds' shared reporting currency (holding at least 1,000, partner not an individual, no other holding fits that record) as a hint; a name tie limits the search to that fund, and several fits are a finding, never a pick (`own_funds.match_unlinked_by_amount`, limits `UNLINKED_AMOUNT_TOLERANCE` and `UNLINKED_MIN_AMOUNT`). Q14 keeps the commitments of the records it removes, because they are the adviser's related persons.

> **Shares Query 2's logic.** Same fund set, point-in-time membership from `PARTNER_MONTHLY_NAV_CALCULATIONS`, the same entity buckets and US country list. It has no `fund_name`: join it to Query 1 by `fund_uuid`.

```sql
WITH
constants AS (
    SELECT LAST_DAY('{reporting_date}'::DATE) AS reporting_date
),

funds AS (
    SELECT f.fund_uuid
    FROM FUND_ADMIN.FUNDS f
    CROSS JOIN constants c
    WHERE f.entity_type_name IN ('Fund', 'SPV')
      AND f.is_onboarding = FALSE
      AND (f.vintage_date IS NULL OR f.vintage_date <= c.reporting_date)
),

lp_records AS (
    SELECT
        pmn.fund_id                                          AS fund_uuid,
        pmn.partner_id,
        MAX(pd.partner_name)                                 AS partner_name,
        MAX(pd.partner_country)                              AS partner_country,
        MAX(CASE
            WHEN LOWER(TRIM(pd.partner_entity_type)) IN (
                'employee_benefit_plan_trustee_directed', 'employee_benefit_plan_self_directed',
                'au_superannuation_fund', 'au_govt_super_fund')                    THEN 'pension_plan'
            WHEN LOWER(TRIM(pd.partner_entity_type)) IN (
                'individual', 'joint_spouses', 'joint_other', 'estate', 'individual_retirement_account',
                'personal_trust_taxable_to_grantor', 'personal_trust_other', 'personal_trust_non_grantor_trust',
                'au_family_trust', 'au_bare_trust', 'au_testamentary_trust')       THEN 'individual'
            WHEN LOWER(TRIM(pd.partner_entity_type)) IN (
                'private_tax_exempt_foundation', 'tax_exempt_endowment', 'charitable_trust',
                'other_tax_exempt_organization')                                   THEN 'trust_foundation'
            WHEN LOWER(TRIM(pd.partner_entity_type)) IN (
                'fund_of_funds', 'au_unit_trust', 'au_wholesale_scheme', 'au_registered_scheme')
                                                                                   THEN 'other_fund'
            WHEN LOWER(TRIM(pd.partner_entity_type)) IN (
                'corporation_c', 'corporation_s', 'llc_single_member', 'llc_single_member_natural_person',
                'llc_single_member_entity_member', 'llc_taxed_as_partnership', 'llc_taxed_as_s_corporation',
                'llc_taxed_as_c_corporation', 'business_entity_other', 'partnership',
                'family_partnership_partnership_or_llc', 'au_proprietary_company',
                'au_public_company')                                               THEN 'corporate'
            ELSE 'uncategorized'
        END)                                                 AS entity_bucket,
        SUM(pmn.ending_total_nav)                            AS lp_nav,
        SUM(pd.total_capital_commitment_amount_current)      AS lp_committed,
        BOOLOR_AGG(COALESCE(pd.is_limited_partner, FALSE))   AS is_limited_partner,
        BOOLOR_AGG(NOT (COALESCE(pd.is_limited_partner, FALSE) AND COALESCE(pd.total_capital_commitment_amount_current, 0) = 0 AND COALESCE(pmn.ending_total_nav, 0) = 0))   AS is_counted
    FROM FUND_ADMIN.PARTNER_MONTHLY_NAV_CALCULATIONS pmn
    INNER JOIN funds f ON pmn.fund_id = f.fund_uuid
    LEFT JOIN FUND_ADMIN.PARTNER_DATA pd
           ON pmn.fund_id    = pd.fund_uuid
          AND pmn.partner_id = pd.partner_id
    CROSS JOIN constants c
    WHERE pmn.month_end_date = c.reporting_date
    GROUP BY pmn.fund_id, pmn.partner_id
)

SELECT
    fund_uuid,
    partner_id,
    partner_name,
    partner_country,
    CASE
        WHEN partner_country IS NULL THEN 'no_country'
        WHEN UPPER(TRIM(partner_country)) IN (
            'US', 'USA', 'UNITED STATES', 'UNITED STATES OF AMERICA',
            'U.S.', 'U.S.A.', 'UNITED STATES OF AMERICA (USA)',
            'PR', 'PUERTO RICO', 'GU', 'GUAM', 'AS', 'AMERICAN SAMOA', 'MP', 'NORTHERN MARIANA ISLANDS',
            'VI', 'U.S. VIRGIN ISLANDS', 'US VIRGIN ISLANDS', 'UNITED STATES VIRGIN ISLANDS',
            'VIRGIN ISLANDS (U.S.)', 'VIRGIN ISLANDS (US)') THEN 'us'
        ELSE 'non_us'
    END                                                      AS residency,
    entity_bucket,
    ROUND(lp_nav, 2)                                         AS lp_nav,
    ROUND(lp_committed, 2)                                   AS lp_committed,
    is_counted
FROM lp_records
WHERE is_limited_partner
ORDER BY fund_uuid, partner_name, partner_id
```

---

### Query 9 — Fund Incorporation Country (optional)

Returns **one row per fund in Query 1's fund set** with `fund_incorporation_country`: the country of the incorporation address on the fund's Tax page, which is where the fund is legally organized. Blank when the fund has no such address.

```sql
SELECT
    f.fund_uuid,
    TRIM(f.fund_incorporation_country) AS fund_incorporation_country
FROM FUND_ADMIN.FUNDS f
WHERE f.entity_type_name IN ('Fund', 'SPV')
  AND f.is_onboarding = FALSE
  AND (f.vintage_date IS NULL OR f.vintage_date <= LAST_DAY('{reporting_date}'::DATE))
ORDER BY f.fund_uuid
```

### Query 10 — Fund Domicile Country (optional)

Returns **one row per fund in Query 1's fund set** with `fund_domicile_country`: the domicile country from the fund's terms. It **defaults to the US**, so a blank or US value is not evidence and the build uses it only when it names a place outside the US.

```sql
SELECT
    f.fund_uuid,
    TRIM(f.fund_domicile_country) AS fund_domicile_country
FROM FUND_ADMIN.FUNDS f
WHERE f.entity_type_name IN ('Fund', 'SPV')
  AND f.is_onboarding = FALSE
  AND (f.vintage_date IS NULL OR f.vintage_date <= LAST_DAY('{reporting_date}'::DATE))
ORDER BY f.fund_uuid
```

Both are hand-entered text: ISO two- or three-letter codes (`US`, `KY`, `LUX`) and full names (`United States`, `Cayman Islands`) are mixed, and `fund_domicile.normalize_country` reads them all; a US territory is the US, and text it does not know is shown to the user, never read as the US.

The two columns are separate queries because either can be missing from the warehouse, and a missing column fails the whole query. **Each is its own query in the batch (SKILL.md Step 3), never part of Query 1.** `split-batch` saves Query 9 as `q9.json` and Query 10 as `q10.json`, each only when it succeeds. A failure of one does not stop the other. If one fails for any reason, above all an error saying the column does not exist or is an invalid identifier, make no second attempt with another form of it and carry on. Use whichever column succeeded. If neither query was saved, only `intake --details` reports the missing country data. Continue with SEC filings and location hints without asking the user.
