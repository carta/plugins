---
name: carta-nda-dashboard
description: >-
  Interactive NDA insights dashboard from the firm's NDAs in Carta: provision frequency,
  governing law, NDAs expiring in the next two years, counterparties under an active
  non-solicit, no-contact, non-circumvention or standstill restriction, expired NDAs whose
  confidentiality duty still runs, and every counterparty, in sortable, filterable tabs. Use
  when asked for an NDA dashboard, an NDA insights dashboard or a summary of all the firm's
  NDAs, or for a portfolio view of which NDAs expire soon, who we can't solicit or contact right
  now, our most common NDA counterparties, governing law across our NDAs, or how often
  non-solicit, standstill or other provisions appear. Do NOT use to review or redline a single
  NDA, or to find and cite one clause in an NDA's text. Do NOT use for Carta Law matters (matters
  opened in a period, deal teams, originators, turnaround, matter status): those are not in the NDAs'
  extracted terms, so search the Carta tools for the matters command (`law:list:matters`) and use it directly.
version: 1.0.0
model: inherit
allowed-tools:
  # Carta MCP — registration prefix varies by host (Claude Code / Claude.ai / Cowork)
  - mcp__carta__call_tool
  - mcp__carta__read_tool
  - mcp__carta__list_contexts
  - mcp__carta__set_context
  - mcp__carta__skill_checkpoint
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__set_context
  - mcp__claude_ai_Carta__skill_checkpoint
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__set_context
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__skill_checkpoint
  - Artifact
  - ToolSearch
  - AskUserQuestion
  - Read
  - Write(~/mnt/outputs/carta-nda-dashboard/**)
  - Write(~/.carta/cache/carta-nda-dashboard/**)
  - Write(//tmp/carta-nda-dashboard/**)
  - Bash(carta workspace cache *)
  - Bash(command -v *)
  - Bash(jq *)
  - Bash(mkdir -p *)
  - Bash(uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-nda-dashboard/scripts/process.py" *)
  - Bash(uv run "${CLAUDE_PLUGIN_ROOT}/scripts/render_artifact.py" *)
---

<!-- carta:plugin-version -->
<carta-plugin>carta-investors:7.104.15</carta-plugin>

> **If this plugin's files can't be found:** a path that still shows an unreplaced `${…}` variable, or a "not found" when you read or run one of this skill's files, means the skill loaded before this session's computer link was ready. Invoke this skill once more with the Skill tool and use the paths that copy gives. If they're still unreplaced, tell the user Carta's plugin files aren't available in this session yet (link your computer, then ask again) and stop. Don't search the disk for them.

# NDA insights dashboard

One self-contained page with four tabs, built from the NDAs Carta has read for the firm:

- **Overview** — KPI tiles, provision frequency, governing law (top 8, with a button for the rest), and every
  counterparty with its NDA count and governing law, filterable by governing law and deal.
- **Expiring** — NDAs whose term ends in the next two years, each with the firm entity that
  signed it, its deal and what it was signed for.
- **Expired** — NDAs whose term has ended but whose confidentiality duty still runs, with the
  date it ends and who is bound to confidentiality (your firm, the counterparty, both or not clear).
- **Restrictions** — counterparties the firm is barred from soliciting, contacting,
  circumventing or buying into right now, each until the clause itself runs out, with a
  Restriction filter.

Deal columns appear only when the firm's NDAs carry a deal: a Carta Law work item's deal name,
or a project codename in the NDA's title.

When the user asks one specific question ("which NDAs expire soon?", "who can't we
solicit?"), build the dashboard and answer that question in one or two lines of chat from the
same data, naming the tab that holds the detail.

Read `${CLAUDE_PLUGIN_ROOT}/skills/carta-nda-dashboard/references/nda_data_model.md` before
querying, and take the SQL from
`${CLAUDE_PLUGIN_ROOT}/skills/carta-nda-dashboard/references/queries.md`. Both are this skill's
own `references/`; read them by those paths and do not search for them.

## Steps

### 1. Firm context and workspace

> **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-nda-dashboard", checkpoint_label="skill_started")` before proceeding. `<SERVER>` is the MCP server name you're using for `list_contexts` in this session.

Each run records each checkpoint at most once, and exactly one of `skill_finished` or `skill_failed`. A step reached again later in the same run (a refresh, a follow-up question, a re-publish) does not checkpoint again.

- **Set firm context first, every invocation, before any query.** Call `list_contexts`, then
  `set_context` to the firm. Context is dropped when a conversation is compacted or resumed,
  so never assume it carried over.
- Keep the firm name and its Carta id, and derive the firm token and initials (`nda_data_model.md` →
  Counterparty).
- Locate the workspace (one Bash block; use the printed path as `<WORKDIR>` from here on,
  since shell variables do not survive between Bash calls):
  ```bash
  if [ -d "$HOME/mnt/outputs" ] && [ -w "$HOME/mnt/outputs" ]; then WORKDIR="$HOME/mnt/outputs/carta-nda-dashboard"
  elif command -v carta >/dev/null 2>&1; then WORKDIR="$(carta workspace cache carta-nda-dashboard | jq -r .)"
  else WORKDIR="${TMPDIR:-/tmp}/carta-nda-dashboard"; fi
  mkdir -p "$WORKDIR" && echo "$WORKDIR"
  ```

### 2. Fetch the data

Run the query in `queries.md` once, through `read_tool` → `dwh__execute__query`, with the
parameters `queries.md` gives. It returns all seven datasets in one result. If its `kpi` line
reports zero NDAs (`kpi|0|…`), wait a few seconds and run it once more (`nda_data_model.md`
rule 6); use only the second result.

A result comes back either inline or spilled to a file. Use a spilled file's path as is.
Otherwise `Write` the result text to `<WORKDIR>/nda-data.txt` in one call, exactly as returned,
header line included: Step 3 checks every line's columns and the row count against that header,
so don't reformat, trim or summarize it.

> **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-nda-dashboard", checkpoint_label="data_fetched")` once the result is saved.

### 3. Assemble the data

Run this as one line, with each `<…>` replaced by a literal path or value. `allowed-tools`
matches the command text, so keep the quotes and the script path as written:

```bash
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-nda-dashboard/scripts/process.py" --data "<data file>" --firm-name "<firm name>" --firm-carta-id "<firm Carta id>" --out "<WORKDIR>/nda-dashboard-data.json"
```

If it stops with an `ERROR:` line, the saved result is incomplete: run Step 2 once more and save
its result again. If the second try stops too, say the dashboard data couldn't be assembled.

### 4. Render

The template is large; the shared renderer reads it, escapes the data safely for the page and
writes the finished HTML, so neither enters your context. Never load, edit or hand-write the
template.

```bash
uv run "${CLAUDE_PLUGIN_ROOT}/scripts/render_artifact.py" --workdir "<WORKDIR>" --template "${CLAUDE_PLUGIN_ROOT}/skills/carta-nda-dashboard/references/artifact_template.html" --in nda-dashboard-data.json --out nda-dashboard.html
```

It prints the absolute path of the HTML. Branch on the exit code:

| Exit | Meaning | Next |
|---|---|---|
| 0 | HTML written | Step 5 |
| 1 | Data file missing or not valid JSON | Re-run Step 3 once; if it fails again, stop and say the dashboard data couldn't be assembled |
| 4 or 14 | Template missing or out of sync | Stop; say the dashboard template needs a fix from Carta and offer to send feedback. Don't retry |

### 5. Deliver

Check for the `Artifact` tool; if it is deferred, load it once with `ToolSearch`
`select:Artifact`.

**With `Artifact`** (Cowork): call `Artifact({action: "list", scope: "mine"})`. If an artifact
titled exactly **`<firm name> — NDA insights`** is already published, keep its `url` and say
you're refreshing it in place. The page's own `<title>` carries that name and always wins over
the `title` parameter, so match on nothing else. Then publish:

```
Artifact({
  file_path: "<path printed in Step 4>",
  url: "<url from the list — omit on a first publish>",
  title: "<firm name> — NDA insights",
  description: "NDA insights — provisions, governing law, expiring and expired NDAs, active restrictions and counterparties.",
  icon: "file-text",
  label: "Refreshed for <firm name>"
})
```

**Without `Artifact`** (Claude Code, Claude Desktop): give the user the HTML path from Step 4
to open in a browser.

Either way, close with two or three lines, taking every count from the totals the script printed in
Step 3 (never from the length of a tab's rows): total NDAs, how many expire in the next two years, how many expired NDAs are still under a confidentiality duty,
how many counterparties are under an active restriction, and the answer to any specific
question the user asked. The page is a snapshot; ask again to refresh it.

> **Checkpoint**: Once you have given the closing lines, call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-nda-dashboard", checkpoint_label="skill_finished", notes="<the published dashboard's URL>")`. On the `Artifact` path, pass the URL the publish returned as `notes`, exactly as returned: Carta Home links the person's own saved copy from it. Without `Artifact` there is no URL: omit `notes`, and never pass the file path.

## If something goes wrong

> **Checkpoint on every stop before this run has recorded `skill_finished`**, wherever in this skill it happens: call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-nda-dashboard", checkpoint_label="skill_failed", notes="<one-line reason>")` instead of `skill_finished`. That includes the stops in Steps 3 and 4: data that could not be assembled, and a template that needs a fix. `skill_finished` means a report or answer reached the user; a stop that delivered neither is a failure, and counting it as finished makes failed runs look like fast successful ones. Steps that recover and continue (a second fetch after a Step 3 error or a zero-NDA `kpi`, a re-run of Step 3 after exit 1) do not checkpoint.

## Notes

- This dashboard reads terms extracted from uploaded NDAs. It does not read Carta Law matters: a question about
  matters opened in a period, deal teams, originators, turnaround or matter status is a different kind of record. Search the
  Carta tools for the matters command (`law:list:matters`) and answer from it.
- An empty result from one source never shows the data is missing. If a query returns no rows, search the Carta tools
  for another source before telling the user a record does not exist; say so only after that search comes back empty.
- Never show SQL, ids, table names, or the words "Snowflake", "DWH" or "warehouse" in chat.
- Expiry is best effort: only NDAs with both a start date (effective date, else signing date) and a term have one. Say so when
  you quote an expiry count, and never call an "Unknown / perpetual" restriction lapsed.
- An NDA's expiry ends its term, not its confidentiality duties, which usually survive it for
  years. Say so when you quote NDAs that expire soon.
- Aggregate in SQL; every dataset is already small. Never pull raw NDA rows.
