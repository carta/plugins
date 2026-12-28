# Equity plan changes: inputs and rules

Each change takes `company`. Ask for each **required** input the admin did not give. Send an optional input only when the admin gave it. Each plan id comes from the list or from `poured_in_from` of a plan read ([SKILL.md § Step 1](../SKILL.md#step-1-find-the-company-and-the-plan)).

Terms have the shape `{"count": <number>, "period": "day" | "month" | "year"}`. `exercise_windows` is an object with one term for each reason that changes: `voluntary_termination`, `involuntary_termination`, `involuntary_termination_cause`, `death`, `disability`, `retirement`. These are the plan's defaults for new grants. A change to the windows of options already granted goes to carta-manage-securities.

## Create a plan

- Required: `name`, `share_class_id` (from the share classes list; ask when more than one class can fit), `reserved_quantity`, `board_approval_date`.
- Optional: `stockholder_approved_date`, `effective_date` (default: the board approval date), `scheme_type` (`"EMI"`, only for a UK EMI plan), `term`, `grant_expiration`, `minus_one_day`, `exercise_windows`.
- Terms that are not sent take Carta's defaults. The summary lists them: the admin sees them at the approval.
- Most companies need the plan document. A plan created with no plan document takes no amendment until it gets one. This skill sends no file: see [SKILL.md § Documents](../SKILL.md#documents).
- The new plan is executed: it takes grants from its effective date. For a plan that still waits for board approval, say to create the draft in Carta.

## Approve a draft plan

- Required: `equity_plan_id` (a row of the list with `"status": "draft"`), `board_approval_date` (today or earlier).
- Optional: `stockholder_approved_date` (today or earlier). For an EMI plan, ask for it.
- The plan becomes executed, effective on the board approval date.

## Increase the pool

- Required: `equity_plan_id`, `reserved_quantity` (the total after, more than now), `board_approval_date`.
- Optional: `stockholder_approved_date`, `effective_date` (default: the board approval date).
- It adds an amendment that keeps the plan's terms, exercise windows and documents. To change those too, amend the plan.

## Amend a plan

- Required: `equity_plan_id`, `board_approval_date`.
- Optional, only what changes: `name`, `reserved_quantity` (the total after; less decreases the pool), `term`, `grant_expiration`, `minus_one_day`, `exercise_windows`, `remove_exercise_windows` (a list of reason names: those reasons have no window from this amendment on), `stockholder_approved_date`, `effective_date`, the three file keys.
- It adds a new amendment from the current one. The new amendment has only the signed consents that you send.

## Edit an amendment

- Required: `equity_plan_id`, `amendment_id` (from `amendments` of the plan read; match the amendment by its dates and shares).
- Optional, only what changes: `board_approval_date`, `stockholder_approved_date`, `effective_date`, and the change inputs of an amendment, but not `remove_exercise_windows`. `reserved_quantity` is that amendment's own reserved shares after the correction, not the plan's current total.
- It keeps the signed consents. When the amendment's effective date is its board approval date, a new board approval date also moves the effective date.

## Add a sub-pool

- Required: `parent_equity_plan_id` (a plan with no `parent_plan_id` that is not terminated and is approved by the board), `name`, `effective_date` (today or earlier, and not before the parent plan's board approval date).
- Optional: `reserved_quantity` (taken from the parent's shares that no sub-pool reserves), `share_class_id` (default: the parent's), `term`, `grant_expiration`, `minus_one_day`, `exercise_windows` (default: the parent's).
- With no `reserved_quantity`, the sub-pool is flexible: it grants from the parent's free shares, and its pool cannot be increased later. When the admin gave no size, ask: a fixed size, or flexible.

## Terminate a plan

- Required: `equity_plan_id`, `termination_date` (today or earlier, and not before the plan's last amendment or the last security issued from it).
- Its sub-pools terminate with it. The securities issued from it stay outstanding. Carta has no action to undo it.

## Pour-overs

- **Create:** `from_equity_plan_id` (the plan that gives its unused shares), `to_equity_plan_id`. Optional: `effective_date` (today or earlier), `quantity` (default: every available share of the giving plan). Ask for the date and for the quantity, or "all available shares". Draft sets of the giving plan move to the receiving plan, and a cancel does not move them back.
- **Change:** `from_equity_plan_id` (from `poured_in_from` of the receiving plan) is the only plan id, with `effective_date`, `quantity` or both. Do not send `equity_plan_id` (the receiving plan you read) or `to_equity_plan_id`: a pour-over has one receiving plan.
- **Cancel:** `from_equity_plan_id` is the only input besides `company`. Do not send `equity_plan_id` (the receiving plan you read) or `to_equity_plan_id`. The unused shares stay in the giving plan.

## Errors

| Situation | What to do |
|---|---|
| Company error | Follow *Company errors* in the plugin's `references/find-the-company.md`, at the path that [SKILL.md § Step 1](../SKILL.md#step-1-find-the-company-and-the-plan) gives. |
| `role_required` or 403 | Do not retry. Say that only a company admin with full access can make this change, and that nothing changed. Quote a message only when it names no command. |
| `not_found` on a plan | Read the list again once. A draft plan takes only an approval; a terminated plan takes no change. Say why the plan cannot take this change, and stop. |
| `not_found` on an amendment | Read the plan again once, and match the amendment by its dates. |
| `invalid_argument` | Quote it. When the admin's own value is wrong (a date in the future, a number), ask for it and preview again once. |
| `summary_mismatch` at apply | Apply once more with the same `plan_id` and the latest preview's `summary`, unchanged. |
| `plan_expired` or `plan_stale` at apply | Someone changed the plan: read the plan again (Step 1), and calculate a new total again from that read. Preview again with the same request, and ask for approval of the new preview: an earlier approval never covers a new plan. |
| `internal_error` at apply | Apply once more with the same `plan_id` and `summary`: a plan applies only once. When it fails again, say the change may or may not be made, and read the plan before a new preview. |
| `internal_error` on a read or a preview, or `throttled` | Call again once. When it fails again, say Carta has a temporary problem, and stop. |
| Any other error | Quote it, apply nothing, and stop. |
