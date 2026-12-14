# Next step

## Next-step question

Each skill ends by asking what the caller wants to do next, so they click a choice
instead of typing one. The skill names the choices and where each answer routes; this
section says how to ask.

- Ask with one `AskUserQuestion` call, `multiSelect: false`.
- **question:** "What would you like to do next?" · **header:** "Next step"
- Each choice's label and description are in plain language, never skill names.
- Don't also print the choices as a list in the reply; the question card shows them.
- `AskUserQuestion` needs at least two choices. With fewer left to offer, skip the
  question.
- If `AskUserQuestion` isn't available, show the same choices as a bulleted list under
  **What would you like to do next?**

## Routing an answer to another task

The audit tasks are all part of `carta-investors:carta-audit`, so an answer routes to
another task's file, not to another skill. `Read` the file the routing line names, under
`${CLAUDE_PLUGIN_ROOT}/skills/carta-audit/references/` (do not search for it), and follow it
here, reading every `${CLAUDE_PLUGIN_ROOT}` in it as this plugin's root. Don't tell the
caller you're switching tasks, and don't answer from what this conversation already listed
instead. If that read fails, follow the skill's "If this plugin's files can't be found" note.
