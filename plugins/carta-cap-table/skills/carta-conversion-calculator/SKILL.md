---
name: carta-conversion-calculator
description: >-
  Calculate how SAFEs and convertible notes convert into shares in a new round. Use when
  asked about SAFE conversion, note conversion, conversion shares, conversion math, how
  instruments convert in a priced round, or what happens to outstanding SAFEs and notes
  when a new round closes. Do NOT use for exit/sale/acquisition payouts at a sale price.
when_to_use: >-
  Use when asked how SAFEs or convertible notes convert at a given round
  price or pre-money valuation, how many shares outstanding instruments
  convert into, what the conversion math looks like for a financing close,
  or how cap or discount terms affect share counts at a specific price per
  share. This skill models a financing close (new equity round), not a
  sale or acquisition — do not use it for dollar payouts at an exit
  valuation.
allowed-tools:
  - mcp__carta__call_tool
  - mcp__carta__read_tool
  - mcp__carta__list_contexts
  - mcp__carta__set_context
  - mcp__carta__list_accounts
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__set_context
  - mcp__claude_ai_Carta__list_accounts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__set_context
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_accounts
  - AskUserQuestion
  - Read
---

<!-- carta:plugin-version -->
<carta-plugin>carta-cap-table:6.138.28</carta-plugin>

<!-- Part of the official Carta AI Agent Plugin -->

# Conversion Calculator

Calculate how SAFEs and convertible notes convert into equity at a given round price or valuation.

Send `_instrumentation_v2: {"surface": "<surface>"}` with every Carta tool call, as a parameter
of the tool next to `name` and `arguments`, never in `arguments`. `<surface>` is the closest of
`chat`, `cowork`, `code-terminal`, `code-desktop`, `code-remote`, `excel`, `sdk-cli`,
`sdk-typescript` and `sdk-python`, else `other`. Run no shell command for this or any other
`_instrumentation_v2` field: send `session_id` only when your system prompt already shows it.

## When to Use

- "How many shares would the SAFEs convert into at a $50M pre with $10M of new money?"
- "Calculate SAFE conversions for the Series A"
- "What happens to the convertible notes if we raise at $10/share?"
- "Show me the conversion math for all outstanding instruments"

## Inputs

1. The company. Do not call `list_accounts` or ask which company before the first read: Carta finds the company. Reuse the company already resolved in this conversation unless this prompt names or numbers another. Else send the numeric id the user gave, else the company name as the user said it, else no `company` (Carta uses the user's only company). On an error, and for later calls, follow `${CLAUDE_PLUGIN_ROOT}/references/find-the-company.md` (the plugin's own `references/`, not this skill's; read it by that path, do not search for it). Reuse `meta.company.id` on later calls.
2. The round: the **pre-money valuation** and the **new money** the round raises, in the round's currency (the currency the user gives them in; see Fallback step 3 when they give only a number or a bare `$`). Optional: the unissued option pool the round targets, as a percent of the post-round fully diluted shares.

Check both terms before any Carta call. If the pre-money valuation or the new money is missing, your first tool call is one `AskUserQuestion` for both: "What pre-money valuation and how much new money should I use for the round?" A pre-money valuation alone is not enough: Carta's round model needs the new money for post-money caps and the option pool top-up, so 0 gives wrong shares. Never guess the new money or send a placeholder such as 0. If the user has only a price per share, go to **Fallback** at that price.

## Step 1: Carta's round model

Only with both terms from the user, call `cap_table__compute__conversion`. Send every amount as a decimal string with no symbol or commas:

```
read_tool({"name": "cap_table__compute__conversion", "arguments": {"company": <corporation_id>, "pre_money_valuation": "<pre_money_valuation>", "new_money": "<new_money>", "size": 100}})
```

- Add `option_pool_percent` ("10" is 10%) only when the user gave a pool target. Add `as_of` (YYYY-MM-DD) only for a close date that is not today: notes accrue interest to it.
- Carta does the math with the same calculator as a round model in the Carta app: one row per outstanding SAFE or note, and the round in `summary`. While `has_next` is `true`, call again with `after` set to `next` and add the rows. `summary` covers all rows.
- Do not compute shares, prices or ownership yourself, and do not read the SAFEs, notes or ownership for this. This answer is Carta data: it needs no AI computation question and no Claude's analysis label.
- If the response carries a `warnings` entry with code `mixed_currencies`, a SAFE or note has its amount or its cap in another currency than the round. Tell the user in plain words, naming the instruments it names. Carta converts no currency, and neither do you.

When this call gives `workflow_unavailable`, the company's Carta plan does not include round modeling. Say so in plain words and give the link in the error's `fix` when it has one, then go to **Fallback**.

## Fallback: Claude's analysis

Only after Step 1 gave `workflow_unavailable`, or for a price per share with no pre-money valuation.

1. Call `AskUserQuestion` (never plain text) with: "Carta's round model can't run for this request. I can compute SAFE and note conversion shares using AI — this would be Claude's analysis, not Carta data. Would you like me to proceed?" If the user says no, stop: no output, no fallback.
2. Fetch these in one turn (parallel calls). While the convertible notes response has `has_next`, call it again with the `page` and `page_size` from `next`. Read ownership once: its `summary.total_fully_diluted` covers all pages.
   ```
   read_tool({"name": "cap_table__get__convertible_notes", "arguments": {"corporation_id": <corporation_id>, "detail": "full"}})
   read_tool({"name": "cap_table__list__ownership", "arguments": {"corporation_id": <corporation_id>, "size": 100}})
   ```
   Use only rows with `status_explanation: "Outstanding"`. The pre-money fully diluted shares are the ownership `summary.total_fully_diluted`.
3. For each SAFE or note, compute the shares at the cap and at the discount and use the method that gives more shares. The round is in the currency the user gave its terms in. When the user gave only a number or a bare `$`, it is the one currency the rows that carry a `currency` share; ask the user only when those rows carry more than one. When no row carries a `currency`, the round is in the currency the user wrote. The amount is in the row's `currency` (the round's when the row has none), and the cap in `valuation_cap_currency`, else the amount's.
   - Round price = pre-money valuation / pre-money fully diluted shares, or the price the user gave.
   - Cap price = `price_cap` / pre-money fully diluted shares, only when the cap's currency is the round's. Discount price = round price × (1 − `discount_percent` / 100). No cap and no discount: the round price.
   - A cap in another currency than the round, on an amount in the round's currency: compute no cap price. Show the cap in its own currency and say it is stated in another currency than the round, so its cap price can't be worked out without a currency conversion Carta doesn't make. Give the shares at the discount price, or at the round price when there is no discount, as a minimum the cap may raise, and call the total conversion shares a minimum when it includes one.
   - Shares = amount / price, only when the amount's currency is the round's; otherwise say so, compute no shares for it, and say the total conversion shares leave it out. The amount is `dollar_amount` for a SAFE and `total_with_interest` for a note.
