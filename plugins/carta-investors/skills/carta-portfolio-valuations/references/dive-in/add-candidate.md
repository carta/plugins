# Portfolio Valuation — Add Candidate

Add a new scenario/version (a "candidate") to an **existing valuation
project**. Use this when the user wants to try a different scenario on a
valuation they already have — e.g. "create a Version 2" or "let me try
a different multiple on the Q2 valuation."

This is different from `create-val.md`, which creates a whole new project
(new valuation date, new project ID). Adding a candidate keeps the
parent project — same valuation date, same company — and creates a
sibling scenario inside it.

## Prerequisites

You need:
- `project_id` — the parent project the candidate belongs to.
- The parent project's name and valuation date (for user-facing
  confirmations like "on the **Q2 2026** valuation").
- The list of existing candidates on this project (only needed if the
  user wants to copy from a sibling).
- `targetId` — for opening its page in the dashboard MCP App.

These are already in conversation context from the orchestrator's
Step 2.5a — use them directly without re-asking. If the user hasn't selected a project yet, ask which
valuation row they want to add the candidate to.

---

## Step 1: Candidate Name

If the user already provided a name, use it. Otherwise, suggest a default
based on the existing candidates on this project:
- If the latest candidate is "Version 1", default to **"Version 2"**.
- If it's "Version 2", default to **"Version 3"**, and so on.
- If the existing candidates use a different naming pattern (e.g. "Base
  case", "Bull case"), don't try to guess — just ask.

Ask inline as plain text:

> **What would you like to name this scenario?**
> 1. **Use the default — {default name}**
> 2. **Pick a custom name** — follow up with a free-text prompt.

Wait for the reply. If the user picks the default, use {default name}; if
they pick a custom name, ask for the name as free text, then proceed to
Step 2.

## Step 2: Copy From a Sibling Candidate (if applicable)

If the project already has at least one candidate, ask inline as plain text:

> **Want to copy from an existing scenario on this valuation? This carries
> over inputs and settings.**
> 1. **Start fresh** — proceed to Step 3.
> 2. **Copy from a sibling scenario** — proceed to the picker below.

Wait for the reply, then route accordingly.

If they choose to copy, ask inline as plain text again:

> **Which scenario would you like to copy from?**

One option per existing candidate, labeled with its name and status (e.g.
"Version 1 — DRAFT"). If there are more than 5 candidates, present the 4
most recent plus a fifth "Show all" option that lists the remainder in a
plain markdown table, then re-asks the question inline with the full
list.

Wait for the reply, then proceed with the chosen sibling candidate.

If the project has only the one candidate that's already selected (or
zero candidates), skip this step.

## Step 3: Optional Seed Company Value

This step is **optional and not required** — most users will skip it. Ask
only if the user explicitly mentioned a starting value in their request
(e.g. "make a Version 2 starting from a 50M EV"). Otherwise, skip
silently and proceed to Step 4.

If a value is mentioned, capture its exact decimal value, cents included
(no currency symbol or commas). Do not invent a value or pull one from elsewhere.

## Step 4: Execute Creation

Call:

```json
call_tool({
  "name": "portfolio_valuations__create__candidate",
  "arguments": {
    "project_id": "<parent project_id>",
    "name": "<candidate name>",
    "copyFromCandidateId": "<sibling candidate_id>"    // omit if starting fresh
  }
})
```

Only include `copyFromCandidateId` if the user chose to copy.
`create:candidate` takes no company value; a value from Step 3 is saved
next, on a `STANDARD` candidate, once the Custom Value approach is on.

**Capture for handoff (internal)**: From the response, extract the new
`candidate_id`. The `project_id` is unchanged. Hold both in conversation
context — downstream references (set-approaches, gpc-analysis,
allocation, finalize) need them. Do not mention these IDs to the user.

Refresh the dashboard MCP App (`references/dashboard-view.md` **Refresh
it after a change**). If a seed value is saved below,
refresh it again once that save lands.

**If Step 3 captured a value**, first read what the new candidate holds,
before any write: `get:valuation` → `templateType` and
`companyValue.amount`, and the `get:approaches` weights (a copied candidate
inherits the sibling's; a fresh one has none). When `get:approaches` shows
`otherIndicationOfValue` with `isUsed: true`, also read `get:custom_value` →
`company_value`, since the save below overwrites it.

Seed only a `STANDARD` candidate. If `templateType` is `PWERM` or `HYBRID`
(a copy inherits its sibling's), make no write: say the version is created,
explain that a starting value on a probability-weighted valuation goes into
one of its scenarios, and offer to set it there with
`references/dive-in/pwerm.md` Step 4, using the captured value. If the read
fails or returns no `templateType`, make no write: say the template couldn't
be confirmed and offer to retry.

On a `STANDARD` candidate, read `references/dive-in/set-approaches.md` and set
**Custom Value** 100% on the new candidate: its Step 2 and Step 3 turn the
approach on, then its **Custom Value** step saves the Step 3 value rather
than asking for one. Custom Value must end as the only used approach: in the
same `mutate:approaches` call, set every other approach `get:approaches`
returned with `isUsed: true` to `"isUsed": false, "weight": 0`, with its
`id` and the two DLOM fields (set-approaches **Requirement 2**). Save the
captured value even when Custom Value was already at 100%. Come back here
for Step 5 once it is saved.

## Step 5: Success Messaging

Confirm the creation in plain language. Reference both the new candidate
name and the parent valuation so the user knows where it landed:

> "Your **{candidate name}** is created on the **{project name}**
> valuation."

If Step 4 saved a seed value, add one row per changed field (SKILL.md
**Writes — save, then show what was saved**): the approaches and the
company value, each previous value from the read in Step 4 and each new one
from the save responses. On a copied candidate:

> "Your **{candidate name}** is created on the **{project name}**
> valuation.
> Approaches — {previous mix, e.g. GPC 60% / M&A 40%} → Custom Value 100%
> Company value — {previous company value} → {saved company value}
> Say the word and I'll put the previous approaches and company value back."

Putting them back restores the approach weights with `mutate:approaches`
and, when the copied candidate already used Custom Value, its previous
`company_value` with `mutate:custom_value`.

On a fresh candidate there is nothing to put back, so leave out the last
line and show "—" as each previous value.

Step 4's refresh updated the dashboard MCP App, but a valuation page
shows one version, so the user is still reading the sibling it was
copied from. **When the view already has this valuation's page open,
open the new candidate — don't ask**: `open_company` then
`open_valuation` for that valuation, per SKILL.md **Page navigation →
Which page to open → Keep the view on the valuation it is showing**,
which holds the `get_open_page` check that decides it. Say nothing about
the move; Step 6 confirms what was created.

## Step 6: Continue with the new candidate

The new candidate is now the active candidate (`project_id` and
`candidate_id` in context) — every following flow and the Step 2.5c
checklist apply to it, not the sibling it was copied from. A copied
candidate inherits the sibling's inputs, so the checklist may already
show items done. Confirm what was created and return control.
