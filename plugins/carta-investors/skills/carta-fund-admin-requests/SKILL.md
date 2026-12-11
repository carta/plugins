---
name: carta-fund-admin-requests
model: sonnet
description: >-
  Tracks the GP's Carta Fund Admin requests, and sends one when the Carta Workhub can't open or the
  user attached files. Reads and answers Carta's replies. TRIGGER: "check on my request", "did Carta
  reply", "reply to Carta", "follow up on my request", and a request list or new request
  carta-workhub-build hands over because the Workhub couldn't open or files are attached. NOT FOR:
  sending a new request, "ask Carta to" or "have my fund admin team", or listing open requests when
  the Workhub opens (carta-workhub-build); plugin bugs or feature requests (fa:create:feedback);
  Carta data questions (carta-explore-data); capital call reminders to LPs (a Carta command);
  drafting capital calls or distributions (carta-workhub-build); reviewing or approving work the
  Workhub hosts, such as expense payments, financial packages, management fees or cash
  reconciliation (carta-workhub-build); cap table access requests (not Fund Admin work); fund
  closings and LP invites (carta-crm:fund-closings).
version: 1.0.0
allowed-tools:
  # Production
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__welcome
  - mcp__claude_ai_Carta__get_current_user
  - mcp__claude_ai_Carta__set_context
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__search_tools
  - mcp__claude_ai_Carta__skill_checkpoint
  - mcp__claude_ai_Carta__open_workhub
  # Carta-installer naming (lowercase)
  - mcp__carta_production__call_tool
  - mcp__carta_production__read_tool
  - mcp__carta_production__welcome
  - mcp__carta_production__get_current_user
  - mcp__carta_production__set_context
  - mcp__carta_production__list_contexts
  - mcp__carta_production__search_tools
  - mcp__carta_production__skill_checkpoint
  - mcp__carta_production__open_workhub
  # Local / legacy fallback
  - mcp__carta__call_tool
  - mcp__carta__read_tool
  - mcp__carta__welcome
  - mcp__carta__get_current_user
  - mcp__carta__set_context
  - mcp__carta__list_contexts
  - mcp__carta__search_tools
  - mcp__carta__skill_checkpoint
  - mcp__carta__open_workhub
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__welcome
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__get_current_user
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__set_context
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__search_tools
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__skill_checkpoint
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__open_workhub
  # Claude Desktop's browser pane, for the request's progress page
  - mcp__remote-devices__Claude_Browser__preview_start
  - mcp__remote-devices__Claude_Browser__navigate
  - mcp__remote-devices__Claude_Browser__tabs_context
  - mcp__Claude_Browser__preview_start
  - mcp__Claude_Browser__navigate
  - mcp__Claude_Browser__tabs_context
  - mcp__ccd_view__show_pane
  - enable__mcp__remote-devices__Claude_Browser
  - ToolSearch
  - AskUserQuestion
---

<!-- carta:plugin-version -->
<carta-plugin>carta-investors:7.104.12</carta-plugin>

<!-- Part of the official Carta AI Agent Plugin -->

# Your requests to Carta's Fund Admin team

A request opens a case your Carta Fund Admin team works async. This skill reads a request's
thread with Carta's replies and replies on one. It lists the user's requests (Flow 2) only when
the Workhub couldn't open and `carta-workhub-build` handed the list here: where the Workhub opens,
every request list is shown there. When the user asks about one request without naming it, find
it with Flow 2's reads and ask which one only when more than one matches; that is not a request
list.

New requests are sent from the Carta Workhub: `carta-workhub-build` opens it and files them
with its `send_request` app tool. This skill sends one (Flow 1) only when `carta-workhub-build`
hands it here: the Workhub couldn't open, or the user attached files, which Flow 1 uploads. It
never hands a send back.

**A capital call or distribution goes to `carta-workhub-build`**, which always opens the Workhub
and drafts it there. A capital call the Workhub draft can't do (a parallel entity capital call, for
example), or one the Workhub's `draft_capital_activity` tool refuses, goes to the Carta Fund Admin
team as a request, where Carta's Fund Admin agent picks it up: `carta-workhub-build` files it with
the Workhub's `send_request` app tool, and hands it here when the Workhub couldn't open or the
user attached files. Send it through Flow 1.

When a Carta result leads with `open_app`, do what it says before replying: it shows what the call
made in the Workhub.

## Commands

Names are verbatim. `<SERVER>` is whichever Carta MCP server this session has.