4. Say that this math treats every cap as pre-money and adds no option pool increase, and that MFN SAFEs (`has_most_favored_nation_clause`) may take better terms.

## Presentation

Lead with the round price per share and the total conversion shares. Then one table, largest conversion first:

| Instrument | Investor | Amount | Interest | Cap | Discount | Price set by | Price/share | Shares | Post-round % |
|---|---|---|---|---|---|---|---|---|---|
| SAFE-1 | Investor A | EUR 500,000 | — | EUR 6M (post) | 20% | Cap | EUR 0.60 | 833,333 | 4.21% |

EUR stands for the currency code each amount carries in the data.

Then the round: pre-money and post-money valuation, new money, pre-round and post-round fully diluted shares, option pool increase, and the shares the new money buys. From Step 1, read them from `summary`; `price_source` is the term that set the price (`valuation_cap` is Cap, `discount` is Discount), and `cap_type` says whether the cap is pre-money or post-money.

- Show each amount and each cap in its own currency (Step 1: the `currency` of each `{amount, currency}`, `valuation_cap` included; Fallback: as step 3 says). A SAFE or note, or a cap, in another currency than the round shows in that currency; never convert a cap, and never add or compare amounts in different currencies.
- State the conversion date (`meta.as_of`, or today).
- From the Fallback only, start the answer with: "⚠️ **Claude's analysis** — computed from cap table data, not from Carta's round model. Verify with counsel before relying on these numbers."
- End with: actual results depend on the legal documents; recommend review by counsel.

## Gates

**Required inputs**: the pre-money valuation and the new money (see **Inputs**).

**AI computation**: only in **Fallback**. Step 1 is Carta's math and is not gated.

**Subagent prohibition**: Do NOT delegate this skill to a background agent while the round terms are missing or before the company is resolved. A subagent cannot call `AskUserQuestion`.

## Errors

| Situation | What to do |
|---|---|
| `invalid_argument` from Step 1 | Read `field` and `fix`, ask the user for that value with `AskUserQuestion`, and call again once. |
| No outstanding SAFEs or notes | Say Carta has no outstanding SAFEs or notes to convert. |
| `role_required`, 403 or access denied | Say the user's role can't see this company's SAFEs and notes. Do not retry, and do not go to **Fallback**. |
| Company error | Follow *Company errors* in `${CLAUDE_PLUGIN_ROOT}/references/find-the-company.md`. |
