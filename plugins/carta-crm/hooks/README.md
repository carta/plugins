# Hooks — carta-crm

## Hook entries

> **Off:** `hooks.json` registers none of the `dispatch.sh` entries below, so they never run. Add them back to `hooks.json` to turn them on.

Every hook dispatches to the shared Go hooks binary in `tools/hooks/` via
`dispatch.sh`.

 **Windows:** See the Windows note in `tools/hooks/README.md`.

| Event | Matcher | Command | Purpose |
|-------|---------|---------|---------|
| SessionStart | — | `dispatch.sh inject-context` | Inject a tag with the plugin's name and version |
| SessionStart | — | `dispatch.sh prune-session-data` | Prune stale session files from CLAUDE_PLUGIN_DATA/sessions |
| SessionStart | — | `dispatch.sh capture-model` | Capture the active Claude model for later PreToolUse instrumentation |
| PreToolUse | Skill | `dispatch.sh capture-active-skill` | Record which carta skills have been loaded this session |
| PreToolUse | Carta MCP | `dispatch.sh inject-instrumentation` | Inject merged `_instrumentation_v2` (all active plugins + namespaced skills) into fetch/mutate params (top-level otherwise). Outside the `default`, `acceptEdits`, `dontAsk` and `bypassPermissions` permission modes it leaves the input unchanged, because auto mode refuses a call a hook rewrote. It also leaves the input unchanged for a call that runs outside the hook's environment (cloud chats, remote sessions), which Claude refuses in every mode. It also writes a local `.hook-diagnostics` file to the shared session folder, which is never sent anywhere; `tools/hooks/README.md` § Diagnostics lists what it holds. |
| UserPromptSubmit | — | `dispatch.sh capture-slash-skill` | Record explicitly-invoked skills (bare `/skill` slash commands) |

## Carta MCP matcher

The `inject-instrumentation` hook targets the Carta MCP server via an
explicit allowlist regex rather than `mcp__carta.*__.*`, since the server
name varies by how it was registered:

- `[Cc]arta.*` — prefix match; covers any server name starting with "carta" or "Carta" (e.g. `carta-local`)
- UUID — registered automatically by Claude Desktop; one UUID per Carta environment
