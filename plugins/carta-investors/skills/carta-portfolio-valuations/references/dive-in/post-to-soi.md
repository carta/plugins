# Portfolio Valuation — Post to SOI

Post a valuation to the Schedule of Investments (SOI) of the funds that
hold the company: the same post as **Post to SOI** on the valuation's
page. Posting doesn't finalize. An In review valuation posts and stays In
review, and a Final one posts as it is.

Steps 0–3 check the valuation can post, move a Draft to In review, and
match each holding to the Fund Admin asset class it posts to. Steps 4–7
draft the post, show the user what it changes, and publish it on their
yes.

## The only way to the SOI

A portfolio valuation reaches the SOI only through Step 7's publish
(`portfolio_valuations:mutate:publish_valuation_event`). Never post or
mark it with `fa:create:firm-asset-group-valuation`,
`fa:mutate:investments`, `fa:mutate:approve-valuation-event` or a journal
(`fa:create:journal`, `fa:mutate:journal`), and don't search for another
way: those writes skip the valuation's checks (`soiPostBlockedReason`)
and its posted tag.

This holds after a refusal too. When a step here stops the post (a
closed period, a company not linked to the general ledger, a 403), say
nothing was posted and why, and stop. A stop means stop.

## Prerequisites

From the orchestrator (Step 2.5a):
- `valuation_id`, `project_id`, `candidate_id`.
- The `list:projects` response for the company: Step 0 names a live
  sibling version from it.
- The `get:valuation` response: Steps 3 and 5 show amounts in its
  `currencyCode`.
- The company name, valuation date and candidate name, for messaging.

If any are missing, ask the user to pick a valuation first.

---

## Step 0: Can this valuation post from here? (silent)

Call `get:configuration` once, at the start of the post (SKILL.md § When
to call `get:configuration`). Never call it again in the same post, even
after a later step fails, except once after a 404 (**Read the setup
again**):

```json
read_tool({"name": "portfolio_valuations__get__configuration",
           "arguments": {"valuation_id": <valuation_id>}})
```

When the post starts from a yes to SKILL.md Step 2.5d's offer, that
offer's response is this read: don't call it again. When the user asked
for the post outright, Step 2.5d makes no call, so this is the one read.

Hold `firmUuid`, `corporationUuid` and `valuationDate` for the later
steps. Then take the first row that matches, top to bottom:

| The response says | Do |
|---|---|
| `soiPostingThroughMcpEnabled` is not `true` | **0A**. Stop here. |
| `firmUuid` or `corporationUuid` is null | **0A**. Stop here. |
| `soiPostBlockedReason` is `ANOTHER_VERSION_LIVE` | **0B**. Stop here. |
| `soiPostBlockedReason` is `NOT_ALLOCATED` | **0C**. Stop here. |
| `soiPostBlockedReason` is `DRAFT` | Step 1. |
| `soiPostBlockedReason` is null | Step 2. The valuation is In review or Final and posts as it is. |
| any other `soiPostBlockedReason` | **0D**. Stop here. |

Read the reason, not `candidateStatus`: Carta checks every other reason
first, so `DRAFT` means moving the version to In review is all that is
left.

A stop changes nothing. Make no `mutate:candidate` call and none of the
later steps' calls.

Tell the user only the message for the row: never the field names, the
reason codes or the step letters.

### 0A. Posting from here is off

> "I can't post **{company name}**'s **{valuation date}** valuation to
> the SOI from here. Use **Post to SOI** on the valuation's page in
> Carta."

Then offer to take them there (SKILL.md **Page navigation → After an
action, offer instead of moving**) and return control.

### 0B. Another version is live

A project has one live version: the one In review, or the one posted to
the SOI. Name it from the `list:projects` response: the project's other
candidate whose `status` is `IN_REVIEW` or that has a `postedToSoiAt`.

