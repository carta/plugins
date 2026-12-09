# Exercise windows

Read this to open, change or cancel an exercise window: a period, with a start date and an
optional end date, in which holders can exercise their options while Option Exercise is Off in
Transaction settings. Preview, approval, apply and the closing are in
[SKILL.md § Flow](../SKILL.md#flow). These previews take no bootstrap and no `security_type`.

## Window or post-termination exercise period

- A grant label (ES-12), with a length of time ("12 months", "90 days") or a new last day, or a
  holder who left the company: a post-termination exercise period. Follow
  [exercise-periods.md](exercise-periods.md). A window covers holders, never a grant.
- A request about when holders can exercise, with no grant named ("open a window for Jane
  until 06/30/2027"), or about a named window ("move the end of the Q4 window", "cancel the Q4
  window"): an exercise window. Follow this file.
- When you cannot tell, read `cap_table__list__option_exercise_windows` with `holder` (the name
  as the user wrote it). With `windows_govern_company: false`, windows do nothing at this company:
  it is a post-termination exercise period. Otherwise ask which one in one `AskUserQuestion`.

## Read the windows

Call `cap_table__list__option_exercise_windows` with `company` and, for one person, `holder`.
In `summary`:

- `option_exercise_on: true`: every holder can exercise already, so a window opens nothing and
  Carta sends no email. Say so before a preview.
- `missing_payment_requirements` not empty: holders cannot pay for an exercise until the company
  sets these up in Carta. Say so: a window lets nobody exercise until then.
- With `holder`: `holder_open_window` is the open window that covers them (change that one),
  and `holder_can_be_added: false` means no window can open anything for them.

## Inputs

- **Open:** `stakeholders` (holder ids from `cap_table__list__stakeholders`), `start_date`
  (default today), `end_date` (default none) and `name` (Carta fills one in). For every holder,
  send `scope: "all"` and no `stakeholders`.
- **Change:** `window_id` from the windows read and only the values that change. `stakeholders`
  replaces the list, so send the holders it keeps too. To remove the end date, send
  `remove_end_date: true`.
- **Cancel:** `window_id`. A cancel is final: the window stays listed as canceled and cannot
  change or open again. A past end date is not a cancel: it closes the window and emails that it
  closed. When the user asks to cancel, use the cancel preview.

Send dates as `YYYY-MM-DD`, and only a date the user wrote as one. To open a window today, leave out
`start_date`: Carta starts it today. For any other relative date, a change to today included ("next
Monday", "end it today"), ask for the date. Show the preview's `window`, before and after, and each warning
in `checks` to the user before the approval.
