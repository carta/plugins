# Third-party market data attribution

Carta licenses public-company market data from S&P Global. Every output built from that data names
S&P Global as a source and carries S&P Global's no-endorsement disclaimer. These are the two lines,
word for word:

Source line:

```text
Source: S&P Global
```

Disclaimer:

```text
S&P Global has not reviewed, sponsored or endorsed this valuation or analysis.
```

## When to show them

Show both lines, verbatim and in this order, directly under every table, list, memo, chart or
workbook tab that contains any of these:

- comparable companies (public peers, industry suggestions, ticker search results)
- tickers, enterprise values or other public-company financial metrics
- multiples, and the quartiles, percentiles or other statistics computed from them
- M&A transactions
- betas, WACC or other discount-rate inputs taken from comparables
- volatility derived from comparables

One output with several such tables carries the lines under each table. A workbook tab whose blocks
all hold this data may instead carry them once, under its last block, so they travel with the file. A
provenance line that names the source starts with the source line and may go on after it, as in
`Source: S&P Global | Data as of: 2025-12-31`.

A Carta result that holds this data may carry a `dataSource` object. When it does, show its text: it
is the same wording.

## What never appears in user-facing output

- The words "CapIQ" or "Capital IQ". Name the source as "S&P Global".
- Capital IQ company ids (`IQ` followed by digits). They stay inside tool calls.

## In scripts

A script cannot read this file when it renders, so it keeps a constant holding each line, with a
comment naming this file. A test in `tests/carta-investors/` holds those constants equal to the lines
above; change the wording here and in those constants together.