| Intent | Call |
|---|---|
| Send a new request | `call_tool({"name": "fa__create__fund-admin-message", "arguments": {"message": "<message>"}})` |
| Check that file upload is available | `search_tools({"query": "fa__create__document-content"})` |
| Upload a file the user attached | `call_tool({"name": "fa__create__document-content", "arguments": {"filename": "<file_name>", "content_base64": "<file_base64>"}})` |
| Read a request + Carta's replies | `read_tool({"name": "fa__list__workflow-message", "arguments": {"workflow_id": <workflow_id>}})` |
| Reply on an existing request | `call_tool({"name": "fa__create__workflow-message", "arguments": {"workflow_id": <workflow_id>, "message": "<message>"}})` |
| List the firm's requests | `read_tool({"name": "fa__list__firm-workflow", "arguments": {"workflow_templates": ["request-generic", "request-gp-interactive-agentic"], "statuses": ["active"]}})` |
| List tasks waiting on the user | `read_tool({"name": "fa__list__gp-workhub-active-task", "arguments": {"pending_actor": "customer"}})` |

None of these take a `firm_uuid` — they always act on the session's active firm.
`fa__create__fund-admin-message` returns `{"workflow_id": <id>}`, the case number.
Both send calls also take `"attachment_tokens": ["<token>"]`, the `token`s the
uploads returned, at most 15. Leave it out when nothing is attached.

---

## Gate 0 — session + access

1. Call `welcome`, then `get_current_user`.

   > **Checkpoint**: Once `welcome` succeeds, call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-fund-admin-requests", checkpoint_label="skill_started")` before proceeding. `<SERVER>` is the server you called `welcome` on above. If the tool is deferred, load it first with `ToolSearch(query: "select:mcp__<SERVER>__skill_checkpoint")`. If it is still unavailable, or any checkpoint call fails, carry on: checkpoints never stop a run. A run that has not recorded `skill_started` records no other checkpoint.

   Each run records each checkpoint at most once, and exactly one of `skill_finished` or `skill_failed`. A step reached again later in the same run (a case opened from the Flow 2 list, a reply after reading a thread, a refresh of the list, a redraft after **Edit first**) does not checkpoint again.

2. No Fund Admin access (`fund_admin_access` false) → surface verbatim and stop:

   > Sending work to a Carta Fund Admin team needs a Carta Fund Administration
   > subscription. I can't find one on your account. If your firm uses Carta Fund
   > Admin, reconnect Carta in **Settings → Connectors**; otherwise reach out to
   > your Carta account manager.

3. Command missing or erroring as unavailable → surface verbatim and stop:

   > Messaging your Carta Fund Admin team isn't enabled for this account yet.

   Do not retry. Do not suggest email or another channel. Do not open a ticket by
   some other route.

---

## Gate 1 — is this a hand-off or a question? [Hard gate]

Run this **before drafting anything.** It is the only such question on the path from
`carta-workhub-build`, which hands a prompt here before asking anything. A statement that something is wrong is not
the same as an instruction to fix it, and guessing is wrong in both directions: a
message the user never wanted sent, or a data answer when they wanted work done.

