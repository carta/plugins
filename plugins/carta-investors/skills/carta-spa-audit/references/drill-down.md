## Drill-down: SPA documents by company

Triggered when the user selects "Drill into a company" or asks to see documents for a named company.

### Step A

If the user hasn't named a company, ask: "Which company would you like to review?"

### Step B

Run this query, replacing every `<company_name>` placeholder with their input. It finds SPAs whose printed issuer name contains the input, SPAs that Document AI resolved to the issuer of a holding whose name contains it, and SPAs matching an explicit alias row (`is_alias = 1`, via Jaro-Winkler ≥ 90 or Query A's sole-extender whole-word containment gate over all of the firm's holding names and aliases) on a holding whose name contains the input when the SPA has no held resolved issuer or its resolved issuer has no `IS_ACTIVE_INVESTMENT = TRUE` row and at least one `FALSE` row (NULL rows are ignored):

```
read_tool({"name": "dwh__execute__query", "arguments": {
  "sql": "WITH gen_rec AS (SELECT EXTRACTION_ID, RECORD_TYPE, ATTRIBUTES, RAW_JSON, CREATED_AT FROM FUND_ADMIN.DOCUMENT_AI_RECORD WHERE FIRM_ID = '<firm_id>' AND DOCUMENT_TYPE = 'stock_purchase_agreement'), spa_resolutions AS (SELECT EXTRACTION_ID, IFF(DECISION_OUTCOME = 'rejected', NULL, COALESCE(IFF(IS_DECIDED_BY_PERSON, DECIDED_ISSUER_ID, NULL), IFF(BAND = 'auto', ISSUER_ID, NULL))) AS SPA_ISSUER_ID FROM FUND_ADMIN.DOCUMENT_AI_RESOLUTIONS WHERE FIRM_ID = '<firm_id>' AND FIELD = 'company.name' QUALIFY ROW_NUMBER() OVER (PARTITION BY EXTRACTION_ID ORDER BY RESOLVED_AT DESC, RESOLUTION_ID) = 1), held_issuers AS (SELECT GENERAL_LEDGER_ISSUER_ID, IFF(MAX(CASE WHEN IS_ACTIVE_INVESTMENT = TRUE THEN 1 WHEN IS_ACTIVE_INVESTMENT = FALSE THEN 0 END) = 0, 1, 0) AS spa_issuer_exited FROM FUND_ADMIN.AGGREGATE_INVESTMENTS WHERE FIRM_ID = '<firm_id>' AND GENERAL_LEDGER_ISSUER_ID IS NOT NULL GROUP BY GENERAL_LEDGER_ISSUER_ID), spa_docs AS (SELECT d.EXTRACTION_ID, d.ISSUER_NAME, d.SPA_ISSUER_ID, hi.GENERAL_LEDGER_ISSUER_ID AS HELD_SPA_ISSUER_ID, COALESCE(hi.spa_issuer_exited, 0) AS SPA_ISSUER_EXITED, TRIM(REGEXP_REPLACE(TRIM(REGEXP_REPLACE(TRIM(REGEXP_REPLACE(TRIM(REGEXP_REPLACE(UPPER(d.ISSUER_NAME), ' *[(][^)]*[)].*$', '')), ' +(D[.]?/?B[.]?/?A[.]?|F[.]?/?K[.]?/?A[.]?|N[.]?/?K[.]?/?A[.]?|A[.]?K[.]?A[.]?|FORMERLY( +KNOWN +AS)?) +.*$', '')), '([ ,]+(INCORPORATED|INC|LLC|LTD|LIMITED|CORPORATION|CORP|L[.]P[.]|LLP|LP|PBC|PLC|CO[.]?|HOLDINGS? +COMPANY|HOLDINGS?|TECHNOLOGIES|TECHNOLOGY|TECH)[.]?)+ *$', '')), '[,.]', '')) AS name_norm, d.EXECUTED_BY_ISSUER, d.SIGNATURE_UNSEEN, d.CLOSING_DATE, d.CURRENCY_CODE, d.UPLOAD_DATE FROM (SELECT c.EXTRACTION_ID, r.SPA_ISSUER_ID, CASE WHEN TYPEOF(c.RAW_JSON:company:name) = 'OBJECT' AND c.RAW_JSON:company:name:value::STRING IS NOT NULL THEN c.RAW_JSON:company:name:value::STRING WHEN TYPEOF(c.RAW_JSON:company:name) = 'VARCHAR' THEN c.RAW_JSON:company:name::STRING ELSE c.ATTRIBUTES:name::STRING END AS ISSUER_NAME, CASE WHEN TYPEOF(c.RAW_JSON:company:executed_by_issuer) = 'OBJECT' AND TRY_TO_BOOLEAN(c.RAW_JSON:company:executed_by_issuer:value::VARCHAR) IS NOT NULL THEN TRY_TO_BOOLEAN(c.RAW_JSON:company:executed_by_issuer:value::VARCHAR) WHEN TYPEOF(c.RAW_JSON:company:executed_by_issuer) = 'BOOLEAN' THEN TRY_TO_BOOLEAN(c.RAW_JSON:company:executed_by_issuer::VARCHAR) ELSE c.ATTRIBUTES:executed_by_issuer::BOOLEAN END AS EXECUTED_BY_ISSUER, CASE WHEN TYPEOF(c.RAW_JSON:company:executed_by_issuer) = 'NULL_VALUE' THEN 1 WHEN TYPEOF(c.RAW_JSON:company:executed_by_issuer) = 'OBJECT' AND TRY_TO_BOOLEAN(c.RAW_JSON:company:executed_by_issuer:value::VARCHAR) IS NULL THEN 1 WHEN TYPEOF(c.RAW_JSON:execution_signals:signature_pages_present) = 'OBJECT' AND TRY_TO_BOOLEAN(c.RAW_JSON:execution_signals:signature_pages_present:value::VARCHAR) = FALSE THEN 1 ELSE 0 END AS SIGNATURE_UNSEEN, TRY_TO_DATE(e.ATTRIBUTES:closing_dates[0]::STRING) AS CLOSING_DATE, IFF(REGEXP_LIKE(e.ATTRIBUTES:currency_code::STRING, '^[A-Z]{3}$'), e.ATTRIBUTES:currency_code::STRING, NULL) AS CURRENCY_CODE, c.CREATED_AT::DATE AS UPLOAD_DATE FROM gen_rec c LEFT JOIN gen_rec e ON e.EXTRACTION_ID = c.EXTRACTION_ID AND e.RECORD_TYPE = 'stock_purchase' LEFT JOIN spa_resolutions r ON r.EXTRACTION_ID = c.EXTRACTION_ID WHERE c.RECORD_TYPE = 'company') d LEFT JOIN held_issuers hi ON hi.GENERAL_LEDGER_ISSUER_ID = d.SPA_ISSUER_ID WHERE d.ISSUER_NAME IS NOT NULL), norm_inv_base AS (SELECT ISSUER_NAME, TRIM(REGEXP_REPLACE(TRIM(REGEXP_REPLACE(TRIM(REGEXP_REPLACE(TRIM(REGEXP_REPLACE(UPPER(ISSUER_NAME), ' *[(][^)]*[)].*$', '')), ' +(D[.]?/?B[.]?/?A[.]?|F[.]?/?K[.]?/?A[.]?|N[.]?/?K[.]?/?A[.]?|A[.]?K[.]?A[.]?|FORMERLY( +KNOWN +AS)?) +.*$', '')), '([ ,]+(INCORPORATED|INC|LLC|LTD|LIMITED|CORPORATION|CORP|L[.]P[.]|LLP|LP|PBC|PLC|CO[.]?|HOLDINGS? +COMPANY|HOLDINGS?|TECHNOLOGIES|TECHNOLOGY|TECH)[.]?)+ *$', '')), '[,.]', '')) AS name_norm, COALESCE(REGEXP_SUBSTR(ISSUER_NAME, '^.*[ ,]WHICH +ACQUIRED +([^()]+)', 1, 1, 'ie', 1), REGEXP_SUBSTR(ISSUER_NAME, '[(]([^)]*[ ,;])? *(D[.]?/?B[.]?/?A[.]?|F[.]?/?K[.]?/?A[.]?|N[.]?/?K[.]?/?A[.]?|A[.]?K[.]?A[.]?|FORMERLY( +KNOWN +AS)?)[ :]+([^)]+)[)]', 1, 1, 'ie', 4), IFF(REGEXP_LIKE(UPPER(TRIM(REGEXP_SUBSTR(ISSUER_NAME, '[(]([^)]+)[)]', 1, 1, 'e', 1))), '(.{0,2}|[0-9].*|SERIES.*|.*COMPANY|HELD .*|INVESTMENT .*|HOLDINGS?|GROUP|CAYMAN|BVI|PTY|DELAWARE|OFFSHORE|ONSHORE|FEEDER|ACQUIRED +BY .*)'), NULL, REGEXP_REPLACE(REGEXP_SUBSTR(ISSUER_NAME, '[(]([^)]+)[)]', 1, 1, 'e', 1), '^ *ACQUIRED +', '', 1, 0, 'i')), REGEXP_SUBSTR(ISSUER_NAME, '[ ,]+(D[.]?/?B[.]?/?A[.]?|F[.]?/?K[.]?/?A[.]?|N[.]?/?K[.]?/?A[.]?|A[.]?K[.]?A[.]?|FORMERLY( +KNOWN +AS)?)[ :]+([^(]+)', 1, 1, 'ie', 3)) AS alias_raw FROM FUND_ADMIN.AGGREGATE_INVESTMENTS WHERE FIRM_ID = '<firm_id>' GROUP BY ISSUER_NAME), norm_inv AS (SELECT ISSUER_NAME, name_norm, 0 AS is_alias FROM norm_inv_base UNION ALL SELECT ISSUER_NAME, TRIM(REGEXP_REPLACE(TRIM(REGEXP_REPLACE(UPPER(alias_raw), '([ ,]+(INCORPORATED|INC|LLC|LTD|LIMITED|CORPORATION|CORP|L[.]P[.]|LLP|LP|PBC|PLC|CO[.]?|HOLDINGS? +COMPANY|HOLDINGS?|TECHNOLOGIES|TECHNOLOGY|TECH)[.]?)+ *$', '')), '[,.]', '')) AS name_norm, 1 AS is_alias FROM norm_inv_base WHERE alias_raw IS NOT NULL AND TRIM(alias_raw) <> ''), alias_matched AS (SELECT DISTINCT s.EXTRACTION_ID FROM norm_inv i JOIN (SELECT s.*, COALESCE(e.n, 0) = 1 AS is_sole_extender FROM spa_docs s LEFT JOIN (SELECT x.name_norm, COUNT(DISTINCT y.ISSUER_NAME) AS n FROM spa_docs x JOIN norm_inv y ON LEAST(LENGTH(x.name_norm), LENGTH(y.name_norm)) >= 6 AND (STARTSWITH(x.name_norm || ' ', y.name_norm || ' ') OR STARTSWITH(y.name_norm || ' ', x.name_norm || ' ')) GROUP BY x.name_norm) e ON e.name_norm = s.name_norm) s ON (s.HELD_SPA_ISSUER_ID IS NULL OR s.SPA_ISSUER_EXITED = 1) AND i.is_alias = 1 AND UPPER(i.ISSUER_NAME) LIKE UPPER('%<company_name>%') AND (JAROWINKLER_SIMILARITY(i.name_norm, s.name_norm) >= 90 OR (s.is_sole_extender AND LEAST(LENGTH(i.name_norm), LENGTH(s.name_norm)) >= 6 AND (STARTSWITH(i.name_norm || ' ', s.name_norm || ' ') OR STARTSWITH(s.name_norm || ' ', i.name_norm || ' '))))), gen_purch AS (SELECT EXTRACTION_ID, ATTRIBUTES:name::STRING AS PURCHASER_NAME, ATTRIBUTES:entity_type::STRING AS ENTITY_TYPE, ATTRIBUTES:share_class_name::STRING AS SHARE_CLASS_NAME, ATTRIBUTES:shares_purchased_by_cash::NUMBER AS SHARES_PURCHASED, ATTRIBUTES:price_per_share::NUMBER(38, 6) AS PRICE_PER_SHARE, ATTRIBUTES:total_amount_paid::NUMBER(38, 2) AS TOTAL_AMOUNT_PAID FROM gen_rec WHERE RECORD_TYPE = 'investor') SELECT DENSE_RANK() OVER (ORDER BY sd.EXTRACTION_ID) AS spa_num, sd.UPLOAD_DATE AS upload_date, sd.ISSUER_NAME, gp.PURCHASER_NAME, gp.SHARE_CLASS_NAME, gp.SHARES_PURCHASED, gp.PRICE_PER_SHARE, gp.TOTAL_AMOUNT_PAID, sd.CURRENCY_CODE, sd.CLOSING_DATE AS transaction_date, CASE WHEN sd.EXECUTED_BY_ISSUER = TRUE THEN 'Yes' WHEN sd.SIGNATURE_UNSEEN = 1 THEN 'Not confirmed' ELSE 'No' END AS executed FROM spa_docs sd LEFT JOIN gen_purch gp ON gp.EXTRACTION_ID = sd.EXTRACTION_ID AND (gp.ENTITY_TYPE IS NULL OR (gp.ENTITY_TYPE NOT ILIKE '%notice%' AND gp.ENTITY_TYPE NOT ILIKE '%law firm%')) WHERE UPPER(sd.ISSUER_NAME) LIKE UPPER('%<company_name>%') OR sd.SPA_ISSUER_ID IN (SELECT GENERAL_LEDGER_ISSUER_ID FROM FUND_ADMIN.AGGREGATE_INVESTMENTS WHERE FIRM_ID = '<firm_id>' AND UPPER(ISSUER_NAME) LIKE UPPER('%<company_name>%')) OR sd.EXTRACTION_ID IN (SELECT EXTRACTION_ID FROM alias_matched) ORDER BY sd.EXTRACTION_ID, gp.PURCHASER_NAME",
  "limit": 500
}})
```

