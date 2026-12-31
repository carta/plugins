# Transfer, buy back and exercise

Read this for the transfer, buyback, exercise, exercise request, RSA payment, 409A entry, pending exercise cancel and RSU settlement actions
([SKILL.md § Actions](../SKILL.md#actions)). Preview, approval, apply and the closing are in
[SKILL.md § Flow](../SKILL.md#flow).

Rules for all of these actions:

- One security, or one exercise request, per change. Bootstrap one security at a time: with 2 or
  more, the bootstrap marks these actions unavailable. Split as
  [SKILL.md § Several changes](../SKILL.md#several-changes) says. A 409A entry has no security
  and makes no bootstrap ([§ Enter a 409A valuation](#enter-a-409a-valuation)).
- Send `security_type` only as [SKILL.md § Flow](../SKILL.md#flow) step 3 says. Send only the
  inputs below: there is no `notes` or `price_per_share`, and only the 409A entry takes `reason`.
- Every date is today or earlier, except a 409A's `expiration_date`.
- Map the user's words to the values below. When the words fit none of them, or a required
  input is missing, ask with `AskUserQuestion`. Never pick a value yourself.
- These previews open no Change page. Show the `summary` and `side_effects` as
  [SKILL.md § Flow](../SKILL.md#flow) step 5 says.
- A Carta page comes from `cap_table__get__transfer_link`, `cap_table__get__exercise_link` or
  `cap_table__get__repurchase_link`, called with `corporation_id` (the same number as
  `company`). Post its `web_url` as `[Open it in Carta](<web_url>)` with its `in_carta` step as
  returned. Its `message` is for you: never quote it.

## Transfer shares, an RSA or a PIU

Bootstrap with `security_type` `certificate`, `rsa` or `piu`. The action is
`certificate:transfer`. Send `security`, `operation_type`, `transfer_date` and `recipients`, at
most 20:

- `operation_type`: a gift is `GIFT`, a sale to another holder is `SECONDARY`, a death is `DEATH`,
  a divorce is `DIVORCE`, a donation is `DONATION`, a move to the holder's own trust or company is
  `TRANSFER_TO_AFFILIATED`, a tender offer is `TENDER_OFFER`. Any other reason is `OTHER`, with
  `transaction_notes`.
- Every recipient needs all of `stakeholder` (the name, email or id of a stakeholder on this
  company), `quantity`, `cash_paid` (`"0"` for a gift), `is_sale` and
  `did_beneficial_owner_change`. `is_sale` is `true` for `SECONDARY` and `TENDER_OFFER`, and
  `false` for `GIFT`, `DEATH`, `DIVORCE` and `DONATION`. For other reasons, and for
  `did_beneficial_owner_change`, ask when the user did not say.
- For a whole certificate, `quantity` is its current quantity in the bootstrap.
- For a certificate, RSA or PIU from an equity plan, each recipient also takes `from_plan`. When
  you do not know if it is from a plan, ask.
- A US company also needs, for each recipient, `legends`, `original_acquisition_date` and
  `transfer_agreement_file_key`. Preview first with what the user gave. When a failed check names
  one of these fields, get it, then preview again on the same `thread_id`:
  - `legends`: read `cap_table__list__legends`, show the legend names and ask which ones.
  - `original_acquisition_date`: offer the certificate's issue date as the first option.
  - `transfer_agreement_file_key`: [§ Agreements](#agreements).
- Carta issues the shares that stay with the holder on a new certificate.

To move the capital of LLC units, give the `transfer_link` page (see the rules above).

## Transfer a warrant or a convertible note

Bootstrap with `security_type` `warrant` or `convertible_note`. Send `security`, `security_type`,
`transfer_date` and `recipients`. A warrant goes whole to one recipient. A note goes to one
recipient, or is split between up to 20 whose `principal` values add up to the note's. Each
recipient needs `stakeholder` (who must have an email), `relationship` (for example `Investor`,
`Employee` or `Advisor`) and `transfer_agreement_file_key` ([§ Agreements](#agreements)). A note
can also take `form_of_note_file_key`.

## Buy back shares, an RSA or a PIU

Bootstrap with `security_type` `certificate`, `rsa` or `piu`. The action is
`certificate:repurchase`. Send `security`, `quantity`, `cost`, `repurchase_date`,
`operation_type` and `is_sale`:

- `cost` is the total price, `"0"` when the company pays nothing. From a price per share, send
  quantity × price and show the math.
- `operation_type`: a buyback because the holder left the company is `RELATIONSHIP_CHANGE`.
  Unvested shares from an early exercise, bought back when the holder leaves, are
  `EARLY_EXERCISE_TERMINATION`. A tender offer is `TENDER_OFFER`. Any other buyback is `BUYBACK`.
  A forfeiture can be a buyback or a cancel: ask which one the user means in one
  `AskUserQuestion` before any preview, with a buyback option and a cancel option. Offer the
  cancel option also when the user names fewer shares than the security holds: its
  description says that a cancel removes the whole security.
- A certificate, RSA or PIU from an equity plan also takes `return_shares`: ask whether the
  shares go back to the plan pool. When you do not know if it is from a plan, ask.
- `reduce_from`: `unvested` buys back the unvested shares first (a holder who left), `vested`
  the vested shares first. When the user did not say, ask before the preview. Never leave it out
  or pick it yourself.
- `repurchase_agreement_file_key` is optional ([§ Agreements](#agreements)).

No money moves: the payment is made outside Carta. For a bank payment through Carta, give the
`repurchase_link` page (see the rules above). A linked PIU is bought back only offline: say so,
give no page, and show the `summary`'s sentence about the linked PIU word for word
([SKILL.md § Linked PIUs](../SKILL.md#linked-pius)).

## Enter an RSA's payment details

For an RSA that waits for payment: the holder paid for it, and the RSA waits for that before it
goes on. Bootstrap with `security_type` `rsa`. The action is `rsa:record_payment`.

The bootstrap decides which RSA waits for payment, not the list status: an RSA with an issue date
can wait for payment and not list as `waiting_for_payment`. When the user names an RSA, bootstrap
it and read `rsa:record_payment`. Never refuse it from its status alone. When `available` is
false, quote its `why_not.message`.

Send `security` and `purchase_date`:

- `purchase_date` is the day the company received the payment. It is not before the RSA's board
  approval date. When the user gave no date, ask; never use today by default.
- There is no amount or payment method: Carta records the date only, and no money moves. To change
  the cash paid, edit the RSA's fields.
- After the apply, an issued RSA goes to the certificate signatories to sign, and a signed one to
  the holder to accept. The preview's `side_effects` name who gets an email, and its `summary`
  says when no email goes out (a paper company, or a company that needs no transfer agent).

## Record an option exercise

For an exercise that the holder paid outside Carta, in cash or net. Bootstrap with `security_type`
`option_grant`. The action is `option_grant:record_exercise`, for company admins only. Send
`security`, `exercise_date`, `quantity` and `exercise_agreement_file_key`
([§ Agreements](#agreements)). For a grant with an ISO/NSO split, send `iso_quantity` and
`nso_quantity` instead of `quantity`; the preview says which one the grant needs.

When the user did not say how the holder paid, ask cash or net before the preview. In a net
exercise the company buys back some of the new shares at the FMV of the exercise date to pay the
exercise cost and tax. Also send:

- `repurchased_shares`: the shares the company buys back, fewer than `quantity`. From an amount
  to cover, divide it by the FMV and show the math; when you do not know the FMV, ask the user.
- `tax_amount`: the tax that the buyback pays. When the user did not say, ask; `"0"` is a valid
  answer.
- `cash_received`: only when the holder also paid cash on top of the shares.
- `return_shares`: `false` only when the user says the shares do not go back to the plan pool.

A `warn` check of the preview says when the shares pay less or more than the cost. Show it with
the summary before the approval. A grant with an ISO/NSO split, or a company that does not net
exercise in Carta, gets a refusal: say so, offer a cash exercise, and make no other preview.
A refusal about the FMV of the exercise date has a `fix`. With no FMV on file, offer once to enter
the valuation that covers the date as [§ Enter a 409A valuation](#enter-a-409a-valuation) says,
including what a company outside the US does, then preview the exercise again on the exercise's
`thread_id`; or offer a cash exercise.
With an FMV not above the exercise price, or a share class FMV that is not the company's, offer a
cash exercise or the `exercise_link` page (see the rules above). An open exercise request, a lock
or a plan with no common share class gets a refusal on `security`: say what it names and stop.
A cashless exercise through a broker goes to the `exercise_link` page (see the rules above), and
so does an exercise that the preview refuses because the company is public. This action is for
the company: a holder who exercises their own options does it in Carta.

## Exercise a warrant

For a cash exercise that the holder paid outside Carta. Bootstrap with `security_type` `warrant`.
The action is `warrant:exercise`. Send `security`, `exercise_date`, `quantity` (the shares
exercised) and `exercise_agreement_file_key` ([§ Agreements](#agreements)). Carta issues the
shares on a new certificate of the warrant's share class. Send `share_class` (its name or prefix)
only when the user names another class for the new shares.

Carta records only a cash exercise of a warrant. When the user did not say how the holder paid,
ask cash or net before the preview. For a net or cashless exercise, say that Carta cannot record
it here and make no preview.

## Exercise requests

Requests that holders make in Carta. There is no bootstrap: call
`cap_table__list__company_exercise_requests` with `company`, and `status: ["requested"]` for the
requests that wait for approval, or the pending statuses of
[§ Cancel a pending exercise](#cancel-a-pending-exercise) for exercises to cancel. Show the holder, the grant label, the quantity, the exercise
cost, how the holder pays and the request date. Never show the request id.

- Only the company's exercise approver approves or rejects. When `summary.is_approver` is false,
  say so: *"Only your company's exercise approver can approve or reject these requests. Ask them
  to do it in Carta."* Then stop, unless the user wants to cancel an exercise.
- Offer **approve** only for a row with `can_approve: true`, and **reject** only for a row with
  `can_reject: true`. For a row with a pending status of
  [§ Cancel a pending exercise](#cancel-a-pending-exercise), offer **cancel**. Never send such a
  row to the web before its cancel preview answers. For any other row, say to do it in the Carta
  web app.
- **Approve:** `exercise_request` (the row's `id`) and `signature_line`. Ask the user in plain
  text, not with `AskUserQuestion`, to type their signature as it is in their Carta profile.
  Never write it yourself. Use the same signature for each request of this run. When the plan is
  applied, the payment starts at once and cannot be undone: say so before the approval.
- **Reject:** `exercise_request`, `rejection_reason` and `details`. Too few shares in the plan is
  `lack_of_shares_available`, the holder canceled is `cancellation_by_participant`, the company
  canceled is `cancellation_by_company`, too late after termination is
  `past_post_termination_window`, any other reason is `other`. Write `details` as one sentence
  from the user's words. The holder gets `details` by email: show the full text before the
  approval, and let the user change it.

## Cancel a pending exercise

An exercise of an option grant, RSU or CBU that is not canceled and not complete, such as an
approved exercise that waits for the holder's payment. On a row of
`cap_table__list__company_exercise_requests`, the pending statuses are `requested`,
`waiting_for_funds`, `waiting_for_tax_adjustment`, `waiting_for_tax_withholding` and `approved`
(an `approved` exercise can be complete: the preview says so). Only a company admin cancels one. Call
`cap_table__compute__cancel_pending_exercise_preview` with `company`, `security_type` and
`security`:

- **From a security the user names:** run [SKILL.md § Flow](../SKILL.md#flow) from the bootstrap
  of the security. Send no `exercise_request` on the first preview. When it answers `ambiguous`,
  pick the exercise the user named from its list by quantity and status, or ask which one with
  `AskUserQuestion`, showing the quantity and the status, never the id. Then preview again with
  that row's id as `exercise_request`.
- **From a row of `cap_table__list__company_exercise_requests`:** the row's `id` is
  `exercise_request`. The row gives the security's `id` and `label`, not its type: call
  `cap_table__get__security` with the row's `security.label`, then send its `type` as
  `security_type` and its `id` as `security`.

- For a request that still waits for approval (`status: requested`), offer **reject** first, as
  [§ Exercise requests](#exercise-requests) says (only for the exercise approver, on a row with
  `can_reject: true`): only a rejection gives the holder the reason. Otherwise, or when the user
  asks to cancel, cancel it.
- The holder gets an email, and the cancel stops a queued ACH debit or a wire payment through
  Carta. Show each side effect of the preview before the approval.
- "This exercise is not pending: it is canceled or complete.": quote it and say there is nothing to
  cancel. Do not retry.
- An exercise whose ACH debit started, or that has an ACH credit to the company or a certificate,
  cannot be canceled here: the preview is blocked with Carta's message. Quote it and point the user
  to Carta support.
- A public cashless exercise (a broker sale) answers `workflow_unavailable`: say to cancel it in the
  Carta web app. Do not retry.
- `cap_table_updating` on apply: Carta is processing a payment step of the exercise. Follow
  [SKILL.md § Error Handling](../SKILL.md#error-handling).

## Settle an RSU

A settlement releases vested units of one RSU at a private company: the units become a new
certificate at the FMV of the settlement date. Only a company admin settles an RSU. Bootstrap with
`security_type` `rsu`. The action is `rsu:settle`. When `available` is false, quote its
`why_not.message`.

Send `security`, `settlement_date` and `quantity`:

- `security` is the RSU's id from the bootstrap. A label is refused.
- `settlement_date` is not in the future and not before the issue date. When the user gave no
  date, ask; never use today by default.
- `quantity` is the vested units to settle, more than 0. When the user gave no number, ask.
- No units are withheld for tax, and there is no tax amount. When the user asks to withhold units
  for tax, ask before the bootstrap: say that this settlement withholds no units, and ask one
  `AskUserQuestion` with the options **"Settle with none withheld"** (first) and **"Not now"**.
  Make no bootstrap and no preview before the answer. On "Not now", stop.
- A blocked preview names the failed check, such as no FMV recorded for the date (a 409A that
  covers it is needed) or more units than are vested. Quote it and ask for the fix.
- `workflow_unavailable` (a public company, or a company that does not settle RSUs on the Carta
  ledger): quote its message and fix. Do not retry.
- To change the date or the quantity, preview again with the `thread_id` that the last preview
  returned. Only the latest revision applies.
- After the apply, the new certificate goes to the certificate signatories to sign when company
  setup is complete: the preview's `side_effects` say so. Only Carta support can reverse a
  settlement: say so before the approval.

## Enter a 409A valuation

For a US company's 409A done by another firm, or a fair market value (FMV) the board set. Make no
bootstrap and say no split sentence. Ordering a new 409A from Carta is not this action: it is
carta-valuation-history's, which checks for an open request first. A company outside the US
(an EMI, CSOP or share-price valuation) adds it on its Valuations page in Carta: say so and stop.

Call `read_tool` with `cap_table__compute__add_409a_valuation_preview`, `company`, and:

- `source`: `outside_409a` for a report from another firm, `board_determined` for an FMV the board
  set, `other` for any other source. Never send `carta_409a`.
- `provider` and `reason`, for an `outside_409a` only. Map the firm's name to one of Carta's
  `provider` values: `alvarez_marsal`, `american_business_appraisers`, `andersen_tax`, `anvil`,
  `aranca`, `arcstone`, `armanino`, `bva`, `bdo`, `cabrillo`, `dcf_group`, `deloitte`,
  `duff_phelps`, `economic_partners`, `ernst_young`, `grant_thornton`, `intrinsic`, `kpmg`,
  `meld_valuation`, `mclean_group`, `oxford_partners`, `preferred_return`, `pwc`, `redwood`,
  `scalar`, `simple409A`, `solium`, `svb`, `teknos`, `timan`, `vrc`, `vantage_point`, `other`.
  Send `other` only for a firm that is not in this list. Map the user's words to one of the
  `reason` values: `lawyer_or_auditor_recommended`, `valuation_report_quality`,
  `reputation_or_lack_of_expertise`, `existing_relationship_with_another_provider`,
  `unaware_of_carta_valuation_services`, `other` (`not_previously_a_carta_customer` is for Carta
  staff only). A firm that a lawyer or an auditor recommended is the `reason`
  `lawyer_or_auditor_recommended`. Any words the
  user gave about why they chose the firm are the reason: do not ask again. Only when the user did
  not say why the company did not use a Carta 409A, ask. A `reason` of `other` needs
  `reason_explanation`, at least 50 characters, in the user's words.
- `effective_date`, and `expiration_date` only when the user gave one: Carta sets one year after,
  less one day.
- `fmvs`: one `{share_class_id, price}` per common share class, with ids from
  `cap_table__list__share_classes`. Ask for a price the user did not give for a class; never copy
  one class's price to another.
- `report_file_key`: only when the user gives the report file, from an upload
  ([§ Agreements](#agreements) steps 2 to 4). The preview goes on without it.

Show its `summary` and `side_effects` as Carta wrote them. The `summary` says when the apply
deletes material events recorded since the last 409A, and `side_effects` says when Carta
recalculates holders' ISO/NSO split and emails the result. Add no warning of your own: when
neither says so, the entry deletes and recalculates nothing. Ask its approval as
[SKILL.md § Flow](../SKILL.md#flow) steps 5 to 8 say.

## Agreements

An agreement file key comes only from an upload. Never write a key yourself, and never send a
file name or a path as a key. This upload is for the actions in this file and for the documents an
edit adds ([change-flow.md § Documents](change-flow.md#documents)). Any other document change on an
issued security goes to Carta.

A key is needed for a warrant or note transfer and for an option or warrant exercise: preview only
after the upload gives it. For a share, RSA or PIU transfer, also of a US company, make the first
preview with no key, before you check or upload the file. Get the key only when a failed check asks
for it. A buyback goes on with no agreement.

1. Bootstrap the security first ([SKILL.md § Flow](../SKILL.md#flow) step 1): a blocker or an
   action that is not available comes before the file. Then ask for the signed agreement as a
   file; for a share, RSA or PIU transfer, only when a failed check asks for the key.
   When a key is needed and this chat has no shell, or
   the user has no file, apply nothing. For shares, an RSA or a PIU, give the `transfer_link`
   page; for an option exercise, the `exercise_link` page (see the rules above). For a warrant
   transfer or exercise, or a note transfer, say to do it in the Carta web app. Then stop.
   A 409A report makes no bootstrap and needs no key: with no shell or no file, preview without
   `report_file_key`.
2. Call `read_tool` with `cap_table__mutate__upload_url`, `corporation_id` (the same number as
   `company`) and the file's `filename`. It returns `url`, `fields` and `key`.
3. Send the file in one shell command. Put every item of `fields` first with `--form-string`,
   then `Content-Type` with the file's real type (for example `application/pdf`), then the file:
   `curl -sS -o /dev/null -w '%{http_code}' --form-string '<field>=<value>' --form-string 'Content-Type=<file type>' -F 'file=@<path>' '<url>'`.
   Carta's storage answers `204`. With any other answer, or no network, say the upload failed and
   give the Carta page as step 1 says.
4. Send `key` as the file key in the preview. The URL lasts 3 hours.
