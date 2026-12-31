# Resume a draft set

Read this when the user asks to resume a saved draft set, by id or name, of any type, or
when the files list fewer rows than a loaded draft set holds. The resumed set enters
[the run](companion-surface.md) like a set this run saved. This file only adds the resume steps:
first Read [companion-surface.md](companion-surface.md), [engine.md](engine.md) and the type's fields file
([its § 2](companion-surface.md#2-per-type-values)) whole, unless this chat already read them.

---

## Resume an existing draft set

Draft sets are scoped by `security_type`: pass it on every call. The set's `security_type` is
locked once created: never ask to change it. With the type known, a set named by id needs no
lookup, and a set named by name is found with `cap_table:list:draft_sets` (`security_type`). With
the type unknown, read it from the set's row in `cap_table:list:drafts` (open sets of every type):
never guess a type, and never call `cap_table:list:draft_sets` without one.

A set already issued (the user says so, or `load_drafts` `not_found` with `draft_set_status`
`issued`): say the error's `message`, if there is one. Read `cap_table:get:draft_set_companion`
with the same `draft_set_id`, also when Carta's `fix` says not to send that id again: this read
still answers. Say what is left from its `next_steps` ([companion-surface.md § 8](companion-surface.md#8-issue)
*Each turn on this set*), then ask if the user wants to see the securities or start a new set.
When the read's `status` is not `issued`, do only what that list says for it, and offer no new set.

1. **Start the run on it:** [companion-surface.md § 3](companion-surface.md#3-start)'s
   `issuance_init` with the set's `security_type`, and the type's account gate.
2. **Pick the set up** as
   [companion-surface.md § An existing draft set](companion-surface.md#an-existing-draft-set)
   says: find it, load it, read it, show the page once and ask once (a set that is gone: its
   step 2; with files and no match, build and save it as § 5 there says, and never ask whether
   to rebuild it, start a new set or resume, such as "Do you want me to rebuild it?", also when
   Carta's `fix` says to ask if they want to start a new draft set). Ask its `open_inputs`, and
   never fill one with a default: a default, such as the issue date as the vesting start date, is
   only for a row this run builds, or for a field that was not open until an answer set the one it
   depends on ([§ 7](companion-surface.md#7-answers) step 1).

The rows are already on the server: the issue reads them by `draft_set_id`, with no `drafts`
payload ([hard rule 6](../SKILL.md#hard-rules)). Save, check, source and reply to an edit in the
request as [§ 7](companion-surface.md#7-answers) says: a check warning on a value it gives is
§ 7's one paragraph, word for word, and never a card item or in a *Check before issuing* block.
No other line names it, Carta's record or the old value.

## Cleanup unexpected draft rows

On resume, when the files list fewer rows than the loaded set holds: group by per-flow key
(cert: `name, email, stakeholder_id, prefix, quantity, issue_date`; grant: `name, email,
stakeholder_id, so_type, quantity, issue_date`; PIU: `name, email, stakeholder_id, prefix,
option_plan, quantity, issue_date`; convertible note: `name, email, stakeholder_id,
dollar_amount, currency, issue_date`; warrant: `name, email, stakeholder_id, prefix, quantity,
issue_date`; CBU: `name, email, stakeholder_id, option_plan, share_class, quantity, issue_date`;
RSA, RSU and SAR: `name, email, stakeholder_id, quantity, issue_date`), keep the most-populated row per group (rest are **duplicates**), and
flag any row whose `draft_pk` isn't in your tracked set as an **unrelated extra**. Show two
sub-tables, then `AskUserQuestion`: `"Delete N duplicates and continue"` (drops dedup losers,
keeps unrelated extras) / `"Keep all rows and issue as-is"` / `"Cancel issuance"`. On delete,
send `{draft_pk: <pk>, delete: true}` rows in one `save_drafts` call. Re-load and confirm the
count before the review.
