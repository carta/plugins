---
name: carta-portco-financials-and-kpis
version: 1.0.0
model: sonnet
description: >-
  Use before any Carta connector tool: get one portfolio company's financials, KPIs or board deck
  into Carta from a file or a paste, then review, publish or dismiss its extraction session. Use
  when the user drops, attaches or names a file for a company ("here are Acme's Q3 numbers", "save
  this board deck to Carta", "get this P&L into Carta"), pastes figures, asks to update a
  company's financials, KPIs, balance sheet, P&L or cash flow, or names or asks about an
  extraction session (organizations/{org_pk}/extraction-sessions/{id}). NOT FOR several companies
  at once. NOT FOR the firm's activity across companies. NOT FOR asking companies for numbers —
  carta-data-collection. NOT FOR
  how a holding is doing or figures already in Carta — carta-investment-companion, when that
  skill is listed. NOT FOR marks or firm-wide statements.
allowed-tools:
  - mcp__carta__welcome
  - mcp__carta__get_current_user
  - mcp__carta__call_tool
  - mcp__carta__read_tool
  - mcp__carta__list_accounts
  - mcp__carta__list_contexts
  - mcp__carta__set_context
  - mcp__carta__break_the_glass
  - mcp__carta-prod__welcome
  - mcp__carta-prod__get_current_user
  - mcp__carta-prod__call_tool
  - mcp__carta-prod__read_tool
  - mcp__carta-prod__list_accounts
  - mcp__carta-prod__list_contexts
  - mcp__carta-prod__set_context
  - mcp__carta-prod__break_the_glass
  - mcp__carta-local__welcome
  - mcp__carta-local__get_current_user
  - mcp__carta-local__call_tool
  - mcp__carta-local__read_tool
  - mcp__carta-local__list_accounts
  - mcp__carta-local__list_contexts
  - mcp__carta-local__set_context
  - mcp__carta-local__break_the_glass
  - mcp__carta-test__welcome
  - mcp__carta-test__get_current_user
  - mcp__carta-test__call_tool
  - mcp__carta-test__read_tool
  - mcp__carta-test__list_accounts
  - mcp__carta-test__list_contexts
  - mcp__carta-test__set_context
  - mcp__carta-test__break_the_glass
  - mcp__carta-sandbox__welcome
  - mcp__carta-sandbox__get_current_user
  - mcp__carta-sandbox__call_tool
  - mcp__carta-sandbox__read_tool
  - mcp__carta-sandbox__list_accounts
  - mcp__carta-sandbox__list_contexts
  - mcp__carta-sandbox__set_context
  - mcp__carta-sandbox__break_the_glass
  - mcp__claude_ai_Carta__welcome
  - mcp__claude_ai_Carta__get_current_user
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__list_accounts
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__set_context
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__welcome
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__get_current_user
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_accounts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__set_context
  - mcp__carta__view_remote
  - mcp__carta__view_remote_panel
  - mcp__carta-prod__view_remote
  - mcp__carta-prod__view_remote_panel
  - mcp__carta-local__view_remote
  - mcp__carta-local__view_remote_panel
  - mcp__carta-test__view_remote
  - mcp__carta-test__view_remote_panel
  - mcp__carta-sandbox__view_remote
  - mcp__carta-sandbox__view_remote_panel
  - mcp__claude_ai_Carta__view_remote
  - mcp__claude_ai_Carta__view_remote_panel
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__view_remote
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__view_remote_panel
  - mcp__claude_ai_Carta__break_the_glass
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__break_the_glass
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__welcome
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__get_current_user
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__call_tool
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__read_tool
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__list_accounts
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__list_contexts
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__set_context
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__view_remote
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__view_remote_panel
  - mcp__8eb65db0-0cbd-4f50-833b-3057c150d41a__break_the_glass
  - mcp__claude_ai_Carta_Sandbox__welcome
  - mcp__claude_ai_Carta_Sandbox__get_current_user
  - mcp__claude_ai_Carta_Sandbox__call_tool
  - mcp__claude_ai_Carta_Sandbox__read_tool
  - mcp__claude_ai_Carta_Sandbox__list_accounts
  - mcp__claude_ai_Carta_Sandbox__list_contexts
  - mcp__claude_ai_Carta_Sandbox__set_context
  - mcp__claude_ai_Carta_Sandbox__view_remote
  - mcp__claude_ai_Carta_Sandbox__view_remote_panel
  - mcp__claude_ai_Carta_Sandbox__break_the_glass
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__welcome
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__get_current_user
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__call_tool
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__read_tool
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__list_accounts
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__list_contexts
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__set_context
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__view_remote
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__view_remote_panel
  - mcp__33b9b857-8443-4b2d-b191-2d9b6c50eb86__break_the_glass
  - mcp__claude_ai_Carta_Test__welcome
  - mcp__claude_ai_Carta_Test__get_current_user
  - mcp__claude_ai_Carta_Test__call_tool
  - mcp__claude_ai_Carta_Test__read_tool
  - mcp__claude_ai_Carta_Test__list_accounts
  - mcp__claude_ai_Carta_Test__list_contexts
  - mcp__claude_ai_Carta_Test__set_context
  - mcp__claude_ai_Carta_Test__view_remote
  - mcp__claude_ai_Carta_Test__view_remote_panel
  - mcp__claude_ai_Carta_Test__break_the_glass
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__welcome
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__get_current_user
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__call_tool
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__read_tool
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__list_accounts
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__list_contexts
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__set_context
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__view_remote
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__view_remote_panel
  - mcp__640916d9-5e0c-4d0b-830a-03500fa93e5e__break_the_glass
  - mcp__claude_ai_Carta_Preprod__welcome
  - mcp__claude_ai_Carta_Preprod__get_current_user
  - mcp__claude_ai_Carta_Preprod__call_tool
  - mcp__claude_ai_Carta_Preprod__read_tool
  - mcp__claude_ai_Carta_Preprod__list_accounts
  - mcp__claude_ai_Carta_Preprod__list_contexts
  - mcp__claude_ai_Carta_Preprod__set_context
  - mcp__claude_ai_Carta_Preprod__view_remote
  - mcp__claude_ai_Carta_Preprod__view_remote_panel
  - mcp__claude_ai_Carta_Preprod__break_the_glass
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__welcome
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__get_current_user
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__call_tool
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__read_tool
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__list_accounts
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__list_contexts
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__set_context
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__view_remote
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__view_remote_panel
  - mcp__1af3c326-9402-463c-ba5c-d62de59cf57b__break_the_glass
  - mcp__claude_ai_Carta_Demo__welcome
  - mcp__claude_ai_Carta_Demo__get_current_user
  - mcp__claude_ai_Carta_Demo__call_tool
  - mcp__claude_ai_Carta_Demo__read_tool
  - mcp__claude_ai_Carta_Demo__list_accounts
  - mcp__claude_ai_Carta_Demo__list_contexts
  - mcp__claude_ai_Carta_Demo__set_context
  - mcp__claude_ai_Carta_Demo__view_remote
  - mcp__claude_ai_Carta_Demo__view_remote_panel
  - mcp__claude_ai_Carta_Demo__break_the_glass
  - ToolSearch
  - mcp__Claude_Browser__preview_start
  - mcp__Claude_Browser__tabs_context
  - mcp__Claude_Browser__navigate
  - mcp__Claude_Browser__get_page_text
  - mcp__Claude_Browser__javascript_tool
  - mcp__remote-devices__Claude_Browser__preview_start
  - mcp__remote-devices__Claude_Browser__tabs_context
  - mcp__remote-devices__Claude_Browser__navigate
  - mcp__remote-devices__Claude_Browser__get_page_text
  - mcp__remote-devices__Claude_Browser__javascript_tool
  - enable__mcp__remote-devices__Claude_Browser
  - mcp__ccd_view__show_pane
  - Bash(uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-portco-financials-and-kpis/scripts/upload_helper.py *)
  - 'Bash(uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-portco-financials-and-kpis/scripts/upload_helper.py" *)'
  - Bash(uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-portco-financials-and-kpis/scripts/paste_to_doc.py *)
  - 'Bash(uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-portco-financials-and-kpis/scripts/paste_to_doc.py" *)'
  - Bash(test -f *)
  - Bash(cp * ~/mnt/outputs/)
  - Bash(sleep 30)
  - Skill(carta-investors:carta-portco-batch-router)
  - Skill(carta-investors:carta-investment-companion)
  - Skill(fi-integrations:financials-extraction-review)
  - AskUserQuestion
  - Read
  - Write(./financials-upload/scripts/**)
args:
  - name: file-path
    description: >
      Absolute path to a financial document, or a comma-separated list of paths (one per
      statement, or a single combined document, plus a board deck if there is one). All
      files must belong to the same corporation. If omitted, the skill asks for the path(s).
    required: false
  - name: corporation-id
    description: >
      Corporation ID of the owned entity — an `id` from the firm's portfolio_companies[]
      list, never an investment or entity-link id read from a Carta URL. If omitted,
      resolved from the filename and the corporation list.
    required: false
  - name: org-id
    description: >
      Integer carta-web Organization PK of the firm (the number in list_accounts'
      "organization_pk:<n>"). NOT the list_contexts firm_id, which is a UUID and will be
      rejected. If omitted, resolved via list_accounts.
    required: false
  - name: environment
    description: >
      The `environment` of the Carta server a handing skill read the firm on (its
      `get_current_user` answer), e.g. `sandbox`. With it, this skill uses the server for that
      environment, since an org-id names a different firm on another one. See
      references/mcp-server.md.
    required: false
  - name: session-id
    description: >
      UUID of an extraction session to review. Together with org-id it names the session
      directly, the same as a pasted organizations/<org_pk>/extraction-sessions/<id>
      reference.
    required: false
  - name: email
    description: >
      Router-only (`batch` route): `yes` or `no`, the user's email answer from
      carta-portco-batch-router's confirmation table. See references/batch-handoff.md.
    required: false
  - name: batch-file
    description: >
      Router-only (`batch` route): path to the JSON file carta-portco-batch-router wrote
      with this company's confirmed `files` and `decks`. See references/batch-handoff.md.
    required: false
---

<!-- carta:plugin-version -->
<carta-plugin>carta-investors:7.113.35</carta-plugin>

> **If this plugin's files can't be found:** a path that still shows an unreplaced `${…}` variable, or a "not found" when you read or run one of this skill's files, means the skill loaded before this session's computer link was ready. Invoke this skill once more with the Skill tool and use the paths that copy gives. If they're still unreplaced, tell the user Carta's plugin files aren't available in this session yet (link your computer, then ask again) and stop. Don't search the disk for them.

# Carta Portco Financials and KPIs

Carries one portfolio company's financials from a document into Carta: upload and extract,
then review and publish. Both halves resolve the same server, firm and company, so they are
one skill rather than two.

**Review happens in Carta's review page beside the chat.** Read the session once.
When the read includes `show_panel`, follow Gate 1 in `references/review.md` to check
the offer. For a valid offer read `${CLAUDE_PLUGIN_ROOT}/references/open-remote-panel.md`
(the plugin's own reference, do not search for it). Use `references/open-review-page.md`
only for the browser fallback. The reviewer edits and clicks Publish in Carta. This skill never
writes the figures. It confirms publication from a session read, then follows
[After a publish](references/review.md#after-a-publish--open-the-companys-page). This skill has no
local artifact, no save server and no in-chat review of its own.

**One exception: a reviewer who asks to review in Claude.** When the reviewer asks to review
a session in Claude, in chat or with the artifact, run Gate 0b of `references/review.md` as usual.
If the session is ready, follow Gate 1 through its panel step. Before opening a browser
or giving a link, hand over only when **all** of these hold.

- Gate 0b would go on to Gate 1 and Gate 1's panel step did not display the review.
- Gate 1's [wrong-company check](references/review.md#a-session-against-the-wrong-company) does not apply.
- Every `documents[]` entry has `document_status: "complete"`.
- `fi-integrations:financials-extraction-review` is listed and the Bash tool is available.

Use `Skill(fi-integrations:financials-extraction-review)` with these arguments, taking the
target type from Gate 0b's read:

`target-id=<entity_id> target-type=<entity_type> owner-id=<ORG_PK> owner-type=ORGANIZATION extraction-uuid=<comma-joined documents[].extraction_uuid>`

That skill reviews and commits the figures, then closes the session. Stop after the handover.
Otherwise Gate 0b and Gate 1 run as written. If only the plugin or Bash is missing, first
say the in-Claude review needs the fi-integrations plugin and Bash, then open Carta's review page as usual.

## Entry points

One slash command invokes this skill deterministically, without depending on this
description being matched:

- `/carta-investors:portco-financials-and-kpis-review <session>` — passes `review <session>`.

When the arguments start with `review`, that word is the route and the rest carries the
session reference. When they start with `batch`, `carta-portco-batch-router` is handing over
one company of a confirmed batch: read `references/upload.md` and `references/batch-handoff.md`
together with `mcp-server.md`, and follow the handoff. Anything else routes by the table
below.

## Without Bash, files go through Carta's upload picker

The upload route normally runs helper scripts with `uv run` (`references/upload.md`). Without
the Bash tool in this conversation (claude.ai chat, some Cowork setups), documents the user
has on their computer are uploaded through Carta's upload picker shown in the chat instead —
`references/upload.md` has the steps. Pasted figures cannot be: turning them into a file needs
Bash, so a paste gets one line: "I can't turn pasted figures into a document here — save them
as a file and attach it, or use Claude Code or Claude Desktop with Bash." Review needs no
Bash: `references/review.md` is one session read and opening the page. Gate 1 waits for publication
only with Bash and an eligible panel or browser page.

On an upload request, say so in one line up front: "I'll show Carta's upload picker for your
files." Saying so before doing anything else is the point; finding out at Step 3 after
several turns is the failure being avoided. When the request itself carries pasted figures,
give the paste line above in place of the picker line. Without Bash the skill never offers or
asks for a paste.

## Route the request

**A drop for more than one company is not this skill's to start.** Unless the arguments
start with `batch` — the router handing over one confirmed company, see [Entry
points](#entry-points), which never takes this handoff — before any MCP call on the upload
route, look at what the user handed over and said. If any of these holds, and
`carta-investors:carta-portco-batch-router` is listed in this session's skills, invoke
`Skill(carta-investors:carta-portco-batch-router)` with the dropped paths as its arguments
and end this run — no Gate 0, no matching, no upload. When it is not listed, say in one line
that this uploads one company's files at a time, ask which company to start with, and go on
with only that company's files; a `.zip` gets one line asking for its files unpacked instead:

- a `.zip` is among the files;
- the user asked for more than one company — "upload everything", "all our portcos",
  "the whole portfolio", "each company";
- the file names, or a summary given earlier in this conversation, already name more than
  one company.

When the router is listed, it sorts the files by company, has the user confirm them in one
table, and runs this skill once per company as a `batch` handoff; running this skill company by
company yourself then skips that confirmation, so never do it — not even when the user said "go
ahead". When it is not listed, each company is a run of its own: after one company's upload, the
next company the user names starts a new run.


| What the user needs | Read |
|---|---|
| Send a document — financial statements or a board deck — or pasted figures, for extraction | `references/upload.md` |
| Anything about an existing session — review, show, open, look at, publish, commit, dismiss, move to the company its documents belong to | `references/review.md`, `references/open-review-page.md` |
| Both, end to end — the default when a file arrives | `references/upload.md`, then `references/review.md` and `references/open-review-page.md` |

**Read every reference a row names in one tool block**, together with `mcp-server.md`
below. They are a reading list, not a sequence: none of them tells you which to read
next, so reading them one per turn spends three turns to learn what one turn holds.

A session reference of the form `organizations/<org_pk>/extraction-sessions/<id>` always
means review, never upload.

**If the request names no document and no session, and does not ask to review, open,
publish or dismiss one or to extract a file a company submitted, ask which of the two the user
wants before any MCP call.** A request that does ask, with no reference, is the review route:
`references/review.md` Gate 0 lists the sessions ready to review. So is an ask to extract a file
a company submitted to its data collection request ("extract the KPI workbook Meetly
submitted"), since Carta can open an extraction session for a submission's files. The menu
costs nothing and a round-trip costs seconds.

**Every blocking question here is asked at most twice per decision** — a second unanswered
ask means stop, not rephrase. The full contract is in [Blocking questions](#blocking-questions)
below; it governs the routing question above and every gate in the references.

**Entering mid-flow.** A request that names a gate or a step — "the reviewer published",
"Step 2a pasted figures" — is resuming, not starting. Read the reference that owns that
gate before answering, because the rules it must follow live there and nowhere else:

| Named | Owned by |
|---|---|
| Step 0, server detection | `references/mcp-server.md` |
| Steps 1–6, upload, paste, file types | `references/upload.md` |
| Company matching, firm or company naming | `references/entity-resolution.md` |
| Gate A, firm access | `SKILL.md` (this file) |
| Gate 0, the two ids | `references/review.md` |
| Gate 0b, the session read and its failures | `references/review.md` |
| Gate 1, opening the review page, the one line and the publish wait | `references/review.md`, `references/open-review-page.md` |
| Gate 2, the reviewer's next message | `references/review.md` |
| Dismissing a session | `references/review.md`, dismiss section |
| Moving a session to another company ("wrong company") | `references/review.md`, final section |

## Read first, always

`references/mcp-server.md` resolves `<SERVER>`. Nothing else runs until it has, and nothing
is asked: with no Carta server, the not-connected message is the first thing the user reads,
before any question about files, a company, a firm or the route.

`references/entity-resolution.md` covers the upload half: *resolving* which company a set
of files belongs to, which is a blocking user decision. The review half needs none of it —
the session read names the company and the page shows it.

## What reaches the user

The person running this is a fund-admin reviewer, not an operator of this pipeline.
Everything they see names companies, files, and statements in words they already use.
Never put any of this in a message or table:

- storage keys, document ids, extraction ids, or the organization pk
- field, argument, or enum names — `email_initiated_user`, `uploaded_file_pk`, `BS`
- MCP tool, view or command names, and bare HTTP status codes
- match scores, confidence numbers, or how a filename resolved to a company

All of it belongs in your reasoning and in the calls themselves. Translate before you
speak: `BS` is "Balance Sheet", `PL` is "Profit & Loss", `CFS` is "Cash Flow", `FIN` is
"Financial Document", `DECK` is "Board Deck", `KPI` is "KPI Spreadsheet". Report a failure as what the user can do
about it, not as the status code that produced it.

**One identifier is shown on purpose, in one message and nowhere else:** the session
reference, which carries the organization pk, in the post-upload handoff
(`references/upload.md` Step 6), only when no email is coming and the review is not opening
here — the user chose to come back later, or a wait for the extraction ended without opening
the review. It is their only route back to a running extraction.

Links the session read returns are printed as `references/review.md` § Links says.

## Gate A — firm access

Gate A runs the instant `ORG_PK` is known, before any other call on either route.
`firm_member` is checked per organization, so there is no earlier point: on the review
route `ORG_PK` arrives in the user's own input and the very next call tests it.

**Gate A adds no call.** It is *satisfied by* the first permission-gated read each route
already makes — review: Gate 0b's `financials__get__extraction-session`; upload:
Gate 0c's `financials__get__extraction-sessions`. Both are pure reads behind the same
permission, and both already sit ahead of all real work — review, before the page opens;
upload, before a byte leaves the machine. **Never add a separate probe call to satisfy
this gate.**

A `403` whose error names `break_the_glass_required` is Carta staff reaching a firm they
are not a member of, not a missing membership. Read
`${CLAUDE_PLUGIN_ROOT}/references/break-the-glass.md` (the plugin's own `references/`, not
this skill's; do not search for it) and follow it, then go on with the retried call's
result. Check this first.

Any other `403` on that call means the user is not a member of this firm in Carta. Say so in
words — name the firm if it is known, never the status code — and **hard stop**: do not
retry, do not re-ask for the organization, do not switch to the other route, do not fall
back to a different tool, and never answer the question from some other data source
instead.

A `401` means the connector's sign-in has lapsed, not that access is missing:
re-authenticate and retry the call once.

Gate A is about **membership**, and stays distinct from two failures that look like it:
`... is not enabled for this user` is a feature flag on an account that may well be a
member, and a `not_found` on the session read is a session that does not exist in this
firm. Route those to `references/review.md`'s Gate 0b failure table rather than reporting
them as an access problem.

The one check that runs even earlier than Gate A needs no organization and already
exists: on the upload route, `list_accounts` returning no investment-firm account means
this account has no firm access at all — stop there.

## Blocking questions

Both halves carry their own gating contract — `references/upload.md` and
`references/review.md` each open with the values their steps fill and read. The rules
governing a blocking question are the same in both:

- A blocking question **ends the turn**. Put no state-changing call in the same tool block.
- If no answer arrives, **stop and name the outstanding question.** Never substitute a
  value of your own, not even the option marked `← recommended`.
- **Ask at most twice.** A second unanswered ask means stop, not rephrase. The cap counts
  the decision, not the phrasings — splitting one question into smaller ones does not
  reset it.
- **Marking an option `← recommended` is a suggestion to the user, not a default** you may
  apply on their behalf.
- **Consent is an answer, not an absence of objection.** A fuzzy filename match, an
  argument passed at invocation, or the fact that the user
  invoked the skill at all — none of these answer anything.
  The one set of answers that arrives from outside this run is the batch router's: the user
  answered, in its table, every question `references/batch-handoff.md` lists as answered, so
  a `batch` handoff carries those answers in, and they stand
  wherever this skill lists where an answer may come from.

## Conventions that hold everywhere

**One session, one review, one publish — in the page.** The page shows every document's
statements merged into one review, projected against the firm's chart of accounts, and its
Publish writes the statements and any edited KPI readings together. Never write a session's
figures from this conversation as well: no commit, save or store command for a session
under review.

**Opening the review is the whole turn.** When the session is named — a pasted reference,
explicit `org-id`/`session-id`, or a resume, including of the session this conversation's
own upload created (`references/review.md` Gate 0, source 4) — the run is: resolve the two
ids, one session read, open the page, one line, then **wait for the publish** when Gate 1 allows
it, with no more words until it ends. The figures are in the page; anything you write in chat on that
turn is read after the reviewer already has them. `references/review.md` Gate 1 owns the
wait and what the one line carries.

**Publishing is confirmed by a read, never assumed.** The page's Publish does not reach
this conversation. A session read decides what to say: Gate 1's publish wait reads it on
a fixed cadence, and when that wait is over without a publish, one read on the reviewer's
next message. `references/review.md` Gate 2 maps each status to its line.

## Out of scope, stated once

Alias mapping is not here. Aliases are not exposed over MCP; the firm manages them in
Carta.

## Helper scripts

All three serve the upload half; the review half runs no scripts.

- [`scripts/upload_helper.py`](scripts/upload_helper.py) — uploads every named file to S3
  concurrently in one call, reading each presigned grant from the session transcript so no
  credential passes through your output. It refuses an upload address that is not https on
  Amazon S3 and any file type outside Step 2a's supported formats. It validates each grant locally before any bytes
  are sent, rather than surfacing a bad one as an opaque `403` after a full upload, and
  marks a `403` from a proxy blocking S3 as `cause: "network_blocked"`. It
  moves bytes only — statement types are not an input to S3, so pair its returned keys with
  the inferred types yourself when building `documents[]`. The transcript fast path is
  Claude Code-specific — `grants.py` locates
  `~/.claude/projects/<slug>/$CLAUDE_CODE_SESSION_ID.jsonl` — so on a host with no Claude
  Code transcript (Claude Desktop, Cowork) it raises and the helper returns
  `fallback: "manifest"`, which is Step 3b's documented fallback path and expected there,
  not a failure.
- [`scripts/grants.py`](scripts/grants.py) — the transcript reader behind that. Not called
  directly.
- [`scripts/paste_to_doc.py`](scripts/paste_to_doc.py) — writes text the user pasted into
  the chat to a PDF, one text line per pasted line, so the raw-data branch has a file to
  upload. It holds the paste **verbatim** and parses nothing: Carta's extractor classifies
  a document from its contents, so parsing the paste into a grid here would make this
  script's guess at the column layout the thing Carta extracts, and a wrong guess would be
  indistinguishable from the source document.

### Helper script paths

**Never run one of these scripts from a path you assembled yourself.**
`references/upload.md`'s "Locating the helper scripts" section is the only thing that
resolves one, and which path is correct depends on the host — read that section before any
`uv run`. It needs one value only this file can supply, because `${CLAUDE_PLUGIN_ROOT}` is
substituted here and never in a reference file or by the shell:

`${CLAUDE_PLUGIN_ROOT}`

That is the plugin root, not a script path. The scripts sit under
`skills/carta-portco-financials-and-kpis/scripts/` beneath it, and on a host where bash cannot reach the
plugin mount no path beneath it works at all — which is the case the locate section exists
to decide.
