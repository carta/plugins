---
name: carta-portfolio-ownership
description: >-
  Show investment firms their ownership by portfolio company and by underlying fund: shares held, outstanding and fully diluted ownership %, and share counts, as of today or a past date. Answers in chat, or builds a live ownership table in Cowork with each company expanded into its funds. Use for "how much do we own of X", our stake or FD% in a company, shares held, ownership across funds and SPVs, every company in a fund, or adding ownership to a spreadsheet. Takes ownership asked on its own: a request to see or open a company, even with an ownership question, goes to a skill that opens the company's page when one is installed. Do NOT use for an LP's share of a fund, a company's cap table, shareholders or option pool (use carta-explore-data), modelling a new round, or cost, FMV and IRR (use carta-soi, or carta-explore-data when the question also asks for ownership).
version: 0.3.0
model: inherit
allowed-tools:
  # The only source for a connector's name
  - list_connectors
  # The connector check's observed call, and session recovery when a call reports the
  # session is not initialized.
  - mcp__carta__welcome
  - mcp__claude_ai_Carta__welcome
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__welcome
  # Carta MCP — registration prefix varies by host (Claude Code / Claude.ai / Cowork / public)
  - mcp__carta__call_tool
  - mcp__carta__read_tool
  - mcp__carta__set_context
  - mcp__carta__list_contexts
  - mcp__carta__skill_checkpoint
  - mcp__claude_ai_carta__call_tool
  - mcp__claude_ai_carta__read_tool
  - mcp__claude_ai_carta__set_context
  - mcp__claude_ai_carta__list_contexts
  - mcp__claude_ai_carta__skill_checkpoint
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__set_context
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__skill_checkpoint
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__set_context
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__skill_checkpoint
  # Cowork
  - Artifact
  # Local execution
  - Bash(uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-ownership/scripts/render-artifact.py" *)
  - Bash(pwd)
  - Read
  - Write(./*-ownership-funds.json)
  # Interaction
  - AskUserQuestion
  - ToolSearch
---

<!-- carta:plugin-version -->
<carta-plugin>carta-investors:7.71.12</carta-plugin>

> **If this plugin's files can't be found:** a path that still shows an unreplaced `${…}` variable, or a "not found" when you read or run one of this skill's files, means the skill loaded before this session's computer link was ready. Invoke this skill once more with the Skill tool and use the paths that copy gives. If they're still unreplaced, tell the user Carta's plugin files aren't available in this session yet (link your computer, then ask again) and stop. Don't search the disk for them.

<!-- Part of the official Carta AI Agent Plugin -->

# Portfolio ownership

How much the firm, and each fund and SPV in it, owns of every portfolio company, on two
bases: **outstanding** (issued shares) and **fully diluted** (issued shares plus options,
warrants and the unissued pool). It answers a single question in chat, or builds a live
ownership table in Cowork: one row per company, expanded into one row per fund or SPV.

The numbers come from one Carta MCP read, `portfolio_holding:list:ownership`. The live page
reads the same tool. It covers the firm's funds and SPVs, and a chat answer about the whole firm
covers every entity of the firm, so the two differ when another kind of entity holds a company, and
the page leaves out companies the firm holds with no fund behind them, which only a chat answer shows.

## When to use

Investors ask for this in many ways. All of these are this skill:

- **One company, whole firm:** "how much do we own of Globex?", "what's our ownership in Initech?", "our stake / position in Hooli", "what % of Umbrella do we own?", "our FD% in Soylent across all entities".
- **One company, one fund:** "what's Fund III's ownership in Globex?", "how many shares of Initech does Fund II hold?", "Globex ownership in Opportunity Fund I".
- **Every company, by fund:** "ownership % by company and by fund", "every company in Fund II with our current ownership", "one tab per fund with shares held, FD shares and FD %", "ownership for these 12 companies".
- **Basis:** "fully diluted", "FD", "FD%", "FDS", "FDSO", "basic ownership", "outstanding ownership", "basic and fully diluted", "fully diluted share count for each company".
- **Shares:** "shares held", "how many shares do we hold", "share count", "total FD shares for each portfolio company".
- **A date:** "as of 3/31/2026", "at last quarter end", "end of last month", "at year end 2025", "Q2 2026 ownership".
- **Spreadsheets and checks:** "add an ownership % column to this sheet", "fill out the ownership tab", "check our ownership figures against Carta", "tie out FD% to the cap tables".

Use something else for:

- **An LP's share of a fund** ("each LP's % of Fund I", "partner ownership interest"). That's fund-partner data, not portfolio ownership.
- **A company's full cap table**, its shareholder list, option pool or employee grants: use `carta-explore-data`.
- **Modelling a new round**, pro forma dilution or what a stake would be worth at a price: use the waterfall or modelling skills.
- **Cost, FMV, MOIC or IRR**: use `carta-soi`, or `carta-explore-data` when the question also asks for ownership.

## User-facing output

Talk like a person who looked it up. Never show UUIDs, tool names, SQL, "the render script", "the template" or step numbers. On a page build, say one short sentence when you start (*"Pulling Acme Ventures' ownership across the portfolio…"*), *"Building your view…"* once, and the confirmation at the end. Nothing between tool calls.

## Step 1: Firm context

> **Checkpoint**: Call `mcp__<CHECKPOINT_SERVER>__skill_checkpoint(skill_name="carta-investors:carta-portfolio-ownership", checkpoint_label="skill_started")` before proceeding. `<CHECKPOINT_SERVER>` is the one Carta MCP server, of those `allowed-tools` grants `skill_checkpoint` on, that this session is connected to; record every checkpoint of this run on that same server, even if a later step picks another server for reads. If the tool is deferred, load it first with `ToolSearch(query: "select:mcp__<CHECKPOINT_SERVER>__skill_checkpoint")`. If it is still unavailable, or any checkpoint call fails, carry on: checkpoints never stop a run. A run that has not recorded `skill_started` records no other checkpoint.

Each run records each checkpoint at most once, and exactly one of `skill_finished` or `skill_failed`. A step reached again later in the same run (a page built after a chat answer, a follow-up question, a re-publish, the second invocation the note at the top of this file asks for) does not checkpoint again.

If the user's accessible firms are already in the conversation (from a `welcome` call), use that list; otherwise call `list_contexts`. One firm: `set_context` with it. Several: infer the firm from the request (firm, fund or company name), else ask with `AskUserQuestion`, then `set_context`. Keep the firm's **name** and **UUID**.

## Step 2: Funds and SPVs

This step is for a request that names funds or SPVs, and for building the page. A chat answer about the whole firm skips it: the Step 4 read is then sent no funds and covers every entity of the firm that holds a company, a GP entity or a management company included, which the list below leaves out.

Fetch the firm's `fund` and `spv` entities by reading `${CLAUDE_PLUGIN_ROOT}/references/list-firm-entities.md` (the plugin's own `references/`, not this skill's; do not search for it) and following it with those two types, as two calls in parallel. If that file says the list is incomplete, keep `incomplete_entities` for the answer. Keep each entity's `uuid`, `name` and `fund_family_name`. Use every fund and SPV in the list, whether or not Carta still services it: ownership is a property of the holding, not of the service.

**Scope.** If the user named funds or SPVs, match those names against the list; the read covers the matches. Otherwise the page covers every fund and SPV in the list, and a chat answer covers the whole firm. Ownership is per entity, so *"we"* and *"the firm"* mean all of the firm's entities combined.

## Step 3: As-of date

Resolve one date, `YYYY-MM-DD`, from the request; today is the default. Use calendar periods:

| The user says | Date |
|---|---|
| nothing, "current", "now", "today", "latest" | today |
| "end of last month", "prior month end" | last day of the previous month |
| "last quarter end", "end of prior quarter" | last day of the previous calendar quarter |
| "last year end", "end of prior year", "year end" (no year) | December 31 of the previous year |
| "Q2 2026", "as of Q2" | that quarter's last day (06-30) |
| "FY2025", "year end 2025", "12/31/25" | 2025-12-31 |
| "6/30/26", "June 30, 2026", "as of 2026-06-30" | that date |

A future date isn't possible: say so in one sentence and use today. When the date is not clear (*"at entry"*, *"after the Series D"*), ask for the date with `AskUserQuestion`, offering the end of the prior month, quarter and year. Always say the date in the answer.

## Step 4: Answer in chat, or build the page

**Build the page** when the user asks for a view, table, dashboard or report of ownership across the portfolio or a fund, and the `Artifact` tool is present (Step 5 checks). **Answer in chat** for everything else: a question about one or a few companies, or a request to fill a spreadsheet. When `Artifact` is present, finish every chat answer with this question as the last line, without building the page yourself, except after a spreadsheet fill: *"Would you like me to create an artifact to see ownership across all of your portfolio?"* A yes goes to Build the page for the whole portfolio, with every fund and SPV from Step 2 in view, whatever funds the question named. The page shows what funds and SPVs hold: a company the chat answer listed as held by the firm with no fund is not on it, and Step 8 says so. When the page was wanted but `Artifact` is missing, answer in chat and say the live table needs Cowork.

### Answer in chat

1. Read ownership once with the Carta MCP (a call that fails with an error mentioning `welcome` gets the recovery in Caveats first): `read_tool({"name": "portfolio_holding__list__ownership", "arguments": {"funds": "<Step 2 UUIDs of the funds and SPVs the user named, comma-separated>", "as_of": "<Step 3 date>", "companies": "<the companies the user asked about, comma-separated>"}})`. Leave out `funds` when the user named none: the read then covers the whole firm. Send each name without its legal suffix or any comma (`Globex`, not "Globex, Inc."): the read splits `companies` on commas and matches part of a name. Leave out `companies` to read every company. When the answer has `next`, call again with the same arguments plus `"after": "<next>"`, up to 20 pages in all. If the call fails, show the error in plain words and stop. Don't query the data warehouse instead.
   - **Carta shows none of the firm's funds.** An answer whose `empty_because` is `no_funds_visible`, or a failure that says `Its funds: none`, means Carta is showing this person none of the firm's funds right now. The firm may hold plenty, and no fund is missing. Call `set_context` with the firm's UUID again and repeat the read, once. If it answers the same way, say *"Carta isn't showing me any of **<Firm Name>**'s funds right now, so I can't tell what the firm owns. That doesn't mean the firm holds nothing. Try again in a little while."*, and stop. Never say a fund doesn't exist or that the firm owns nothing, and never repeat the read a third time.

   > **Checkpoint**: Call `mcp__<CHECKPOINT_SERVER>__skill_checkpoint(skill_name="carta-investors:carta-portfolio-ownership", checkpoint_label="data_fetched")` once the last page has returned.
2. Each entry of `companies` is one company, with its funds and SPVs in `funds`. A name in `unmatched_companies` matched no holding of these funds: say so in one line.
   - **Entries that share a name are rows like any other.** Each keeps the read's name, with nothing added to it, its own figures and its own funds, and none is dropped, merged or added to another. They get no note, under the table or anywhere else: the read does not say how they relate, and the table already shows each one. A sentence that has to name one of them tells it apart by its fund (*"Globex, through Fund II"*), which the read gives.
   - **Held by the firm, with no fund behind it.** The answer's `firm_level_companies`, when it has one, lists companies the firm holds with no fund, as on its reference cap table: each has the firm's `fully_diluted_ownership` and no shares, totals or fund rows. They are the firm's companies like any other of the read, shown in a table of their own under the first, **Investment | Fully diluted ownership %**, with one line above it: *"Held by the firm as a whole, with no fund breakdown:"*. A question about one of them is answered from it: *"As of {date}, **<Firm Name>** owns {X.XXX%} of **{Company}** fully diluted. Carta holds this for the firm as a whole, with no fund breakdown."* When its `count` is above the companies it lists, say how many more there are. When the answer's `unavailable` names `firm_level_companies`, say Carta could not read the companies the firm holds with no fund, so some may be missing.
   - **Held today, with no ownership on record by the date asked.** A company in the answer's `snapshot_after_as_of` is one the firm holds today whose earliest ownership snapshot is later than the Step 3 date. Say Carta has no ownership for it as of that date, and give the date of that earliest snapshot (its `ownership_as_of`). Never call it not held, and never give a later figure under the date asked. When entries there share a name, word the statement for them together, *"Carta has no ownership on record for either {company} entry as of {date}"*, then give the earliest snapshot's date, or both dates when they differ (*"Carta's earliest snapshots for them are dated {date} and {date}"*). Name no fund with a date: an entry there carries none. That is all the reply says about there being more than one. That is all the reply says about that company: no read says where else the position is recorded, so the reply names no other place to look. The other companies in the answer follow steps 3 to 7 as usual.
3. **Company row:** use the company's `shares_held`, `outstanding_ownership`, `outstanding_shares`, `fully_diluted_ownership` and `fully_diluted_shares` as given. They are the funds' summed shares ÷ the company's own totals, so the funds add up to them. Never add percentages together, and never add the totals across funds.
4. **Pick the table's columns from the read.** Write the headers exactly as they are here; **Outstanding** is the company's outstanding shares.
   - **The read gives outstanding ownership** (a company has an `outstanding_ownership`): six columns, **Investment | Shares held | Outstanding ownership % | Outstanding | Fully diluted ownership % | Fully diluted shares**.
   - **The read gives none** (`outstanding_ownership` is blank for every company; the answer's `ownership_bases`, when it has one, then leaves outstanding out): five columns, **Investment | Shares held | Outstanding | Fully diluted ownership % | Fully diluted shares**. The table has no **Outstanding ownership %** column, not even one filled with `—`, and no outstanding ownership from another read goes in any of its rows. Say in one line that Carta's ownership list gives no outstanding ownership. Never work one out from `shares_held` and `outstanding_shares`: `shares_held` is a fully diluted count.
5. Show the table. Put each company in bold, with its funds indented beneath it. Write percentages to three decimals, as `X.XXX%`, like the web app. Always write share counts as the full number with commas, never abbreviated (1,240,000, not 1.2M). Use `—` for any blank value. Mark an entry whose `has_cap_table` is false *No cap table on Carta*; that says Carta has no cap table for the entry, never that the company has none, and never point to another entry by matching names. For a one-company question, answer in one sentence first, e.g. *"As of Nov 3, 2026 you own 12.400% of Globex fully diluted (1,240,000 of 10,000,000 shares), through Fund II and Fund III."*, then show the table.
   - **A ranking is made from this read alone** ("which companies do we own the most of?", "our largest stakes", "top five by ownership"). Read every page first. Order the read's companies, those of `firm_level_companies` among them, by their own `fully_diluted_ownership`, largest first unless the user asks for the smallest, and leave out a company with no figure. A company of `firm_level_companies` takes its place in the one table, with `—` for its shares and totals and one row beneath it, *Firm as a whole, no fund breakdown*. Show the ten largest, or the number the user gave. When the table shows fewer companies than the read returned (its `count`, plus the `count` of `firm_level_companies`), the sentence above it says how many of how many: *"Here are the {n} largest of the {count} companies Carta returned for **<Firm Name>**, by fully diluted ownership."* A table from step 6 has the same companies and no others.
   - **Only a company of this read has a place in a ranking.** Another read in this chat (the outstanding ownership of step 6, a company's page) can give an ownership figure for a company this read does not carry. That company gets no row, and no sentence gives its figure or says where it would stand among the ranked ones. Name up to five such companies in one line under the table, then count the rest: *"Not ranked: **Globex**. It isn't in the ownership list Carta returned, so it isn't part of this ranking."* That is the one reason given: a company the read lists as held by the firm as a whole is ranked, as above, so that is never why one is left out.
6. **The read gave no outstanding ownership, and the user asked for it.** Skip this step otherwise.
   - **As of today, for funds or SPVs the user named** (the Step 4 read was sent `funds`), ten at most: read each one's own figures from the firm's Investments page with that fund picked, one call per fund: `read_tool({"name": "portfolio_holding__list__investments", "arguments": {"owner_id": <organization_pk>, "fund_names": "<fund_name>"}})`, where `<organization_pk>` is the firm's `carta_id` in `list_contexts` and `<fund_name>` is that fund's name. Page each one as the **As of today, otherwise** bullet says. Use an answer only when its `funds` names that one fund and no other. Under the first table, show a second one, **Fund | Investment | Outstanding ownership %**, with one row per fund and company asked about, and `—` where a row has no `outstanding_ownership`. Say each figure is that fund's own, from the firm's Investments page with the fund picked, as of today. These figures stay in the second table.
     - A refusal that lists the firm's funds: when one listed name is this fund's apart from case, punctuation or a legal suffix, call once more with `"fund_ids": "<fund_id>"` (that fund's `fund_id` in the list) in place of `fund_names`. Otherwise give that fund no row, and say in one line that the firm's Investments page lists no fund by that name for this person.
     - A refusal that says the read cannot be narrowed to funds, that `fund_names` is an unknown parameter, or that the read is not enabled or is an `Unknown tool`: read no more funds, and answer for the firm as the **As of today, otherwise** bullet says.
     - An answer whose `funds` is not this one fund alone (it names another fund, several, or none): use none of it, read no more funds, and answer for the firm as the **As of today, otherwise** bullet says.
     - More than ten funds or SPVs named: answer for the firm as the **As of today, otherwise** bullet says, and say Carta shows each fund's own figure on the firm's Investments page, with the fund picked in its Fund filter.
   - **As of today, otherwise:** read it for the firm with `read_tool({"name": "portfolio_holding__list__investments", "arguments": {"owner_id": <organization_pk>}})`, where `<organization_pk>` is the firm's `carta_id` in `list_contexts`. Send `"page"` while the answer's `page` is below its `pages`, and stop once every company asked about has a row, or after 20 pages in all; say so if it stops there. Under the first table, show a second one, **Investment | Outstanding ownership %**, with one row per company asked about and no fund rows, and `—` where a row has no `outstanding_ownership`. Say it is the firm's ownership as a whole, as of today. These figures stay in the second table: a row of the first covers the funds the read named, as of the Step 3 date. If the call answers that it is not enabled, or `Unknown tool`, say Carta shows outstanding ownership on each company's page in Carta, and add no table.
   - **As of a past date:** say in one line, and no more, that Carta has no outstanding ownership as of that date. Never give today's figure under a past date.
7. End by saying the date. Mention any company whose `cap_table_as_of`, or any fund row whose `ownership_as_of`, is more than a quarter older than that date. If Step 2 kept `incomplete_entities`, say which kind of entity (fund or SPV) may be missing and that the totals may be understated. Under the table, the reply gives only the notes this skill asks for. Then follow the build-the-page rule in Step 4.

> **Checkpoint**: Call `mcp__<CHECKPOINT_SERVER>__skill_checkpoint(skill_name="carta-investors:carta-portfolio-ownership", checkpoint_label="skill_finished")` once the chat answer has been shown.

### Build the page

Follow Steps 5–8, with every fund and SPV from Step 2. If a chat answer skipped Step 2, run it now.

## Step 5: Checks before building

Read and run both checks, and say nothing about them when they pass:

1. `${CLAUDE_PLUGIN_ROOT}/references/gate-has-artifact-tool.md`: can this session publish at all? When it fails, this skill's own text answer applies: answer in chat (Step 4), not the gate's stop message.
2. `${CLAUDE_PLUGIN_ROOT}/references/gate-carta-connector-name.md`: the connector name the page will call. Keep it as `CARTA_MCP_SERVER`.

Both are in the **plugin's** `references/` directory, not this skill's. Read them by those exact paths; don't search for them.

## Step 6: Write the funds file and render

**Never write or edit the page HTML yourself.** Every render goes through the script. If it fails, show the error and stop.

1. Slug the firm name: lowercase, spaces to hyphens, drop everything but letters, digits and hyphens, collapse repeated hyphens, trim them from the ends. For example, `"Acme Capital Partners, L.P."` → `acme-capital-partners-lp`.
2. Use `Write` to save `<CWD>/<firm-slug>-ownership-funds.json`, a JSON array of `{"uuid", "name"}`, adding `"fund_family_name"` and `"vintage_date"` (`YYYY-MM-DD`) only when present. Run `pwd` if you need `<CWD>`.
3. Render, on one line exactly as written (the allowlist matches this text):

```bash
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-portfolio-ownership/scripts/render-artifact.py" "<CWD>/<firm-slug>-portfolio-ownership.html" "<firm-slug>-portfolio-ownership" "<CARTA_MCP_SERVER>" "<FIRM_UUID>" "<FIRM_NAME>" "<CWD>/<firm-slug>-ownership-funds.json"
```

Add `--as-of <YYYY-MM-DD>` at the end only when Step 3 resolved a date before today. Without it the page opens on the viewer's today.

On success it prints the output path. It refuses a bad UUID, connector name or slug, a path outside the working directory, an empty or malformed funds file, and a future date.

## Step 7: Publish

Find an existing page first: `Artifact({action: "list", scope: "mine"})`. If a **<Firm Name> — Portfolio Ownership** page exists, keep its `url`. Then publish. This is one call either way; leave out `url` on a first publish:

```
Artifact({
  file_path: "<path the script printed>",
  url: "<existing url, or omit>",
  description: "<Firm Name> — ownership by company and fund",
  favicon: "🧩",
  capabilities: {
    mcp: {
      servers: [
        { server: "<CARTA_MCP_SERVER>", tools: ["call_tool", "set_context", "welcome", "track_ui_event"] }
      ]
    },
    downloads: true
  }
})
```

Don't pass a `title`: the page's `<title>` names it, and that name is how the next run finds this page. Restate the whole `capabilities` object every time, since a tool left out is revoked. `downloads` powers **Download CSV**.

## Step 8: Confirm

Give one sentence, then the bullets below, and every line this step adds:

> **<Firm Name>**'s ownership table is ready, across **<M>** funds and SPVs, as of **<date>**: [Open <Firm Name> — Portfolio Ownership](<url the publish returned>)

Fill the link with the `url` the publish call returned. The side panel does not always open by itself, and this link is how the user reaches the page when it stays closed, so never say the page is loading or open in the sidebar.

- Every company opens expanded into the funds and SPVs that hold it. Collapse one with its arrow, or all of them from the header.
- Outstanding and fully diluted ownership come with each company's total shares, and the fund rows add up to the company row.
- **As of** switches the date: current, the end of the prior month, quarter or year, or any past date.
- Filter by fund or company name, sort any column, and use **Download CSV** for a spreadsheet.

Add *"I couldn't load every **<fund / SPV>** for **<Firm Name>**, so some may be missing."* when Step 2 set `incomplete_entities`.

When a chat answer in this conversation listed companies from `firm_level_companies`, add one more bullet, naming up to five of them: *"Companies **<Firm Name>** holds with no fund behind them, like **{Company}**, aren't on this page. Ask me in chat for them."*

> **Checkpoint**: Call `mcp__<CHECKPOINT_SERVER>__skill_checkpoint(skill_name="carta-investors:carta-portfolio-ownership", checkpoint_label="skill_finished")` once the publish in Step 7 has succeeded and the confirmation is shown. The page has no `data_fetched` checkpoint — it fetches its own data after your turn ends.

## If something goes wrong

> **Checkpoint on every stop before this run has recorded `skill_finished`**, once this run has recorded `skill_started`: call `mcp__<CHECKPOINT_SERVER>__skill_checkpoint(skill_name="carta-investors:carta-portfolio-ownership", checkpoint_label="skill_failed", notes="<one-line reason>")` instead of `skill_finished`. That covers a failed ownership read, a failed render, and a failed publish. `skill_finished` means an answer or a page reached the user; a stop that delivered neither is a failure, and counting it as finished makes failed runs look like fast successful ones. Cases that recover and continue (the `welcome` call and single retry in Caveats, the single repeat after Carta showed none of the firm's funds, a further page of ownership results, a future date replaced by today, a missing `Artifact` tool or a failed artifact check that falls back to a chat answer, an incomplete entity list) do not checkpoint. Plugin files still unavailable after the second invocation (the note at the top of this file) is a `skill_failed` stop too.

## How the numbers work

Use these to answer follow-up questions:

- **Shares held** is the fund's position on the company's Carta cap table, counted the way the cap table counts fully diluted shares (as-converted, including warrants the fund holds).
- **Outstanding ownership %** is shares held ÷ the company's outstanding shares. No outstanding-only position per fund exists, so when a fund holds warrants or options this reads slightly high. Point the user to the company's cap table in Carta for the exact outstanding figure. When the read leaves it blank for every company, Carta gives it on the firm's Investments page, for the firm as a whole or for one fund picked there: "Answer in chat" says how.
- **Fully diluted ownership %** is shares held ÷ the company's fully diluted shares (all share classes, options, warrants and the option pool; notes and SAFEs that haven't converted are left out).
- **Company totals** come from the company's cap table snapshot on or before the as-of date, so every fund of one company divides by the same total. That is why fund rows add up to the company row. A company's totals can be older than the as-of date when its cap table hasn't been updated since; say so using `cap_table_as_of`; the page also shows each company's snapshot date on hover.
- **Shares held can be older than the totals.** Each fund's position is its latest ownership snapshot on or before the as-of date (`ownership_as_of`), and funds of one company can have different dates.
- **Pro forma cap tables are left out.** Zero-share links show `—`, not 0%. A percentage above 100% is a data fault and shows `—`.
- **No cap table on Carta:** an entry the fund holds on its books that Carta has no cap table for. The same company can have another entry with one. It is listed so the portfolio is complete, with no ownership.
- **Never across firms.** Every figure is for one firm, its entities only.
- **Large firms:** in a chat answer each read stops after 20 pages, the ownership read and each outstanding ownership read of step 6 alike; say so if one does, and suggest narrowing to some funds or companies.

## Caveats

- **Cowork only for the page.** Live Artifacts render only in Cowork; in Claude Code or Claude Desktop, answer in chat.
- **The connector name must match the viewer's.** If a viewer's Carta connector has another display name, every call fails with `server_not_connected` and the page says so. Re-run this skill to republish.
- **Session re-initialization.** When one of your calls fails with an error that mentions `welcome`, call `welcome` once and retry the call once. The live page does the same on its own.
