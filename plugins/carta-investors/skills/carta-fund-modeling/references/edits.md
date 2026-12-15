# From the user's words to an edit

Each entry of `changes` is `{"companies": [<company_id>, ...], "edit": {...}}`. Pick the `edit` from the user's words as below. Use the number the user gave, exactly as they said it; don't round it, and don't ask for it again.

| The user says | `edit` |
|---|---|
| "mark it at 3x cost", "value it at 3x our money" | `{"type": "reprice", "mode": "moic", "value": 3}` |
| "20% above Carta's mark", "mark it up 20%" | `{"type": "reprice", "mode": "mark", "value": 1.2}` |
| "30% below Carta's mark", "mark it down 30%" | `{"type": "reprice", "mode": "mark", "value": 0.7}` |
| "double what the scenario has it at" | `{"type": "reprice", "mode": "scale", "value": 2}` |
| "take another 10% off what we set" | `{"type": "reprice", "mode": "scale", "value": 0.9}` |
| "assume 20% future dilution" | `{"type": "dilution", "dilution": 0.2}` |
| "exits in two years", "assume it exits in 8 quarters" | `{"type": "exit", "exited": true, "timing_quarters": 8}` |
| "Carta's mark again", "reset Company A" | `{"type": "reset"}`: clears everything the scenario sets on the company, earlier edits included, so say that |
| "undo that", "put it back", "back to how it was" | The write you just made, restored value by value: see Undoing |

No edit sets `include_in_nav`, `waterfall_mode`, `archived` or `secondaries`: they are page-only (`SKILL.md`, section 8). A request for one goes in `left_out` on the edit card (`SKILL.md`, section 4a), or, in chat, to the page.

## Rules

- **Three ways to reprice.** `moic` is a multiple of cost. `mark` is a multiple of Carta's mark (`1.5` is 50% above it, `1` is Carta's mark). `scale` multiplies what the scenario already prices the company at, so repeating it compounds. When the user says "a 2x" and it isn't clear whether they mean cost or the current mark, ask once.
- **Percentages are fractions.** `20%` is `0.2`. Dilution runs from `0` to `0.9`.
- **Exit timing is in quarters**, `0` to `24`. Turn the user's years or months into quarters (two years is `8`); that conversion is the only arithmetic you do.
- **A multiple on cost** is refused as `no_carta_moic` for a company with no cost or held in funds of different currencies. Offer `mark` mode for it instead.
- **One company or several.** Companies given the same edit go in one change; different edits are different changes. A user who names a fund ("mark everything in Fund III at 1.5x Carta's mark") gets the companies of that fund from `fa__list__fund_modeling_company` with `fund` set. Say how many that is before you edit.
- **Names are not ids.** Find each company with `fa__list__fund_modeling_company`. When a name matches more than one company, ask which, with `AskUserQuestion` and each match's name, fund and Carta value as its option text. Never pick one.
- **Relative to what is there.** Use `scale`, which multiplies what the scenario already prices the company at ("10% higher than we have it" is `1.1`). When the user gives no number ("a bit higher"), ask what number they mean.
- **Valuation mode isn't available.** These commands can't price a company through its liquidation preference stack. When the user asks for that, it is set on the page (`SKILL.md`, section 8).
- **A write-off, a value outside the ranges above or any edit this table doesn't cover:** ask what number they mean. Don't send a guess.

## Undoing

"Undo that" is the write you just made, not Carta's marks: put back exactly the `before` values of that reply's `changed[]` and touch nothing else. Send one mutate, at that reply's `scenario.version`, with one change per company and edit. Never send `reset` for it: a reset clears every earlier edit on the company too.

| Moved field, from `before` | `edit` that puts it back |
|---|---|
| `mark_multiple` | `{"type": "reprice", "mode": "mark", "value": <before.mark_multiple>}` |
| `future_dilution` | `{"type": "dilution", "dilution": <before.future_dilution>}` |
| `exited`, `exit_timing_quarters` | `{"type": "exit", "exited": <before.exited>, "timing_quarters": <before.exit_timing_quarters>}`, leaving `timing_quarters` out when it is null |

- `include_in_nav`, `waterfall_mode`, `archived` and `secondaries` have no edit that sets them back. Say that part is undone on the page (`SKILL.md`, section 8); until that is done, the fund figures are the undo reply's `after`, not what they were before the write, and you never say they are back.
- You hold `before` only for the last write you made. For anything older, or for a change made on a card, ask which values they want back, or send them to the page (`SKILL.md`, section 8).