> **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-spa-audit", checkpoint_label="data_fetched")` after the Step B query returns.

### Step C

Present results in two sub-tables. Both use `SPA #` as the join key so the user can correlate rows.

**Document overview**

| SPA # | Issuer | Transaction date | Upload date | Executed? |
|------:|:------|:-----------------|:------------|:----------|
| 1 | Acme Corp, Inc. | Jan 31, 2022 | Feb 3, 2022 | Yes |

**Purchaser / transaction details**

| SPA # | Purchaser (fund) | Share class | Shares | Price/share | Total amount |
|------:|-----------------|------------|-------:|------------:|-------------:|
| 1 | Sample Fund IV, L.P. | Series C Preferred | 125,000 | 40.00 USD | 5,000,000 USD |

Show each price per share with the decimals the document states (`0.05071`, not `0.05`) — seed-stage prices are often fractions of a cent. Every amount carries the `CURRENCY_CODE` of its SPA — never assume USD, and never total across SPAs with different codes. When `CURRENCY_CODE` is null the document did not state a currency: render the bare number with a `*` and add the footnote `* currency not stated in the source document`.

**Field notes:**
- **Upload date** — when Carta extracted the document. For SPAs that predate the current extraction pipeline this falls back to a data-refresh date and reads as approximate.
- **Executed?** — Yes, No or Not confirmed from document extraction. `Not confirmed` means Document AI could not see the issuer's signature (no answer, or no signature pages in the pages it read), so check the document rather than chase the issuer. A specific execution date is not available
- **Currency** — read from the document extraction, per SPA. Null when the document itself stated no currency.

> **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-spa-audit", checkpoint_label="skill_finished")` after the two sub-tables.

### Step D

```python
AskUserQuestion(
    questions=[{
        "question": "What would you like to do next?",
        "header": "Next step",
        "multiSelect": False,
        "options": [
            {"label": "Back to full audit", "description": "Return to the four-bucket portfolio summary. ← recommended"},
            {"label": "Look up another company", "description": "Search SPA documents for a different portfolio company."},
        ],
    }]
)
```
