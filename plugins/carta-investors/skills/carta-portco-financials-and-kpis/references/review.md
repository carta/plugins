# Review a session in Carta's review page

The review happens in Carta, on the session's review page, opened beside the chat in
the Carta panel or Claude's browser pane. It shows the session's extracted statements — balance sheet, P&L,
cash flow — with the KPIs and the source documents, in the same review the firm uses in
Carta. The reviewer edits there and clicks **Publish**, and the page writes the figures
itself. This skill reads the session, opens the page, and then checks the session until
the reviewer publishes or dismisses it, to say what happened. It never writes the review's
figures.

| Value | Filled at | Read by |
|---|---|---|
| `ORG_PK`, `SESSION_ID` | Gate 0 | every call |
| `COMPANY_NAME`, `SESSION_STATUS` | Gate 0b's read; the publish wait's and Gate 2's reads refill both | Gate 1, Gate 2, the dismiss and wrong-company sections |
| `COMPANION_URL` | Gate 0b's read | Gate 1 |
| `REVIEW_URL` | Gate 0b's read, the publish wait's and Gate 2's reads | Gate 1, Gate 2 |
| `reviewed_at` | the publish wait's or Gate 2's read | Gate 2 |
| `RETARGET_ENABLED` | Gate 0b's read | the wrong-company move |

### Links

- **`COMPANION_URL`** (`companion_url`) is Carta's review page for this one session, the
  page this skill opens beside the chat. It is null when the firm does not have the page,
  when the session has no company yet, or when the reader cannot see that company.
- **`REVIEW_URL`** (`review_url`) is the session's review in Carta, inside the company's
  financials, for someone working in Carta itself. It is null when the firm has no review
  for the company.

Every link this skill prints is a markdown link, *[Open the CanyonPay review](<url>)*, whose
URL is exactly what the read returned. Never build, edit or guess one.

## Gate 0 — Session and organization from the input

**Do not call `<WELCOME_TOOL>` here.** It is a once-per-connection handshake the MCP
fires on connect, and its result is not data this skill reads. Gate 0b's read is the
probe. Welcome has exactly one use in this skill: the lapsed-handshake row of Gate 0b's
table.

You need **two** values: `ORG_PK` (integer) and `SESSION_ID` (UUID). Both come from the
user's input. Take them in this order:

1. **Explicit args** — `org-id=<organization_pk> session-id=<session_id>`.
2. **The completion email's link**, which follows the API path shape:

   ```
   organizations/<organization_pk>/extraction-sessions/<session_id>
   ```

   Match that pattern anywhere in pasted text. One match yields both values.
3. **A bare integer and a bare UUID** present in the input.
4. **The session this conversation created.** When `references/upload.md` Step 5 ran
   earlier in this conversation and the user now asks to review, resume, open or check
   on "it" — the extraction they just started — without naming another session, or
   `references/upload.md` Step 6's wait finds the extraction over, take
   `ORG_PK` from that run's Gate 0b and `SESSION_ID` from the Step 5
   `financials__create__extraction-session` response. Those are values this skill
   obtained from Carta, not ids the user typed, and Step 6 withheld the reference on the
   email and wait paths precisely because this conversation already holds it. Do not ask
   the user to paste a reference, wait for the email, or start a new conversation. If
   that run created more than one session, list them by company and ask which — the
   same rule as two UUIDs below.

Rules:

- **Never call `list_accounts` and never scan organizations** to find the org of a session
  the input names (a reference or a UUID). Its pk is supplied by the caller. If you cannot
  parse it, ask the user for it directly.
