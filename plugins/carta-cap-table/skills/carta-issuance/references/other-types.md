# The other six types

Convertible notes and SAFEs, RSAs, warrants, RSUs, SARs and CBUs go through the run,
[companion-surface.md](companion-surface.md). Every step this file does not name is the run's.

## Per-type values

| | `convertible_note` | `rsa` | `warrant` | `rsu` | `sar` | `cbu` |
|---|---|---|---|---|---|---|
| Account gate | one note block per set, from `note_block_terms`: the one the files or prompt name, else the one block of the note type the files name when the files give no other terms, with the *I assumed* line `- Block <name> — the only block the files fit`, else, before the first save, one `AskUserQuestion`: the block whose note type and terms the files give, recommended, with `detail` naming the document, each other block, and with none that fits `Create <name> (<terms>)` from the files, recommended; on `Create`, or with no block at all, [§ No block yet](#no-block-yet). Its `id` is the first save's `note_block_id` argument, beside `drafts`, never in a row | stop when `option_plans` is empty: the company needs an [equity plan](<article>), and the stop ends with the plan page, as [mutate-recovery.md § Missing setup](mutate-recovery.md#missing-setup-the-page-that-adds-it) says | each row's block, from `warrant_blocks`, saved as its `prefix`: the one the files or prompt name, else the one block of the share class the files name when the files give no other price, with the *I assumed* line `- Block <name> — the only block the files fit`, else an open input, the block whose share class and price the files give recommended, `detail` naming the document. With no such block, before the first save, ask an admin in one `AskUserQuestion`: `Create <name> (<class>, <price>)` from the files, recommended, each other block, and `Add it in Carta myself`; on `Create`, [§ No block yet](#no-block-yet); on `Add it in Carta myself`, save nothing and stop until they say it is added | stop when `option_plans` has no live plan (end it with the plan page, as [mutate-recovery.md § Missing setup](mutate-recovery.md#missing-setup-the-page-that-adds-it) says); with no document template, [save on](engine.md#account-setup-gate-option-grant-and-piu). The plan the files or prompt name, else the default [engine.md § Option-plan reconciliation](engine.md#option-plan-reconciliation-option-grant) gives, with an *I assumed* line; its `id` is `equity_plan_id` on the first save | the RSU gate | none: the plan is optional. A dilutive row (`from_plan` true) takes the `id` of a plan in `option_plans` as `option_plan` or, with no plan, of a share class in `certificate_share_classes` as `share_class`, never both; a phantom row (`from_plan` false) takes neither |
| `company_setup` picks | note block | plan (each row's `option_plan`, never the set's `equity_plan_id`), legend, vesting template, acceleration, document set | warrant block, legend, vesting template | plan (the set's `equity_plan_id`, never a row `option_plan`), vesting template, acceleration, document set | plan, vesting template, acceleration, document set | plan, share class, vesting template, acceleration |
| Summary adds | the note block, the total principal per currency | price per share and where it comes from, plan room left | each block and its share class, shares added to fully diluted | the plan and its pool room left | the plan, the base price (its 409A only when the price came from it) and the pool room left, and what a SAR is, in [engine.md § Voice & defaults](engine.md#voice--defaults)'s sentence | the base value or threshold, and the plan room left for dilutive rows |
| `set_label` | `Convertibles #<draft_set_id>` | `RSAs #<draft_set_id>` | `Warrants #<draft_set_id>` | `RSUs #<draft_set_id>` | `SARs #<draft_set_id>` (`UARs #<draft_set_id>` at an LLC) | `CBUs #<draft_set_id>` |
| `cap_table:list:securities` `type` | `convertible_note` | `rsa` | `warrant` | `rsu` | `sar` | `cbu` |
| Library `document_type` | `Convertible Note / SAFE`, `Board Consent` | `Restricted Stock Award`, `Stock Purchase Agreement`, `Board Consent`, `Equity Plan` | `Warrant`, `Board Consent` | `RSU Award Agreement`, `Board Consent`, `Equity Plan` | `Board Consent`, `Equity Plan` | `Board Consent`, `Equity Plan` |
| Never recommend | a valuation cap, a discount, an interest rate or a maturity no file gives | a purchase price | a share class, a prefix or an exercise price no file gives | a tax filing status | a base price that no file or 409A gives | a plan, a share class, a base value or threshold |

An RSA row's `status` is `committed` while the holder has not paid, with no `issue_date`; else
`issued`. Its payment columns follow [certificate-fields.md § Payment](certificate-fields.md#payment)'s
common-class rule: asked only when the user asks to record how the holder paid. For a US
company, give the 83(b) note of [certificate-fields.md § Tax notes](certificate-fields.md#tax-notes),
in *What I drafted* and again after the set issues.

An RSA row's document set is the agreement each holder signs, and Carta generates it from that
set's template. Carta does not require one, but [companion-surface.md § 5](companion-surface.md#5-build-the-draft-set)
step 1 resolves `document_set_id` on each RSA row as though `field_spec` required it. With more
than one set, each row with none named in the files or prompt gets its own Documents item,
recommending the newest set (the highest `id`). In *What I drafted*, name the set: "Each holder signs <set
name>." When `document_sets` has `count` 0, or the user says their own agreement is not in
Carta, save none and say: "These RSAs issue with no agreement. To use your own, add it as an RSA
document set at \<BASE_URL\>/corporations/\<CORP_ID\>/templates/#js-document-sets, then tell
me." When they do, read `cap_table:get:document_sets` with `security_type` `rsa` again and save
the pick.

Ask no price for an RSU, and write no word on a live 409A (not even that it needs none). When Carta shows
no 409A, say so in *What I drafted*, as [§ RSU 409A check](#rsu-409a-check) says. With no board approval date
or signed agreement, send `needs_board_approval` true on each RSU row (also when `field_spec`
does not list it), with the source
[option-grant-fields.md § Board approval resolution](option-grant-fields.md#board-approval-resolution)
gives it, and follow *I assumed*'s [Board approval date line](companion-surface.md#i-assumed-lines). An RSU set that gets a Rule 701 disclosure issues from
the chat too; its next step is the issue result's `rule_701_disclosure`, as
[issue-and-close.md § What issued](issue-and-close.md#what-issued) says.

A signed RSU award agreement approves the grant as
[option-grant-fields.md § Board approval resolution](option-grant-fields.md#board-approval-resolution)
says; for an RSU, send `needs_board_approval` false, `board_approval_date` and `issue_date` also
when `field_spec` does not list them.

An RSU, SAR or CBU row's expiration date (save key `grant_expiration_date`) that no file or the
prompt gives comes from its plan, as Carta's Drafts pages fill it: the RSU, SAR, CBU row result of
[payload-reference.md § Grant expiration follows the plan](payload-reference.md#grant-expiration-follows-the-plan),
from the set's plan, or from a dilutive CBU row's `option_plan`. Its source is
`{kind: "company_setup", basis: "plan"}`, or `default_used` with `basis` `plan` when the set is
built from documents, and its *I assumed* line is `- Expiration date <date> — the <plan name>
term`. A row waiting for the board (`needs_board_approval` true; an RSU row keeps its
`issue_date`), a phantom CBU (no plan), or a plan with
no `expiration_years` gets no date: the field is a `needs_input` cell only when `field_spec`
requires it.

An RSA, warrant, RSU, SAR, CBU or PIU row with a vesting schedule that is not milestone-based takes its
`vesting_start_date` (MM/DD/YYYY) as [option-grant-fields.md § Vesting start date](option-grant-fields.md#vesting-start-date)
says. A start date from `issue_date` is an assumption ([companion-surface.md § 6](companion-surface.md#the-reply))
as `company_setup` (from documents `default_used`) with `label` `The grant date`, and *I assumed*
`- Vesting start date <date> — the grant date. Change it if vesting starts on another date.` A row waiting
for the board (`needs_board_approval` true) gets no `vesting_start_date` from this rule, also an
RSU row that has an `issue_date`.

A SAR's base price is its `exercise_price`, and its grant date is its `issue_date`: both are
required. The base price is the one the files or the prompt give, else the
`issuance_defaults.latest_409a` price. **Name a 409A for a SAR in two cases only:** the price came
from it (the summary names it with its date), or it is old or has a financing after it (the
warning of [engine.md § 409A checks](engine.md#409a-checks), also for a given price). A given base
price with a live 409A is `Base price $<price>` and no word on a 409A, an FMV or a check: not
that it matches, not that it is clean, and no 409A definition. The company is an LLC when `issuance_init`'s `knowns_seed.is_llc` or
`draft_set_init.isLLC`, or the `cap_table:get:draft_set_companion` read's `is_llc`, is true.
**At an LLC, write only `UAR` / `UARs` and the LLC `set_label` everywhere in the reply**: never
write `SAR` or `SARs` anywhere in your reply — do not repeat what the user typed, do not explain
why the reply says `UARs`, do not add brackets, and use `UAR` and `unit` in the definition
sentence.

A debt note, under a block whose `note_type` is `debt` or `convertible_debt`, needs its maturity
date (column `maturityDate`, save key `maturity_date`) as well as the principal: with none given,
save first (never ask before the save, and never in `AskUserQuestion` on a card host), record it as
`needs_input` in row `fields` (though `field_spec` does not list it), and ask it as
[companion-surface.md § 6](companion-surface.md#6-ask-whats-missing-once) says. A SAFE has no
maturity date: never ask for one.

A warrant row's expiration date (column `expirationDate`, save key `expiration_date`) is
required with no default. With none given, save first (never ask before the save, and never in
`AskUserQuestion` on a card host), record it as `needs_input` in row `fields`, and ask it as
[companion-surface.md § 6](companion-surface.md#6-ask-whats-missing-once) says: a `pick_one` of
three options labelled
`<N> years · <YYYY-MM-DD>`, each the issue date plus N years: 10 years first, recommended with
`detail` `The most common term`, then 5 and 7 years. The user may type another. Its `body` asks the user to check the warrant agreement: *"Expiry: 10 years after the
issue date (<date>), the most common term. Is that what the warrant agreement says? Or 5 or 7
years?"*

A note row takes its block's terms first: the save sends on each row every term the
`note_block_terms.results[]` row of its block has, when Carta sends them (`price_cap`,
`discount_percent`, `interest_rate`, `board_approval_date`), each with a `company_setup` source named for the block (*"From your note block 2026 Seed SAFE"*). Ask only
the terms the block does not have, with the choices of [§ No block yet](#no-block-yet). A board
approval date that neither the block nor the files give is an item that offers today, not
recommended.

A note row's maturity date, when it is a gap, is a `pick_one` of 12, 18, 24 and 36 months after
the issue date, none recommended. A SAFE row with a valuation cap takes the post-money
`price_cap_type` from `field_spec` `values` unless the files or prompt say pre-money: say so in
its *I assumed* line ([companion-surface.md](companion-surface.md#i-assumed-lines)), never after
the issue.

A CBU is a unit of value paid in cash, not a share. Each row takes a `base_value`, or a
`threshold_value` and its `threshold_value_type`, never both. A phantom CBU changes no share
count. Never ask for an exercise price, a 409A or an option pool for a CBU, and never send
`equity_plan_id` (its plan is `option_plan`).

## RSU 409A check

[engine.md § 409A checks](engine.md#409a-checks) applies. Only a 409A on the grant date matters. Expired 409A (`latest_409a` non-null, save check says *"There is no fair market value on file for share class …"*): say the [409A](<article>) of <effective_date> expired, then make [the offer](mutate-recovery.md#fix-it-in-this-chat), not an item, in its words: *"Enter the company's 409A valuation here? To order a new one from Carta, go to 409A Valuations at \<BASE_URL\>/corporations/\<CORP_ID\>/409A/."* `latest_409a` null: say you can't find a [409A](<article>) in Carta for <grant date>, and that an RSU needs one on its grant date, and ask if the company has one — make that offer only if they say none.

## No block yet

A note or warrant set needs its block before the run's § 5 saves it. When the type's account gate
sends you here:

1. Ask for the block's name and every term that the files, the prompt or the user's
   `Create <name>` pick don't give, in one chat message, and end the turn; with none missing, go
   to step 2. The terms are the user's: never pick one. Offer these choices, with no default, for
   a term you ask:
   - interest rate: 6, 8 or 10%;
   - discount: 10, 15, 20, 25 or 30% (*"20% is the most common"*);
   - board approval date: today, or another date the user names.

   A valuation cap gets no choices. Give no example value for any term, not even to show its
   format (never *"for example, a $10M cap"*): the message's only amounts and percentages are
   the ones the files or the user give and the choices above. A discount over 50% needs one more
   question before step 2: an "80% discount rate" usually means 20% off the price.
   - Note block, `cap_table:compute:create_note_block_preview` (a `read_tool` call): `name`;
     `note_type`, the one the user named (`safe`, `convertible_debt` or `convertible_equity`);
     `interest_cash`; and only the terms the user gives, such as `price_cap`, `discount_percent`,
     `interest_rate` (a debt note needs it) and `board_approval_date` (send none the user or the
     files do not give). A SAFE sends `interest_cash` false and no interest terms.
   - Warrant block, `cap_table:compute:create_warrant_block_preview` (a `read_tool` call): `name`;
     `share_class`, an `id` from `cap_table:list:share_classes` (a `read_tool` call), never a name;
     `prefix`; `exercise_price`; and `board_approval_date` when the user gives it.
2. Once every term it needs is known, call the type's preview from step 1 with `company` and the
   terms. It writes nothing. Confirm the block once: show every term of its answer's block
   (`note_block` or `warrant_block`) as a `| Term | Value |` table in the `preview` of the approval
   option (`Create <name>`, first) of one `AskUserQuestion`, never as text before the question. On
   the account gate's path, its `Create <name> (<terms>)` pick only chooses to create the block;
   this question is its one confirm. That question asks only about the block: a row's gap, such as
   a warrant's expiration date, is not a block term. It is a `needs_input` cell that the run's § 6
   asks after the save.
3. On approval of a preview, apply it as
   [issue-and-close.md § Apply the plan](issue-and-close.md#apply-the-plan) says: the named tool,
   with `company`, the preview's `plan_id` and its `summary` unchanged. Its label,
   `<name> (note block <id>)`, gives the id that is the note set's `note_block_id`. A warrant
   block's `prefix`, from its preview's `warrant_block`, is each warrant row's `prefix`. A term the
   user changes, a blocked preview (no `plan_id`: tell the user each failed check) or a refused term
   (a prefix in use, a share class outside the user's scope): ask it again and go back to step 2,
   sending the last preview's `thread_id` with a new preview; only the latest preview applies.
   Refused as not allowed: say a company admin must add the block in Carta, and stop.
4. Go on with the run's § 5 from step 1: its first save carries the new `note_block_id` or
   `prefix`.

## Close

[issue-and-close.md](issue-and-close.md)'s confirm rule, *What happens next* list and per-type
table (row columns and ledger path) cover these six types too. Its § Closing uses this template for
`convertible_note`, `rsa`, `warrant`, `rsu`, `sar` and `cbu`, with the nouns of the type's `set_label`:

- **Issued**: *"N \<securities\> issued on \<company\> — \<issue date\>. Open \<company\>'s
  securities ledger in Carta — link text *\<company\>'s securities ledger*, href
  `\<BASE_URL\>/\<VIEW_URL_PATH\>` — to see them."*

`BASE_URL` and the type's `VIEW_URL_PATH` are the ones issue-and-close.md § On success names.
Never build another path.