> "**{live candidate name}** is the live version of **{company name}**'s
> **{valuation date}** valuation, so **{candidate name}** can't leave
> Draft or post to the SOI. Only one version can be live at a time."

If no other candidate matches, say "Another version of this valuation is
live" in place of the name. Then return control.

### 0C. Not allocated yet

> "**{candidate name}** can't post to the SOI yet: its company value
> isn't allocated to the holdings. Allocate every scenario first."

Ask:

> **What would you like to do?**
> 1. **Run allocation now** — read `references/dive-in/allocation.md`
>    inline and follow.
> 2. **Cancel** — return control.

Wait for the reply, then follow the selected option. Asking to post again
after the allocation starts a new post, at Step 0.

### 0D. Anything else blocks the post

Say why in plain words, without the code, then return control:

| `soiPostBlockedReason` | Say |
|---|---|
| `ARCHIVED` | "Archived versions can't be posted to the SOI." |
| `MIGRATED_FROM_ASC820` | "SOI posting isn't available for valuations migrated from ASC 820." |
| `DEAL_GROUP_ROOT_ONLY` | "In a deal group, only the starting company's multi-entity waterfall valuation can be posted to the SOI." |
| `NO_FUND_ADMIN_FUND_HOLDING` | "None of your Fund Admin funds holds this company, so there's nothing to post to the SOI." |
| `SOI_POSTING_NOT_ENABLED`, `NO_FUND_ADMIN_ISSUER`, `MULTIPLE_FUND_ADMIN_ISSUERS`, `COMPANIES_SHARE_FUND_ADMIN_ISSUER`, or a reason not listed here | "There's a possible data discrepancy in Fund Admin that stops this valuation from posting to your SOI. Contact your Carta Fund Admin team to review your SOI." |

## Step 1: Move the Draft to In review

A Draft can't post (Step 0 sent only a Draft here). Move it to In review,
the status that posts and stays editable. This is the post the user asked
for, so don't ask first (SKILL.md **Writes**):

```json
call_tool({
  "name": "portfolio_valuations__mutate__candidate",
  "arguments": {
    "project_id": <project_id>,
    "candidate_id": <candidate_id>,
    "status": "IN_REVIEW"
  }
})
```

Never send `IN_REVIEW` for an In review or Final valuation: an In review
one is already there, and Carta refuses `FINAL` → `IN_REVIEW`.

If the response shows `status: "IN_REVIEW"`, show what was saved, then go
on to Step 2 in the same turn:

> Status — Draft → In review
>
> Say the word and I'll move it back to Draft.

If the call fails, don't retry:

- **A 400 starting `ANOTHER_VERSION_LIVE`**: another version went live
  since Step 0. Give the **0B** message, naming the version the error
  names, and stop.
- **Anything else**: say the valuation couldn't be moved to In review
  from here and that nothing was posted. Offer to take them to the
  valuation's page, and stop.

## Step 2: Read the holding mappings (silent)

```json
read_tool({"name": "portfolio_valuations__get__holding_mappings",
           "arguments": {"firm_uuid": "<firmUuid>", "valuation_id": <valuation_id>}})
```

It returns `holdings`, one per holding the valuation posts, and
`options`, the Fund Admin asset classes they can map to. A holding with
an `asset_class_id` maps through its share class link and needs no pick.

- **Every holding has an `asset_class_id`**: nothing to match. Go on to
  Step 4 in the same turn, with no picks and no skips.
- **Some have none**: Step 3.
- **A 404**: **Read the setup again** (**Errors**).
- **Any other failure**: say plainly why posting stopped, using the
  error's explanation (a company not linked to the firm's general ledger
  in Fund Admin, say), and that nothing was posted. Don't retry, and
  don't call `get:configuration` again. Offer the valuation's page and
  stop.

## Step 3: Match the unlinked holdings

Read the rows the user maps, once:

