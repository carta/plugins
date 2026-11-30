# Portfolio Valuation — Post to SOI

Post a valuation to the Schedule of Investments (SOI) of the funds that
hold the company: the same post as **Post to SOI** on the valuation's
page. Posting doesn't finalize. An In review valuation posts and stays In
review, and a Final one posts as it is.

This file covers the readiness check, moving a Draft to In review, and
matching each holding to the Fund Admin asset class it posts to (Steps
0–3).

## Prerequisites

From the orchestrator (Step 2.5a):
- `valuation_id`, `project_id`, `candidate_id`.
- The `list:projects` response for the company: Step 0 names a live
  sibling version from it.
- The `get:valuation` response: Step 3 shows amounts in its
  `currencyCode`.
- The company name, valuation date and candidate name, for messaging.

If any are missing, ask the user to pick a valuation first.

---

## Step 0: Can this valuation post from here? (silent)

Call `get:configuration` once, at the start of the post (SKILL.md § When
to call `get:configuration`). Never call it again in the same post, even
after a later step fails:

```json
read_tool({"name": "portfolio_valuations__get__configuration",
           "arguments": {"valuation_id": <valuation_id>}})
```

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

- **Every holding has an `asset_class_id`**: nothing to match. Step 3
  is done, with no picks and no skips.
- **Some have none**: Step 3.
- **The call fails**: say plainly why posting stopped, using the error's
  explanation (a company not linked to the firm's general ledger in Fund
  Admin, say), and that nothing was posted. Don't retry, and don't call
  `get:configuration` again. Offer the valuation's page and stop.

## Step 3: Match the unlinked holdings

Read the rows the user maps, once:

```json
read_tool({"name": "portfolio_valuations__get__soi_match_holdings",
           "arguments": {"valuation_id": <valuation_id>}})
```

A row belongs to the holding whose `kind` and `external_id` match the
row's `kind` and `externalId`. Holdings that already have an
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
say so and stop.

## After Step 3

That is as far as the post goes from here. Nothing above saves the picks
or skips: they live only in this conversation. Drafting, reviewing and
publishing the post to the SOI happen on the valuation's page, where its
Match step asks the same questions, so hand the user their answers to
enter there:

> "**{candidate name}** is {In review / Final} and can post. Finish with
> **Post to SOI** on the valuation's page; in its Match step choose:
> {holding name} → {asset class name}, …, skip {holding name}."

List every pick and every skip, by name. If Step 2 found every holding
linked (no picks, no skips), say only:

> "**{candidate name}** is ready to post: it's {In review / Final}.
> Finish the post with **Post to SOI** on the valuation's page in Carta."

Then offer to take them there (SKILL.md **Page navigation → After an
action, offer instead of moving**) and return control.