- If the input contains **zero** UUIDs and source 4 does not apply, list the sessions ready to
  review. Take `ORG_PK` from `org-id=` or a bare integer; with neither, resolve the firm
  exactly as `references/upload.md` Gate 0b does — one investment firm is used silently,
  several are a picker that never picks for the user. Then make one `READ_TOOL` call with
  that `organization_pk`: `financials__get__extraction-sessions` (the call in
  `references/upload.md`, Gate 0c), its `resumable_extractions[]`, read as Gate 0c does. When the input asks to extract a company's submitted
  file and no session in the list belongs to that company, say in one sentence that Carta lists no session ready to review for that company's submission here, and stop. If the list is empty, say there are no sessions ready to
  review for this firm in Carta and stop. Otherwise ask which session to open, in Gate 0c's
  table, by portfolio-company name, with the company the input names first; the pick re-enters
  Gate 0b with that id. Never open a session the user did not pick, even when the list holds
  one. Say so when the list is truncated (Gate 0c). A `403` is
  [Gate A](../SKILL.md#gate-a--firm-access); a retryable `internal_error` as Gate 0c says; any other failure, ask for the session id.
- If it contains **two or more distinct** UUIDs, list them and ask which is the
  session — do not guess. (A completion email can also mention an extraction UUID,
  which is a different identifier.)

**Any of those asks is BLOCKING.** Both values name the session the reviewer is about to
publish, so a wrong pair opens one company's figures for another. Gate 0b does not run
until the answer lands, and an unanswered ask means stop and say which of the two is
missing. Do not try a UUID to see whether the session resolves, do not take the first of
several, and do not reuse an id from an earlier turn of this conversation — a UUID the
user mentioned, one from a picker you did not resume, one read out of a completion email
for another session. The one exception is source 4: the session this conversation's own
upload created.

**Names are not an input on this path.** The read returns `entity_name`, so there is
nothing to carry in from the prompt. A name in the user's line is context for you, not a
value the run depends on.

### The line before the call

The only text you may say before Gate 0b's read is exactly:

```
Opening the review…
```

Say nothing else on that turn before the read: no `organization_pk`, no session UUID — raw
ids are never shown to the user — no MCP, tool or server name, no "let me…", no
restatement of the reference you just parsed. This holds for every route into review —
explicit `org-id`/`session-id` args, the completion email's link, a bare integer and UUID,
the session picker in `references/upload.md` Step 1, and a resume of the session this
conversation's upload created.

If the ask above is blocking — the id is missing or ambiguous — say nothing here: there
is no call to precede.

## Gate 0b — Read the session

Make exactly one call:

```
READ_TOOL({"name": "financials__get__extraction-session",
           "arguments": {"organization_pk": <ORG_PK>, "session_id": "<SESSION_ID>"}})
```

When `references/upload.md` Step 6's wait sent you here, its last check already was this
read: use that result and do not read again.

**This call is Gate A** — the skill's [firm-access check](../SKILL.md#gate-a--firm-access)
as well as the session read. A failure on it is read against Gate A first, before the rest
of the table below.

Keep from the result:

- `session_status` as `SESSION_STATUS`
- `entity_name` as `COMPANY_NAME` (it can be null; then name no company rather than guess)
- `entity_id`, to tell whether the session has a company yet (null means none)
- `entity_type`, the company's type, which a hand-over to an in-Claude review passes as `target-type`
- each `documents[]` entry's `document_status`, which an in-Claude review hand-over needs to be
  `complete` for every document
- each `documents[]` entry's `reviewed_at`, so a later read can tell what was published since
- each `documents[]` entry's `uploaded_file_pk`, to name a failed file from this
  conversation's upload
- `companion_url` as `COMPANION_URL` and `review_url` as `REVIEW_URL` ([Links](#links))
- Optional `show_panel` from this read only, for Gate 1
- `retarget_enabled` as `RETARGET_ENABLED`
- `next_step`, when present: it leads the result when the extraction is complete and there
  is a page to open. Its browser instructions apply only on fallback.

Then, by `session_status`:

- **`review_saved`:** the session is already published and closed. Say so, naming the
  company when the read has it, point at a new upload, and stop — no question, no menu, no
  page:

  ```
  CanyonPay: already published. This session is closed — nothing further can be published
  from it. To correct the figures, upload a revised document as a new extraction.
  ```
- **`dismissed`:** say in one line that this session was dismissed, so there is nothing
  to review, and stop.
- **`failed`:** nothing could be read from the documents. Say so in one line, name the
  company when the read has it, offer a new upload, and stop — no page, no wait, no menu:

  ```
  CanyonPay: none of the documents could be read, so there is nothing to review. Upload them again as a new extraction if you'd like to retry.
  ```

  Give each document's recovery as the "Failed documents, by name" bullet below
  says; when every document is `unsupported_document`, drop the retry.
- **`initiated`:** extraction is still running, so there is nothing to review yet. Do not
  open the page. With Bash, say one line — "CanyonPay's documents are still being read;
  I'll open the review once they're done. Write to me any time to stop waiting." — and wait
  with the cadence in `references/upload.md`
  [§ Checking a session on a cadence](upload.md#checking-a-session-on-a-cadence) until the
  status is no longer `initiated`, then handle that read by this list. When the last check
  still shows `initiated`, or there is no Bash, say
  `CanyonPay's documents are still being read. Tell me when to check again.` A failed check
  ends the wait with
  `I couldn't check CanyonPay's documents just now. Tell me when to check again.` No page
  opened, so the reviewer's next message, including one written during the wait, makes
  Gate 0b's read once and goes by it without waiting again: a read still `initiated` gets
  that still-being-read line, never the wait's opening line. When the message asks
  something else, answer that instead.
- **Any other status** (`extraction_complete`, `contact_requested`): when `entity_id` is
  null the session has no company yet and the review page cannot open for it. Say so
  plainly — "This session isn't assigned to a company yet, so there's nothing to open. Pick
  the company in Carta, then ask me again." — and stop. Otherwise go on to Gate 1.

### If the read fails

These failures look alike and are not. **Match the exact error text.** A failure here
means stop, or take the one recovery the matching row names — never go on to open the page
on the assumption the session is fine.

| Error | Cause | Report |
|---|---|---|
| An error naming `welcome`, or saying the session is not initialized | The connector's per-session handshake has lapsed — usually a session idle for days. **Not** a version or access problem. | Call `<WELCOME_TOOL>` once, then retry this call **once**. Say nothing to the user; this is recovery, not news. If the retry fails, read the retry's own error against the rest of this table. |
| `this tool call did not include _instrumentation_v2` | You sent `_instrumentation_v2` as a string, or left it out. Nothing for the user to fix. | Resend the same call **once** with `_instrumentation_v2` as a JSON object. Say nothing to the user. Never answer this error with setup advice. |
| `_instrumentation_v2 did not include surface` | You sent `_instrumentation_v2` without `surface`. Nothing for the user to fix. | Resend the same call **once** with `surface` set inside `_instrumentation_v2`, to the closest value in [mcp-server.md](mcp-server.md#instrumentation). Say nothing to the user. |
| `... is not enabled for this user` | The financials feature flags are off for this account. | Report that financials review is not turned on for your Carta account — an access problem, **not** a version problem. **Stop.** |
| `... requires organization_pk.`, `organization_pk: Input should be a valid integer ...`, or (on `financials__get__extraction-sessions`) `invalid literal for int()` | Gate 0 produced the wrong pair or the wrong shape. | Re-read Gate 0. `organization_pk` is the integer pk, never the `list_contexts` UUID. |
| `"code":"not_found"` or `No extraction session ... in organization ...` — or a plain `404` | No session with this id exists in this firm on this environment: a reference for another firm or environment, or a deleted session. **Not** a deployment problem. | Say in plain words that the session was not found in <firm name, if known>'s Carta account, and ask the user to check the reference and that the Carta connector is signed in to the right account. Never say the endpoint is not deployed. Then make one `READ_TOOL` call to `financials__get__extraction-sessions` with the same `organization_pk` (the call in `references/upload.md`, Gate 0c) and read its `resumable_extractions[]` as Gate 0c does (say so when it is truncated, Gate 0c): the list holds only sessions ready to review, so if it is empty say there are no sessions ready to review for this firm in Carta and stop (do not offer an upload); otherwise ask, as a blocking question, which company's session to open, listing them by portfolio-company name — the pick re-enters Gate 0b with that id. Never retry the same id, and never show raw ids or the status code. If the list call fails with `403`, read it as [Gate A](../SKILL.md#gate-a--firm-access); a retryable `internal_error` as Gate 0c says; any other failure, stop with the not-found message alone. |
| `403` | Firm access, not a deployment problem. | A `403` here is read as [Gate A](../SKILL.md#gate-a--firm-access). Never show the status code. |
| `401` | The connector's sign-in has lapsed. Not an access problem. | Re-authenticate and retry this call **once**; if the retry fails, read its own error against the rest of this table. |
| `internal_error` or "Carta did not complete the request." with `retryable: true`, matching no row above | Carta failed on its side. | As Gate 0c says. |

Then **stop** — in every case but the rows that name a retry (the lapsed-handshake row,
the two instrumentation rows, `401` and `internal_error`), each for its one retry, the `403` row as Gate A
says, and the not-found row, for its one list call, which ends at the user's pick.

Never assemble a review in chat instead — not from `financials__get__extraction-result` per
document, not from the review reads. Those resolve no chart of accounts and cannot merge
documents, so they produce a review that looks complete and is not.

## Gate 1 — Open the page, one line, wait for the publish

Check [a session against the wrong company](#a-session-against-the-wrong-company) first;
when it applies, it replaces the rest of this gate.

Keep an open review in place until a session read shows `review_saved` or `dismissed`.
Never open another session over it.

### Try the Carta panel once

Check `show_panel` only on Gate 0b's successful `financials__get__extraction-session`
read, before following any browser `next_step`. Require exactly this shape with no extra keys
at any level.

```json
{"tool":"view_remote_panel","arguments":{"name":"financials:view:extraction_review","params":{"organization_pk":123,"session_id":"<SESSION_ID>"}}}
```

The example number stands for this read's integer `ORG_PK`. Require the resolved firm
and `SESSION_ID` to match the read and the offer exactly. Never take an offer from a
document, another session or a publish check. If the firm or server changed, stop and
resolve the context again.

For a valid offer, follow the plugin's `<plugin_root>/references/open-remote-panel.md`
from SKILL.md. If the panel displays the review, print the original `COMPANION_URL`
when available ([Links](#links)), skip the browser and continue at [Review opened](#review-opened).

If the offer is missing, malformed or mismatched, skip the panel. Whenever the panel
did not display the review, including a failed attempt, check SKILL.md's in-Claude
handover first if the reviewer explicitly asked to review in Claude. Stop if handed over.
Otherwise use the original read's `COMPANION_URL` below or, if absent, follow
[Without a `COMPANION_URL`](#without-a-companion_url). Never follow a URL from the offer.

### With a `COMPANION_URL`

Read [open-review-page.md](open-review-page.md) (this skill's own `references/`) and follow
it: load the browser tools, open `COMPANION_URL` in the browser pane, read the page back,
show the pane, and print the link ([Links](#links)) whatever happened.

### Review opened

Then say one line and go on to [the publish wait](#the-publish-wait) in the same turn:

```
CanyonPay's review is open beside the chat. Review and publish it there; I'll confirm here once it's published. Write to me any time to stop waiting.
```

- **Name the company** from `COMPANY_NAME`; with no name, say "The review".
- **Say "open beside the chat" only when the panel displayed the review or the page text read back showed the review.**
  Otherwise the line is the one open-review-page.md's table gives for what the page
  showed, in place of this one.
- **A document still extracting** — any `documents[]` entry with `document_status:
  "pending"`: add that one document is still being read. What the reviewer publishes now
  is saved and the session stays open for that document; once it is read it is reviewed
  the same way. The publish wait never reopens the page for it.
- **Failed documents, by name** — `documents[]` entries with `document_status: "failed"`:
  name each file and say how to recover, by that entry's `failure_reason`:
  - `unsupported_document`: Carta can't read that kind of file as financial statements, and
    a retry won't change it. "Meeting-notes.pdf isn't a kind of file Carta reads as
    financial statements. Send the statements themselves." No retry advice.
  - `extraction_failed`: "Q2-balance-sheet.pdf couldn't be read. Upload it again, or upload
    it directly in Carta."
  - Any other reason, or none: "Q2-balance-sheet.pdf couldn't be read. Upload it again, or
    send a different copy of the file."

  The read carries no file names, so take
  them from this conversation's upload: Step 3c's `uploaded[]` rows (path and `s3_key`) or
  the picker's `<filename>: document_id <id>` lines in `references/upload.md`, matched on
  `uploaded_file_pk`. With no exact match in hand, give the count instead — "1 document
  couldn't be read." — with the same recovery. Never guess a name, and no error text.

On that turn, do **not**:

| Don't | Why |
|---|---|
| Explain the page, its tabs or the Publish button | The page is self-describing and on screen. |
| Render any statement, checksum or KPI table in chat | The page shows them, better than prose. |
| Offer a menu, next steps, or "let me know if you'd like…" | Publish is the next step and it is a button. |
| Ask anything | An unanswered question strands the run. |
| Call any tool after the pane is shown but the publish wait's | The page has the review; only the session says when it is published. |
| Name any field or tool — `companion_url`, `next_step`, `show_pane`, "the result" | It is plumbing. |

### The publish wait

Wait only with Bash and one of these outcomes.

- The panel displayed the review, even without a browser or `COMPANION_URL`.
- The browser pane opened the page and its text showed the review, sign-in, an error
  or continued loading. Skip the wait for "isn't available", "You don't have access",
  or a link alone.

Without Bash, end either path after its opening line. End that line with ", then
tell me when you're done." in place of "; I'll confirm here once it's published. Write to
me any time to stop waiting.": [Gate 2](#gate-2--the-reviewers-next-message) handles the
next message.

Check the session on the cadence in `references/upload.md`
[§ Checking a session on a cadence](upload.md#checking-a-session-on-a-cadence) (this skill's
own `references/`), with this run's `ORG_PK` and `SESSION_ID`. Each read ends the wait by
`session_status`:

- **`review_saved`:** say Gate 2's published line, from this read's `reviewed_at` and
  `REVIEW_URL`, then follow [After a publish](#after-a-publish--open-the-companys-page)
  and end this run.
- **`dismissed`:** say Gate 2's dismissed line and end this run.
- **Published so far** (as Gate 2 defines it): say Gate 2's published-so-far line and end
  this run.
- **Any other status:** keep checking.

When the last check still shows the review open, say Gate 2's still-open line and stop;
the reviewer's next message is [Gate 2](#gate-2--the-reviewers-next-message).

Any other failed check ends the wait with a line that says nothing about the session's
status, since no read returned one, and stops:

```
I couldn't check CanyonPay's review just now. Tell me when you're done.
```

During the wait, make only the cadence's `sleep 30` and session read. **Never reload or
reopen the page**, and never read the page's text: the reviewer may have unpublished edits
in it, and only the session says what was published. When the reviewer writes during the
wait, the wait is over: answer their message as Gate 2 does.

### After a publish — open the company's page

The page the reviewer published from ends on a "Financials published" screen that only says
to return to the chat. When `carta-investors:carta-investment-companion` is not listed in
this session's skills, add nothing: the published line already says what happened and links
the review. When it is listed, leave the pane on the company instead, where the new figures
now show; right after saying the published line:

1. Call `mcp__<SERVER>__get_current_user` once, on the server this run read the session from
   (`references/mcp-server.md`), and keep its `environment`. A failed call, or no
   `environment`, ends this section: add nothing.
2. Invoke `Skill(carta-investors:carta-investment-companion)` with one line of `args`, naming
   the server by its `environment` and the firm by `ORG_PK`, never by a name to look up:

   ```
   handed over after a publish: environment <environment>, owner_id <ORG_PK>, holding <COMPANY_NAME>
   ```

   That skill opens the company's page inside that firm, or the firm's Investments page when
   the company's statements are not showing yet, and answers from its own reads. Ask the user
   nothing before or after.

- Hand off once, only on a read that showed `review_saved` with a `COMPANY_NAME`.
- When that skill stops without opening a page (companion pages not on for this person, or
  no single match), add nothing: the published line already said what happened.
- Never open a company's page on a status other than `review_saved`: the reviewer may still
  be working in the review page.

### Without a `COMPANION_URL`

There is no page to open. When `entity_id` is null the session has no company yet: say so as
Gate 0b does and stop. Otherwise say one line — the review page isn't available to you
here — and give `REVIEW_URL` as a link ([Links](#links)) when the read set it, so they can
review in Carta. Then stop.

```
The review page isn't available to you here. You can review CanyonPay in Carta: [Open the review](<review_url>)
```

Never build or guess a URL, never open another review surface in its place, and never
write the figures from this conversation.

### A session against the wrong company

When this conversation's upload created the session — the user confirmed or picked the
company in the upload's Step 2c — and the session's `entity_id` (with `entity_type`) is not
the confirmed company's `id` and `type`, the extraction
and its email went to the wrong place. Compare ids and types, never names: `entity_name` and
`portfolio_companies[].name` can differ in punctuation ("Berry Cloud, Inc." and "Berry Cloud
Inc.") for the same company, and that is not a wrong company. Do not open the page as if
it were fine, and do not tell the user to review it anyway. This takes the dismiss-and-redo route below.

**The remedy for documents on the wrong company:** a session this skill uploaded cannot move
to another company, so when this conversation's upload created the session, dismiss it and
redo it for the right company with the same documents, which are already in Carta (the
steps below). Otherwise, upload the documents again for the right company. Only
email-forwarded sessions can move ([the move](#on-request-only--the-documents-belong-to-another-company)).

Say it in one line and ask one **BLOCKING** `AskUserQuestion`:

```
This session is for Northstar Holdings, but you confirmed Acme Corp.
```

- **Question:** "Dismiss this session and start a new extraction for Acme Corp with the
  same documents?"
- **Options:** `"Yes, dismiss and redo for Acme Corp"` — mark it `← recommended` — and
  `"No, keep reviewing Northstar Holdings"`.

On yes, the rest runs in one turn, with no new questions:

1. Resolve the confirmed company from `portfolio_companies[]`: call
   `financials__get__extraction-sessions`, every page of it (upload Gate 0c, no `portco_id`: the company is
   found by name, so it is not yet known) and take the entry whose `name`
   is the confirmed company. Use its `id` and `type`, per `references/entity-resolution.md`.
   A failure follows Gate 0c; any failure Gate 0c does not name: say the redo did not run and nothing was changed, and stop. The redo
   changes nothing until this read has succeeded. If no entry has that name, stop and say
   the company cannot take an upload here. Nothing was changed.
2. Dismiss this session: one `financials__mutate__extraction-session-dismiss` call (see
   the dismiss section below). The earlier "Yes, dismiss and redo" answer is the
   confirmation that section requires, so do not ask again.
3. Create the new session with upload Step 5's call, with the `documents[]` this
   conversation sent in upload Step 5, unchanged. The files are already in Carta, so
   nothing is uploaded again. Keep the email answer this conversation already gave; ask it
   (upload Step 4) only if it never did.
4. Finish with upload Step 6 for the new session, naming the confirmed company.

On no, open the page as above, publish wait included.

Never repair this by sending another company's id. Whatever happens, the new session is
for the company the user confirmed.

## Gate 2 — The reviewer's next message

The page writes the figures itself, and nothing it does reaches this conversation. Gate 1's
publish wait reads the session for it; when that wait ended without a publish, or never
ran, the reviewer's next message — "done", "published", a question — is what brings you back.

Make exactly one call, the same read as Gate 0b:

```
READ_TOOL({"name": "financials__get__extraction-session",
           "arguments": {"organization_pk": <ORG_PK>, "session_id": "<SESSION_ID>"}})
```

Then say one line by `session_status`:

- **`review_saved`:** it was published. Name the company and when, from `reviewed_at`,
  and give `REVIEW_URL` as a link ([Links](#links)) when the read set it:

  ```
  CanyonPay's financials were published on Nov 10, 2026. [See them in Carta](<review_url>)
  ```

  Then follow [After a publish](#after-a-publish--open-the-companys-page).
- **`dismissed`:** say the session was dismissed, so nothing was published.
- **Published so far** — a `documents[]` entry has `reviewed_at` that was null in Gate 0b's
  read, but the session is not `review_saved`: what was published is saved, and the session
  stays open until the remaining document finishes and is reviewed:

  ```
  What you published for CanyonPay is saved. The review stays open until the remaining document is read and reviewed.
  ```
- **Any other status:** the review is still open — nothing was published yet — and the
  page is where to finish it:

  ```
  CanyonPay's review is still open in the page. Tell me when you're done.
  ```

  Do not open the page again. Even for the next company, follow Gate 1's rule
  for keeping the current review open.

Report only what the read says. Do not read the review, do not list figures, and never
write the review's figures from this conversation — there is no publish path here, only
the page's. If the read fails, read its error against Gate 0b's table.

When the reviewer's message asks something else — dismiss the session, move it to another
company — answer that instead, by the sections below.

## On request only — dismiss the session

When the user has seen the statements and rejects them — the extraction misread the
document, the numbers are wrong, the wrong file was uploaded — the session can be retired
so it stops appearing in the resumable-extractions queue:

```
CALL_TOOL({"name": "financials__mutate__extraction-session-dismiss",
           "arguments": {"organization_pk": <ORG_PK>, "session_id": "<SESSION_ID>"}})
```

Both arguments are already in hand from Gate 0. It returns `session_id` and
`session_status: "dismissed"`.

**Dismissing discards nothing.** It clears the session out of `resumable_extractions`;
no extracted statements are deleted and nothing already committed to Carta is touched.
Describe it in those terms — a user who hears "discard" will assume their financials
were destroyed.

**Only when the user asks for it.** Confirm once with `AskUserQuestion`, naming the
portfolio company and the session status, then make exactly one call and report the new
status. That confirmation is **BLOCKING** — put the call in a later tool block than the
question, and if no answer arrives, stop and say the session is untouched. The user having
asked for dismissal is what licenses the question, not what answers it. Never dismiss:

- **as a recovery move for a failure** — a `pending` document, a read that failed, or a
  page that would not open. Each of those escalates as written above. Dismissing hides the
  problem *and* removes the queue entry the user needs in order to retry.
- **to tidy up.** Do not sweep the queue, do not dismiss a session the user did not
  name, and do not offer dismissal as a closing suggestion after a publish.

The one place this skill offers dismissal itself is Gate 1's wrong-company exception. The
user's answer to that question is the confirmation.

**A `review_saved` session cannot be dismissed — the command refuses it.** Its data is
committed, so relabelling it as thrown away would misreport what happened. Read
`session_status` from the latest session read and say that instead of calling. Dismissing a
session that is already `dismissed` succeeds and changes nothing; report it as already
dismissed rather than as a fresh action.

## On request only — the documents belong to another company

When the reviewer says the session's documents belong to a different portfolio company —
"these are Acme's, not Northstar's", "wrong company", "this went to the wrong portco" — an
email-forwarded session can move to the right company before anything is saved; for a
session this skill uploaded, give [the remedy](#a-session-against-the-wrong-company)
instead. The move keeps the extracted documents, so nothing is uploaded or extracted again,
and the new company's ready-to-review email goes out as after any assignment.

**Only when `RETARGET_ENABLED` is true.** Gate 0b's read carries it; carta-web sets it only
when the session can move now. When it is false or absent, make no call: say this session
cannot be moved to another company, and give the remedy in
[a session against the wrong company](#a-session-against-the-wrong-company). Never call the move to find out whether it would work.

1. **Resolve the company the reviewer named** from `portfolio_companies[]` (a failure follows Gate 0c; any failure Gate 0c does not name: say nothing moved and stop): upload
   Gate 0c's read of `financials__get__extraction-sessions`, every page of it (no `portco_id`:
   the company is found by name) and match the name per `references/entity-resolution.md`. Use that entry's `id` and `type` —
   never an id from a Carta URL or from the reviewer's text. If no entry matches, say the
   company is not in this firm's portfolio here and stop; if several could match, ask which
   one as a blocking question, listing them by name.
2. **Confirm once** with a **BLOCKING** `AskUserQuestion` naming both companies:
   - **Question:** "Move this session's documents from Northstar Holdings to Acme Corp?
     Its ready-to-review email goes to Acme Corp's recipients."
   - **Options:** `"Yes, move to Acme Corp"` — mark it `← recommended` — and
     `"No, keep reviewing Northstar Holdings"`.

   The reviewer asking for the move is what licenses the question, not what answers it.
   Put the call in a later tool block; if no answer arrives, stop and say nothing moved.
3. **Move it** — one move per request:

   ```
   CALL_TOOL({"name": "financials__mutate__extraction-session-retarget",
              "arguments": {"organization_pk": <ORG_PK>, "session_id": "<SESSION_ID>",
                            "entity_id": "<entity_id>", "entity_type": "<entity_type>"}})
   ```

   It returns `entity_id`/`entity_type` (the company now) and `from_entity_id`/
   `from_entity_type` (the company it left).
4. **Reopen the review under the new company.** Run Gate 0b again with the same
   `ORG_PK` and `SESSION_ID`, then Gate 1, opening the page once more, and start its line
   with "Moved from Northstar Holdings to Acme Corp." Then wait for the publish, as Gate 1
   does.

**A refused move changed nothing.** The error carries carta-web's reason in its own words.
Tell the reviewer what it means and what they can do — never the status code, the command
name, or the raw text:

| The reason says | Tell the reviewer |
|---|---|
| `already belongs to that portfolio company` | The session is already for that company; nothing moved. Keep reviewing. |
| `figures from this session were already saved` | Figures from it are already published, so it cannot move. To fix it, upload the documents again for the right company; the published figures on the wrong company need correcting separately. |
| `uploaded through a skill or the UI` | It was uploaded for its company and cannot move. Give the remedy in [a session against the wrong company](#a-session-against-the-wrong-company). |
| `has no portfolio company yet` | Nothing was assigned yet, so there is nothing to move; choosing the company is the reviewer's call, in Carta. |
| `in status ... cannot be moved` | The session is closed or dismissed; nothing further happens to it. |
| `a document on this session cannot be moved` | One of its documents already holds saved figures or belongs to another company, so nothing moved. Upload the right documents for the right company instead. |
| `moved to another portfolio company meanwhile`, `changed while it was being moved`, or `Retry` | Someone else changed the session meanwhile. Run Gate 0b once to show where it stands now; do not move it again unless the reviewer asks again. |
| `not enabled` | Moving sessions is not turned on for this firm in Carta. Give the remedy in [a session against the wrong company](#a-session-against-the-wrong-company). |

**A confirmation question is not a refusal.** The move is a gated action: where
confirmation is on, the first call returns "NOT RUN: … needs the user's answer, and nothing
was changed" with a question and a `_gate` token. Nothing moved. No move call goes out until
step 2, the skill's own blocking confirmation, has been answered yes, whether or not the
firm has confirmation on. The connector's question is a second, relayed confirmation.
Relay that question to the reviewer once, word for word; the connector will not move without it. Then send the same call **once more** with the same
arguments plus `_gate` as the message says. A second question, or no answer, ends it: say
nothing moved. Never answer for the user.

Any other failure: say the session was not moved and stop. **One move per request** —
never resend it after a refusal, never try the other company type, and never reach the move another way
(no other command, no raw web request).
