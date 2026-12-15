# Results and change tables

These tables are for the Claude Code terminal, where cards don't render (SKILL.md, "Cards, never hand-built tables"). Where cards render, the summary card shows the figures and you write no table. Quote every number from the reply. Never work one out, round it differently from the reply, or fill in one the reply doesn't carry.

Write each amount in its fund's `currency` (SKILL.md, section 9), rates as percentages and multiples to two decimals with a `×`. One table per fund: never a total across funds, and never a table that puts two currencies in one column.

## After an edit or a create

`changed[]` as a company table, with the fields that moved in plain words ("Mark multiple", "Future dilution", "Exit timing"):

| Company | Field | Before | After |
|---|---|---|---|
| Company A | Mark multiple | 1.00× | 1.50× |
| Company A | Future dilution | 0% | 20% |

Say how many companies moved. An empty `changed[]` on an edit: "that's already how the scenario is set up."

Then each fund whose figures moved, from `before` and `after`, against Carta's marks from `after`'s `baseline`:

**Fund III (EUR)**

| Metric | Carta's marks | Before | After |
|---|---|---|---|
| Net TVPI | 1.68× | 1.70× | 1.82× |
| Net IRR | — | 8.9% | 9.4% |
| GP carry | €1.2M | €1.3M | €1.6M |

- The Carta's marks column holds only `baseline` fields (`tvpi`, `lp_nav`, `lp_distributed`, `gp_carry`, `gross_moic`). A metric `baseline` lacks (`dpi`, `rvpi`, `net_irr`) gets `—` there; never put `carta_net_irr` in it.
- Include a metric only when its before and after differ. A create has no `before`: use two columns, Carta's marks and the new scenario.
- A fund's metrics are `tvpi`, `dpi`, `rvpi`, `gross_moic`, `lp_nav`, `lp_distributed`, `gp_carry` and `net_irr`. Show the ones the user asked about and the ones that moved most; the page has the rest.
- `net_irr` is the scenario's, projected at the fund's exit date. `carta_net_irr` is Carta's reported one; show it only when the user asks to compare.
- When `results.unsupported` isn't empty, show no fund table; `SKILL.md` section 5 step 1 says what to write.
- When `results.unavailable` isn't empty, say the figures lack those inputs, naming them.

## A scenario's figures

For a read of `fa__get__fund_modeling_scenario_results`, the same fund tables with Carta's marks beside the scenario's figures, no Before column:

**Fund III (EUR)**

| Metric | Carta's marks | This scenario |
|---|---|---|
| Net TVPI | 1.68× | 1.82× |
| Net IRR | — | 9.4% |

## The scenario list

| Scenario | Status | Last changed |
|---|---|---|
| Downside | In progress | 14 Nov, by you |
| Base case | Shared | 2 Nov |

`status` says whether it is the user's own in progress or shared with the firm; mark a shared one as "can be copied, not edited".

## The cards as text

In the terminal a card's `view_static` reply carries `_terminal_fallback` (`commands.md`, "Cards", says what each holds); show it as written, never reworded and with no number added.

- **Welcome:** ask the choice with one `AskUserQuestion`, "Start a new scenario" and, when the fallback lists scenarios, "Open existing scenario", each worded as the fallback words it. Start continues with the starters choice below; Open existing scenario asks which of the listed scenarios (at most four options, the newest first), then reads it.
- **Starters:** ask the choice with one `AskUserQuestion`, the blank scenario first and at most three shared ones after it, each option worded as the fallback words it.
- **Edit:** use it to pick company ids when the user wants to change companies without naming them, at the version it gives.
- **Summary:** show it when the user asks where a scenario stands or what is left. The tables above show the same figures, so show one or the other, not both.
