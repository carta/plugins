# Scenarios saved in the old local app

Before Fund Modeling moved into Carta, some users ran it as a local app on their own computer. Its scenarios were saved only in files on that computer, and Carta can't see them. This step offers, once, to copy the ones that never reached Carta into Fund Modeling as the user's own private scenarios. The files stay where they are.

## Find them

1. Follow `${CLAUDE_PLUGIN_ROOT}/references/local-app-files.md` (the plugin's own `references/`, not this skill's; do not search for it): when to run this step, how to find the firm's folders and what to do with a file that won't read.
2. Read `portfolio.json` in each kept folder. Its `slices` list holds the scenarios. Leave out:
   - the slice whose `id` is `baseline`: it is Carta's marks, not a scenario;
   - a slice with a `shared.uuid` and no `shared.dirty: true`: it was published and Fund Admin already has it;
   - a slice whose `local:<id>` already appears as `snapshot_basis.source_key` in the scenario list from Preflight 2: it was copied before.
3. Nothing left: skip silently.

## Ask once

Tell the user how many scenarios you found and list their names (`name`, or "Scenario" when it is blank), then ask with AskUserQuestion: copy them into Fund Modeling in Carta as their own private scenarios, or not now. Say that the originals stay on their computer and that only they will see the copies until they share them.

## Copy them

For each scenario, in the order the file lists them, call `fa__create__fund_modeling_scenario` (`commands.md`) with:

- `name`: the slice's `name` trimmed, or "Scenario" when blank, cut to 120 characters;
- `payload`: `{"companies": <the slice's edits>, "assumptions": <the slice's assumptions, or {}>, "extensions": <the slice's extensions, or {}>}`, where the edits are the slice's `edits` object keeping only entries whose key is not blank and whose value is an object;
- `source_key`: `local:<the slice's id>`.

Don't pass `copy_from` or `color`. Never write a scenario's edits, assumptions or figures in the chat.

- `too_many_scenarios`: stop, say how many were copied and that the user has reached the most scenarios the firm allows; they can delete some on the page and ask again.
- `bad_payload`: skip that scenario and name it in the summary as one that couldn't be copied.
- Any other refusal: follow SKILL.md, section 10, for the first one, and stop.

## Afterwards

Say in a few lines how many were copied, list their names, name any skipped and why, and give the page link from the list reply's `home_url` (section 9). Then carry on with what the user asked for. Don't show a card or results for each copy.
