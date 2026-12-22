# The pending stakeholder decisions card

The card both queue skills draw in the chat to ask the picks a company's pending stakeholder
changes still need. One home for it, as for the panel beside the chat, because one card covers
both queues — the changes a company's HR system sent and the changes holders made to their own
profiles — and a change to it has to reach both skills at once.

Each queue's rules are here too, in a section of its own, because either skill draws the whole
card: the one running has to know the other queue's rules to put a row on it safely.

## When to draw it

Once per run, after both queues are read and compared, in place of putting the picks to the admin
one at a time in chat prose — and only when the queue read's `next_step` asks for this card.
Carta names it there only where the company has the card and the host can draw it. A read whose
`next_step` does not name it has no card: make no card call, and do not read the other queue for
one.

A card exists only when **the read named it, the tool loaded and Carta accepted the call**.
`view_remote_inline` loads in nearly every session, so its presence says only that a card could be
drawn, never that this view exists or that the call went through.

If Carta refuses the call, or the admin says the card does not show, there is no card: put the
picks one at a time as the skill's *Working through the picks* says, and leave the other queue's
rows to its own skill. The same goes for a read that names no card and for a session where
`view_remote_inline` never loaded.

Anyone this file keeps off the card, or whose drop it leaves to the chat, belongs to their own
queue's skill: on your own queue work them in the chat; on the other queue name them and hand
the admin to that queue's skill — except a field both queues have pending, which *Who is the
authority on a field* settles drop first. Name each of them once, after the card call, as *The
reply* says — one line each, with where they are settled, outside the summary table's five-person cap.

## The call

```
view_remote_inline({"name": "cap_table:view:stakeholder_decisions_card", "params": {
  "corporation_id": <corporation_id>,
  "groups": [...],
  "questions": [...]}})
```

`groups` are the whole-queue presses — take everything of one queue that needs no pick, in one
press. One entry per queue you are offering that way:

| Key | What it is |
|---|---|
| `queue` | `hris` for the HR system's changes, `profile` for the changes holders made themselves |
| `label` | What the press says, in the admin's words: `Take all 11 HR-system changes` |
| `rows` | The rows exactly as that queue's preview takes them, unaltered |

**A person appears in exactly one place per queue.** All of a person's open picks on a queue
are one question: its `field` names each, and every option carries all of that person's rows
on that queue. The group press holds only the people with no open pick on that queue. A person
who is on both queues can be on one queue's press and the other queue's question at the same
time — the rule is per queue, because each press writes to one queue.

`questions` are the one-off picks — everything a group press cannot carry on its own. One entry
per person per queue:

| Key | What it is |
|---|---|
| `id` | `<stakeholder_id>:<field>`: the person's id and the field the pick turns on, as the queue read names it (`102:tax_id`, `202:email`). For an address, `<stakeholder_id>:address`. Carta does not draw a question with an id of any other shape |
| `who` | The person, by name |
| `field` | Every open pick of theirs on this queue, in the admin's words: `Job title`, `Address`, `Email` |
| `why` | One line on what the pick turns on, so the admin can answer without asking back |
| `options` | What the admin can press, each `{"label", "note", "recommended", "queue", "rows"}` |
| `input` | Only on a question with a profile address: `{"name": "effective_date", "kind": "date", "label": "Effective date", "help": "<one line>"}`. The card asks the admin for the day and sends it with that question's profile presses |

An option's `label` is what the button says, `note` one line on what that option does, and
`recommended` true on the one you would choose, at most one per question. Its `queue` and `rows`
are the queue the option writes to and the rows exactly as that queue's preview takes them.

**An option only ever takes rows.** `cap_table:mutate:stakeholder_decisions_card_apply` takes
`{corporation_id, queue, rows}` and nothing else — it has no dismiss. So never offer a drop on
the card: a pick whose answer is to drop something stays in the chat, where the queue's own
dismiss command runs.

## The profile queue — what holders changed about themselves

`queue: "profile"`. Its fields are `first_name`, `last_name`, `date_of_birth`, `email`, `tax_id`
and the address parts `address_1`, `city`, `state`, `country` and `zip`.

**A row is a whole person.** Taking any field for a person removes that person's entire pending
change, and every field you did not take is discarded for good. So a profile row carries **all**
of that person's pending fields — `{"stakeholder": "<id>", "fields": [<every pending field>]}` —
and the address block never goes in `fields`: it goes as `reconcile_address: true` with an
`effective_date`, or `address_overwrite: true` to replace the current address. On the card, a
row with `reconcile_address: true` carries no `effective_date`: the question's `input` asks the
admin for the day, and the card adds it to the press.

The group press holds the people whose whole pending set this queue recommends accepting — names,
dates of birth and tax IDs — and no one else.

Any of these is an open pick, never a row in the profile group press:

- **Every email change** (`is_email_change: true`). Its `why` says the new address is saved and
  nothing is sent.
- **Every person the admin wants only some of**, because the rest is lost. The `why` names what a
  partial take would discard.
- **Every person with a pending profile address block.** One question, id
  `<stakeholder_id>:address`, with `input`. Its profile option carries
  `reconcile_address: true` and every other pending field of that person.

A person whose pending changes should be **dropped** rather than taken is not on the card at
all, on either queue: the card cannot dismiss.

A holder whose `has_valid_address` is false is not on the card at all, on either queue: Carta
cannot take that address, and the card cannot drop it.

A person with a field both queues have pending is not on the card at all, on either queue:
settling it means dropping the value not taken, which *Who is the authority on a field* does in
the chat.

## The HR system's queue

`queue: "hris"`. Its fields are `first_name`, `last_name`, `date_of_birth`, `email`, `tax_id`,
the address parts `address`, `city`, `state`, `country` and `postal_code`, and the employment
fields `job_title`, `department`, `cost_center` and `hire_date`.

**Partial is safe here.** Taking one field consumes nothing else, so an HR row names only the
fields being taken: `{"stakeholder": "<id>", "fields": [<the fields taken>]}`, one row per
stakeholder. For an address, name every address part pending for that person; Carta fills in the
rest from the current record.

The group press holds the rows this queue recommends accepting — the employment fields and a
name the HR system has corrected — and an email row like any other, for every person with no
open pick. An **email row goes in the press like any other**: its refusal exists only once a
preview has made it, and there is no preview on the card, so it is not a question here.

Any of these is an open pick, never a row in the HR group press:

- **Every person with a pending `tax_id`.** Carta writes a person's pending tax ID into *any*
  write for them, so every other row of theirs is refused unless the tax ID goes with it. Their
  whole set — the tax ID and the rest — is one question, and its options take them together. The
  other way out is to drop the tax ID first, which the card cannot do: the `why` names only the
  route that works for that person — where their rows read `dismissible_per_field: true`, the
  drop is in the chat, through the HR system's queue skill when another skill is running; where
  they read false, no dismiss from the chat works for them and the `why` names the Carta
  reconcile screen instead.
- **Every address block**, because any address write rewrites all five parts and the parts the HR
  system did not change are filled in from the stakeholder's current values. Offer it whole;
  never offer one part of it. Its id is `<stakeholder_id>:address`.
- **Every pending row the press does not hold** — a date of birth, or a name the HR system has
  not corrected — because this queue does not recommend it.

## Who is the authority on a field

Both queues can be pending on the same person and the same field. Those people are off the card,
so the pick is yours to put in the chat: the authority settles which value to recommend,
whichever skill is running, and the line you give the admin says it in one line:

| Field | Authority | The reason you give |
|---|---|---|
| `first_name`, `last_name` | the holder | the holder is the authority on their own name |
| `date_of_birth` | the holder | the holder is the authority on their own date of birth |
| `tax_id` | the holder | the holder is the authority on their own tax ID |
| the address block | the holder | the holder is the authority on where they live |
| `email` | the holder | the holder is the authority on their own email |
| `job_title`, `department`, `cost_center`, `hire_date` | the company's HR system | employment data is maintained in the HR system and payroll runs on it |

Recommend the value the authority holds. A conflict on a field no row of the table names carries
no recommendation at all.

Settle a field both queues have pending drop first: the value not taken leaves its queue before
the other is taken. When that drop is on the other queue, take nothing of that person's on your
own queue: name them after the card call, as *The reply* says, and hand the admin to that
queue's skill to drop it. The
value kept is then an ordinary change the next run takes. Where the HR rows read
`dismissible_per_field: false`, the drop is the Carta reconcile screen.

## The card presses; you never do

The card applies what the admin presses itself, through Carta's own
`cap_table:mutate:stakeholder_decisions_card_apply`. That command is the app's, not yours: never
call it, never go looking for it in a tool list, and never preview or apply in the chat what the
card already offers.

**You never see the press.** No result comes back to you, so don't wait for one, don't report
what the admin took, and don't ask the same pick again in the chat.

A question the admin skips stays pending and comes up next time the queues are read. Say so if
asked; don't press the point.

## The reply

Write the summary, then make the `view_remote_inline` call: say nothing between the summary and
the card call. Carta's card result has no words for the chat. After the card call, say that the
picks are in the card above. Then write one line for each person this file keeps off the card, on
either queue, also when a panel shows the rows: who, why the card cannot hold them, and where it
is settled. For example: *Sam Rivera is not on the card: his new address did not pass validation,
so Carta cannot take it. He must correct it on his profile, or all his pending profile changes can
be dropped in the profile changes review.*
The card holds the people, the fields and the values; the reply does not repeat them.