**Skip this gate** — the intent is explicit — when the message names the hand-off
("ask Carta to", "have my fund admin", "send this to", "can Carta do this") or
gives a direct instruction with an imperative verb and an object ("restate the
August accrual", "split the Q3 call", "re-paper the LPA").

**Fire this gate** when the message only reports a problem or states a need, with
no verb saying who acts. Signals: "looks wrong", "isn't right", "is off",
"doesn't tie", "we need X", "can you deal with X", "something's up with X".

Call `AskUserQuestion` — do **not** write the options as markdown text, because
markdown does not block execution and you will answer your own question:

**Question:** "Do you want me to look into this, or ask your Carta team to fix it?"

**Options:**
1. **Look into it** — pull the data and show you what's going on
2. **Ask Carta to fix it** — send it to your Fund Admin team as a request
3. **Both** — show you the data first, then send a request if you still want one

| User picks | Action |
|---|---|
| Look into it | Hand off to the matching domain skill. Send nothing. |
| Ask Carta to fix it | Proceed to Flow 1. |
| Both | Answer from data first, then return to Flow 1 and confirm before sending. |

> **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-fund-admin-requests", checkpoint_label="skill_finished")` when the user picks **Look into it**, as you hand off.

## Flow 1 — Send a request

**Never send an unconfirmed message.** It leaves Carta on the user's behalf, so
they see the exact text first, every time.

1. **Draft it.** Write the message yourself from what the user said. Include the
   fund or entity name, the period, each amount with its currency code read from the data (never
   assumed to be USD), and the outcome they want.
   Detail is what lets the team act without coming back to ask. Name each file the
   user attached and say what it is, so the team knows what to ask for if one does
   not attach.
2. **Check attachments**, only when the user attached files. Look up
   `fa__create__document-content` with `search_tools`. Upload is available only
   when it comes back first. Its help states the largest file it takes. Each file
   within that limit will be attached, up to 15 per message: the first 15 that fit.
   A file that is too large, every file past those 15, or any file when upload is
   not available, stays described in the message only: tell the user the team will
   ask for it.
3. **Confirm.** Call the `AskUserQuestion` **tool** with the drafted message
   quoted in full and the names of the files that will be attached (at most 15).
   Do not render the choices as a markdown list — a written list is not a gate,
   and the send must block on a real user turn:
   - **Send it** — send as drafted
   - **Edit first** — take their changes, redraft, confirm again
   - **Don't send** — stop, no message, no fallback
4. **Send** on approval. Upload first, right before the send, because an upload's
   token expires after about 30 minutes. Call `fa__create__document-content` once
   per file that will be attached and keep each result's `token`. Then send with
   those tokens, never more than 15, as `attachment_tokens`. A failed upload never
   holds the send: send without that file, and tell the user it did not attach and
   the team will ask for it.
5. **Open the progress page** when the result carries `companion_url`. Do what its
   `next_step` says: it opens the page beside the chat. If it does not open, for
   example because the browser pane is blocked, say so: the link as text in the
   report is then how the user opens it. Never build that URL yourself.
6. **Report:**

   > Sent to your Carta team — case **<workflow_id>**. You can follow its
   > progress at <companion_url>. They'll pick it up and reply here. I'll check for
   > a response whenever you ask.

   Leave out the progress sentence when there is no `companion_url`. Name only the
   files whose tokens were sent.

> **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-fund-admin-requests", checkpoint_label="skill_finished")` after the report in step 6, or when the user picks **Don't send**.

Never estimate a turnaround. Never say "within 24 hours" or similar — you do not
know the queue.

One call opens one case. Two unrelated asks are two calls, not one merged message.

---

## Flow 2 — What's open

1. List open requests with `fa__list__firm-workflow`. It returns one page at a
   time: pass `after` = the previous `next` until `has_next` is false. Its rows
   cover requests filed in Carta and through this assistant. Requests sent from
   this assistant can carry the type `request-gp-interactive-agentic` instead of
   `request-generic`, so always filter on both.
2. List tasks waiting on the user with `fa__list__gp-workhub-active-task`, paged
   the same way. Keep rows whose `workflow_template` is `request-generic` or
   `request-gp-interactive-agentic`; their `workflow_id`s are the requests that
   need the user.
3. For the **Completed** count, list `fa__list__firm-workflow` with
   `"statuses": ["complete", "canceled"]`, paged the same way, and count the rows
   across all pages. Skip it when the user only asked what is open.

`count` covers one page only. Build every group and count from all pages.

Group the requests into three:

| Group | Comes from | Status reads |
|---|---|---|
| **Tasks to complete** | `status` is `active` and its `workflow_id` is in step 2 | Ready for you |
| **In progress** | `status` is `active`, not in step 2 | Working |
| **Completed** | `status` is `complete` or `canceled` | Done / Canceled |

Age comes from `last_activity_at`, falling back to `created_at`.

Do not build a URL yourself. A row links out only through `_links.web_url`; a row
with an empty `url` has no page and no link.

**Track request.** When a row's `_links.kind` is `request_companion`, its
`_links.web_url` is the request's tracker page, where the user follows it in
Carta. Show it as `[Track request](<web_url>)` after the label, and leave the
label itself unlinked. The link can sit on the request's row from step 1 or on its
task from step 2; use whichever carries it. Never turn `request_companion_url`,
an in-app path, into a link yourself. A row with no such link shows none.

Render each group as its own table, `#` first so the user can open one by number:

| # | Request | Status | Age |
|---|---|---|---|
| 1 | [Split the Q3 capital call](<web_url>) | Ready for you | 2d |
| 2 | Restate the August accrual · [Track request](<web_url>) | Working | 1d |

`request-generic` and `request-gp-interactive-agentic` are DM workflows, so they
have **no subject**. Take the request label from `display_name` when it names a
real job; when it is empty or one of fund-admin's fallback names (`Request`,
`New request`, `Processing new request`, `Review request`, `Request completed`),
read the opening message with
`fa__list__workflow-message` — only for the rows you show.
Trim to one line. Link the label itself — never a separate "Open" or "View"
column. Show **Tasks to complete** first, then **In progress**; collapse
**Completed** to a count unless asked.

