# Resolve and name the firm and the company

Two different jobs that read the same data. **Resolving** decides which company a set
of files belongs to and is a blocking user decision — the upload flow needs it.
**Naming** turns ids already in hand into text a reviewer can read — the review flow
needs it. Both read `portfolio_companies[]` from
`financials__get__extraction-sessions`, which maps `id` → `name`.

---

## Resolving the company for an upload


**BLOCKING.** `ENTITY_ID` and `ENTITY_TYPE` come from an answer, never from the match
score. A high-confidence match still needs the one-click confirmation below, and Step 3c
does not run until it lands.

**`ENTITY_ID` and `ENTITY_TYPE` are always one `portfolio_companies[]` entry from this run's
Gate 0c call — its `id` and its `type`, together.** No other id identifies a company to the
extraction session, even one that looks like it names the same company:

- a number or uuid in a Carta URL the user pasted — `…/portfolio/investment/<n>/…`,
  `…/issuer-entity-link/<uuid>/…`. An investment id or an issuer entity link is a different
  id space from a corporation id, and the session accepts neither.
- an id another tool or skill returned — holdings, tearsheets, the portfolio list, a
  valuation.
- a `type` you wrote yourself — see [Entity guardrails](#entity-guardrails) below for the
  only values.

A company the user already named — in a URL, in an earlier turn, in another skill's
output — is a hint to score below, not a resolution. **Gate 0c still runs**, and the
confirmation still runs against the entry it returns.

**A URL and a filename that point at different companies is the disagreeing case**, not a
tie for you to break. Say both — "The link is for Northstar Holdings, but the file name matches
Acme Corp." — and ask which, with those two entries as the options. Neither the link
nor the file name wins by default.

For each file in the batch, apply the same fuzzy match: case-fold the filename stem,
strip year/quarter/statement-type tokens, score each company in `portfolio_companies[]`
(from Gate 0c) by token overlap with the remaining tokens.

The score is scratch work. It ranks candidates for you and then goes no further — it is
not shown, not quoted, and not rounded into a sentence, in this step or anywhere else.

**A file from 2a-i has no company in its name, so score its text instead.** Case-fold the
first ten lines of what the user pasted and score `portfolio_companies[]` by token overlap
against those — a statement almost always names its company in a heading. If nothing scores
clearly, go straight to the four-candidate picker below. Never score the generated filename:
`pasted-financials-<date>` overlaps every company equally badly, so it would hand you a
top match built entirely out of the name this skill just made up.

**If all files score highest for the same corporation:** proceed with one-click
confirmation, and ask it as a **two-question** `AskUserQuestion` call: the corporation
confirmation, plus the email ask. One call, two question objects, one round trip. When
Step 2b found a possible deck, the deck question below is a third question object in that
same call — still one round trip.

**Question 1 — the confirmation.** Ask it in exactly this shape, filling the document name
and the company name and adding nothing else:

```
Crazy Lemon.xlsx matches Crazy Lemons, Inc. Please confirm the upload and company.
```

- `AskUserQuestion`: `"<document name> matches <Company Name>. Please confirm the upload and company."`
- With more than one file, list the filenames one per line above the question and open it
  with "These documents match <Company Name>." — same closing sentence.
- For a file from 2a-i, name the paste rather than the generated filename, which is one this
  skill invented and tells the user nothing about what they are confirming:
  `"The figures you pasted match <Company Name>. Please confirm the upload and company."`
  In a batch that mixes the two, `the figures you pasted` is one of the lines in the list.
- Options: `"Yes, that's correct"`, `"No, pick a different company"`

**Question 2 — the email ask.** `references/upload.md`'s Step 4 carries the same wording
and the rules on what does *not* answer it:

- **Question:** "Extraction takes a few minutes. Would you like to wait here and review it
  when it's done, get an email when it's ready, or come back to this session later?"
- **Options:**
  - `"Wait here — open the review when it's done"`
  - `"Yes — email me a link when it's ready"` — mark this one `← recommended`
  - `"No — I'll come back to this session later"`
- Without Bash, ask the two-option form in [upload.md](upload.md#without-bash) instead.
- Capture the answer as `email_initiated_user` boolean and `WAIT_FOR_EXTRACTION`, per
  `references/upload.md` Step 4's mapping table.

The email is recommended because it frees the conversation and still arrives on its own.
Waiting holds this conversation until extraction finishes; coming back later relies on the
reference Step 6 hands over. With Bash, all three are real choices, not dead ends.

**Question 3 — the deck question, only when Step 2b found a possible deck.** One question
object for every possible deck in the batch, never one per file. Its shape depends on how
many there are, because a question needs at least two options:

- **One possible deck:**
  - **Question:** "Is `<file>` a board deck or investor update?"
  - **multiSelect:** false
  - **Options:** `"Yes — it's a board deck or investor update"`, `"No — it's financial statements"`
- **Two to four possible decks:**
  - **Question:** "Which of these are board decks or investor updates? Anything you leave
    unticked is read as financial statements."
  - **multiSelect:** true
  - **Options:** each possible deck's filename.
- A "Yes" or a ticked file is `DECK`. A "No", an unticked file, or an answer that ticks
  nothing or says none of them is `FIN`. A batch with no possible deck has no question 3.

**Nothing else goes in question 1's text.** It names the document, names the company, and
asks. Four additions to reject, because each reads as helpful context and is not:

- **How the match was made** — "scores highest for", "closest match", "fuzzy-matched to",
  a percentage, or the tokens that overlapped. The user is confirming a company, not
  auditing a matcher, and a score invites them to trust or distrust a number that means
  nothing outside this step.
- **The file's extension or format** — "the file is .xlsx (not .pdf)". Step 2a already
  settled that every supported format is a peer; raising it here re-opens a question the
  user never asked and implies the upload is second-best.
- **The statement type** — `FIN`, "Financial Document", "Balance Sheet". Step 2b already
  showed the assignments and did not block on them. Repeating them here bundles two
  decisions into one confirmation, so a user who wants to fix a type has to reject the
  company to say so. A possible deck is asked in question 3, never in question 1's text.
- **What happens next** — "then I'll create the extraction session", "then I'll upload the
  files". Naming the upload or session mechanics inside the confirmation text is the same
  mistake as the three above: it bundles a fact the user does not need into a question that
  is only about the company. The email ask and the deck question are the only legitimate
  companions here, and they earn that by being sibling question objects in the same call —
  never a clause folded into question 1's text.

**The rejection branch does not re-ask the email question.** When the user answers
"No, pick a different company", the four-candidate picker below asks the **company
only**. The email answer was already captured on the first call — re-asking it reads as
not having listened, and the picker's option slots are already capped at four with nothing
to spare for a question that has been answered. The deck question is not re-asked
either.

**With no clear match, the picker carries the deck question.** When the first ask is the
four-candidate picker rather than the one-click confirmation, question 3 rides beside the
picker in the same call, exactly as it rides beside the confirmation.

**The disagreeing-files STOP branch is unaffected.** It still stops, and nothing is
asked — not the corporation question, not the email question, not the deck question.

**The two-ask cap.** Company resolution gets at most two asks: the first confirmation or
four-candidate picker, then one re-ask. A name typed into the picker answers an ask; it
does not open a third. Once both asks are spent with nothing resolved, show the
[Can't upload yet message](#cant-upload-yet-message) and end the turn. The turn never ends
with a free-form "why I stopped" report.

**If any file's top match disagrees with the majority:** nothing is asked and nothing is
uploaded. Show the Can't upload yet message with the disagreeing files as problem 1.

### Can't upload yet message

One message covers every case where nothing can be uploaded, so the mixed-companies stop
and the unresolved-company stop read the same way:

```
Can't upload yet — <N> thing(s) to fix:

  1. These files name two different companies:
       <file>  → <company>
       <file>  → <company>
     One upload = one company.

  2. <Company> isn't in <Firm>'s portfolio.

To continue: upload one company's files, and pick a
company from the list when asked.
To upload every company's files at once instead, run
/carta-investors:portco-batch-upload with them.
```

- Include each item only when it applies, number the items that apply from 1, and make the
  count match the list: "1 thing to fix" for a single problem.
- Every company missing from the portfolio goes in item 2, on one line: "BetaHex, Inc. and
  Antioch Systems aren't in Krakatoa Ventures's portfolio." One cause is one thing to fix,
  however many companies it names.
- The batch line follows only item 1, files naming different companies.
- The "To continue" line covers only the fixes that apply. A single company missing from the
  portfolio gets only "pick a company from the list when asked"; a mixed batch that is
  otherwise fine gets only "upload one company's files".
- Name the file and the company it matched or is headed with, and stop there. No scores —
  what the user needs is which file belongs elsewhere, not how close the runner-up was.
- If the only problem is that the company is not in the firm and an ask remains, re-ask with
  the four-candidate picker below instead of showing the message; that picker is the "pick
  a company from the list when asked" step. Show the message once the asks are spent.

**Only those two problems belong in it:** files that name different companies, and a
company that is not in the firm's portfolio. Leave out figure tie-outs and reconciliation,
statement figures, earlier or resumable sessions, and any note that the firm was correct.
Checking figures belongs to the extractor and the review screen, and a non-blocking item
next to the blocking ones hides what the user must fix.

Do NOT auto-assign the disagreeing file to the majority match. Stopping means stopping —
no `upload-url`, no `push`, no `create__document`, no `create__extraction-session`. Three
workarounds to reject explicitly, because each one looks locally reasonable:

- **Splitting the batch into one session per company.** The user asked for one upload; two
  sessions is a different operation with different review consequences. Make them ask.
  A drop for every company at once is routed before this step: see [Route the
  request](../SKILL.md#route-the-request).
- **Uploading the majority-match files now and setting the odd one aside.** A partial
  upload the user did not sanction is worse than no upload — they have to work out what
  landed before they can retry.
- **Picking the company yourself from the picker** to break the tie. The picker is for
  *no* clear match, not for a contested one.

**When the user hands the choice back** ("figure it out from the docs", "you pick"), that
is permission to look, not a company name. Read only each document's heading (its first
lines or title) for the company name, never the figures, and score that against
`portfolio_companies[]` the way the 2a-i paste rule scores pasted text. If all files clearly
match one entry, go to the one-click confirmation. If the documents name different
companies, show the Can't upload yet message. If they agree on a company that is not in
`portfolio_companies[]`, the cap decides: re-ask with the picker while an ask remains,
otherwise show the message. Either way, the company the heading names is what each
file → company line shows (`Antioch_PL_2025.xlsx  → BetaHex, Inc.`). Never pick the
company yourself.

**If no clear match or user picks "No":** ask which company, offering the **four
best-scoring candidates** and nothing more.

`portfolio_companies[]` is a firm's whole portfolio — often dozens of entries, sometimes
a hundred. One option per entry cannot be asked: `AskUserQuestion` renders at most four,
and a hundred-row table is not a picker either, it is a document. So the score earns its
one visible use here — ranking the shortlist — while still never being shown.

- `AskUserQuestion`: "Which company are these documents for? If it's not listed, reply
  with the company name."
- **Options:** the four highest-scoring entries by name, and nothing else.
- When the user rejected a one-click confirmation, the company they just declined is
  **not** among them: offer the next four down. Re-offering a rejected match as the
  first option reads as not having listened.

**Do not spend an option on an escape hatch.** `AskUserQuestion` always renders a
free-text choice of its own, so an added `"None of these"` or `"Let me type it"` costs a
candidate slot to duplicate a control the user already has — and it strands them, because
picking it answers nothing and the next ask would run past this step's cap.

That is about *duplicated* controls, not about every non-candidate option. Step 1's
`"Start new extraction"` keeps its slot: it is a distinct action with its own branch, not
a restatement of the free-text field, and nothing the user could type would reach it.

**Resolve a typed name against `portfolio_companies[]`, case-insensitively.** No match is
a question, not a guess: say the name is not in this firm's portfolio and ask again. A
substring matching several entries is also a question — list those and ask which. Do not
fall back to the top-scoring candidate because the typed name was close to it; the user
typed instead of picking precisely because the ranking was wrong.

The confirmation and this picker are the same BLOCKING decision, so they share its
[two-ask cap](#resolving-the-company-for-an-upload). A name typed into the picker is that
second ask **answered**, not a third ask — resolving it is the rest of this step, not a
new question.

> Company names are **not** unique — the same name can appear more than once with
> different `id`s (e.g. two `ArcaneRover Pro Forma` entries). When the shortlist contains
> duplicate names, disambiguate before proceeding rather than taking the first match:
> append a distinguishing detail (the `type`, or the `id`) to those options only.

Capture the chosen entry's `id` as `ENTITY_ID` and its `type` as `ENTITY_TYPE`. Take
`ENTITY_TYPE` from the entry itself — do **not** hardcode `CORPORATION`; the list also
returns `FA_ISSUER`.

### Entity guardrails

`ENTITY_TYPE` is **exactly one of `CORPORATION` or `FA_ISSUER`**, copied
verbatim from that entry's `type` — upper case, no translation. There is no `portco`,
`portfolio_company`, `company`, `investment` or lower-case `corporation` entity type.
The `portco_id` / `portco_name` field names in `resumable_extractions[]`, the skill's
name, the word the user typed and the path of a Carta URL are all vocabulary, not
values. If the chosen entry's `type` is anything else, stop and say the company could
not be resolved; do not map it to the nearest allowed value.

`ENTITY_ID` is that same entry's `id`, verbatim. A Carta URL or id in the prompt — for
example `.../portfolio/investment/<n>/...` — names an investment or a page, not the
entity: treat it as a hint for the match, like a filename, and still resolve and confirm
the company from `portfolio_companies[]`. Never pass an id from a URL as `ENTITY_ID`,
and never pair an `id` from one entry with the `type` of another.


---

## Naming the firm and the company for display

Every report on the upload route names both entities: `<FIRM_NAME> — <COMPANY_NAME>`.
Someone sending a quarter of figures is entitled to see whose books they go to, and a bare
`Organization 1 / Corporation 4271` does not tell them.

**On the review path there is nothing to resolve here.** `references/review.md` names the
company from its session read and makes no call for it.

Never reach for `LIST_ACCOUNTS` or `financials__get__extraction-sessions` to name an
entity on this path — both return an organization's whole account list to yield one
name, and on a staff account the slice need not contain the organization at all.
Do not use a `carta` CLI command for it either: the one that would name the firm is
staff-only and resolves nothing for a customer. Never hand the user a command to run.

A name the user typed in their prompt is context for you, not a value to pass or
verify.

The `review_saved` guard lives on the review path: `references/review.md`, Gate 0b, owns
the stop.

**This section is for the upload half only.** Resolving *which company* a set of files
belongs to is the job above; an entity already identified by id needs no naming work.

