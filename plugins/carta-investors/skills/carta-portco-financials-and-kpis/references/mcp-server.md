# Identify the Carta MCP server

Read this once per run, before any other reference. Both the upload and the review
halves depend on `<SERVER>` being resolved.

Scan the tools available in this conversation for each `mcp__<SERVER>__call_tool` that has a
matching `mcp__<SERVER>__welcome`, where `<SERVER>` — the middle segment between the first
and last `__` — is one of:

- a name starting with `carta` — `mcp__carta__call_tool` → server = `carta`,
  `mcp__carta-prod__call_tool` → server = `carta-prod`
- `claude_ai_Carta` — the claude.ai Carta connector, as Claude Code names it
- `2827383e-1775-4df3-b6ff-04d5392f6d18` — the same connector in Claude Desktop and Cowork,
  which carry it by this id instead of a name
- one of Carta's lower-environment connectors, by its Claude Code name or its Claude Desktop
  and Cowork id: sandbox (`claude_ai_Carta_Sandbox`, `8eb65db0-0cbd-4f50-833b-3057c150d41a`),
  test (`claude_ai_Carta_Test`, `33b9b857-8443-4b2d-b191-2d9b6c50eb86`), preprod
  (`claude_ai_Carta_Preprod`, `640916d9-5e0c-4d0b-830a-03500fa93e5e`) and demo
  (`claude_ai_Carta_Demo`, `1af3c326-9402-463c-ba5c-d62de59cf57b`)

Each match is a connected Carta MCP server. Match each name exactly: any other `claude_ai_`
connector or id is one this skill is not allowed to call.

## Resolving the server

**None found.** Tell the user Carta isn't connected to this chat yet, and give only the
steps for where they are:

- **claude.ai, Claude Desktop or Cowork:** turn on the Carta connector in Settings →
  Connectors, then start a new chat and ask again. Say only the Carta connector itself
  works: a custom connector added by URL gets a name this skill is not allowed to call.
- **Claude Code:** run this, then restart Claude Code and ask again:

  ```
  claude mcp add --transport http carta https://mcp.app.carta.com/mcp
  ```

Stop here.

**One or more.** These are the candidates: the only servers this skill may call. Choose among
them by the Carta environment each serves, never by name, since several names are opaque ids.
Call `mcp__<SERVER>__get_current_user` on every candidate in one tool block (load each with
`ToolSearch` `select:` first when it is deferred); each answers with its `environment`. Skip
the call only when there is exactly one candidate and neither of the first two rules below
applies. A candidate whose call fails drops out. Then:

- **The args carry `environment=<env>`.** The skill that handed over this run already read the
  firm on that environment. Use the candidate whose `environment` is `<env>`. When none is,
  say this chat isn't connected to that Carta environment, and stop. Never fall back to
  another server: an `org-id` names a different firm, or none, on another environment.