Close with:

```
Enter a number to open that case, or: [N] New request  [R] Refresh  [W] Open Workhub
```

**N** opens the Workhub with `open_workhub` and files the new request with its `send_request` app
tool, drafted as Flow 1 step 1 says; it uses Flow 1 when the Workhub doesn't open or the user
attached files.

**W** calls `open_workhub` (no params), which opens the user's Carta Workhub beside the chat:
these requests, with their threads, next to the rest of the firm's open work. If the call fails
or answers that it can't be shown here, say the Workhub didn't open; the links above still work.

> **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-fund-admin-requests", checkpoint_label="skill_finished")` after the closing line.

---

## Flow 3 — Read a request

`fa__list__workflow-message` returns the whole thread in one call, both
directions. `author.is_staff` marks what Carta wrote.

Render it as a conversation, oldest first — "You" and "Carta". Use `content_text`;
when it is empty fall back to `content_html` with the tags stripped.

**Never surface Carta's internal agent output.** No run logs, no agent or system
names, no internal metadata, no staff scratch notes. A staff message renders as
its client-facing text plus a link to review it in Carta, and nothing else. If a
message is entirely internal, omit it rather than paraphrasing it.

State plainly whether the ball is with Carta or the user, then:

```
1 - Reply to Carta   ← recommended
2 - Open in Carta
3 - Back to queue
```

**Back to queue** opens the Workhub with `open_workhub`, where the user's requests are listed;
when it doesn't open, it shows Flow 2's list in chat.


> **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-fund-admin-requests", checkpoint_label="skill_finished")` after the options.

## Flow 4 — Reply

Same confirmation as Flow 1, including the `AskUserQuestion` tool: draft, show the
exact text, get an explicit yes, then `fa__create__workflow-message` on the same
`workflow_id`. Read the thread first so the reply answers what was actually asked.
Files the user attached go with the reply exactly as in Flow 1: check upload, name
the files in the confirm, upload after the yes, and pass the tokens as
`attachment_tokens`. Confirm with:

> Reply sent on case **<workflow_id>**.

Name only the files whose tokens were sent.

Then offer **Back to queue**, as Flow 3 describes it.

> **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-fund-admin-requests", checkpoint_label="skill_finished")` after the confirmation.

---

## If something goes wrong

> **Checkpoint on every stop before this run has recorded `skill_finished`**, once this run has recorded `skill_started` and whether or not this table lists it: call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-fund-admin-requests", checkpoint_label="skill_failed", notes="<one-line reason>")` instead of `skill_finished`. If the call fails, stop as planned. That includes Gate 0's stops and a send that returns no `workflow_id`. `skill_finished` means the run reached an end this skill plans for: a report, an answer, a hand-off, or the user choosing **Don't send**. A stop that reached none of these is a failure, and counting it as finished makes failed runs look like fast successful ones. Rows that recover and continue (asking in Gate 1, stopping to call `AskUserQuestion` after a written list, setting the firm and retrying once, asking to confirm a case number, describing a file that can't be attached) do not checkpoint. Only Gate 0's `welcome` and `get_current_user` calls come before `skill_started`, because the Carta server takes `welcome` first; a stop there records nothing.

| Situation | Response |
|---|---|
| Message only reports a problem, names no actor | Gate 1 — ask before drafting; never assume a hand-off |
| You wrote the confirm options as markdown instead of calling `AskUserQuestion` | Stop and call the tool. A written list does not block the send |
| No Fund Admin subscription | Gate 0 message; stop |
| Messaging not enabled for the account | Gate 0 message; stop — no retry, no other channel |
| No active firm in the session | Call `list_contexts`, then `set_context`; retry once |
| A send (`fa__create__fund-admin-message`, or the Workhub's `send_request` from **N**) errors or returns no case | Say the request may not have been created and to check the Workhub or their Carta team before resending — do **not** resend automatically or fall back to Flow 1, it would open a second case |
| `workflow_id` not found | Wrong case number — ask them to confirm it |
| A file can't be attached: upload not available, file too large, more than 15 files, or the upload failed | Describe the document in the message and say the team will ask for it. Never hold the send for it |
| User is reporting a plugin bug or asking for a plugin feature | Not a Fund Admin request — call `fa:create:feedback` directly, then call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-fund-admin-requests", checkpoint_label="skill_finished")` |
