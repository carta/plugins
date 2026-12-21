# Share class settings

The settings that the create and change previews take. A setting that is not sent keeps its
value. Say each one to the user as the **Say** column says. Send numbers and prices as decimal
strings with no separators or currency (`"5000000"`, `"1.25"`). Send a list value exactly as
the **Values** column writes it.

| Say | Field | Values | The user's words |
|---|---|---|---|
| Name | `name` | text | "rename", "call it" |
| Prefix | `prefix` | letters and numbers | "prefix", "certificate prefix" |
| Stock type | `stock_type` | `Common`, `Preferred` | "common", "preferred", a name with "Preferred" in it |
| Authorized shares | `authorized_quantity` | decimal string, the new total | "authorized", "authorize up to" |
| Par value | `par_value` | decimal string, per share | "par" |
| Original issue price | `original_issue_price` | decimal string, per share | "OIP", "issue price" |
| Conversion price | `conversion_price` | decimal string, per share | |
| Conversion ratio | `conversion_ratio` | decimal string: common shares per share | "converts 1:1" = `"1"` |
| Liquidation preference | `liquidation_preference_multiple` | decimal string | "1x" = `"1"` |
| Participating | `participating` | `true`, `false` | "participating", "non-participating" |
| Participation cap | `participation_cap` | decimal string, a multiple | "capped at 3x" = `"3"` |
| Dividend | `dividend` | `Cash`, `Non-cash`, `No dividend` | |
| Dividend rate | `dividend_rate` | decimal string, a percent | "8%" = `"8"` |
| Dividend type | `dividend_type` | `Cumulative`, `Non-Cumulative` | |
| Dividend accrual | `dividend_accrual` | `annual`, `daily`, `monthly`, `quarterly-calendar`, `weekly` | |
| Compounding period | `interest_compounding_period` | `annual`, `annual-calendar`, `daily`, `monthly`, `quarterly-calendar`, `semiannual` | |
| Day count | `day_count_convention` | `30/360`, `30u/360`, `actual/360`, `actual/365`, `actual/actual` | |
| Seniority | `seniority` | whole number: 1 is paid first | "most senior" = `1` |
| Pari passu | `pari_passu` | `true`, `false`: paid pro rata with classes of the same seniority | "pari passu" |
| Votes per share | `votes_per_share` | whole number | "non-voting" = `0` |
| Certificated | `is_certificated` | `true`, `false` | "uncertificated" = `false` |
| Deferred shares | `is_deferred` | `true`, `false` (not for US companies) | |
| Board approval date | `board_approval_date` | `YYYY-MM-DD`: for a new incorporation document, the date step 6 of SKILL.md § Incorporation document gives; otherwise only a date the user names | |

A value that is not in the **Values** list: show the list and ask. Carta cannot set the currency,
protective provisions or consent thresholds of a class here: say to do it in Carta. A new
incorporation document takes its own preview, in the skill's *Incorporation document* section.

## Settings the reads do not show

The list and the class read do not show the dividend, compounding period, day count or
certificated setting. Never guess these values: after a change, give them from the applied summary.

## Seniority

A lower number is paid first: 1 is the most senior class. Pari passu classes share one number.

| The user says | Send |
|---|---|
| "rank with Series A", "pari passu with Series A" | Series A's seniority, and pari passu `true` |
| "senior to Series A" | Series A's seniority minus 1 |
| "junior to Series A" | Series A's seniority plus 1 |
| "most senior" | `1` |

When another class already has that number and the user did not say pari passu, or the number is
below 1, show the stack from the list (class, seniority, pari passu, most senior first) and ask
which number to send. Change only the class the user named: never move other classes to make room.
