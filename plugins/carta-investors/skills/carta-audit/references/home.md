# Carta Audit Home — build, rebuild, open

Publishes the **Carta Audit Home** live page. It opens inside Claude, signs in through
the viewer's own Carta connection, and shows:

- **Your audits** — every fund the viewer can audit, grouped by firm, for an audit year
  they pick. Each fund shows how many of the seven areas have downloadable documents,
  with one tag per area, lit when the area has documents to download.
- **One fund** — the seven areas with document counts, readiness, the documents that
  aren't ready yet, and a **Download** button per area plus **Download all areas**.
- **What's new** — documents added, changed or removed since the viewer last checked,
  with **Mark as checked**.
- **Download across funds** — shows a prompt for the year on screen. In a live page (which
  can't type into chat), a **Copy prompt** control copies it for the viewer to paste into chat
  (and the chat also offers a one-click choice; see "Next step" below); in the side panel,
  **Start in chat** posts it straight into chat and falls back to copying if refused.

The page is built from `resources/audit-home.template.html` by
`scripts/build_audit_home.py`, which stamps in the Carta connector's name. Never
hand-edit a built page; change the template and rebuild.

## Voice

Write for an external auditor, not a Carta employee. Never show them a fund UUID, an
`fa__*` command name, the words "MCP", "artifact" or "connector name", or anything
from this skill's checks. Call the page "your Carta Audit Home".

## Impersonation

Read `${CLAUDE_PLUGIN_ROOT}/references/audit/impersonation.md` (the plugin's own
`references/`, not this skill's) and follow it. Do not search for the file — read it
at that path. The page runs as whoever opens it, on their own Carta sign-in.

## Open the Audit Home panel (when available)

Skip this section and go to **Step 0** when the caller asks to rebuild, update or fix
their live page: the panel can't repair a page already published.

Try opening Carta Audit Home in the side panel first — no build or publish step needed:

1. If `view_static_panel` is deferred on the Carta connector, load it with `ToolSearch`.
   If the Carta connector has no `view_static_panel` tool, skip straight to **Step 0**.
2. Call `mcp__<SERVER>__view_static_panel({"name": "fa:view:audit_home", "params": {}})`.
   Do not switch or require an active firm first: Audit Home lists every firm the viewer
   can audit on its own.
3. Read what came back:
   - **Opened** (the result carries an app payload, not just text and not an error): say in
     two plain lines that your Carta Audit Home is open beside the chat (listing every fund
     you audit, readiness by area, what's new, and zip downloads) and ask the **Next step**
     question below. Stop — do not build or publish a live page.
   - **Not available** (the tool is missing, returns only text, errors, or says the view is
     unknown or not enabled for this user): say nothing about the panel, the flag or the
     error, do not retry, and continue to **Step 0** below.

---

## Step 0 — Checks before building

Run these in order and say nothing about them when they pass. Each file is in the
**plugin's** `references/` directory, not this skill's. Read it by the exact path given
and don't search for it.

1. `${CLAUDE_PLUGIN_ROOT}/references/gate-has-artifact-tool.md` — can this session
   publish a page at all?
2. `${CLAUDE_PLUGIN_ROOT}/references/gate-carta-connector-name.md` — the name of the
   Carta connection the page will call. Its confirmation call is `welcome`, carrying
   `_instrumentation_v2` as `${CLAUDE_PLUGIN_ROOT}/references/audit/mcp-setup.md` describes,
   with `"skills": ["carta-investors:carta-audit"]`.
3. **Audit access.** One call:

   ```
   mcp__<SERVER>__read_tool({
     "name": "fa__list__member-firms",
     "arguments": {},
     "_instrumentation_v2": {"skills": ["carta-investors:carta-audit"]}
   })
   ```

   - **One or more firms** → continue.
   - **Empty, for an auditor** → don't build. The page would be empty. Say: "You don't
     have audit access to any fund on Carta yet. Access to a fund's audit documents
     comes from the fund's general partner or its fund administrator, not from Carta
     support. Once you have it, ask me again."
   - **Empty, for Carta staff** → don't build. The page lists only firms where the
     viewer is a member. Say the page is for auditors, and offer
     the start task (`${CLAUDE_PLUGIN_ROOT}/skills/carta-audit/references/start.md`) to work a fund in chat.

The page itself covers several funds and firms at once, so it never needs the picker
from the "Several funds at once" section of
`${CLAUDE_PLUGIN_ROOT}/references/audit/resolve-engagement.md`. It does follow that
section's rules: firms in `fa__list__member-firms` order, one firm active at a time,
and each year offered only when a fund has documents for it.

## Step 1 — Find a page already published

```
Artifact({action: "list", scope: "mine"})
```

Keep the `url` of the artifact whose title is exactly **Carta Audit Home** and whose
favicon is **📋**. Step 3 passes it so the page updates in place and keeps its link.
Leave `url` out when there is none.

More than one match means an earlier run made a second page instead of updating the
first. Don't pick one silently: say how many there are and which link you are about to
update.

### Open instead of rebuilding

If the caller asked to **open or find** the page ("open my audit home", "where's my
audit home") and Step 1 found it, don't rebuild. Send this as the whole reply, then
ask the "Next step" question below:

> Here's your Carta Audit Home: <link, titled Carta Audit Home>
>
> Tip: click its title and choose **Pin** to keep it one click away. Or just say "Open
> my audit home" anytime.

If Step 1 found none, say so in one line and build it.

## Step 2 — Build the page

The script is in this skill's own `scripts/` directory. Run it on one line, exactly as
written, so `allowed-tools` matches it. `<connector name>` is Step 0's answer, and
`<outputs-directory>` is the session's outputs folder:

```
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-audit/scripts/build_audit_home.py" --mcp-server "<connector name>" --out "<outputs-directory>/carta-audit-home.html"
```

It prints the built file's path. If it prints `error:`, stop and say the page couldn't
be built. Don't edit the template or the output to get past it.

## Step 3 — Publish

```
Artifact({
  file_path: "<the path Step 2 printed>",
  url: "<url from Step 1 — omit entirely on a first publish>",
  description: "Your audits on Carta: readiness by area, what's new since your last check, and downloads.",
  favicon: "📋",
  label: "Built from the Carta Investors plugin",
  capabilities: {
    mcp: {
      servers: [
        {
          server: "<connector name>",
          tools: ["welcome", "set_context", "read_tool", "call_tool"]
        }
      ]
    }
  }
})
```

- No `title`: the tool takes it from the page's `<title>`, **Carta Audit Home**.
- Restate the whole `capabilities` object on every publish. A tool left out is taken
  away from the page.
- Keep `favicon` the same on every publish. Step 1 finds the page by it.

## Step 4 — Confirm

Give the link and say what it shows, in two lines at most, then the pin tip:

> Your Carta Audit Home is ready: <link>
>
> It lists every fund you audit, shows which areas are ready and what's new, and
> downloads each area's documents. The first time it opens, Claude asks to use your
> Carta connection; say yes.
>
> Tip: click its title and choose **Pin** to keep it one click away.

Then ask the "Next step" question below.

## Next step

A live page can't type into the chat, so the chat offers the several-funds download as
a choice the auditor clicks. Ask per the "Next-step question" section of
`${CLAUDE_PLUGIN_ROOT}/references/audit/next-step.md` (the plugin's own `references/`, not
this skill's; do not search for it), with these choices:

- **Download across funds** — "Every fund you audit, in one go. You pick the year and
  areas next."
- **Done for now** — "Come back any time: say 'Open my audit home'."

Route a "Download across funds" answer to the download task (`${CLAUDE_PLUGIN_ROOT}/skills/carta-audit/references/download.md`) as the
request "Download audit documents for all my funds". It carries no year: the download
task's funds picker offers only the years the ticked funds have documents for, and
pre-ticks every fund for "all my funds" (the "Several funds at once" section of
`${CLAUDE_PLUGIN_ROOT}/references/audit/resolve-engagement.md`).

---

## How the page works

For whoever changes the template. Everything the page calls goes through one `_mcp()`
wrapper, which stamps `_instrumentation_v2` with `from_ui: true`.

| What | Command | Notes |
|---|---|---|
| Firms | `fa__list__member-firms` | The viewer's own firms. Staff get an empty list. |
| Funds and years | `fa__list__auditable-funds` | Once per firm for each year the "Years with documents" section of `${CLAUDE_PLUGIN_ROOT}/references/audit/resolve-engagement.md` names, with that section's offered years and its Step 3 default year. |
| Documents | `fa__list__audit-documents` | Once per audit area per fund for the chosen year, always with `audit_area` (the seven slugs in `${CLAUDE_PLUGIN_ROOT}/references/audit/audit-areas.md`), every page of each (`has_next` / `after`). A fund's seven calls run together, at most 8 listing calls at a time across the page, and the page merges the rows. Readiness follows the table in `${CLAUDE_PLUGIN_ROOT}/references/audit/audit-areas.md`. |
| Download | `fa__mutate__export-audit-documents` then `fa__get__audit-export-status` | By area. The page polls every 5 seconds for up to 5 minutes, then offers **Try again**. A Partners' Equity export can return a second zip. |
| Download across funds | none | Shows "Download audit documents for all my funds, audit year <year>" as a prompt; the prompt follows the year selector. In a live page (which can't post into chat), the button copies the prompt for the viewer to paste into chat (with the "Next step" question above as the one-click route); in the panel, it posts straight to chat via `__cartaAuditSendToChat` and falls back to copying if refused. "All my funds" is the wording the "Several funds at once" section of `${CLAUDE_PLUGIN_ROOT}/references/audit/resolve-engagement.md` pre-ticks every fund for. If the browser blocks copying, the page says to select the prompt and copy it by hand. |

- **One firm at a time.** Carta keeps one active firm per session, so the page calls
  `set_context` before each firm's calls and never runs two firms' calls together. The
  chat shares that active firm, so the page switches again every time rather than trust
  the firm it set last.
- **Panel host hooks.** When served as an MCP App panel, the host bridge may define two
  globals before the page runs: `window.__cartaAuditStorage` (`getItem`/`setItem`, read
  synchronously from server-hydrated per-user state; falls back to `localStorage` in a
  live page) and `window.__cartaAuditSendToChat` (posts the cross-fund prompt straight to
  chat; falls back to copying in a live page or on refusal).
- **What's new** is kept per fund and year — in the viewer's browser for a live page, or
  per-user on Carta's side via `__cartaAuditStorage` in the panel. The first visit saves
  today's list. Later visits compare against it until the viewer presses **Mark as
  checked**. This record is separate from the one the chat tasks keep in
  `${CLAUDE_PLUGIN_ROOT}/references/audit/check-record.md`, which a page can't read.
- **Large listings.** A whole fund's list can pass Carta's answer-size limit, so the page
  lists one area at a time. The page can't fetch an oversize answer's download link,
  because it can't reach any web address, so an area that is still oversize is marked
  "Too many to list here": it keeps its **Download** button, shows no count or
  readiness, and the fund's other areas render normally. The fund's line and detail
  point to the readiness check in chat. A failure on any area other
  than size is asked once more under the fund's firm, then abandons the fund, since a list
  with a hole in it would misreport what's new. The area count leaves an abandoned fund
  out and says how many funds weren't checked, and a firm whose funds didn't load after
  a second try gets a notice, so a count never shrinks without a reason on screen.
- **First-visit tour.** The first load that works opens a four-step tour (funds and audit
  year, the seven areas, what's new, downloads). Its seen flag is kept via `_store()`
  (browser storage in a live page, `__cartaAuditStorage` in the panel), skips a step whose
  target isn't on screen, waits while the viewer is typing, and makes no Carta calls.
- **Downloads** open Carta's own download link in a new tab (or via the host's external
  link opener in the panel). The browser saves the zip under Carta's file name; the link's
  tooltip shows the plugin's area-first name.

## If something fails

- **Every fund says Carta isn't connected, or the sign-in expired.** The viewer
  reconnects Carta in Settings → Connectors and presses **Refresh**. If their
  connection has a different name from the one Step 0 found, rebuild.
- **The page says it doesn't have permission.** The publish call left a tool out.
  Publish again with the full `tools` list and the same `url`.
- **In claude.ai chat the page shows no data.** Live pages only reach Carta in Claude
  Code and Cowork. Say so; it isn't an error.