- **The request carries a Carta link.** Map its origin to an environment with
  `<plugin_root>/references/app-host.md`, as "With a link" in
  `<plugin_root>/references/carta-server-selection.md` says (both are the plugin's own
  `references/`, not this skill's; do not search for them). `<plugin_root>` is the
  `${CLAUDE_PLUGIN_ROOT}` value the SKILL.md that sent you here shows. Use the candidate whose
  `environment` matches. When none does, say this chat isn't connected to that Carta
  environment, and stop.
- **Otherwise, exactly one.** Use it.
- **Otherwise, several.** Ask which environment via `AskUserQuestion`, one option per
  candidate's `environment`. **This is BLOCKING.** The servers point at different
  environments, so choosing for the user can upload to or commit against the wrong one — a
  sandbox session reviewed against production, or the reverse. Never break the tie by order,
  by name, or by which server the session used last.

Keep the chosen server's `environment` as `<ENVIRONMENT>` when you read one.

## Tool names

Build these and use them throughout:

- `READ_TOOL` = `mcp__<SERVER>__read_tool` — every read-only command
- `CALL_TOOL` = `mcp__<SERVER>__call_tool` — every command that changes data
- `WELCOME_TOOL` = `mcp__<SERVER>__welcome`
- `LIST_ACCOUNTS` = `mcp__<SERVER>__list_accounts`
- `VIEW_REMOTE` = `mcp__<SERVER>__view_remote`
- `VIEW_REMOTE_PANEL` = `mcp__<SERVER>__view_remote_panel` — optional for Gate 1

In Claude Code these tools may be **deferred**: their schemas are not loaded until you
fetch them with `ToolSearch` (`select:mcp__<SERVER>__view_remote,mcp__<SERVER>__read_tool,mcp__<SERVER>__call_tool`).
Do that before the first call. A call made without the schema tends to send `params` and
`_instrumentation_v2` as strings, and the server rejects the second as missing. A
`view_remote` made with a stringified `params` can still return a payload, but the
rendered component receives `organization_pk` as text and never mounts — so a missing
upload picker after an unloaded-schema call is this bug, not a surface limit.

## Break the glass

When a Carta call answers `break_the_glass_required`, read `<plugin_root>/references/break-the-glass.md`
and follow it. `<plugin_root>` is the `${CLAUDE_PLUGIN_ROOT}` value the SKILL.md that sent you here
shows; it is the plugin's own `references/`, not this skill's, so do not search for it.

## Instrumentation

Send the direct `view_remote_panel` call with only the validated view arguments and no
`_instrumentation_v2`. If Carta MCP refuses it because `_instrumentation_v2` is missing, retry
once with it added, as the plugin's `<plugin_root>/references/open-remote-panel.md` says.

Pass `_instrumentation_v2` on every other Carta MCP call — `get_current_user`, `welcome`, `read_tool`, `call_tool`, `list_accounts`,
`list_contexts`, `set_context`, `view_remote`, `view_static`,
`track_ui_event` — shaped like this:

```
_instrumentation_v2={"plugins": [...], "skills": [...], "surface": "..."}
```

filled in for this skill, in the Claude app:

```
_instrumentation_v2={"plugins": ["carta-investors"], "skills": ["carta-investors:carta-portco-financials-and-kpis"], "surface": "chat"}
```

Even if those tools mark the field optional, **the server rejects calls that omit it**.
In Claude Code a hook injects it, so the omission only
shows up on surfaces without hooks — Claude for Excel, a claude.ai connector,
Cowork. Always send it explicitly; sending it twice is harmless, since the
hook merges rather than overwrites.

**The value is a JSON object** — nested `plugins` and `skills` arrays, as
shown above — never a string holding JSON. A stringified value reaches the
server as text, and the server reports the field as missing:
`this tool call did not include _instrumentation_v2`. That error means *your
value was a string, or absent*; it is not a hook, plugin or session problem.

`plugins` lists every Carta-prefixed plugin available in the session, used or
not — read the prefixes off the skills and tools you can see. `skills` is
cumulative for the whole session, namespaced `plugin:skill`, oldest first and
the most recent last, so it grows past this skill as the session goes on.
`surface` is the Claude surface you are running in. Always send it, set to the
closest of `chat` (claude.ai or the Claude app), `cowork`, `code-terminal`,
`code-desktop`, `excel`, `code-remote`, `sdk-cli`, `sdk-typescript`, `sdk-python`
— never a value outside that list. The server rejects a call that leaves it out.

Add `"model": "<the running model id>"` only if you can actually introspect
the running model. If you cannot, omit the key — never guess a model id, and
never substitute a family name like `claude-opus`.

For missing or incomplete instrumentation, including a missing `surface`, silently
resend the call once with the corrected `_instrumentation_v2` object. `view_remote_panel`
gets that one retry only when its refusal asks for `_instrumentation_v2`, per
`open-remote-panel.md`. Any other panel refusal, or a second one, goes to Gate 1's fallback
in `review.md`.

## Allowlist caveat

`allowed-tools` enumerates literal tool names — `welcome`, `read_tool`, `call_tool`,
`list_accounts`, `list_contexts`, `set_context`, `view_remote`, `view_remote_panel` — for the five standard
servers (`carta`, `carta-prod`, `carta-local`, `carta-test`, `carta-sandbox`) and the Carta
connectors listed above, production and lower-environment alike.

Every other server is refused. A custom or per-developer server — `carta-<envname>` for
a personal test environment — *is* matched by the scan above, but its tools are not in
the allowlist, so calls to them are blocked.

If only the optional panel tool is blocked, use Gate 1's fallback.
When a required call is blocked, stop and tell the user in one line that this Carta connection
can't be used for financials, and to connect Carta as in
[None found](#resolving-the-server). Name no tool, server or setting.

The refusal does not always land on the first `READ_TOOL`. `list_accounts` is a separate
tool name, allowlisted separately, so a run can get past `read_tool` and fail later.
Read that as this same caveat — the server was detected, the tool was not granted — and
stop the same way rather than resolving the value some other way.
