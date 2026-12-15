---
name: carta-lpa-governance
description: >-
  Answers what one fund's LPA says needs LPAC (advisory committee) approval or LP consent, and what its investment limits are with and without LPAC approval, citing the page of the agreement for every term. Checks a proposed action against those limits ("a 22% concentration investment") and says whether the LPA as extracted allows it, needs LPAC approval, or needs more than the LPAC can give. Reads the terms Carta extracted from the fund's own LPA or operating agreement. For a GP or fund manager. TRIGGER: "what needs LPAC approval for {fund}", "what does our LPAC have to approve", "can I do this with LPAC approval", "what is {fund}'s concentration limit", "what needs LP consent under {fund}'s LPA", "what's the GP removal vote in {fund}'s LPA", "investment limits for {fund}". NOT FOR: every fund's fees, carry and side letters in one table (use carta-lpa-audit); an LP's own documents (use carta-lp-dashboard).
version: 0.6.0
model: sonnet
allowed-tools:
  # The connector check's observed call.
  - mcp__carta__welcome
  - mcp__claude_ai_Carta__welcome
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__welcome
  # Carta MCP — registration prefix varies by host (Claude Code / Claude.ai / Cowork / public)
  - mcp__carta__call_tool
  - mcp__carta__read_tool
  - mcp__carta__list_contexts
  - mcp__carta__list_accounts
  - mcp__carta__set_context
  - mcp__carta__skill_checkpoint
  - mcp__claude_ai_carta__call_tool
  - mcp__claude_ai_carta__read_tool
  - mcp__claude_ai_carta__list_contexts
  - mcp__claude_ai_carta__list_accounts
  - mcp__claude_ai_carta__set_context
  - mcp__claude_ai_carta__skill_checkpoint
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__list_accounts
  - mcp__claude_ai_Carta__set_context
  - mcp__claude_ai_Carta__skill_checkpoint
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_accounts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__set_context
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__skill_checkpoint
  # Reads a query result the host saved to a file
  - Read
  # The fund's page (Step 5)
  - Artifact
  - Bash(uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-lpa-governance/scripts/render-artifact.py" *)
  - Bash(pwd)
  - Write(./*-lpa-governance.json)
  # Interaction
  - AskUserQuestion
  - ToolSearch
---

<!-- carta:plugin-version -->
<carta-plugin>carta-investors:7.110.15</carta-plugin>

> **If this plugin's files can't be found:** a path that still shows an unreplaced `${…}` variable, or a "not found" when you read or run one of this skill's files, means the skill loaded before this session's computer link was ready. Invoke this skill once more with the Skill tool and use the paths that copy gives. If they're still unreplaced, tell the user Carta's plugin files aren't available in this session yet (link your computer, then ask again) and stop. Don't search the disk for them.

<!-- Part of the official Carta AI Agent Plugin -->

# LPA governance and investment limits

Answer, for one fund, what its LPA says needs LPAC (advisory committee) approval, what needs LP consent, and what its investment limits are with and without LPAC approval, with the page of the agreement behind every term. Check a proposed action against those limits. The answer is text in chat, followed on every run by a page that shows every term Carta extracted for the fund and its LPAC members on file (Step 5).

---

## UX patterns [PATTERN base v0.1.0]

### Typography and text formatting [PATTERN text v0.0.8]

- **Casing:** Sentence case always — headings, titles, table column heads. No title case.
- **Punctuation:** No period at the end of headings or titles.
- **Bullets:** Always use `•` — never `-` or `*` for user-facing bullets. Numbered lists use `1.` `2.` `3.`
- **Dates:** `Mmm D, yyyy` format (e.g. `Jan 5, 2024`).
- **Percentages:** as the agreement states them, with a `%` sign (`20%`, `12.5%`).
- **Null values:** `—` (em-dash) in a table cell, never `N/A` or blank. In the chat answer, a term whose page was not recorded reads "page not recorded" in its page cell; it is still a term the agreement states. The published page shows `—` in its Source cell instead.

### Tables [PATTERN tables v0.0.12]

Always use Markdown tables for list output with more than one column.

- Numeric columns: right-aligned (header too).
- Text columns: left-aligned (header too).
- Add a single blank line after every table.
- Never use tables for lists of user actions — use `AskUserQuestion` instead.

### Writing style [PATTERN carta-writing-style v0.0.2]

Direct, calm, short sentences. Professional. No "please". Not sycophantic.

- Be clear — plain language, specific actions, understood on first read.
- Match mental models — use fund manager vocabulary (LPA, LPAC, GP, LP, concentration limit, majority in interest).
- Spell out LPAC once per answer: "LPAC (advisory committee)". Some LPAs call it the Advisory Board; use the agreement's own name when its terms do.
- Be concise — say only what the user needs to move forward. No filler.
- **Never use "OK", "Submit", "Yes", or "No" as action labels.** Use specific verb + object.

### Etiquette [PATTERN etiquette v0.0.6]

1. No introduction. On first use, at most one short sentence on what this skill does; prefer none.
2. End the answer with its next steps (Step 4). The link to the fund's page, or Step 5's fallback sentence, is the one paragraph that may follow them.

### Step transparency (required during execution)

Print one status line only, right before Query G, the slow read: `Reading <fund>'s LPA…`. No other progress lines.

> **User-facing language — no internals, ever.** The user is a fund manager, not an engineer. Never show query names, SQL, row counts, file paths, "Snowflake", retries, field names such as `single_investment_limit_percentage`, or UUIDs (including `DOCUMENT_ID`). Talk about *funds*, *LPAs*, *terms* and *pages*.

---

## Prerequisites

- **Carta MCP connection** — `list_contexts`, `list_accounts` and `read_tool` available.
- **The fund's LPA uploaded and extracted** — the fund's LPA or operating agreement is in Carta's Document Intelligence. A fund without one gets the empty state in Step 2.

**Connector check.** This skill needs Carta's tools. If no Carta `list_contexts` tool is available in this session, stop with: "This needs your Carta connection. Connect Carta in Claude's settings, then ask again." When any Carta call answers "session not initialized", call that server's `welcome` once and retry the call once.

---

## When to use

- "What needs LPAC approval for Fund IV?"
- "I want to make a 22% concentration investment — can I do that with LPAC approval, and who do I ask?"
- "What's Fund III's single-investment limit?"
- "What can our advisory committee approve?"
- "What needs LP consent under our LPA?"
- "What vote removes the GP in Fund II's LPA?"
- "How much can Fund IV borrow, and for how long?"

Questions about every fund's fees, carry and side letters at once go to `carta-lpa-audit`.

---

## Step 0: Start

> **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-lpa-governance", checkpoint_label="skill_started")` before proceeding. `<SERVER>` is the MCP server name you're using for `list_contexts` in this session. Send it in the same turn as Step 1's first `list_contexts` call; neither needs the other's result.

Each run records each checkpoint at most once, and exactly one of `skill_finished` or `skill_failed`. A step reached again later in the same run (a follow-up question about the same fund, another document of the same fund) does not checkpoint again.

---

## Step 1: Establish firm context

> **Every stop in this step** records `skill_failed` first, as Error handling describes. The one exception is the no-match stop for a firm the request named without a link: a pasted firm link resumes the run, so it records nothing.

1. Pick the firm the request is about, and never silently use another one:
   - If the request carries a Carta firm link (`…/investors/firm/<carta_id>/…`), call `list_contexts(firm_id="<carta_id>")` and use the row whose `carta_id` equals it.
   - Otherwise call `list_contexts`. If the request names a firm, use the one context whose name matches it. If no firm is named and exactly one context comes back, use that one. In any other case, ask which firm with `AskUserQuestion`, listing the contexts' names.
   - If no context matches the firm the request names or links, stop with: "I couldn't find <the firm the user named> among the Carta firms this login can open. If you are Carta staff, paste the firm's Carta link (the `/investors/firm/<number>/` page) and I'll use that."
   - If no context comes back at all, stop with: "I couldn't find any Carta data associated with your account. Try reconnecting to the Carta MCP server. If you believe you're already connected, [contact Carta Support](https://support.carta.com/kb/guide/en/how-to-get-support-with-carta-help-T8DEfuxhi9/Steps/3724508)."
2. Call `set_context` with the chosen firm's `id`. That `id` is `<firm_id>`, the only filter both queries scope on. Its display name is `<firm_name>`.
   - **Pre-flight check:** `<firm_id>` must match `[a-f0-9-]{36}`. If not, stop with: "Could not determine your firm ID. Try reconnecting to the Carta MCP server."
3. **Right after `set_context`, make these six calls at once in a single turn:** `list_accounts` searching for `<firm_name>`; `fa__list__entities` (via `read_tool`) three times, with `{"entity_types": "fund"}`, `{"entity_types": "spv"}` and `{"entity_types": "syndicate_spv"}`; Query A (Step 2), which needs only `<firm_id>`; and a `Read` of `${CLAUDE_PLUGIN_ROOT}/references/fund-name-match.md` (the plugin's own `references/`; read it by that path, do not search for it). None needs another's result.
   - In the `list_accounts` result, take the entry with `type: "investment firm"` and keep the digits of its `id` (`"organization_pk:2645"` → `2645`) as `<org_pk>`.
   - From the entities keep each `name` and its `uuid`: the names are `<firm_funds>`, the vehicles that carry an LPA, and the chosen fund's `uuid` is `<fund_uuid>` (Steps 2–4 use it). Never call `fa__list__entities` without `entity_types`; an unfiltered list for a large firm fails as too large. If one type's call still comes back too large, follow `${CLAUDE_PLUGIN_ROOT}/references/list-firm-entities.md` (the plugin's own `references/`, not this skill's; read it by that path, do not search for it).
   - If all three entity calls return nothing, stop with: "I couldn't find any funds on file for <firm_name>."
4. Resolve `<base_url>` from the current Carta MCP server context, as carta-lpa-audit does; never hardcode an environment URL. For the production MCP server (`mcp.app.carta.com`), `<base_url>` is the Carta production web app URL. For any other server, default to the same production URL.
---

## Step 2: Pick the fund

**Which fund.** If the request names a fund ("Fund IV", "our second fund"), find it in `<firm_funds>`. If it names none, or the name fits none or more than one of them, ask with `AskUserQuestion` (up to four of the closest `<firm_funds>` names as options; the user can type another). Never pick a fund for the user.

**Query A — the agreements on file, by the fund name each states and the fund each is linked to.** One small call, firm-scoped, sent in Step 1's batch:

```
read_tool({"name": "dwh__execute__query", "arguments": {
  "format": "ndjson",
  "limit": 5000,
  "response_mode": "inline",
  "sql": "SELECT COALESCE(RJ:fund_info:fund_name:value, RJ:fund_info:fund_name)::VARCHAR AS FUND_NAME, RESOLVED_FUND_UUID, COUNT(*) AS AGREEMENTS FROM (SELECT EXTRACTION_ID, COALESCE(RAW_JSON:extraction, RAW_JSON) AS RJ, ROW_NUMBER() OVER (PARTITION BY EXTRACTION_ID ORDER BY RECORD_INDEX) AS RN FROM FUND_ADMIN.DOCUMENT_AI_RECORD WHERE DOCUMENT_TYPE IN ('limited_partnership_agreement', 'operating_agreement') AND FIRM_ID = '<firm_id>') AS D LEFT JOIN (SELECT EXTRACTION_ID, IFF(DECISION_OUTCOME = 'rejected', NULL, COALESCE(IFF(IS_DECIDED_BY_PERSON, DECIDED_FUND_UUID, NULL), IFF(BAND = 'auto', FUND_UUID, NULL))) AS RESOLVED_FUND_UUID FROM FUND_ADMIN.DOCUMENT_AI_RESOLUTIONS WHERE FIELD = 'fund_info.fund_name' AND FIRM_ID = '<firm_id>' QUALIFY ROW_NUMBER() OVER (PARTITION BY EXTRACTION_ID ORDER BY RESOLVED_AT DESC NULLS LAST, RESOLUTION_ID DESC) = 1) AS R USING (EXTRACTION_ID) WHERE RN = 1 GROUP BY 1, 2 ORDER BY 1, 2"
}})
```

Replace `<firm_id>` with the UUID from Step 1; it is Query A's only placeholder. Each row is one fund name as the agreements state it (`FUND_NAME`), the fund those agreements are linked to (`RESOLVED_FUND_UUID`), and how many extractions state it (`AGREEMENTS`). `RESOLVED_FUND_UUID` is the Fund Admin fund `uuid` Document AI resolved the agreement's fund name to: a person's decision first, then an automatic link, and empty when the agreement is not linked to a fund: the link was rejected, only suggested for review, or the agreement was read before Carta linked names. One name can come back on two rows, linked to a fund on some agreements and not on others. The list also holds agreements of other managers' funds the firm invested in; only rows that belong to the chosen fund matter.

> **CRITICAL — keep the `FIRM_ID` clause on every read in both queries.** Each query reads the agreements and the funds they are linked to, and each of the two reads carries its own `FIRM_ID = '<firm_id>'`. It is the tenant boundary: without it a query reads every firm's agreements. Never add a second scoping condition with `OR`, never move the clause into the join, and never match on the `'fund_admin'` placeholder; extractions stamped with it belong to no firm.

**Match the fund to the agreements.** A row linked to a fund whose `RESOLVED_FUND_UUID` equals the chosen fund's `<fund_uuid>` from Step 1 belongs to the fund, whatever its `FUND_NAME` says. A row linked to any other fund (one of the firm's or one outside it) never belongs to the chosen fund, even when its name matches. Only a row not linked to a fund (empty `RESOLVED_FUND_UUID`) goes to the name match below. **When the chosen fund has no `<fund_uuid>`,** match every row by name alone, linked to a fund or not, and write `NULL` in place of `'<fund_uuid>'` (quotes included) in Query G.

**Match the names of rows not linked to a fund** with the rule in `${CLAUDE_PLUGIN_ROOT}/references/fund-name-match.md` (the plugin's own `references/`, not this skill's; read it by that path, do not search for it). Step 1's batch already read it; do not read it again. Apply it to each `FUND_NAME` with an empty `RESOLVED_FUND_UUID` against all of `<firm_funds>` as that file says, and never loosen it.

- Keep every `FUND_NAME` that the rule's "Pick the fund" section gives to the chosen fund (one fund's documents can spell its name several ways). These are `<matched_names>`; they can be none when every agreement of the fund is linked to it.
- If one `FUND_NAME` ties between funds that the rule's "Pick the fund" section does not settle, name the candidates and ask; never assign a sibling vehicle's LPA to the fund.
- **No match:** when no row is linked to `<fund_uuid>` and the "Pick the fund" section gives no `FUND_NAME` to the chosen fund, say so and stop the lookup: "I couldn't find an LPA for <fund> in Carta. Upload it on your documents page and Carta will read it: [Documents](<base_url>/investors/firm/<org_pk>/portfolio/documents/)". If Query A returned no rows at all, say no LPA has been read for any of the firm's funds yet, with the same link. Then record `skill_failed` as Error handling describes. Do not retry with a looser name match.

Tell the user: `Reading <fund>'s LPA…`

---

## Step 3: Read the fund's terms

**Query G — the fund's governance terms and investment limits, with pages.** One call. Send the LPAC members call (Step 4, Who to ask) in the same turn as Query G when Step 1 found `<fund_uuid>`; neither needs the other's result, and Step 4 and the page both use its answer.

```
read_tool({"name": "dwh__execute__query", "arguments": {
  "format": "ndjson",
  "limit": 200,
  "response_mode": "inline",
  "sql": "SELECT DOCUMENT_ID, EXTRACTION_ID, DOCUMENT_TYPE, CREATED_AT, COPIES, TERMS, PAGES, QUOTES FROM (SELECT DOCUMENT_ID, EXTRACTION_ID, DOCUMENT_TYPE, CREATED_AT, TERMS, PAGES, QUOTES, ROW_NUMBER() OVER (PARTITION BY TERMS:fund_info:fund_name::VARCHAR, TERMS:fund_info:lpa_date::VARCHAR, TERMS:document_metadata:document_variant::VARCHAR, TERMS:document_metadata:amendment_number::VARCHAR, UNDATED_TERMS ORDER BY LENGTH(TO_JSON(TERMS)) DESC, LENGTH(TO_JSON(PAGES)) DESC, CREATED_AT DESC) AS COPY_RANK, COUNT(*) OVER (PARTITION BY TERMS:fund_info:fund_name::VARCHAR, TERMS:fund_info:lpa_date::VARCHAR, TERMS:document_metadata:document_variant::VARCHAR, TERMS:document_metadata:amendment_number::VARCHAR, UNDATED_TERMS) AS COPIES FROM (SELECT DOCUMENT_ID, EXTRACTION_ID, DOCUMENT_TYPE, CREATED_AT, TERMS, PAGES, QUOTES, IFF(TERMS:fund_info:lpa_date::VARCHAR IS NULL AND TERMS:document_metadata:amendment_number::VARCHAR IS NULL, TO_JSON(OBJECT_CONSTRUCT('g', TERMS:governance, 'r', TERMS:investment_restrictions)), NULL) AS UNDATED_TERMS FROM (SELECT DOCUMENT_ID, EXTRACTION_ID, DOCUMENT_TYPE, CREATED_AT, OBJECT_CONSTRUCT('fund_info', OBJECT_CONSTRUCT('fund_name', COALESCE(RJ:fund_info:fund_name:value, RJ:fund_info:fund_name), 'lpa_date', COALESCE(RJ:fund_info:lpa_date:value, RJ:fund_info:lpa_date)), 'document_metadata', OBJECT_CONSTRUCT('document_variant', COALESCE(RJ:document_metadata:document_variant:value, RJ:document_metadata:document_variant), 'amendment_number', COALESCE(RJ:document_metadata:amendment_number:value, RJ:document_metadata:amendment_number)), 'governance', OBJECT_CONSTRUCT('advisory_committee', OBJECT_CONSTRUCT('advisory_committee_exists', COALESCE(RJ:governance:advisory_committee:advisory_committee_exists:value, RJ:governance:advisory_committee:advisory_committee_exists), 'advisory_committee_discretionary', COALESCE(RJ:governance:advisory_committee:advisory_committee_discretionary:value, RJ:governance:advisory_committee:advisory_committee_discretionary), 'min_members', COALESCE(RJ:governance:advisory_committee:min_members:value, RJ:governance:advisory_committee:min_members), 'max_members', COALESCE(RJ:governance:advisory_committee:max_members:value, RJ:governance:advisory_committee:max_members), 'commitment_threshold_for_membership', COALESCE(RJ:governance:advisory_committee:commitment_threshold_for_membership:value, RJ:governance:advisory_committee:commitment_threshold_for_membership), 'voting_method', COALESCE(RJ:governance:advisory_committee:voting_method:value, RJ:governance:advisory_committee:voting_method), 'key_powers', TRANSFORM(RJ:governance:advisory_committee:key_powers, x VARIANT -> COALESCE(x:value, x))), 'gp_removal_vote_threshold', COALESCE(RJ:governance:gp_removal_vote_threshold:value, RJ:governance:gp_removal_vote_threshold), 'for_cause_removal_allowed', COALESCE(RJ:governance:for_cause_removal_allowed:value, RJ:governance:for_cause_removal_allowed), 'no_fault_divorce_allowed', COALESCE(RJ:governance:no_fault_divorce_allowed:value, RJ:governance:no_fault_divorce_allowed), 'majority_in_interest_definition', COALESCE(RJ:governance:majority_in_interest_definition:value, RJ:governance:majority_in_interest_definition), 'key_person_provisions', OBJECT_CONSTRUCT('devotion_requirement', COALESCE(RJ:governance:key_person_provisions:devotion_requirement:value, RJ:governance:key_person_provisions:devotion_requirement), 'key_person_consequences', COALESCE(RJ:governance:key_person_provisions:key_person_consequences:value, RJ:governance:key_person_provisions:key_person_consequences), 'key_person_names', TRANSFORM(RJ:governance:key_person_provisions:key_person_names, x VARIANT -> COALESCE(x:value, x)), 'key_person_event_triggers', TRANSFORM(RJ:governance:key_person_provisions:key_person_event_triggers, x VARIANT -> COALESCE(x:value, x))), 'lp_consent_matters', TRANSFORM(RJ:governance:lp_consent_matters, x VARIANT -> COALESCE(x:value, x))), 'investment_restrictions', OBJECT_CONSTRUCT('single_investment_limit_percentage', COALESCE(RJ:investment_restrictions:single_investment_limit_percentage:value, RJ:investment_restrictions:single_investment_limit_percentage), 'single_investment_limit_with_advisory_approval_percentage', COALESCE(RJ:investment_restrictions:single_investment_limit_with_advisory_approval_percentage:value, RJ:investment_restrictions:single_investment_limit_with_advisory_approval_percentage), 'public_company_limit_percentage', COALESCE(RJ:investment_restrictions:public_company_limit_percentage:value, RJ:investment_restrictions:public_company_limit_percentage), 'public_company_limit_with_advisory_approval_percentage', COALESCE(RJ:investment_restrictions:public_company_limit_with_advisory_approval_percentage:value, RJ:investment_restrictions:public_company_limit_with_advisory_approval_percentage), 'borrowing_limit_percentage', COALESCE(RJ:investment_restrictions:borrowing_limit_percentage:value, RJ:investment_restrictions:borrowing_limit_percentage), 'borrowing_limit_with_advisory_approval_percentage', COALESCE(RJ:investment_restrictions:borrowing_limit_with_advisory_approval_percentage:value, RJ:investment_restrictions:borrowing_limit_with_advisory_approval_percentage), 'borrowing_max_term_days', COALESCE(RJ:investment_restrictions:borrowing_max_term_days:value, RJ:investment_restrictions:borrowing_max_term_days), 'digital_assets_limit_percentage', COALESCE(RJ:investment_restrictions:digital_assets_limit_percentage:value, RJ:investment_restrictions:digital_assets_limit_percentage), 'reinvestment_limit_percentage', COALESCE(RJ:investment_restrictions:reinvestment_limit_percentage:value, RJ:investment_restrictions:reinvestment_limit_percentage), 'derivative_restrictions', COALESCE(RJ:investment_restrictions:derivative_restrictions:value, RJ:investment_restrictions:derivative_restrictions), 'geographic_restrictions', COALESCE(RJ:investment_restrictions:geographic_restrictions:value, RJ:investment_restrictions:geographic_restrictions), 'industry_restrictions', COALESCE(RJ:investment_restrictions:industry_restrictions:value, RJ:investment_restrictions:industry_restrictions), 'co_investment_provisions', COALESCE(RJ:investment_restrictions:co_investment_provisions:value, RJ:investment_restrictions:co_investment_provisions))) AS TERMS, OBJECT_CONSTRUCT('governance.advisory_committee.advisory_committee_exists', COALESCE(BB['governance.advisory_committee.advisory_committee_exists']:page, RJ:governance:advisory_committee:advisory_committee_exists:citations[0]:page_number), 'governance.advisory_committee.advisory_committee_discretionary', COALESCE(BB['governance.advisory_committee.advisory_committee_discretionary']:page, RJ:governance:advisory_committee:advisory_committee_discretionary:citations[0]:page_number), 'governance.advisory_committee.min_members', COALESCE(BB['governance.advisory_committee.min_members']:page, RJ:governance:advisory_committee:min_members:citations[0]:page_number), 'governance.advisory_committee.max_members', COALESCE(BB['governance.advisory_committee.max_members']:page, RJ:governance:advisory_committee:max_members:citations[0]:page_number), 'governance.advisory_committee.commitment_threshold_for_membership', COALESCE(BB['governance.advisory_committee.commitment_threshold_for_membership']:page, RJ:governance:advisory_committee:commitment_threshold_for_membership:citations[0]:page_number), 'governance.advisory_committee.voting_method', COALESCE(BB['governance.advisory_committee.voting_method']:page, RJ:governance:advisory_committee:voting_method:citations[0]:page_number), 'governance.gp_removal_vote_threshold', COALESCE(BB['governance.gp_removal_vote_threshold']:page, RJ:governance:gp_removal_vote_threshold:citations[0]:page_number), 'governance.for_cause_removal_allowed', COALESCE(BB['governance.for_cause_removal_allowed']:page, RJ:governance:for_cause_removal_allowed:citations[0]:page_number), 'governance.no_fault_divorce_allowed', COALESCE(BB['governance.no_fault_divorce_allowed']:page, RJ:governance:no_fault_divorce_allowed:citations[0]:page_number), 'governance.majority_in_interest_definition', COALESCE(BB['governance.majority_in_interest_definition']:page, RJ:governance:majority_in_interest_definition:citations[0]:page_number), 'governance.key_person_provisions.devotion_requirement', COALESCE(BB['governance.key_person_provisions.devotion_requirement']:page, RJ:governance:key_person_provisions:devotion_requirement:citations[0]:page_number), 'governance.key_person_provisions.key_person_consequences', COALESCE(BB['governance.key_person_provisions.key_person_consequences']:page, RJ:governance:key_person_provisions:key_person_consequences:citations[0]:page_number), 'investment_restrictions.single_investment_limit_percentage', COALESCE(BB['investment_restrictions.single_investment_limit_percentage']:page, RJ:investment_restrictions:single_investment_limit_percentage:citations[0]:page_number), 'investment_restrictions.single_investment_limit_with_advisory_approval_percentage', COALESCE(BB['investment_restrictions.single_investment_limit_with_advisory_approval_percentage']:page, RJ:investment_restrictions:single_investment_limit_with_advisory_approval_percentage:citations[0]:page_number), 'investment_restrictions.public_company_limit_percentage', COALESCE(BB['investment_restrictions.public_company_limit_percentage']:page, RJ:investment_restrictions:public_company_limit_percentage:citations[0]:page_number), 'investment_restrictions.public_company_limit_with_advisory_approval_percentage', COALESCE(BB['investment_restrictions.public_company_limit_with_advisory_approval_percentage']:page, RJ:investment_restrictions:public_company_limit_with_advisory_approval_percentage:citations[0]:page_number), 'investment_restrictions.borrowing_limit_percentage', COALESCE(BB['investment_restrictions.borrowing_limit_percentage']:page, RJ:investment_restrictions:borrowing_limit_percentage:citations[0]:page_number), 'investment_restrictions.borrowing_limit_with_advisory_approval_percentage', COALESCE(BB['investment_restrictions.borrowing_limit_with_advisory_approval_percentage']:page, RJ:investment_restrictions:borrowing_limit_with_advisory_approval_percentage:citations[0]:page_number), 'investment_restrictions.borrowing_max_term_days', COALESCE(BB['investment_restrictions.borrowing_max_term_days']:page, RJ:investment_restrictions:borrowing_max_term_days:citations[0]:page_number), 'investment_restrictions.digital_assets_limit_percentage', COALESCE(BB['investment_restrictions.digital_assets_limit_percentage']:page, RJ:investment_restrictions:digital_assets_limit_percentage:citations[0]:page_number), 'investment_restrictions.reinvestment_limit_percentage', COALESCE(BB['investment_restrictions.reinvestment_limit_percentage']:page, RJ:investment_restrictions:reinvestment_limit_percentage:citations[0]:page_number), 'investment_restrictions.derivative_restrictions', COALESCE(BB['investment_restrictions.derivative_restrictions']:page, RJ:investment_restrictions:derivative_restrictions:citations[0]:page_number), 'investment_restrictions.geographic_restrictions', COALESCE(BB['investment_restrictions.geographic_restrictions']:page, RJ:investment_restrictions:geographic_restrictions:citations[0]:page_number), 'investment_restrictions.industry_restrictions', COALESCE(BB['investment_restrictions.industry_restrictions']:page, RJ:investment_restrictions:industry_restrictions:citations[0]:page_number), 'investment_restrictions.co_investment_provisions', COALESCE(BB['investment_restrictions.co_investment_provisions']:page, RJ:investment_restrictions:co_investment_provisions:citations[0]:page_number), 'governance.advisory_committee.key_powers', TRANSFORM(ARRAY_GENERATE_RANGE(0, ARRAY_SIZE(RJ:governance:advisory_committee:key_powers)), i INT -> COALESCE(BB['governance.advisory_committee.key_powers[' || i || ']']:page, RJ:governance:advisory_committee:key_powers[i]:citations[0]:page_number, PARSE_JSON('null'))), 'governance.lp_consent_matters', TRANSFORM(ARRAY_GENERATE_RANGE(0, ARRAY_SIZE(RJ:governance:lp_consent_matters)), i INT -> COALESCE(BB['governance.lp_consent_matters[' || i || ']']:page, RJ:governance:lp_consent_matters[i]:citations[0]:page_number, PARSE_JSON('null'))), 'governance.key_person_provisions.key_person_names', TRANSFORM(ARRAY_GENERATE_RANGE(0, ARRAY_SIZE(RJ:governance:key_person_provisions:key_person_names)), i INT -> COALESCE(BB['governance.key_person_provisions.key_person_names[' || i || ']']:page, RJ:governance:key_person_provisions:key_person_names[i]:citations[0]:page_number, PARSE_JSON('null'))), 'governance.key_person_provisions.key_person_event_triggers', TRANSFORM(ARRAY_GENERATE_RANGE(0, ARRAY_SIZE(RJ:governance:key_person_provisions:key_person_event_triggers)), i INT -> COALESCE(BB['governance.key_person_provisions.key_person_event_triggers[' || i || ']']:page, RJ:governance:key_person_provisions:key_person_event_triggers[i]:citations[0]:page_number, PARSE_JSON('null')))) AS PAGES, OBJECT_CONSTRUCT('investment_restrictions.single_investment_limit_percentage', LEFT(RJ:investment_restrictions:single_investment_limit_percentage:citations[0]:source_text::VARCHAR, 200), 'investment_restrictions.public_company_limit_percentage', LEFT(RJ:investment_restrictions:public_company_limit_percentage:citations[0]:source_text::VARCHAR, 200), 'investment_restrictions.borrowing_limit_percentage', LEFT(RJ:investment_restrictions:borrowing_limit_percentage:citations[0]:source_text::VARCHAR, 200), 'investment_restrictions.digital_assets_limit_percentage', LEFT(RJ:investment_restrictions:digital_assets_limit_percentage:citations[0]:source_text::VARCHAR, 200), 'investment_restrictions.reinvestment_limit_percentage', LEFT(RJ:investment_restrictions:reinvestment_limit_percentage:citations[0]:source_text::VARCHAR, 200)) AS QUOTES FROM (SELECT DOCUMENT_ID, EXTRACTION_ID, DOCUMENT_TYPE, CREATED_AT, COALESCE(RAW_JSON:extraction, RAW_JSON) AS RJ, RAW_JSON:bbox_index AS BB, ROW_NUMBER() OVER (PARTITION BY EXTRACTION_ID ORDER BY RECORD_INDEX) AS RN FROM FUND_ADMIN.DOCUMENT_AI_RECORD WHERE DOCUMENT_TYPE IN ('limited_partnership_agreement', 'operating_agreement') AND FIRM_ID = '<firm_id>') AS D LEFT JOIN (SELECT EXTRACTION_ID, IFF(DECISION_OUTCOME = 'rejected', NULL, COALESCE(IFF(IS_DECIDED_BY_PERSON, DECIDED_FUND_UUID, NULL), IFF(BAND = 'auto', FUND_UUID, NULL))) AS RESOLVED_FUND_UUID FROM FUND_ADMIN.DOCUMENT_AI_RESOLUTIONS WHERE FIELD = 'fund_info.fund_name' AND FIRM_ID = '<firm_id>' QUALIFY ROW_NUMBER() OVER (PARTITION BY EXTRACTION_ID ORDER BY RESOLVED_AT DESC NULLS LAST, RESOLUTION_ID DESC) = 1) AS R USING (EXTRACTION_ID) WHERE RN = 1 AND COALESCE(RESOLVED_FUND_UUID = '<fund_uuid>', COALESCE(RJ:fund_info:fund_name:value, RJ:fund_info:fund_name)::VARCHAR IN (<fund_names>))))) WHERE COPY_RANK = 1 ORDER BY TERMS:fund_info:lpa_date::VARCHAR DESC NULLS LAST, CREATED_AT DESC"
}})
```

Replace `<firm_id>` with the UUID from Step 1, `<fund_uuid>` with the chosen fund's `uuid` from Step 1 (it must match `[a-f0-9-]{36}`; it is the fund Step 2 matched linked rows to; with no `<fund_uuid>`, write `NULL` in place of `'<fund_uuid>'`, quotes included), and `<fund_names>` with `<matched_names>` as SQL string literals, comma-separated, each exactly as Query A returned it with every `\` and every `'` doubled (`O'Brien` → `'O''Brien'`): `'Example Fund II, L.P.', 'Example Fund II LP'`. With no `<matched_names>`, write `NULL` in place of `<fund_names>`. Escape the finished text for the JSON string as usual. Change nothing else in the text.

Query G picks the same agreements Step 2 did: those linked to `<fund_uuid>`, and those not linked to a fund whose name is in `<fund_names>`. An agreement linked to another fund stays out even when its name is listed.

> **Refuse an unsafe fund name.** Before a name goes into `<fund_names>`, check it: if it contains `;`, `--` or a control character (a tab, a line break, or any other character below U+0020, or U+007F), do not run Query G. Tell the user plainly and stop this lookup: "I can't look up <fund>'s LPA: the fund name Carta read from it has characters I won't put into a query. [Contact Carta Support](https://support.carta.com/kb/guide/en/how-to-get-support-with-carta-help-T8DEfuxhi9/Steps/3724508) to have it checked." Then record `skill_failed` as Error handling describes. Never drop, replace or escape the character to get past this; doubling `\` and `'` is the only change a name gets.

> **`response_mode: "inline"` is load-bearing.** It forces the plain-text delivery every client accepts. If the result is saved to a file instead (the tool result names a path), `Read` that path. If neither yields rows, run the query once more; if that fails too, use the "query fails" row in Error handling.

**What a row is.** One extraction of the fund's agreements, newest LPA date first. Copies Carta read with the same fund name, LPA date, kind and amendment number (an executed copy per investor, say) share a row: `COPIES` counts them, and the row is the copy with the most terms extracted. Copies with neither an LPA date nor an amendment number share a row only when they also state the same governance terms and investment limits, so two undated agreements stay apart. Copies dated differently (one per closing date) are separate rows, and so is a copy whose name or date was read differently, so several rows do not always mean several agreements. Columns:

- `DOCUMENT_ID` — the uploaded file, for the page link. `DOCUMENT_TYPE` — `limited_partnership_agreement` or `operating_agreement`.
- `TERMS` — the extracted terms, by section. Every value is the term itself, already reduced from its citation. `fund_info.fund_name`, `fund_info.lpa_date`, `document_metadata.document_variant` ("Amended and Restated", "Amendment", …) and `document_metadata.amendment_number` describe the agreement; the rest is under `governance` and `investment_restrictions`.
- `PAGES` — the agreement page of each term, keyed by its dotted path under `TERMS` (`"investment_restrictions.single_investment_limit_percentage": 41`). A list term's key holds one page per entry, in the entry's order (`"governance.lp_consent_matters": [12, 12, 30]`). A missing key or a `null` entry means the page was not recorded.
- `QUOTES` — the opening words (up to 200 characters) of the clause each base investment limit was read from, keyed like `PAGES` (`"investment_restrictions.single_investment_limit_percentage": "…20% of aggregate Commitments…"`). It is how the answer states a limit's basis (commitments, invested capital, NAV). A missing key means no clause text was extracted for that limit, and the verdict says "basis not extracted".

**Absent is not the same as null.** A term whose key is present with `null` was read and the agreement states none. A term whose key is absent was not read for this agreement: it was extracted before Carta captured that term. Never read it as "none stated"; Step 4 says how each absent term reads.

**No rows.** Query A matched, so an empty Query G usually means the active firm changed between calls. Call `set_context` with `<firm_id>` again and run Query G once more. If it is still empty, stop with the "query fails" message in Error handling.

> **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-lpa-governance", checkpoint_label="data_fetched")` once Query G's rows are in hand.

---

## Step 4: Answer

Answer from the newest row whose `document_metadata.document_variant` is not "Amendment": a short amendment changes a clause or two and leaves most terms unstated, so it is not the agreement to read limits from. When every row is an amendment, use the first row.

**Answer only what was asked.** Show only the sections below that the question asks for: a limits question gets Investment limits, "what needs LPAC approval" gets Needs LPAC approval, a proposed action gets its verdict. A broad question ("what does the LPA say on governance") gets Needs LPAC approval, Needs LP consent and Investment limits. Offer the other sections in the next steps; never show every section by default.

**Layout.** The frame is fixed, in this order; the body holds what each asked-for section requires. Every block below is a paragraph of its own, with a blank line between blocks, so the answer reads in steps and no line runs into the one before it:

1. The title, as a level-3 heading: `### <fund> — <what was asked>`, such as `### Fund IV — investment limits`.
2. The source line, naming the document, its date and its link: "From the <document_variant, else "LPA"> dated <lpa_date> ([LPA](<link>))." For an operating agreement say "operating agreement"; with no date, "From the undated <…> ([LPA](<link>))." The sentences under Page links and Other agreements on file follow it, as a paragraph of their own, when they apply.
3. The body: the sections the question asks for, each as its section below says (a table for limits or committee makeup, a `•` list for approval and consent items, the verdict for a proposed action), each term ending in its page link. When the answer shows more than one section, each section opens with its bold label on a line of its own, such as `**Needs LPAC (advisory committee) approval**` or `**Needs LP consent**`; a one-section answer goes straight to its body, because the title already names it. After the label comes the one sentence of context its own section below gives it, if any — never more than one, and never a sentence that only restates the section's bold label — then its table, list or verdict. Each `•` item sits on its own line. No other headings.
4. The caveat, in italics: "*Reads the LPA as Carta extracted it; amendments and side letters can change it.*" A proposed action's caveat also asks for counsel (see A proposed action).
5. Next steps: `**Next steps**` on a line of its own, then up to three options, one `•` line each, each opening with a verb in capitals ("• Check a proposed action").

```
### Fund IV — investment limits

From the Amended and Restated LPA dated Mar 3, 2021 ([LPA](<link>)).

Without approval is what the GP can commit to alone; with LPAC approval, where the LPA sets one, is the most the committee can let it go to.

| Limit | Without approval | With LPAC approval | Page |
|---|--:|--:|---|
| Single investment | 20% | 25% | [p. 41](<link>) |
| Public companies | 15% | None stated | [p. 43](<link>) |
| Borrowing | 10% | 20% | [p. 45](<link>) |

*Reads the LPA as Carta extracted it; amendments and side letters can change it.*

**Next steps**

• Check a proposed action
• See what needs LPAC (advisory committee) approval
• See LP consent matters
```

**Page links.** Every term carries its page as `[p. N](<base_url>/investors/firm/<org_pk>/portfolio/documents/<DOCUMENT_ID>)`, using that row's `DOCUMENT_ID`. The link opens the document in Carta; it cannot jump to the page, so the label carries the page number. A term with no page reads "page not recorded" with no link. When no term in the answer has a page, say once, under the source line: "Pages aren't recorded for these terms yet. They appear once Carta reads this LPA again." Never invent a page.

**Other agreements on file.** Each adds at most one sentence after the source line:

- A newer amendment row: "A later amendment dated <date> may change these terms ([LPA](<its link>))." It reads "may" because a name or date Carta misread makes a row of its own. When that amendment states a term the question touches, show the term from it too, with its page.
- An undated row beside the one you read (undated rows sort last and can't be placed by date): "Carta also has an undated <document_variant, else "LPA"> for this fund ([LPA](<its link>)); it can't be placed before or after this one."

When Query G returned more than one row, offer "See other agreements on file" in the next steps. List them only when asked (date, kind, amendment number, link), at most 3, newest first, then "and <N> more".

### Needs LPAC (advisory committee) approval

Each `governance.advisory_committee.key_powers` entry, one bullet each, plain language, with its page (`PAGES["governance.advisory_committee.key_powers"][i]`). Then the investment-limit approvals that follow from the ceilings (see Investment limits). If `advisory_committee_exists` is `false`, say the LPA as extracted has no advisory committee. If `advisory_committee_discretionary` is `true`, say the GP may form one but doesn't have to. If `key_powers` is empty or absent, say no committee powers were extracted, not that it has none.

### Needs LP consent

Open with one sentence: "These take a vote of the LPs:" Then:

• Each `governance.lp_consent_matters` entry, with its page.
• GP removal: `gp_removal_vote_threshold` with its page; add "for cause" when `for_cause_removal_allowed` is `true` and "without cause (no-fault)" when `no_fault_divorce_allowed` is `true`.
• What "majority in interest" means here: `majority_in_interest_definition`, with its page.

When `governance.key_person_provisions` holds anything, add one short line on what a key person event does (`key_person_consequences`) and who the key persons are (`key_person_names`), each with its page; LP votes after a key person event often reinstate the investment period.

### Investment limits

Open with one sentence: "Without approval is what the GP can commit to alone; with LPAC approval, where the LPA sets one, is the most the committee can let it go to." Then:

| Limit | Without approval | With LPAC approval | Page |
|-------|-----------------:|-------------------:|------|
| Single investment (concentration) | `single_investment_limit_percentage` | `single_investment_limit_with_advisory_approval_percentage` | … |
| Public companies | `public_company_limit_percentage` | `public_company_limit_with_advisory_approval_percentage` | … |
| Borrowing | `borrowing_limit_percentage` | `borrowing_limit_with_advisory_approval_percentage` | … |
| Digital assets | `digital_assets_limit_percentage` | — | … |
| Reinvestment | `reinvestment_limit_percentage` | — | … |

- Write each value as a percentage (`20%`). In the "With LPAC approval" column, a ceiling that is `null` reads "None stated"; an absent one reads "Not read yet". A base limit that is `null` or absent reads "Not found". Digital assets and reinvestment have no ceiling field at all, so their cell is always "—", never "Not read yet".
- Page cell: the base limit's page link, then the ceiling's when it differs (`[p. 41](<link>) · [p. 42](<link>)`), or "page not recorded".
- Add a borrowing term line when `borrowing_max_term_days` is set ("Borrowings repaid within <N> days").
- Leave out a row whose base and ceiling are both `null` or absent, and say in one line which limits weren't found.

Then, under the table, the restrictions, one `•` bullet each with its page, only those stated: derivatives (`derivative_restrictions`), industries (`industry_restrictions`), geographies (`geographic_restrictions`), co-investment (`co_investment_provisions`).

### Committee makeup

One short table: members (`min_members`–`max_members`, or the one stated), commitment needed to sit on it (`commitment_threshold_for_membership`), how it decides (`voting_method`), each with its page.

### A proposed action

When the user proposes an action ("a 22% concentration investment", "borrow 30% for a year"), pick the limit it falls under (single investment, public company, borrowing, digital assets, reinvestment) and compare the proposed percentage to its base limit and ceiling. Check the rows in order and use the first that applies. For borrowing, also compare the term to `borrowing_max_term_days` when both are known, and say when the term is longer.

| Proposed vs the limit | Answer |
|---|---|
| The base limit is `null` or absent | No such limit was found in the extracted LPA. Don't call the action allowed: say the limit wasn't found and point to the LPA. |
| At or under the base limit | No LPAC approval needed under the extracted terms. |
| Digital assets or reinvestment, above the base limit | Carta extracts no LPAC ceiling for these two limits, so the ceiling rows below never apply to them: not "ceiling absent (not read yet)" and not "above the ceiling". The LPA as extracted gives the LPAC no stated ceiling here: check the limit's clause (<page or "the LPA">), which may let the LPAC approve going over it, or plan on LP consent (see Needs LP consent). |
| Above the base limit, at or under the ceiling | Needs LPAC (advisory committee) approval. |
| The ceiling is absent (not read yet) | Above the base limit, so it needs at least LPAC approval if the LPA allows that at all. This LPA was read before Carta captured what the LPAC can approve above the limit, so check the investment limits clause (<page or "the LPA">). |
| Above the ceiling, or the ceiling is `null` (none stated) | The LPA as extracted doesn't let the LPAC approve it. It may need LP consent (see Needs LP consent) or an amendment. Point to the limit's clause (<page or "the LPA">): some LPAs let the LPAC approve going over a limit with no figure, which extracts as no ceiling. |

Give the verdict in bold as a sentence of its own, then its basis in one sentence with both numbers and their pages: "**Needs LPAC approval.** 22% is above the 20% base limit (p. 41) and within the 25% LPAC ceiling (p. 42), measured against "<the basis words of the clause>" (p. 41)." Name the basis (commitments, invested capital, NAV) only by quoting the limit's clause from `QUOTES`, and only when the quote states it; never infer it. With no quote, or a quote that doesn't name it, end the line with "basis not extracted" instead. For digital assets and reinvestment there is no ceiling to show: "22% is above the 20% base limit (p. 41), and the LPA as extracted states no LPAC ceiling." For a proposed action the caveat reads: "*Reads the LPA as Carta extracted it; amendments and side letters can change it, so have counsel confirm before you act.*"

### Who to ask (LPAC members)

LPAs don't name the LPAC's members; the GP appoints them, and Carta knows them only when someone tags LPs "LPAC member" on the fund's Partners tab. Many firms never do, so the members are often unknown. Step 3 sends this call with the chosen fund's `<fund_uuid>` from Step 1:

```
read_tool({"name": "fa__get__fund-governance-members", "arguments": {"fund_uuid": "<fund_uuid>"}})
```

When the user asks who to ask or who sits on the LPAC, answer by its `lpac_members`:

- **A non-empty list:** "Your LPAC members on file in Carta:", then one `•` line per name, then "This list comes from the LPs tagged "LPAC member" on the fund's Partners tab; an LP that isn't tagged isn't listed. These are the LPs on the committee; Carta doesn't record the person who represents each one." On a member's line, add its email from `lpac_member_contacts` after the name ("Alder Endowment · ops@alder.example"); an LP whose `email` is `null` gets its name only. When any line has an email, add: "The emails are each LP's primary contact on its Partners record."
- **An empty list (`[]`):** "No LP is tagged "LPAC member" on this fund's Partners tab yet; the GP appoints the members."
- **`null`:** "This login can't view the fund's partners, so I can't list its LPAC members."
- **Not found, any error, or no `<fund_uuid>`:** say nothing about the call and fall back to "The LPA doesn't name your LPAC members; the GP appoints them."

Partner tags in Carta are the only source for member names: never name members from the LPA, a document or a guess, and never name a person for an LP. Never show the tool's name, the fund's UUID or why the call failed.

When a verdict needs LPAC approval, offer "Draft the LPAC approval request" in the next steps. The draft is text the user sends themselves: the action, the limit and ceiling with their pages, the LPA's voting rule (`voting_method`), and a reply-by date the user chooses. When the user asks for the draft, make the same call if this run hasn't made it yet, and use its names only to address the draft; say nothing else about it. When the members are known, address it to them by name, and put the members' emails from `lpac_member_contacts` on its To line; otherwise address it to the LPAC. Never send it.

### Empty states

- **No LPA on file** — handled in Step 2.
- **Governance not extracted** — no term under `TERMS.governance` or `TERMS.investment_restrictions` carries a value (the sections can still hold empty sub-objects): "Carta has <fund>'s LPA on file but didn't extract its governance terms. The [LPA](<link>) is linked here; [contact Carta Support](https://support.carta.com/kb/guide/en/how-to-get-support-with-carta-help-T8DEfuxhi9/Steps/3724508) to have it read again."
- **Some sections empty** — show what was extracted and say in one line which sections weren't.
- **Terms without pages** — show them with "page not recorded" (see Page links).

**Next steps.** Up to three options under `**Next steps**`, one `•` line each, as the Layout shows, fitting what was asked: the sections not shown ("See LP consent matters"), "Check a proposed action", "Draft the LPAC approval request", "See other agreements on file", "Compare fees and carry across all funds" (`carta-lpa-audit`).

---

## Step 5: Publish the fund's page

Required after every answer that reads a fund's LPA, whether or not the user asked for a page. Once the answer and its next steps have reached the user, publish a page that shows every term Carta extracted for the fund, read from the same row as the answer, laid out as Fund Admin's Governance tab is: what needs Advisory Board (LPAC) approval, the Advisory Board with its members, what needs LP approval, investment limits, key person, removing the GP, then the other agreements on file. The page embeds Query G's rows and the LPAC members and makes no calls of its own. Build it once per fund per run; a follow-up about the same fund reuses it.

Work through 5a to 5e in order. The run isn't finished until the page's link (5e) or the fallback sentence has reached the user. The fallback sentence is "I couldn't build the page for <fund> this time; the answer above has the terms you asked about." Give it only after a step below was tried and failed, never in place of a step you didn't try, and then go to the checkpoint. Never hand-write or edit the page's HTML, and never say why in terms of tools, scripts or files.

**5a. Can this session publish?** Read `${CLAUDE_PLUGIN_ROOT}/references/gate-has-artifact-tool.md` (the plugin's own `references/`, not this skill's; read it by that path, do not search for it) and follow its check, quietly. This skill has its own text answer, so a failed check does not stop it: give the fallback sentence instead.

**5b. Write the data file.** Write it to `<CWD>/<page-slug>-lpa-governance.json`, where `<CWD>` is the session's current working directory (`pwd` if you need it). `<page-slug>` is `<firm-slug>-<fund-slug>`, so two firms' funds of the same name never share a page. Slug a name this way: lowercase it, write each accented letter as its plain letter (`é` → `e`), turn whitespace into hyphens, drop every character but `a`–`z`, digits and hyphens, collapse repeated hyphens and trim hyphens from both ends; if nothing is left, use `fund` for a fund and `firm` for a firm. `Acme Ventures` and `Acme Fund IV, L.P.` give `acme-ventures-acme-fund-iv-lp`; `Fonds Été III` gives `fonds-ete-iii`. The file is one JSON object:

```json
{"fund_name": "<fund>", "firm_name": "<firm_name>", "read_from": "<EXTRACTION_ID of the row the answer was read from>", "lpac_members": <the members call's `lpac_members`>, "lpac_member_contacts": <the members call's `lpac_member_contacts`>, "rows": [<every Query G row, exactly as returned>]}
```

`fund_name` is the fund's name as the answer shows it and `firm_name` is `<firm_name>` from Step 1, each verbatim. They go in this file, never on the command line, because a name can hold characters the shell would act on. `lpac_members` is the members call's list exactly as returned, `[]` included; it is `null` when the call returned `null`, failed, or was not made. Members are optional: with `null` the page still shows every term and says Carta can't identify the LPAC members, so never hold the page back for them and never fill the list from anywhere else. `lpac_member_contacts` is the same call's list exactly as returned; it is `null` when the call returned none, failed, or was not made. Copy each row whole and unchanged: `DOCUMENT_ID`, `EXTRACTION_ID`, `DOCUMENT_TYPE`, `CREATED_AT`, `COPIES`, `TERMS`, `PAGES` and `QUOTES`, in Query G's order. `read_from` is the row Step 4's first paragraph picked; the page shows that row as the agreement and lists the others under "Other agreements on file", so never pick again or reorder the rows.

**5c. Render.** Run this on one line, exactly as written; `allowed-tools` matches the command text, so a shell variable, another path or a line break makes the user approve it by hand:

```bash
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-lpa-governance/scripts/render-artifact.py" "<CWD>/<page-slug>-lpa-governance.html" "<page-slug>-lpa-governance" "<org_pk>" "<base_url>" "<CWD>/<page-slug>-lpa-governance.json"
```

The arguments are the output path, the artifact id, `<org_pk>` and `<base_url>` from Step 1, and the data file from 5b. Both paths must be absolute and under `<CWD>`. If the command still shows `${CLAUDE_PLUGIN_ROOT}` unreplaced, follow the note at the top of this skill before you run it. Run the script by that full path and do not search for it; running it is the check that it exists. On success it prints the page's absolute path; a warning about the members still renders the page, so carry on. A non-zero exit means the data or an argument failed a check: give the fallback sentence. A missing script or template means the plugin's files are broken: follow the note at the top of this skill, then give the fallback sentence.

**5d. Publish.** First look for this fund's page from an earlier run:

```
Artifact({action: "list", scope: "mine"})
```

If an artifact titled exactly **<fund> (<firm_name>) — LPA governance terms** is listed, keep its `url` and read it, because the host refuses a publish over an artifact this session hasn't read:

```
Artifact({action: "read", url: "<url from the list>"})
```

Then publish, with `url` the only difference between a first publish and an update:

```
Artifact({
  file_path: "<absolute path the render printed>",
  url: "<url from the list — omit on a first publish>",
  title: "<fund> (<firm_name>) — LPA governance terms",
  description: "<fund> — LPA governance terms and investment limits, with the page behind each",
  favicon: "⚖️"
})
```

Keep `title` and `favicon` the same on every publish. The page makes no Carta calls, so it needs no `capabilities` grant. A refused publish is a failed step: give the fallback sentence.

**5e. Link it.** A paragraph of its own after the next steps, with a blank line before it and the `url` the publish returned:

> The full terms for **<fund>** are on a page: [Open <fund> (<firm_name>) — LPA governance terms](<url>)

Never say the page is loading or open in the sidebar, and never restate in chat a number from the page that the answer didn't already show.

> **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-lpa-governance", checkpoint_label="skill_finished")` once the page's link or the fallback sentence has reached the user.

---

## Gates

**AI computation:** Comparing a proposed percentage to a limit is arithmetic on extracted numbers. Plain-language rewording of a clause is Claude's; the clause and its page are Carta's.

---

## Best effort

- **From Carta Document AI:** every term, the agreement's date and kind, and each term's page.
- **From Carta fund admin:** the LPAC members' names and each one's primary contact email, from the LPs tagged "LPAC member" on the fund's Partners tab. Only firms with fund governance turned on and LPs tagged have them, and a tag names an LP, not the person who represents it.
- **Computed by Claude:** which agreement belongs to the fund (by the fund-name rule in Step 2), which limit a proposed action falls under, and the comparison.
- **Not read:** side letters (an LP's side letter can change a limit for that LP), and amendments other than the newest agreement unless the user asks for one.

---

## Error handling

> **Checkpoint on every stop before this run has recorded `skill_finished`**, whether or not this table lists it: call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-lpa-governance", checkpoint_label="skill_failed", notes="<one-line reason>")` instead of `skill_finished`. `skill_finished` means an answer reached the user; a stop that delivered none is a failure. A Step 5 failure is not a stop: the answer already reached the user, so give Step 5's fallback sentence and record `skill_finished`. Rows that recover and continue (a question asking which fund, a firm link pasted after the no-match stop) do not checkpoint, and neither does the no-Carta-tools stop, which has no server to record on.

| Symptom | Likely cause | What to tell the user |
|---------|-------------|----------------------|
| No Carta tools in the session | Carta isn't connected | The connector check's message under Prerequisites. |
| `list_contexts` returns no firm | Not authenticated, or the session dropped | Step 1's message for no context at all. |
| No context matches the firm named or linked | Misspelled firm, or the login lacks it | Step 1's no-match message. |
| `firm_id` fails the pre-flight check | Malformed context | Step 1's pre-flight message. |
| The firm's three entity lists are all empty | The firm has no funds in Carta yet | Step 1's no-funds message. |
| 401 or 403 from any call except the LPAC members call (Step 4), which falls back silently | Carta session expired | "Your Carta session has expired. Reconnect to the Carta MCP server and try again." |
| No agreement is linked to or named for the fund | No LPA uploaded, or its extraction isn't linked to the firm yet (see Caveats) | Step 2's no-match message. If the user insists the LPA is uploaded: "That LPA is uploaded but hasn't been linked to your firm in our extraction records yet, so I can't read it. [Contact Carta Support](https://support.carta.com/kb/guide/en/how-to-get-support-with-carta-help-T8DEfuxhi9/Steps/3724508) to have it re-processed." |
| A matched fund name contains `;`, `--` or a control character | The name Carta read from the agreement could change the query | The refusal message under Query G in Step 3. Do not run Query G. |
| Query A or Query G fails twice, or returns a message instead of rows | The data service refused or truncated the response | "I couldn't load the fund's LPA terms just now. Try again in a moment. If it keeps happening, [contact Carta Support](https://support.carta.com/kb/guide/en/how-to-get-support-with-carta-help-T8DEfuxhi9/Steps/3724508)." |

Never retry a query with a looser fund-name match, a different filter or another tool. One retry of the same call, then stop.

---

## Caveats

- **Pages come from the extraction's box index, then the term's own citation.** Document AI stores a page for a term in `RAW_JSON:bbox_index`, keyed by the term's dotted path (`fund_info.fund_name`; a list entry is `governance.lp_consent_matters[0]`, an entry's field `parties.limited_partners[0].name`), and sometimes as the term's first citation. Query G returns only page numbers, plus a short clause quote for each base investment limit (`QUOTES`). A term extracted before Document AI recorded its page or clause text carries neither and reads as "page not recorded"; reading its LPA again records them.
- **`RAW_JSON` is never selected whole.** An LPA's full extraction runs to tens of kilobytes, most of it citation text. Query G builds only the terms this skill reads, each reduced to its value, from `COALESCE(RAW_JSON:extraction, RAW_JSON)` (one extractor version wraps everything under `extraction`). A term this skill starts reading must be added to Query G, or it reads as absent everywhere; a test checks both.
- **Query G is narrowed to the fund's link and names, and each of its two reads is scoped by firm.** `FIRM_ID` is the tenant boundary, on the agreements and on the funds they are linked to; the fund link and the fund-name list only narrow within the firm, to what Query A returned for it. A firm can hold well over a thousand LPA extractions (an executed copy per investor, and other managers' LPAs it invested in), too many to read whole for one fund's question.
- **Extractions with no firm are invisible.** About one in ten LPA extractions still carry the `'fund_admin'` placeholder instead of a firm, and no firm-scoped query returns them. A fund whose only LPA is among them reads as having none.
- **Firm context can revert in a long session.** Row access follows the active firm. If a query returns nothing unexpectedly, check `list_contexts` and `set_context` again before saying no LPA is on file.
- **The newest agreement is not the whole story.** A later amendment can change one limit without restating the LPA, and side letters can change terms for one LP. The answer says when more than one agreement is on file.
