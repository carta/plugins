# One fund's outstanding ownership, from the Investments page

For a question about the outstanding ownership of a fund or SPV the user named, as of today.
Carta gives each fund's own outstanding ownership on the firm's Investments page, with that fund
picked in its Fund filter, and this read returns that page. Never work the figure out: not from
shares held, not from a company's outstanding shares, and not from the firm's figure.

## The read

Ten funds at most, one call per fund:

```
read_tool({"name": "portfolio_holding__list__investments", "arguments": {"owner_id": <organization_pk>, "fund_names": "<fund_name>"}})
```

`<organization_pk>` is the firm's `carta_id` in `list_contexts`, and `<fund_name>` is the fund's
name as the user gave it. Send `"page"` while the answer's `page` is below its `pages`, and stop
once every company asked about has a row, or after 20 pages; say so if it stops there.

## Using the answer

- Use an answer only when its `funds` names that one fund and no other. Each row's
  `outstanding_ownership` is that fund's own outstanding ownership in the company, as of today.
  Give it as a percentage to three decimals, and `—` for a row with no `outstanding_ownership`.
- A row whose `missing` names `outstanding_ownership` has no figure for this fund: give none, and
  say its reason in plain words (`no_cap_table`: Carta has no cap table for this entry;
  `not_shown_for_funds`: the page shows none with this fund picked).
- A company this reply covers (one asked about, or, for a question about the fund's companies,
  one an earlier read in this chat gave for this fund) with no row once the read has reached its
  last page: keep it in the reply with `—`, and say the firm's Investments page with this fund
  picked lists no row for it. Never leave it out. When the read stopped at 20 pages, say that
  instead, for every company it did not reach.
- Say each figure is the fund's own, from the firm's Investments page with the fund picked, as of
  today. Never call these figures the fund admin books'.

## When the read refuses

- **It lists the firm's funds:** when one listed name is this fund's apart from case, punctuation
  or a legal suffix (`Meetly Fund II` and `Meetly Fund II, LP`), call once more with
  `"fund_ids": "<fund_id>"` (that fund's `fund_id` in the list) in place of `fund_names`.
  Otherwise give that fund no figure, and say in one line that the firm's Investments page lists
  no fund by that name for this person. Never ask which fund they meant from the list on a
  guess.
- **It says the read cannot be narrowed to funds, that `fund_names` is an unknown parameter, or
  that the read is not enabled or is an `Unknown tool`:** read no more funds, and answer as the
  skill that sent you here says for outstanding ownership without a fund.
- **An answer whose `funds` is not this one fund alone** (it names another fund, several, or
  none): use none of it, read no more funds, and answer as that skill says.
- **More than ten funds named:** read none, answer as that skill says, and add that Carta shows
  each fund's own figure on the firm's Investments page, with the fund picked in its Fund filter.