```json
read_tool({"name": "portfolio_valuations__get__soi_match_holdings",
           "arguments": {"valuation_id": <valuation_id>}})
```

A row belongs to the holding whose `kind` and `external_id` match the
row's `kind` and `externalId`. `external_id` is a number and `externalId`
the same id as a string (`156` and `"156"`), so compare their values.
Holdings that already have an
`asset_class_id` aren't shown.

For each holding with no `asset_class_id`, show its row and its choices:

- **The holding**: its `name`, `quantity`, `valuePerUnit` and `value`,
  then each fund in `funds` with its `quantity` and `value`. A
  convertible note has no quantity or value per unit: show `—`.
- **Its amounts**: the rows carry long decimal strings and no
  currency. Show each `value` to two decimal places and each
  `valuePerUnit` to at most four, in the valuation's currency
  (`get:valuation` → `currencyCode`; with none, the bare number, per
  SKILL.md § Currency default), and a whole quantity with no decimals:
  `250,000 at USD 33.3665 = USD 8,341,627.16`.
- **Its choices**: the `options` whose `id` is in its `option_ids`, by
  `name`. Mark `suggested_asset_class_id` "suggested" (its name matches
  the holding) and `previous_asset_class_id` "used last time" (where the
  firm's earlier posts sent it), and list those first.
- **Skip**: always a choice. A skipped holding is left out of the post.
- **No choices**: a holding with no `option_ids` can only be skipped.
  Say why, from `no_option_reason`: `NO_OPTION_OF_TYPE` — Fund Admin
  has no asset class of a type this holding can map to;
  `NO_OPTION_HELD_BY_FUNDS` — no asset class is held by exactly the
  funds holding it.

Ask for every unlinked holding in one message, numbered per holding:

> **Which Fund Admin asset class should each holding post to?**
>
> **1. {holding name}** — {quantity} at {valuePerUnit} = {value}
> - {fund name}: {quantity}, {value}
>
>   a. {option name} (suggested)
>   b. {option name}
>   c. Skip — leave it out of the post

Wait for the reply. Take a pick only from that holding's `option_ids`;
for a reply that names anything else, ask again for that holding alone.
Never pick or skip for the user, even where there is a suggestion.

Hold the answers as:

- **Picks**: `{kind, external_id, asset_class_id}` for each holding the
  user maps.
- **Skips**: `{kind, external_id}` for each holding the user leaves out.

Never both pick and skip one holding. If the user skips every unlinked
holding and no holding has an `asset_class_id`, there is nothing to post:
say so and stop. Otherwise, once every unlinked holding has an answer,
go on to Step 4 in the same turn.

## Step 4: Draft the post (silent)

Draft the event Fund Admin will post, from the valuation's holdings and
the Step 3 answers. Drafting posts nothing to the general ledger, and
drafting again for the same valuation replaces the draft:

```json
call_tool({
  "name": "portfolio_valuations__create__valuation_event",
  "arguments": {
    "firm_uuid": "<firmUuid>",
    "valuation_id": <valuation_id>,
    "mappings": [{"kind": "<kind>", "external_id": <external_id>, "asset_class_id": "<asset_class_id>"}],
    "skipped_holdings": [{"kind": "<kind>", "external_id": <external_id>}]
  }
})
```

Send every pick in `mappings` and every skip in `skipped_holdings`, both
empty when Step 2 found every holding linked, each `external_id` as the
number `get:holding_mappings` returned. Fund Admin reads the
amounts from the valuation, so send none.

Hold `valuation_event_id` for Step 5, and `skipped_funds`: funds holding
the company that the post leaves out (`ONBOARDING` or `LIQUIDATED`).

The draft gets no saved-values summary of its own (SKILL.md **Writes →
A post's draft and report**). If the call fails, see **Errors**.

## Step 5: Review the post

```json
read_tool({"name": "portfolio_valuations__get__valuation_event",
           "arguments": {"firm_uuid": "<firmUuid>", "valuation_event_id": "<valuation_event_id>"}})
```

Stop before showing anything if the event can't post as it stands:

- **`locked_funds` is not empty**: a closed period blocks the post for
  every fund. Say nothing was posted, name each fund with its lock date,
  and that Fund Admin has to reopen the period first. Stop.
- **`reviewable` is false**: say why, from `not_reviewable_reason`, and
  that nothing was posted. Stop.

Otherwise show what posting will change, in the valuation's currency
(Step 3's rule; amounts are decimal strings, to two places):

> **Posting {candidate name} to the SOI**
>
> | Fund | Holding | Value now | Value it posts | Gain / loss |
> |---|---|---|---|---|
> | {fund_name} | {asset_name} | {previous_value} | {value} | {gain_loss} |
>
> **{holding_count} holdings: {total_previous_value} → {total_value}**

- One row per `holdings` entry; a null value is `—`. When `holding_count`
  is larger than the rows listed, say how many aren't listed.
- With `total_previous_value` or `total_value` null, say some holdings
  have no value, so there's no total, in place of the totals line.
- List each of `warnings` under the table, in Fund Admin's words.
- Name each fund in `skipped_funds` as left out of the post, with why:
  still onboarding in Fund Admin, or liquidated.
- Name each holding the user skipped as left out of the post.

Then ask:

> **Post this to the SOI?** It writes journals on every fund holding the
> company and can't be undone from here.
> 1. **Post it** — render the report and post.
> 2. **Change a pick or skip** _(only if Step 3 asked for any)_
> 3. **Cancel** — nothing is posted.

Wait for the reply. Only an explicit yes here posts (SKILL.md **Writes →
Exceptions**): the user's first "post it to the SOI" is the request, not
the confirmation.

- **Post it**: Step 6.
- **Change a pick or skip**: ask Step 3's question again for the
  holdings the user names, then Step 4 with the new answers.
- **Cancel**, or anything else: say nothing was posted and return
  control. The draft posts nothing and the next post replaces it.

## Step 6: Render the report (silent)

Publishing attaches the valuation's report to each holding's update.
Rendering can take a few minutes, so tell the user it's under way first:

```json
call_tool({"name": "portfolio_valuations__create__report",
           "arguments": {"valuation_id": <valuation_id>}})
```

Hold `url`. The report gets no saved-values summary of its own (SKILL.md
**Writes → A post's draft and report**).

## Step 7: Draft again, read again, then publish

In review is editable, so the valuation can change after Step 4 (on its
page, say), and Fund Admin publishes whatever event is pending, as it was
last drafted. Draft again right before publishing, so what the user
confirms is what the valuation says now:

1. Step 4's call again, with the same picks and skips. Take the
   `valuation_event_id` it returns.
2. Step 5's read with it.
3. Compare it with what the user said yes to in Step 5: each holding's
   `value`, `holding_count` and the totals. **If anything differs**, say
   the valuation changed since they reviewed it, show Step 5's table
   from this read, and ask Step 5's question again. Don't publish on the
   earlier yes; on a new one, Step 7 again from item 1, keeping Step 6's
   report. The same stops apply: `locked_funds` or `reviewable` false stop
   the post.
4. **If nothing differs**, publish:

```json
call_tool({
  "name": "portfolio_valuations__mutate__publish_valuation_event",
  "arguments": {
    "firm_uuid": "<firmUuid>",
    "corporation_uuid": "<corporationUuid>",
    "valuation_id": <valuation_id>,
    "document_url": "<url>",
    "company_name": "<company_name>",
    "holding_count": <holding_count>,
    "total_previous_value": "<total_previous_value>",
    "total_value": "<total_value>"
  }
})
```

Copy `company_name`, `holding_count`, `total_previous_value` and
`total_value` from the read in item 2, `null` where it gives null. Fund
Admin never receives them: Carta may show them to the user in a
confirmation of its own before it posts. If the user declines that
confirmation, nothing was posted: say so and return control.

Posting can take close to a minute. If the call times out, or fails with
no refusal, call it once more: an event that already posted answers that
it did. Never call it a third time. If the second call also times out or
fails with no refusal, say the post may have gone through but Carta
couldn't confirm it, and offer the valuation's page to check. Don't say
nothing was posted. Any refusal: see **Errors**.

### After the post

Posting is done, and Fund Admin marks the valuation posted to the SOI
itself. Say what posted, from the item 2 read:

> "Posted **{candidate name}** to the SOI: {holding_count} holdings,
> {total_previous_value} → {total_value}, with the valuation report
> attached."

Then, by its status:

- **In review**: "It's posted but not finalized, so it stays In review
  and editable, and its marks stay off the dashboard until it's
  finalized."
- **Final**: nothing more; it was already finalized.

Don't offer to finalize: posting and finalizing are separate on purpose,
so a valuation can post, take auditor feedback, then finalize. Finalize
only when the user asks (`references/dive-in/ship.md`).

Offer no way back: posting can't be undone from here (SKILL.md
**Writes**). Then refresh the page and end the turn with the offer to
open the valuation (SKILL.md **Writes**).

## Errors

Every refusal below, except a 409 saying the event already posted, means
nothing was posted: say so. Tell the user why in plain words, without the
error code or field names, and don't retry a call unless its row says
to.

| Step | The call answers | Do |
|---|---|---|
| 2, 4 or 7 | 404: the firm has no valuation it may post, or posting through Carta isn't on | **Read the setup again**, below. |
| 4 | 400 refusing a pick or a skip of a holding | Ask Step 3's question again for that holding alone, then Step 4 again. |
| 4 | 400: funds still onboarding in Fund Admin | Name the funds: nothing can post until Fund Admin finishes onboarding them. Stop. |
| 4 | 400: the company isn't linked to the firm's general ledger | Fund Admin has to link the company to one issuer in the firm's general ledger. Stop. |
| 4 | any other 400 | Fund Admin has to fix it: give its explanation. Stop. |
| 4 or 7 | 403 | The user needs the investment transactions permission on every fund that holds the company; a firm admin can grant it in Fund Admin. Stop. |
| 5 | 404: no pending event with that id | Draft again (Step 4) once and read the new id. If that fails too, stop. |
| 6 | any failure | The report couldn't be rendered, so the post stopped before publishing. Offer the valuation's page. Stop. |
| 7 | 400: the version is a Draft | It was moved back to Draft since Step 0. Step 1's call, then Step 7 from item 1. |
| 7 | 400: another version is live, or any other reason it can't post | Step 0's message for that reason (0B, 0C or 0D). Stop. |
| 7 | 400: a closed period | Name the funds and lock dates; Fund Admin has to reopen the period. Stop. |
| 7 | 409: already posted | On the retry after a timeout, the first call posted: **After the post**. Otherwise the pending event was already posted; say so, and post again only if the user asks for a new post, which starts at Step 0. |
| 7 | 409: several valuation events | Carta support has to fix the valuation's events. Stop. |

### Read the setup again

A 404 from Steps 2, 4 or 7 means Fund Admin couldn't reach the
valuation for this firm, or posting through Carta was turned off since
Step 0. Call `get:configuration` once more, the only time in a post it
is called twice, and take Step 0's table from the new response:

- **A row that stops**: its message. Stop.
- **`DRAFT`**: the version went back to Draft. Step 1's call, then run
  the failed step once more.
- **No stop, and `firmUuid` or `corporationUuid` changed**: run the
  failed step once more with the new ones.
- **No stop, and the same ids**: say posting stopped and nothing was
  posted, offer the valuation's page, and stop.

Never read the setup more than once in a post: a 404 after a retry
from here stops the post, and nothing was posted: say so.
