# A vesting schedule the company does not have

A file, an image or the prompt states vesting terms. Match them with the templates in the
`vesting_templates` section, and when none matches, create the schedule in this run, then use
it. Never send the user to the Drafts page for it. A spreadsheet cell that names a schedule is not terms: the parser matches it
by name.

1. **Complete terms.** For terms that vest over time, complete them before you compare them
   with any template. When they do not say the cadence, it is monthly; when they do not say a
   cliff, there is none. These two rules win over `templates.md`, which asks for them. When the
   terms do not say the length, ask it before any save in one `AskUserQuestion`, as a
   `type_value` item is asked in [companion-surface.md § No card host](companion-surface.md#no-card-host),
   with no length of your own. With no answer, the schedule is an open item as step 6 says.
   Terms that vest on milestones have no length, cadence or cliff: match or create them from
   their milestones. Ask no other question before the preview.
2. **Match.** A template matches when its length, cliff, cadence and milestones are the same as
   the completed terms. Compare the terms with each template's `summary_short` and
   `vesting_type`, never with its name alone. When a summary leaves one of them unclear, read
   that template with `cap_table:get:vesting_template` (`company`, `vesting_template_id`). A
   match is the pick: create nothing.
3. **No match.** Say it in one sentence, then preview: *"Acme Robotics has no vesting schedule
   for 24 months monthly with a 3-month cliff, so I'll set one up."* Call
   `cap_table:compute:create_vesting_template_preview` through `read_tool`, with `company` (the
   corporation id), `name` (the terms in a few words, such as `24 months monthly, 3-month
   cliff`), `description` (the terms as the source gives them) and the `tranches` or
   `milestones`. Build them as
   `<plugin_root>/skills/carta-vesting/references/templates.md` § Vesting schedule says, with
   the cadence and the cliff from step 1 when the terms leave them out, where
   `<plugin_root>` is the root that [SKILL.md § Where everything else
   lives](../SKILL.md#where-everything-else-lives) names. Read it by that path; do not search for
   it. The preview writes nothing.
4. **Approval.** Ask one `AskUserQuestion`: **"Create this vesting schedule?"**, with the options
   **"Create it"** (first) and **"Not now"**. Put the preview's `summary` word for word and a
   table `| Tranche | Length | Percent |` of at most 12 rows in the `preview` of "Create it".
   Say in the question each cadence or cliff that step 1 gave. Rows with different terms are
   one preview each, with one question each, batched as
   [companion-surface.md § No card host](companion-surface.md#no-card-host) batches items.
   Preview each batch just before its question: a plan expires as
   `<plugin_root>/skills/carta-vesting/SKILL.md` § Change says.
5. **Apply.** On "Create it", call the named `cap_table__mutate__apply_plan` tool with `company`,
   the preview's `plan_id` and its `summary` unchanged. Then read
   `cap_table:list:vesting_templates` (`company`, `size: 100`), and follow `next` while
   `has_next` is true. The new schedule is the row with the name you sent that was not in the
   `vesting_templates` section. Put its `id` as `vesting_template` on each row with these terms.
   The terms still come from the source: their cell keeps the source's quote.
6. **Not now, or Carta refuses.** Create nothing. On a blocked preview, a refused apply or a
   role that may not create schedules, quote Carta's message word for word. The schedule is then
   an open item in the one ask, with the company's templates as its options, as an unknown
   schedule is.
